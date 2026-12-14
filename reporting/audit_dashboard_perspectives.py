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
  6. Independence page (SX = S * X, four-arm multiplicative H0: (M_SX/M_U) = (M_S/M_U)*(M_X/M_U),
     equivalently M_SX*M_U = M_S*M_X, two-sided, decision level p = 0.05): single-page mutually exclusive
     toggle between Token use (formatted like Token save: Input & grouped Output, no displayed Total-token
     test block) and Accuracy (formatted like Accuracy: Raw accuracy + Predicted SX & two-sided p-value),
     one view at a time (never side by side), audited against retained independence packet records,
     raw-data/independence_*.csv, independent recomputation from canonical CSVs, and fresh-seed B=100,000 MC.
  7. Continued removal of Overview, S vs X, displayed Total-token test blocks, and the All-cases
     summary row from navigation and views while retaining underlying packet records untouched.
  8. Information tooltip icon & popover on every major section heading (page headings and main table
     column-group headings), stating what the section shows and (for hypothesis tests) H0, H1, tail,
     and the 0.05 decision level, alongside working minimize / circle-plus expand controls.
  9. Set-row scoring-case n labels (`set_name (n = N)`) and readable grayed-out styling on small sets
     with n < 30 (`live_parallel`, `live_relevance`, `live_parallel_multiple`) across Token save,
     Accuracy, and Independence dashboards, while sets with n >= 30 remain in normal style.
 10. X/SX diagonal NA masking outside memory_kv and memory_vector, official_settlement == false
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
INDEP_TOK_CSV = RAW_DIR / "independence_tokens.csv"
INDEP_ACC_CSV = RAW_DIR / "independence_accuracy.csv"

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
    ind_tok, ind_comp_tok, ind_acc = {}, {}, {}
    max_fresh_mc_z = 0.0
    fresh_mc_checks = 0
    indep_fresh_mc_checks = 0
    max_indep_fresh_mc_z = 0.0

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
    df_ind_tok_csv = pd.read_csv(INDEP_TOK_CSV)
    ind_tok_csv_lookup = {
        (r.thinking_mode, r.scope): float(r.p_two_sided)
        for r in df_ind_tok_csv.itertuples()
    }
    df_ind_acc_csv = pd.read_csv(INDEP_ACC_CSV)
    ind_acc_csv_lookup = {
        (r.thinking_mode, r.scope, r.pairing_rule): (float(r.predicted_acc_SX_if_multiplicative), float(r.p_two_sided))
        for r in df_ind_acc_csv.itertuples()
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

            if sc in XFULL:
                mask4 = (sub.finished_U == 1) & (sub.finished_S == 1) & (sub.finished_X == 1) & (sub.finished_SX == 1)
                ps4 = sub[mask4]
                psc4 = sub_c[mask4.to_numpy()]
                n4 = len(ps4)
                T4 = {a: ps4[f"total_tokens_{a}"].to_numpy(np.int64) for a in ARMS}
                rU, rS, rX, rSX = (float(T4[a].sum()) for a in ARMS)
                idx4 = rng_for("indep_tok", f"{m}|{sc}").integers(0, n4, size=(B_BOOT, n4))
                s4 = {a: T4[a][idx4].sum(axis=-1) for a in ARMS}
                lhs4, rhs4 = s4["SX"] * s4["U"], s4["S"] * s4["X"]
                p_gt4 = float((1 + int(np.sum(lhs4 <= rhs4))) / (B_BOOT + 1))
                p_lt4 = float((1 + int(np.sum(lhs4 >= rhs4))) / (B_BOOT + 1))
                p_ind_t = float(min(1.0, 2.0 * min(p_gt4, p_lt4)))
                assert abs(p_ind_t - ind_tok_csv_lookup[(m, sc)]) < 1e-14
                ind_tok[(m, sc)] = {
                    "n": n4,
                    "obs_save": 100.0 * (1.0 - rSX / rU),
                    "pred_save": 100.0 * (1.0 - (rS / rU) * (rX / rU)),
                    "p": p_ind_t,
                }

                C_cons4 = {a: psc4[f"consolidated_output_tokens_{a}"].to_numpy(np.int64) for a in ARMS}
                for ckey, col_pref in COMPS:
                    CT4 = {a: psc4[f"{col_pref}_{a}"].to_numpy(np.int64) for a in ARMS}
                    csums4 = {a: int(CT4[a].sum()) for a in ARMS}
                    if any(csums4[a] == 0 for a in ARMS):
                        ind_comp_tok[(m, sc, ckey)] = {"defined": False, "n": n4, "sums": csums4}
                        continue
                    s_comp4 = "consolidated_output" if (ckey == "sole_output" and all(np.array_equal(CT4[a], C_cons4[a]) for a in ARMS)) else ckey
                    crU, crS, crX, crSX = (float(csums4[a]) for a in ARMS)
                    cidx4 = rng_for("indep_tok_comp", s_comp4, f"{m}|{sc}").integers(0, n4, size=(B_BOOT, n4))
                    cs4 = {a: CT4[a][cidx4].sum(axis=-1) for a in ARMS}
                    val4 = (cs4["U"] > 0) & (cs4["S"] > 0) & (cs4["X"] > 0) & (cs4["SX"] > 0)
                    bu4 = int(val4.sum())
                    clhs4, crhs4 = cs4["SX"][val4] * cs4["U"][val4], cs4["S"][val4] * cs4["X"][val4]
                    cpgt4 = float((1 + int(np.sum(clhs4 <= crhs4))) / (bu4 + 1))
                    cplt4 = float((1 + int(np.sum(clhs4 >= crhs4))) / (bu4 + 1))
                    p_ind_c = float(min(1.0, 2.0 * min(cpgt4, cplt4)))

                    # Independent fresh-seed B=100,000 check on component independence
                    fg_c = fresh_rng_for("fresh_indep_comp", ckey, f"{m}|{sc}")
                    f_le, f_ge, f_val = 0, 0, 0
                    for _ in range(B_FRESH // 10000):
                        fi = fg_c.integers(0, n4, size=(10000, n4))
                        fs = {a: CT4[a][fi].sum(axis=-1) for a in ARMS}
                        fv = (fs["U"] > 0) & (fs["S"] > 0) & (fs["X"] > 0) & (fs["SX"] > 0)
                        flhs, frhs = fs["SX"][fv] * fs["U"][fv], fs["S"][fv] * fs["X"][fv]
                        f_le += int(np.sum(flhs <= frhs))
                        f_ge += int(np.sum(flhs >= frhs))
                        f_val += int(fv.sum())
                    p_ind_c_fresh = float(min(1.0, 2.0 * min((1 + f_le) / (f_val + 1), (1 + f_ge) / (f_val + 1))))
                    p_tail = 0.5 * min(1.0, 0.5 * (p_ind_c + p_ind_c_fresh))
                    se_ind = 2.0 * math.sqrt(max(1e-9, p_tail * (1.0 - p_tail)) * (1.0 / B_BOOT + 1.0 / B_FRESH))
                    z_ind = abs(p_ind_c - p_ind_c_fresh) / se_ind
                    max_indep_fresh_mc_z = max(max_indep_fresh_mc_z, z_ind)
                    indep_fresh_mc_checks += 1
                    assert z_ind < 4.0, f"Unexpected MC divergence on indep_comp {(m, sc, ckey)}: {p_ind_c} vs {p_ind_c_fresh} (z={z_ind})"

                    ind_comp_tok[(m, sc, ckey)] = {
                        "defined": True,
                        "n": n4,
                        "sums": csums4,
                        "obs_save": 100.0 * (1.0 - crSX / crU),
                        "pred_save": 100.0 * (1.0 - (crS / crU) * (crX / crU)),
                        "ratio": (crSX * crU) / (crS * crX),
                        "p": p_ind_c,
                        "p_fresh_100k": p_ind_c_fresh,
                    }

                for rule in RULES:
                    Y4 = {a: sub[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].to_numpy(np.int64) for a in ARMS}
                    c4 = {a: int(Y4[a].sum()) for a in ARMS}
                    pred_acc4 = (c4["S"] / n4) * (c4["X"] / n4) / (c4["U"] / n4)
                    aidx4 = rng_for("indep_acc_mult", f"{m}|{sc}|all_ids").integers(0, n4, size=(B_BOOT, n4))
                    as4 = {a: Y4[a][aidx4].sum(axis=-1) for a in ARMS}
                    alhs4, arhs4 = as4["SX"] * as4["U"], as4["S"] * as4["X"]
                    apgt4 = float((1 + int(np.sum(alhs4 <= arhs4))) / (B_BOOT + 1))
                    aplt4 = float((1 + int(np.sum(alhs4 >= arhs4))) / (B_BOOT + 1))
                    p_ind_a = float(min(1.0, 2.0 * min(apgt4, aplt4)))
                    ties4 = int(np.sum(alhs4 == arhs4))
                    if (m, sc, rule) in ind_acc_csv_lookup:
                        csv_pred, csv_p_float = ind_acc_csv_lookup[(m, sc, rule)]
                        assert abs(pred_acc4 - csv_pred) < 1e-14
                        # Verify exact integer cross-product p >= float-log CSV p with difference bounded by tie draws
                        assert 0.0 <= p_ind_a - csv_p_float <= (2.0 * ties4) / (B_BOOT + 1) + 1e-12

                    if rule == "all_ids":
                        fg_a = fresh_rng_for("fresh_indep_acc", f"{m}|{sc}")
                        f_le, f_ge, f_val = 0, 0, 0
                        for _ in range(B_FRESH // 10000):
                            fi = fg_a.integers(0, n4, size=(10000, n4))
                            fs = {a: Y4[a][fi].sum(axis=-1) for a in ARMS}
                            fv = (fs["U"] > 0) & (fs["S"] > 0) & (fs["X"] > 0) & (fs["SX"] > 0)
                            flhs, frhs = fs["SX"][fv] * fs["U"][fv], fs["S"][fv] * fs["X"][fv]
                            f_le += int(np.sum(flhs <= frhs))
                            f_ge += int(np.sum(flhs >= frhs))
                            f_val += int(fv.sum())
                        p_ind_a_fresh = float(min(1.0, 2.0 * min((1 + f_le) / (f_val + 1), (1 + f_ge) / (f_val + 1))))
                        p_tail = 0.5 * min(1.0, 0.5 * (p_ind_a + p_ind_a_fresh))
                        se_ind = 2.0 * math.sqrt(max(1e-9, p_tail * (1.0 - p_tail)) * (1.0 / B_BOOT + 1.0 / B_FRESH))
                        z_ind = abs(p_ind_a - p_ind_a_fresh) / se_ind
                        max_indep_fresh_mc_z = max(max_indep_fresh_mc_z, z_ind)
                        indep_fresh_mc_checks += 1
                        assert z_ind < 4.0, f"Unexpected MC divergence on indep_acc {(m, sc)}: {p_ind_a} vs {p_ind_a_fresh} (z={z_ind})"
                    else:
                        p_ind_a_fresh = ind_acc[(m, sc, "all_ids")]["p_fresh_100k"]

                    ind_acc[(m, sc, rule)] = {
                        "n": n4,
                        "c": c4,
                        "obs_pct": 100.0 * c4["SX"] / n4,
                        "pred_pct": 100.0 * pred_acc4,
                        "ratio": (c4["SX"] * c4["U"]) / (c4["S"] * c4["X"]),
                        "ties": ties4,
                        "p": p_ind_a,
                        "p_fresh_100k": p_ind_a_fresh,
                    }

    return {
        "raw_acc": raw_acc,
        "acc_vs_u": acc_vs_u,
        "raw_tok": raw_tok,
        "comp_tests": comp_tests,
        "ind_tok": ind_tok,
        "ind_comp_tok": ind_comp_tok,
        "ind_acc": ind_acc,
        "fresh_mc_checks": fresh_mc_checks,
        "max_fresh_mc_z": max_fresh_mc_z,
        "indep_fresh_mc_checks": indep_fresh_mc_checks,
        "max_indep_fresh_mc_z": max_indep_fresh_mc_z,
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
      const subEl = document.querySelector(".head .sub");
      const footEl = document.querySelector(".panel .pf");
      const summarySelectorsFound = [
        "tr.sum-row",
        '[data-row="summary"]',
        ".sum-tag",
        ".sum-lbl",
        ".sum-sub",
      ].filter((s) => document.querySelector(s) !== null);
      const indepMetricBtns = Array.from(document.querySelectorAll('[data-act="indepMetric"]')).map((b) => ({
        value: b.getAttribute("data-value"),
        label: b.innerText.trim(),
        on: b.classList.contains("on"),
        ariaPressed: b.getAttribute("aria-pressed"),
      }));
      const hasPairFilter = document.querySelector('[data-act="pair"]') !== null;
      return {
        headerOverlap,
        summarySelectorsFound,
        indepMetricBtns,
        hasPairFilter,
        panelTitle: document.querySelector(".panel .ph h2")?.innerText.trim() || "",
        pageSubText: subEl ? subEl.innerText.trim() : "",
        footText: footEl ? footEl.innerText.trim() : "",
        pageHeading: {
          text: pageH1 ? pageH1.innerText.trim() : "",
          hasInfoIcon: !!pageBtn && !!pageBtn.querySelector("svg"),
          infoTip: pageBtn ? (pageBtn.getAttribute("title") || "") : "",
        },
        subThs,
        sub2Ths,
        sub3Ths,
        rows: rows.map((tr) =>
          Array.from(tr.querySelectorAll("td")).map((td) => ({
            text: td.textContent.trim(),
            cls: td.className,
            title: td.getAttribute("title") || "",
          }))
        ),
        rowMeta: rows.map((tr) => {
          const tdL = tr.querySelector("td.l");
          const tdNum = tr.querySelector("td.num:not(.out-cell):not(.bnd):not(.sig)");
          const tdSig = tr.querySelector("td.sig");
          const tdSigP = tdSig ? tdSig.querySelector(".p") : null;
          const csL = tdL ? getComputedStyle(tdL) : null;
          const csNum = tdNum ? getComputedStyle(tdNum) : null;
          const csSig = tdSig ? getComputedStyle(tdSig) : null;
          const csSigP = tdSigP ? getComputedStyle(tdSigP) : null;
          return {
            rowCls: tr.className,
            dataSet: tr.getAttribute("data-set") || "",
            dataN: tr.getAttribute("data-n"),
            dataSmallN: tr.getAttribute("data-small-n"),
            tdLBg: csL ? csL.backgroundColor : "",
            tdLColor: csL ? csL.color : "",
            tdLOpacity: csL ? csL.opacity : "",
            tdLOverflow: tdL ? (tdL.scrollWidth > tdL.clientWidth + 0.5) : false,
            tdLHeight: tdL ? tdL.getBoundingClientRect().height : 0,
            tdNumBg: csNum ? csNum.backgroundColor : "",
            tdNumColor: csNum ? csNum.color : "",
            tdSigBg: csSig ? csSig.backgroundColor : null,
            tdSigPColor: csSigP ? csSigP.color : null,
          };
        }),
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
      '[data-view="results"]',
      '[data-view="svx"]',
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

    // 3. Independence states (single-page mutually exclusive toggle: Token use vs Accuracy, one at a time)
    const indepTokens = {};
    const indepAccuracy = {};
    clickSel('.rail [data-view="indep"]');
    const indepDefaultMetric = document.querySelector('[data-act="indepMetric"].on')?.getAttribute("data-value");
    clickSel('[data-act="indepMetric"][data-value="tokens"]');
    for (const m of ["on", "off", "side"]) {
      clickSel(`[data-act="mode"][data-value="${m}"]`);
      indepTokens[m] = dumpTable();
    }
    clickSel(`[data-act="mode"][data-value="on"]`);
    const indepTokSecIds = Array.from(document.querySelectorAll("table.mx thead th[data-sec-id]")).map((t) => t.getAttribute("data-sec-id"));
    for (const sid of indepTokSecIds) {
      clickSel(`button.sec-min[data-sec="${sid}"]`);
      const thCol = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`);
      const expBtn = document.querySelector(`button.sec-exp[data-sec="${sid}"]`);
      const widthOn = thCol ? thCol.getBoundingClientRect().width : 999;
      clickSel(`[data-act="mode"][data-value="off"]`);
      const survivedOff = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`) !== null;
      clickSel(`[data-act="mode"][data-value="on"]`);
      clickSel(`button.sec-exp[data-sec="${sid}"]`);
      const restored = document.querySelector(`table.mx thead th.sec-th[data-sec-id="${sid}"]`) !== null;
      collapseChecks.push({ view: "indep_tokens", sid, collapsedOk: !!thCol && !!expBtn, widthOn, survivedOff, restored });
    }
    const indepTokensAfterRestore = dumpTable();

    clickSel('[data-act="indepMetric"][data-value="accuracy"]');
    for (const m of ["on", "off", "side"]) {
      for (const p of ["auto", "all_ids", "both_finished"]) {
        clickSel(`[data-act="mode"][data-value="${m}"]`);
        clickSel(`[data-act="pair"][data-value="${p}"]`);
        indepAccuracy[`${m}|${p}`] = dumpTable();
      }
    }
    clickSel(`[data-act="mode"][data-value="on"]`);
    clickSel(`[data-act="pair"][data-value="auto"]`);
    for (const sid of ["indep:acc_raw", "indep:acc_test"]) {
      clickSel(`button.sec-min[data-sec="${sid}"]`);
      const thCol = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`);
      const expBtn = document.querySelector(`button.sec-exp[data-sec="${sid}"]`);
      const widthOn = thCol ? thCol.getBoundingClientRect().width : 999;
      clickSel(`[data-act="pair"][data-value="both_finished"]`);
      const survivedPair = document.querySelector(`table.mx thead th.sec-collapsed[data-sec-id="${sid}"]`) !== null;
      clickSel(`button.sec-exp[data-sec="${sid}"]`);
      const restored = document.querySelector(`table.mx thead th.sec-th[data-sec-id="${sid}"]`) !== null;
      collapseChecks.push({ view: "indep_accuracy", sid, collapsedOk: !!thCol && !!expBtn, widthOn, survivedOff: survivedPair, restored });
    }

    // 4. Test hover / focus popover #tip-pop on all major section headings across Token save, Accuracy, Independence (both toggle views), and Data & methods
    const hoverPopChecks = [];
    const hoverTargets = [
      ["tokens", null],
      ["accuracy", null],
      ["indep", "tokens"],
      ["indep", "accuracy"],
      ["methods", null],
    ];
    for (const [vw, subMetric] of hoverTargets) {
      clickSel(`.rail [data-view="${vw}"]`);
      if (subMetric) clickSel(`[data-act="indepMetric"][data-value="${subMetric}"]`);
      if (vw !== "methods") clickSel(`[data-act="mode"][data-value="on"]`);
      const btns = Array.from(document.querySelectorAll(".info-btn"));
      btns.forEach((btn, idx) => {
        btn.scrollIntoView({ inline: "center", block: "nearest" });
        btn.dispatchEvent(new MouseEvent("mouseover", { bubbles: true }));
        const pop = document.getElementById("tip-pop");
        const r = pop.getBoundingClientRect();
        hoverPopChecks.push({
          view: subMetric ? `${vw}:${subMetric}` : vw,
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
      indepDefaultMetric,
      removedSelectorsPresent,
      methodsText,
      methodsHeading,
      tokens,
      tokensAfterRestore,
      accuracy,
      indepTokens,
      indepTokensAfterRestore,
      indepAccuracy,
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


def check_hypothesis_tooltip(tip: str, require_one_tailed: bool = False, require_two_tailed: bool = False, require_two_sided: bool = False) -> None:
    low = tip.lower()
    assert "h0:" in low and "h1:" in low, f"Missing H0/H1 in tooltip: {tip}"
    assert "0.05" in low, f"Missing 0.05 decision level in tooltip: {tip}"
    if require_one_tailed:
        assert "one-tailed" in low, f"Missing one-tailed in tooltip: {tip}"
    if require_two_tailed:
        assert "two-tailed" in low, f"Missing two-tailed in tooltip: {tip}"
    if require_two_sided:
        assert "two-sided" in low, f"Missing two-sided in tooltip: {tip}"


def audit_rendered_dom(dom: dict, gt: dict) -> dict:
    assert dom["errors"] == [], f"Console/page errors: {dom['errors']}"
    assert dom["removedSelectorsPresent"] == [], f"Removed controls/views still present: {dom['removedSelectorsPresent']}"
    assert dom["initialActiveView"] == "tokens", f"Expected initial view 'tokens', got {dom['initialActiveView']}"
    assert dom["indepDefaultMetric"] == "tokens", f"Expected initial Independence toggle 'tokens', got {dom['indepDefaultMetric']}"

    # 1. Confirm navigation has Results (Token save, Accuracy, Independence) and Reference (Data & methods)
    expected_rail = [
        {"group": "RESULTS", "items": [
            {"view": "tokens", "label": "Token save"},
            {"view": "accuracy", "label": "Accuracy"},
            {"view": "indep", "label": "Independence"},
        ]},
        {"group": "REFERENCE", "items": [
            {"view": "methods", "label": "Data & methods"},
        ]},
    ]
    assert dom["railGroups"] == expected_rail, f"Navigation mismatch: {dom['railGroups']}"

    # 2. Confirm Data & methods prose documents Token save, Accuracy, and Independence without Overview/S vs X/summary rows/disclaimer walls
    mtxt = dom["methodsText"]
    for forbidden in [
        "Overview", "Exploratory analysis", "S vs X",
        "All cases", "summary row", "n-wt avg", "2 sets · n=310",
        "NOT OEP", "NOT READY", "OFFICIAL RESULTS", "Personal study", "not a product",
    ]:
        assert forbidden.lower() not in mtxt.lower(), f"Forbidden/removed view text in Data & methods: {forbidden}"
    assert "Independence dashboard (SX = S × X)" in mtxt
    assert "M_SX · M_U = M_S · M_X" in mtxt
    assert "+22.0k input tok/case (+13.6%, p = 0.0003)" in mtxt
    assert "+10.1k input tok/case (+9.7%, p <0.0001)" in mtxt
    assert dom["methodsHeading"]["hasInfoIcon"] and len(dom["methodsHeading"]["infoTip"]) > 30

    # 3. Confirm hover popover tooltip checks (8 Token save + 3 Accuracy + 6 Indep tokens + 3 Indep accuracy + 1 Data & methods = 21)
    assert len(dom["hoverPopChecks"]) == 21, f"Expected 21 hover checks, got {len(dom['hoverPopChecks'])}"
    for hc in dom["hoverPopChecks"]:
        assert not hc["hidden"] and hc["matchesTitle"] and hc["inViewport"], f"Hover tooltip check failed: {hc}"

    # 4. Confirm collapse controls across all 16 unique major table sections (7 Token save + 2 Accuracy + 5 Indep tokens + 2 Indep accuracy)
    assert len(dom["collapseChecks"]) == 16, f"Expected 16 collapse checks, got {len(dom['collapseChecks'])}"
    for cc in dom["collapseChecks"]:
        assert cc["collapsedOk"] and cc["survivedOff"] and cc["restored"], f"Collapse check failed: {cc}"
        assert cc["widthOn"] <= 34.0, f"Collapsed section too wide: {cc}"
    assert dom["tokens"]["on"]["rows"] == dom["tokensAfterRestore"]["rows"], "Expand after minimize altered Token save table cells!"
    assert dom["indepTokens"]["on"]["rows"] == dom["indepTokensAfterRestore"]["rows"], "Expand after minimize altered Independence table cells!"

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

        # Confirm summary row and summary-only text are completely removed on Token save
        assert tbl["summarySelectorsFound"] == [], f"Summary DOM selectors still present on Token save ({m_sel}): {tbl['summarySelectorsFound']}"
        tok_chrome = " ".join([tbl["pageHeading"]["infoTip"], tbl["pageSubText"], tbl["footText"]]).lower()
        for bad_sum in ("all cases", "all-cases", "n-wt avg", "n-wt · n=310", "2 sets · n=310", "pooled · n=3,127", "summary row"):
            assert bad_sum not in tok_chrome, f"Summary-only text '{bad_sum}' still present on Token save ({m_sel})"

        assert len(tbl["rows"]) == len(CATS), f"Expected 14 set rows on Token save ({m_sel}), got {len(tbl['rows'])}"
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            rm = tbl["rowMeta"][r_idx]
            exp_n = gt["raw_acc"][("on", sc, "both_finished")]["n_U"]
            exp_label = f"{sc} (n = {exp_n})"
            exp_small = exp_n < 30
            assert row[0]["text"] == exp_label, f"Token save ({m_sel}) set label mismatch: {row[0]['text']!r} != {exp_label!r}"
            assert rm["dataSet"] == sc and rm["dataN"] == str(exp_n)
            assert ("small-n" in rm["rowCls"].split()) == exp_small, f"Token save ({m_sel}) small-n class mismatch on {sc}: {rm}"
            assert (rm["dataSmallN"] == "true") == exp_small, f"Token save ({m_sel}) data-small-n mismatch on {sc}: {rm}"
            assert not rm["tdLOverflow"] and rm["tdLHeight"] <= 33.5, f"Token save ({m_sel}) td.l wrap/overflow on {sc}: {rm}"
            assert rm["tdLOpacity"] == "1", f"Sticky td.l opacity != 1 on {sc}: {rm}"
            if exp_small:
                assert rm["tdLBg"] == "rgb(238, 237, 233)" and rm["tdLColor"] == "rgb(105, 102, 95)", f"Small-n td.l style mismatch on {sc}: {rm}"
                assert rm["tdNumBg"] == "rgb(238, 237, 233)" and rm["tdNumColor"] == "rgb(105, 102, 95)", f"Small-n td.num style mismatch on {sc}: {rm}"
                if rm["tdSigBg"] is not None:
                    assert rm["tdSigBg"] == "rgb(228, 231, 228)" and rm["tdSigPColor"] == "rgb(85, 105, 90)", f"Small-n td.sig style mismatch on {sc}: {rm}"
                counts["small_n_rows_verified"] += 1
            else:
                assert rm["tdLBg"] == "rgb(255, 255, 255)" and rm["tdLColor"] == "rgb(29, 28, 26)", f"Normal td.l style mismatch on {sc}: {rm}"
                assert rm["tdNumBg"] == "rgb(255, 255, 255)" and rm["tdNumColor"] == "rgb(29, 28, 26)", f"Normal td.num style mismatch on {sc}: {rm}"
                if rm["tdSigBg"] is not None:
                    assert rm["tdSigBg"] == "rgb(231, 240, 233)" and rm["tdSigPColor"] == "rgb(47, 93, 58)", f"Normal td.sig style mismatch on {sc}: {rm}"
                counts["normal_n_rows_verified"] += 1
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

        # Confirm summary row and summary-only text are completely removed on Accuracy
        assert tbl["summarySelectorsFound"] == [], f"Summary DOM selectors still present on Accuracy ({key}): {tbl['summarySelectorsFound']}"
        acc_chrome = " ".join([tbl["pageHeading"]["infoTip"], tbl["pageSubText"], tbl["footText"]]).lower()
        for bad_sum in ("all cases", "all-cases", "n-wt avg", "n-wt · n=310", "2 sets · n=310", "pooled · n=3,127", "summary row"):
            assert bad_sum not in acc_chrome, f"Summary-only text '{bad_sum}' still present on Accuracy ({key})"

        assert len(tbl["rows"]) == len(CATS), f"Expected 14 set rows on Accuracy ({key}), got {len(tbl['rows'])}"
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            rm = tbl["rowMeta"][r_idx]
            exp_n = gt["raw_acc"][("on", sc, "both_finished")]["n_U"]
            exp_label = f"{sc} (n = {exp_n})"
            exp_small = exp_n < 30
            assert row[0]["text"] == exp_label, f"Accuracy ({key}) set label mismatch: {row[0]['text']!r} != {exp_label!r}"
            assert rm["dataSet"] == sc and rm["dataN"] == str(exp_n)
            assert ("small-n" in rm["rowCls"].split()) == exp_small, f"Accuracy ({key}) small-n class mismatch on {sc}: {rm}"
            assert (rm["dataSmallN"] == "true") == exp_small, f"Accuracy ({key}) data-small-n mismatch on {sc}: {rm}"
            assert not rm["tdLOverflow"] and rm["tdLHeight"] <= 33.5, f"Accuracy ({key}) td.l wrap/overflow on {sc}: {rm}"
            assert rm["tdLOpacity"] == "1", f"Sticky td.l opacity != 1 on {sc}: {rm}"
            if exp_small:
                assert rm["tdLBg"] == "rgb(238, 237, 233)" and rm["tdLColor"] == "rgb(105, 102, 95)", f"Small-n td.l style mismatch on {sc}: {rm}"
                assert rm["tdNumBg"] == "rgb(238, 237, 233)" and rm["tdNumColor"] == "rgb(105, 102, 95)", f"Small-n td.num style mismatch on {sc}: {rm}"
                counts["small_n_rows_verified"] += 1
            else:
                assert rm["tdLBg"] == "rgb(255, 255, 255)" and rm["tdLColor"] == "rgb(29, 28, 26)", f"Normal td.l style mismatch on {sc}: {rm}"
                assert rm["tdNumBg"] == "rgb(255, 255, 255)" and rm["tdNumColor"] == "rgb(29, 28, 26)", f"Normal td.num style mismatch on {sc}: {rm}"
                counts["normal_n_rows_verified"] += 1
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

    # 7. Audit Independence — Token use views (3 modes: on, off, side; mutually exclusive from Accuracy view)
    for m_sel, tbl in dom["indepTokens"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        modes = ["on", "off"] if m_sel == "side" else [m_sel]

        # Confirm mutually exclusive toggle: Token use active, Accuracy inactive, only 2 toggle options, no Accuracy pairing filter
        assert tbl["indepMetricBtns"] == [
            {"value": "tokens", "label": "Token use", "on": True, "ariaPressed": "true"},
            {"value": "accuracy", "label": "Accuracy", "on": False, "ariaPressed": "false"},
        ], f"Unexpected Independence toggle state on token use ({m_sel}): {tbl['indepMetricBtns']}"
        assert tbl["hasPairFilter"] is False, f"Accuracy pairing filter unexpectedly visible on Independence Token use ({m_sel})"
        assert "token use" in tbl["panelTitle"].lower() and "accuracy" not in tbl["panelTitle"].lower()

        ph = tbl["pageHeading"]
        assert ph["hasInfoIcon"], f"Missing info icon on Independence Token use page heading ({m_sel})"
        check_hypothesis_tooltip(ph["infoTip"], require_two_sided=True)
        assert "m_sx" in ph["infoTip"].lower() and "m_u" in ph["infoTip"].lower()
        heading_tooltips_checked += 1

        # Confirm 5 major sections per mode (4 Raw token use + 1 Independence), no Total-token block, no Accuracy columns
        assert len(tbl["subThs"]) == 5 * len(modes)
        for idx, sh in enumerate(tbl["subThs"]):
            assert sh["hasInfoIcon"] and sh["hasMinIcon"] and sh["infoTip"] == sh["dataTip"]
            assert "total" not in sh["text"].lower(), f"Total-token section displayed on Independence ({m_sel}): {sh['text']}"
            assert "accuracy" not in sh["text"].lower(), f"Accuracy section shown side-by-side on Independence Token use ({m_sel}): {sh['text']}"
            local_idx = idx % 5
            if local_idx < 4:
                assert sh["text"].startswith("Raw token use · ")
            else:
                assert sh["text"].startswith("Independence · SX = S × X")
                check_hypothesis_tooltip(sh["infoTip"], require_two_sided=True)
                assert "m_sx * m_u = m_s * m_x" in sh["infoTip"].lower() or "m_sx × m_u = m_s × m_x" in sh["infoTip"].lower()
            heading_tooltips_checked += 1

        # Confirm Input (rowspan=2) & grouped Output (colspan=3, out-grp-th) in tr.sub2 for all 5 sections per mode
        assert len(tbl["sub2Ths"]) == 10 * len(modes)
        for g_idx in range(len(modes)):
            base = g_idx * 10
            for s_i in range(5):
                in_h = tbl["sub2Ths"][base + 2 * s_i]
                out_h = tbl["sub2Ths"][base + 2 * s_i + 1]
                assert in_h["text"].startswith("Input") and in_h["rowspan"] == 2 and in_h["colspan"] == 1
                assert out_h["text"].startswith("Output") and out_h["colspan"] == 3 and "out-grp-th" in out_h["cls"]

        # Confirm summary row absent and H0/H1/two-sided/0.05 stated in visible page chrome
        assert tbl["summarySelectorsFound"] == [], f"Summary selectors found on Independence Token use ({m_sel})"
        ind_tok_chrome = " ".join([tbl["pageHeading"]["infoTip"], tbl["pageSubText"], tbl["footText"]]).lower()
        assert "h0:" in ind_tok_chrome and "h1:" in ind_tok_chrome and "two-sided" in ind_tok_chrome and "0.05" in ind_tok_chrome
        for bad_sum in ("all cases", "all-cases", "n-wt avg", "summary row"):
            assert bad_sum not in ind_tok_chrome

        assert len(tbl["rows"]) == len(CATS)
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            rm = tbl["rowMeta"][r_idx]
            exp_n = gt["raw_acc"][("on", sc, "both_finished")]["n_U"]
            exp_small = exp_n < 30
            assert row[0]["text"] == f"{sc} (n = {exp_n})"
            assert rm["dataSet"] == sc and rm["dataN"] == str(exp_n)
            assert ("small-n" in rm["rowCls"].split()) == exp_small and (rm["dataSmallN"] == "true") == exp_small
            assert not rm["tdLOverflow"] and rm["tdLHeight"] <= 33.5 and rm["tdLOpacity"] == "1"
            if exp_small:
                assert rm["tdLBg"] == "rgb(238, 237, 233)" and rm["tdLColor"] == "rgb(105, 102, 95)"
                counts["small_n_rows_verified"] += 1
            else:
                assert rm["tdLBg"] == "rgb(255, 255, 255)" and rm["tdLColor"] == "rgb(29, 28, 26)"
                counts["normal_n_rows_verified"] += 1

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
                                mismatches.append(("ind_tok_raw_na", m_sel, sc, m, arm, cell))
                            if (k_idx == 1) != ("out-first" in cell["cls"]):
                                mismatches.append(("ind_tok_raw_na_outfirst", m_sel, sc, m, arm, cell))
                            counts["indep_tokens_raw_na_cells"] += 1
                            col += 1
                    else:
                        parsed = {}
                        for k_idx, k in enumerate(DISPLAYED_RAW_TOK_KEYS):
                            exp_s = fmt_int(rt[f"{k}_{arm}"])
                            cell = row[col]
                            if cell["text"] != exp_s or (("out-cell" in cell["cls"]) != (k_idx >= 1)):
                                mismatches.append(("ind_tok_raw_val", m_sel, sc, m, arm, k, cell, exp_s))
                            parsed[k] = int(cell["text"].replace(",", ""))
                            counts["indep_tokens_raw_numeric_cells"] += 1
                            col += 1
                        if parsed["consolidated_output"] != parsed["reasoning"] + parsed["sole_output"]:
                            mismatches.append(("ind_tok_dom_out_additivity", m_sel, sc, m, arm, parsed))
                        counts["indep_tokens_dom_out_additivity_checks"] += 1

                # 1 Independence test section (4 cols: Input | Output: Reasoning, Out excl. reas., Cons. out)
                if not x_ok:
                    for k_idx in range(4):
                        cell = row[col]
                        if "na" not in cell["cls"] or cell["text"] != "":
                            mismatches.append(("ind_tok_test_x_na", m_sel, sc, m, k_idx, cell))
                        if (k_idx == 1) != ("out-first" in cell["cls"]):
                            mismatches.append(("ind_tok_test_na_outfirst", m_sel, sc, m, k_idx, cell))
                        counts["indep_tokens_test_x_na_cells"] += 1
                        col += 1
                else:
                    for k_idx, ckey in enumerate(DISPLAYED_RAW_TOK_KEYS):
                        ic = gt["ind_comp_tok"][(m, sc, ckey)]
                        cell = row[col]
                        if not ic["defined"]:
                            if "na" not in cell["cls"] or cell["text"] != "":
                                mismatches.append(("ind_tok_zero_arm_na", m_sel, sc, m, ckey, cell))
                            if (k_idx == 1) != ("out-first" in cell["cls"]):
                                mismatches.append(("ind_tok_zero_arm_outfirst", m_sel, sc, m, ckey, cell))
                            counts["indep_tokens_zero_arm_na_cells"] += 1
                            col += 1
                            continue
                        exp_txt = fmt_p(ic["p"])
                        exp_sig = ic["p"] < 0.05
                        if cell["text"] != exp_txt or (("sig" in cell["cls"]) != exp_sig):
                            mismatches.append(("ind_tok_p_val", m_sel, sc, m, ckey, cell, exp_txt, exp_sig))
                        if (("out-cell" in cell["cls"]) != (k_idx >= 1)) or ((k_idx == 1) != ("out-first" in cell["cls"])):
                            mismatches.append(("ind_tok_p_cls", m_sel, sc, m, ckey, cell["cls"]))
                        if f"thinking-{m}" not in cell["title"] or "pairing = both_finished (4-arm)" not in cell["title"] or "two-sided" not in cell["title"].lower():
                            mismatches.append(("ind_tok_p_tip", m_sel, sc, m, ckey, cell["title"]))
                        counts["indep_tokens_pvalue_numeric_cells"] += 1
                        col += 1
            assert col == len(row), f"Indep Token use col mismatch on {m_sel} {sc}: {col} != {len(row)}"

    # 8. Audit Independence — Accuracy views (9 states: 3 modes * 3 pairing options; mutually exclusive from Token use view)
    for key, tbl in dom["indepAccuracy"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        assert tbl["indepMetricBtns"] == [
            {"value": "tokens", "label": "Token use", "on": False, "ariaPressed": "false"},
            {"value": "accuracy", "label": "Accuracy", "on": True, "ariaPressed": "true"},
        ], f"Unexpected Independence toggle state on accuracy ({key}): {tbl['indepMetricBtns']}"
        assert tbl["hasPairFilter"] is True, f"Accuracy pairing filter missing on Independence Accuracy ({key})"
        assert "accuracy" in tbl["panelTitle"].lower() and "token" not in tbl["panelTitle"].lower()

        ph = tbl["pageHeading"]
        assert ph["hasInfoIcon"], f"Missing info icon on Independence Accuracy page heading ({key})"
        check_hypothesis_tooltip(ph["infoTip"], require_two_sided=True)
        heading_tooltips_checked += 1

        m_sel, p_sel = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        assert len(tbl["subThs"]) == 2 * len(modes)
        for idx, sh in enumerate(tbl["subThs"]):
            assert sh["hasInfoIcon"] and sh["hasMinIcon"] and sh["infoTip"] == sh["dataTip"]
            assert "token" not in sh["text"].lower(), f"Token section shown side-by-side on Independence Accuracy ({key}): {sh['text']}"
            if idx % 2 == 0:
                assert sh["text"].startswith("Raw accuracy")
            else:
                low_h = sh["text"].lower()
                assert "independence · sx = s × x" in low_h
                assert "h0:" in low_h and "h1:" in low_h and "two-sided" in low_h and "0.05" in low_h
                check_hypothesis_tooltip(sh["infoTip"], require_two_sided=True)
            heading_tooltips_checked += 1

        assert tbl["summarySelectorsFound"] == [], f"Summary selectors found on Independence Accuracy ({key})"
        ind_acc_chrome = " ".join([tbl["pageHeading"]["infoTip"], tbl["pageSubText"], tbl["footText"]]).lower()
        assert "h0:" in ind_acc_chrome and "h1:" in ind_acc_chrome and "two-sided" in ind_acc_chrome and "0.05" in ind_acc_chrome
        for bad_sum in ("all cases", "all-cases", "n-wt avg", "summary row"):
            assert bad_sum not in ind_acc_chrome

        assert len(tbl["rows"]) == len(CATS)
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            rm = tbl["rowMeta"][r_idx]
            exp_n = gt["raw_acc"][("on", sc, "both_finished")]["n_U"]
            exp_small = exp_n < 30
            assert row[0]["text"] == f"{sc} (n = {exp_n})"
            assert rm["dataSet"] == sc and rm["dataN"] == str(exp_n)
            assert ("small-n" in rm["rowCls"].split()) == exp_small and (rm["dataSmallN"] == "true") == exp_small
            assert not rm["tdLOverflow"] and rm["tdLHeight"] <= 33.5 and rm["tdLOpacity"] == "1"
            if exp_small:
                assert rm["tdLBg"] == "rgb(238, 237, 233)" and rm["tdLColor"] == "rgb(105, 102, 95)"
                counts["small_n_rows_verified"] += 1
            else:
                assert rm["tdLBg"] == "rgb(255, 255, 255)" and rm["tdLColor"] == "rgb(29, 28, 26)"
                counts["normal_n_rows_verified"] += 1

            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                ra = gt["raw_acc"][(m, sc, rule)]
                if row[col]["text"] != str(ra["n_U"]):
                    mismatches.append(("ind_acc_n", key, sc, m, row[col]["text"], str(ra["n_U"])))
                counts["indep_accuracy_n_cells"] += 1
                col += 1
                for arm in ARMS:
                    cell = row[col]
                    if arm in ("X", "SX") and not x_ok:
                        if "na" not in cell["cls"] or cell["text"] != "":
                            mismatches.append(("ind_acc_raw_na", key, sc, m, arm, cell))
                        counts["indep_accuracy_raw_na_cells"] += 1
                    else:
                        exp_txt = fmt_pct(ra[f"acc_{arm}"])
                        if cell["text"] != exp_txt or f"pairing = {rule}" not in cell["title"]:
                            mismatches.append(("ind_acc_raw_val", key, sc, m, arm, cell, exp_txt))
                        counts["indep_accuracy_raw_numeric_cells"] += 1
                    col += 1
                if not x_ok:
                    for k_idx in range(2):
                        cell = row[col]
                        if "na" not in cell["cls"] or cell["text"] != "":
                            mismatches.append(("ind_acc_test_na", key, sc, m, k_idx, cell))
                        counts["indep_accuracy_test_na_cells"] += 1
                        col += 1
                else:
                    ia = gt["ind_acc"][(m, sc, rule)]
                    pred_cell = row[col]
                    exp_pred = fmt_pct(ia["pred_pct"])
                    if pred_cell["text"] != exp_pred or "sig" in pred_cell["cls"] or f"pairing = {rule}" not in pred_cell["title"]:
                        mismatches.append(("ind_acc_pred", key, sc, m, pred_cell, exp_pred))
                    counts["indep_accuracy_pred_numeric_cells"] += 1
                    col += 1
                    p_cell = row[col]
                    exp_p = fmt_p(ia["p"])
                    exp_sig = ia["p"] < 0.05
                    if p_cell["text"] != exp_p or (("sig" in p_cell["cls"]) != exp_sig) or f"pairing = {rule}" not in p_cell["title"]:
                        mismatches.append(("ind_acc_p", key, sc, m, p_cell, exp_p, exp_sig))
                    counts["indep_accuracy_pvalue_numeric_cells"] += 1
                    col += 1
            assert col == len(row), f"Indep Accuracy col mismatch on {key} {sc}: {col} != {len(row)}"

    total_numeric = sum(v for k, v in counts.items() if k.endswith("_numeric_cells") or k.endswith("_n_cells"))
    total_na = sum(v for k, v in counts.items() if k.endswith("_na_cells"))

    return {
        "states_swept": len(dom["tokens"]) + len(dom["accuracy"]) + len(dom["indepTokens"]) + len(dom["indepAccuracy"]),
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
    assert "summary_accuracy" not in ds and "summary_tokens" not in ds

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

    for r in ds["independence_tokens"]["records"]:
        it = gt["ind_tok"][(r["thinking_mode"], r["scope"])]
        pkt_checked += 1
        if abs(r["p_two_sided"] - it["p"]) > 1e-14:
            pkt_mismatches.append(("indep_tok", r["thinking_mode"], r["scope"]))

    for r in ds["independence_component_tokens"]["records"]:
        ic = gt["ind_comp_tok"][(r["thinking_mode"], r["scope"], r["component"])]
        pkt_checked += 1
        if r["ratio_defined"] != ic["defined"]:
            pkt_mismatches.append(("indep_comp_def", r["thinking_mode"], r["scope"], r["component"]))
        elif ic["defined"]:
            if (
                abs(r["p_two_sided"] - ic["p"]) > 1e-14
                or abs(r["observed_SX_savings_pct"] - ic["obs_save"]) > 1e-12
                or abs(r["predicted_SX_savings_pct_if_multiplicative"] - ic["pred_save"]) > 1e-12
            ):
                pkt_mismatches.append(("indep_comp_val", r["thinking_mode"], r["scope"], r["component"]))
        else:
            if r["p_two_sided"] is not None or r["observed_SX_savings_pct"] is not None:
                pkt_mismatches.append(("indep_comp_na", r["thinking_mode"], r["scope"], r["component"]))

    for r in ds["independence_accuracy_multiplicative"]["records"]:
        ia = gt["ind_acc"][(r["thinking_mode"], r["scope"], r["pairing_rule"])]
        pkt_checked += 2
        if (
            abs(r["p_two_sided"] - ia["p"]) > 1e-14
            or abs(100.0 * r["predicted_acc_SX_if_multiplicative"] - ia["pred_pct"]) > 1e-12
        ):
            pkt_mismatches.append(("indep_acc_val", r["thinking_mode"], r["scope"], r["pairing_rule"]))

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
        "fresh_100k_mc_independence_checks": {
            "defined_independence_tests_checked": gt["indep_fresh_mc_checks"],
            "max_abs_z_diff": round(gt["max_indep_fresh_mc_z"], 4),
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
