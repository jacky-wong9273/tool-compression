#!/usr/bin/env python3
"""Generate the re-audited previous-style static HTML dashboard with raw token splits and component tests.

Sources of truth (read-only):
  - studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv
      Expected SHA-256: 90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f
  - studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv
      Expected SHA-256: 0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6
  - studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv

Output:
  - studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html

Enforces:
  - official_settlement = false everywhere (never claims official or READY).
  - Succeeded-run token accounting only (failed/interrupted sessions excluded; no USD/cache adjustment).
  - Exact preservation of all previously audited accuracy, total-token, pre-payload, independence,
    and S vs X figures and PRNG streams (SEED = 20261204, B = 10,000).
  - Separated raw token set sums (Input, Reasoning, Sole output, Consolidated output, Total)
    for U, S, X, SX across all 14 sets in thinking on, thinking off, and side by side, following
    active pairing and same-ground rules.
  - Component-level token-save hypothesis tests (Summary: Save | Tok/case | @ p=0.05 | p (>0%);
    Thresholds: 10% | 15% | 20% | @ p=0.05), plus component-level multiplicative Independence
    and S vs X on memory_kv and memory_vector, showing diagonal NA with no invented p-values
    whenever the control component sum is zero (thinking-off reasoning).
  - Locked previous visual style (/workspace/tc-dashboard-fix/src/dashboard.html): collapsible
    Raw tokens, Component tests, X, and SX columns (X and SX collapsed by default; diagonal NA
    on X and SX outside memory_kv and memory_vector; no S 15% cut view; no overwhelming disclaimers).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
OUT_DIR = SCRIPT_DIR.parent
STUDY_DIR = OUT_DIR.parent.parent

RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
STEP0_CSV = STUDY_DIR / "raw-data" / "per_case_step0_pre_payload_tokens.csv"
COMP_CSV = STUDY_DIR / "raw-data" / "per_case_token_components.csv"
OUT_HTML = OUT_DIR / "dashboard.html"

EXPECTED_RAW_SHA256 = "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f"
EXPECTED_STEP0_SHA256 = "0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6"

SEED = 20261204
B_BOOT = 10000
B_PERM = 10000
EXACT_MAX_N = 16

ARMS = ("U", "S", "X", "SX")
MODES = ("on", "off")
RULES = ("all_ids", "both_finished")
THRESHOLDS = (0.10, 0.15, 0.20)
THRESHOLD_PCTS_INT = ((10, 0.10), (15, 0.15), (20, 0.20))

COMPONENTS = (
    ("input", "input_tokens", "Input", "prompt_tokens"),
    ("reasoning", "reasoning_tokens", "Reasoning", "reasoning_tokens (succeeded bills)"),
    ("sole_output", "sole_output_tokens", "Sole output", "output_tokens − reasoning_tokens"),
    ("consolidated_output", "consolidated_output_tokens", "Cons. output", "output_tokens (sole + reasoning)"),
)
COMPONENT_KEYS = [c[0] for c in COMPONENTS]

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
X_FULL_SETS = ["memory_kv", "memory_vector"]
X_FULL_SET = set(X_FULL_SETS)
CONTROL_PAIRS = [("S", "U"), ("X", "U"), ("SX", "U")]

_USED_SEEDS: dict[int, tuple[object, ...]] = {}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def seed_for(*keys: object) -> int:
    """Collision-free length-prefixed SHA-256 32-bit seed."""
    h = hashlib.sha256()
    for part in (SEED, *keys):
        b = str(part).encode("utf-8")
        h.update(len(b).to_bytes(4, "big") + b)
    s32 = int.from_bytes(h.digest()[:4], "big")
    prev = _USED_SEEDS.get(s32)
    if prev is not None and prev != keys:
        raise RuntimeError(f"32-bit PRNG seed collision between {prev} and {keys}: {s32}")
    _USED_SEEDS[s32] = keys
    return s32


def rng_for(*keys: object) -> np.random.Generator:
    return np.random.default_rng(seed_for(*keys))


def mcnemar_exact_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return float(min(1.0, 2.0 * tail))


def assert_same_ground(sub_a: pd.DataFrame, sub_b: pd.DataFrame, mode: str, context: str) -> None:
    """Enforce identical thinking mode and identical ordered scoring case_id vector."""
    if not (sub_a["thinking_mode"] == mode).all() or not (sub_b["thinking_mode"] == mode).all():
        raise ValueError(f"Same-ground violation (thinking_mode) in {context}")
    ids_a = sub_a["case_id"].tolist()
    ids_b = sub_b["case_id"].tolist()
    if ids_a != ids_b:
        raise ValueError(f"Same-ground violation (case_id mismatch) in {context}")
    if any("prereq" in cid.lower() for cid in ids_a):
        raise ValueError(f"Prerequisite case_id found in scoring comparison {context}")


def compute_raw_accuracy_row(sub: pd.DataFrame, mode: str, scope: str, rule: str) -> dict:
    n_total = len(sub)
    xcue_cases = int((sub["x_cue_present"] == 1).sum())
    rec: dict = {
        "thinking_mode": mode,
        "scope": scope,
        "pairing_rule": rule,
        "n_total": n_total,
        "x_cue_present_cases": xcue_cases,
        "x_cue_present_pct": 100.0 * xcue_cases / n_total,
        "x_full_application": scope in X_FULL_SET,
        "official_settlement": False,
    }
    for a in ARMS:
        if rule == "all_ids":
            sa = sub
            su = sub
            assert_same_ground(sa, su, mode, f"raw_accuracy|{mode}|{scope}|{rule}|{a}")
            ca = int(sa[f"correct_allids_{a}"].sum())
        else:
            mask = (sub[f"finished_{a}"] == 1) & (sub["finished_U"] == 1)
            sa = sub[mask]
            su = sub[mask]
            assert_same_ground(sa, su, mode, f"raw_accuracy|{mode}|{scope}|{rule}|{a}")
            ca = int(sa[f"correct_{a}"].sum())
        na = len(sa)
        rec[f"n_{a}"] = na
        rec[f"correct_{a}"] = ca
        rec[f"acc_{a}_pct"] = 100.0 * ca / na if na else None
    return rec


def compute_raw_tokens_row(
    sub: pd.DataFrame,
    sub_c: pd.DataFrame,
    mode: str,
    scope: str,
    rule: str,
    ref_arm: str = "U",
) -> dict:
    """Compute per-arm raw token set sums across Input, Reasoning, Sole output, Consolidated output, Total.

    Rule:
      - both_finished: pairs arm A on (finished_A == 1) & (finished_{ref_arm} == 1), matching the exact
        case_ids of the token-save comparison against ref_arm.
      - all_ids: uses all finished scoring case_ids in the set (identical to both_finished because 0
        unfinished scoring slots exist across all 6,254 rows × 4 arms).
    """
    n_total = len(sub)
    assert_same_ground(sub, sub_c, mode, f"raw_tokens_align|{mode}|{scope}|{rule}|{ref_arm}")
    rec: dict = {
        "thinking_mode": mode,
        "scope": scope,
        "pairing_rule": rule,
        "reference_arm": ref_arm,
        "n_total": n_total,
        "x_full_application": scope in X_FULL_SET,
        "official_settlement": False,
    }
    for a in ARMS:
        if rule == "all_ids":
            mask = sub[f"finished_{a}"] == 1
        else:
            mask = (sub[f"finished_{a}"] == 1) & (sub[f"finished_{ref_arm}"] == 1)
        sa = sub[mask]
        sca = sub_c[mask.to_numpy()]
        assert_same_ground(sa, sca, mode, f"raw_tokens|{mode}|{scope}|{rule}|{ref_arm}|{a}")
        na = len(sca)

        inp = int(pd.to_numeric(sca[f"input_tokens_{a}"]).sum())
        reas = int(pd.to_numeric(sca[f"reasoning_tokens_{a}"]).sum())
        sole = int(pd.to_numeric(sca[f"sole_output_tokens_{a}"]).sum())
        cons = int(pd.to_numeric(sca[f"consolidated_output_tokens_{a}"]).sum())
        tot = int(pd.to_numeric(sca[f"total_tokens_{a}"]).sum())
        bills = int(pd.to_numeric(sca[f"bills_{a}"]).sum())
        rep_slots = int(pd.to_numeric(sca[f"reasoning_reported_{a}"]).sum())
        rep_bills = int(pd.to_numeric(sca[f"reasoning_reported_bills_{a}"]).sum())

        if sole + reas != cons:
            raise ValueError(f"sole + reasoning != consolidated on {mode} {scope} {a}")
        if inp + cons != tot:
            raise ValueError(f"input + consolidated != total on {mode} {scope} {a}")
        if inp != int(pd.to_numeric(sa[f"prompt_tokens_{a}"]).sum()):
            raise ValueError(f"input != canonical prompt_tokens on {mode} {scope} {a}")
        if cons != int(pd.to_numeric(sa[f"output_tokens_{a}"]).sum()):
            raise ValueError(f"consolidated != canonical output_tokens on {mode} {scope} {a}")
        if tot != int(pd.to_numeric(sa[f"total_tokens_{a}"]).sum()):
            raise ValueError(f"total != canonical total_tokens on {mode} {scope} {a}")

        rec[f"n_{a}"] = na
        rec[f"bills_{a}"] = bills
        rec[f"reasoning_reported_slots_{a}"] = rep_slots
        rec[f"reasoning_reported_bills_{a}"] = rep_bills
        rec[f"input_sum_{a}"] = inp
        rec[f"reasoning_sum_{a}"] = reas
        rec[f"sole_output_sum_{a}"] = sole
        rec[f"consolidated_output_sum_{a}"] = cons
        rec[f"total_sum_{a}"] = tot
        rec[f"input_per_case_{a}"] = float(inp / na) if na else None
        rec[f"reasoning_per_case_{a}"] = float(reas / na) if na else None
        rec[f"sole_output_per_case_{a}"] = float(sole / na) if na else None
        rec[f"consolidated_output_per_case_{a}"] = float(cons / na) if na else None
        rec[f"total_per_case_{a}"] = float(tot / na) if na else None
    return rec


def compute_accuracy_pair(sub: pd.DataFrame, mode: str, scope: str, a: str, b: str, rule: str) -> dict:
    n_total = len(sub)
    if rule == "all_ids":
        sa = sub
        sb = sub
        col_a, col_b = f"correct_allids_{a}", f"correct_allids_{b}"
    else:
        mask = (sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)
        sa = sub[mask]
        sb = sub[mask]
        col_a, col_b = f"correct_{a}", f"correct_{b}"
    assert_same_ground(sa, sb, mode, f"accuracy_pair|{mode}|{scope}|{rule}|{a} vs {b}")
    ya = sa[col_a].to_numpy(int)
    yb = sb[col_b].to_numpy(int)
    n = len(sa)
    ca, cb = int(ya.sum()), int(yb.sum())
    disc_ab = int(((ya == 1) & (yb == 0)).sum())
    disc_ba = int(((ya == 0) & (yb == 1)).sum())
    p = mcnemar_exact_two_sided(disc_ab, disc_ba)
    x_app = True if a == "S" and b == "U" else (scope in X_FULL_SET)
    return {
        "thinking_mode": mode,
        "scope": scope,
        "pairing_rule": rule,
        "arm_A": a,
        "arm_B": b,
        "pair": f"{a} vs {b}",
        "label_U_vs_editor": f"{a} vs {b}",
        "x_applicable": x_app,
        "official_settlement": False,
        "n_total": n_total,
        "n": n,
        "same_case_ids": True,
        "correct_A": ca,
        "correct_B": cb,
        "acc_A_pct": 100.0 * ca / n if n else None,
        "acc_B_pct": 100.0 * cb / n if n else None,
        "delta_pp_A_minus_B": 100.0 * (ca - cb) / n if n else None,
        "discordant_A_correct_B_wrong": disc_ab,
        "discordant_A_wrong_B_correct": disc_ba,
        "discordant_total": disc_ab + disc_ba,
        "p_two_sided": p,
    }


def compute_token_pair(
    sub: pd.DataFrame,
    sub_s0: pd.DataFrame,
    mode: str,
    scope: str,
    a: str,
    b: str,
) -> tuple[dict, list[dict], list[dict]]:
    """Existing audited total-token & pre-payload hypothesis tests (PRNG keys preserved 100%)."""
    n_total = len(sub)
    mask = (sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)
    sa = sub[mask]
    sb = sub[mask]
    assert_same_ground(sa, sb, mode, f"token_pair|{mode}|{scope}|both_finished|{a} vs {b}")

    s0_sub = sub_s0[mask.to_numpy()]
    assert_same_ground(sa, s0_sub, mode, f"token_pair_step0|{mode}|{scope}|both_finished|{a} vs {b}")

    ta_int = pd.to_numeric(sa[f"total_tokens_{a}"]).to_numpy(np.int64)
    tb_int = pd.to_numeric(sb[f"total_tokens_{b}"]).to_numpy(np.int64)
    ba_int = pd.to_numeric(sa[f"bills_{a}"]).to_numpy(np.int64)
    bb_int = pd.to_numeric(sb[f"bills_{b}"]).to_numpy(np.int64)
    pa_int = pd.to_numeric(s0_sub[f"pre_payload_tokens_{a}"]).to_numpy(np.int64)
    pb_int = pd.to_numeric(s0_sub[f"pre_payload_tokens_{b}"]).to_numpy(np.int64)

    ta = ta_int.astype(float)
    tb = tb_int.astype(float)

    n = len(sa)
    sum_a = int(ta_int.sum())
    sum_b = int(tb_int.sum())
    sum_bills_a = int(ba_int.sum())
    sum_bills_b = int(bb_int.sum())
    sum_pre_a = int(pa_int.sum())
    sum_pre_b = int(pb_int.sum())
    obs = 1.0 - float(sum_a / sum_b)
    obs_pre = 1.0 - float(sum_pre_a / sum_pre_b)

    key = f"{mode}|{scope}|{a}|{b}"
    if n <= EXACT_MAX_N:
        masks_int = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1)
        perm_kind = f"exact_{2**n}_sign_flips"
    else:
        g_perm = rng_for("perm", key)
        masks_int = g_perm.integers(0, 2, size=(B_PERM, n))
        perm_kind = f"monte_carlo_{B_PERM}"

    new_a_int = np.where(masks_int == 0, ta_int[None, :], tb_int[None, :]).sum(1)
    new_b_int = np.where(masks_int == 0, tb_int[None, :], ta_int[None, :]).sum(1)
    perm_ge = int(np.sum(new_a_int * sum_b <= sum_a * new_b_int))
    if n <= EXACT_MAX_N:
        perm_total = int(2**n)
        p_perm = float(perm_ge / perm_total)
    else:
        perm_total = B_PERM
        p_perm = float((1 + perm_ge) / (B_PERM + 1))

    g_boot = rng_for("boot", key)
    idx = g_boot.integers(0, n, size=(B_BOOT, n))
    boot_sum_a = ta_int[idx].sum(1)
    boot_sum_b = tb_int[idx].sum(1)
    boot = 1.0 - boot_sum_a.astype(float) / boot_sum_b.astype(float)
    lo95_one = float(np.quantile(boot, 0.05))
    lo95_two = float(np.quantile(boot, 0.025))
    hi95_two = float(np.quantile(boot, 0.975))
    p_boot_gt0 = float((1 + int(np.sum(boot_sum_a >= boot_sum_b))) / (B_BOOT + 1))

    g_boot_pre = rng_for("boot_pre", key)
    idx_pre = g_boot_pre.integers(0, n, size=(B_BOOT, n))
    boot_pre_sum_a = pa_int[idx_pre].sum(1)
    boot_pre_sum_b = pb_int[idx_pre].sum(1)
    boot_pre = 1.0 - boot_pre_sum_a.astype(float) / boot_pre_sum_b.astype(float)
    lo95_pre_one = float(np.quantile(boot_pre, 0.05))

    case_pct = 100.0 * (1.0 - ta / tb)
    median_case_pct = float(np.median(case_pct))
    diffs = tb_int - ta_int
    cases_saved = int(np.sum(diffs > 0))
    cases_increased = int(np.sum(diffs < 0))
    cases_tied = int(np.sum(diffs == 0))

    x_app = True if a == "S" and b == "U" else (scope in X_FULL_SET)
    tok_rec = {
        "thinking_mode": mode,
        "scope": scope,
        "arm_A": a,
        "arm_B": b,
        "pair": f"{a} vs {b}",
        "label_U_vs_editor": f"{a} vs {b}",
        "token_field": "total_tokens",
        "pairing_rule": "both_finished",
        "same_case_ids": True,
        "x_applicable": x_app,
        "official_settlement": False,
        "n_total": n_total,
        "n": n,
        "sum_A": sum_a,
        "sum_B": sum_b,
        "sum_bills_A": sum_bills_a,
        "sum_bills_B": sum_bills_b,
        "saved_tokens_total": sum_b - sum_a,
        "saved_tok_per_case": float((sum_b - sum_a) / n),
        "tok_per_case_A": float(sum_a / n),
        "tok_per_case_B": float(sum_b / n),
        "tok_per_bill_A": float(sum_a / sum_bills_a) if sum_bills_a else None,
        "tok_per_bill_B": float(sum_b / sum_bills_b) if sum_bills_b else None,
        "savings_point": float(obs),
        "savings_point_pct": float(100.0 * obs),
        "median_case_savings_pct": median_case_pct,
        "cases_saved": cases_saved,
        "cases_increased": cases_increased,
        "cases_tied": cases_tied,
        "perm_kind": perm_kind,
        "perm_exceed_count": perm_ge,
        "perm_draws": perm_total,
        "p_perm_one_sided_saving_gt_0": p_perm,
        "boot_lower_95_one_sided": lo95_one,
        "boot_lower_95_one_sided_pct": float(100.0 * lo95_one),
        "boot_ci95_two_sided_low": lo95_two,
        "boot_ci95_two_sided_high": hi95_two,
        "p_boot_one_sided_saving_gt_0": p_boot_gt0,
        "pre_payload_sum_A": sum_pre_a,
        "pre_payload_sum_B": sum_pre_b,
        "pre_payload_tok_per_case_A": float(sum_pre_a / n),
        "pre_payload_tok_per_case_B": float(sum_pre_b / n),
        "pre_payload_savings_point_pct": float(100.0 * obs_pre),
        "pre_payload_boot_lower_95_one_sided_pct": float(100.0 * lo95_pre_one),
    }

    thr_recs = []
    pre_thr_recs = []
    for thr_pct_int, thr in THRESHOLD_PCTS_INT:
        keep_mult = 100 - thr_pct_int
        p_gt = float((1 + int(np.sum(keep_mult * boot_sum_b <= 100 * boot_sum_a))) / (B_BOOT + 1))
        p_lt = float((1 + int(np.sum(keep_mult * boot_sum_b >= 100 * boot_sum_a))) / (B_BOOT + 1))
        thr_recs.append({
            "thinking_mode": mode,
            "scope": scope,
            "arm_A": a,
            "arm_B": b,
            "pair": f"{a} vs {b}",
            "label_U_vs_editor": f"{a} vs {b}",
            "threshold_basis": "total_tokens",
            "pairing_rule": "both_finished",
            "same_case_ids": True,
            "n_total": n_total,
            "n": n,
            "savings_point_pct": float(100.0 * obs),
            "saved_tok_per_case": float((sum_b - sum_a) / n),
            "tok_per_case_B": float(sum_b / n),
            "boot_lower_95_one_sided_pct": float(100.0 * lo95_one),
            "threshold": thr,
            "threshold_pct": float(thr_pct_int),
            "p_one_sided_gt_threshold": p_gt,
            "p_two_sided_equal_threshold": float(min(1.0, 2.0 * min(p_gt, p_lt))),
            "boot_lower_95_one_sided_minus_threshold": float(lo95_one - thr),
            "x_applicable": x_app,
            "official_settlement": False,
        })

        p_pre_gt = float((1 + int(np.sum(keep_mult * boot_pre_sum_b <= 100 * boot_pre_sum_a))) / (B_BOOT + 1))
        p_pre_lt = float((1 + int(np.sum(keep_mult * boot_pre_sum_b >= 100 * boot_pre_sum_a))) / (B_BOOT + 1))
        pre_thr_recs.append({
            "thinking_mode": mode,
            "scope": scope,
            "arm_A": a,
            "arm_B": b,
            "pair": f"{a} vs {b}",
            "label_U_vs_editor": f"{a} vs {b}",
            "threshold_basis": "pre_payload",
            "pairing_rule": "both_finished",
            "same_case_ids": True,
            "n_total": n_total,
            "n": n,
            "savings_point_pct": float(100.0 * obs_pre),
            "raw_total_savings_point_pct": float(100.0 * obs),
            "saved_tok_per_case": float((sum_b - sum_a) / n),
            "tok_per_case_B": float(sum_b / n),
            "pre_tok_per_case_A": float(sum_pre_a / n),
            "pre_tok_per_case_B": float(sum_pre_b / n),
            "boot_lower_95_one_sided_pct": float(100.0 * lo95_pre_one),
            "threshold": thr,
            "threshold_pct": float(thr_pct_int),
            "p_one_sided_gt_threshold": p_pre_gt,
            "p_two_sided_equal_threshold": float(min(1.0, 2.0 * min(p_pre_gt, p_pre_lt))),
            "boot_lower_95_one_sided_minus_threshold": float(lo95_pre_one - thr),
            "x_applicable": x_app,
            "official_settlement": False,
        })

    return tok_rec, thr_recs, pre_thr_recs


def compute_component_token_pair(
    sub: pd.DataFrame,
    sub_c: pd.DataFrame,
    mode: str,
    scope: str,
    a: str,
    b: str,
    comp_key: str,
    col_prefix: str,
) -> tuple[dict, list[dict]]:
    """Token-save hypothesis tests on one raw component (input, reasoning, sole_output, consolidated_output).

    Matches the exact locked test family used for total_tokens:
      - Estimand: Save = 1 - Σ comp_A / Σ comp_B on both-finished same case_ids
      - Summary: Save, Tok/case, 1-sided 95% lower case-bootstrap bound (@ p=0.05),
        and 1-sided paired sign-flip permutation p (>0%) (exact 2^n for n <= 16, MC B=10,000 for n > 16)
      - Thresholds: 1-sided paired case bootstrap H1: Save > 10% / 15% / 20% + @ p=0.05 (B=10,000, SEED=20261204)
      - If Σ comp_B == 0 (e.g., thinking-off reasoning), ratio_defined = False and all ratio/p fields are None (NA).
    """
    n_total = len(sub)
    mask = (sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)
    sa = sub[mask]
    sb = sub[mask]
    assert_same_ground(sa, sb, mode, f"comp_pair|{comp_key}|{mode}|{scope}|both_finished|{a} vs {b}")

    sc_sub = sub_c[mask.to_numpy()]
    assert_same_ground(sa, sc_sub, mode, f"comp_pair_csv|{comp_key}|{mode}|{scope}|both_finished|{a} vs {b}")

    ta_int = pd.to_numeric(sc_sub[f"{col_prefix}_{a}"]).to_numpy(np.int64)
    tb_int = pd.to_numeric(sc_sub[f"{col_prefix}_{b}"]).to_numpy(np.int64)
    ba_int = pd.to_numeric(sc_sub[f"bills_{a}"]).to_numpy(np.int64)
    bb_int = pd.to_numeric(sc_sub[f"bills_{b}"]).to_numpy(np.int64)

    n = len(sa)
    sum_a = int(ta_int.sum())
    sum_b = int(tb_int.sum())
    sum_bills_a = int(ba_int.sum())
    sum_bills_b = int(bb_int.sum())
    x_app = True if a == "S" and b == "U" else (scope in X_FULL_SET)

    diffs = tb_int - ta_int
    cases_saved = int(np.sum(diffs > 0))
    cases_increased = int(np.sum(diffs < 0))
    cases_tied = int(np.sum(diffs == 0))

    if sum_b == 0:
        comp_rec = {
            "thinking_mode": mode,
            "scope": scope,
            "component": comp_key,
            "token_field": col_prefix,
            "arm_A": a,
            "arm_B": b,
            "pair": f"{a} vs {b}",
            "pairing_rule": "both_finished",
            "same_case_ids": True,
            "x_applicable": x_app,
            "ratio_defined": False,
            "zero_control_sum": True,
            "undefined_reason": f"control_{b}_{comp_key}_sum_is_zero",
            "official_settlement": False,
            "n_total": n_total,
            "n": n,
            "sum_A": sum_a,
            "sum_B": sum_b,
            "sum_bills_A": sum_bills_a,
            "sum_bills_B": sum_bills_b,
            "saved_tokens_total": sum_b - sum_a,
            "saved_tok_per_case": float((sum_b - sum_a) / n),
            "tok_per_case_A": float(sum_a / n),
            "tok_per_case_B": float(sum_b / n),
            "tok_per_bill_A": float(sum_a / sum_bills_a) if sum_bills_a else None,
            "tok_per_bill_B": float(sum_b / sum_bills_b) if sum_bills_b else None,
            "savings_point": None,
            "savings_point_pct": None,
            "median_case_savings_pct": None,
            "cases_saved": cases_saved,
            "cases_increased": cases_increased,
            "cases_tied": cases_tied,
            "perm_kind": None,
            "perm_exceed_count": None,
            "perm_draws": None,
            "p_perm_one_sided_saving_gt_0": None,
            "boot_draws_used": 0,
            "zero_control_boot_draws": B_BOOT,
            "boot_lower_95_one_sided": None,
            "boot_lower_95_one_sided_pct": None,
            "boot_ci95_two_sided_low": None,
            "boot_ci95_two_sided_high": None,
            "p_boot_one_sided_saving_gt_0": None,
        }
        thr_recs = []
        for thr_pct_int, thr in THRESHOLD_PCTS_INT:
            thr_recs.append({
                "thinking_mode": mode,
                "scope": scope,
                "component": comp_key,
                "threshold_basis": col_prefix,
                "arm_A": a,
                "arm_B": b,
                "pair": f"{a} vs {b}",
                "pairing_rule": "both_finished",
                "same_case_ids": True,
                "x_applicable": x_app,
                "ratio_defined": False,
                "zero_control_sum": True,
                "undefined_reason": f"control_{b}_{comp_key}_sum_is_zero",
                "official_settlement": False,
                "n_total": n_total,
                "n": n,
                "savings_point_pct": None,
                "saved_tok_per_case": float((sum_b - sum_a) / n),
                "tok_per_case_A": float(sum_a / n),
                "tok_per_case_B": float(sum_b / n),
                "boot_draws_used": 0,
                "boot_lower_95_one_sided_pct": None,
                "threshold": thr,
                "threshold_pct": float(thr_pct_int),
                "p_one_sided_gt_threshold": None,
                "p_two_sided_equal_threshold": None,
                "boot_lower_95_one_sided_minus_threshold": None,
            })
        return comp_rec, thr_recs

    obs = 1.0 - float(sum_a / sum_b)

    # Canonical PRNG seed equivalence when sole_output == consolidated_output identically (thinking-off)
    ca_int = pd.to_numeric(sc_sub[f"consolidated_output_tokens_{a}"]).to_numpy(np.int64)
    cb_int = pd.to_numeric(sc_sub[f"consolidated_output_tokens_{b}"]).to_numpy(np.int64)
    if comp_key == "sole_output" and np.array_equal(ta_int, ca_int) and np.array_equal(tb_int, cb_int):
        seed_comp = "consolidated_output"
    else:
        seed_comp = comp_key

    key = f"{mode}|{scope}|{a}|{b}"
    if n <= EXACT_MAX_N:
        masks_int = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1)
        perm_kind = f"exact_{2**n}_sign_flips"
    else:
        g_perm = rng_for("perm_comp", seed_comp, key)
        masks_int = g_perm.integers(0, 2, size=(B_PERM, n))
        perm_kind = f"monte_carlo_{B_PERM}"

    new_a_int = np.where(masks_int == 0, ta_int[None, :], tb_int[None, :]).sum(1)
    new_b_int = np.where(masks_int == 0, tb_int[None, :], ta_int[None, :]).sum(1)
    valid_perm = new_b_int > 0
    perm_ge = int(np.sum(new_a_int[valid_perm] * sum_b <= sum_a * new_b_int[valid_perm]))
    perm_used = int(valid_perm.sum())
    if n <= EXACT_MAX_N:
        perm_total = perm_used
        p_perm = float(perm_ge / perm_total) if perm_total > 0 else None
    else:
        perm_total = perm_used
        p_perm = float((1 + perm_ge) / (perm_total + 1)) if perm_total > 0 else None

    g_boot = rng_for("boot_comp", seed_comp, key)
    idx = g_boot.integers(0, n, size=(B_BOOT, n))
    boot_sum_a = ta_int[idx].sum(1)
    boot_sum_b = tb_int[idx].sum(1)
    valid_boot = boot_sum_b > 0
    b_used = int(valid_boot.sum())
    zero_boot = int(B_BOOT - b_used)
    ba_v = boot_sum_a[valid_boot]
    bb_v = boot_sum_b[valid_boot]
    boot = 1.0 - ba_v.astype(float) / bb_v.astype(float)
    lo95_one = float(np.quantile(boot, 0.05))
    lo95_two = float(np.quantile(boot, 0.025))
    hi95_two = float(np.quantile(boot, 0.975))
    p_boot_gt0 = float((1 + int(np.sum(ba_v >= bb_v))) / (b_used + 1))

    pos_b = tb_int > 0
    if int(pos_b.sum()) > 0:
        case_pct = 100.0 * (1.0 - ta_int[pos_b].astype(float) / tb_int[pos_b].astype(float))
        median_case_pct: float | None = float(np.median(case_pct))
    else:
        median_case_pct = None

    comp_rec = {
        "thinking_mode": mode,
        "scope": scope,
        "component": comp_key,
        "token_field": col_prefix,
        "seed_component": seed_comp,
        "arm_A": a,
        "arm_B": b,
        "pair": f"{a} vs {b}",
        "pairing_rule": "both_finished",
        "same_case_ids": True,
        "x_applicable": x_app,
        "ratio_defined": True,
        "zero_control_sum": False,
        "undefined_reason": None,
        "official_settlement": False,
        "n_total": n_total,
        "n": n,
        "sum_A": sum_a,
        "sum_B": sum_b,
        "sum_bills_A": sum_bills_a,
        "sum_bills_B": sum_bills_b,
        "saved_tokens_total": sum_b - sum_a,
        "saved_tok_per_case": float((sum_b - sum_a) / n),
        "tok_per_case_A": float(sum_a / n),
        "tok_per_case_B": float(sum_b / n),
        "tok_per_bill_A": float(sum_a / sum_bills_a) if sum_bills_a else None,
        "tok_per_bill_B": float(sum_b / sum_bills_b) if sum_bills_b else None,
        "savings_point": float(obs),
        "savings_point_pct": float(100.0 * obs),
        "median_case_savings_pct": median_case_pct,
        "cases_saved": cases_saved,
        "cases_increased": cases_increased,
        "cases_tied": cases_tied,
        "perm_kind": perm_kind,
        "perm_exceed_count": perm_ge,
        "perm_draws": perm_total,
        "p_perm_one_sided_saving_gt_0": p_perm,
        "boot_draws_used": b_used,
        "zero_control_boot_draws": zero_boot,
        "boot_lower_95_one_sided": lo95_one,
        "boot_lower_95_one_sided_pct": float(100.0 * lo95_one),
        "boot_ci95_two_sided_low": lo95_two,
        "boot_ci95_two_sided_high": hi95_two,
        "p_boot_one_sided_saving_gt_0": p_boot_gt0,
    }

    thr_recs = []
    for thr_pct_int, thr in THRESHOLD_PCTS_INT:
        keep_mult = 100 - thr_pct_int
        p_gt = float((1 + int(np.sum(keep_mult * bb_v <= 100 * ba_v))) / (b_used + 1))
        p_lt = float((1 + int(np.sum(keep_mult * bb_v >= 100 * ba_v))) / (b_used + 1))
        thr_recs.append({
            "thinking_mode": mode,
            "scope": scope,
            "component": comp_key,
            "threshold_basis": col_prefix,
            "arm_A": a,
            "arm_B": b,
            "pair": f"{a} vs {b}",
            "pairing_rule": "both_finished",
            "same_case_ids": True,
            "x_applicable": x_app,
            "ratio_defined": True,
            "zero_control_sum": False,
            "undefined_reason": None,
            "official_settlement": False,
            "n_total": n_total,
            "n": n,
            "savings_point_pct": float(100.0 * obs),
            "saved_tok_per_case": float((sum_b - sum_a) / n),
            "tok_per_case_A": float(sum_a / n),
            "tok_per_case_B": float(sum_b / n),
            "boot_draws_used": b_used,
            "boot_lower_95_one_sided_pct": float(100.0 * lo95_one),
            "threshold": thr,
            "threshold_pct": float(thr_pct_int),
            "p_one_sided_gt_threshold": p_gt,
            "p_two_sided_equal_threshold": float(min(1.0, 2.0 * min(p_gt, p_lt))),
            "boot_lower_95_one_sided_minus_threshold": float(lo95_one - thr),
        })

    return comp_rec, thr_recs


def compute_long_context_vs_matched_base(dm: pd.DataFrame, mode: str) -> dict:
    sub_b = dm[dm["category"] == "multi_turn_base"].copy()
    sub_l = dm[dm["category"] == "multi_turn_long_context"].copy()
    sub_b["scenario_idx"] = sub_b["case_id"].map(lambda s: int(str(s).split("_")[-1]))
    sub_l["scenario_idx"] = sub_l["case_id"].map(lambda s: int(str(s).split("_")[-1]))
    sub_b = sub_b.sort_values("scenario_idx")
    sub_l = sub_l.sort_values("scenario_idx")
    if sub_b["scenario_idx"].tolist() != list(range(200)) or sub_l["scenario_idx"].tolist() != list(range(200)):
        raise ValueError(f"Scenario index mismatch between multi_turn_base and multi_turn_long_context in {mode}")

    tu_base = pd.to_numeric(sub_b["total_tokens_U"]).to_numpy(np.int64)
    ts_base = pd.to_numeric(sub_b["total_tokens_S"]).to_numpy(np.int64)
    tu_lc = pd.to_numeric(sub_l["total_tokens_U"]).to_numpy(np.int64)
    ts_lc = pd.to_numeric(sub_l["total_tokens_S"]).to_numpy(np.int64)

    saved_base = tu_base - ts_base
    saved_lc = tu_lc - ts_lc
    n = len(saved_lc)
    obs_vs_base_u = float(saved_lc.sum() / tu_base.sum())
    abs_ratio = float(saved_lc.sum() / saved_base.sum())

    g = rng_for("boot_lc_vs_base", f"{mode}|S|U")
    idx = g.integers(0, n, size=(B_BOOT, n))
    boot_saved_lc = saved_lc[idx].sum(1)
    boot_tu_base = tu_base[idx].sum(1)
    boot = boot_saved_lc.astype(float) / boot_tu_base.astype(float)
    lo95 = float(np.quantile(boot, 0.05))
    return {
        "thinking_mode": mode,
        "scope": "multi_turn_long_context",
        "reference_base_scope": "multi_turn_base",
        "pair": "S vs U",
        "pairing_rule": "both_finished",
        "same_case_ids": True,
        "n": n,
        "saved_tokens_long_context": int(saved_lc.sum()),
        "saved_tokens_matched_base": int(saved_base.sum()),
        "abs_saved_ratio_lc_over_base": abs_ratio,
        "matched_base_sum_U": int(tu_base.sum()),
        "long_context_sum_U": int(tu_lc.sum()),
        "payload_inflation_ratio_U": float(tu_lc.sum() / tu_base.sum()),
        "lc_saved_pct_of_matched_base_U": 100.0 * obs_vs_base_u,
        "boot_lower_95_one_sided_pct_of_matched_base_U": 100.0 * lo95,
        "p_one_sided_gt_10pct_of_base_U": float((1 + int(np.sum(100 * boot_saved_lc <= 10 * boot_tu_base))) / (B_BOOT + 1)),
        "p_one_sided_gt_15pct_of_base_U": float((1 + int(np.sum(100 * boot_saved_lc <= 15 * boot_tu_base))) / (B_BOOT + 1)),
        "p_one_sided_gt_20pct_of_base_U": float((1 + int(np.sum(100 * boot_saved_lc <= 20 * boot_tu_base))) / (B_BOOT + 1)),
        "official_settlement": False,
    }


def compute_independence_tokens(sub: pd.DataFrame, mode: str, scope: str) -> dict:
    """Existing audited total-token multiplicative independence test (PRNG key preserved 100%)."""
    n_total = len(sub)
    mask = (
        (sub["finished_U"] == 1)
        & (sub["finished_S"] == 1)
        & (sub["finished_X"] == 1)
        & (sub["finished_SX"] == 1)
    )
    ps = sub[mask]
    assert_same_ground(ps, ps, mode, f"indep_tok|{mode}|{scope}")
    T_int = {a: pd.to_numeric(ps[f"total_tokens_{a}"]).to_numpy(np.int64) for a in ARMS}
    n = len(ps)
    rU, rS, rX, rSX = (float(T_int[a].sum()) for a in ARMS)
    obs = math.log((rSX * rU) / (rS * rX))
    g = rng_for("indep_tok", f"{mode}|{scope}")
    idx = g.integers(0, n, size=(B_BOOT, n))
    s_int = {a: T_int[a][idx].sum(axis=-1) for a in ARMS}
    lhs = s_int["SX"] * s_int["U"]
    rhs = s_int["S"] * s_int["X"]
    boot = np.log(lhs.astype(float) / rhs.astype(float))
    p_gt = float((1 + int(np.sum(lhs <= rhs))) / (B_BOOT + 1))
    p_lt = float((1 + int(np.sum(lhs >= rhs))) / (B_BOOT + 1))
    pred_ratio = (rS / rU) * (rX / rU)
    return {
        "thinking_mode": mode,
        "scope": scope,
        "pairing_rule": "both_finished",
        "same_case_ids": True,
        "official_settlement": False,
        "n_total": n_total,
        "n": n,
        "ratio_S_over_U": rS / rU,
        "ratio_X_over_U": rX / rU,
        "ratio_SX_over_U": rSX / rU,
        "predicted_ratio_SX_over_U_if_multiplicative": pred_ratio,
        "log_interaction": obs,
        "interaction_ratio_observed_over_predicted": (rSX * rU) / (rS * rX),
        "observed_SX_savings_pct": 100.0 * (1.0 - rSX / rU),
        "predicted_SX_savings_pct_if_multiplicative": 100.0 * (1.0 - pred_ratio),
        "boot_log_interaction_ci95_low": float(np.quantile(boot, 0.025)),
        "boot_log_interaction_ci95_high": float(np.quantile(boot, 0.975)),
        "p_two_sided": float(min(1.0, 2.0 * min(p_gt, p_lt))),
        "hypothesis": "H0: T_SX / T_U = (T_S / T_U) * (T_X / T_U)  i.e. S×X = SX multiplicative on tokens",
    }


def compute_independence_component_tokens(
    sub: pd.DataFrame,
    sub_c: pd.DataFrame,
    mode: str,
    scope: str,
    comp_key: str,
    col_prefix: str,
) -> dict:
    """Multiplicative independence H0: S × X = SX on one raw component (memory_kv, memory_vector)."""
    n_total = len(sub)
    mask = (
        (sub["finished_U"] == 1)
        & (sub["finished_S"] == 1)
        & (sub["finished_X"] == 1)
        & (sub["finished_SX"] == 1)
    )
    ps = sub[mask]
    psc = sub_c[mask.to_numpy()]
    assert_same_ground(ps, psc, mode, f"indep_comp|{comp_key}|{mode}|{scope}")
    T_int = {a: pd.to_numeric(psc[f"{col_prefix}_{a}"]).to_numpy(np.int64) for a in ARMS}
    n = len(ps)
    sums = {a: int(T_int[a].sum()) for a in ARMS}
    if any(sums[a] == 0 for a in ARMS):
        return {
            "thinking_mode": mode,
            "scope": scope,
            "component": comp_key,
            "token_field": col_prefix,
            "pairing_rule": "both_finished",
            "same_case_ids": True,
            "ratio_defined": False,
            "zero_arm_sum": True,
            "undefined_reason": "zero_arm_component_sum",
            "official_settlement": False,
            "n_total": n_total,
            "n": n,
            "sum_U": sums["U"],
            "sum_S": sums["S"],
            "sum_X": sums["X"],
            "sum_SX": sums["SX"],
            "ratio_S_over_U": None,
            "ratio_X_over_U": None,
            "ratio_SX_over_U": None,
            "predicted_ratio_SX_over_U_if_multiplicative": None,
            "log_interaction": None,
            "interaction_ratio_observed_over_predicted": None,
            "observed_SX_savings_pct": None,
            "predicted_SX_savings_pct_if_multiplicative": None,
            "boot_draws_used": 0,
            "boot_log_interaction_ci95_low": None,
            "boot_log_interaction_ci95_high": None,
            "p_two_sided": None,
            "hypothesis": f"H0: {comp_key}_SX / {comp_key}_U = ({comp_key}_S / {comp_key}_U) * ({comp_key}_X / {comp_key}_U)",
        }

    C_int = {a: pd.to_numeric(psc[f"consolidated_output_tokens_{a}"]).to_numpy(np.int64) for a in ARMS}
    if comp_key == "sole_output" and all(np.array_equal(T_int[a], C_int[a]) for a in ARMS):
        seed_comp = "consolidated_output"
    else:
        seed_comp = comp_key

    rU, rS, rX, rSX = (float(sums[a]) for a in ARMS)
    obs = math.log((rSX * rU) / (rS * rX))
    g = rng_for("indep_tok_comp", seed_comp, f"{mode}|{scope}")
    idx = g.integers(0, n, size=(B_BOOT, n))
    s_int = {a: T_int[a][idx].sum(axis=-1) for a in ARMS}
    valid = (s_int["U"] > 0) & (s_int["S"] > 0) & (s_int["X"] > 0) & (s_int["SX"] > 0)
    b_used = int(valid.sum())
    lhs = s_int["SX"][valid] * s_int["U"][valid]
    rhs = s_int["S"][valid] * s_int["X"][valid]
    boot = np.log(lhs.astype(float) / rhs.astype(float))
    p_gt = float((1 + int(np.sum(lhs <= rhs))) / (b_used + 1))
    p_lt = float((1 + int(np.sum(lhs >= rhs))) / (b_used + 1))
    pred_ratio = (rS / rU) * (rX / rU)
    return {
        "thinking_mode": mode,
        "scope": scope,
        "component": comp_key,
        "token_field": col_prefix,
        "seed_component": seed_comp,
        "pairing_rule": "both_finished",
        "same_case_ids": True,
        "ratio_defined": True,
        "zero_arm_sum": False,
        "undefined_reason": None,
        "official_settlement": False,
        "n_total": n_total,
        "n": n,
        "sum_U": sums["U"],
        "sum_S": sums["S"],
        "sum_X": sums["X"],
        "sum_SX": sums["SX"],
        "ratio_S_over_U": rS / rU,
        "ratio_X_over_U": rX / rU,
        "ratio_SX_over_U": rSX / rU,
        "predicted_ratio_SX_over_U_if_multiplicative": pred_ratio,
        "log_interaction": obs,
        "interaction_ratio_observed_over_predicted": (rSX * rU) / (rS * rX),
        "observed_SX_savings_pct": 100.0 * (1.0 - rSX / rU),
        "predicted_SX_savings_pct_if_multiplicative": 100.0 * (1.0 - pred_ratio),
        "boot_draws_used": b_used,
        "boot_log_interaction_ci95_low": float(np.quantile(boot, 0.025)),
        "boot_log_interaction_ci95_high": float(np.quantile(boot, 0.975)),
        "p_two_sided": float(min(1.0, 2.0 * min(p_gt, p_lt))),
        "hypothesis": f"H0: {comp_key}_SX / {comp_key}_U = ({comp_key}_S / {comp_key}_U) * ({comp_key}_X / {comp_key}_U)",
    }


def compute_independence_accuracy(sub: pd.DataFrame, mode: str, scope: str, rule: str) -> dict:
    n_total = len(sub)
    all_four_finished = bool(
        (
            (sub["finished_U"] == 1)
            & (sub["finished_S"] == 1)
            & (sub["finished_X"] == 1)
            & (sub["finished_SX"] == 1)
        ).all()
    )
    identical_data = all_four_finished and all(
        (sub[f"correct_allids_{a}"] == sub[f"correct_{a}"]).all() for a in ARMS
    )
    seed_rule = "all_ids" if identical_data else rule

    if rule == "all_ids":
        ps = sub
        Y_int = {a: ps[f"correct_allids_{a}"].to_numpy(np.int64) for a in ARMS}
    else:
        mask = (
            (sub["finished_U"] == 1)
            & (sub["finished_S"] == 1)
            & (sub["finished_X"] == 1)
            & (sub["finished_SX"] == 1)
        )
        ps = sub[mask]
        Y_int = {a: ps[f"correct_{a}"].to_numpy(np.int64) for a in ARMS}

    assert_same_ground(ps, ps, mode, f"indep_acc|{mode}|{scope}|{rule}")
    n = len(ps)
    c = {a: int(Y_int[a].sum()) for a in ARMS}
    acc = {a: float(c[a] / n) for a in ARMS}
    pred_acc = (acc["S"] * acc["X"]) / acc["U"]
    obs = math.log((c["SX"] * c["U"]) / (c["S"] * c["X"]))

    g = rng_for("indep_acc_mult", f"{mode}|{scope}|{seed_rule}")
    idx = g.integers(0, n, size=(B_BOOT, n))
    s_int = {a: Y_int[a][idx].sum(axis=-1) for a in ARMS}
    valid = (s_int["U"] > 0) & (s_int["S"] > 0) & (s_int["X"] > 0) & (s_int["SX"] > 0)
    lhs = s_int["SX"][valid] * s_int["U"][valid]
    rhs = s_int["S"][valid] * s_int["X"][valid]
    boot = np.log(lhs.astype(float) / rhs.astype(float))
    b_used = int(valid.sum())
    p_gt = float((1 + int(np.sum(lhs <= rhs))) / (b_used + 1))
    p_lt = float((1 + int(np.sum(lhs >= rhs))) / (b_used + 1))
    return {
        "thinking_mode": mode,
        "scope": scope,
        "pairing_rule": rule,
        "same_case_ids": True,
        "official_settlement": False,
        "n_total": n_total,
        "n": n,
        "correct_U": c["U"],
        "correct_S": c["S"],
        "correct_X": c["X"],
        "correct_SX": c["SX"],
        "acc_U": acc["U"],
        "acc_S": acc["S"],
        "acc_X": acc["X"],
        "acc_SX": acc["SX"],
        "predicted_acc_SX_if_multiplicative": pred_acc,
        "log_interaction": obs,
        "interaction_ratio_observed_over_predicted": (c["SX"] * c["U"]) / (c["S"] * c["X"]),
        "boot_log_interaction_ci95_low": float(np.quantile(boot, 0.025)),
        "boot_log_interaction_ci95_high": float(np.quantile(boot, 0.975)),
        "p_two_sided": float(min(1.0, 2.0 * min(p_gt, p_lt))),
        "boot_draws_used": b_used,
        "exact_tie_draws": int(np.sum(lhs == rhs)),
        "hypothesis": "H0: acc_SX * acc_U = acc_S * acc_X (multiplicative on correct counts)",
    }


def build_packet(df: pd.DataFrame, df_s0: pd.DataFrame, df_c: pd.DataFrame, comp_sha: str) -> dict:
    _USED_SEEDS.clear()
    if len(df) != 6254 or len(df_s0) != 6254 or len(df_c) != 6254:
        raise ValueError(f"Expected 6,254 scoring rows, got df={len(df)}, step0={len(df_s0)}, comp={len(df_c)}")
    if df["case_id"].str.contains("prereq", case=False).any():
        raise ValueError("Prerequisite rows found in scoring CSV!")
    for other_name, other_df in (("step0", df_s0), ("components", df_c)):
        if df["case_id"].tolist() != other_df["case_id"].tolist() or df["thinking_mode"].tolist() != other_df["thinking_mode"].tolist():
            raise ValueError(f"Row alignment mismatch between per_case_accuracy_tokens.csv and {other_name} CSV")
    on_ids = df[df["thinking_mode"] == "on"]["case_id"].tolist()
    off_ids = df[df["thinking_mode"] == "off"]["case_id"].tolist()
    if set(on_ids) != set(off_ids) or len(set(on_ids)) != 3127:
        raise ValueError("Scoring case_id sets do not match across thinking-on and thinking-off")
    for arm in ARMS:
        if not (df[f"finished_{arm}"] == 1).all():
            raise ValueError(f"Unfinished scoring rows remain for arm {arm}")

    raw_rows = []
    raw_tok_rows = []
    acc_ctrl_rows = []
    tok_ctrl_rows = []
    thr_ctrl_rows = []
    pre_thr_ctrl_rows = []
    comp_ctrl_rows = []
    comp_thr_ctrl_rows = []
    ind_tok_rows = []
    ind_comp_tok_rows = []
    ind_acc_rows = []
    svx_acc_rows = []
    svx_tok_rows = []
    svx_thr_rows = []
    svx_pre_thr_rows = []
    svx_comp_tok_rows = []
    svx_comp_thr_rows = []
    lc_base_rows = []

    for mode in MODES:
        dm = df[df["thinking_mode"] == mode]
        dm_s0 = df_s0[df_s0["thinking_mode"] == mode]
        dm_c = df_c[df_c["thinking_mode"] == mode]
        for scope in CATS:
            sub = dm[dm["category"] == scope]
            sub_s0 = dm_s0[dm_s0["category"] == scope]
            sub_c = dm_c[dm_c["category"] == scope]
            for rule in RULES:
                raw_rows.append(compute_raw_accuracy_row(sub, mode, scope, rule))
                raw_tok_rows.append(compute_raw_tokens_row(sub, sub_c, mode, scope, rule, ref_arm="U"))
                for a, b in CONTROL_PAIRS:
                    acc_ctrl_rows.append(compute_accuracy_pair(sub, mode, scope, a, b, rule))
            for a, b in CONTROL_PAIRS:
                t_rec, th_recs, pth_recs = compute_token_pair(sub, sub_s0, mode, scope, a, b)
                tok_ctrl_rows.append(t_rec)
                thr_ctrl_rows.extend(th_recs)
                pre_thr_ctrl_rows.extend(pth_recs)
                for comp_key, col_prefix, _clab, _cdesc in COMPONENTS:
                    crec, cth_recs = compute_component_token_pair(sub, sub_c, mode, scope, a, b, comp_key, col_prefix)
                    comp_ctrl_rows.append(crec)
                    comp_thr_ctrl_rows.extend(cth_recs)

        for scope in X_FULL_SETS:
            sub = dm[dm["category"] == scope]
            sub_s0 = dm_s0[dm_s0["category"] == scope]
            sub_c = dm_c[dm_c["category"] == scope]
            ind_tok_rows.append(compute_independence_tokens(sub, mode, scope))
            for comp_key, col_prefix, _clab, _cdesc in COMPONENTS:
                ind_comp_tok_rows.append(compute_independence_component_tokens(sub, sub_c, mode, scope, comp_key, col_prefix))
            for rule in RULES:
                ind_acc_rows.append(compute_independence_accuracy(sub, mode, scope, rule))
                svx_acc_rows.append(compute_accuracy_pair(sub, mode, scope, "S", "X", rule))
            t_rec, th_recs, pth_recs = compute_token_pair(sub, sub_s0, mode, scope, "S", "X")
            svx_tok_rows.append(t_rec)
            svx_thr_rows.extend(th_recs)
            svx_pre_thr_rows.extend(pth_recs)
            for comp_key, col_prefix, _clab, _cdesc in COMPONENTS:
                crec, cth_recs = compute_component_token_pair(sub, sub_c, mode, scope, "S", "X", comp_key, col_prefix)
                svx_comp_tok_rows.append(crec)
                svx_comp_thr_rows.extend(cth_recs)

        lc_base_rows.append(compute_long_context_vs_matched_base(dm, mode))

    packet = {
        "official_settlement": False,
        "title": "Tool compression",
        "snapshot": "Re-audited previous-style dashboard with raw I/O & reasoning component split · 12 Dec 2026",
        "raw_csv_sha256": EXPECTED_RAW_SHA256,
        "step0_csv_sha256": EXPECTED_STEP0_SHA256,
        "components_csv_sha256": comp_sha,
        "billing_rule": "succeeded_run_only_exact_prompt_plus_output_no_cost_no_cache_adjustment",
        "thinking_off_reasoning_null_rule": "verified_zero_provider_omits_reasoning_field_when_thinking_disabled",
        "prng_seeding": "length_prefixed_sha256",
        "exact_integer_inequalities": True,
        "cats": CATS,
        "x_full_sets": X_FULL_SETS,
        "components": [
            {"key": k, "field": f, "label": lab, "definition": desc}
            for k, f, lab, desc in COMPONENTS
        ],
        "thresholds": list(THRESHOLDS),
        "seed": SEED,
        "b_boot": B_BOOT,
        "b_perm": B_PERM,
        "default_pairing": {"on": "all_ids", "off": "both_finished"},
        "default_threshold_basis": "pre_payload",
        "same_ground_rule": {
            "same_thinking_mode": True,
            "same_case_ids_on_both_arms": True,
            "same_pairing_rule": True,
            "prerequisites_excluded": True,
            "succeeded_run_tokens_only": True,
            "unfinished_scoring_slots": 0,
            "off_memory_rec_sum_both_finished_n": 155,
            "off_memory_rec_sum_total_scoring_n": 155,
            "off_multi_turn_miss_func_sx_both_finished_n": 200,
        },
        "hypotheses": {
            "accuracy_vs_control": "H0: accuracy of the editor equals accuracy of U (two-sided paired McNemar exact on same case_ids)",
            "token_save_gt0": "H1: cohort token savings 1 − ΣT_editor / ΣT_U > 0% (one-sided paired within-case sign-flip permutation on both-finished same case_ids)",
            "token_save_at_p05": "One-sided 95% lower case-bootstrap bound on cohort token savings (5th percentile, where one-sided bootstrap p = 0.05)",
            "token_save_pre_payload_thresholds": "H1: pre-payload prompt compression 1 − Σ(bills_editor·P0_editor)/Σ(bills_U·P0_U) > 10% / 15% / 20% (one-sided paired case bootstrap on exact provider Turn-0 Step-0 prompt × succeeded-run bills)",
            "token_save_10": "H1: cohort token savings > 10% (one-sided paired case-level bootstrap on both-finished same case_ids)",
            "token_save_15": "H1: cohort token savings > 15% (one-sided paired case-level bootstrap on both-finished same case_ids)",
            "token_save_20": "H1: cohort token savings > 20% (one-sided paired case-level bootstrap on both-finished same case_ids)",
            "component_token_save": "H1: component savings 1 − ΣC_editor / ΣC_U > 0% (Summary: sign-flip perm + 95% boot LB) or > 10%/15%/20% (Thresholds: 1-sided case bootstrap) separately on Input, Reasoning, Sole output, and Consolidated output; NA when control sum is 0",
            "independence_tokens": "H0: S×X = SX on tokens (multiplicative): T_SX * T_U = T_S * T_X (log T_SX + log T_U − log T_S − log T_X = 0)",
            "independence_component_tokens": "H0: S×X = SX multiplicatively on each raw token component (C_SX * C_U = C_S * C_X); NA when any arm sum is 0",
            "independence_accuracy": "H0: S×X = SX on accuracy (multiplicative): correct_SX * correct_U = correct_S * correct_X",
            "s_vs_x_accuracy": "H0: accuracy of S equals accuracy of X (two-sided paired McNemar exact on same case_ids)",
            "s_vs_x_token": "H1: cohort token savings of S relative to X (1 − ΣT_S / ΣT_X) > 0% (Summary) or > threshold (Thresholds) on Total and on each of the 4 raw components",
        },
        "datasets": {
            "raw_accuracy": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": raw_rows},
            "raw_tokens": {"source": "raw-data/per_case_token_components.csv", "records": raw_tok_rows},
            "accuracy_vs_control": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": acc_ctrl_rows},
            "token_vs_control": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": tok_ctrl_rows},
            "token_threshold_tests": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": thr_ctrl_rows},
            "token_pre_payload_threshold_tests": {"source": "raw-data/per_case_step0_pre_payload_tokens.csv", "records": pre_thr_ctrl_rows},
            "component_token_vs_control": {"source": "raw-data/per_case_token_components.csv", "records": comp_ctrl_rows},
            "component_token_threshold_tests": {"source": "raw-data/per_case_token_components.csv", "records": comp_thr_ctrl_rows},
            "independence_tokens": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": ind_tok_rows},
            "independence_component_tokens": {"source": "raw-data/per_case_token_components.csv", "records": ind_comp_tok_rows},
            "independence_accuracy_multiplicative": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": ind_acc_rows},
            "s_vs_x_accuracy": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": svx_acc_rows},
            "s_vs_x_tokens": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": svx_tok_rows},
            "s_vs_x_token_thresholds": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": svx_thr_rows},
            "s_vs_x_pre_payload_thresholds": {"source": "raw-data/per_case_step0_pre_payload_tokens.csv", "records": svx_pre_thr_rows},
            "s_vs_x_component_tokens": {"source": "raw-data/per_case_token_components.csv", "records": svx_comp_tok_rows},
            "s_vs_x_component_thresholds": {"source": "raw-data/per_case_token_components.csv", "records": svx_comp_thr_rows},
            "long_context_vs_matched_base": {"source": "raw-data/per_case_accuracy_tokens.csv", "records": lc_base_rows},
        },
    }

    assert packet["official_settlement"] is False
    for dname, dval in packet["datasets"].items():
        for r in dval["records"]:
            if r.get("official_settlement") is not False:
                raise ValueError(f"official_settlement is not False in {dname}")

    return packet


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Tool compression</title>
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' rx='2' fill='%231f1e1b'/%3E%3C/svg%3E">
  <style>

:root{
  --bg:#f3f2ee; --surface:#ffffff; --surface-2:#f8f7f4;
  --ink:#1d1c1a; --ink-2:#45433f; --muted:#67645e; --faint:#8a867e;
  --line:#dcd9d1; --line-2:#c9c5bb; --line-strong:#9d998f;
  --rail:#1f1e1b; --rail-ink:#e9e6df; --rail-muted:#a6a198; --rail-line:#34322d;
  --accent:#2d4a66; --accent-soft:#e6ecf1;
  --na:#e4e2dc; --na-line:#1d1c1a;
  --sig:#2f5d3a; --sig-bg:#e7f0e9;
  --sans:"IBM Plex Sans", system-ui, sans-serif;
  --mono:"IBM Plex Mono", ui-monospace, monospace;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--bg);font-family:var(--sans);color:var(--ink);-webkit-font-smoothing:antialiased}
body{min-width:0}
.app{width:100%;min-height:100vh;margin:0 auto;background:var(--bg);display:flex;flex-direction:column}
@media (min-width:1100px){.app{height:100vh;overflow:hidden}}
button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}
:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.shell{flex:1 1 auto;display:flex;min-height:0}
.rail{width:200px;flex:0 0 200px;background:var(--rail);color:var(--rail-ink);display:flex;flex-direction:column;padding:16px 12px 12px}
.rail .brand{padding:2px 8px 14px;border-bottom:1px solid var(--rail-line);margin-bottom:10px}
.rail .brand .t{font-size:15px;font-weight:600;line-height:1.25}
.rail .grp{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--rail-muted);padding:12px 8px 6px}
.nav{display:flex;align-items:center;gap:9px;height:34px;padding:0 8px;border-radius:5px;color:var(--rail-ink);font-size:13px;width:100%;text-align:left}
.nav.on{background:#34322d;box-shadow:inset 2px 0 0 #e9e6df}
.rail .foot{margin-top:auto;border-top:1px solid var(--rail-line);padding:12px 8px 2px;font-size:11px;color:var(--rail-muted);line-height:1.5}
.rail .foot b{color:var(--rail-ink);font-weight:500}
.main{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;padding:16px 20px 16px}
.head{display:flex;align-items:flex-end;gap:16px;min-height:42px;flex:0 0 auto}
.head h1{font-size:19px;font-weight:600;margin:0;line-height:1.25}
.head .sub{font-size:12.5px;color:var(--muted);margin-top:3px;line-height:1.35}
.filters{display:flex;align-items:center;gap:10px;margin-top:12px;flex:0 0 auto;flex-wrap:wrap}
.fl{display:flex;align-items:center;gap:8px;min-width:0;flex-wrap:wrap}
.fl .k{font-size:11.5px;color:var(--muted);white-space:nowrap}
.seg{display:inline-flex;border:1px solid var(--line-2);border-radius:5px;background:var(--surface);overflow:hidden;height:30px}
.seg button{display:inline-flex;align-items:center;padding:0 12px;font-size:12.5px;color:var(--ink-2);border-right:1px solid var(--line);height:100%}
.seg button:last-child{border-right:0}
.seg button.on{background:var(--accent);color:#fff;font-weight:500}
.filters .spacer{flex:1 1 auto}
.content{flex:1 1 auto;min-height:0;display:flex;margin-top:12px}
.panel{background:var(--surface);border:1px solid var(--line);border-radius:6px;display:flex;flex-direction:column;min-width:0;min-height:0;overflow:hidden;width:100%}
.panel .ph{flex:0 0 auto;display:flex;align-items:center;gap:10px;padding:0 14px;height:40px;border-bottom:1px solid var(--line);background:var(--surface-2)}
.panel .ph h2{font-size:13.5px;font-weight:600;margin:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.panel .ph .meta{margin-left:auto;font-size:11.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.panel .pb{flex:1 1 auto;min-height:0;overflow:auto;position:relative}
.panel .pf{flex:0 0 auto;border-top:1px solid var(--line);padding:8px 14px;font-size:11.5px;color:var(--muted);line-height:1.4;background:var(--surface-2)}
table.mx{border-collapse:separate;border-spacing:0;width:max-content;min-width:100%;font-size:12px}
table.mx th,table.mx td{border-bottom:1px solid var(--line);border-right:1px solid var(--line);padding:0 8px;height:32px;vertical-align:middle;background:var(--surface)}
table.mx thead{position:sticky;top:0;z-index:3}
table.mx thead th{background:var(--surface-2);font-weight:600;font-size:11px;color:var(--ink-2);text-align:center;height:auto;min-height:36px;padding:6px 8px;line-height:1.25;white-space:normal}
table.mx thead tr.sub th{font-weight:500;font-size:10.5px;color:var(--muted)}
table.mx thead tr.sub2 th{font-weight:500;font-size:10.5px;color:var(--muted)}
table.mx th.l,table.mx td.l{position:sticky;left:0;z-index:2;text-align:left;background:var(--surface);min-width:150px;max-width:200px}
table.mx thead th.l{z-index:4;background:var(--surface-2)}
table.mx th.sep,table.mx td.sep{border-left:2px solid var(--line-strong)}
table.mx td.num,.num{font-family:var(--mono);font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
table.mx td.na{
  background:
    linear-gradient(to top right, transparent calc(50% - 0.8px), var(--na-line) 50%, transparent calc(50% + 0.8px)),
    var(--na);
  color:transparent; text-align:center; min-width:44px;
}
table.mx td.sig{background:var(--sig-bg)}
table.mx td.sig .p{color:var(--sig);font-weight:600}
.subn{display:inline-block;font-family:var(--sans);font-size:10px;color:var(--accent);background:var(--accent-soft);border-radius:3px;padding:0 4px;margin-right:5px;vertical-align:1px}
.hyp{font-size:10px;font-weight:500;color:var(--muted);display:block;margin-top:2px}
.tog{display:inline-flex;align-items:center;gap:6px;height:28px;padding:0 10px;border:1px solid var(--line-2);border-radius:5px;background:var(--surface);font-size:12px;color:var(--ink-2)}
.tog.on{background:var(--accent-soft);border-color:#9db0c2;color:var(--accent);font-weight:500}
.tog .dot{width:7px;height:7px;border-radius:50%;background:var(--line-strong)}
.tog.on .dot{background:var(--accent)}
@media (max-width:1099px){
  .shell{flex-direction:column}
  .rail{width:auto;flex:0 0 auto;flex-direction:row;flex-wrap:wrap;align-items:center;padding:10px 12px;gap:6px}
  .rail .brand{border-bottom:0;margin:0;padding:0 8px 0 0}
  .rail .grp{display:none}
  .nav{width:auto;flex:0 0 auto}
  .rail .foot{flex:1 1 100%;margin-top:0;border-top:0;padding:4px 8px 0}
  .main{padding:12px}
  .head h1{white-space:normal}
}
@media (max-width:640px){
  .rail .foot{display:none}
  .seg button{padding:0 8px}
}

.methods{padding:16px 18px 24px;overflow:auto;display:flex;flex-direction:column;gap:14px;max-width:860px}
.methods h2{font-size:14px;margin:0 0 6px}
.methods p,.methods li{font-size:12.5px;line-height:1.45;color:var(--ink-2);margin:0}
.methods ul{margin:0;padding-left:18px;display:flex;flex-direction:column;gap:4px}
.ovgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;padding:14px}
.card{border:1px solid var(--line);border-radius:6px;padding:12px 14px;background:var(--surface)}
.card .k{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.card .v{font-size:20px;font-weight:600;margin-top:4px;font-family:var(--mono)}
.card .s{font-size:12px;color:var(--ink-2);margin-top:4px;line-height:1.35}
.modechip{display:inline-block;font-family:var(--mono);font-size:10.5px;padding:1px 6px;border-radius:3px;background:var(--accent-soft);color:var(--accent);margin-left:6px}

  </style>
</head>
<body>
<div class="app" id="app">
  <div class="shell">
    <aside class="rail">
      <div class="brand">
        <div class="t">Tool compression</div>
      </div>
      <div class="grp">Explore</div>
      <button class="nav" type="button" data-view="overview"><span class="lbl">Overview</span></button>
      <button class="nav on" type="button" data-view="results"><span class="lbl">Results</span></button>
      <div class="grp">Special analyses</div>
      <button class="nav" type="button" data-view="indep"><span class="lbl">Independence</span></button>
      <button class="nav" type="button" data-view="svx"><span class="lbl">S vs X</span></button>
      <div class="grp">Reference</div>
      <button class="nav" type="button" data-view="methods"><span class="lbl">Data &amp; methods</span></button>
      <div class="foot">
        <b>U</b> unmodified tools<br>
        <b>S</b> edits one tool at a time<br>
        <b>X</b> appends ≤ 1 contrast cue<br>
        <b>SX</b> S, then that cue
      </div>
    </aside>
    <div class="main" id="main"></div>
  </div>
</div>
<script type="application/json" id="packet">__PACKET_JSON__</script>
<script>

(function () {
  const packet = JSON.parse(document.getElementById("packet").textContent);
  const CATS = packet.cats;
  const XFULL = new Set(packet.x_full_sets);
  const THRS = packet.thresholds; // 0.10, 0.15, 0.20
  const COMPS = packet.components; // input, reasoning, sole_output, consolidated_output
  const DS = packet.datasets;

  const RAW_TOK_COLS = [
    ["input", "Input", "Input tokens = prompt_tokens"],
    ["reasoning", "Reasoning", "Reasoning tokens = reasoning_tokens from succeeded-session bills (billed inside output_tokens)"],
    ["sole_output", "Sole out", "Sole output tokens = output_tokens − reasoning_tokens (output excluding reasoning)"],
    ["consolidated_output", "Cons. out", "Consolidated output tokens = provider output_tokens (sole output + reasoning)"],
    ["total", "Total", "Total tokens = prompt_tokens + output_tokens (input + consolidated output)"],
  ];

  const COMP_HYP_META = {
    input: { short: "Input", hyp: "prompt_tokens" },
    reasoning: { short: "Reasoning", hyp: "reasoning_tokens" },
    sole_output: { short: "Sole output", hyp: "out − reasoning" },
    consolidated_output: { short: "Cons. output", hyp: "out + reasoning" },
  };

  const state = {
    view: "results",
    mode: "on", // on | off | side
    showRawTok: true,
    showCompTests: true,
    expandX: false,
    expandSX: false,
    pairingMode: "auto", // auto | all_ids | both_finished
    tokenView: "summary", // summary | thresholds
    thrBasis: "pre_payload", // pre_payload | total_tokens
  };

  const main = document.getElementById("main");

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fnum(v) {
    if (v == null || v === "" || (typeof v === "number" && !Number.isFinite(v))) return null;
    const n = Number(v);
    return Number.isFinite(n) ? n : null;
  }

  function roundHalfAwayFromZero(v) {
    return v < 0 ? -Math.round(-v) : Math.round(v);
  }

  function fmtInt(v) {
    const n = fnum(v);
    if (n == null) return "—";
    return Math.round(n).toLocaleString("en-US");
  }

  function fmtP(v) {
    const n = fnum(v);
    if (n == null) return "—";
    if (n < 0.0001) return "<0.0001";
    if (n < 0.001) return n.toFixed(4);
    if (n < 0.05) {
      for (let d = 3; d <= 6; d++) {
        const s = n.toFixed(d);
        if (Number(s) < 0.05) return s;
      }
      return "<0.05";
    }
    return n.toFixed(3);
  }

  function fmtPct(v, d) {
    const n = fnum(v);
    if (n == null) return "—";
    const dig = d == null ? 1 : d;
    return n.toFixed(dig) + "%";
  }

  function fmtSignedPct(v, d) {
    const n = fnum(v);
    if (n == null) return "—";
    const dig = d == null ? 1 : d;
    const mag = Math.abs(n).toFixed(dig) + "%";
    if (Number(Math.abs(n).toFixed(dig)) === 0) return "0.0%";
    return (n > 0 ? "+" : "-") + mag;
  }

  function fmtSignedTok(v) {
    const n = fnum(v);
    if (n == null) return "—";
    const abs = Math.abs(n);
    if (abs >= 999.5) {
      const k = (abs / 1000).toFixed(1) + "k";
      return (n >= 0 ? "+" : "-") + k;
    }
    const r = roundHalfAwayFromZero(n);
    if (r === 0) return "0";
    return (r > 0 ? "+" : "") + String(r);
  }

  function fmtUnsignedTok(v) {
    const n = fnum(v);
    if (n == null) return "—";
    if (Math.abs(n) >= 999.5) return (n / 1000).toFixed(1) + "k";
    return String(roundHalfAwayFromZero(n));
  }

  function defaultPairing(mode) {
    return mode === "on" ? "all_ids" : "both_finished";
  }

  function pairingFor(mode) {
    if (state.pairingMode === "auto") return defaultPairing(mode);
    return state.pairingMode;
  }

  function viewModes() {
    if (state.mode === "side") return ["on", "off"];
    return [state.mode];
  }

  function fmtSameGroundN(n, nTot) {
    if (n == null) return "n = —";
    if (nTot != null && n !== nTot) return `n = ${n}/${nTot} same case_ids`;
    return `n = ${n} same case_ids`;
  }

  function indexBy() {
    const raw = new Map();
    DS.raw_accuracy.records.forEach((r) => {
      raw.set([r.thinking_mode, r.scope, r.pairing_rule].join("|"), r);
    });
    const rawTok = new Map();
    DS.raw_tokens.records.forEach((r) => {
      rawTok.set([r.thinking_mode, r.scope, r.pairing_rule].join("|"), r);
    });
    const acc = new Map();
    DS.accuracy_vs_control.records.forEach((r) => {
      acc.set([r.thinking_mode, r.scope, r.pairing_rule, r.pair].join("|"), r);
    });
    const tok = new Map();
    DS.token_vs_control.records.forEach((r) => {
      tok.set([r.thinking_mode, r.scope, r.pair].join("|"), r);
    });
    const thr = new Map();
    DS.token_threshold_tests.records.forEach((r) => {
      thr.set([r.thinking_mode, r.scope, r.pair, String(r.threshold)].join("|"), r);
    });
    const preThr = new Map();
    DS.token_pre_payload_threshold_tests.records.forEach((r) => {
      preThr.set([r.thinking_mode, r.scope, r.pair, String(r.threshold)].join("|"), r);
    });
    const compTok = new Map();
    DS.component_token_vs_control.records.forEach((r) => {
      compTok.set([r.thinking_mode, r.scope, r.pair, r.component].join("|"), r);
    });
    const compThr = new Map();
    DS.component_token_threshold_tests.records.forEach((r) => {
      compThr.set([r.thinking_mode, r.scope, r.pair, r.component, String(r.threshold)].join("|"), r);
    });
    const indT = new Map();
    DS.independence_tokens.records.forEach((r) => {
      indT.set([r.thinking_mode, r.scope].join("|"), r);
    });
    const indCompT = new Map();
    DS.independence_component_tokens.records.forEach((r) => {
      indCompT.set([r.thinking_mode, r.scope, r.component].join("|"), r);
    });
    const indA = new Map();
    DS.independence_accuracy_multiplicative.records.forEach((r) => {
      indA.set([r.thinking_mode, r.scope, r.pairing_rule].join("|"), r);
    });
    const sxAcc = new Map();
    DS.s_vs_x_accuracy.records.forEach((r) => {
      sxAcc.set([r.thinking_mode, r.scope, r.pairing_rule].join("|"), r);
    });
    const sxTok = new Map();
    DS.s_vs_x_tokens.records.forEach((r) => {
      sxTok.set([r.thinking_mode, r.scope].join("|"), r);
    });
    const sxThr = new Map();
    DS.s_vs_x_token_thresholds.records.forEach((r) => {
      sxThr.set([r.thinking_mode, r.scope, String(r.threshold)].join("|"), r);
    });
    const sxPreThr = new Map();
    DS.s_vs_x_pre_payload_thresholds.records.forEach((r) => {
      sxPreThr.set([r.thinking_mode, r.scope, String(r.threshold)].join("|"), r);
    });
    const sxCompTok = new Map();
    DS.s_vs_x_component_tokens.records.forEach((r) => {
      sxCompTok.set([r.thinking_mode, r.scope, r.component].join("|"), r);
    });
    const sxCompThr = new Map();
    DS.s_vs_x_component_thresholds.records.forEach((r) => {
      sxCompThr.set([r.thinking_mode, r.scope, r.component, String(r.threshold)].join("|"), r);
    });
    const lcBase = new Map();
    DS.long_context_vs_matched_base.records.forEach((r) => {
      lcBase.set([r.thinking_mode, r.scope, r.pair].join("|"), r);
    });
    return {
      raw, rawTok, acc, tok, thr, preThr, compTok, compThr,
      indT, indCompT, indA, sxAcc, sxTok, sxThr, sxPreThr, sxCompTok, sxCompThr, lcBase,
    };
  }

  const IX = indexBy();

  function editorsVisible() {
    const eds = ["S"];
    if (state.expandX) eds.push("X");
    if (state.expandSX) eds.push("SX");
    return eds;
  }

  function rawTokenArmsResults() {
    return ["U", ...editorsVisible()];
  }

  function naTooltip(raw) {
    if (raw && raw.x_cue_present_pct != null) {
      const pct = Number(raw.x_cue_present_pct);
      const c = raw.x_cue_present_cases;
      const tot = raw.n_total != null ? raw.n_total : raw.n_U;
      if (pct > 0) {
        const cnt = (c != null && tot != null) ? `${c}/${tot} cases, ` : "";
        return `NA — X partially applied on this set (${cnt}${pct.toFixed(1)}%; X/SX shown only at 100%)`;
      }
      const cnt0 = tot != null ? `0/${tot} scoring cases` : "0% of scoring cases";
      return `NA — X cue present on ${cnt0} (X/SX shown only at 100%)`;
    }
    return "NA — X not applied at 100% on this set";
  }

  function naCell(raw, sep, customTip) {
    const cls = "na" + (sep ? " sep" : "");
    const tip = customTip || naTooltip(raw);
    return `<td class="${cls}" title="${esc(tip)}"> </td>`;
  }

  function zeroControlTip(compRow) {
    if (!compRow) return "NA — control component sum is 0 (saving ratio 1 − 0/0 undefined)";
    const nStr = fmtSameGroundN(compRow.n, compRow.n_total);
    return `NA — thinking-${compRow.thinking_mode} · ${compRow.pair} · ${compRow.component} · ${nStr} · pairing = both_finished · control ${compRow.arm_B} sum = 0 (${compRow.arm_A} sum = ${compRow.sum_A}; saving ratio 1 − 0/0 undefined)`;
  }

  function tokenSummaryTip(tokRow, extraNote) {
    if (!tokRow) return "";
    const m = tokRow.thinking_mode;
    const a = tokRow.arm_A;
    const b = tokRow.arm_B;
    const nStr = fmtSameGroundN(tokRow.n, tokRow.n_total);
    const compLbl = tokRow.component ? ` · component = ${tokRow.component} (${tokRow.token_field})` : "";
    const bScale = `${b} = ${fmtUnsignedTok(tokRow.tok_per_case_B)} tok/case` +
      (tokRow.tok_per_bill_B != null ? ` (${fmtUnsignedTok(tokRow.tok_per_bill_B)}/bill)` : "");
    const aScale = `${a} = ${fmtUnsignedTok(tokRow.tok_per_case_A)} tok/case`;
    const sums = `Σ${b} = ${fmtInt(tokRow.sum_B)}, Σ${a} = ${fmtInt(tokRow.sum_A)}`;
    const med = tokRow.median_case_savings_pct != null
      ? ` · median case = ${fmtSignedPct(tokRow.median_case_savings_pct, 1)} (${tokRow.cases_saved}/${tokRow.n} saved)`
      : "";
    const bootNote = (tokRow.zero_control_boot_draws && tokRow.zero_control_boot_draws > 0)
      ? ` · boot draws with ${b}>0: ${tokRow.boot_draws_used}/${packet.b_boot}`
      : "";
    const note = extraNote ? ` · ${extraNote}` : "";
    return `thinking-${m} · ${tokRow.pair}${compLbl} · ${nStr} · pairing = both_finished · ${sums} (${bScale}, ${aScale})${med}${bootNote}${note}`;
  }

  function tokenPermTip(tokRow, extraNote) {
    if (!tokRow) return "";
    const pDetail = tokRow.perm_kind && tokRow.perm_kind.startsWith("exact_")
      ? `exact ${tokRow.perm_draws} sign-flips (${tokRow.perm_exceed_count}/${tokRow.perm_draws} ≥ obs)`
      : `sign-flip perm B=${packet.b_perm} (${tokRow.perm_exceed_count}/${tokRow.perm_draws} ≥ obs)`;
    return tokenSummaryTip(tokRow, `1-sided H1: save > 0%, ${pDetail}` + (extraNote ? ` · ${extraNote}` : ""));
  }

  function tokenThrTip(thrRow, tokRow, extraNote) {
    if (!thrRow) return "";
    const isPre = state.thrBasis === "pre_payload";
    const basisLbl = isPre ? "Pre-payload (bills × Step-0 prompt)" : "Total tokens (unadjusted)";
    const lcDiag = IX.lcBase.get([thrRow.thinking_mode, thrRow.scope, thrRow.pair].join("|"));
    const lcNote = lcDiag
      ? ` · vs matched multi_turn_base: ${lcDiag.abs_saved_ratio_lc_over_base.toFixed(2)}× abs saved (${fmtSignedPct(lcDiag.lc_saved_pct_of_matched_base_U, 1)} of base U)`
      : "";
    const base = tokRow
      ? (isPre
          ? `Pre-payload save = ${fmtSignedPct(thrRow.savings_point_pct, 1)} (${thrRow.arm_B} = ${fmtUnsignedTok(tokRow.pre_payload_tok_per_case_B)} pre-tok/case, ${thrRow.arm_A} = ${fmtUnsignedTok(tokRow.pre_payload_tok_per_case_A)} pre-tok/case), raw cohort save = ${fmtSignedPct(tokRow.savings_point_pct, 1)}, ${fmtSignedTok(tokRow.saved_tok_per_case)} tok/case`
          : `Save = ${fmtSignedPct(tokRow.savings_point_pct, 1)}, ${fmtSignedTok(tokRow.saved_tok_per_case)} tok/case, ${thrRow.arm_B} = ${fmtUnsignedTok(tokRow.tok_per_case_B)} tok/case`)
      : `Save = ${fmtSignedPct(thrRow.savings_point_pct, 1)}`;
    const nStr = fmtSameGroundN(thrRow.n, thrRow.n_total);
    const note = extraNote ? ` · ${extraNote}` : "";
    return `thinking-${thrRow.thinking_mode} · ${thrRow.pair} · ${nStr} · pairing = both_finished · basis = ${basisLbl} · 1-sided case bootstrap H1: save > ${thrRow.threshold_pct.toFixed(0)}% (${base})${lcNote}${note}`;
  }

  function tokenThrBoundTip(anyThrRow, tokRow, extraNote) {
    if (!tokRow) return "";
    const isPre = state.thrBasis === "pre_payload";
    if (!isPre) {
      return tokenSummaryTip(
        tokRow,
        `1-sided 95% lower case-bootstrap bound on total tokens (unadjusted, B=${packet.b_boot})` +
          (extraNote ? ` · ${extraNote}` : "")
      );
    }
    const nStr = fmtSameGroundN(tokRow.n, tokRow.n_total);
    const preSave = anyThrRow ? anyThrRow.savings_point_pct : tokRow.pre_payload_savings_point_pct;
    const preLo = anyThrRow ? anyThrRow.boot_lower_95_one_sided_pct : tokRow.pre_payload_boot_lower_95_one_sided_pct;
    const note = extraNote ? ` · ${extraNote}` : "";
    return `thinking-${tokRow.thinking_mode} · ${tokRow.pair} · ${nStr} · pairing = both_finished · basis = Pre-payload (bills × Step-0 prompt) · Pre-payload save = ${fmtSignedPct(preSave, 1)}, @ p=0.05 = ${fmtSignedPct(preLo, 1)} (${tokRow.arm_B} = ${fmtUnsignedTok(tokRow.pre_payload_tok_per_case_B)} pre-tok/case, ${tokRow.arm_A} = ${fmtUnsignedTok(tokRow.pre_payload_tok_per_case_A)} pre-tok/case; raw total save = ${fmtSignedPct(tokRow.savings_point_pct, 1)}, ${fmtSignedTok(tokRow.saved_tok_per_case)} tok/case) · 1-sided 95% lower case-bootstrap bound (B=${packet.b_boot})${note}`;
  }

  function compThrTip(thrRow, compRow, extraNote) {
    if (!thrRow || !compRow) return "";
    const nStr = fmtSameGroundN(thrRow.n, thrRow.n_total);
    const bUsed = thrRow.boot_draws_used || packet.b_boot;
    const note = extraNote ? ` · ${extraNote}` : "";
    return `thinking-${thrRow.thinking_mode} · ${thrRow.pair} · component = ${thrRow.component} (${thrRow.threshold_basis}) · ${nStr} · pairing = both_finished · 1-sided case bootstrap (B=${bUsed}) H1: save > ${thrRow.threshold_pct.toFixed(0)}% (Save = ${fmtSignedPct(compRow.savings_point_pct, 1)}, ${fmtSignedTok(compRow.saved_tok_per_case)} tok/case, Σ${compRow.arm_B} = ${fmtInt(compRow.sum_B)}, Σ${compRow.arm_A} = ${fmtInt(compRow.sum_A)})${note}`;
  }

  function renderTokenBlockCells(tokRow, thrLookup, sep0, rowAccN, rowAccRule) {
    let html = "";
    const mismatchN = tokRow && rowAccN != null && tokRow.n !== rowAccN;
    const mismatchNote = mismatchN ? `token n = ${tokRow.n} both_finished (row accuracy uses ${rowAccRule} n = ${rowAccN})` : "";
    const nBadge = mismatchN ? `<span class="subn">n=${esc(String(tokRow.n))}</span>` : "";

    if (state.tokenView === "summary") {
      if (!tokRow) {
        return `<td class="num${sep0 ? " sep" : ""}">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>`;
      }
      const baseTip = tokenSummaryTip(tokRow, mismatchNote);
      const boundTip = tokenSummaryTip(tokRow, `1-sided 95% lower case-bootstrap bound (B=${packet.b_boot})` + (mismatchNote ? ` · ${mismatchNote}` : ""));
      const permTip = tokenPermTip(tokRow, mismatchNote);
      const pVal = fnum(tokRow.p_perm_one_sided_saving_gt_0);
      const sig = pVal != null && pVal < 0.05;
      html += `<td class="num${sep0 ? " sep" : ""}" title="${esc(baseTip)}">${nBadge}${esc(fmtSignedPct(tokRow.savings_point_pct, 1))}</td>`;
      html += `<td class="num" title="${esc(baseTip)}">${esc(fmtSignedTok(tokRow.saved_tok_per_case))}</td>`;
      html += `<td class="num" title="${esc(boundTip)}">${esc(fmtSignedPct(tokRow.boot_lower_95_one_sided_pct, 1))}</td>`;
      html += `<td class="num${sig ? " sig" : ""}" title="${esc(permTip)}"><span class="p">${esc(fmtP(pVal))}</span></td>`;
      return html;
    }

    THRS.forEach((thr, ti) => {
      const row = thrLookup(thr);
      const sep = sep0 && ti === 0 ? " sep" : "";
      const badge = ti === 0 ? nBadge : "";
      if (!row) {
        html += `<td class="num${sep}">—</td>`;
        return;
      }
      const pVal = fnum(row.p_one_sided_gt_threshold);
      const sig = pVal != null && pVal < 0.05;
      const tip = tokenThrTip(row, tokRow, mismatchNote);
      html += `<td class="num${sep}${sig ? " sig" : ""}" title="${esc(tip)}">${badge}<span class="p">${esc(fmtP(pVal))}</span></td>`;
    });
    const any = thrLookup(THRS[0]) || tokRow;
    const isPre = state.thrBasis === "pre_payload";
    const boundTip = tokenThrBoundTip(any, tokRow, mismatchNote);
    const boundVal = any ? (isPre && any.boot_lower_95_one_sided_pct != null ? any.boot_lower_95_one_sided_pct : tokRow.boot_lower_95_one_sided_pct) : null;
    html += `<td class="num"${boundTip ? ` title="${esc(boundTip)}"` : ""}>${boundVal != null ? esc(fmtSignedPct(boundVal, 1)) : "—"}</td>`;
    return html;
  }

  function renderComponentBlockCells(compRow, thrLookup, sep0, rowAccN, rowAccRule) {
    if (compRow && !compRow.ratio_defined) {
      const tip = zeroControlTip(compRow);
      let h = "";
      for (let k = 0; k < 4; k++) {
        h += naCell(null, sep0 && k === 0, tip);
      }
      return h;
    }
    let html = "";
    const mismatchN = compRow && rowAccN != null && compRow.n !== rowAccN;
    const mismatchNote = mismatchN ? `token n = ${compRow.n} both_finished (row accuracy uses ${rowAccRule} n = ${rowAccN})` : "";
    const nBadge = mismatchN ? `<span class="subn">n=${esc(String(compRow.n))}</span>` : "";

    if (state.tokenView === "summary") {
      if (!compRow) {
        return `<td class="num${sep0 ? " sep" : ""}">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>`;
      }
      const bUsed = compRow.boot_draws_used || packet.b_boot;
      const baseTip = tokenSummaryTip(compRow, mismatchNote);
      const boundTip = tokenSummaryTip(compRow, `1-sided 95% lower case-bootstrap bound (B=${bUsed})` + (mismatchNote ? ` · ${mismatchNote}` : ""));
      const permTip = tokenPermTip(compRow, mismatchNote);
      const pVal = fnum(compRow.p_perm_one_sided_saving_gt_0);
      const sig = pVal != null && pVal < 0.05;
      html += `<td class="num${sep0 ? " sep" : ""}" title="${esc(baseTip)}">${nBadge}${esc(fmtSignedPct(compRow.savings_point_pct, 1))}</td>`;
      html += `<td class="num" title="${esc(baseTip)}">${esc(fmtSignedTok(compRow.saved_tok_per_case))}</td>`;
      html += `<td class="num" title="${esc(boundTip)}">${esc(fmtSignedPct(compRow.boot_lower_95_one_sided_pct, 1))}</td>`;
      html += `<td class="num${sig ? " sig" : ""}" title="${esc(permTip)}"><span class="p">${esc(fmtP(pVal))}</span></td>`;
      return html;
    }

    THRS.forEach((thr, ti) => {
      const row = thrLookup(thr);
      const sep = sep0 && ti === 0 ? " sep" : "";
      const badge = ti === 0 ? nBadge : "";
      if (!row) {
        html += `<td class="num${sep}">—</td>`;
        return;
      }
      const pVal = fnum(row.p_one_sided_gt_threshold);
      const sig = pVal != null && pVal < 0.05;
      const tip = compThrTip(row, compRow, mismatchNote);
      html += `<td class="num${sep}${sig ? " sig" : ""}" title="${esc(tip)}">${badge}<span class="p">${esc(fmtP(pVal))}</span></td>`;
    });
    const bUsed = compRow ? (compRow.boot_draws_used || packet.b_boot) : packet.b_boot;
    const boundTip = compRow
      ? tokenSummaryTip(compRow, `1-sided 95% lower case-bootstrap bound on ${compRow.component} (B=${bUsed})` + (mismatchNote ? ` · ${mismatchNote}` : ""))
      : "";
    const boundVal = compRow ? compRow.boot_lower_95_one_sided_pct : null;
    html += `<td class="num"${boundTip ? ` title="${esc(boundTip)}"` : ""}>${boundVal != null ? esc(fmtSignedPct(boundVal, 1)) : "—"}</td>`;
    return html;
  }

  function renderRawTokenArmCells(rawTokRow, rawAccRow, arm, xOk, sep0) {
    if ((arm === "X" || arm === "SX") && !xOk) {
      let h = "";
      for (let k = 0; k < RAW_TOK_COLS.length; k++) {
        h += naCell(rawAccRow, sep0 && k === 0);
      }
      return h;
    }
    if (!rawTokRow) {
      return RAW_TOK_COLS.map((_, k) => `<td class="num${sep0 && k === 0 ? " sep" : ""}">—</td>`).join("");
    }
    const m = rawTokRow.thinking_mode;
    const rule = rawTokRow.pairing_rule;
    const na = rawTokRow["n_" + arm];
    const nTot = rawTokRow.n_total;
    const bills = rawTokRow["bills_" + arm];
    const repBills = rawTokRow["reasoning_reported_bills_" + arm];
    const nStr = fmtSameGroundN(na, nTot);

    return RAW_TOK_COLS.map(([ckey, _clab, cdesc], k) => {
      const sumVal = rawTokRow[`${ckey}_sum_${arm}`];
      const perCase = rawTokRow[`${ckey}_per_case_${arm}`];
      let extra = "";
      if (ckey === "reasoning") {
        extra = m === "off"
          ? ` · thinking disabled (provider reported explicit 0 on ${repBills}/${bills} bills and omitted reasoning_tokens field on ${bills - repBills}/${bills} bills)`
          : ` · reported on ${repBills}/${bills} succeeded-session bills`;
      }
      const tip = `thinking-${m} · arm ${arm} · ${cdesc} · set sum = ${fmtInt(sumVal)} (${fmtUnsignedTok(perCase)} tok/case across ${bills} bills) · ${nStr} · pairing = ${rule}${extra}`;
      return `<td class="num${sep0 && k === 0 ? " sep" : ""}" title="${esc(tip)}">${esc(fmtInt(sumVal))}</td>`;
    }).join("");
  }

  function filtersHtml() {
    const modes = [
      ["on", "Thinking on"],
      ["off", "Thinking off"],
      ["side", "Side by side"],
    ].map(([v, lab]) => `<button type="button" class="${state.mode === v ? "on" : ""}" data-act="mode" data-value="${v}">${lab}</button>`).join("");

    const rules = [
      ["auto", "Auto"],
      ["all_ids", "All ids"],
      ["both_finished", "Both finished"],
    ].map(([v, lab]) => {
      const on = state.pairingMode === v;
      return `<button type="button" class="${on ? "on" : ""}" data-act="pair" data-value="${v}">${lab}</button>`;
    }).join("");

    const tokViews = [
      ["summary", "Summary"],
      ["thresholds", "Thresholds"],
    ].map(([v, lab]) => `<button type="button" class="${state.tokenView === v ? "on" : ""}" data-act="tokview" data-value="${v}">${lab}</button>`).join("");

    const thrBases = [
      ["pre_payload", "Pre-payload"],
      ["total_tokens", "Total tokens"],
    ].map(([v, lab]) => `<button type="button" class="${state.thrBasis === v ? "on" : ""}" data-act="thrbasis" data-value="${v}">${lab}</button>`).join("");

    const rawTokBtn = `<button type="button" class="tog ${state.showRawTok ? "on" : ""}" data-act="togRawTok"><span class="dot"></span>${state.showRawTok ? "Raw tokens shown" : "Show raw tokens"}</button>`;
    const compBtn = `<button type="button" class="tog ${state.showCompTests ? "on" : ""}" data-act="togComp"><span class="dot"></span>${state.showCompTests ? "Component tests shown" : "Show component tests"}</button>`;
    const xBtn = `<button type="button" class="tog ${state.expandX ? "on" : ""}" data-act="expX"><span class="dot"></span>${state.expandX ? "X columns shown" : "Expand X"}</button>`;
    const sxBtn = `<button type="button" class="tog ${state.expandSX ? "on" : ""}" data-act="expSX"><span class="dot"></span>${state.expandSX ? "SX columns shown" : "Expand SX"}</button>`;

    const showPair = state.view === "results" || state.view === "svx" || state.view === "indep";
    const showTokView = state.view === "results" || state.view === "svx";
    const showThrBasis = showTokView && state.tokenView === "thresholds";
    const showColsResults = state.view === "results";
    const showColsSvx = state.view === "svx";
    const showColsIndep = state.view === "indep";

    let colTogs = "";
    if (showColsResults) {
      colTogs = `<div class="fl"><span class="k">Columns</span>${rawTokBtn}${compBtn}${xBtn}${sxBtn}</div>`;
    } else if (showColsSvx) {
      colTogs = `<div class="fl"><span class="k">Columns</span>${rawTokBtn}${compBtn}</div>`;
    } else if (showColsIndep) {
      colTogs = `<div class="fl"><span class="k">Columns</span>${compBtn}</div>`;
    }

    return `<div class="filters">
      <div class="fl"><span class="k">Thinking</span><div class="seg" role="radiogroup">${modes}</div></div>
      ${showPair ? `<div class="fl"><span class="k">Accuracy pairing</span><div class="seg" role="radiogroup">${rules}</div></div>` : ""}
      ${showTokView ? `<div class="fl"><span class="k">Token view</span><div class="seg" role="radiogroup">${tokViews}</div></div>` : ""}
      ${showThrBasis ? `<div class="fl"><span class="k">Threshold basis</span><div class="seg" role="radiogroup">${thrBases}</div></div>` : ""}
      ${colTogs}
      <div class="spacer"></div>
    </div>`;
  }

  function headHtml(title, sub) {
    return `<div class="head"><div class="tt"><h1>${title}</h1><div class="sub">${sub}</div></div></div>`;
  }

  function renderResults() {
    const modes = viewModes();
    const eds = editorsVisible();
    const rawArms = rawTokenArmsResults();
    const one = modes.length === 1;
    const isSum = state.tokenView === "summary";
    const isPre = state.thrBasis === "pre_payload";
    const title = `Results · ${one ? "thinking " + modes[0] : "side by side"}`;
    const sub = isSum
      ? `14 scoring sets vs control U (same thinking mode, case ids, and pairing rule; prerequisites &amp; failed-try sessions excluded). Raw token sums &amp; token-save hypothesis tests split into Input (prompt), Reasoning, Sole output (output − reasoning), Consolidated output (output + reasoning), and Total (input + consolidated output).`
      : (isPre
          ? `14 scoring sets vs control U (same thinking mode, case ids, and pairing rule). Total-token threshold basis defaults to Pre-payload (bills × Turn-0 Step-0 prompt) &gt; 10% / 15% / 20%; component threshold blocks test exact Input, Reasoning, Sole output, and Consolidated output &gt; 10% / 15% / 20%.`
          : `14 scoring sets vs control U (same thinking mode, case ids, and pairing rule). Thresholds test unadjusted Total tokens and each separated raw component (Input, Reasoning, Sole output, Consolidated output) &gt; 10% / 15% / 20% + @ p=0.05.`);

    const rawAccN = 2 + eds.length;
    const accHypN = eds.length;
    const totTokN = eds.length * 4;
    const rawTokN = state.showRawTok ? rawArms.length * RAW_TOK_COLS.length : 0;
    const compTokN = state.showCompTests ? eds.length * COMPS.length * 4 : 0;
    const perMode = rawAccN + accHypN + totTokN + rawTokN + compTokN;

    function modeHead() {
      return modes.map((m) => {
        const rule = pairingFor(m);
        const lab = `thinking-${m} · acc & raw tok: ${rule} · save tests: both_finished`;
        return `<th class="sep" colspan="${perMode}">${esc(lab)}</th>`;
      }).join("");
    }

    function sectionHead() {
      return modes.map(() => {
        let h = "";
        h += `<th class="sep" colspan="${rawAccN}">Raw accuracy<br><span class="hyp">same case_ids</span></th>`;
        h += `<th class="sep" colspan="${accHypN}">Comparison vs control<br><span class="hyp">H0: accuracy equal (2-sided)</span></th>`;
        eds.forEach((e, i) => {
          const hypTxt = isSum
            ? `Total (in + cons. out) · 1 − ΣT_${e}/ΣT_U`
            : (isPre
                ? `Pre-payload (bills×P0) &gt; 10/15/20% · @ p=0.05`
                : `Unadj. total &gt; 10 / 15 / 20% · @ p=0.05`);
          h += `<th class="${i === 0 ? "sep" : ""}" colspan="4">Token-save · ${e} vs U<br><span class="hyp">${hypTxt}</span></th>`;
        });
        if (state.showRawTok) {
          rawArms.forEach((a) => {
            h += `<th class="sep" colspan="${RAW_TOK_COLS.length}">Raw token use · ${a}<br><span class="hyp">set sum · succeeded run</span></th>`;
          });
        }
        if (state.showCompTests) {
          eds.forEach((e) => {
            COMPS.forEach((c) => {
              const meta = COMP_HYP_META[c.key];
              const subHyp = isSum
                ? `1 − Σ/${"Σ_U"} · ${meta.hyp}`
                : `${meta.hyp} &gt; 10/15/20% · @0.05`;
              h += `<th class="sep" colspan="4">${esc(meta.short)} save · ${e} vs U<br><span class="hyp">${subHyp}</span></th>`;
            });
          });
        }
        return h;
      }).join("");
    }

    function subHeads() {
      const tokLeaf = (sepFirst) => isSum
        ? `<th class="${sepFirst ? "sep" : ""}">Save</th><th>Tok/case</th><th>@ p=0.05</th><th>p (&gt;0%)</th>`
        : `<th class="${sepFirst ? "sep" : ""}">10%</th><th>15%</th><th>20%</th><th>@ p=0.05</th>`;

      return modes.map(() => {
        let h = "";
        h += `<th class="sep">n</th>`;
        h += `<th>U</th>`;
        eds.forEach((e) => { h += `<th>${e}</th>`; });
        eds.forEach((e, i) => {
          h += `<th class="${i === 0 ? "sep" : ""}">${e} vs U</th>`;
        });
        eds.forEach((_e, i) => {
          h += tokLeaf(i === 0);
        });
        if (state.showRawTok) {
          rawArms.forEach(() => {
            RAW_TOK_COLS.forEach(([_ck, clab, cdesc], k) => {
              h += `<th class="${k === 0 ? "sep" : ""}" title="${esc(cdesc)}">${esc(clab)}</th>`;
            });
          });
        }
        if (state.showCompTests) {
          eds.forEach(() => {
            COMPS.forEach(() => {
              h += tokLeaf(true);
            });
          });
        }
        return h;
      }).join("");
    }

    function cellsForMode(scope, m) {
      const rule = pairingFor(m);
      const xOk = XFULL.has(scope);
      let html = "";
      const raw = IX.raw.get([m, scope, rule].join("|"));
      const rawTok = IX.rawTok.get([m, scope, rule].join("|"));
      const nVal = raw ? raw.n_U : null;
      const nTot = raw && raw.n_total != null ? raw.n_total : nVal;
      const nTip = nVal == null
        ? ""
        : `thinking-${m} · ${fmtSameGroundN(nVal, nTot)} · pairing = ${rule} (prerequisites excluded)`;
      html += `<td class="num sep"${nTip ? ` title="${esc(nTip)}"` : ""}>${nVal != null ? esc(String(nVal)) : "—"}</td>`;

      html += `<td class="num"${raw ? ` title="${esc(`thinking-${m} · U: ${raw.correct_U}/${raw.n_U} · ${fmtSameGroundN(raw.n_U, nTot)} · pairing = ${rule}`)}"` : ""}>${raw ? esc(fmtPct(raw.acc_U_pct)) : "—"}</td>`;
      eds.forEach((e) => {
        if ((e === "X" || e === "SX") && !xOk) {
          html += naCell(raw, false);
          return;
        }
        const key = "acc_" + e + "_pct";
        const cKey = "correct_" + e;
        const nKey = "n_" + e;
        const tip = raw ? `thinking-${m} · ${e}: ${raw[cKey]}/${raw[nKey]} · ${fmtSameGroundN(raw[nKey], nTot)} · pairing = ${rule}` : "";
        html += `<td class="num"${tip ? ` title="${esc(tip)}"` : ""}>${raw ? esc(fmtPct(raw[key])) : "—"}</td>`;
      });

      eds.forEach((e, i) => {
        if ((e === "X" || e === "SX") && !xOk) {
          html += naCell(raw, i === 0);
          return;
        }
        const row = IX.acc.get([m, scope, rule, e + " vs U"].join("|"));
        const sep = i === 0 ? " sep" : "";
        if (!row) {
          html += `<td class="num${sep}">—</td>`;
          return;
        }
        const n = fnum(row.p_two_sided);
        const sig = n != null && n < 0.05;
        const tip = `thinking-${m} · ${row.pair} · ${fmtSameGroundN(row.n, row.n_total)} · pairing = ${rule} · 2-sided exact McNemar (${e}: ${row.correct_A}/${row.n}, U: ${row.correct_B}/${row.n}; discordant +${row.discordant_A_correct_B_wrong}/-${row.discordant_A_wrong_B_correct})`;
        html += `<td class="num${sep}${sig ? " sig" : ""}" title="${esc(tip)}"><span class="p">${esc(fmtP(n))}</span></td>`;
      });

      eds.forEach((e, i) => {
        const sep0 = i === 0;
        if ((e === "X" || e === "SX") && !xOk) {
          for (let k = 0; k < 4; k++) {
            html += naCell(raw, sep0 && k === 0);
          }
          return;
        }
        const tokRow = IX.tok.get([m, scope, e + " vs U"].join("|"));
        const thrMap = state.thrBasis === "pre_payload" ? IX.preThr : IX.thr;
        const thrLookup = (thr) => thrMap.get([m, scope, e + " vs U", String(thr)].join("|"));
        html += renderTokenBlockCells(tokRow, thrLookup, sep0, nVal, rule);
      });

      if (state.showRawTok) {
        rawArms.forEach((a) => {
          html += renderRawTokenArmCells(rawTok, raw, a, xOk, true);
        });
      }

      if (state.showCompTests) {
        eds.forEach((e) => {
          COMPS.forEach((c) => {
            if ((e === "X" || e === "SX") && !xOk) {
              for (let k = 0; k < 4; k++) {
                html += naCell(raw, k === 0);
              }
              return;
            }
            const cRow = IX.compTok.get([m, scope, e + " vs U", c.key].join("|"));
            const cThrLookup = (thr) => IX.compThr.get([m, scope, e + " vs U", c.key, String(thr)].join("|"));
            html += renderComponentBlockCells(cRow, cThrLookup, true, nVal, rule);
          });
        });
      }

      return html;
    }

    const body = CATS.map((scope) => {
      return `<tr><td class="l">${esc(scope)}</td>${modes.map((m) => cellsForMode(scope, m)).join("")}</tr>`;
    }).join("");

    const thead = `
      <tr>
        <th class="l" rowspan="3">Set</th>
        ${modeHead()}
      </tr>
      <tr class="sub">${sectionHead()}</tr>
      <tr class="sub2">${subHeads()}</tr>`;

    const compNote = `Components: Input = prompt_tokens; Reasoning = succeeded-session reasoning_tokens (0 when thinking is off); Sole out = output − reasoning; Cons. out = provider output_tokens (sole + reasoning); Total = input + cons. out.`;
    const footTxt = isSum
      ? `Same-ground rule: every figure pairs identical scoring case_ids within the same thinking mode (0 unfinished slots across all 3,127 cases/mode). Existing Token-save uses Total = prompt_tokens + output_tokens. ${compNote} Diagonal NA where X &lt; 100% or control sum is 0. Green: p &lt; 0.05.`
      : (isPre
          ? `Same-ground rule: identical scoring case_ids within each thinking mode. Total-token Thresholds default to Pre-payload (bills × Turn-0 Step-0 prompt_tokens, an input-side quantity); component Thresholds test 1 − Σcomp_editor / Σcomp_U &gt; 10% / 15% / 20%. ${compNote} Green: p &lt; 0.05.`
          : `Same-ground rule: identical scoring case_ids within each thinking mode. Unadjusted Total tokens and component Thresholds evaluate 1 − Σeditor / ΣU against 10% / 15% / 20% + @ p=0.05. ${compNote} Green: p &lt; 0.05.`);

    return `${headHtml(esc(title), sub)}
      ${filtersHtml()}
      <div class="content"><div class="panel">
        <div class="ph"><h2>Control comparisons</h2><span class="meta">Succeeded-run tokens · Input, Reasoning, Sole out, Cons. out, Total · X / SX numeric only on memory_kv &amp; memory_vector</span></div>
        <div class="pb"><table class="mx"><thead>${thead}</thead><tbody>${body}</tbody></table></div>
        <div class="pf">${footTxt}</div>
      </div></div>`;
  }

  function renderIndep() {
    const modes = viewModes();
    const one = modes.length === 1;
    const title = `Independence · S × X = SX · ${one ? "thinking " + modes[0] : "side by side"}`;
    const sub = `Only memory_kv and memory_vector (X applied on 100% of cases; all 4 arms finished 155/155). Two-sided H0: multiplicative independence on Total tokens, Accuracy, and each separated token component. Decision gate p = 0.05.`;
    const sets = ["memory_kv", "memory_vector"];
    const perMode = 9 + (state.showCompTests ? COMPS.length * 4 : 0);

    function indepBlockCells(row, m, label) {
      if (row && row.ratio_defined === false) {
        const tip = `NA — thinking-${m} · ${row.scope} · ${label} · ${fmtSameGroundN(row.n, row.n_total)} · reasoning sum is 0 on all 4 arms when thinking is disabled (multiplicative ratio 0/0 undefined)`;
        return naCell(null, true, tip) + naCell(null, false, tip) + naCell(null, false, tip) + naCell(null, false, tip);
      }
      const tp = row ? fnum(row.p_two_sided) : null;
      const tSig = tp != null && tp < 0.05;
      const bUsed = row && row.boot_draws_used ? row.boot_draws_used : packet.b_boot;
      const tokTip = row
        ? `thinking-${m} · U, S, X, SX · ${label} · ${fmtSameGroundN(row.n, row.n_total)} · pairing = both_finished (4-arm) · 2-sided case bootstrap (B=${bUsed}) H0: C_SX · C_U = C_S · C_X`
        : "";
      return `
        <td class="num sep"${tokTip ? ` title="${esc(tokTip)}"` : ""}>${row ? esc(fmtSignedPct(row.observed_SX_savings_pct, 1)) : "—"}</td>
        <td class="num"${tokTip ? ` title="${esc(tokTip)}"` : ""}>${row ? esc(fmtSignedPct(row.predicted_SX_savings_pct_if_multiplicative, 1)) : "—"}</td>
        <td class="num ${tSig ? "sig" : ""}"${tokTip ? ` title="${esc(tokTip)}"` : ""}><span class="p">${esc(fmtP(tp))}</span></td>
        <td class="num"${tokTip ? ` title="${esc(tokTip)}"` : ""}>${tSig ? "reject" : (tp == null ? "—" : "retain")}</td>`;
    }

    function rowCells(scope, m) {
      const rule = pairingFor(m);
      const tok = IX.indT.get([m, scope].join("|"));
      const acc = IX.indA.get([m, scope, rule].join("|"));
      const nVal = acc ? acc.n : (tok ? tok.n : null);
      const nTot = acc ? acc.n_total : (tok ? tok.n_total : nVal);
      const ap = acc ? fnum(acc.p_two_sided) : null;
      const aSig = ap != null && ap < 0.05;
      const nTip = nVal != null ? `thinking-${m} · U, S, X, SX · ${fmtSameGroundN(nVal, nTot)} · 4-arm paired` : "";
      const accTip = acc
        ? `thinking-${m} · U, S, X, SX · ${fmtSameGroundN(acc.n, acc.n_total)} · pairing = ${rule} (4-arm; U:${acc.correct_U}, S:${acc.correct_S}, X:${acc.correct_X}, SX:${acc.correct_SX}) · 2-sided case bootstrap (B=${acc.boot_draws_used}) H0: c_SX · c_U = c_S · c_X`
        : "";

      let html = `<td class="num sep"${nTip ? ` title="${esc(nTip)}"` : ""}>${nVal != null ? esc(String(nVal)) : "—"}</td>`;
      html += indepBlockCells(tok, m, "total_tokens");
      html += `
        <td class="num sep"${acc ? ` title="${esc(`thinking-${m} · SX: ${acc.correct_SX}/${acc.n} · ${fmtSameGroundN(acc.n, acc.n_total)} · pairing = ${rule}`)}"` : ""}>${acc ? esc(fmtPct(100 * acc.acc_SX, 1)) : "—"}</td>
        <td class="num"${accTip ? ` title="${esc(accTip)}"` : ""}>${acc && acc.predicted_acc_SX_if_multiplicative != null ? esc(fmtPct(100 * acc.predicted_acc_SX_if_multiplicative, 1)) : "—"}</td>
        <td class="num ${aSig ? "sig" : ""}"${accTip ? ` title="${esc(accTip)}"` : ""}><span class="p">${esc(fmtP(ap))}</span></td>
        <td class="num"${accTip ? ` title="${esc(accTip)}"` : ""}>${aSig ? "reject" : (ap == null ? "—" : "retain")}</td>`;

      if (state.showCompTests) {
        COMPS.forEach((c) => {
          const crow = IX.indCompT.get([m, scope, c.key].join("|"));
          html += indepBlockCells(crow, m, `${c.key} (${c.field})`);
        });
      }
      return html;
    }

    const modeHead = modes.map((m) => `<th class="sep" colspan="${perMode}">thinking-${esc(m)} · acc: ${esc(pairingFor(m))} · tok: both_finished</th>`).join("");
    const secHead = modes.map(() => {
      let h = `
        <th class="sep" rowspan="2">n</th>
        <th class="sep" colspan="4">Token save (Total) · H0: S×X = SX<br><span class="hyp">log T_SX + log T_U − log T_S − log T_X = 0</span></th>
        <th class="sep" colspan="4">Accuracy · H0: S×X = SX<br><span class="hyp">log c_SX + log c_U − log c_S − log c_X = 0</span></th>`;
      if (state.showCompTests) {
        COMPS.forEach((c) => {
          const meta = COMP_HYP_META[c.key];
          h += `<th class="sep" colspan="4">${esc(meta.short)} · H0: S×X = SX<br><span class="hyp">${esc(meta.hyp)} · multiplicative</span></th>`;
        });
      }
      return h;
    }).join("");
    const subHead = modes.map(() => {
      let h = `
        <th class="sep">SX save</th><th>Predicted</th><th>p two-sided</th><th>at 0.05</th>
        <th class="sep">SX acc</th><th>Predicted</th><th>p two-sided</th><th>at 0.05</th>`;
      if (state.showCompTests) {
        COMPS.forEach(() => {
          h += `<th class="sep">SX save</th><th>Predicted</th><th>p two-sided</th><th>at 0.05</th>`;
        });
      }
      return h;
    }).join("");

    const body = sets.map((scope) => {
      return `<tr><td class="l">${esc(scope)}</td>${modes.map((m) => rowCells(scope, m)).join("")}</tr>`;
    }).join("");

    return `${headHtml(esc(title), sub)}
      ${filtersHtml()}
      <div class="content"><div class="panel">
        <div class="ph"><h2>Independence of S and X</h2><span class="meta">Same 155 case_ids across U, S, X, SX · bootstrap B=${esc(packet.b_boot)} · SHA-256 seed ${esc(packet.seed)}</span></div>
        <div class="pb"><table class="mx">
          <thead>
            <tr><th class="l" rowspan="3">Set</th>${modeHead}</tr>
            <tr class="sub">${secHead}</tr>
            <tr class="sub2">${subHead}</tr>
          </thead>
          <tbody>${body}</tbody>
        </table></div>
        <div class="pf">Retain = p ≥ 0.05 (no evidence against multiplicative independence). Reject = p &lt; 0.05. Diagonal NA when arm component sums are 0 (thinking-off reasoning).</div>
      </div></div>`;
  }

  function renderSvx() {
    const modes = viewModes();
    const one = modes.length === 1;
    const isSum = state.tokenView === "summary";
    const isPre = state.thrBasis === "pre_payload";
    const title = `S vs X · ${one ? "thinking " + modes[0] : "side by side"}`;
    const sub = isSum
      ? `Only memory_kv and memory_vector (same thinking mode, 155 case_ids, and pairing rule). Accuracy H0: acc(S) = acc(X) (two-sided McNemar). Token-save of S relative to X on Total tokens and on Input, Reasoning, Sole output, and Consolidated output.`
      : `Only memory_kv and memory_vector (same thinking mode, 155 case_ids, and pairing rule). Token-save of S relative to X (${isPre ? "Pre-payload bills × Step-0 prompt" : "Total tokens"} for main block; exact component totals for component blocks): H1 savings &gt; 10% / 15% / 20% and @ p=0.05.`;
    const sets = ["memory_kv", "memory_vector"];
    const perMode = 8 + (state.showRawTok ? 2 * RAW_TOK_COLS.length : 0) + (state.showCompTests ? COMPS.length * 4 : 0);

    function cells(scope, m) {
      const rule = pairingFor(m);
      const acc = IX.sxAcc.get([m, scope, rule].join("|"));
      const tok = IX.sxTok.get([m, scope].join("|"));
      const raw = IX.raw.get([m, scope, rule].join("|"));
      const rawTok = IX.rawTok.get([m, scope, rule].join("|"));
      let html = "";
      const nVal = acc ? acc.n : (raw ? raw.n_S : null);
      const nTot = acc ? acc.n_total : (raw ? raw.n_total : nVal);
      const sPct = acc && acc.acc_A_pct != null ? acc.acc_A_pct : (raw ? raw.acc_S_pct : null);
      const xPct = acc && acc.acc_B_pct != null ? acc.acc_B_pct : (raw ? raw.acc_X_pct : null);
      const nTip = nVal != null ? `thinking-${m} · S vs X · ${fmtSameGroundN(nVal, nTot)} · pairing = ${rule}` : "";
      html += `<td class="num sep"${nTip ? ` title="${esc(nTip)}"` : ""}>${nVal != null ? esc(String(nVal)) : "—"}</td>`;
      html += `<td class="num"${acc ? ` title="${esc(`thinking-${m} · S: ${acc.correct_A}/${acc.n} · ${fmtSameGroundN(acc.n, nTot)} · pairing = ${rule}`)}"` : ""}>${sPct != null ? esc(fmtPct(sPct)) : "—"}</td>`;
      html += `<td class="num"${acc ? ` title="${esc(`thinking-${m} · X: ${acc.correct_B}/${acc.n} · ${fmtSameGroundN(acc.n, nTot)} · pairing = ${rule}`)}"` : ""}>${xPct != null ? esc(fmtPct(xPct)) : "—"}</td>`;

      const ap = acc ? fnum(acc.p_two_sided) : null;
      const aSig = ap != null && ap < 0.05;
      const accTip = acc
        ? `thinking-${m} · S vs X · ${fmtSameGroundN(acc.n, acc.n_total)} · pairing = ${rule} · 2-sided exact McNemar (S: ${acc.correct_A}/${acc.n}, X: ${acc.correct_B}/${acc.n}; discordant +${acc.discordant_A_correct_B_wrong}/-${acc.discordant_A_wrong_B_correct})`
        : "";
      html += `<td class="num sep${aSig ? " sig" : ""}"${accTip ? ` title="${esc(accTip)}"` : ""}><span class="p">${esc(fmtP(ap))}</span></td>`;

      const sxThrMap = state.thrBasis === "pre_payload" ? IX.sxPreThr : IX.sxThr;
      const thrLookup = (thr) => sxThrMap.get([m, scope, String(thr)].join("|"));
      html += renderTokenBlockCells(tok, thrLookup, true, nVal, rule);

      if (state.showRawTok) {
        html += renderRawTokenArmCells(rawTok, raw, "S", true, true);
        html += renderRawTokenArmCells(rawTok, raw, "X", true, true);
      }

      if (state.showCompTests) {
        COMPS.forEach((c) => {
          const cRow = IX.sxCompTok.get([m, scope, c.key].join("|"));
          const cThrLookup = (thr) => IX.sxCompThr.get([m, scope, c.key, String(thr)].join("|"));
          html += renderComponentBlockCells(cRow, cThrLookup, true, nVal, rule);
        });
      }

      return html;
    }

    const modeHead = modes.map((m) => `<th class="sep" colspan="${perMode}">thinking-${esc(m)} · acc & raw tok: ${esc(pairingFor(m))} · save tests: both_finished</th>`).join("");
    const tokHyp = isSum
      ? `Total (in + cons. out) · 1 − ΣT_S/ΣT_X`
      : (isPre ? `Pre-payload (bills×P0) &gt; 10/15/20%` : `1 − ΣT_S/ΣT_X · H1: &gt; 10/15/20%`);
    const secHead = modes.map((m) => {
      let h = `
        <th class="sep" colspan="3">Raw accuracy<br><span class="hyp">same case_ids (${esc(pairingFor(m))})</span></th>
        <th class="sep">Accuracy hypothesis<br><span class="hyp">H0: S = X (${esc(pairingFor(m))})</span></th>
        <th class="sep" colspan="4">Token-save · S vs X<br><span class="hyp">${tokHyp}</span></th>`;
      if (state.showRawTok) {
        h += `<th class="sep" colspan="${RAW_TOK_COLS.length}">Raw token use · S<br><span class="hyp">set sum · succeeded run</span></th>`;
        h += `<th class="sep" colspan="${RAW_TOK_COLS.length}">Raw token use · X<br><span class="hyp">set sum · succeeded run</span></th>`;
      }
      if (state.showCompTests) {
        COMPS.forEach((c) => {
          const meta = COMP_HYP_META[c.key];
          const subHyp = isSum ? `1 − ΣS/ΣX · ${meta.hyp}` : `${meta.hyp} &gt; 10/15/20% · @0.05`;
          h += `<th class="sep" colspan="4">${esc(meta.short)} save · S vs X<br><span class="hyp">${subHyp}</span></th>`;
        });
      }
      return h;
    }).join("");

    const tokSubs = isSum
      ? `<th class="sep">Save</th><th>Tok/case</th><th>@ p=0.05</th><th>p (&gt;0%)</th>`
      : `<th class="sep">10%</th><th>15%</th><th>20%</th><th>@ p=0.05</th>`;
    const subHead = modes.map(() => {
      let h = `<th class="sep">n</th><th>S</th><th>X</th><th class="sep">p</th>${tokSubs}`;
      if (state.showRawTok) {
        for (let aIdx = 0; aIdx < 2; aIdx++) {
          RAW_TOK_COLS.forEach(([_ck, clab, cdesc], k) => {
            h += `<th class="${k === 0 ? "sep" : ""}" title="${esc(cdesc)}">${esc(clab)}</th>`;
          });
        }
      }
      if (state.showCompTests) {
        COMPS.forEach(() => { h += tokSubs; });
      }
      return h;
    }).join("");

    const body = sets.map((scope) => `<tr><td class="l">${esc(scope)}</td>${modes.map((m) => cells(scope, m)).join("")}</tr>`).join("");

    return `${headHtml(esc(title), sub)}
      ${filtersHtml()}
      <div class="content"><div class="panel">
        <div class="ph"><h2>S vs X</h2><span class="meta">arm_A = S, arm_B = X · same 155 case_ids &amp; thinking mode</span></div>
        <div class="pb"><table class="mx">
          <thead>
            <tr><th class="l" rowspan="3">Set</th>${modeHead}</tr>
            <tr class="sub">${secHead}</tr>
            <tr class="sub2">${subHead}</tr>
          </thead>
          <tbody>${body}</tbody>
        </table></div>
        <div class="pf">Positive token saving means S used fewer tokens than X on both-finished same case_ids. Diagonal NA where control X sum is 0 (thinking-off reasoning). Green: p &lt; 0.05.</div>
      </div></div>`;
  }

  function renderOverview() {
    const modes = viewModes();
    const sets = CATS.length;
    const xsets = packet.x_full_sets.join(", ");
    const totalCases = CATS.reduce((sum, scope) => {
      const r = IX.raw.get(["on", scope, "all_ids"].join("|"));
      return sum + (r && r.n_U ? r.n_U : 0);
    }, 0);
    return `${headHtml("Tool compression", "14 scoring sets · editors S, X, SX vs control U · succeeded-run raw I/O &amp; reasoning token split")}
      ${filtersHtml()}
      <div class="content"><div class="panel">
        <div class="ph"><h2>Overview</h2><span class="meta">Same-ground paired comparisons · prerequisites &amp; failed-try sessions excluded</span></div>
        <div class="pb"><div class="ovgrid">
          <div class="card"><div class="k">Scoring sets</div><div class="v">${sets}</div><div class="s">${totalCases.toLocaleString("en-US")} scoring cases per mode · catalog order</div></div>
          <div class="card"><div class="k">Arms</div><div class="v">U · S · X · SX</div><div class="s">Control comparisons pair identical case_ids vs U</div></div>
          <div class="card"><div class="k">Token split</div><div class="v" style="font-size:15px">In · Reas · Sole · Cons · Total</div><div class="s">Existing save uses Total = Input + Cons. output</div></div>
          <div class="card"><div class="k">X at 100%</div><div class="v" style="font-size:15px">${esc(xsets)}</div><div class="s">Elsewhere X / SX cells are NA</div></div>
          <div class="card"><div class="k">Thinking</div><div class="v" style="font-size:15px">${esc(modes.map((m) => "thinking-" + m).join(" · "))}</div><div class="s">On, off, or side by side</div></div>
        </div>
        <div class="methods" style="padding-top:0">
          <p>Open <b>Results</b> for the 14-set control table: existing <b>Token-save</b> figures evaluate <b>Total = Input + Consolidated output</b> (<code>prompt_tokens + output_tokens</code>; in <b>Thresholds</b> view, default <b>Pre-payload</b> uses <code>bills × Turn-0 Step-0 prompt_tokens</code>, an input-side quantity). Collapsible <b>Raw token use</b> and <b>Component tests</b> columns separate <b>Input</b>, <b>Reasoning</b>, <b>Sole output</b> (<code>output − reasoning</code>), and <b>Consolidated output</b> (<code>output + reasoning</code>) with hypothesis tests on each.</p>
        </div>
        </div>
      </div></div>`;
  }

  function fmtMethodsP(v) {
    const s = fmtP(v);
    return s.startsWith("<") ? "p " + s : "p = " + s;
  }

  function renderMethods() {
    const lcOn = IX.tok.get("on|multi_turn_long_context|S vs U");
    const lcOff = IX.tok.get("off|multi_turn_long_context|S vs U");
    const dOn = IX.lcBase.get("on|multi_turn_long_context|S vs U");
    const dOff = IX.lcBase.get("off|multi_turn_long_context|S vs U");

    const lcOnTxt = lcOn
      ? `${fmtSignedTok(lcOn.saved_tok_per_case)} tok/case (${fmtSignedPct(lcOn.savings_point_pct, 1)}, ${fmtMethodsP(lcOn.p_perm_one_sided_saving_gt_0)})`
      : "—";
    const lcOffTxt = lcOff
      ? `${fmtSignedTok(lcOff.saved_tok_per_case)} tok/case (${fmtSignedPct(lcOff.savings_point_pct, 1)}, ${fmtMethodsP(lcOff.p_perm_one_sided_saving_gt_0)})`
      : "—";
    const ratioOn = dOn ? dOn.abs_saved_ratio_lc_over_base.toFixed(2) + "×" : "—";
    const ratioOff = dOff ? dOff.abs_saved_ratio_lc_over_base.toFixed(2) + "×" : "—";
    const inflOn = dOn ? dOn.payload_inflation_ratio_U.toFixed(2) + "×" : "—";
    const inflOff = dOff ? dOff.payload_inflation_ratio_U.toFixed(2) + "×" : "—";

    return `${headHtml("Data &amp; methods", "Same-ground pairing rule, succeeded-run token component definitions, estimators, and hypothesis tests")}
      ${filtersHtml()}
      <div class="content"><div class="panel"><div class="pb"><div class="methods">
        <section><h2>Token definitions (Input, Reasoning, Sole output, Consolidated output, Total, Pre-payload)</h2>
          <ul>
            <li><b>Existing Token-save basis:</b> uses <b>both</b> input and output summed — exact succeeded-run <b>Total tokens</b> = <code>prompt_tokens + output_tokens</code> (= Input + Consolidated output). Reasoning tokens are already billed inside provider <code>output_tokens</code> and are never added twice.</li>
            <li><b>Four separated raw components (succeeded run only):</b> (1) <b>Input</b> = <code>prompt_tokens</code>; (2) <b>Reasoning</b> = <code>reasoning_tokens</code> from succeeded-session bills; (3) <b>Sole output</b> = <code>output_tokens − reasoning_tokens</code> (output excluding reasoning); (4) <b>Consolidated output</b> = provider <code>output_tokens</code> (sole output + reasoning). Raw token tables show exact set sums on the paired scoring cases (following the active pairing toggle; with 0 unfinished slots, <i>all_ids</i> and <i>both_finished</i> select identical case_ids).</li>
            <li><b>Thinking-off reasoning null resolution:</b> every thinking-off request enforces <code>"thinking": {"type": "disabled"}</code> (verified by request SHA-256). DeepSeek omits <code>completion_tokens_details.reasoning_tokens</code> on 99.72% of succeeded-session scoring bills and reports explicit <code>0</code> on 0.28% (with 0 positive values across all 56,755 thinking-off bills and exact 0-token output difference across 33/33 identical-output sibling request pairs). Thus thinking-off reasoning is verified <code>0</code> and sole output equals consolidated output; because control reasoning sum is <code>0</code>, thinking-off reasoning saving ratios (<code>1 − 0/0</code>) are undefined and shown as diagonal <b>NA</b>.</li>
            <li><b>Pre-payload threshold basis:</b> in <b>Thresholds</b> view on the main Token-save block, default <b>Pre-payload</b> evaluates <code>bills × Turn-0 Step-0 prompt_tokens</code> — an <b>input-side</b> quantity prior to post-Step-0 tool-return payloads — with a 1-click toggle to unadjusted <b>Total tokens</b>.</li>
          </ul>
        </section>
        <section><h2>Same-ground &amp; succeeded-run rules (enforced on every comparison)</h2>
          <ul>
            <li>Every displayed p-value and delta compares arms under the <b>same thinking mode</b>, on the <b>exact same scoring case_ids</b>, using a <b>single pairing rule</b>. Hover any cell to inspect thinking mode, paired <i>n</i>, sums, and pairing rule.</li>
            <li><b>Succeeded-run tokens only:</b> failed or interrupted trials are evaluation procedure, not study results. Every scored slot counts exact provider tokens strictly from the succeeded session matching the scored BFCL trajectory (zero USD weighting, zero cache-hit discounting).</li>
            <li><b>Prerequisites excluded:</b> non-scoring prerequisite chain steps (<code>*_prereq_*</code>) are excluded from all 14 sets (3,127 scoring cases per mode; 0 unfinished scoring slots across all 4 arms in both modes).</li>
          </ul>
        </section>
        <section><h2>Comparisons &amp; NA masking</h2>
          <p>Main table rows are the 14 scoring sets. Columns compare each editor with control <b>U</b> only (<b>X</b> and <b>SX</b> collapsed by default; <b>Raw tokens</b> and <b>Component tests</b> collapsible via header controls). Because <b>X</b> is applied on 100% of cases only on <code>memory_kv</code> and <code>memory_vector</code>, X and SX cells are masked diagonal NA on the other 12 sets, and <b>Independence</b> / <b>S vs X</b> cover those two sets only.</p>
        </section>
        <section><h2>Accuracy</h2>
          <ul>
            <li>H0: accuracy of the editor equals accuracy of U (or S equals X in <b>S vs X</b>), tested by two-sided exact paired McNemar on discordant pairs (unadjusted per-set α = 0.05).</li>
            <li>Default <b>Auto</b> pairing: <i>all_ids</i> on thinking-on and <i>both_finished</i> on thinking-off (identical 3,127 scoring case_ids per mode).</li>
          </ul>
        </section>
        <section><h2>Token saving &amp; component hypothesis tests (Summary vs Thresholds)</h2>
          <ul>
            <li>Cohort estimand on Total or on any component <i>C</i>: <code>Save = 1 − ΣC_A / ΣC_B</code> on <b>both_finished</b> paired case_ids. If <code>ΣC_B == 0</code>, the ratio is undefined and masked <b>NA</b>.</li>
            <li><b>Summary view (default — Save | Tok/case | @ p=0.05 | p (&gt;0%)):</b> reports cohort point saving %, mean tokens saved per paired case <code>(ΣC_B − ΣC_A) / n</code>, one-sided 95% lower case-bootstrap bound (<code>@ p=0.05</code>, 5th percentile), and one-sided paired within-case sign-flip permutation p-value for <code>H1: Save &gt; 0%</code> (exact 2<sup>n</sup> flips for n ≤ 16; Monte Carlo B = ${esc(packet.b_perm)} for n &gt; 16).</li>
            <li><b>Thresholds view (10% | 15% | 20% | @ p=0.05) &amp; Long-context dilution:</b> on <code>multi_turn_long_context</code>, S compresses Turn-0 Step-0 tool schemas identically to <code>multi_turn_base</code> and saves <b>${esc(lcOnTxt)}</b> in thinking-on and <b>${esc(lcOffTxt)}</b> in thinking-off (<b>${esc(ratioOn)}</b> and <b>${esc(ratioOff)}</b> matched <code>multi_turn_base</code> absolute savings), yet large post-Step-0 tool-return payloads inflate control totals by ${esc(inflOn)} (on) and ${esc(inflOff)} (off). Main Token-save <b>Thresholds</b> therefore defaults to <b>Pre-payload</b> (with toggle to <b>Total tokens</b>), while component <b>Thresholds</b> evaluate 10% / 15% / 20% directly on each component's exact cohort sums.</li>
            <li><b>Interpretation notes:</b> on <code>memory_rec_sum</code>, all 155 finished cases are retained under same-ground pairing (total tokens reflect upstream recursive-summary state carryover and multi-step loop tails alongside schema edits). Resampling uses collision-free length-prefixed SHA-256 PRNG streams (B = ${esc(packet.b_boot)}, seed = ${esc(packet.seed)}).</li>
          </ul>
        </section>
        <section><h2>Independence (memory_kv, memory_vector)</h2>
          <ul>
            <li>Tokens (Total &amp; each component <i>C</i>): H0 <code>C_SX · C_U = C_S · C_X</code> (<code>log C_SX + log C_U − log C_S − log C_X = 0</code>, multiplicative on cohort totals; NA when arm sums are 0).</li>
            <li>Accuracy: H0 <code>correct_SX · correct_U = correct_S · correct_X</code> (multiplicative on correct counts, evaluated via exact integer cross-products).</li>
            <li>Two-sided paired 4-arm case-level bootstrap (B = ${esc(packet.b_boot)}, SHA-256 seed = ${esc(packet.seed)}); decision gate p = 0.05 (MC standard error ~0.0032 near p = 0.05).</li>
          </ul>
        </section>
        <section><h2>Arms</h2>
          <p><b>U</b> unmodified tools. <b>S</b> edits one tool at a time. <b>X</b> appends at most one contrast cue. <b>SX</b> is S, then that cue.</p>
        </section>
      </div></div></div></div>`;
  }

  function render() {
    document.querySelectorAll(".nav").forEach((b) => {
      const on = b.dataset.view === state.view;
      b.classList.toggle("on", on);
      if (on) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    let html;
    if (state.view === "overview") html = renderOverview();
    else if (state.view === "results") html = renderResults();
    else if (state.view === "indep") html = renderIndep();
    else if (state.view === "svx") html = renderSvx();
    else html = renderMethods();
    main.innerHTML = html;
  }

  document.querySelector(".rail").addEventListener("click", (e) => {
    const nav = e.target.closest("[data-view]");
    if (!nav) return;
    state.view = nav.dataset.view;
    render();
  });

  main.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-act]");
    if (!btn) return;
    const act = btn.dataset.act;
    if (act === "mode") state.mode = btn.dataset.value;
    else if (act === "pair") state.pairingMode = btn.dataset.value;
    else if (act === "tokview") state.tokenView = btn.dataset.value;
    else if (act === "thrbasis") state.thrBasis = btn.dataset.value;
    else if (act === "togRawTok") state.showRawTok = !state.showRawTok;
    else if (act === "togComp") state.showCompTests = !state.showCompTests;
    else if (act === "expX") state.expandX = !state.expandX;
    else if (act === "expSX") state.expandSX = !state.expandSX;
    render();
  });

  render();
})();

</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Build the token-split previous-style reporting dashboard.")
    ap.add_argument("--raw-csv", type=Path, default=RAW_CSV, help="Path to per_case_accuracy_tokens.csv.")
    ap.add_argument("--step0-csv", type=Path, default=STEP0_CSV, help="Path to per_case_step0_pre_payload_tokens.csv.")
    ap.add_argument("--comp-csv", type=Path, default=COMP_CSV, help="Path to per_case_token_components.csv.")
    ap.add_argument("--out-html", type=Path, default=OUT_HTML, help="Output HTML path.")
    args = ap.parse_args()

    actual_sha = sha256_file(args.raw_csv)
    if actual_sha != EXPECTED_RAW_SHA256:
        raise SystemExit(
            f"Raw CSV SHA-256 mismatch!\n  expected: {EXPECTED_RAW_SHA256}\n  actual:   {actual_sha}"
        )
    if not args.step0_csv.is_file():
        raise SystemExit(f"Missing required Step-0 pre-payload CSV: {args.step0_csv}")
    s0_sha = sha256_file(args.step0_csv)
    if s0_sha != EXPECTED_STEP0_SHA256:
        raise SystemExit(
            f"Step-0 CSV SHA-256 mismatch!\n  expected: {EXPECTED_STEP0_SHA256}\n  actual:   {s0_sha}"
        )
    if not args.comp_csv.is_file():
        raise SystemExit(f"Missing required companion token components CSV: {args.comp_csv}")
    comp_sha = sha256_file(args.comp_csv)

    df = pd.read_csv(args.raw_csv)
    df_s0 = pd.read_csv(args.step0_csv)
    df_c = pd.read_csv(args.comp_csv)
    packet = build_packet(df, df_s0, df_c, comp_sha)
    packet_json = json.dumps(packet, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    packet_json = packet_json.replace("</", "<\\/")

    html = HTML_TEMPLATE.replace("__PACKET_JSON__", packet_json)
    args.out_html.parent.mkdir(parents=True, exist_ok=True)
    args.out_html.write_text(html, encoding="utf-8")
    out_sha = sha256_file(args.out_html)
    print(f"Wrote {args.out_html} ({args.out_html.stat().st_size:,} bytes, unique_prng_seeds={len(_USED_SEEDS)})")
    print(f"SHA-256: {out_sha}")


if __name__ == "__main__":
    main()
