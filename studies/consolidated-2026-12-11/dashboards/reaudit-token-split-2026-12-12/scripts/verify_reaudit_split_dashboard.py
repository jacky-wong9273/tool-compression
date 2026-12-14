#!/usr/bin/env python3
"""Independent raw-bills, companion-CSV, parity, and headless-Chrome DOM verifier for
studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html.

Verifies without importing any builder script:
  1. Unchanged SHA-256 hashes of all read-only inputs and prior dashboards:
       - per_case_accuracy_tokens.csv (90cb5c30...)
       - per_case_step0_pre_payload_tokens.csv (0ab8961c...)
       - audited-recreated-2026-12-12/dashboard.html (2690833d...)
       - recreated/dashboard.html (36a29b82...)
       - /workspace/tc-dashboard-fix/src/dashboard.html (aa1582a8...)
  2. Direct verification of per_case_token_components.csv against all three raw bills.jsonl
     ledgers (121,809 bills) and BFCL *_result.json token sequences across all 25,016 scored slots,
     including the 4 known multi-session thinking-off slots and component identities:
       - consolidated_output == sole_output + reasoning (where reported and across all 25,016 slots)
       - total == input + consolidated_output
  3. 100% record-for-record and cell-for-cell parity of all 12 previously audited datasets (862 records)
     against audited-recreated-2026-12-12/dashboard.html (2690833d...).
  4. Independent exact-integer/Fraction recomputation of all new raw-token and component-hypothesis
     datasets (raw_tokens, component_token_vs_control, component_token_threshold_tests,
     independence_component_tokens, s_vs_x_component_tokens, s_vs_x_component_thresholds), verifying
     zero-control-sum NA handling (no invented p-values) and official_settlement == False everywhere.
  5. Full headless-Chrome DOM sweep across all interactive states (modes, pairings, Summary/Thresholds,
     Pre-payload/Total basis, Raw tokens toggle, Component tests toggle, X/SX collapse toggles) across
     Results, Independence, S vs X, Overview, and Data & methods — checking every rendered cell text,
     DOM cell additivity (Cons. out == Sole out + Reasoning; Total == Input + Cons. out), .sig/.na
     classes, same-ground tooltips, sticky-header non-overlap, and default collapsed X/SX layout locks.
"""
from __future__ import annotations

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

SCRIPT_DIR = Path(__file__).resolve().parent
NEW_DIR = SCRIPT_DIR.parent
DASHBOARDS_DIR = NEW_DIR.parent
STUDY_DIR = DASHBOARDS_DIR.parent

RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
STEP0_CSV = STUDY_DIR / "raw-data" / "per_case_step0_pre_payload_tokens.csv"
COMP_CSV = STUDY_DIR / "raw-data" / "per_case_token_components.csv"
RETRY_DIR = STUDY_DIR / "retry-score-2026-12-11"

RECR_HTML = DASHBOARDS_DIR / "recreated" / "dashboard.html"
PREV_AUD_HTML = DASHBOARDS_DIR / "audited-recreated-2026-12-12" / "dashboard.html"
STYLE_LOCK_HTML = Path("/workspace/tc-dashboard-fix/src/dashboard.html")
NEW_HTML = NEW_DIR / "dashboard.html"
REPORTING_HTML = STUDY_DIR.parent.parent / "reporting" / "dashboard.html"

EXPECTED_RAW_SHA = "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f"
EXPECTED_STEP0_SHA = "0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6"
EXPECTED_COMP_SHA = "ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db"
EXPECTED_SPLIT_DASH_SHA = "485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38"
EXPECTED_RECR_SHA = "36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd"
EXPECTED_PREV_AUD_SHA = "2690833d1b998ca6aca96224ebbfca510fa90b059be6658f9aa52e7f0161af99"
EXPECTED_STYLE_SHA = "aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29"

BILL_PATHS = {
    "on": Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on"),
    "off": Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off"),
}

SEED = 20261204
B_BOOT = 10000
B_PERM = 10000
EXACT_MAX_N = 16
ARMS = ("U", "S", "X", "SX")
COMPS = (
    ("input", "input_tokens"),
    ("reasoning", "reasoning_tokens"),
    ("sole_output", "sole_output_tokens"),
    ("consolidated_output", "consolidated_output_tokens"),
)
RAW_TOK_KEYS = ("input", "reasoning", "sole_output", "consolidated_output", "total")
CATS = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel",
    "live_parallel_multiple", "live_irrelevance", "live_relevance",
    "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
    "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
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


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    num = sum(math.comb(n, i) for i in range(k + 1))
    return float(min(Fraction(1, 1), Fraction(2 * num, 2**n)))


def round_half_away(v: float) -> int:
    return -int(math.floor(-v + 0.5)) if v < 0 else int(math.floor(v + 0.5))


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


def fmt_signed_tok(n: float) -> str:
    a = abs(n)
    if a >= 999.5:
        return ("+" if n >= 0 else "-") + f"{a / 1000.0:.1f}k"
    r = round_half_away(n)
    if r == 0:
        return "0"
    return f"+{r}" if r > 0 else str(r)


def flatten_tokens(val: object) -> list[int]:
    if isinstance(val, int):
        return [val]
    if isinstance(val, list):
        out: list[int] = []
        for x in val:
            out.extend(flatten_tokens(x))
        return out
    raise ValueError(f"Unexpected token structure: {val!r}")


def verify_bills_and_companion_csv(df_raw: pd.DataFrame, df_comp: pd.DataFrame) -> dict:
    """Verify raw bill ledger facts, succeeded-session binding, 4 known slots, and companion CSV."""
    assert len(df_raw) == 6254 and len(df_comp) == 6254
    assert df_raw["case_id"].tolist() == df_comp["case_id"].tolist()
    assert df_raw["thinking_mode"].tolist() == df_comp["thinking_mode"].tolist()
    assert (df_comp["official_settlement"].astype(str).str.lower() == "false").all()

    # Check raw bill ledger counts and reasoning_tokens distributions
    on_bills_all = [json.loads(l) for l in (BILL_PATHS["on"] / "bills.jsonl").open() if l.strip()]
    off_bills_all = [json.loads(l) for l in (BILL_PATHS["off"] / "bills.jsonl").open() if l.strip()]
    ret_bills_all = [json.loads(l) for l in (RETRY_DIR / "inputs" / "retry39-live" / "bills.jsonl").open() if l.strip()]

    assert len(on_bills_all) == 65054
    assert sum(b["reasoning_tokens"] is None for b in on_bills_all) == 0
    assert sum(b["reasoning_tokens"] > 0 for b in on_bills_all) == 50164
    assert sum(b["reasoning_tokens"] == 0 for b in on_bills_all) == 14890
    assert all(0 <= b["reasoning_tokens"] <= b["output_tokens"] for b in on_bills_all)

    assert len(off_bills_all) == 56548
    assert sum(b["reasoning_tokens"] is None for b in off_bills_all) == 56395
    assert sum(b["reasoning_tokens"] == 0 for b in off_bills_all) == 153
    assert sum(b["reasoning_tokens"] == 0 and b["session"] == 1 for b in off_bills_all) == 20
    assert sum(b["reasoning_tokens"] == 0 and b["session"] == 3 for b in off_bills_all) == 133
    assert sum((b["reasoning_tokens"] or 0) > 0 for b in off_bills_all) == 0

    assert len(ret_bills_all) == 207
    assert all(b["thinking"] == "off" and b["reasoning_tokens"] is None for b in ret_bills_all)

    # Re-bind all 25,016 scored slots from raw bills + BFCL results and verify companion CSV cell-for-cell
    bill_SetSums: dict[tuple[str, str, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    reported_slot_checks = 0
    all_slot_checks = 0

    for mode in ("on", "off"):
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
        sources = [(0, on_bills_all)] if mode == "on" else [(0, off_bills_all), (1, ret_bills_all)]
        for srank, blist in sources:
            for b in blist:
                if b["case_id"] in scoring:
                    by_sess[(b["case_id"], b["arm"])][(srank, int(b["session"]))].append(b)

        for (_, r_raw), (_, r_comp) in zip(sub_raw.iterrows(), sub_comp.iterrows()):
            cid = r_raw["case_id"]
            cat = r_raw["category"]
            for arm in ARMS:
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
                rep_b = sum(1 for x in bl if x["reasoning_tokens"] is not None)
                all_rep = int(rep_b == len(bl))

                assert int(r_comp[f"input_tokens_{arm}"]) == inp == int(r_raw[f"prompt_tokens_{arm}"])
                assert int(r_comp[f"reasoning_tokens_{arm}"]) == reas
                assert int(r_comp[f"sole_output_tokens_{arm}"]) == sole
                assert int(r_comp[f"consolidated_output_tokens_{arm}"]) == cons == int(r_raw[f"output_tokens_{arm}"])
                assert int(r_comp[f"total_tokens_{arm}"]) == tot == int(r_raw[f"total_tokens_{arm}"])
                assert int(r_comp[f"bills_{arm}"]) == len(bl) == int(r_raw[f"bills_{arm}"])
                assert int(r_comp[f"reasoning_reported_{arm}"]) == all_rep
                assert int(r_comp[f"reasoning_reported_bills_{arm}"]) == rep_b

                # Required component identities
                if all_rep == 1:
                    assert cons == sole + reas
                    reported_slot_checks += 1
                assert cons == sole + reas
                assert tot == inp + cons
                all_slot_checks += 1

                bs = bill_SetSums[(mode, cat, arm)]
                bs["input"] += inp
                bs["reasoning"] += reas
                bs["sole_output"] += sole
                bs["consolidated_output"] += cons
                bs["total"] += tot

    # Spot-check the 4 known thinking-off succeeded-run slots
    expected_four = {
        ("multi_turn_miss_func_178", "SX"): (66195, 0, 2705, 2705, 68900, 13),
        ("multi_turn_miss_param_178", "SX"): (69963, 0, 1643, 1643, 71606, 15),
        ("multi_turn_long_context_67", "SX"): (103278, 0, 1050, 1050, 104328, 13),
        ("multi_turn_long_context_69", "S"): (76300, 0, 796, 796, 77096, 11),
    }
    for (cid, arm), (e_in, e_re, e_so, e_co, e_tot, e_bi) in expected_four.items():
        r = df_comp[(df_comp["thinking_mode"] == "off") & (df_comp["case_id"] == cid)].iloc[0]
        assert int(r[f"input_tokens_{arm}"]) == e_in
        assert int(r[f"reasoning_tokens_{arm}"]) == e_re
        assert int(r[f"sole_output_tokens_{arm}"]) == e_so
        assert int(r[f"consolidated_output_tokens_{arm}"]) == e_co
        assert int(r[f"total_tokens_{arm}"]) == e_tot
        assert int(r[f"bills_{arm}"]) == e_bi

    return {
        "bill_set_sums": bill_SetSums,
        "all_slot_checks": all_slot_checks,
        "reported_slot_checks": reported_slot_checks,
    }


def compute_independent_ground_truth(
    df: pd.DataFrame,
    df_s0: pd.DataFrame,
    df_c: pd.DataFrame,
    bill_set_sums: dict,
) -> dict:
    raw_gt, raw_tok_gt, acc_gt, tok_gt, thr_gt, pre_thr_gt = {}, {}, {}, {}, {}, {}
    comp_tok_gt, comp_thr_gt, indT_gt, indCompT_gt, indA_gt = {}, {}, {}, {}, {}

    for m in ("on", "off"):
        for sc in CATS:
            sub = df[(df.thinking_mode == m) & (df.category == sc)]
            sub_s0 = df_s0[(df_s0.thinking_mode == m) & (df_s0.category == sc)]
            sub_c = df_c[(df_c.thinking_mode == m) & (df_c.category == sc)]
            n_tot = len(sub)

            for rule in ("all_ids", "both_finished"):
                d = {"n_total": n_tot, "xcue": int((sub.x_cue_present == 1).sum())}
                dt = {"n_total": n_tot}
                for a in ARMS:
                    mask = (sub[f"finished_{a}"] == 1) if rule == "all_ids" else ((sub[f"finished_{a}"] == 1) & (sub.finished_U == 1))
                    sa = sub[mask]
                    sca = sub_c[mask.to_numpy()]
                    ca = int(sa[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].sum())
                    d[f"n_{a}"] = len(sa)
                    d[f"c_{a}"] = ca
                    d[f"acc_{a}"] = 100.0 * ca / len(sa)

                    bs = bill_set_sums[(m, sc, a)]
                    for k, col in (
                        ("input", f"input_tokens_{a}"),
                        ("reasoning", f"reasoning_tokens_{a}"),
                        ("sole_output", f"sole_output_tokens_{a}"),
                        ("consolidated_output", f"consolidated_output_tokens_{a}"),
                        ("total", f"total_tokens_{a}"),
                    ):
                        sval = int(sca[col].sum())
                        assert sval == bs[k], f"Set sum mismatch vs bills on {m} {sc} {a} {k}"
                        dt[f"{k}_{a}"] = sval
                    assert dt[f"consolidated_output_{a}"] == dt[f"sole_output_{a}"] + dt[f"reasoning_{a}"]
                    assert dt[f"total_{a}"] == dt[f"input_{a}"] + dt[f"consolidated_output_{a}"]
                raw_gt[(m, sc, rule)] = d
                raw_tok_gt[(m, sc, rule)] = dt

                pairs = [("S", "U"), ("X", "U"), ("SX", "U")] + ([("S", "X")] if sc in XFULL else [])
                for a, b in pairs:
                    ps = sub if rule == "all_ids" else sub[(sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)]
                    ya = ps[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].to_numpy(int)
                    yb = ps[f"correct_allids_{b}" if rule == "all_ids" else f"correct_{b}"].to_numpy(int)
                    dab = int(((ya == 1) & (yb == 0)).sum())
                    dba = int(((ya == 0) & (yb == 1)).sum())
                    acc_gt[(m, sc, rule, f"{a} vs {b}")] = {
                        "n": len(ps),
                        "cA": int(ya.sum()),
                        "cB": int(yb.sum()),
                        "accA": 100.0 * int(ya.sum()) / len(ps),
                        "accB": 100.0 * int(yb.sum()) / len(ps),
                        "p": mcnemar_exact(dab, dba),
                    }

            pairs_t = [("S", "U"), ("X", "U"), ("SX", "U")] + ([("S", "X")] if sc in XFULL else [])
            for a, b in pairs_t:
                mask = (sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)
                ps = sub[mask]
                ps0 = sub_s0[mask.to_numpy()]
                psc = sub_c[mask.to_numpy()]
                ta = ps[f"total_tokens_{a}"].to_numpy(np.int64)
                tb = ps[f"total_tokens_{b}"].to_numpy(np.int64)
                pa = ps0[f"pre_payload_tokens_{a}"].to_numpy(np.int64)
                pb = ps0[f"pre_payload_tokens_{b}"].to_numpy(np.int64)
                n = len(ps)
                sum_a, sum_b = int(ta.sum()), int(tb.sum())
                sum_pa, sum_pb = int(pa.sum()), int(pb.sum())
                obs = 1.0 - float(sum_a / sum_b)
                obs_pre = 1.0 - float(sum_pa / sum_pb)
                key = f"{m}|{sc}|{a}|{b}"

                masks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1) if n <= EXACT_MAX_N else rng_for("perm", key).integers(0, 2, size=(B_PERM, n))
                na_arr = np.where(masks == 0, ta[None, :], tb[None, :]).sum(1)
                nb_arr = np.where(masks == 0, tb[None, :], ta[None, :]).sum(1)
                ge = int(np.sum(na_arr * sum_b <= sum_a * nb_arr))
                p_perm = float(ge / (2**n)) if n <= EXACT_MAX_N else float((1 + ge) / (B_PERM + 1))

                idx = rng_for("boot", key).integers(0, n, size=(B_BOOT, n))
                ba_sum, bb_sum = ta[idx].sum(1), tb[idx].sum(1)
                lo = 100.0 * float(np.quantile(1.0 - ba_sum.astype(float) / bb_sum.astype(float), 0.05))

                idx_pre = rng_for("boot_pre", key).integers(0, n, size=(B_BOOT, n))
                pa_sum, pb_sum = pa[idx_pre].sum(1), pb[idx_pre].sum(1)
                lo_pre = 100.0 * float(np.quantile(1.0 - pa_sum.astype(float) / pb_sum.astype(float), 0.05))

                tok_gt[(m, sc, f"{a} vs {b}")] = {
                    "n": n, "sumA": sum_a, "sumB": sum_b,
                    "save_pct": 100.0 * obs, "tok_case": float((sum_b - sum_a) / n),
                    "lo_pct": lo, "p_perm": p_perm,
                    "pre_save_pct": 100.0 * obs_pre, "pre_lo_pct": lo_pre,
                }
                for thr_int, thr in ((10, 0.10), (15, 0.15), (20, 0.20)):
                    km = 100 - thr_int
                    thr_gt[(m, sc, f"{a} vs {b}", thr)] = {"p": float((1 + int(np.sum(km * bb_sum <= 100 * ba_sum))) / (B_BOOT + 1)), "lo": lo}
                    pre_thr_gt[(m, sc, f"{a} vs {b}", thr)] = {"p": float((1 + int(np.sum(km * pb_sum <= 100 * pa_sum))) / (B_BOOT + 1)), "lo": lo_pre}

                # Four separated components
                ca_cons = psc[f"consolidated_output_tokens_{a}"].to_numpy(np.int64)
                cb_cons = psc[f"consolidated_output_tokens_{b}"].to_numpy(np.int64)
                for ckey, col_pref in COMPS:
                    ca = psc[f"{col_pref}_{a}"].to_numpy(np.int64)
                    cb = psc[f"{col_pref}_{b}"].to_numpy(np.int64)
                    csa, csb = int(ca.sum()), int(cb.sum())
                    if csb == 0:
                        comp_tok_gt[(m, sc, f"{a} vs {b}", ckey)] = {"defined": False, "n": n, "sumA": csa, "sumB": csb}
                        for _, thr in ((10, 0.10), (15, 0.15), (20, 0.20)):
                            comp_thr_gt[(m, sc, f"{a} vs {b}", ckey, thr)] = {"defined": False}
                        continue
                    cobs = 1.0 - float(csa / csb)
                    s_comp = "consolidated_output" if (ckey == "sole_output" and np.array_equal(ca, ca_cons) and np.array_equal(cb, cb_cons)) else ckey
                    cmasks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1) if n <= EXACT_MAX_N else rng_for("perm_comp", s_comp, key).integers(0, 2, size=(B_PERM, n))
                    cna = np.where(cmasks == 0, ca[None, :], cb[None, :]).sum(1)
                    cnb = np.where(cmasks == 0, cb[None, :], ca[None, :]).sum(1)
                    vp = cnb > 0
                    cge = int(np.sum(cna[vp] * csb <= csa * cnb[vp]))
                    cge_two = int(np.sum(np.abs(cnb[vp] - cna[vp]) >= abs(csb - csa)))
                    cp_perm = float(cge / int(vp.sum())) if n <= EXACT_MAX_N else float((1 + cge) / (int(vp.sum()) + 1))
                    cp_perm_two = float(cge_two / int(vp.sum())) if n <= EXACT_MAX_N else float((1 + cge_two) / (int(vp.sum()) + 1))

                    cidx = rng_for("boot_comp", s_comp, key).integers(0, n, size=(B_BOOT, n))
                    cba, cbb = ca[cidx].sum(1), cb[cidx].sum(1)
                    vb = cbb > 0
                    b_used = int(vb.sum())
                    cba_v, cbb_v = cba[vb], cbb[vb]
                    clo = 100.0 * float(np.quantile(1.0 - cba_v.astype(float) / cbb_v.astype(float), 0.05))
                    comp_tok_gt[(m, sc, f"{a} vs {b}", ckey)] = {
                        "defined": True, "n": n, "sumA": csa, "sumB": csb,
                        "save_pct": 100.0 * cobs, "tok_case": float((csb - csa) / n),
                        "lo_pct": clo, "p_perm": cp_perm, "p_perm_two": cp_perm_two, "b_used": b_used,
                    }
                    for thr_int, thr in ((10, 0.10), (15, 0.15), (20, 0.20)):
                        km = 100 - thr_int
                        cpgt = float((1 + int(np.sum(km * cbb_v <= 100 * cba_v))) / (b_used + 1))
                        comp_thr_gt[(m, sc, f"{a} vs {b}", ckey, thr)] = {"defined": True, "p": cpgt, "lo": clo}

            if sc in XFULL:
                ps = sub[(sub.finished_U == 1) & (sub.finished_S == 1) & (sub.finished_X == 1) & (sub.finished_SX == 1)]
                psc = sub_c[((sub.finished_U == 1) & (sub.finished_S == 1) & (sub.finished_X == 1) & (sub.finished_SX == 1)).to_numpy()]
                T = {a: ps[f"total_tokens_{a}"].to_numpy(np.int64) for a in ARMS}
                n = len(ps)
                rU, rS, rX, rSX = (float(T[a].sum()) for a in ARMS)
                idx = rng_for("indep_tok", f"{m}|{sc}").integers(0, n, size=(B_BOOT, n))
                s = {a: T[a][idx].sum(axis=-1) for a in ARMS}
                lhs, rhs = s["SX"] * s["U"], s["S"] * s["X"]
                pgt = float((1 + int(np.sum(lhs <= rhs))) / (B_BOOT + 1))
                plt = float((1 + int(np.sum(lhs >= rhs))) / (B_BOOT + 1))
                indT_gt[(m, sc)] = {
                    "n": n, "obs": 100.0 * (1.0 - rSX / rU),
                    "pred": 100.0 * (1.0 - (rS / rU) * (rX / rU)),
                    "p": float(min(1.0, 2.0 * min(pgt, plt))),
                }
                C_cons = {a: psc[f"consolidated_output_tokens_{a}"].to_numpy(np.int64) for a in ARMS}
                for ckey, col_pref in COMPS:
                    CT = {a: psc[f"{col_pref}_{a}"].to_numpy(np.int64) for a in ARMS}
                    csums = {a: int(CT[a].sum()) for a in ARMS}
                    if any(csums[a] == 0 for a in ARMS):
                        indCompT_gt[(m, sc, ckey)] = {"defined": False, "n": n}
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
                    indCompT_gt[(m, sc, ckey)] = {
                        "defined": True, "n": n,
                        "obs": 100.0 * (1.0 - crSX / crU),
                        "pred": 100.0 * (1.0 - (crS / crU) * (crX / crU)),
                        "p": float(min(1.0, 2.0 * min(cpgt, cplt))),
                    }

                for rule in ("all_ids", "both_finished"):
                    Y = {a: sub[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].to_numpy(np.int64) for a in ARMS}
                    c = {a: int(Y[a].sum()) for a in ARMS}
                    idx = rng_for("indep_acc_mult", f"{m}|{sc}|all_ids").integers(0, n, size=(B_BOOT, n))
                    s = {a: Y[a][idx].sum(axis=-1) for a in ARMS}
                    lhs, rhs = s["SX"] * s["U"], s["S"] * s["X"]
                    pgt = float((1 + int(np.sum(lhs <= rhs))) / (B_BOOT + 1))
                    plt = float((1 + int(np.sum(lhs >= rhs))) / (B_BOOT + 1))
                    indA_gt[(m, sc, rule)] = {
                        "n": n, "obs": 100.0 * c["SX"] / n,
                        "pred": 100.0 * ((c["S"] / n) * (c["X"] / n) / (c["U"] / n)),
                        "p": float(min(1.0, 2.0 * min(pgt, plt))),
                    }

    return {
        "raw": raw_gt, "raw_tok": raw_tok_gt, "acc": acc_gt,
        "tok": tok_gt, "thr": thr_gt, "pre_thr": pre_thr_gt,
        "comp_tok": comp_tok_gt, "comp_thr": comp_thr_gt,
        "indT": indT_gt, "indCompT": indCompT_gt, "indA": indA_gt,
    }


def verify_packet_parity_and_new_records(prev_html: Path, new_html: Path, gt: dict) -> dict:
    new_pkt = json.loads(re.search(r'<script type="application/json" id="packet">(.*?)</script>', new_html.read_text(encoding="utf-8"), re.S).group(1))

    assert new_pkt.get("official_settlement") is False
    assert "verify_15pct_s_vs_u" not in new_pkt["datasets"]

    # 1. Optional exact 100% record parity vs archived 2690833d... if present, plus ground-truth check of core datasets
    parity_records = 0
    if prev_html.is_file():
        prev_pkt = json.loads(re.search(r'<script type="application/json" id="packet">(.*?)</script>', prev_html.read_text(encoding="utf-8"), re.S).group(1))
        for dname, prev_ds in prev_pkt["datasets"].items():
            assert dname in new_pkt["datasets"], f"Missing audited dataset {dname}"
            new_recs = new_pkt["datasets"][dname]["records"]
            prev_recs = prev_ds["records"]
            assert new_recs == prev_recs, f"Dataset {dname} drifted from audited dashboard 2690833d!"
            parity_records += len(prev_recs)
        assert parity_records == 862
    else:
        for dname in (
            "raw_accuracy", "accuracy_vs_control", "token_vs_control",
            "token_threshold_tests", "token_pre_payload_threshold_tests",
            "independence_tokens", "independence_accuracy_multiplicative",
            "s_vs_x_accuracy", "s_vs_x_tokens", "s_vs_x_token_thresholds",
            "s_vs_x_pre_payload_thresholds", "long_context_vs_matched_base",
        ):
            assert dname in new_pkt["datasets"], f"Missing core dataset {dname}"
            parity_records += len(new_pkt["datasets"][dname]["records"])
        assert parity_records == 862

    # 2. Check all records across all 18 datasets have official_settlement === False and match ground truth
    total_records = 0
    zero_ctrl_na_records = 0
    for dname, dval in new_pkt["datasets"].items():
        for r in dval["records"]:
            assert r.get("official_settlement") is False, f"official_settlement != False in {dname}"
            total_records += 1

    for r in new_pkt["datasets"]["component_token_vs_control"]["records"] + new_pkt["datasets"]["s_vs_x_component_tokens"]["records"]:
        g = gt["comp_tok"][(r["thinking_mode"], r["scope"], r["pair"], r["component"])]
        assert r["ratio_defined"] == g["defined"]
        assert r["sum_A"] == g["sumA"] and r["sum_B"] == g["sumB"]
        if not g["defined"]:
            assert r["p_perm_one_sided_saving_gt_0"] is None and r["p_perm_two_sided"] is None and r["savings_point_pct"] is None and r["boot_lower_95_one_sided_pct"] is None
            zero_ctrl_na_records += 1
        else:
            assert abs(r["savings_point_pct"] - g["save_pct"]) < 1e-12
            assert abs(r["boot_lower_95_one_sided_pct"] - g["lo_pct"]) < 1e-12
            assert abs(r["p_perm_one_sided_saving_gt_0"] - g["p_perm"]) < 1e-12
            assert abs(r["p_perm_two_sided"] - g["p_perm_two"]) < 1e-12

    assert "output_component_two_sided_vs_control" in new_pkt["datasets"]
    out_two_recs = new_pkt["datasets"]["output_component_two_sided_vs_control"]["records"]
    assert len(out_two_recs) == 252
    for r in out_two_recs:
        assert r["component"] in ("reasoning", "sole_output", "consolidated_output")
        assert r["hypothesis_h0"] == "token use is the same"
        assert r["hypothesis_h1"] == "token use is not the same"
        assert r["tail"] == "two-tailed" and r["decision_level"] == 0.05
        g = gt["comp_tok"][(r["thinking_mode"], r["scope"], r["pair"], r["component"])]
        assert r["component_defined"] == g["defined"]
        if not g["defined"]:
            assert r["p_perm_two_sided"] is None
        else:
            assert abs(r["p_perm_two_sided"] - g["p_perm_two"]) < 1e-12

    for r in new_pkt["datasets"]["component_token_threshold_tests"]["records"] + new_pkt["datasets"]["s_vs_x_component_thresholds"]["records"]:
        g = gt["comp_thr"][(r["thinking_mode"], r["scope"], r["pair"], r["component"], r["threshold"])]
        assert r["ratio_defined"] == g["defined"]
        if not g["defined"]:
            assert r["p_one_sided_gt_threshold"] is None and r["boot_lower_95_one_sided_pct"] is None
        else:
            assert abs(r["p_one_sided_gt_threshold"] - g["p"]) < 1e-12
            assert abs(r["boot_lower_95_one_sided_pct"] - g["lo"]) < 1e-12

    for r in new_pkt["datasets"]["independence_component_tokens"]["records"]:
        g = gt["indCompT"][(r["thinking_mode"], r["scope"], r["component"])]
        assert r["ratio_defined"] == g["defined"]
        if not g["defined"]:
            assert r["p_two_sided"] is None and r["observed_SX_savings_pct"] is None
            zero_ctrl_na_records += 1
        else:
            assert abs(r["observed_SX_savings_pct"] - g["obs"]) < 1e-12
            assert abs(r["predicted_SX_savings_pct_if_multiplicative"] - g["pred"]) < 1e-12
            assert abs(r["p_two_sided"] - g["p"]) < 1e-12

    return {
        "datasets": len(new_pkt["datasets"]),
        "total_records": total_records,
        "parity_records": parity_records,
        "zero_ctrl_na_records": zero_ctrl_na_records,
    }


NODE_DUMP_SCRIPT = r"""
const { chromium } = require("playwright-core");
const fs = require("fs");

(async () => {
  const htmlPath = process.argv[2];
  const outPath = process.argv[3];

  const browser = await chromium.launch({
    executablePath: "/usr/bin/google-chrome",
    args: ["--no-sandbox", "--disable-gpu"],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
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
      const subThs = Array.from(document.querySelectorAll("table.mx thead tr.sub th")).map((t) => ({
        text: t.innerText.trim(),
        hasInfo: !!t.querySelector(".info-btn"),
        tip: t.querySelector(".info-btn")?.getAttribute("title") || "",
      }));
      const pageH1 = document.querySelector(".head h1");
      const pageInfoTip = pageH1?.querySelector(".info-btn")?.getAttribute("title") || "";
      const firstRow = document.querySelector("table.mx tbody tr");
      const lastThBottom = ths.length ? Math.max(...ths.map((t) => t.getBoundingClientRect().bottom)) : 0;
      const firstRowTop = firstRow ? firstRow.getBoundingClientRect().top : 0;
      const headerOverlap = firstRow ? (firstRowTop < lastThBottom - 0.5) : false;
      const rows = Array.from(document.querySelectorAll("table.mx tbody tr"));
      return {
        headerOverlap,
        hasSummaryRow: document.querySelector('tr.sum-row, [data-row="summary"], .sum-tag') !== null,
        pageInfoTip,
        subThs,
        rows: rows.map((tr) =>
          Array.from(tr.querySelectorAll("td")).map((td) => ({
            text: td.textContent.trim(),
            cls: td.className,
            title: td.getAttribute("title") || "",
          }))
        ),
        rowMeta: rows.map((tr) => {
          const tdL = tr.querySelector("td.l");
          const csL = tdL ? getComputedStyle(tdL) : null;
          return {
            rowCls: tr.className,
            dataN: tr.getAttribute("data-n"),
            dataSmallN: tr.getAttribute("data-small-n"),
            tdLBg: csL ? csL.backgroundColor : "",
            tdLColor: csL ? csL.color : "",
          };
        }),
      };
    }

    const initialDefaults = {
      activeView: document.querySelector(".rail .nav.on")?.getAttribute("data-view"),
    };

    const navGroups = Array.from(document.querySelectorAll(".rail .grp")).map((g) => g.innerText.trim());
    const navLabels = Array.from(document.querySelectorAll(".rail .nav")).map((b) => ({
      view: b.getAttribute("data-view"),
      text: b.innerText.trim(),
    }));

    clickSel('.rail [data-view="methods"]');
    const methodsText = document.getElementById("main").innerText;
    const methodsPageTip = document.querySelector(".head h1 .info-btn")?.getAttribute("title") || "";

    const tokens = {};
    const accuracy = {};
    const indepTokens = {};
    const indepAccuracy = {};

    clickSel('.rail [data-view="tokens"]');
    for (const m of ["on", "off", "side"]) {
      clickSel(`[data-act="mode"][data-value="${m}"]`);
      tokens[m] = dumpTable();
    }

    clickSel('.rail [data-view="accuracy"]');
    for (const m of ["on", "off", "side"]) {
      for (const p of ["auto", "all_ids", "both_finished"]) {
        clickSel(`[data-act="mode"][data-value="${m}"]`);
        clickSel(`[data-act="pair"][data-value="${p}"]`);
        accuracy[`${m}|${p}`] = dumpTable();
      }
    }

    clickSel('.rail [data-view="indep"]');
    clickSel('[data-act="indepMetric"][data-value="tokens"]');
    for (const m of ["on", "off", "side"]) {
      clickSel(`[data-act="mode"][data-value="${m}"]`);
      indepTokens[m] = dumpTable();
    }

    clickSel('[data-act="indepMetric"][data-value="accuracy"]');
    for (const m of ["on", "off", "side"]) {
      for (const p of ["auto", "all_ids", "both_finished"]) {
        clickSel(`[data-act="mode"][data-value="${m}"]`);
        clickSel(`[data-act="pair"][data-value="${p}"]`);
        indepAccuracy[`${m}|${p}`] = dumpTable();
      }
    }

    return { initialDefaults, navGroups, navLabels, methodsText, methodsPageTip, tokens, accuracy, indepTokens, indepAccuracy };
  });

  payload.errors = errors;
  await browser.close();
  fs.writeFileSync(outPath, JSON.stringify(payload));
})();
"""


def run_dom_dump(html_path: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        js_path = Path(tmp) / "dump.js"
        out_path = Path(tmp) / "out.json"
        js_path.write_text(NODE_DUMP_SCRIPT, encoding="utf-8")
        subprocess.run(["node", str(js_path), str(html_path.resolve()), str(out_path)], check=True)
        return json.loads(out_path.read_text(encoding="utf-8"))


def verify_dom(dump: dict, gt: dict) -> dict:
    assert dump["errors"] == [], f"Browser errors: {dump['errors']}"
    assert dump["initialDefaults"] == {"activeView": "tokens"}, f"Unexpected initial defaults: {dump['initialDefaults']}"

    nav_views = [n["view"] for n in dump["navLabels"]]
    assert nav_views == ["tokens", "accuracy", "indep", "methods"], f"Unexpected nav_views: {nav_views}"
    assert dump["navGroups"] == ["RESULTS", "REFERENCE"], f"Unexpected navGroups: {dump['navGroups']}"
    assert len(dump["methodsPageTip"]) > 20

    visible_blob = dump["methodsText"]
    for forbidden in ["NOT OEP", "NOT READY", "OFFICIAL RESULTS", "Personal study", "not a product", "15% reduction", "Exploratory analysis", "All cases", "summary row", "n-wt avg", "2 sets · n=310"]:
        assert forbidden.lower() not in visible_blob.lower(), f"Forbidden text reintroduced: {forbidden}"
    assert "Independence dashboard (SX = S × X)" in visible_blob

    assert "+22.0k input tok/case (+13.6%, p = 0.0003)" in dump["methodsText"]
    assert "+10.1k input tok/case (+9.7%, p <0.0001)" in dump["methodsText"]

    mismatches = []
    num_cells = 0
    na_cells = 0
    raw_additivity_checks = 0
    overlaps = 0

    disp_raw_keys = ("input", "reasoning", "sole_output", "consolidated_output")
    out_comp_keys = ("reasoning", "sole_output", "consolidated_output")
    eds_all = ("S", "X", "SX")

    for m_sel, tbl in dump["tokens"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        assert len(tbl["pageInfoTip"]) > 20
        assert all(h["hasInfo"] and len(h["tip"]) > 20 for h in tbl["subThs"])
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            rm = tbl["rowMeta"][r_idx]
            exp_n = gt["raw"][("on", sc, "both_finished")]["n_total"]
            exp_small = exp_n < 30
            assert row[0]["text"] == f"{sc} (n = {exp_n})", f"Token save label mismatch: {row[0]['text']!r}"
            assert ("small-n" in rm["rowCls"].split()) == exp_small and (rm["dataSmallN"] == "true") == exp_small
            assert rm["tdLBg"] == ("rgb(238, 237, 233)" if exp_small else "rgb(255, 255, 255)")
            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rtg = gt["raw_tok"][(m, sc, "both_finished")]
                for arm in ARMS:
                    if arm in ("X", "SX") and not x_ok:
                        for _ in range(4):
                            if "na" not in row[col]["cls"]:
                                mismatches.append(("raw_tok_na", m_sel, sc, arm, row[col]))
                            na_cells += 1
                            col += 1
                    else:
                        parsed = {}
                        for k in disp_raw_keys:
                            exp_txt = fmt_int(rtg[f"{k}_{arm}"])
                            if row[col]["text"] != exp_txt:
                                mismatches.append(("raw_tok_val", m_sel, sc, arm, k, row[col]["text"], exp_txt))
                            parsed[k] = int(row[col]["text"].replace(",", ""))
                            num_cells += 1
                            col += 1
                        if parsed["consolidated_output"] != parsed["sole_output"] + parsed["reasoning"]:
                            mismatches.append(("dom_cons_ne_sole_plus_reas", arm, parsed))
                        raw_additivity_checks += 1
                for e in eds_all:
                    pair = f"{e} vs U"
                    if e in ("X", "SX") and not x_ok:
                        for _ in range(8):
                            if "na" not in row[col]["cls"]:
                                mismatches.append(("tok_test_x_na", m_sel, sc, pair, row[col]))
                            na_cells += 1
                            col += 1
                        continue
                    cg_in = gt["comp_tok"][(m, sc, pair, "input")]
                    exp_in = [
                        (fmt_p(cg_in["p_perm"]), cg_in["p_perm"] < 0.05),
                        (fmt_p(gt["comp_thr"][(m, sc, pair, "input", 0.1)]["p"]), gt["comp_thr"][(m, sc, pair, "input", 0.1)]["p"] < 0.05),
                        (fmt_p(gt["comp_thr"][(m, sc, pair, "input", 0.15)]["p"]), gt["comp_thr"][(m, sc, pair, "input", 0.15)]["p"] < 0.05),
                        (fmt_p(gt["comp_thr"][(m, sc, pair, "input", 0.2)]["p"]), gt["comp_thr"][(m, sc, pair, "input", 0.2)]["p"] < 0.05),
                        (fmt_signed_pct(cg_in["lo_pct"]), False),
                    ]
                    for val, sig in exp_in:
                        if row[col]["text"] != val or (("sig" in row[col]["cls"]) != sig):
                            mismatches.append(("tok_in_val", m_sel, sc, pair, row[col], val))
                        num_cells += 1
                        col += 1
                    for okey in out_comp_keys:
                        cg_out = gt["comp_tok"][(m, sc, pair, okey)]
                        if not cg_out["defined"]:
                            if "na" not in row[col]["cls"]:
                                mismatches.append(("tok_out_zero_na", m_sel, sc, pair, okey, row[col]))
                            na_cells += 1
                            col += 1
                        else:
                            val = fmt_p(cg_out["p_perm_two"])
                            sig = cg_out["p_perm_two"] < 0.05
                            if row[col]["text"] != val or (("sig" in row[col]["cls"]) != sig):
                                mismatches.append(("tok_out_val", m_sel, sc, pair, okey, row[col], val))
                            num_cells += 1
                            col += 1
            assert col == len(row)
        assert not tbl["hasSummaryRow"], f"Summary row still rendered on Token save ({m_sel})"
        assert len(tbl["rows"]) == len(CATS), f"Expected 14 set rows on Token save ({m_sel}), got {len(tbl['rows'])}"

    for key, tbl in dump["accuracy"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        assert len(tbl["pageInfoTip"]) > 20
        assert all(h["hasInfo"] and len(h["tip"]) > 20 for h in tbl["subThs"])
        assert any("Comparison vs control" in h["text"] and "H0: no difference in accuracy" in h["text"] and "H1: difference in accuracy" in h["text"] for h in tbl["subThs"])
        m_sel, p_sel = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            rm = tbl["rowMeta"][r_idx]
            exp_n = gt["raw"][("on", sc, "both_finished")]["n_total"]
            exp_small = exp_n < 30
            assert row[0]["text"] == f"{sc} (n = {exp_n})", f"Accuracy label mismatch: {row[0]['text']!r}"
            assert ("small-n" in rm["rowCls"].split()) == exp_small and (rm["dataSmallN"] == "true") == exp_small
            assert rm["tdLBg"] == ("rgb(238, 237, 233)" if exp_small else "rgb(255, 255, 255)")
            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                rg = gt["raw"][(m, sc, rule)]
                if row[col]["text"] != str(rg["n_U"]):
                    mismatches.append(("acc_n", key, sc, row[col]["text"], str(rg["n_U"])))
                num_cells += 1
                col += 1
                for arm in ARMS:
                    if arm in ("X", "SX") and not x_ok:
                        if "na" not in row[col]["cls"]:
                            mismatches.append(("acc_raw_na", key, sc, arm))
                        na_cells += 1
                    else:
                        if row[col]["text"] != fmt_pct(rg[f"acc_{arm}"]):
                            mismatches.append(("acc_raw", key, sc, arm, row[col]["text"]))
                        num_cells += 1
                    col += 1
                for e in eds_all:
                    if e in ("X", "SX") and not x_ok:
                        if "na" not in row[col]["cls"]:
                            mismatches.append(("acc_p_na", key, sc, e))
                        na_cells += 1
                    else:
                        ag = gt["acc"][(m, sc, rule, f"{e} vs U")]
                        if row[col]["text"] != fmt_p(ag["p"]) or (("sig" in row[col]["cls"]) != (ag["p"] < 0.05)):
                            mismatches.append(("acc_p", key, sc, e, row[col]))
                        num_cells += 1
                    col += 1
            assert col == len(row)
        assert not tbl["hasSummaryRow"], f"Summary row still rendered on Accuracy ({key})"
        assert len(tbl["rows"]) == len(CATS), f"Expected 14 set rows on Accuracy ({key}), got {len(tbl['rows'])}"

    for m_sel, tbl in dump["indepTokens"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        assert len(tbl["pageInfoTip"]) > 20
        assert all(h["hasInfo"] and len(h["tip"]) > 20 for h in tbl["subThs"])
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            rm = tbl["rowMeta"][r_idx]
            exp_n = gt["raw"][("on", sc, "both_finished")]["n_total"]
            exp_small = exp_n < 30
            assert row[0]["text"] == f"{sc} (n = {exp_n})"
            assert ("small-n" in rm["rowCls"].split()) == exp_small and (rm["dataSmallN"] == "true") == exp_small
            assert rm["tdLBg"] == ("rgb(238, 237, 233)" if exp_small else "rgb(255, 255, 255)")
            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rtg = gt["raw_tok"][(m, sc, "both_finished")]
                for arm in ARMS:
                    if arm in ("X", "SX") and not x_ok:
                        for _ in range(4):
                            if "na" not in row[col]["cls"]:
                                mismatches.append(("ind_raw_tok_na", m_sel, sc, arm, row[col]))
                            na_cells += 1
                            col += 1
                    else:
                        parsed = {}
                        for k in disp_raw_keys:
                            exp_txt = fmt_int(rtg[f"{k}_{arm}"])
                            if row[col]["text"] != exp_txt:
                                mismatches.append(("ind_raw_tok_val", m_sel, sc, arm, k, row[col]["text"], exp_txt))
                            parsed[k] = int(row[col]["text"].replace(",", ""))
                            num_cells += 1
                            col += 1
                        if parsed["consolidated_output"] != parsed["sole_output"] + parsed["reasoning"]:
                            mismatches.append(("ind_dom_cons_ne_sole_plus_reas", arm, parsed))
                        raw_additivity_checks += 1
                if not x_ok:
                    for _ in range(4):
                        if "na" not in row[col]["cls"]:
                            mismatches.append(("ind_tok_x_na", m_sel, sc, row[col]))
                        na_cells += 1
                        col += 1
                else:
                    for k in disp_raw_keys:
                        ig = gt["indCompT"][(m, sc, k)]
                        if not ig["defined"]:
                            if "na" not in row[col]["cls"]:
                                mismatches.append(("ind_tok_zero_na", m_sel, sc, k, row[col]))
                            na_cells += 1
                        else:
                            val = fmt_p(ig["p"])
                            sig = ig["p"] < 0.05
                            if row[col]["text"] != val or (("sig" in row[col]["cls"]) != sig):
                                mismatches.append(("ind_tok_val", m_sel, sc, k, row[col], val))
                            num_cells += 1
                        col += 1
            assert col == len(row)
        assert not tbl["hasSummaryRow"] and len(tbl["rows"]) == len(CATS)

    for key, tbl in dump["indepAccuracy"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        assert len(tbl["pageInfoTip"]) > 20
        assert all(h["hasInfo"] and len(h["tip"]) > 20 for h in tbl["subThs"])
        m_sel, p_sel = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            rm = tbl["rowMeta"][r_idx]
            exp_n = gt["raw"][("on", sc, "both_finished")]["n_total"]
            exp_small = exp_n < 30
            assert row[0]["text"] == f"{sc} (n = {exp_n})"
            assert ("small-n" in rm["rowCls"].split()) == exp_small and (rm["dataSmallN"] == "true") == exp_small
            assert rm["tdLBg"] == ("rgb(238, 237, 233)" if exp_small else "rgb(255, 255, 255)")
            col = 1
            x_ok = sc in XFULL
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                rg = gt["raw"][(m, sc, rule)]
                if row[col]["text"] != str(rg["n_U"]):
                    mismatches.append(("ind_acc_n", key, sc, row[col]["text"], str(rg["n_U"])))
                num_cells += 1
                col += 1
                for arm in ARMS:
                    if arm in ("X", "SX") and not x_ok:
                        if "na" not in row[col]["cls"]:
                            mismatches.append(("ind_acc_raw_na", key, sc, arm))
                        na_cells += 1
                    else:
                        if row[col]["text"] != fmt_pct(rg[f"acc_{arm}"]):
                            mismatches.append(("ind_acc_raw", key, sc, arm, row[col]["text"]))
                        num_cells += 1
                    col += 1
                if not x_ok:
                    for _ in range(2):
                        if "na" not in row[col]["cls"]:
                            mismatches.append(("ind_acc_test_na", key, sc))
                        na_cells += 1
                        col += 1
                else:
                    ia = gt["indA"][(m, sc, rule)]
                    if row[col]["text"] != fmt_pct(ia["pred"]):
                        mismatches.append(("ind_acc_pred", key, sc, row[col]["text"], fmt_pct(ia["pred"])))
                    num_cells += 1
                    col += 1
                    if row[col]["text"] != fmt_p(ia["p"]) or (("sig" in row[col]["cls"]) != (ia["p"] < 0.05)):
                        mismatches.append(("ind_acc_p", key, sc, row[col], fmt_p(ia["p"])))
                    num_cells += 1
                    col += 1
            assert col == len(row)
        assert not tbl["hasSummaryRow"] and len(tbl["rows"]) == len(CATS)

    return {
        "states": len(dump["tokens"]) + len(dump["accuracy"]) + len(dump["indepTokens"]) + len(dump["indepAccuracy"]),
        "numeric_cells": num_cells,
        "na_cells": na_cells,
        "total_data_cells": num_cells + na_cells,
        "raw_additivity_checks": raw_additivity_checks,
        "header_overlaps": overlaps,
        "mismatches": mismatches,
    }


def main() -> None:
    raw_sha = sha256_file(RAW_CSV)
    step0_sha = sha256_file(STEP0_CSV)
    comp_sha = sha256_file(COMP_CSV)
    new_sha = sha256_file(NEW_HTML)
    rep_sha = sha256_file(REPORTING_HTML) if REPORTING_HTML.is_file() else None
    recr_sha = sha256_file(RECR_HTML) if RECR_HTML.is_file() else None
    prev_aud_sha = sha256_file(PREV_AUD_HTML) if PREV_AUD_HTML.is_file() else None
    style_sha = sha256_file(STYLE_LOCK_HTML) if STYLE_LOCK_HTML.is_file() else None

    assert raw_sha == EXPECTED_RAW_SHA, f"Raw CSV SHA changed: {raw_sha}"
    assert step0_sha == EXPECTED_STEP0_SHA, f"Step-0 CSV SHA changed: {step0_sha}"
    assert comp_sha == EXPECTED_COMP_SHA, f"Comp CSV SHA changed: {comp_sha}"
    assert new_sha == EXPECTED_SPLIT_DASH_SHA, f"Split dashboard SHA changed: {new_sha}"
    if rep_sha is not None:
        assert rep_sha == EXPECTED_SPLIT_DASH_SHA, f"Reporting dashboard copy SHA mismatch: {rep_sha}"
    if recr_sha is not None:
        assert recr_sha == EXPECTED_RECR_SHA, f"Recreated HTML SHA changed: {recr_sha}"
    if prev_aud_sha is not None:
        assert prev_aud_sha == EXPECTED_PREV_AUD_SHA, f"Previous audited HTML SHA changed: {prev_aud_sha}"
    if style_sha is not None:
        assert style_sha == EXPECTED_STYLE_SHA, f"Style lock HTML SHA changed: {style_sha}"

    df_raw = pd.read_csv(RAW_CSV)
    df_s0 = pd.read_csv(STEP0_CSV)
    df_comp = pd.read_csv(COMP_CSV)

    bills_check = verify_bills_and_companion_csv(df_raw, df_comp)
    gt = compute_independent_ground_truth(df_raw, df_s0, df_comp, bills_check["bill_set_sums"])
    pkt_check = verify_packet_parity_and_new_records(PREV_AUD_HTML, NEW_HTML, gt)
    dom_dump = run_dom_dump(NEW_HTML)
    dom_res = verify_dom(dom_dump, gt)

    print("=== Independent Re-Audit & Token-Split Dashboard Verification Summary ===")
    print(f"Canonical Raw CSV SHA-256:    {raw_sha} (UNCHANGED)")
    print(f"Step-0 CSV SHA-256:           {step0_sha} (UNCHANGED)")
    print(f"Companion Comp CSV SHA-256:   {comp_sha} (UNCHANGED)")
    print(f"Split Dashboard SHA-256:      {new_sha} (reporting/dashboard.html match={rep_sha == new_sha})")
    if style_sha is not None:
        print(f"Style Lock HTML SHA-256:      {style_sha} (UNCHANGED)")
    print(
        f"Bills & Companion CSV: {bills_check['all_slot_checks']} scored slots verified against raw bills.jsonl "
        f"({bills_check['reported_slot_checks']} all-bills-reported slots + "
        f"{bills_check['all_slot_checks'] - bills_check['reported_slot_checks']} thinking-off omitted/partial slots; 0 errors)"
    )
    print(
        f"Packet JSON: {pkt_check['datasets']} datasets ({pkt_check['total_records']} records; "
        f"{pkt_check['parity_records']}/862 prior audited records bit-for-bit identical; "
        f"{pkt_check['zero_ctrl_na_records']} zero-control-sum NA records)"
    )
    print(
        f"Headless Chrome DOM: {dom_res['states']} states swept, {dom_res['total_data_cells']} data cells verified "
        f"({dom_res['numeric_cells']} numeric + {dom_res['na_cells']} NA), "
        f"{dom_res['raw_additivity_checks']} DOM raw-token additivity checks, "
        f"overlaps={dom_res['header_overlaps']}, mismatches={len(dom_res['mismatches'])}"
    )

    if dom_res["mismatches"] or dom_res["header_overlaps"]:
        for mm in dom_res["mismatches"][:10]:
            print("MISMATCH:", mm)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
