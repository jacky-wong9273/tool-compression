#!/usr/bin/env python3
"""Independent number & headless-Chrome DOM audit for the split reporting dashboard.

Independently recomputes all displayed figures from the canonical succeeded-run CSVs
(cross-checked directly against the raw bills.jsonl ledgers and BFCL *_result.json sequences)
without importing the dashboard builder or trusting the embedded #packet JSON alone:
  - Raw accuracy (U, S, X, SX) across all 14 sets, thinking modes, and pairing rules
  - Two-sided exact paired McNemar accuracy p-values vs control U
  - Raw component token sums (Input, Reasoning, Out excl. reasoning, Cons. out) + source Total check
  - 0% token-save one-sided sign-flip permutation p-values (exact Total tokens & 4 components)
  - 10%, 15%, 20% token-save one-sided case-bootstrap p-values (exact Total tokens & 4 components)
  - @ p=0.05 one-sided 95% lower case-bootstrap saving bounds (exact Total tokens & 4 components)
  - Exploratory analysis Independence tests (H0: S * X = SX, two-sided, gate p = 0.05) on
    Tokens (Total + 4 components) and Accuracy (memory_kv and memory_vector only)
  - X/SX diagonal NA masking outside memory_kv & memory_vector, zero-control-sum NA masking on
    thinking-off Reasoning, section minimize / circle-plus collapse controls, official_settlement=false,
    and git branch / main / pushurl governance invariants.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import math
import re
import subprocess
import tempfile
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
STUDY_DIR = REPO_ROOT / "studies" / "consolidated-2026-12-11"
RAW_DIR = STUDY_DIR / "raw-data"
RETRY_DIR = STUDY_DIR / "retry-score-2026-12-11"

RAW_CSV = RAW_DIR / "per_case_accuracy_tokens.csv"
STEP0_CSV = RAW_DIR / "per_case_step0_pre_payload_tokens.csv"
COMP_CSV = RAW_DIR / "per_case_token_components.csv"

REPORTING_HTML = REPO_ROOT / "reporting" / "dashboard.html"
BUILDER_HTML = STUDY_DIR / "dashboards" / "reaudit-token-split-2026-12-12" / "dashboard.html"

EXPECTED_RAW_SHA = "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f"
EXPECTED_STEP0_SHA = "0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6"
EXPECTED_COMP_SHA = "ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db"
EXPECTED_MAIN_COMMIT = "d6be1969a114c460a09f2d8a9d8f9cc6a868b046"

BILL_PATHS = {
    "on": Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on"),
    "off": Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off"),
}

SEED = 20261204
B_BOOT = 10000
B_PERM = 10000
EXACT_MAX_N = 16

ARMS = ("U", "S", "X", "SX")
EDITORS = ("S", "X", "SX")
MODES = ("on", "off")
RULES = ("all_ids", "both_finished")
THRESHOLDS = ((10, 0.10), (15, 0.15), (20, 0.20))

DISPLAYED_RAW_TOK_KEYS = ("input", "reasoning", "sole_output", "consolidated_output")
COMPS = (
    ("input", "input_tokens"),
    ("reasoning", "reasoning_tokens"),
    ("sole_output", "sole_output_tokens"),
    ("consolidated_output", "consolidated_output_tokens"),
)
TOKEN_TEST_TARGETS = ("total", "input", "reasoning", "sole_output", "consolidated_output")

CATS = [
    "multiple",
    "parallel_multiple",
    "live_multiple",
    "live_parallel",
    "live_parallel_multiple",
    "live_irrelevance",
    "live_relevance",
    "multi_turn_base",
    "multi_turn_miss_func",
    "multi_turn_miss_param",
    "multi_turn_long_context",
    "memory_kv",
    "memory_vector",
    "memory_rec_sum",
]
XFULL = {"memory_kv", "memory_vector"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def rng_for(*keys: object) -> np.random.Generator:
    h = hashlib.sha256()
    for part in (SEED, *keys):
        b = str(part).encode("utf-8")
        h.update(len(b).to_bytes(4, "big") + b)
    s32 = int.from_bytes(h.digest()[:4], "big")
    return np.random.default_rng(s32)


def mcnemar_exact_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    num = sum(math.comb(n, i) for i in range(k + 1))
    return float(min(Fraction(1, 1), Fraction(2 * num, 2**n)))


def fmt_int(n: int) -> str:
    return f"{int(n):,d}"


def fmt_p(n: float) -> str:
    if n < 0.0001:
        return "<0.0001"
    if n < 0.001:
        return f"{n:.4f}"
    if n < 0.05:
        for d in range(3, 7):
            s = f"{n:.{d}f}"
            if float(s) < 0.05:
                return s
        return "<0.05"
    return f"{n:.3f}"


def fmt_pct(n: float) -> str:
    return f"{n:.1f}%"


def fmt_signed_pct(n: float) -> str:
    mag = f"{abs(n):.1f}%"
    if float(f"{abs(n):.1f}") == 0.0:
        return "0.0%"
    return ("+" if n > 0 else "-") + mag


def flatten_tokens(val: object) -> list[int]:
    if isinstance(val, int):
        return [val]
    if isinstance(val, list):
        out: list[int] = []
        for x in val:
            out.extend(flatten_tokens(x))
        return out
    raise ValueError(f"Unexpected token array: {val!r}")


def verify_source_csvs_against_bills(df_raw: pd.DataFrame, df_s0: pd.DataFrame, df_comp: pd.DataFrame) -> dict:
    """Verify canonical CSVs directly against raw bills.jsonl and BFCL result files across 25,016 slots."""
    assert len(df_raw) == 6254 and len(df_s0) == 6254 and len(df_comp) == 6254
    assert df_raw["case_id"].tolist() == df_s0["case_id"].tolist() == df_comp["case_id"].tolist()
    assert df_raw["thinking_mode"].tolist() == df_s0["thinking_mode"].tolist() == df_comp["thinking_mode"].tolist()

    for name, d in (("acc", df_raw), ("step0", df_s0), ("comp", df_comp)):
        assert (d["official_settlement"].astype(str).str.lower() == "false").all(), f"official_settlement != false in {name}"
        assert not d["case_id"].str.contains("prereq", case=False).any(), f"prereq found in {name}"

    on_bills = [json.loads(line) for line in (BILL_PATHS["on"] / "bills.jsonl").open() if line.strip()]
    off_bills = [json.loads(line) for line in (BILL_PATHS["off"] / "bills.jsonl").open() if line.strip()]
    ret_bills = [json.loads(line) for line in (RETRY_DIR / "inputs" / "retry39-live" / "bills.jsonl").open() if line.strip()]
    assert len(on_bills) == 65054 and len(off_bills) == 56548 and len(ret_bills) == 207

    bill_set_sums: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    slots_checked = 0

    for mode in MODES:
        root = BILL_PATHS[mode]
        sub_raw = df_raw[df_raw["thinking_mode"] == mode]
        sub_comp = df_comp[df_comp["thinking_mode"] == mode]
        scoring = set(sub_raw["case_id"])
        res_map: dict[tuple[str, str], dict] = {}
        for arm in ARMS:
            model = f"deepseek-flash-thinking-{mode}-{arm}"
            for fp in sorted(glob.glob(str(root / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
                pf = Path(fp)
                cat = pf.name[len("BFCL_v4_"):-len("_result.json")]
                if cat not in CATS:
                    continue
                for line in pf.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        o = json.loads(line)
                        if o["id"] in scoring:
                            res_map[(o["id"], arm)] = o
            if mode == "off":
                for fp in sorted(glob.glob(str(RETRY_DIR / "eval-out" / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
                    pf = Path(fp)
                    cat = pf.name[len("BFCL_v4_"):-len("_result.json")]
                    if cat not in CATS:
                        continue
                    for line in pf.read_text(encoding="utf-8").splitlines():
                        if line.strip():
                            o = json.loads(line)
                            if o["id"] in scoring:
                                res_map[(o["id"], arm)] = o

        by_sess: dict[tuple[str, str], dict[tuple[int, int], list[dict]]] = defaultdict(lambda: defaultdict(list))
        sources = [(0, on_bills)] if mode == "on" else [(0, off_bills), (1, ret_bills)]
        for srank, blist in sources:
            for b in blist:
                if b["case_id"] in scoring:
                    by_sess[(b["case_id"], b["arm"])][(srank, int(b["session"]))].append(b)

        for (_, r_raw), (_, r_comp) in zip(sub_raw.iterrows(), sub_comp.iterrows()):
            cid = r_raw["case_id"]
            cat = r_raw["category"]
            for arm in ARMS:
                assert int(r_raw[f"finished_{arm}"]) == 1
                assert int(r_raw[f"correct_{arm}"]) == int(r_raw[f"correct_allids_{arm}"])
                ro = res_map[(cid, arm)]
                in_seq = flatten_tokens(ro["input_token_count"])
                out_seq = flatten_tokens(ro["output_token_count"])
                smap = by_sess[(cid, arm)]
                matched = [
                    sk for sk, bl in sorted(smap.items())
                    if [int(x["prompt_tokens"]) for x in bl] == in_seq
                    and [int(x["output_tokens"]) for x in bl] == out_seq
                ]
                assert len(matched) == 1 and matched[0] == max(smap.keys())
                bl = smap[matched[0]]

                inp = sum(in_seq)
                cons = sum(out_seq)
                reas = sum(int(x["reasoning_tokens"] or 0) for x in bl)
                sole = cons - reas
                tot = inp + cons
                if mode == "off":
                    assert reas == 0

                assert int(r_comp[f"input_tokens_{arm}"]) == inp == int(r_raw[f"prompt_tokens_{arm}"])
                assert int(r_comp[f"reasoning_tokens_{arm}"]) == reas
                assert int(r_comp[f"sole_output_tokens_{arm}"]) == sole
                assert int(r_comp[f"consolidated_output_tokens_{arm}"]) == cons == int(r_raw[f"output_tokens_{arm}"])
                assert int(r_comp[f"total_tokens_{arm}"]) == tot == int(r_raw[f"total_tokens_{arm}"])
                assert sole + reas == cons and inp + cons == tot

                bs = bill_set_sums[(mode, cat, arm)]
                bs["input"] += inp
                bs["reasoning"] += reas
                bs["sole_output"] += sole
                bs["consolidated_output"] += cons
                bs["total"] += tot
                slots_checked += 1

    return {"slots_checked": slots_checked, "bill_set_sums": bill_set_sums}


def recompute_from_canonical_csvs(df: pd.DataFrame, df_c: pd.DataFrame, bill_set_sums: dict) -> dict:
    """Recompute every displayed statistic strictly from canonical CSVs."""
    raw_acc, acc_vs_u, raw_tok = {}, {}, {}
    tok_save = {}  # (mode, scope, pair, target_key) -> {defined, p0, p10, p15, p20, lo95}
    ind_tok = {}   # (mode, scope, target_key) -> {defined, obs, pred, p, gate}
    ind_acc = {}   # (mode, scope, rule) -> {n, obs, pred, p, gate}

    for m in MODES:
        for sc in CATS:
            sub = df[(df.thinking_mode == m) & (df.category == sc)]
            sub_c = df_c[(df_c.thinking_mode == m) & (df_c.category == sc)]

            for rule in RULES:
                ra = {}
                for a in ARMS:
                    mask = (sub[f"finished_{a}"] == 1) if rule == "all_ids" else ((sub[f"finished_{a}"] == 1) & (sub.finished_U == 1))
                    sa = sub[mask]
                    ca = int(sa[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].sum())
                    ra[f"n_{a}"] = len(sa)
                    ra[f"c_{a}"] = ca
                    ra[f"acc_{a}"] = 100.0 * ca / len(sa)
                raw_acc[(m, sc, rule)] = ra

                for e in EDITORS:
                    ps = sub if rule == "all_ids" else sub[(sub[f"finished_{e}"] == 1) & (sub.finished_U == 1)]
                    ye = ps[f"correct_allids_{e}" if rule == "all_ids" else f"correct_{e}"].to_numpy(int)
                    yu = ps[f"correct_allids_U" if rule == "all_ids" else "correct_U"].to_numpy(int)
                    dab = int(((ye == 1) & (yu == 0)).sum())
                    dba = int(((ye == 0) & (yu == 1)).sum())
                    acc_vs_u[(m, sc, rule, f"{e} vs U")] = {
                        "n": len(ps),
                        "p": mcnemar_exact_two_sided(dab, dba),
                    }

            # Raw tokens (both_finished on Token save) + source Total verification
            rt = {}
            for a in ARMS:
                mask = (sub[f"finished_{a}"] == 1) & (sub.finished_U == 1)
                sca = sub_c[mask.to_numpy()]
                sa = sub[mask]
                bs = bill_set_sums[(m, sc, a)]
                for k, col in (
                    ("input", f"input_tokens_{a}"),
                    ("reasoning", f"reasoning_tokens_{a}"),
                    ("sole_output", f"sole_output_tokens_{a}"),
                    ("consolidated_output", f"consolidated_output_tokens_{a}"),
                    ("total", f"total_tokens_{a}"),
                ):
                    sval = int(sca[col].sum())
                    assert sval == bs[k], f"CSV vs bills mismatch on {(m, sc, a, k)}"
                    rt[f"{k}_{a}"] = sval
                assert rt[f"total_{a}"] == int(sa[f"total_tokens_{a}"].sum())
                assert rt[f"consolidated_output_{a}"] == rt[f"sole_output_{a}"] + rt[f"reasoning_{a}"]
                assert rt[f"total_{a}"] == rt[f"input_{a}"] + rt[f"consolidated_output_{a}"]
            raw_tok[(m, sc)] = rt

            # Token-save tests vs U: exact Total tokens + 4 components
            for e in EDITORS:
                pair = f"{e} vs U"
                mask = (sub[f"finished_{e}"] == 1) & (sub.finished_U == 1)
                ps = sub[mask]
                psc = sub_c[mask.to_numpy()]
                n = len(ps)
                key = f"{m}|{sc}|{e}|U"

                # 1. Exact Total tokens (threshold_basis = total_tokens)
                ta = ps[f"total_tokens_{e}"].to_numpy(np.int64)
                tb = ps["total_tokens_U"].to_numpy(np.int64)
                sum_a, sum_b = int(ta.sum()), int(tb.sum())
                assert sum_a == rt[f"total_{e}"] and sum_b == rt["total_U"]
                masks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1) if n <= EXACT_MAX_N else rng_for("perm", key).integers(0, 2, size=(B_PERM, n))
                na_arr = np.where(masks == 0, ta[None, :], tb[None, :]).sum(1)
                nb_arr = np.where(masks == 0, tb[None, :], ta[None, :]).sum(1)
                ge = int(np.sum(na_arr * sum_b <= sum_a * nb_arr))
                p0_tot = float(ge / (2**n)) if n <= EXACT_MAX_N else float((1 + ge) / (B_PERM + 1))

                idx = rng_for("boot", key).integers(0, n, size=(B_BOOT, n))
                ba_sum, bb_sum = ta[idx].sum(1), tb[idx].sum(1)
                lo_tot = 100.0 * float(np.quantile(1.0 - ba_sum.astype(float) / bb_sum.astype(float), 0.05))
                p_thrs = {}
                for thr_int, _thr in THRESHOLDS:
                    km = 100 - thr_int
                    p_thrs[thr_int] = float((1 + int(np.sum(km * bb_sum <= 100 * ba_sum))) / (B_BOOT + 1))
                tok_save[(m, sc, pair, "total")] = {
                    "defined": True,
                    "p0": p0_tot,
                    "p10": p_thrs[10],
                    "p15": p_thrs[15],
                    "p20": p_thrs[20],
                    "lo95": lo_tot,
                }

                # 2. Four components
                ca_cons = psc[f"consolidated_output_tokens_{e}"].to_numpy(np.int64)
                cb_cons = psc["consolidated_output_tokens_U"].to_numpy(np.int64)
                for ckey, col_pref in COMPS:
                    ca = psc[f"{col_pref}_{e}"].to_numpy(np.int64)
                    cb = psc[f"{col_pref}_U"].to_numpy(np.int64)
                    csa, csb = int(ca.sum()), int(cb.sum())
                    if csb == 0:
                        tok_save[(m, sc, pair, ckey)] = {"defined": False}
                        continue
                    s_comp = "consolidated_output" if (ckey == "sole_output" and np.array_equal(ca, ca_cons) and np.array_equal(cb, cb_cons)) else ckey
                    cmasks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1) if n <= EXACT_MAX_N else rng_for("perm_comp", s_comp, key).integers(0, 2, size=(B_PERM, n))
                    cna = np.where(cmasks == 0, ca[None, :], cb[None, :]).sum(1)
                    cnb = np.where(cmasks == 0, cb[None, :], ca[None, :]).sum(1)
                    vp = cnb > 0
                    cge = int(np.sum(cna[vp] * csb <= csa * cnb[vp]))
                    cp0 = float(cge / int(vp.sum())) if n <= EXACT_MAX_N else float((1 + cge) / (int(vp.sum()) + 1))

                    cidx = rng_for("boot_comp", s_comp, key).integers(0, n, size=(B_BOOT, n))
                    cba, cbb = ca[cidx].sum(1), cb[cidx].sum(1)
                    vb = cbb > 0
                    bu = int(vb.sum())
                    cba_v, cbb_v = cba[vb], cbb[vb]
                    clo = 100.0 * float(np.quantile(1.0 - cba_v.astype(float) / cbb_v.astype(float), 0.05))
                    cp_thrs = {}
                    for thr_int, _thr in THRESHOLDS:
                        km = 100 - thr_int
                        cp_thrs[thr_int] = float((1 + int(np.sum(km * cbb_v <= 100 * cba_v))) / (bu + 1))
                    tok_save[(m, sc, pair, ckey)] = {
                        "defined": True,
                        "p0": cp0,
                        "p10": cp_thrs[10],
                        "p15": cp_thrs[15],
                        "p20": cp_thrs[20],
                        "lo95": clo,
                    }

            # Exploratory analysis: Independence on memory_kv & memory_vector
            if sc in XFULL:
                mask4 = (sub.finished_U == 1) & (sub.finished_S == 1) & (sub.finished_X == 1) & (sub.finished_SX == 1)
                ps = sub[mask4]
                psc = sub_c[mask4.to_numpy()]
                n = len(ps)

                # Total tokens independence
                T = {a: ps[f"total_tokens_{a}"].to_numpy(np.int64) for a in ARMS}
                rU, rS, rX, rSX = (float(T[a].sum()) for a in ARMS)
                idx = rng_for("indep_tok", f"{m}|{sc}").integers(0, n, size=(B_BOOT, n))
                s = {a: T[a][idx].sum(axis=-1) for a in ARMS}
                lhs, rhs = s["SX"] * s["U"], s["S"] * s["X"]
                pgt = float((1 + int(np.sum(lhs <= rhs))) / (B_BOOT + 1))
                plt = float((1 + int(np.sum(lhs >= rhs))) / (B_BOOT + 1))
                ptot = float(min(1.0, 2.0 * min(pgt, plt)))
                ind_tok[(m, sc, "total")] = {
                    "defined": True,
                    "n": n,
                    "obs": 100.0 * (1.0 - rSX / rU),
                    "pred": 100.0 * (1.0 - (rS / rU) * (rX / rU)),
                    "p": ptot,
                    "gate": "reject" if ptot < 0.05 else "retain",
                }

                # Component tokens independence
                C_cons = {a: psc[f"consolidated_output_tokens_{a}"].to_numpy(np.int64) for a in ARMS}
                for ckey, col_pref in COMPS:
                    CT = {a: psc[f"{col_pref}_{a}"].to_numpy(np.int64) for a in ARMS}
                    csums = {a: int(CT[a].sum()) for a in ARMS}
                    if any(csums[a] == 0 for a in ARMS):
                        ind_tok[(m, sc, ckey)] = {"defined": False, "n": n}
                        continue
                    s_comp = "consolidated_output" if (ckey == "sole_output" and all(np.array_equal(CT[a], C_cons[a]) for a in ARMS)) else ckey
                    crU, crS, crX, crSX = (float(csums[a]) for a in ARMS)
                    cidx = rng_for("indep_tok_comp", s_comp, f"{m}|{sc}").integers(0, n, size=(B_BOOT, n))
                    cs = {a: CT[a][cidx].sum(axis=-1) for a in ARMS}
                    val = (cs["U"] > 0) & (cs["S"] > 0) & (cs["X"] > 0) & (cs["SX"] > 0)
                    bu = int(val.sum())
                    clhs, crhs = cs["SX"][val] * cs["U"][val], cs["S"][val] * cs["X"][val]
                    cpgt = float((1 + int(np.sum(clhs <= crhs))) / (bu + 1))
                    cplt = float((1 + int(np.sum(clhs >= crhs))) / (bu + 1))
                    cp = float(min(1.0, 2.0 * min(cpgt, cplt)))
                    ind_tok[(m, sc, ckey)] = {
                        "defined": True,
                        "n": n,
                        "obs": 100.0 * (1.0 - crSX / crU),
                        "pred": 100.0 * (1.0 - (crS / crU) * (crX / crU)),
                        "p": cp,
                        "gate": "reject" if cp < 0.05 else "retain",
                    }

                # Accuracy independence
                for rule in RULES:
                    Y = {a: sub[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].to_numpy(np.int64) for a in ARMS}
                    c = {a: int(Y[a].sum()) for a in ARMS}
                    idx = rng_for("indep_acc_mult", f"{m}|{sc}|all_ids").integers(0, n, size=(B_BOOT, n))
                    s = {a: Y[a][idx].sum(axis=-1) for a in ARMS}
                    lhs, rhs = s["SX"] * s["U"], s["S"] * s["X"]
                    pgt = float((1 + int(np.sum(lhs <= rhs))) / (B_BOOT + 1))
                    plt = float((1 + int(np.sum(lhs >= rhs))) / (B_BOOT + 1))
                    ap = float(min(1.0, 2.0 * min(pgt, plt)))
                    ind_acc[(m, sc, rule)] = {
                        "n": n,
                        "obs": 100.0 * c["SX"] / n,
                        "pred": 100.0 * ((c["S"] / n) * (c["X"] / n) / (c["U"] / n)),
                        "p": ap,
                        "gate": "reject" if ap < 0.05 else "retain",
                    }

    return {
        "raw_acc": raw_acc,
        "acc_vs_u": acc_vs_u,
        "raw_tok": raw_tok,
        "tok_save": tok_save,
        "ind_tok": ind_tok,
        "ind_acc": ind_acc,
    }


NODE_AUDIT_SCRIPT = r"""
const { chromium } = require("playwright-core");
const fs = require("fs");

(async () => {
  const htmlPath = process.argv[2];
  const outPath = process.argv[3];

  const browser = await chromium.launch({
    executablePath: "/usr/bin/google-chrome",
    args: ["--no-sandbox", "--disable-gpu"],
  });
  const page = await browser.newPage({ viewport: { width: 1650, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push(msg.text()); });

  await page.goto("file://" + htmlPath, { waitUntil: "load" });

  const payload = await page.evaluate(() => {
    function clickSel(sel) {
      const el = document.querySelector(sel);
      if (!el) throw new Error("Missing selector: " + sel);
      el.click();
    }
    function dumpTable() {
      const ths = Array.from(document.querySelectorAll("table.mx thead tr:last-child th, table.mx thead th[rowspan]"));
      const subThs = Array.from(document.querySelectorAll("table.mx thead tr.sub th")).map((t) => t.innerText.trim());
      const outGrps = Array.from(document.querySelectorAll("table.mx thead th.out-grp-th")).map((t) => ({
        text: t.innerText.trim(),
        colspan: Number(t.getAttribute("colspan") || "1"),
      }));
      const firstRow = document.querySelector("table.mx tbody tr");
      const lastThBottom = ths.length ? Math.max(...ths.map((t) => t.getBoundingClientRect().bottom)) : 0;
      const firstRowTop = firstRow ? firstRow.getBoundingClientRect().top : 0;
      const headerOverlap = firstRow ? (firstRowTop < lastThBottom - 0.5) : false;
      const rows = Array.from(document.querySelectorAll("table.mx tbody tr"));
      return {
        headerOverlap,
        subThs,
        outGrps,
        rows: rows.map((tr) =>
          Array.from(tr.querySelectorAll("td")).map((td) => ({
            text: td.textContent.trim(),
            cls: td.className,
            title: td.getAttribute("title") || "",
          }))
        ),
      };
    }

    // Navigation & removed controls check
    const railGroups = [];
    let curGrp = null;
    Array.from(document.querySelector(".rail").children).forEach((el) => {
      if (el.classList.contains("grp")) {
        curGrp = { group: el.innerText.trim(), items: [] };
        railGroups.push(curGrp);
      } else if (el.classList.contains("nav") && curGrp) {
        curGrp.items.push({ view: el.getAttribute("data-view"), label: el.innerText.trim() });
      }
    });

    const initialActiveView = document.querySelector(".rail .nav.on")?.getAttribute("data-view");
    const removedSelectorsPresent = [
      '[data-view="results"]',
      '[data-view="svx"]',
      '[data-act="expX"]',
      '[data-act="expSX"]',
      '[data-act="tokview"]',
      '[data-act="thrbasis"]',
    ].filter((s) => document.querySelector(s) !== null);

    clickSel('.rail [data-view="overview"]');
    const overviewText = document.getElementById("main").innerText;
    clickSel('.rail [data-view="methods"]');
    const methodsText = document.getElementById("main").innerText;

    // 1. Token save states
    const tokens = {};
    clickSel('.rail [data-view="tokens"]');
    for (const m of ["on", "off", "side"]) {
      clickSel(`[data-act="mode"][data-value="${m}"]`);
      tokens[m] = dumpTable();
    }

    // Test section collapse on all 19 Token save sections + filter persistence
    clickSel(`[data-act="mode"][data-value="on"]`);
    const tokSecIds = Array.from(document.querySelectorAll("table.mx thead th[data-sec-id]")).map((t) => t.getAttribute("data-sec-id"));
    const collapseChecks = [];
    for (const sid of tokSecIds) {
      clickSel(`button.sec-min[data-sec="${sid}"]`);
      const thCol = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`);
      const expBtn = document.querySelector(`button.sec-exp[data-sec="${sid}"]`);
      const widthOn = thCol ? thCol.getBoundingClientRect().width : 999;
      // Switch mode to off and verify collapsed state survived re-render!
      clickSel(`[data-act="mode"][data-value="off"]`);
      const survivedOff = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`) !== null;
      // Switch back to on and expand via circle-plus button
      clickSel(`[data-act="mode"][data-value="on"]`);
      clickSel(`button.sec-exp[data-sec="${sid}"]`);
      const restored = document.querySelector(`table.mx thead th.sec-th[data-sec-id="${sid}"]`) !== null;
      collapseChecks.push({ view: "tokens", sid, collapsedOk: !!thCol && !!expBtn, widthOn, survivedOff, restored });
    }
    const tokensAfterRestore = dumpTable();

    // 2. Accuracy states
    const accuracy = {};
    clickSel('.rail [data-view="accuracy"]');
    for (const m of ["on", "off", "side"]) {
      for (const p of ["auto", "all_ids", "both_finished"]) {
        clickSel(`[data-act="mode"][data-value="${m}"]`);
        clickSel(`[data-act="pair"][data-value="${p}"]`);
        accuracy[`${m}|${p}`] = dumpTable();
      }
    }
    clickSel(`[data-act="mode"][data-value="on"]`);
    clickSel(`[data-act="pair"][data-value="auto"]`);
    for (const sid of ["accuracy:raw", "accuracy:cmp"]) {
      clickSel(`button.sec-min[data-sec="${sid}"]`);
      const thCol = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`);
      const widthOn = thCol ? thCol.getBoundingClientRect().width : 999;
      clickSel(`[data-act="pair"][data-value="both_finished"]`);
      const survivedPair = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`) !== null;
      clickSel(`button.sec-exp[data-sec="${sid}"]`);
      const restored = document.querySelector(`table.mx thead th.sec-th[data-sec-id="${sid}"]`) !== null;
      collapseChecks.push({ view: "accuracy", sid, collapsedOk: !!thCol, widthOn, survivedOff: survivedPair, restored });
    }

    // 3. Independence states (Tokens & Accuracy toggle)
    const indepTokens = {};
    const indepAccuracy = {};
    clickSel('.rail [data-view="indep"]');
    clickSel('[data-act="indepMetric"][data-value="tokens"]');
    for (const m of ["on", "off", "side"]) {
      clickSel(`[data-act="mode"][data-value="${m}"]`);
      indepTokens[m] = dumpTable();
    }
    clickSel(`[data-act="mode"][data-value="on"]`);
    const indTokSecs = Array.from(document.querySelectorAll("table.mx thead th[data-sec-id]")).map((t) => t.getAttribute("data-sec-id"));
    for (const sid of indTokSecs) {
      clickSel(`button.sec-min[data-sec="${sid}"]`);
      const thCol = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`);
      const widthOn = thCol ? thCol.getBoundingClientRect().width : 999;
      clickSel(`[data-act="mode"][data-value="side"]`);
      const survived = document.querySelectorAll(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`).length === 2;
      clickSel(`[data-act="mode"][data-value="on"]`);
      clickSel(`button.sec-exp[data-sec="${sid}"]`);
      const restored = document.querySelector(`table.mx thead th.sec-th[data-sec-id="${sid}"]`) !== null;
      collapseChecks.push({ view: "indep_tokens", sid, collapsedOk: !!thCol, widthOn, survivedOff: survived, restored });
    }

    clickSel('[data-act="indepMetric"][data-value="accuracy"]');
    for (const m of ["on", "off", "side"]) {
      for (const p of ["auto", "all_ids", "both_finished"]) {
        clickSel(`[data-act="mode"][data-value="${m}"]`);
        clickSel(`[data-act="pair"][data-value="${p}"]`);
        indepAccuracy[`${m}|${p}`] = dumpTable();
      }
    }
    clickSel(`[data-act="mode"][data-value="on"]`);
    clickSel(`button.sec-min[data-sec="indep:acc"]`);
    const indAccTh = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="indep:acc"]`);
    const indAccW = indAccTh ? indAccTh.getBoundingClientRect().width : 999;
    clickSel(`button.sec-exp[data-sec="indep:acc"]`);
    collapseChecks.push({
      view: "indep_accuracy",
      sid: "indep:acc",
      collapsedOk: !!indAccTh,
      widthOn: indAccW,
      survivedOff: true,
      restored: document.querySelector(`table.mx thead th.sec-th[data-sec-id="indep:acc"]`) !== null,
    });

    return {
      railGroups,
      initialActiveView,
      removedSelectorsPresent,
      overviewText,
      methodsText,
      tokens,
      tokensAfterRestore,
      accuracy,
      indepTokens,
      indepAccuracy,
      collapseChecks,
    };
  });

  payload.errors = errors;
  await browser.close();
  fs.writeFileSync(outPath, JSON.stringify(payload));
})();
"""


def run_dom_audit(html_path: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        js_path = Path(tmp) / "audit_dom.js"
        out_path = Path(tmp) / "dom_out.json"
        js_path.write_text(NODE_AUDIT_SCRIPT, encoding="utf-8")
        subprocess.run(["node", str(js_path), str(html_path.resolve()), str(out_path)], check=True)
        return json.loads(out_path.read_text(encoding="utf-8"))


def audit_rendered_dom(dom: dict, gt: dict) -> dict:
    assert dom["errors"] == [], f"Console/page errors: {dom['errors']}"
    assert dom["removedSelectorsPresent"] == [], f"Old controls still present: {dom['removedSelectorsPresent']}"
    assert dom["initialActiveView"] == "tokens", f"Expected initial view 'tokens', got {dom['initialActiveView']}"

    expected_rail = [
        {"group": "RESULTS", "items": [
            {"view": "overview", "label": "Overview"},
            {"view": "tokens", "label": "Token save"},
            {"view": "accuracy", "label": "Accuracy"},
        ]},
        {"group": "EXPLORATORY ANALYSIS", "items": [
            {"view": "indep", "label": "Independence"},
        ]},
        {"group": "REFERENCE", "items": [
            {"view": "methods", "label": "Data & methods"},
        ]},
    ]
    assert dom["railGroups"] == expected_rail, f"Navigation mismatch: {dom['railGroups']}"

    # Check prose & absence of S vs X or forbidden disclaimer strings
    blob = dom["overviewText"] + "\n" + dom["methodsText"]
    assert "s vs x" not in blob.lower(), "S vs X should not be presented in Overview or Data & methods"
    for forbidden in ["NOT OEP", "NOT READY", "OFFICIAL RESULTS", "Personal study", "not a product", "15% reduction"]:
        assert forbidden.lower() not in blob.lower(), f"Forbidden disclaimer found: {forbidden}"
    assert "+21.9k tok/case (+13.3%, p = 0.0002)" in dom["methodsText"]
    assert "+10.1k tok/case (+9.6%, p <0.0001)" in dom["methodsText"]

    # Check collapse controls across all 27 section types (19 Token save + 2 Accuracy + 5 Indep Tok + 1 Indep Acc)
    assert len(dom["collapseChecks"]) == 27, f"Expected 27 collapse checks, got {len(dom['collapseChecks'])}"
    for cc in dom["collapseChecks"]:
        assert cc["collapsedOk"] and cc["survivedOff"] and cc["restored"], f"Collapse check failed: {cc}"
        assert cc["widthOn"] <= 34.0, f"Collapsed section too wide: {cc}"
    assert dom["tokens"]["on"]["rows"] == dom["tokensAfterRestore"]["rows"], "Expand after minimize altered table cells!"

    mismatches = []
    counts = defaultdict(int)
    overlaps = 0

    # 1. Audit Token save views (on, off, side)
    for m_sel, tbl in dom["tokens"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        # Verify Output group headers (4 arms per mode, each colspan=3)
        assert tbl["outGrps"] == [{"text": "Output", "colspan": 3}] * (4 * len(modes))
        assert not any("Total\n" in h or h == "Total" for h in tbl["subThs"])

        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc
            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rt = gt["raw_tok"][(m, sc)]
                # 4 Raw token arm sections (U, S, X, SX), 4 cols each (Input, Reasoning, Out excl. reas., Cons. out)
                for arm in ARMS:
                    if arm in ("X", "SX") and not x_ok:
                        for _ in range(4):
                            if "na" not in row[col]["cls"] or row[col]["text"] != "":
                                mismatches.append(("tok_raw_x_na", m_sel, sc, m, arm, row[col]))
                            counts["tokens_raw_na_cells"] += 1
                            col += 1
                    else:
                        parsed = {}
                        for k_idx, k in enumerate(DISPLAYED_RAW_TOK_KEYS):
                            exp_s = fmt_int(rt[f"{k}_{arm}"])
                            cell = row[col]
                            is_out = k_idx >= 1
                            if cell["text"] != exp_s:
                                mismatches.append(("tok_raw_val", m_sel, sc, m, arm, k, cell["text"], exp_s))
                            if ("out-cell" in cell["cls"]) != is_out:
                                mismatches.append(("tok_raw_outgrp_cls", m_sel, sc, m, arm, k, cell["cls"]))
                            if f"thinking-{m}" not in cell["title"] or "pairing = both_finished" not in cell["title"]:
                                mismatches.append(("tok_raw_tip", m_sel, sc, m, arm, k, cell["title"]))
                            parsed[k] = int(cell["text"].replace(",", ""))
                            counts["tokens_raw_numeric_cells"] += 1
                            col += 1
                        if parsed["consolidated_output"] != parsed["reasoning"] + parsed["sole_output"]:
                            mismatches.append(("tok_dom_out_additivity", m_sel, sc, m, arm, parsed))
                        counts["tokens_dom_out_additivity_checks"] += 1

                # 15 Token-save test sections (S, X, SX * [total, input, reasoning, sole_output, consolidated_output]), 5 cols each
                for e in EDITORS:
                    pair = f"{e} vs U"
                    for tgt in TOKEN_TEST_TARGETS:
                        if e in ("X", "SX") and not x_ok:
                            for _ in range(5):
                                if "na" not in row[col]["cls"] or row[col]["text"] != "":
                                    mismatches.append(("tok_test_x_na", m_sel, sc, m, pair, tgt, row[col]))
                                counts["tokens_test_x_na_cells"] += 1
                                col += 1
                            continue
                        ts = gt["tok_save"][(m, sc, pair, tgt)]
                        if not ts["defined"]:
                            for _ in range(5):
                                if "na" not in row[col]["cls"] or row[col]["text"] != "":
                                    mismatches.append(("tok_test_zero_na", m_sel, sc, m, pair, tgt, row[col]))
                                counts["tokens_test_zero_ctrl_na_cells"] += 1
                                col += 1
                            continue

                        exp_5 = [
                            (fmt_p(ts["p0"]), ts["p0"] < 0.05, False, "p0"),
                            (fmt_p(ts["p10"]), ts["p10"] < 0.05, False, "p10"),
                            (fmt_p(ts["p15"]), ts["p15"] < 0.05, False, "p15"),
                            (fmt_p(ts["p20"]), ts["p20"] < 0.05, False, "p20"),
                            (fmt_signed_pct(ts["lo95"]), False, True, "lo95"),
                        ]
                        for exp_txt, exp_sig, is_bnd, kind in exp_5:
                            cell = row[col]
                            has_sig = "sig" in cell["cls"]
                            has_bnd = "bnd" in cell["cls"]
                            if cell["text"] != exp_txt or has_sig != exp_sig or has_bnd != is_bnd:
                                mismatches.append(("tok_test_val", m_sel, sc, m, pair, tgt, kind, cell, exp_txt, exp_sig))
                            if f"thinking-{m}" not in cell["title"] or "pairing = both_finished" not in cell["title"]:
                                mismatches.append(("tok_test_tip", m_sel, sc, m, pair, tgt, kind, cell["title"]))
                            if is_bnd:
                                counts["tokens_bound_numeric_cells"] += 1
                            else:
                                counts["tokens_pvalue_numeric_cells"] += 1
                            col += 1
            assert col == len(row), f"Token save col mismatch on {m_sel} {sc}: {col} != {len(row)}"

    # 2. Audit Accuracy views (3 modes * 3 pairing options = 9 states)
    for key, tbl in dom["accuracy"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        assert any("no difference in accuracy" in h.lower() and "two-sided" in h.lower() for h in tbl["subThs"]), (
            f"Missing two-sided no-difference hypothesis in Accuracy header: {tbl['subThs']}"
        )
        m_sel, p_sel = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc
            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                ra = gt["raw_acc"][(m, sc, rule)]
                # n
                if row[col]["text"] != str(ra["n_U"]):
                    mismatches.append(("acc_n", key, sc, m, row[col]["text"], str(ra["n_U"])))
                counts["accuracy_n_cells"] += 1
                col += 1
                # U, S, X, SX
                for arm in ARMS:
                    cell = row[col]
                    if arm in ("X", "SX") and not x_ok:
                        if "na" not in cell["cls"] or cell["text"] != "":
                            mismatches.append(("acc_raw_na", key, sc, m, arm, cell))
                        counts["accuracy_raw_na_cells"] += 1
                    else:
                        exp_txt = fmt_pct(ra[f"acc_{arm}"])
                        if cell["text"] != exp_txt or f"pairing = {rule}" not in cell["title"]:
                            mismatches.append(("acc_raw_val", key, sc, m, arm, cell, exp_txt))
                        counts["accuracy_raw_numeric_cells"] += 1
                    col += 1
                # S vs U, X vs U, SX vs U
                for e in EDITORS:
                    cell = row[col]
                    if e in ("X", "SX") and not x_ok:
                        if "na" not in cell["cls"] or cell["text"] != "":
                            mismatches.append(("acc_cmp_na", key, sc, m, e, cell))
                        counts["accuracy_pvalue_na_cells"] += 1
                    else:
                        ag = gt["acc_vs_u"][(m, sc, rule, f"{e} vs U")]
                        exp_txt = fmt_p(ag["p"])
                        exp_sig = ag["p"] < 0.05
                        if cell["text"] != exp_txt or (("sig" in cell["cls"]) != exp_sig) or f"pairing = {rule}" not in cell["title"]:
                            mismatches.append(("acc_cmp_val", key, sc, m, e, cell, exp_txt, exp_sig))
                        counts["accuracy_pvalue_numeric_cells"] += 1
                    col += 1
            assert col == len(row), f"Accuracy col mismatch on {key} {sc}: {col} != {len(row)}"

    # 3. Audit Independence -> Tokens (3 states) and Independence -> Accuracy (9 states)
    for m_sel, tbl in dom["indepTokens"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        assert len(tbl["rows"]) == 2
        for r_idx, sc in enumerate(["memory_kv", "memory_vector"]):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc
            col = 1
            for m in modes:
                assert row[col]["text"] == "155"
                counts["indep_tok_n_cells"] += 1
                col += 1
                for tgt in TOKEN_TEST_TARGETS:
                    ig = gt["ind_tok"][(m, sc, tgt)]
                    if not ig["defined"]:
                        for _ in range(4):
                            if "na" not in row[col]["cls"] or row[col]["text"] != "":
                                mismatches.append(("indep_tok_na", m_sel, sc, m, tgt, row[col]))
                            counts["indep_tok_na_cells"] += 1
                            col += 1
                        continue
                    exp_4 = [
                        (fmt_signed_pct(ig["obs"]), False),
                        (fmt_signed_pct(ig["pred"]), False),
                        (fmt_p(ig["p"]), ig["p"] < 0.05),
                        (ig["gate"], False),
                    ]
                    for exp_txt, exp_sig in exp_4:
                        cell = row[col]
                        if cell["text"] != exp_txt or (("sig" in cell["cls"]) != exp_sig):
                            mismatches.append(("indep_tok_val", m_sel, sc, m, tgt, cell, exp_txt, exp_sig))
                        counts["indep_tok_numeric_cells"] += 1
                        col += 1
            assert col == len(row)

    for key, tbl in dom["indepAccuracy"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        m_sel, p_sel = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        assert len(tbl["rows"]) == 2
        for r_idx, sc in enumerate(["memory_kv", "memory_vector"]):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc
            col = 1
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                ag = gt["ind_acc"][(m, sc, rule)]
                exp_5 = [
                    (str(ag["n"]), False),
                    (fmt_pct(ag["obs"]), False),
                    (fmt_pct(ag["pred"]), False),
                    (fmt_p(ag["p"]), ag["p"] < 0.05),
                    (ag["gate"], False),
                ]
                for exp_txt, exp_sig in exp_5:
                    cell = row[col]
                    if cell["text"] != exp_txt or (("sig" in cell["cls"]) != exp_sig):
                        mismatches.append(("indep_acc_val", key, sc, m, cell, exp_txt, exp_sig))
                    counts["indep_acc_numeric_cells"] += 1
                    col += 1
            assert col == len(row)

    total_numeric = sum(v for k, v in counts.items() if k.endswith("_numeric_cells") or k.endswith("_n_cells"))
    total_na = sum(v for k, v in counts.items() if k.endswith("_na_cells"))

    return {
        "states_swept": len(dom["tokens"]) + len(dom["accuracy"]) + len(dom["indepTokens"]) + len(dom["indepAccuracy"]),
        "collapse_sections_tested": len(dom["collapseChecks"]),
        "counts": dict(counts),
        "total_numeric_cells_checked": total_numeric,
        "total_na_cells_checked": total_na,
        "total_rendered_cells_checked": total_numeric + total_na,
        "header_overlaps": overlaps,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }


def verify_governance_and_packet(html_path: Path, gt: dict) -> dict:
    txt = html_path.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="packet">(.*?)</script>', txt, re.S)
    assert m is not None
    pkt = json.loads(m.group(1))
    assert pkt.get("official_settlement") is False
    rec_count = 0
    for dname, ds in pkt["datasets"].items():
        for rec in ds["records"]:
            assert rec.get("official_settlement") is False, f"official_settlement != false in {dname}"
            rec_count += 1

    # Verify unrounded #packet records for all displayed datasets against canonical-CSV recomputation
    pkt_mismatches = []
    pkt_checked = 0
    ds = pkt["datasets"]

    for r in ds["raw_accuracy"]["records"]:
        ra = gt["raw_acc"][(r["thinking_mode"], r["scope"], r["pairing_rule"])]
        for a in ARMS:
            pkt_checked += 1
            if r[f"correct_{a}"] != ra[f"c_{a}"] or abs(r[f"acc_{a}_pct"] - ra[f"acc_{a}"]) > 1e-12:
                pkt_mismatches.append(("raw_accuracy", r["thinking_mode"], r["scope"], a))

    for r in ds["accuracy_vs_control"]["records"]:
        ag = gt["acc_vs_u"][(r["thinking_mode"], r["scope"], r["pairing_rule"], r["pair"])]
        pkt_checked += 1
        if abs(r["p_two_sided"] - ag["p"]) > 1e-14:
            pkt_mismatches.append(("accuracy_vs_control", r["thinking_mode"], r["scope"], r["pair"]))

    for r in ds["raw_tokens"]["records"]:
        if r["pairing_rule"] != "both_finished":
            continue
        rt = gt["raw_tok"][(r["thinking_mode"], r["scope"])]
        for a in ARMS:
            for k in ("input", "reasoning", "sole_output", "consolidated_output", "total"):
                pkt_checked += 1
                if r[f"{k}_sum_{a}"] != rt[f"{k}_{a}"]:
                    pkt_mismatches.append(("raw_tokens", r["thinking_mode"], r["scope"], a, k))

    for r in ds["token_vs_control"]["records"]:
        ts = gt["tok_save"][(r["thinking_mode"], r["scope"], r["pair"], "total")]
        pkt_checked += 2
        if abs(r["p_perm_one_sided_saving_gt_0"] - ts["p0"]) > 1e-14 or abs(r["boot_lower_95_one_sided_pct"] - ts["lo95"]) > 1e-12:
            pkt_mismatches.append(("token_vs_control", r["thinking_mode"], r["scope"], r["pair"]))

    for r in ds["token_threshold_tests"]["records"]:
        assert r["threshold_basis"] == "total_tokens"
        ts = gt["tok_save"][(r["thinking_mode"], r["scope"], r["pair"], "total")]
        tkey = f"p{int(round(r['threshold_pct']))}"
        pkt_checked += 1
        if abs(r["p_one_sided_gt_threshold"] - ts[tkey]) > 1e-14:
            pkt_mismatches.append(("token_threshold_tests", r["thinking_mode"], r["scope"], r["pair"], tkey))

    for r in ds["component_token_vs_control"]["records"]:
        ts = gt["tok_save"][(r["thinking_mode"], r["scope"], r["pair"], r["component"])]
        pkt_checked += 1
        if r["ratio_defined"] != ts["defined"]:
            pkt_mismatches.append(("comp_vs_ctrl_def", r["thinking_mode"], r["scope"], r["pair"], r["component"]))
        elif ts["defined"]:
            if abs(r["p_perm_one_sided_saving_gt_0"] - ts["p0"]) > 1e-14 or abs(r["boot_lower_95_one_sided_pct"] - ts["lo95"]) > 1e-12:
                pkt_mismatches.append(("comp_vs_ctrl_val", r["thinking_mode"], r["scope"], r["pair"], r["component"]))
        else:
            if r["p_perm_one_sided_saving_gt_0"] is not None or r["boot_lower_95_one_sided_pct"] is not None:
                pkt_mismatches.append(("comp_vs_ctrl_na", r["thinking_mode"], r["scope"], r["pair"], r["component"]))

    for r in ds["component_token_threshold_tests"]["records"]:
        ts = gt["tok_save"][(r["thinking_mode"], r["scope"], r["pair"], r["component"])]
        tkey = f"p{int(round(r['threshold_pct']))}"
        pkt_checked += 1
        if ts["defined"]:
            if abs(r["p_one_sided_gt_threshold"] - ts[tkey]) > 1e-14:
                pkt_mismatches.append(("comp_thr_val", r["thinking_mode"], r["scope"], r["pair"], r["component"], tkey))
        else:
            if r["p_one_sided_gt_threshold"] is not None:
                pkt_mismatches.append(("comp_thr_na", r["thinking_mode"], r["scope"], r["pair"], r["component"], tkey))

    for r in ds["independence_tokens"]["records"]:
        ig = gt["ind_tok"][(r["thinking_mode"], r["scope"], "total")]
        pkt_checked += 1
        if abs(r["p_two_sided"] - ig["p"]) > 1e-14 or abs(r["observed_SX_savings_pct"] - ig["obs"]) > 1e-12 or abs(r["predicted_SX_savings_pct_if_multiplicative"] - ig["pred"]) > 1e-12:
            pkt_mismatches.append(("indep_tok", r["thinking_mode"], r["scope"]))

    for r in ds["independence_component_tokens"]["records"]:
        ig = gt["ind_tok"][(r["thinking_mode"], r["scope"], r["component"])]
        pkt_checked += 1
        if r["ratio_defined"] != ig["defined"]:
            pkt_mismatches.append(("indep_comp_def", r["thinking_mode"], r["scope"], r["component"]))
        elif ig["defined"]:
            if abs(r["p_two_sided"] - ig["p"]) > 1e-14 or abs(r["observed_SX_savings_pct"] - ig["obs"]) > 1e-12 or abs(r["predicted_SX_savings_pct_if_multiplicative"] - ig["pred"]) > 1e-12:
                pkt_mismatches.append(("indep_comp_val", r["thinking_mode"], r["scope"], r["component"]))
        else:
            if r["p_two_sided"] is not None:
                pkt_mismatches.append(("indep_comp_na", r["thinking_mode"], r["scope"], r["component"]))

    for r in ds["independence_accuracy_multiplicative"]["records"]:
        ag = gt["ind_acc"][(r["thinking_mode"], r["scope"], r["pairing_rule"])]
        pkt_checked += 1
        if abs(r["p_two_sided"] - ag["p"]) > 1e-14 or abs(100.0 * r["acc_SX"] - ag["obs"]) > 1e-12 or abs(100.0 * r["predicted_acc_SX_if_multiplicative"] - ag["pred"]) > 1e-12:
            pkt_mismatches.append(("indep_acc", r["thinking_mode"], r["scope"], r["pairing_rule"]))

    assert pkt_mismatches == [], f"Packet mismatches: {pkt_mismatches}"

    main_sha = subprocess.check_output(["git", "rev-parse", "main"], cwd=REPO_ROOT, text=True).strip()
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=REPO_ROOT, text=True).strip()
    push_url = subprocess.check_output(["git", "remote", "get-url", "--push", "origin"], cwd=REPO_ROOT, text=True).strip()
    assert main_sha == EXPECTED_MAIN_COMMIT, f"main modified! {main_sha} != {EXPECTED_MAIN_COMMIT}"
    assert "disabled://" in push_url, f"Push URL is not disabled: {push_url}"

    return {
        "official_settlement": False,
        "packet_datasets": len(pkt["datasets"]),
        "packet_records": rec_count,
        "unrounded_packet_values_verified": pkt_checked,
        "unrounded_packet_mismatches": len(pkt_mismatches),
        "main_commit": main_sha,
        "active_branch": branch,
        "push_url": push_url,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Independent number and DOM audit of the split reporting dashboard.")
    ap.add_argument("--out-json", type=Path, default=None, help="Optional JSON summary output path.")
    args = ap.parse_args()

    raw_sha_before = sha256_file(RAW_CSV)
    step0_sha_before = sha256_file(STEP0_CSV)
    comp_sha_before = sha256_file(COMP_CSV)
    rep_sha = sha256_file(REPORTING_HTML)
    bld_sha = sha256_file(BUILDER_HTML)

    assert raw_sha_before == EXPECTED_RAW_SHA
    assert step0_sha_before == EXPECTED_STEP0_SHA
    assert comp_sha_before == EXPECTED_COMP_SHA
    assert rep_sha == bld_sha, f"reporting/dashboard.html ({rep_sha}) != builder dashboard.html ({bld_sha})"

    df_raw = pd.read_csv(RAW_CSV)
    df_s0 = pd.read_csv(STEP0_CSV)
    df_comp = pd.read_csv(COMP_CSV)

    bills_res = verify_source_csvs_against_bills(df_raw, df_s0, df_comp)
    gt = recompute_from_canonical_csvs(df_raw, df_comp, bills_res["bill_set_sums"])
    gov = verify_governance_and_packet(REPORTING_HTML, gt)
    dom = run_dom_audit(REPORTING_HTML)
    dom_res = audit_rendered_dom(dom, gt)

    # Re-verify canonical CSVs and dashboards untouched by audit
    assert sha256_file(RAW_CSV) == EXPECTED_RAW_SHA
    assert sha256_file(STEP0_CSV) == EXPECTED_STEP0_SHA
    assert sha256_file(COMP_CSV) == EXPECTED_COMP_SHA
    assert sha256_file(REPORTING_HTML) == rep_sha

    summary = {
        "source_hashes": {
            "per_case_accuracy_tokens.csv": raw_sha_before,
            "per_case_step0_pre_payload_tokens.csv": step0_sha_before,
            "per_case_token_components.csv": comp_sha_before,
        },
        "dashboard_hashes": {
            "reporting/dashboard.html": rep_sha,
            "studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html": bld_sha,
            "byte_identical": rep_sha == bld_sha,
        },
        "scored_slots_verified_against_bills": bills_res["slots_checked"],
        "dom_audit": dom_res,
        "governance": gov,
    }
    if args.out_json is not None:
        args.out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(summary, indent=2))
    if dom_res["mismatch_count"] > 0 or dom_res["header_overlaps"] > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
