#!/usr/bin/env python3
"""Independent number, packet, and headless-Chrome DOM audit for the revised perspectives dashboard.

Audits reporting/dashboard.html (and its byte-identical builder copy) without importing the builder:
  1. Canonical CSV SHA-256 digests and 25,016-slot cross-check against raw bills.jsonl & BFCL results.
  2. Raw token cells (U, S, X, SX x Input, Reasoning, Out excl. reasoning, Cons. out) against
     per_case_token_components.csv sums (confirming no Total column in raw token use).
  3. Input five-column tests (0%, 10%, 15%, 20%, @ p=0.05) against existing component_token_vs_control /
     component_token_threshold_tests input records and independent recomputation (zero pre-payload mixing).
  4. Output two-sided p-values (Reasoning, Out excl. reasoning, Cons. out) against #packet records
     and independent paired within-case sign-flip recomputation (plus fresh-seed B=100,000 MC check),
     confirming p_two_sided_equal_threshold is NOT reused and zero-control thinking-off Reasoning is NA.
  5. Raw accuracy and accuracy two-sided McNemar p-values against existing accuracy records,
     raw-data/accuracy_pairwise_tests.csv, and independent exact recomputation.
  6. Removal of Overview, Exploratory analysis, Independence, and displayed Total-token test blocks
     from navigation and views while retaining underlying packet records untouched.
  7. Information tooltip icon & popover on every major section heading (page headings and main table
     column-group headings), stating what the section shows and (for hypothesis tests) H0, H1, tail,
     and the 0.05 decision level, alongside working minimize / circle-plus expand controls.
  8. X/SX diagonal NA masking outside memory_kv and memory_vector, official_settlement == false
     everywhere, and git branch / main / pushurl governance invariants.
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
ACC_PAIRWISE_CSV = RAW_DIR / "accuracy_pairwise_tests.csv"
PROMPT_SVSU_CSV = RAW_DIR / "s_vs_u_prompt_token_tests.csv"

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
FRESH_SEED = 20261213
B_BOOT = 10000
B_PERM = 10000
B_FRESH = 100000
EXACT_MAX_N = 16

ARMS = ("U", "S", "X", "SX")
EDITORS = ("S", "X", "SX")
MODES = ("on", "off")
RULES = ("all_ids", "both_finished")
THRESHOLDS = ((10, 0.10), (15, 0.15), (20, 0.20))

DISPLAYED_RAW_TOK_KEYS = ("input", "reasoning", "sole_output", "consolidated_output")
OUTPUT_COMP_KEYS = ("reasoning", "sole_output", "consolidated_output")
COMPS = (
    ("input", "input_tokens"),
    ("reasoning", "reasoning_tokens"),
    ("sole_output", "sole_output_tokens"),
    ("consolidated_output", "consolidated_output_tokens"),
)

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


def fresh_rng_for(*keys: object) -> np.random.Generator:
    h = hashlib.sha256()
    for part in (FRESH_SEED, *keys):
        b = str(part).encode("utf-8")
        h.update(len(b).to_bytes(4, "big") + b)
    s64 = int.from_bytes(h.digest()[:8], "big")
    return np.random.default_rng(s64)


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
    """Independently recompute every displayed statistic and check against derived raw-data CSVs."""
    raw_acc, acc_vs_u, raw_tok = {}, {}, {}
    comp_tests = {}  # (mode, scope, pair, ckey) -> {defined, sumA, sumB, p0, p2, p10, p15, p20, lo95, ...}
    max_fresh_mc_z = 0.0
    fresh_mc_checks = 0

    df_acc_csv = pd.read_csv(ACC_PAIRWISE_CSV)
    acc_csv_lookup = {
        (r.thinking_mode, r.scope, r.pairing_rule, r.pair): float(r.p_two_sided)
        for r in df_acc_csv.itertuples()
    }
    df_prompt_csv = pd.read_csv(PROMPT_SVSU_CSV)
    prompt_csv_lookup = {
        (r.thinking_mode, r.scope): (int(r.sum_A), int(r.sum_B), float(r.boot_lower_95_one_sided_pct))
        for r in df_prompt_csv.itertuples()
    }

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
                    yu = ps["correct_allids_U" if rule == "all_ids" else "correct_U"].to_numpy(int)
                    dab = int(((ye == 1) & (yu == 0)).sum())
                    dba = int(((ye == 0) & (yu == 1)).sum())
                    p_mc = mcnemar_exact_two_sided(dab, dba)
                    if (m, sc, rule, f"{e} vs U") in acc_csv_lookup:
                        assert abs(p_mc - acc_csv_lookup[(m, sc, rule, f"{e} vs U")]) < 1e-14
                    acc_vs_u[(m, sc, rule, f"{e} vs U")] = {"n": len(ps), "p": p_mc}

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

            for e in EDITORS:
                pair = f"{e} vs U"
                mask = (sub[f"finished_{e}"] == 1) & (sub.finished_U == 1)
                ps = sub[mask]
                psc = sub_c[mask.to_numpy()]
                n = len(ps)
                key = f"{m}|{sc}|{e}|U"

                ca_cons = psc[f"consolidated_output_tokens_{e}"].to_numpy(np.int64)
                cb_cons = psc["consolidated_output_tokens_U"].to_numpy(np.int64)
                for ckey, col_pref in COMPS:
                    ca = psc[f"{col_pref}_{e}"].to_numpy(np.int64)
                    cb = psc[f"{col_pref}_U"].to_numpy(np.int64)
                    csa, csb = int(ca.sum()), int(cb.sum())
                    if e == "S" and ckey == "input":
                        exp_sa, exp_sb, _ = prompt_csv_lookup[(m, sc)]
                        assert (csa, csb) == (exp_sa, exp_sb)
                    if csb == 0:
                        comp_tests[(m, sc, pair, ckey)] = {"defined": False, "n": n, "sumA": csa, "sumB": csb}
                        continue

                    s_comp = "consolidated_output" if (ckey == "sole_output" and np.array_equal(ca, ca_cons) and np.array_equal(cb, cb_cons)) else ckey
                    if n <= EXACT_MAX_N:
                        cmasks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1)
                        p_kind = f"exact_{2**n}_sign_flips"
                    else:
                        cmasks = rng_for("perm_comp", s_comp, key).integers(0, 2, size=(B_PERM, n))
                        p_kind = f"monte_carlo_{B_PERM}"

                    cna = np.where(cmasks == 0, ca[None, :], cb[None, :]).sum(1)
                    cnb = np.where(cmasks == 0, cb[None, :], ca[None, :]).sum(1)
                    vp = cnb > 0
                    p_used = int(vp.sum())
                    cge_one = int(np.sum(cna[vp] * csb <= csa * cnb[vp]))
                    obs_abs = abs(csb - csa)
                    cge_two = int(np.sum(np.abs(cnb[vp] - cna[vp]) >= obs_abs))
                    if n <= EXACT_MAX_N:
                        cp0 = float(cge_one / p_used)
                        cp2 = float(cge_two / p_used)
                        cp2_fresh = cp2
                    else:
                        cp0 = float((1 + cge_one) / (p_used + 1))
                        cp2 = float((1 + cge_two) / (p_used + 1))
                        # Independent fresh-seed B=100,000 sign-flip check on output two-sided p-values
                        # Exact identity: sum_i (1 - 2*m_i)*d_i == sum(d) - 2*(m @ d), exact in IEEE-754 float64 (|m@d| < 10^7 << 2^53)
                        if ckey != "input" and (e == "S" or sc in XFULL):
                            fg = fresh_rng_for("fresh_two_sided", ckey, key)
                            d_vec = (cb - ca).astype(np.float64)
                            d_sum = int((cb - ca).sum())
                            f_ge = 0
                            chunk_sz = 10000
                            for _ in range(B_FRESH // chunk_sz):
                                f_masks = fg.integers(0, 2, size=(chunk_sz, n), dtype=np.int8)
                                md = np.rint(f_masks.astype(np.float64) @ d_vec).astype(np.int64)
                                f_diffs = d_sum - 2 * md
                                f_ge += int(np.sum(np.abs(f_diffs) >= obs_abs))
                            cp2_fresh = float((1 + f_ge) / (B_FRESH + 1))
                            p_bar = 0.5 * (cp2 + cp2_fresh)
                            se = math.sqrt(max(1e-9, p_bar * (1.0 - p_bar)) * (1.0 / B_PERM + 1.0 / B_FRESH))
                            z = abs(cp2 - cp2_fresh) / se
                            max_fresh_mc_z = max(max_fresh_mc_z, z)
                            fresh_mc_checks += 1
                            assert z < 4.0, f"Unexpected MC divergence on {(m, sc, pair, ckey)}: {cp2} vs {cp2_fresh} (z={z})"
                        else:
                            cp2_fresh = None

                    cidx = rng_for("boot_comp", s_comp, key).integers(0, n, size=(B_BOOT, n))
                    cba, cbb = ca[cidx].sum(1), cb[cidx].sum(1)
                    vb = cbb > 0
                    bu = int(vb.sum())
                    cba_v, cbb_v = cba[vb], cbb[vb]
                    clo = 100.0 * float(np.quantile(1.0 - cba_v.astype(float) / cbb_v.astype(float), 0.05))
                    cp_thrs = {}
                    cp_two_eq_thrs = {}
                    for thr_int, _thr in THRESHOLDS:
                        km = 100 - thr_int
                        pgt = float((1 + int(np.sum(km * cbb_v <= 100 * cba_v))) / (bu + 1))
                        plt = float((1 + int(np.sum(km * cbb_v >= 100 * cba_v))) / (bu + 1))
                        cp_thrs[thr_int] = pgt
                        cp_two_eq_thrs[thr_int] = float(min(1.0, 2.0 * min(pgt, plt)))

                    comp_tests[(m, sc, pair, ckey)] = {
                        "defined": True,
                        "n": n,
                        "sumA": csa,
                        "sumB": csb,
                        "perm_kind": p_kind,
                        "perm_draws": p_used,
                        "perm_two_exceed": cge_two,
                        "p0": cp0,
                        "p2": cp2,
                        "p2_fresh_100k": cp2_fresh,
                        "p10": cp_thrs[10],
                        "p15": cp_thrs[15],
                        "p20": cp_thrs[20],
                        "p_two_eq_thr": cp_two_eq_thrs,
                        "lo95": clo,
                    }

    # Independent computation of the All-cases n-weighted summary row directly from per-case CSVs
    summary_acc_gt = {}  # (mode, rule) -> dict
    summary_tok_gt = {}  # mode -> dict
    for m in MODES:
        dm = df[df.thinking_mode == m]
        dm_c = df_c[df_c.thinking_mode == m]
        for rule in RULES:
            s_acc: dict = {"n_all": len(dm), "arms": {}, "cmp": {}}
            for a in ARMS:
                sub_a = dm if a in ("U", "S") else dm[dm.category.isin(XFULL)]
                mask = (sub_a[f"finished_{a}"] == 1) if rule == "all_ids" else ((sub_a[f"finished_{a}"] == 1) & (sub_a.finished_U == 1))
                sa = sub_a[mask]
                ca = int(sa[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].sum())
                na = len(sa)
                pooled_pct = 100.0 * ca / na
                inc_cats = CATS if a in ("U", "S") else [c for c in CATS if c in XFULL]
                w_num = sum(raw_acc[(m, c, rule)][f"n_{a}"] * raw_acc[(m, c, rule)][f"acc_{a}"] for c in inc_cats)
                w_den = sum(raw_acc[(m, c, rule)][f"n_{a}"] for c in inc_cats)
                assert w_den == na and abs(pooled_pct - (w_num / w_den)) < 1e-12
                s_acc["arms"][a] = {"sets": len(inc_cats), "n": na, "c": ca, "acc": pooled_pct}
            for e in EDITORS:
                pair = f"{e} vs U"
                inc_cats = CATS if e == "S" else [c for c in CATS if c in XFULL]
                w_den = sum(acc_vs_u[(m, c, rule, pair)]["n"] for c in inc_cats)
                w_p = sum(acc_vs_u[(m, c, rule, pair)]["n"] * acc_vs_u[(m, c, rule, pair)]["p"] for c in inc_cats) / w_den
                s_acc["cmp"][pair] = {"sets": len(inc_cats), "n": w_den, "w_p": float(w_p)}
            summary_acc_gt[(m, rule)] = s_acc

        s_tok: dict = {"n_all": len(dm), "raw": {}, "cmp": {}}
        for a in ARMS:
            inc_cats = CATS if a in ("U", "S") else [c for c in CATS if c in XFULL]
            sub_a = dm if a in ("U", "S") else dm[dm.category.isin(XFULL)]
            sub_ca = dm_c if a in ("U", "S") else dm_c[dm_c.category.isin(XFULL)]
            mask = (sub_a[f"finished_{a}"] == 1) & (sub_a.finished_U == 1)
            sca = sub_ca[mask.to_numpy()]
            na = len(sca)
            ad = {"sets": len(inc_cats), "n": na}
            for k, col in (
                ("input", f"input_tokens_{a}"),
                ("reasoning", f"reasoning_tokens_{a}"),
                ("sole_output", f"sole_output_tokens_{a}"),
                ("consolidated_output", f"consolidated_output_tokens_{a}"),
                ("total", f"total_tokens_{a}"),
            ):
                psum = int(sca[col].sum())
                assert psum == sum(raw_tok[(m, c)][f"{k}_{a}"] for c in inc_cats)
                ad[k] = psum
                ad[f"{k}_per_case"] = float(psum / na)
            assert ad["consolidated_output"] == ad["reasoning"] + ad["sole_output"]
            assert ad["total"] == ad["input"] + ad["consolidated_output"]
            s_tok["raw"][a] = ad

        for e in EDITORS:
            pair = f"{e} vs U"
            inc_cats = CATS if e == "S" else [c for c in CATS if c in XFULL]
            n_in = sum(comp_tests[(m, c, pair, "input")]["n"] for c in inc_cats)
            in_d = {
                "sets": len(inc_cats),
                "n": n_in,
                "p0": float(sum(comp_tests[(m, c, pair, "input")]["n"] * comp_tests[(m, c, pair, "input")]["p0"] for c in inc_cats) / n_in),
                "p10": float(sum(comp_tests[(m, c, pair, "input")]["n"] * comp_tests[(m, c, pair, "input")]["p10"] for c in inc_cats) / n_in),
                "p15": float(sum(comp_tests[(m, c, pair, "input")]["n"] * comp_tests[(m, c, pair, "input")]["p15"] for c in inc_cats) / n_in),
                "p20": float(sum(comp_tests[(m, c, pair, "input")]["n"] * comp_tests[(m, c, pair, "input")]["p20"] for c in inc_cats) / n_in),
                "lo95": float(sum(comp_tests[(m, c, pair, "input")]["n"] * comp_tests[(m, c, pair, "input")]["lo95"] for c in inc_cats) / n_in),
            }
            out_d = {}
            for okey in OUTPUT_COMP_KEYS:
                def_cats = [c for c in inc_cats if comp_tests[(m, c, pair, okey)]["defined"]]
                if not def_cats:
                    out_d[okey] = {"defined": False, "sets": 0, "n": 0, "p2": None}
                else:
                    no = sum(comp_tests[(m, c, pair, okey)]["n"] for c in def_cats)
                    wp2 = float(sum(comp_tests[(m, c, pair, okey)]["n"] * comp_tests[(m, c, pair, okey)]["p2"] for c in def_cats) / no)
                    out_d[okey] = {"defined": True, "sets": len(def_cats), "n": no, "p2": wp2}
            s_tok["cmp"][pair] = {"input": in_d, "output": out_d}
        summary_tok_gt[m] = s_tok

    return {
        "raw_acc": raw_acc,
        "acc_vs_u": acc_vs_u,
        "raw_tok": raw_tok,
        "comp_tests": comp_tests,
        "summary_acc": summary_acc_gt,
        "summary_tok": summary_tok_gt,
        "fresh_mc_checks": fresh_mc_checks,
        "max_fresh_mc_z": max_fresh_mc_z,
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
      const pageH1 = document.querySelector(".head h1");
      const pageBtn = pageH1 ? pageH1.querySelector(".info-btn") : null;
      const subThs = Array.from(document.querySelectorAll("table.mx thead tr.sub th")).map((t) => {
        const ib = t.querySelector(".info-btn");
        return {
          secId: t.getAttribute("data-sec-id") || "",
          text: t.innerText.trim(),
          hasInfoIcon: !!ib && !!ib.querySelector("svg"),
          infoTip: ib ? (ib.getAttribute("title") || "") : "",
          dataTip: ib ? (ib.getAttribute("data-tip") || "") : "",
          hasMinIcon: !!t.querySelector("button.sec-min"),
        };
      });
      const sub2Ths = Array.from(document.querySelectorAll("table.mx thead tr.sub2 th")).map((t) => ({
        cls: t.className,
        colspan: Number(t.getAttribute("colspan") || "1"),
        rowspan: Number(t.getAttribute("rowspan") || "1"),
        text: t.innerText.trim(),
      }));
      const sub3Ths = Array.from(document.querySelectorAll("table.mx thead tr.sub3 th")).map((t) => ({
        cls: t.className,
        text: t.innerText.trim(),
      }));
      const firstRow = document.querySelector("table.mx tbody tr");
      const lastThBottom = ths.length ? Math.max(...ths.map((t) => t.getBoundingClientRect().bottom)) : 0;
      const firstRowTop = firstRow ? firstRow.getBoundingClientRect().top : 0;
      const headerOverlap = firstRow ? (firstRowTop < lastThBottom - 0.5) : false;
      const rows = Array.from(document.querySelectorAll("table.mx tbody tr"));
      return {
        headerOverlap,
        pageHeading: {
          text: pageH1 ? pageH1.innerText.trim() : "",
          hasInfoIcon: !!pageBtn && !!pageBtn.querySelector("svg"),
          infoTip: pageBtn ? (pageBtn.getAttribute("title") || "") : "",
        },
        subThs,
        sub2Ths,
        sub3Ths,
        rows: rows.map((tr) =>
          Array.from(tr.querySelectorAll("td")).map((td) => {
            const vEl = td.querySelector(".v");
            const tagEl = td.querySelector(".sum-tag");
            const lblEl = td.querySelector(".sum-lbl");
            const subEl = td.querySelector(".sum-sub");
            return {
              rowKind: tr.getAttribute("data-row") || "set",
              rowCls: tr.className || "",
              text: td.textContent.trim(),
              valText: vEl ? vEl.textContent.trim() : td.textContent.trim(),
              tagText: tagEl ? tagEl.textContent.trim() : "",
              lblText: lblEl ? lblEl.textContent.trim() : "",
              subText: subEl ? subEl.textContent.trim() : "",
              cls: td.className,
              title: td.getAttribute("title") || "",
            };
          })
        ),
      };
    }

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
      '[data-view="overview"]',
      '[data-view="indep"]',
      '[data-view="results"]',
      '[data-view="svx"]',
      '[data-act="indepMetric"]',
      '[data-act="expX"]',
      '[data-act="expSX"]',
      '[data-act="tokview"]',
      '[data-act="thrbasis"]',
    ].filter((s) => document.querySelector(s) !== null);

    clickSel('.rail [data-view="methods"]');
    const methodsText = document.getElementById("main").innerText;
    const methodsH1 = document.querySelector(".head h1");
    const methodsBtn = methodsH1 ? methodsH1.querySelector(".info-btn") : null;
    const methodsHeading = {
      text: methodsH1 ? methodsH1.innerText.trim() : "",
      hasInfoIcon: !!methodsBtn && !!methodsBtn.querySelector("svg"),
      infoTip: methodsBtn ? (methodsBtn.getAttribute("title") || "") : "",
    };

    // 1. Token save states
    const tokens = {};
    clickSel('.rail [data-view="tokens"]');
    for (const m of ["on", "off", "side"]) {
      clickSel(`[data-act="mode"][data-value="${m}"]`);
      tokens[m] = dumpTable();
    }

    // Test collapse & circle-plus expand on all 7 Token save sections
    clickSel(`[data-act="mode"][data-value="on"]`);
    const tokSecIds = Array.from(document.querySelectorAll("table.mx thead th[data-sec-id]")).map((t) => t.getAttribute("data-sec-id"));
    const collapseChecks = [];
    for (const sid of tokSecIds) {
      clickSel(`button.sec-min[data-sec="${sid}"]`);
      const thCol = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`);
      const expBtn = document.querySelector(`button.sec-exp[data-sec="${sid}"]`);
      const widthOn = thCol ? thCol.getBoundingClientRect().width : 999;
      clickSel(`[data-act="mode"][data-value="off"]`);
      const survivedOff = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`) !== null;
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

    // 3. Test hover / focus popover #tip-pop on all major section headings across Token save, Accuracy, and Data & methods
    const hoverPopChecks = [];
    for (const vw of ["tokens", "accuracy", "methods"]) {
      clickSel(`.rail [data-view="${vw}"]`);
      if (vw !== "methods") clickSel(`[data-act="mode"][data-value="on"]`);
      const btns = Array.from(document.querySelectorAll(".info-btn"));
      btns.forEach((btn, idx) => {
        btn.scrollIntoView({ inline: "center", block: "nearest" });
        btn.dispatchEvent(new MouseEvent("mouseover", { bubbles: true }));
        const pop = document.getElementById("tip-pop");
        const r = pop.getBoundingClientRect();
        hoverPopChecks.push({
          view: vw,
          index: idx,
          hidden: pop.hidden,
          matchesTitle: pop.textContent === btn.getAttribute("title"),
          inViewport: r.left >= 0 && r.top >= 0 && r.right <= window.innerWidth && r.bottom <= window.innerHeight,
        });
        btn.dispatchEvent(new MouseEvent("mouseout", { bubbles: true, relatedTarget: document.body }));
      });
    }

    return {
      railGroups,
      initialActiveView,
      removedSelectorsPresent,
      methodsText,
      methodsHeading,
      tokens,
      tokensAfterRestore,
      accuracy,
      collapseChecks,
      hoverPopChecks,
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


def check_hypothesis_tooltip(tip: str, require_one_tailed: bool = False, require_two_tailed: bool = False) -> None:
    low = tip.lower()
    assert "h0:" in low and "h1:" in low, f"Missing H0/H1 in tooltip: {tip}"
    assert "0.05" in low, f"Missing 0.05 decision level in tooltip: {tip}"
    if require_one_tailed:
        assert "one-tailed" in low, f"Missing one-tailed in tooltip: {tip}"
    if require_two_tailed:
        assert "two-tailed" in low, f"Missing two-tailed in tooltip: {tip}"


def audit_rendered_dom(dom: dict, gt: dict) -> dict:
    assert dom["errors"] == [], f"Console/page errors: {dom['errors']}"
    assert dom["removedSelectorsPresent"] == [], f"Removed controls/views still present: {dom['removedSelectorsPresent']}"
    assert dom["initialActiveView"] == "tokens", f"Expected initial view 'tokens', got {dom['initialActiveView']}"

    # 1. Confirm Overview, Exploratory analysis, and Independence are gone from navigation
    expected_rail = [
        {"group": "RESULTS", "items": [
            {"view": "tokens", "label": "Token save"},
            {"view": "accuracy", "label": "Accuracy"},
        ]},
        {"group": "REFERENCE", "items": [
            {"view": "methods", "label": "Data & methods"},
        ]},
    ]
    assert dom["railGroups"] == expected_rail, f"Navigation mismatch: {dom['railGroups']}"

    # 2. Confirm Data & methods prose does not describe Overview/Independence as views or add disclaimer walls
    mtxt = dom["methodsText"]
    for forbidden in [
        "Overview", "Exploratory analysis", "Independence", "S vs X",
        "NOT OEP", "NOT READY", "OFFICIAL RESULTS", "Personal study", "not a product",
    ]:
        assert forbidden.lower() not in mtxt.lower(), f"Forbidden/removed view text in Data & methods: {forbidden}"
    assert "+22.0k input tok/case (+13.6%, p = 0.0003)" in mtxt
    assert "+10.1k input tok/case (+9.7%, p <0.0001)" in mtxt
    assert dom["methodsHeading"]["hasInfoIcon"] and len(dom["methodsHeading"]["infoTip"]) > 30

    # 3. Confirm hover popover tooltip checks (8 on Token save + 3 on Accuracy + 1 on Data & methods = 12)
    assert len(dom["hoverPopChecks"]) == 12, f"Expected 12 hover checks, got {len(dom['hoverPopChecks'])}"
    for hc in dom["hoverPopChecks"]:
        assert not hc["hidden"] and hc["matchesTitle"] and hc["inViewport"], f"Hover tooltip check failed: {hc}"

    # 4. Confirm collapse controls across all 9 unique major table sections (7 Token save + 2 Accuracy)
    assert len(dom["collapseChecks"]) == 9, f"Expected 9 collapse checks, got {len(dom['collapseChecks'])}"
    for cc in dom["collapseChecks"]:
        assert cc["collapsedOk"] and cc["survivedOff"] and cc["restored"], f"Collapse check failed: {cc}"
        assert cc["widthOn"] <= 34.0, f"Collapsed section too wide: {cc}"
    assert dom["tokens"]["on"]["rows"] == dom["tokensAfterRestore"]["rows"], "Expand after minimize altered table cells!"

    mismatches = []
    counts = defaultdict(int)
    overlaps = 0
    heading_tooltips_checked = 1  # Data & methods page heading already checked above

    # 5. Audit Token save views (on, off, side)
    for m_sel, tbl in dom["tokens"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        modes = ["on", "off"] if m_sel == "side" else [m_sel]

        # Page heading tooltip check
        ph = tbl["pageHeading"]
        assert ph["hasInfoIcon"], f"Missing info icon on Token save page heading ({m_sel})"
        check_hypothesis_tooltip(ph["infoTip"], require_one_tailed=True, require_two_tailed=True)
        heading_tooltips_checked += 1

        # Confirm 7 major table sections per mode, no Total-token section, and tooltips on every section
        assert len(tbl["subThs"]) == 7 * len(modes)
        for idx, sh in enumerate(tbl["subThs"]):
            assert sh["hasInfoIcon"] and sh["hasMinIcon"] and sh["infoTip"] == sh["dataTip"]
            assert "total" not in sh["text"].lower(), f"Total-token section still displayed: {sh['text']}"
            local_idx = idx % 7
            if local_idx < 4:
                assert sh["text"].startswith("Raw token use · ")
                assert "input" in sh["infoTip"].lower() and "output" in sh["infoTip"].lower()
            else:
                check_hypothesis_tooltip(sh["infoTip"], require_one_tailed=True, require_two_tailed=True)
                assert "h0: no token save" in sh["infoTip"].lower()
                assert "h1: token save" in sh["infoTip"].lower()
                assert "h0: token use is the same" in sh["infoTip"].lower()
                assert "h1: token use is not the same" in sh["infoTip"].lower()
            heading_tooltips_checked += 1

        # Confirm Input & Output visual grouping headers in tr.sub2 (4 raw + 3 test = 7 Input + 7 Output per mode)
        assert len(tbl["sub2Ths"]) == 14 * len(modes)
        for g_idx in range(len(modes)):
            base = g_idx * 14
            # 4 raw sections: Input (rowspan=2, colspan=1) + Output (colspan=3, out-grp-th)
            for r_arm in range(4):
                in_h = tbl["sub2Ths"][base + 2 * r_arm]
                out_h = tbl["sub2Ths"][base + 2 * r_arm + 1]
                assert in_h["text"] == "Input" and in_h["rowspan"] == 2 and in_h["colspan"] == 1
                assert out_h["text"] == "Output" and out_h["colspan"] == 3 and "out-grp-th" in out_h["cls"]
            # 3 test sections: Input (colspan=5, H0/H1 1-tailed) + Output (colspan=3, out-grp-th, H0/H1 2-tailed)
            for e_i in range(3):
                in_th = tbl["sub2Ths"][base + 8 + 2 * e_i]
                out_th = tbl["sub2Ths"][base + 8 + 2 * e_i + 1]
                assert in_th["colspan"] == 5
                assert "h0: no token save" in in_th["text"].lower() and "h1: token save" in in_th["text"].lower()
                assert out_th["colspan"] == 3 and "out-grp-th" in out_th["cls"]
                assert "h0: token use is the same" in out_th["text"].lower() and "h1: token use is not the same" in out_th["text"].lower()

        assert len(tbl["rows"]) == len(CATS) + 1, f"Expected 15 rows on Token save ({m_sel}), got {len(tbl['rows'])}"
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc and row[0]["rowKind"] == "set"
            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rt = gt["raw_tok"][(m, sc)]
                # 4 Raw token arm sections (U, S, X, SX), 4 cols each
                for arm in ARMS:
                    if arm in ("X", "SX") and not x_ok:
                        for k_idx in range(4):
                            cell = row[col]
                            if "na" not in cell["cls"] or cell["text"] != "":
                                mismatches.append(("tok_raw_x_na", m_sel, sc, m, arm, cell))
                            if (k_idx == 1) != ("out-first" in cell["cls"]):
                                mismatches.append(("tok_raw_na_outfirst", m_sel, sc, m, arm, cell))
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

                # 3 Hypothesis comparison sections (S vs U, X vs U, SX vs U): 5 Input cols + 3 Output cols = 8 cols each
                for e in EDITORS:
                    pair = f"{e} vs U"
                    if e in ("X", "SX") and not x_ok:
                        for k_idx in range(8):
                            cell = row[col]
                            if "na" not in cell["cls"] or cell["text"] != "":
                                mismatches.append(("tok_cmp_x_na", m_sel, sc, m, pair, k_idx, cell))
                            if (k_idx == 5) != ("out-first" in cell["cls"]):
                                mismatches.append(("tok_cmp_na_outfirst", m_sel, sc, m, pair, k_idx, cell))
                            if k_idx < 5:
                                counts["tokens_input_x_na_cells"] += 1
                            else:
                                counts["tokens_output_x_na_cells"] += 1
                            col += 1
                        continue

                    # Input 5 columns
                    cin = gt["comp_tests"][(m, sc, pair, "input")]
                    exp_5 = [
                        (fmt_p(cin["p0"]), cin["p0"] < 0.05, False, "p0"),
                        (fmt_p(cin["p10"]), cin["p10"] < 0.05, False, "p10"),
                        (fmt_p(cin["p15"]), cin["p15"] < 0.05, False, "p15"),
                        (fmt_p(cin["p20"]), cin["p20"] < 0.05, False, "p20"),
                        (fmt_signed_pct(cin["lo95"]), False, True, "lo95"),
                    ]
                    for exp_txt, exp_sig, is_bnd, kind in exp_5:
                        cell = row[col]
                        has_sig = "sig" in cell["cls"]
                        has_bnd = "bnd" in cell["cls"]
                        if cell["text"] != exp_txt or has_sig != exp_sig or has_bnd != is_bnd:
                            mismatches.append(("tok_input_val", m_sel, sc, m, pair, kind, cell, exp_txt, exp_sig))
                        if f"thinking-{m}" not in cell["title"] or "pairing = both_finished" not in cell["title"]:
                            mismatches.append(("tok_input_tip", m_sel, sc, m, pair, kind, cell["title"]))
                        if is_bnd:
                            counts["tokens_input_bound_numeric_cells"] += 1
                        else:
                            counts["tokens_input_pvalue_numeric_cells"] += 1
                        col += 1

                    # Output 3 columns (two-sided paired sign-flip p-values)
                    for o_idx, okey in enumerate(OUTPUT_COMP_KEYS):
                        cout = gt["comp_tests"][(m, sc, pair, okey)]
                        cell = row[col]
                        if not cout["defined"]:
                            if "na" not in cell["cls"] or cell["text"] != "":
                                mismatches.append(("tok_output_zero_na", m_sel, sc, m, pair, okey, cell))
                            counts["tokens_output_zero_ctrl_na_cells"] += 1
                            col += 1
                            continue
                        exp_txt = fmt_p(cout["p2"])
                        exp_sig = cout["p2"] < 0.05
                        if cell["text"] != exp_txt or (("sig" in cell["cls"]) != exp_sig):
                            mismatches.append(("tok_output_val", m_sel, sc, m, pair, okey, cell, exp_txt, exp_sig))
                        if "out-cell" not in cell["cls"] or ((o_idx == 0) != ("out-first" in cell["cls"])):
                            mismatches.append(("tok_output_cls", m_sel, sc, m, pair, okey, cell["cls"]))
                        if f"thinking-{m}" not in cell["title"] or "pairing = both_finished" not in cell["title"] or "2-tailed" not in cell["title"]:
                            mismatches.append(("tok_output_tip", m_sel, sc, m, pair, okey, cell["title"]))
                        counts["tokens_output_pvalue_numeric_cells"] += 1
                        col += 1
            assert col == len(row), f"Token save col mismatch on {m_sel} {sc}: {col} != {len(row)}"

        # Audit Token save All-cases summary row (row index 14)
        srow = tbl["rows"][len(CATS)]
        assert srow[0]["rowKind"] == "summary" and "sum-row" in srow[0]["rowCls"]
        assert srow[0]["lblText"] == "All cases" and "2 sets" in srow[0]["subText"] and "n=310" in srow[0]["subText"]
        scol = 1
        for m in modes:
            st = gt["summary_tok"][m]
            for arm in ARMS:
                ad = st["raw"][arm]
                exp_tag = "2 sets · n=310" if arm in ("X", "SX") else "pooled · n=3,127"
                parsed_sum = {}
                for k_idx, k in enumerate(DISPLAYED_RAW_TOK_KEYS):
                    cell = srow[scol]
                    exp_s = fmt_int(ad[k])
                    is_out = k_idx >= 1
                    if cell["valText"] != exp_s or cell["tagText"] != exp_tag:
                        mismatches.append(("tok_sum_raw", m_sel, m, arm, k, cell, exp_s, exp_tag))
                    if ("out-cell" in cell["cls"]) != is_out:
                        mismatches.append(("tok_sum_raw_cls", m_sel, m, arm, k, cell["cls"]))
                    if arm in ("X", "SX") and ("memory_kv & memory_vector" not in cell["title"] or "12 NA sets excluded" not in cell["title"]):
                        mismatches.append(("tok_sum_raw_xtip", m_sel, m, arm, k, cell["title"]))
                    parsed_sum[k] = int(cell["valText"].replace(",", ""))
                    counts["summary_tokens_raw_numeric_cells"] += 1
                    scol += 1
                if parsed_sum["consolidated_output"] != parsed_sum["reasoning"] + parsed_sum["sole_output"]:
                    mismatches.append(("tok_sum_dom_out_additivity", m_sel, m, arm, parsed_sum))
                counts["tokens_dom_out_additivity_checks"] += 1

            for e in EDITORS:
                pair = f"{e} vs U"
                in_d = st["cmp"][pair]["input"]
                out_d = st["cmp"][pair]["output"]
                exp_tag = "n-wt · n=310" if e in ("X", "SX") else "n-wt avg"
                exp_in5 = [
                    (fmt_p(in_d["p0"]), False, "p0"),
                    (fmt_p(in_d["p10"]), False, "p10"),
                    (fmt_p(in_d["p15"]), False, "p15"),
                    (fmt_p(in_d["p20"]), False, "p20"),
                    (fmt_signed_pct(in_d["lo95"]), True, "lo95"),
                ]
                for exp_txt, is_bnd, kind in exp_in5:
                    cell = srow[scol]
                    if (
                        cell["valText"] != exp_txt
                        or cell["tagText"] != exp_tag
                        or ("bnd" in cell["cls"]) != is_bnd
                        or ("sig" in cell["cls"])
                    ):
                        mismatches.append(("tok_sum_input", m_sel, m, pair, kind, cell, exp_txt, exp_tag))
                    if "n-weighted average" not in cell["title"] or "not a new pooled hypothesis test" not in cell["title"]:
                        mismatches.append(("tok_sum_input_tip", m_sel, m, pair, kind, cell["title"]))
                    if e in ("X", "SX") and "memory_kv & memory_vector" not in cell["title"]:
                        mismatches.append(("tok_sum_input_xtip", m_sel, m, pair, kind, cell["title"]))
                    if is_bnd:
                        counts["summary_tokens_input_bound_numeric_cells"] += 1
                    else:
                        counts["summary_tokens_input_pvalue_numeric_cells"] += 1
                    scol += 1

                for o_idx, okey in enumerate(OUTPUT_COMP_KEYS):
                    od = out_d[okey]
                    cell = srow[scol]
                    if not od["defined"]:
                        if "na" not in cell["cls"] or cell["text"] != "":
                            mismatches.append(("tok_sum_output_na", m_sel, m, pair, okey, cell))
                        counts["summary_tokens_output_na_cells"] += 1
                        scol += 1
                        continue
                    exp_txt = fmt_p(od["p2"])
                    if (
                        cell["valText"] != exp_txt
                        or cell["tagText"] != exp_tag
                        or ("sig" in cell["cls"])
                        or "out-cell" not in cell["cls"]
                        or ((o_idx == 0) != ("out-first" in cell["cls"]))
                    ):
                        mismatches.append(("tok_sum_output", m_sel, m, pair, okey, cell, exp_txt, exp_tag))
                    if "n-weighted average" not in cell["title"] or "not a new pooled hypothesis test" not in cell["title"]:
                        mismatches.append(("tok_sum_output_tip", m_sel, m, pair, okey, cell["title"]))
                    counts["summary_tokens_output_pvalue_numeric_cells"] += 1
                    scol += 1
        assert scol == len(srow), f"Token save summary col mismatch on {m_sel}: {scol} != {len(srow)}"

    # 6. Audit Accuracy views (3 modes * 3 pairing options = 9 states)
    for key, tbl in dom["accuracy"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        ph = tbl["pageHeading"]
        assert ph["hasInfoIcon"], f"Missing info icon on Accuracy page heading ({key})"
        check_hypothesis_tooltip(ph["infoTip"], require_two_tailed=True)
        heading_tooltips_checked += 1

        m_sel, p_sel = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        assert len(tbl["subThs"]) == 2 * len(modes)
        for idx, sh in enumerate(tbl["subThs"]):
            assert sh["hasInfoIcon"] and sh["hasMinIcon"] and sh["infoTip"] == sh["dataTip"]
            if idx % 2 == 0:
                assert sh["text"].startswith("Raw accuracy")
            else:
                low_h = sh["text"].lower()
                assert "h0: no difference in accuracy" in low_h
                assert "h1: difference in accuracy" in low_h
                assert "two-tailed" in low_h and "0.05" in low_h
                check_hypothesis_tooltip(sh["infoTip"], require_two_tailed=True)
                assert "h0: no difference in accuracy" in sh["infoTip"].lower()
                assert "h1: difference in accuracy" in sh["infoTip"].lower()
            heading_tooltips_checked += 1

        assert len(tbl["rows"]) == len(CATS) + 1, f"Expected 15 rows on Accuracy ({key}), got {len(tbl['rows'])}"
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc and row[0]["rowKind"] == "set"
            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                ra = gt["raw_acc"][(m, sc, rule)]
                if row[col]["text"] != str(ra["n_U"]):
                    mismatches.append(("acc_n", key, sc, m, row[col]["text"], str(ra["n_U"])))
                counts["accuracy_n_cells"] += 1
                col += 1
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

        # Audit Accuracy All-cases summary row (row index 14)
        srow = tbl["rows"][len(CATS)]
        assert srow[0]["rowKind"] == "summary" and "sum-row" in srow[0]["rowCls"]
        assert srow[0]["lblText"] == "All cases" and "2 sets" in srow[0]["subText"] and "n=310" in srow[0]["subText"]
        scol = 1
        for m in modes:
            rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
            sa = gt["summary_acc"][(m, rule)]
            ncell = srow[scol]
            if ncell["valText"] != fmt_int(sa["n_all"]) or ncell["tagText"] != "14 sets":
                mismatches.append(("acc_sum_n", key, m, ncell, fmt_int(sa["n_all"])))
            counts["summary_accuracy_n_cells"] += 1
            scol += 1
            for arm in ARMS:
                cell = srow[scol]
                ad = sa["arms"][arm]
                exp_txt = fmt_pct(ad["acc"])
                exp_tag = "2 sets · n=310" if arm in ("X", "SX") else "pooled · n=3,127"
                if cell["valText"] != exp_txt or cell["tagText"] != exp_tag or f"pairing = {rule}" not in cell["title"]:
                    mismatches.append(("acc_sum_raw", key, m, arm, cell, exp_txt, exp_tag))
                if arm in ("X", "SX") and ("memory_kv & memory_vector" not in cell["title"] or "12 NA sets excluded" not in cell["title"]):
                    mismatches.append(("acc_sum_raw_xtip", key, m, arm, cell["title"]))
                counts["summary_accuracy_raw_numeric_cells"] += 1
                scol += 1
            for e in EDITORS:
                pair = f"{e} vs U"
                cell = srow[scol]
                cd = sa["cmp"][pair]
                exp_txt = fmt_p(cd["w_p"])
                exp_tag = "n-wt · n=310" if e in ("X", "SX") else "n-wt avg"
                if cell["valText"] != exp_txt or cell["tagText"] != exp_tag or ("sig" in cell["cls"]):
                    mismatches.append(("acc_sum_cmp", key, m, pair, cell, exp_txt, exp_tag))
                if "n-weighted average" not in cell["title"] or "not a new pooled hypothesis test" not in cell["title"]:
                    mismatches.append(("acc_sum_cmp_tip", key, m, pair, cell["title"]))
                if e in ("X", "SX") and "memory_kv & memory_vector" not in cell["title"]:
                    mismatches.append(("acc_sum_cmp_xtip", key, m, pair, cell["title"]))
                counts["summary_accuracy_pvalue_numeric_cells"] += 1
                scol += 1
        assert scol == len(srow), f"Accuracy summary col mismatch on {key}: {scol} != {len(srow)}"

    total_numeric = sum(v for k, v in counts.items() if k.endswith("_numeric_cells") or k.endswith("_n_cells"))
    total_na = sum(v for k, v in counts.items() if k.endswith("_na_cells"))

    return {
        "states_swept": len(dom["tokens"]) + len(dom["accuracy"]),
        "collapse_sections_tested": len(dom["collapseChecks"]),
        "hover_popovers_tested": len(dom["hoverPopChecks"]),
        "heading_tooltips_checked_across_states": heading_tooltips_checked,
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

    # Confirm retained non-displayed datasets remain intact in #packet
    ds = pkt["datasets"]
    assert len(ds["independence_tokens"]["records"]) == 4
    assert len(ds["independence_component_tokens"]["records"]) == 16
    assert len(ds["independence_accuracy_multiplicative"]["records"]) == 8
    assert len(ds["token_vs_control"]["records"]) == 84
    assert len(ds["token_threshold_tests"]["records"]) == 252
    assert len(ds["token_pre_payload_threshold_tests"]["records"]) == 252
    assert len(ds["output_component_two_sided_vs_control"]["records"]) == 252
    assert len(ds["summary_accuracy"]["records"]) == 4
    assert len(ds["summary_tokens"]["records"]) == 2

    pkt_mismatches = []
    pkt_checked = 0
    reused_eq_thr_violations = 0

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

    for r in ds["component_token_vs_control"]["records"]:
        ct = gt["comp_tests"][(r["thinking_mode"], r["scope"], r["pair"], r["component"])]
        pkt_checked += 2
        if r["ratio_defined"] != ct["defined"]:
            pkt_mismatches.append(("comp_vs_ctrl_def", r["thinking_mode"], r["scope"], r["pair"], r["component"]))
        elif ct["defined"]:
            if (
                abs(r["p_perm_one_sided_saving_gt_0"] - ct["p0"]) > 1e-14
                or abs(r["p_perm_two_sided"] - ct["p2"]) > 1e-14
                or abs(r["boot_lower_95_one_sided_pct"] - ct["lo95"]) > 1e-12
            ):
                pkt_mismatches.append(("comp_vs_ctrl_val", r["thinking_mode"], r["scope"], r["pair"], r["component"]))
        else:
            if (
                r["p_perm_one_sided_saving_gt_0"] is not None
                or r["p_perm_two_sided"] is not None
                or r["boot_lower_95_one_sided_pct"] is not None
            ):
                pkt_mismatches.append(("comp_vs_ctrl_na", r["thinking_mode"], r["scope"], r["pair"], r["component"]))

    for r in ds["component_token_threshold_tests"]["records"]:
        ct = gt["comp_tests"][(r["thinking_mode"], r["scope"], r["pair"], r["component"])]
        tkey = f"p{int(round(r['threshold_pct']))}"
        pkt_checked += 1
        if ct["defined"]:
            if abs(r["p_one_sided_gt_threshold"] - ct[tkey]) > 1e-14:
                pkt_mismatches.append(("comp_thr_val", r["thinking_mode"], r["scope"], r["pair"], r["component"], tkey))
        else:
            if r["p_one_sided_gt_threshold"] is not None:
                pkt_mismatches.append(("comp_thr_na", r["thinking_mode"], r["scope"], r["pair"], r["component"], tkey))

    for r in ds["output_component_two_sided_vs_control"]["records"]:
        ct = gt["comp_tests"][(r["thinking_mode"], r["scope"], r["pair"], r["component"])]
        pkt_checked += 1
        assert r["hypothesis_h0"] == "token use is the same"
        assert r["hypothesis_h1"] == "token use is not the same"
        assert r["tail"] == "two-tailed" and r["decision_level"] == 0.05
        if r["component_defined"] != ct["defined"]:
            pkt_mismatches.append(("out_two_def", r["thinking_mode"], r["scope"], r["pair"], r["component"]))
        elif ct["defined"]:
            if abs(r["p_perm_two_sided"] - ct["p2"]) > 1e-14:
                pkt_mismatches.append(("out_two_val", r["thinking_mode"], r["scope"], r["pair"], r["component"]))
            # Confirm p_two_sided_equal_threshold (10/15/20%) was NOT reused for output two-sided test
            if all(abs(r["p_perm_two_sided"] - ct["p_two_eq_thr"][t]) < 1e-12 for t in (10, 15, 20)) and ct["p2"] < 0.99:
                reused_eq_thr_violations += 1
        else:
            if r["p_perm_two_sided"] is not None:
                pkt_mismatches.append(("out_two_na", r["thinking_mode"], r["scope"], r["pair"], r["component"]))

    for r in ds["summary_accuracy"]["records"]:
        sa = gt["summary_acc"][(r["thinking_mode"], r["pairing_rule"])]
        assert r["n_all_sets"] == sa["n_all"] == 3127
        for a in ARMS:
            pkt_checked += 2
            ad = r["arms"][a]
            exp_a = sa["arms"][a]
            if (
                ad["defined_sets"] != exp_a["sets"]
                or ad["n"] != exp_a["n"]
                or ad["correct"] != exp_a["c"]
                or abs(ad["pooled_acc_pct"] - exp_a["acc"]) > 1e-12
                or abs(ad["n_weighted_acc_pct"] - exp_a["acc"]) > 1e-12
            ):
                pkt_mismatches.append(("summary_accuracy_arm", r["thinking_mode"], r["pairing_rule"], a))
        for e in EDITORS:
            pair = f"{e} vs U"
            pkt_checked += 1
            cd = r["comparisons"][pair]
            exp_c = sa["cmp"][pair]
            assert cd["aggregation_kind"] == "n_weighted_average_of_set_p_values_not_pooled_test"
            if cd["defined_sets"] != exp_c["sets"] or cd["n"] != exp_c["n"] or abs(cd["p_two_sided_n_weighted_avg"] - exp_c["w_p"]) > 1e-14:
                pkt_mismatches.append(("summary_accuracy_cmp", r["thinking_mode"], r["pairing_rule"], pair))

    for r in ds["summary_tokens"]["records"]:
        st = gt["summary_tok"][r["thinking_mode"]]
        assert r["n_all_sets"] == st["n_all"] == 3127 and r["pairing_rule"] == "both_finished"
        for a in ARMS:
            ad = r["raw_arms"][a]
            exp_a = st["raw"][a]
            assert ad["defined_sets"] == exp_a["sets"] and ad["n"] == exp_a["n"]
            for k in ("input", "reasoning", "sole_output", "consolidated_output", "total"):
                pkt_checked += 1
                if ad[f"{k}_sum"] != exp_a[k] or abs(ad[f"{k}_per_case"] - exp_a[f"{k}_per_case"]) > 1e-9:
                    pkt_mismatches.append(("summary_tokens_raw", r["thinking_mode"], a, k))
        for e in EDITORS:
            pair = f"{e} vs U"
            in_rec = r["comparisons"][pair]["input"]
            exp_in = st["cmp"][pair]["input"]
            assert in_rec["aggregation_kind"] == "n_weighted_average_of_set_values_not_pooled_test"
            assert in_rec["defined_sets"] == exp_in["sets"] and in_rec["n"] == exp_in["n"]
            pkt_checked += 5
            if (
                abs(in_rec["p0_n_weighted_avg"] - exp_in["p0"]) > 1e-14
                or abs(in_rec["p10_n_weighted_avg"] - exp_in["p10"]) > 1e-14
                or abs(in_rec["p15_n_weighted_avg"] - exp_in["p15"]) > 1e-14
                or abs(in_rec["p20_n_weighted_avg"] - exp_in["p20"]) > 1e-14
                or abs(in_rec["bound_at_p05_pct_n_weighted_avg"] - exp_in["lo95"]) > 1e-12
            ):
                pkt_mismatches.append(("summary_tokens_in", r["thinking_mode"], pair))
            for okey in OUTPUT_COMP_KEYS:
                pkt_checked += 1
                od = r["comparisons"][pair]["output"][okey]
                exp_o = st["cmp"][pair]["output"][okey]
                assert od["aggregation_kind"] == "n_weighted_average_of_set_p_values_not_pooled_test"
                if od["defined"] != exp_o["defined"] or od["defined_sets"] != exp_o["sets"] or od["n"] != exp_o["n"]:
                    pkt_mismatches.append(("summary_tokens_out_def", r["thinking_mode"], pair, okey))
                elif exp_o["defined"]:
                    if abs(od["p_perm_two_sided_n_weighted_avg"] - exp_o["p2"]) > 1e-14:
                        pkt_mismatches.append(("summary_tokens_out_val", r["thinking_mode"], pair, okey))
                else:
                    if od["p_perm_two_sided_n_weighted_avg"] is not None:
                        pkt_mismatches.append(("summary_tokens_out_na", r["thinking_mode"], pair, okey))

    assert reused_eq_thr_violations == 0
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
        "retained_independence_records": 4 + 16 + 8,
        "retained_total_token_records": 84 + 252 + 252,
        "new_output_two_sided_records": 252,
        "unrounded_packet_values_verified": pkt_checked,
        "unrounded_packet_mismatches": len(pkt_mismatches),
        "main_commit": main_sha,
        "active_branch": branch,
        "push_url": push_url,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Independent number and DOM audit of the revised perspectives dashboard.")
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
        "fresh_100k_mc_output_checks": {
            "unmasked_mc_output_tests_checked": gt["fresh_mc_checks"],
            "max_abs_z_diff": round(gt["max_fresh_mc_z"], 4),
        },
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
