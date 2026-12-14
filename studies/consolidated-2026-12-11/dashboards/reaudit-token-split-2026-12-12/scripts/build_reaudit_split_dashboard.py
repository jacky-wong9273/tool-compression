#!/usr/bin/env python3
"""Generate the revised perspectives static HTML reporting dashboard (Token save, Accuracy & Independence).

Sources of truth (read-only):
  - studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv
      Expected SHA-256: 90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f
  - studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv
      Expected SHA-256: 0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6
  - studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv
      Expected SHA-256: ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db

Output:
  - studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html
  - mirrored byte-for-byte at reporting/dashboard.html

Enforces:
  - official_settlement = false everywhere (never claims official or READY).
  - Succeeded-run token accounting only (failed/interrupted sessions excluded; no USD/cache adjustment).
  - Exact preservation of all audited accuracy, total-token, component-token, and independence
    packet records and PRNG streams (SEED = 20261204, B = 10,000), plus two-sided paired within-case
    sign-flip p-values on each output component (Reasoning, Out excl. reasoning, Consolidated output).
  - Navigation: Results (Token save, Accuracy, Independence) and Reference (Data & methods); Overview
    and S vs X remain omitted from navigation and views while retaining underlying packet records.
  - Independence page examines four-arm multiplicative independence H0: (M_SX / M_U) = (M_S / M_U) *
    (M_X / M_U) (equivalently M_SX * M_U = M_S * M_X), two-sided at decision level p = 0.05, with a
    mutually exclusive view toggle showing either Token use (formatted like Token save: Input and
    grouped Output without a displayed Total-token test block) or Accuracy (formatted like Accuracy),
    one at a time (never side by side).
  - X and SX columns always shown (never collapsed by default; diagonal NA outside memory_kv and
    memory_vector, and on zero-control/zero-arm thinking-off reasoning tests).
  - Every major section heading (page headings and main table column-group headings) includes a small
    information icon tooltip stating what the section shows and, for hypothesis tests, H0, H1, tail,
    and the 0.05 decision level, alongside the top-right minimize and circle-plus expand controls.
  - Each set-label cell displays the set's scoring-case count (e.g., `live_parallel (n = 2)`), and
    sets with n < 30 (`live_parallel`, `live_relevance`, `live_parallel_multiple`) render in a
    readable grayed-out row style across Token save, Accuracy, and Independence dashboards.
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
            "perm_two_sided_exceed_count": None,
            "p_perm_two_sided": None,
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
    obs_abs_diff = abs(sum_b - sum_a)
    perm_two_sided_ge = int(np.sum(np.abs(new_b_int[valid_perm] - new_a_int[valid_perm]) >= obs_abs_diff))
    perm_used = int(valid_perm.sum())
    if n <= EXACT_MAX_N:
        perm_total = perm_used
        p_perm = float(perm_ge / perm_total) if perm_total > 0 else None
        p_perm_two_sided = float(perm_two_sided_ge / perm_total) if perm_total > 0 else None
    else:
        perm_total = perm_used
        p_perm = float((1 + perm_ge) / (perm_total + 1)) if perm_total > 0 else None
        p_perm_two_sided = float((1 + perm_two_sided_ge) / (perm_total + 1)) if perm_total > 0 else None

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
        "perm_two_sided_exceed_count": perm_two_sided_ge,
        "p_perm_two_sided": p_perm_two_sided,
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
    out_two_sided_ctrl_rows = []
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
                    if comp_key != "input":
                        out_two_sided_ctrl_rows.append({
                            "thinking_mode": mode,
                            "scope": scope,
                            "component": comp_key,
                            "token_field": col_prefix,
                            "seed_component": crec.get("seed_component"),
                            "arm_A": a,
                            "arm_B": b,
                            "pair": f"{a} vs {b}",
                            "pairing_rule": "both_finished",
                            "same_case_ids": True,
                            "x_applicable": crec["x_applicable"],
                            "component_defined": crec["ratio_defined"],
                            "zero_control_sum": crec["zero_control_sum"],
                            "undefined_reason": crec["undefined_reason"],
                            "official_settlement": False,
                            "n_total": crec["n_total"],
                            "n": crec["n"],
                            "sum_A": crec["sum_A"],
                            "sum_B": crec["sum_B"],
                            "diff_tokens_A_minus_B": crec["sum_A"] - crec["sum_B"],
                            "abs_diff_tokens": abs(crec["sum_B"] - crec["sum_A"]),
                            "tok_per_case_A": crec["tok_per_case_A"],
                            "tok_per_case_B": crec["tok_per_case_B"],
                            "hypothesis_h0": "token use is the same",
                            "hypothesis_h1": "token use is not the same",
                            "tail": "two-tailed",
                            "decision_level": 0.05,
                            "perm_kind": crec["perm_kind"],
                            "perm_draws": crec["perm_draws"],
                            "perm_two_sided_exceed_count": crec["perm_two_sided_exceed_count"],
                            "p_perm_two_sided": crec["p_perm_two_sided"],
                        })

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
        "snapshot": "Token-save & accuracy dashboard perspectives with one-sided input save & two-sided output sign-flip tests · 13 Dec 2026",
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
            "accuracy_vs_control": "H0: no difference in accuracy; H1: difference in accuracy (two-tailed exact paired McNemar on same case_ids, decision level p = 0.05)",
            "input_token_save_vs_control": "H0: no token save; H1: token save (one-tailed on exact input_tokens, decision level p = 0.05: 0% paired within-case sign-flip test, 10%/15%/20% paired case-bootstrap threshold tests, and one-sided 95% lower bootstrap bound @ p=0.05)",
            "output_token_use_vs_control": "H0: token use is the same; H1: token use is not the same (two-tailed paired within-case sign-flip test of no difference on Reasoning, Out excl. reasoning, and Consolidated output, decision level p = 0.05; NA when control sum is 0)",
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
            "output_component_two_sided_vs_control": {"source": "raw-data/per_case_token_components.csv", "records": out_two_sided_ctrl_rows},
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
  --small-n-bg:#eeede9; --small-n-out-bg:#eaecf0; --small-n-bnd-bg:#eae8e2;
  --small-n-ink:#69665f; --small-n-muted:#706c65;
  --small-n-sig:#55695a; --small-n-sig-bg:#e4e7e4;
  --small-n-na:#e4e2dc; --small-n-na-line:#8a867e;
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
.head h1{font-size:19px;font-weight:600;margin:0;line-height:1.25;display:inline-flex;align-items:center;gap:6px}
.head .sub{font-size:12.5px;color:var(--muted);margin-top:3px;line-height:1.35}
.info-btn{display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;border-radius:50%;color:var(--muted);background:transparent;vertical-align:middle;flex:0 0 auto;transition:color .12s,background .12s}
.info-btn:hover,.info-btn:focus-visible{color:var(--accent);background:var(--accent-soft)}
.sec-t{display:inline-flex;align-items:center;justify-content:center;gap:4px}
.tip-pop{position:fixed;z-index:100;max-width:360px;padding:8px 11px;border-radius:6px;background:var(--rail);color:var(--rail-ink);border:1px solid var(--rail-line);box-shadow:0 6px 18px rgba(0,0,0,.22);font-family:var(--sans);font-size:11.5px;font-weight:400;line-height:1.42;text-align:left;pointer-events:none;white-space:normal}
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
table.mx thead tr.sub3 th{font-weight:500;font-size:10.5px;color:var(--muted)}
table.mx th.l,table.mx td.l{position:sticky;left:0;z-index:2;text-align:left;background:var(--surface);min-width:230px;max-width:280px;white-space:nowrap}
table.mx thead th.l{z-index:4;background:var(--surface-2)}
table.mx thead th.mode-th{text-align:left;padding:6px 12px}
table.mx thead th.mode-th .mode-lbl{position:sticky;left:242px;display:inline-block}
table.mx th.sep,table.mx td.sep{border-left:2px solid var(--line-strong)}
table.mx thead tr.sub th.sec-th{position:relative;padding:6px 26px 6px 10px;font-weight:600;color:var(--ink-2)}
table.mx thead tr.sub th.sec-th .sec-lbl{display:block}
.sec-min{position:absolute;top:4px;right:4px;width:18px;height:18px;border-radius:3px;display:inline-flex;align-items:center;justify-content:center;color:var(--muted);background:transparent;border:1px solid transparent;transition:background .12s,color .12s,border-color .12s}
.sec-min:hover{background:var(--line);color:var(--ink);border-color:var(--line-2)}
table.mx thead tr.sub th.sec-collapsed,table.mx th.sec-collapsed,table.mx td.col-collapsed{width:28px;min-width:28px;max-width:28px;padding:0 2px;text-align:center;background:var(--surface-2)}
.sec-exp{width:22px;height:22px;border-radius:4px;display:inline-flex;align-items:center;justify-content:center;color:var(--accent);background:transparent;transition:background .12s,color .12s}
.sec-exp:hover{background:var(--accent-soft);color:var(--ink)}
table.mx thead th.in-grp-th{background:var(--surface-2);color:var(--ink-2);font-weight:600;font-size:10.5px;letter-spacing:.01em;padding:4px 8px}
table.mx thead th.out-grp-th{background:#eaeff4;color:var(--accent);border-left:1.5px solid #b5c3d1;font-weight:600;font-size:10.5px;letter-spacing:.02em;padding:4px 8px}
table.mx thead th.out-sub-th{background:#f2f5f8;color:var(--ink-2)}
table.mx thead th.out-first,table.mx td.out-first{border-left:1.5px solid #b5c3d1}
table.mx td.out-cell{background:#fafbfd}
table.mx thead th.bnd-th{background:#f3f1eb;border-left:1px dashed var(--line-strong);color:var(--ink-2)}
table.mx td.bnd{background:#faf9f5;border-left:1px dashed var(--line-2);color:var(--ink-2)}
table.mx td.num,.num{font-family:var(--mono);font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
table.mx td.na{
  background:
    linear-gradient(to top right, transparent calc(50% - 0.8px), var(--na-line) 50%, transparent calc(50% + 0.8px)),
    var(--na);
  color:transparent; text-align:center; min-width:44px;
}
table.mx td.sig{background:var(--sig-bg)}
table.mx td.sig .p{color:var(--sig);font-weight:600}
.set-n{color:var(--muted);font-size:11px;font-variant-numeric:tabular-nums;font-weight:400}
table.mx tbody tr.small-n td,table.mx tbody tr.small-n td.l{background:var(--small-n-bg);color:var(--small-n-ink)}
table.mx tbody tr.small-n td.l .set-n{color:var(--small-n-muted)}
table.mx tbody tr.small-n td.out-cell{background:var(--small-n-out-bg);color:var(--small-n-ink)}
table.mx tbody tr.small-n td.bnd{background:var(--small-n-bnd-bg);color:var(--small-n-ink)}
table.mx tbody tr.small-n td.sig{background:var(--small-n-sig-bg)}
table.mx tbody tr.small-n td.sig .p{color:var(--small-n-sig);font-weight:600}
table.mx tbody tr.small-n td.col-collapsed{background:#eae9e5}
table.mx tbody tr.small-n td.na{
  background:
    linear-gradient(to top right, transparent calc(50% - 0.8px), var(--small-n-na-line) 50%, transparent calc(50% + 0.8px)),
    var(--small-n-na);
  color:transparent;
}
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
      <div class="grp">Results</div>
      <button class="nav on" type="button" data-view="tokens"><span class="lbl">Token save</span></button>
      <button class="nav" type="button" data-view="accuracy"><span class="lbl">Accuracy</span></button>
      <button class="nav" type="button" data-view="indep"><span class="lbl">Independence</span></button>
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
<div class="tip-pop" id="tip-pop" role="tooltip" hidden></div>
<script type="application/json" id="packet">__PACKET_JSON__</script>
<script>

(function () {
  const packet = JSON.parse(document.getElementById("packet").textContent);
  const CATS = packet.cats;
  const XFULL = new Set(packet.x_full_sets);
  const THRS = packet.thresholds; // 0.10, 0.15, 0.20
  const COMPS = packet.components; // input, reasoning, sole_output, consolidated_output
  const DS = packet.datasets;

  const ARMS_ALL = ["U", "S", "X", "SX"];
  const EDITORS_ALL = ["S", "X", "SX"];
  const SMALL_N_THRESHOLD = 30;

  const RAW_TOK_COLS = [
    ["input", "Input", "Input tokens = prompt_tokens", false, false],
    ["reasoning", "Reasoning", "Reasoning tokens = reasoning_tokens from succeeded-session bills (billed inside output_tokens)", true, true],
    ["sole_output", "Out (excl. reas.)", "Output excluding reasoning (sole output) = output_tokens − reasoning_tokens", true, false],
    ["consolidated_output", "Cons. out", "Consolidated output = provider output_tokens (sole output + reasoning)", true, false],
  ];

  const OUTPUT_TEST_COLS = [
    ["reasoning", "Reasoning", "Two-tailed paired within-case sign-flip p-value on Reasoning tokens (H0: token use is the same; H1: token use is not the same; decision level p = 0.05)", true],
    ["sole_output", "Out (excl. reas.)", "Two-tailed paired within-case sign-flip p-value on Output excluding reasoning (H0: token use is the same; H1: token use is not the same; decision level p = 0.05)", false],
    ["consolidated_output", "Cons. out", "Two-tailed paired within-case sign-flip p-value on Consolidated output (H0: token use is the same; H1: token use is not the same; decision level p = 0.05)", false],
  ];

  const INPUT_SAVE_LEAF_COLS = [
    ["0%", "One-tailed paired within-case sign-flip permutation p-value on exact Input tokens (H0: no token save; H1: token save > 0%; decision level p = 0.05)", false],
    ["10%", "One-tailed paired case-bootstrap p-value on exact Input tokens (H0: token save ≤ 10%; H1: token save > 10%; decision level p = 0.05)", false],
    ["15%", "One-tailed paired case-bootstrap p-value on exact Input tokens (H0: token save ≤ 15%; H1: token save > 15%; decision level p = 0.05)", false],
    ["20%", "One-tailed paired case-bootstrap p-value on exact Input tokens (H0: token save ≤ 20%; H1: token save > 20%; decision level p = 0.05)", false],
    ["@ p=0.05", "One-tailed 95% lower case-bootstrap saving bound on exact Input tokens (5th percentile, where one-tailed bootstrap p = 0.05)", true],
  ];

  const ARM_DESC = {
    U: "control arm U (unmodified tools)",
    S: "arm S (single-tool description compression)",
    X: "arm X (contrast cue; numeric on memory_kv and memory_vector, masked NA elsewhere)",
    SX: "arm SX (S compression followed by contrast cue X; numeric on memory_kv and memory_vector, masked NA elsewhere)",
  };

  const state = {
    view: "tokens", // tokens | accuracy | indep | methods
    mode: "on", // on | off | side
    pairingMode: "auto", // auto | all_ids | both_finished
    indepMetric: "tokens", // tokens | accuracy (shown one at a time, never side by side)
    collapsed: new Set(),
  };

  const main = document.getElementById("main");
  const tipPop = document.getElementById("tip-pop");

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
    const outTwoSided = new Map();
    if (DS.output_component_two_sided_vs_control) {
      DS.output_component_two_sided_vs_control.records.forEach((r) => {
        outTwoSided.set([r.thinking_mode, r.scope, r.pair, r.component].join("|"), r);
      });
    }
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
      raw, rawTok, acc, tok, thr, preThr, compTok, compThr, outTwoSided,
      indT, indCompT, indA, sxAcc, sxTok, sxThr, sxPreThr, sxCompTok, sxCompThr, lcBase,
    };
  }

  const IX = indexBy();

  function setScoringN(scope) {
    const rawOn = IX.raw.get(["on", scope, "both_finished"].join("|"))
      || IX.raw.get(["on", scope, "all_ids"].join("|"))
      || IX.raw.get(["off", scope, "both_finished"].join("|"));
    if (!rawOn) return null;
    return rawOn.n_total != null ? rawOn.n_total : rawOn.n_U;
  }

  function renderSetRow(scope, cellsHtml) {
    const nVal = setScoringN(scope);
    const isSmallN = nVal != null && nVal < SMALL_N_THRESHOLD;
    const rowCls = isSmallN ? ' class="small-n"' : "";
    const rowData = ` data-set="${esc(scope)}"${nVal != null ? ` data-n="${esc(String(nVal))}"` : ""}${isSmallN ? ' data-small-n="true"' : ""}`;
    const setLabelHtml = nVal != null
      ? `${esc(scope)} <span class="set-n">(n = ${esc(String(nVal))})</span>`
      : esc(scope);
    const setTip = nVal != null
      ? `${scope} · n = ${nVal} scoring cases${isSmallN ? " (n < 30, grayed out)" : ""}`
      : scope;
    return `<tr${rowCls}${rowData}><td class="l" title="${esc(setTip)}">${setLabelHtml}</td>${cellsHtml}</tr>`;
  }

  function isCollapsed(secKey) {
    return state.collapsed.has(secKey);
  }

  function infoIconHtml(tip, plainLabel) {
    return `<button type="button" class="info-btn" data-tip="${esc(tip)}" title="${esc(tip)}" aria-label="${esc("Section info — " + plainLabel + ": " + tip)}">` +
      `<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><circle cx="8" cy="8" r="6.3" fill="none" stroke="currentColor" stroke-width="1.35"/><circle cx="8" cy="4.9" r="0.85" fill="currentColor"/><path d="M8 7.3v4.2" stroke="currentColor" stroke-width="1.45" stroke-linecap="round"/></svg>` +
      `</button>`;
  }

  function secHeadCell(secKey, titleText, subText, plainLabel, infoTip, expandedCols, collapsedRowspan, sepFirst) {
    const sepCls = sepFirst ? "sep " : "";
    if (isCollapsed(secKey)) {
      const colTip = `${plainLabel} (collapsed) — ${infoTip}`;
      return `<th class="${sepCls}sec-collapsed" colspan="1" rowspan="${collapsedRowspan}" data-sec-id="${esc(secKey)}" data-info-tip="${esc(infoTip)}" title="${esc(colTip)}">` +
        `<button type="button" class="sec-exp" data-act="toggleSec" data-sec="${esc(secKey)}" title="Expand ${esc(plainLabel)}" aria-label="Expand ${esc(plainLabel)}" aria-expanded="false">` +
        `<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M8 5.2v5.6M5.2 8h5.6" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>` +
        `</button></th>`;
    }
    return `<th class="${sepCls}sec-th" colspan="${expandedCols}" data-sec-id="${esc(secKey)}" data-info-tip="${esc(infoTip)}">` +
      `<span class="sec-lbl"><span class="sec-t"><span>${esc(titleText)}</span>${infoIconHtml(infoTip, plainLabel)}</span>` +
      (subText ? `<span class="hyp">${esc(subText).replace(/\\n/g, "<br>")}</span>` : "") +
      `</span>` +
      `<button type="button" class="sec-min" data-act="toggleSec" data-sec="${esc(secKey)}" title="Minimize ${esc(plainLabel)}" aria-label="Minimize ${esc(plainLabel)}" aria-expanded="true">` +
      `<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><path d="M3.5 8h9" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>` +
      `</button></th>`;
  }

  function collapsedBodyCell(plainLabel, sepFirst) {
    return `<td class="${sepFirst ? "sep " : ""}col-collapsed" title="${esc(plainLabel)} (collapsed)"></td>`;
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

  function naCell(raw, sep, customTip, extraCls) {
    const cls = "na" + (sep ? " sep" : "") + (extraCls ? " " + extraCls : "");
    const tip = customTip || naTooltip(raw);
    return `<td class="${cls}" title="${esc(tip)}"> </td>`;
  }

  function zeroControlTip(compRow) {
    if (!compRow) return "NA — control component sum is 0 (component test undefined)";
    const nStr = fmtSameGroundN(compRow.n, compRow.n_total);
    return `NA — thinking-${compRow.thinking_mode} · ${compRow.pair} · ${compRow.component} · ${nStr} · pairing = both_finished · control ${compRow.arm_B} sum = 0 (${compRow.arm_A} sum = ${compRow.sum_A}; undefined when control sum is 0)`;
  }

  function tokenSummaryTip(tokRow, extraNote) {
    if (!tokRow) return "";
    const m = tokRow.thinking_mode;
    const a = tokRow.arm_A;
    const b = tokRow.arm_B;
    const nStr = fmtSameGroundN(tokRow.n, tokRow.n_total);
    const compLbl = tokRow.component ? ` · component = ${tokRow.component} (${tokRow.token_field})` : ` · basis = Total tokens (input + consolidated output)`;
    const bScale = `${b} = ${fmtUnsignedTok(tokRow.tok_per_case_B)} tok/case` +
      (tokRow.tok_per_bill_B != null ? ` (${fmtUnsignedTok(tokRow.tok_per_bill_B)}/bill)` : "");
    const aScale = `${a} = ${fmtUnsignedTok(tokRow.tok_per_case_A)} tok/case`;
    const sums = `Σ${b} = ${fmtInt(tokRow.sum_B)}, Σ${a} = ${fmtInt(tokRow.sum_A)}`;
    const pointStr = tokRow.savings_point_pct != null ? ` · Save = ${fmtSignedPct(tokRow.savings_point_pct, 1)} (${fmtSignedTok(tokRow.saved_tok_per_case)} tok/case)` : "";
    const med = tokRow.median_case_savings_pct != null
      ? ` · median case = ${fmtSignedPct(tokRow.median_case_savings_pct, 1)} (${tokRow.cases_saved}/${tokRow.n} saved)`
      : "";
    const bootNote = (tokRow.zero_control_boot_draws && tokRow.zero_control_boot_draws > 0)
      ? ` · boot draws with ${b}>0: ${tokRow.boot_draws_used}/${packet.b_boot}`
      : "";
    const note = extraNote ? ` · ${extraNote}` : "";
    return `thinking-${m} · ${tokRow.pair}${compLbl} · ${nStr} · pairing = both_finished · ${sums} (${bScale}, ${aScale})${pointStr}${med}${bootNote}${note}`;
  }

  function tokenPermTip(tokRow) {
    if (!tokRow) return "";
    const pDetail = tokRow.perm_kind && tokRow.perm_kind.startsWith("exact_")
      ? `exact ${tokRow.perm_draws} sign-flips (${tokRow.perm_exceed_count}/${tokRow.perm_draws} ≥ obs)`
      : `sign-flip perm B=${packet.b_perm} (${tokRow.perm_exceed_count}/${tokRow.perm_draws} ≥ obs)`;
    return tokenSummaryTip(tokRow, `1-tailed H0: no token save, H1: token save > 0% (decision level p=0.05), ${pDetail}`);
  }

  function outputTwoSidedTip(compRow) {
    if (!compRow) return "";
    const exCnt = compRow.perm_two_sided_exceed_count;
    const pDetail = compRow.perm_kind && compRow.perm_kind.startsWith("exact_")
      ? `exact ${compRow.perm_draws} sign-flips (${exCnt}/${compRow.perm_draws} with |Δ*| ≥ |Δ_obs|)`
      : `sign-flip perm B=${packet.b_perm} (${exCnt}/${compRow.perm_draws} with |Δ*| ≥ |Δ_obs|)`;
    return tokenSummaryTip(compRow, `2-tailed H0: token use is the same, H1: token use is not the same (decision level p=0.05), ${pDetail}`);
  }

  function compThrTip(thrRow, compRow) {
    if (!thrRow || !compRow) return "";
    const nStr = fmtSameGroundN(thrRow.n, thrRow.n_total);
    const bUsed = thrRow.boot_draws_used || packet.b_boot;
    return `thinking-${thrRow.thinking_mode} · ${thrRow.pair} · component = ${thrRow.component} (${thrRow.threshold_basis}) · ${nStr} · pairing = both_finished · 1-tailed case bootstrap (B=${bUsed}) H0: token save ≤ ${thrRow.threshold_pct.toFixed(0)}%, H1: token save > ${thrRow.threshold_pct.toFixed(0)}% (decision level p=0.05; Save = ${fmtSignedPct(compRow.savings_point_pct, 1)}, ${fmtSignedTok(compRow.saved_tok_per_case)} tok/case, Σ${compRow.arm_B} = ${fmtInt(compRow.sum_B)}, Σ${compRow.arm_A} = ${fmtInt(compRow.sum_A)})`;
  }

  function renderInputFiveColCells(inRow, inThrLookup, sep0) {
    if (inRow && !inRow.ratio_defined) {
      const tip = zeroControlTip(inRow);
      let h = "";
      for (let k = 0; k < 5; k++) {
        h += naCell(null, sep0 && k === 0, tip);
      }
      return h;
    }
    if (!inRow) {
      return `<td class="num${sep0 ? " sep" : ""}">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num bnd">—</td>`;
    }
    let html = "";
    const p0 = fnum(inRow.p_perm_one_sided_saving_gt_0);
    const sig0 = p0 != null && p0 < 0.05;
    const tip0 = tokenPermTip(inRow);
    html += `<td class="num${sep0 ? " sep" : ""}${sig0 ? " sig" : ""}" title="${esc(tip0)}"><span class="p">${esc(fmtP(p0))}</span></td>`;

    THRS.forEach((thr) => {
      const trow = inThrLookup(thr);
      if (!trow) {
        html += `<td class="num">—</td>`;
        return;
      }
      const pv = fnum(trow.p_one_sided_gt_threshold);
      const sig = pv != null && pv < 0.05;
      const tip = compThrTip(trow, inRow);
      html += `<td class="num${sig ? " sig" : ""}" title="${esc(tip)}"><span class="p">${esc(fmtP(pv))}</span></td>`;
    });

    const bUsed = inRow.boot_draws_used || packet.b_boot;
    const boundTip = tokenSummaryTip(inRow, `1-tailed 95% lower case-bootstrap bound (@ p=0.05) on input_tokens (B=${bUsed})`);
    const boundVal = fnum(inRow.boot_lower_95_one_sided_pct);
    html += `<td class="num bnd" title="${esc(boundTip)}">${boundVal != null ? esc(fmtSignedPct(boundVal, 1)) : "—"}</td>`;
    return html;
  }

  function renderOutputThreeColCells(m, scope, editor) {
    let html = "";
    OUTPUT_TEST_COLS.forEach(([ckey, _clab, _cdesc, isOutFirst]) => {
      const cRow = IX.compTok.get([m, scope, editor + " vs U", ckey].join("|"));
      const extraCls = isOutFirst ? "out-first" : "";
      if (cRow && !cRow.ratio_defined) {
        html += naCell(null, false, zeroControlTip(cRow), extraCls);
        return;
      }
      if (!cRow) {
        html += `<td class="num out-cell${isOutFirst ? " out-first" : ""}">—</td>`;
        return;
      }
      const outRec = IX.outTwoSided.get([m, scope, editor + " vs U", ckey].join("|"));
      const pv = fnum(outRec ? outRec.p_perm_two_sided : cRow.p_perm_two_sided);
      const sig = pv != null && pv < 0.05;
      const tip = outputTwoSidedTip(cRow);
      const cls = "num out-cell" + (isOutFirst ? " out-first" : "") + (sig ? " sig" : "");
      html += `<td class="${cls}" title="${esc(tip)}"><span class="p">${esc(fmtP(pv))}</span></td>`;
    });
    return html;
  }

  function renderRawTokenArmCells(rawTokRow, rawAccRow, arm, xOk, sep0) {
    if ((arm === "X" || arm === "SX") && !xOk) {
      let h = "";
      for (let k = 0; k < RAW_TOK_COLS.length; k++) {
        const isOutFirst = RAW_TOK_COLS[k][4];
        h += naCell(rawAccRow, sep0 && k === 0, null, isOutFirst ? "out-first" : "");
      }
      return h;
    }
    if (!rawTokRow) {
      return RAW_TOK_COLS.map((c, k) => `<td class="num${sep0 && k === 0 ? " sep" : ""}${c[3] ? " out-cell" : ""}${c[4] ? " out-first" : ""}">—</td>`).join("");
    }
    const m = rawTokRow.thinking_mode;
    const rule = rawTokRow.pairing_rule;
    const na = rawTokRow["n_" + arm];
    const nTot = rawTokRow.n_total;
    const bills = rawTokRow["bills_" + arm];
    const repBills = rawTokRow["reasoning_reported_bills_" + arm];
    const nStr = fmtSameGroundN(na, nTot);

    return RAW_TOK_COLS.map(([ckey, _clab, cdesc, isOut, isOutFirst], k) => {
      const sumVal = rawTokRow[`${ckey}_sum_${arm}`];
      const perCase = rawTokRow[`${ckey}_per_case_${arm}`];
      let extra = "";
      if (ckey === "reasoning") {
        extra = m === "off"
          ? ` · thinking disabled (provider reported explicit 0 on ${repBills}/${bills} bills and omitted reasoning_tokens field on ${bills - repBills}/${bills} bills)`
          : ` · reported on ${repBills}/${bills} succeeded-session bills`;
      }
      const tip = `thinking-${m} · arm ${arm} · ${cdesc} · set sum = ${fmtInt(sumVal)} (${fmtUnsignedTok(perCase)} tok/case across ${bills} bills) · ${nStr} · pairing = ${rule}${extra}`;
      const cls = "num" + (sep0 && k === 0 ? " sep" : "") + (isOut ? " out-cell" : "") + (isOutFirst ? " out-first" : "");
      return `<td class="${cls}" title="${esc(tip)}">${esc(fmtInt(sumVal))}</td>`;
    }).join("");
  }

  function filtersHtml() {
    const modes = [
      ["on", "Thinking on"],
      ["off", "Thinking off"],
      ["side", "Side by side"],
    ].map(([v, lab]) => `<button type="button" class="${state.mode === v ? "on" : ""}" data-act="mode" data-value="${v}">${lab}</button>`).join("");

    const indepMetrics = [
      ["tokens", "Token use"],
      ["accuracy", "Accuracy"],
    ].map(([v, lab]) => `<button type="button" class="${state.indepMetric === v ? "on" : ""}" data-act="indepMetric" data-value="${v}" aria-pressed="${state.indepMetric === v ? "true" : "false"}">${lab}</button>`).join("");

    const rules = [
      ["auto", "Auto"],
      ["all_ids", "All ids"],
      ["both_finished", "Both finished"],
    ].map(([v, lab]) => {
      const on = state.pairingMode === v;
      return `<button type="button" class="${on ? "on" : ""}" data-act="pair" data-value="${v}">${lab}</button>`;
    }).join("");

    const showIndepToggle = state.view === "indep";
    const showPair = state.view === "accuracy" || (state.view === "indep" && state.indepMetric === "accuracy");

    return `<div class="filters">
      <div class="fl"><span class="k">Thinking</span><div class="seg" role="radiogroup" aria-label="Thinking mode">${modes}</div></div>
      ${showIndepToggle ? `<div class="fl"><span class="k">Independence view</span><div class="seg" role="radiogroup" aria-label="Independence view">${indepMetrics}</div></div>` : ""}
      ${showPair ? `<div class="fl"><span class="k">Accuracy pairing</span><div class="seg" role="radiogroup" aria-label="Accuracy pairing">${rules}</div></div>` : ""}
      <div class="spacer"></div>
    </div>`;
  }

  function headHtml(titleText, subHtml, infoTip) {
    return `<div class="head"><div class="tt"><h1 data-info-tip="${esc(infoTip)}"><span>${esc(titleText)}</span>${infoIconHtml(infoTip, titleText)}</h1><div class="sub">${subHtml}</div></div></div>`;
  }

  function renderTokens() {
    const modes = viewModes();
    const one = modes.length === 1;
    const title = `Token save · ${one ? "thinking " + modes[0] : "side by side"}`;
    const pageTip = "Shows per-set succeeded-run raw token sums for U, S, X, and SX (Input and grouped Output: Reasoning, Out excl. reasoning, Consolidated output), followed by one hypothesis section per editor comparison vs control U (S vs U, X vs U, SX vs U) on identical both_finished case_ids. Input tests: H0: no token save; H1: token save (one-tailed, decision level p = 0.05; 0%, 10%, 15%, 20%, and 95% lower bound @ p=0.05). Output tests: H0: token use is the same; H1: token use is not the same (two-tailed paired within-case sign-flip test on each output component, decision level p = 0.05).";
    const sub = `14 scoring sets vs control U (same thinking mode, identical case_ids, pairing = both_finished; prerequisites &amp; failed-try sessions excluded). Raw token sums for U, S, X, SX across Input and grouped Output (Reasoning, Out excl. reasoning, Consolidated output), followed by one hypothesis section per editor comparison (S vs U, X vs U, SX vs U) with one-tailed Input token-save tests and two-tailed Output token-use tests at p = 0.05.`;

    const sections = [];
    ARMS_ALL.forEach((a) => {
      sections.push({
        kind: "raw",
        arm: a,
        secKey: `tokens:raw_${a}`,
        plain: `Raw token use · ${a}`,
        titleText: `Raw token use · ${a}`,
        subText: "set sum · succeeded run",
        infoTip: `Shows exact succeeded-run token sums per set for ${ARM_DESC[a]} on paired both_finished scoring case_ids, split into Input (prompt_tokens) and grouped Output: Reasoning, Out (excl. reasoning), and Consolidated output (output_tokens).`,
        cols: RAW_TOK_COLS.length,
      });
    });
    EDITORS_ALL.forEach((e) => {
      sections.push({
        kind: "test",
        editor: e,
        secKey: `tokens:cmp_${e}`,
        plain: `${e} vs U`,
        titleText: `${e} vs U`,
        subText: "Input save (1-tailed) · Output use (2-tailed) · p=0.05",
        infoTip: `Shows paired both_finished hypothesis tests comparing ${e} against control U on identical scoring case_ids. Input (left, 5 columns: 0%, 10%, 15%, 20%, @ p=0.05): H0: no token save; H1: token save — one-tailed, decision level p = 0.05 (0% paired sign-flip test; 10%, 15%, 20% paired case-bootstrap threshold tests on exact input tokens; @ p=0.05 one-sided 95% lower bootstrap bound). Output (right: Reasoning, Out excl. reasoning, Consolidated output): H0: token use is the same; H1: token use is not the same — two-tailed paired within-case sign-flip test, decision level p = 0.05 (NA when control sum is 0).`,
        cols: INPUT_SAVE_LEAF_COLS.length + OUTPUT_TEST_COLS.length,
      });
    });

    const perMode = sections.reduce((acc, s) => acc + (isCollapsed(s.secKey) ? 1 : s.cols), 0);

    function modeHead() {
      return modes.map((m) => {
        const lab = `thinking-${m} · pairing: both_finished · exact succeeded-run tokens`;
        return `<th class="sep mode-th" colspan="${perMode}"><span class="mode-lbl">${esc(lab)}</span></th>`;
      }).join("");
    }

    function sectionHead() {
      return modes.map(() =>
        sections.map((s) => secHeadCell(s.secKey, s.titleText, s.subText, s.plain, s.infoTip, s.cols, 3, true)).join("")
      ).join("");
    }

    function groupHead() {
      return modes.map(() => {
        let h = "";
        sections.forEach((s) => {
          if (isCollapsed(s.secKey)) return;
          if (s.kind === "raw") {
            const inCol = RAW_TOK_COLS[0];
            h += `<th class="sep" rowspan="2" title="${esc(inCol[2])}">${esc(inCol[1])}</th>`;
            h += `<th class="out-grp-th" colspan="3" title="Output tokens: Reasoning, Output excluding reasoning (sole output), and Consolidated output (sole + reasoning)">Output</th>`;
          } else {
            h += `<th class="sep in-grp-th" colspan="5" title="Input tokens (prompt_tokens) — H0: no token save. H1: token save. One-tailed tests (0%, 10%, 15%, 20%) and one-sided 95% lower bootstrap bound (@ p=0.05), decision level p = 0.05.">Input<span class="hyp">H0: no token save · H1: token save · one-tailed, p=0.05</span></th>`;
            h += `<th class="out-grp-th" colspan="3" title="Output token components (Reasoning, Out excl. reasoning, Consolidated output) — H0: token use is the same. H1: token use is not the same. Two-tailed paired within-case sign-flip p-value, decision level p = 0.05.">Output<span class="hyp">H0: token use is the same · H1: token use is not the same · two-tailed, p=0.05</span></th>`;
          }
        });
        return h;
      }).join("");
    }

    function leafHead() {
      return modes.map(() => {
        let h = "";
        sections.forEach((s) => {
          if (isCollapsed(s.secKey)) return;
          if (s.kind === "raw") {
            for (let k = 1; k < RAW_TOK_COLS.length; k++) {
              const [_ck, clab, cdesc, _isOut, isOutFirst] = RAW_TOK_COLS[k];
              h += `<th class="out-sub-th${isOutFirst ? " out-first" : ""}" title="${esc(cdesc)}">${esc(clab)}</th>`;
            }
          } else {
            INPUT_SAVE_LEAF_COLS.forEach(([clab, cdesc, isBnd], k) => {
              const cls = [k === 0 ? "sep" : "", isBnd ? "bnd-th" : ""].filter(Boolean).join(" ");
              h += `<th${cls ? ` class="${cls}"` : ""} title="${esc(cdesc)}">${esc(clab)}</th>`;
            });
            OUTPUT_TEST_COLS.forEach(([_ck, clab, cdesc, isOutFirst]) => {
              h += `<th class="out-sub-th${isOutFirst ? " out-first" : ""}" title="${esc(cdesc)}">${esc(clab)}</th>`;
            });
          }
        });
        return h;
      }).join("");
    }

    function cellsForMode(scope, m) {
      const rule = "both_finished";
      const xOk = XFULL.has(scope);
      const raw = IX.raw.get([m, scope, rule].join("|"));
      const rawTok = IX.rawTok.get([m, scope, rule].join("|"));
      let html = "";

      sections.forEach((s) => {
        if (isCollapsed(s.secKey)) {
          html += collapsedBodyCell(s.plain, true);
          return;
        }
        if (s.kind === "raw") {
          html += renderRawTokenArmCells(rawTok, raw, s.arm, xOk, true);
          return;
        }
        const e = s.editor;
        if ((e === "X" || e === "SX") && !xOk) {
          for (let k = 0; k < INPUT_SAVE_LEAF_COLS.length; k++) {
            html += naCell(raw, k === 0);
          }
          OUTPUT_TEST_COLS.forEach(([_ck, _clab, _cdesc, isOutFirst]) => {
            html += naCell(raw, false, null, isOutFirst ? "out-first" : "");
          });
          return;
        }
        const inRow = IX.compTok.get([m, scope, e + " vs U", "input"].join("|"));
        const inThrLookup = (thr) => IX.compThr.get([m, scope, e + " vs U", "input", String(thr)].join("|"));
        html += renderInputFiveColCells(inRow, inThrLookup, true);
        html += renderOutputThreeColCells(m, scope, e);
      });

      return html;
    }

    const body = CATS.map((scope) =>
      renderSetRow(scope, modes.map((m) => cellsForMode(scope, m)).join(""))
    ).join("");

    const thead = `
      <tr>
        <th class="l" rowspan="4">Set</th>
        ${modeHead()}
      </tr>
      <tr class="sub">${sectionHead()}</tr>
      <tr class="sub2">${groupHead()}</tr>
      <tr class="sub3">${leafHead()}</tr>`;

    const footTxt = `Same-ground rule: identical scoring case_ids within each thinking mode (pairing = both_finished; 0 unfinished slots across 3,127 cases/mode). Raw token use shows Input = prompt_tokens and grouped Output: Reasoning, Out (excl. reas.) = output − reasoning, Cons. out = provider output_tokens. Hypothesis sections (S vs U, X vs U, SX vs U) test Input on the left (one-tailed, H0: no token save, H1: token save: 0% sign-flip, 10%/15%/20% case bootstrap on exact input tokens, @ p=0.05 95% lower bound) and grouped Output on the right (two-tailed paired sign-flip p-value, H0: token use is the same, H1: token use is not the same). Decision level p = 0.05 (green: p &lt; 0.05). Diagonal NA where X &lt; 100% or control sum is 0. Grayed rows: small sets with n &lt; 30.`;

    return `${headHtml(title, sub, pageTip)}
      ${filtersHtml()}
      <div class="content"><div class="panel">
        <div class="ph"><h2>Token save</h2><span class="meta">Succeeded-run tokens · U, S, X, SX raw components &amp; paired hypothesis tests vs U · X / SX numeric on memory_kv &amp; memory_vector</span></div>
        <div class="pb"><table class="mx"><thead>${thead}</thead><tbody>${body}</tbody></table></div>
        <div class="pf">${footTxt}</div>
      </div></div>`;
  }

  function renderAccuracy() {
    const modes = viewModes();
    const one = modes.length === 1;
    const title = `Accuracy · ${one ? "thinking " + modes[0] : "side by side"}`;
    const pageTip = "Shows per-set task accuracy (%) across arms U, S, X, and SX on identical scoring case_ids within each thinking mode, followed by pairwise comparisons vs control U (S vs U, X vs U, SX vs U). Hypothesis test: H0: no difference in accuracy; H1: difference in accuracy — two-tailed exact paired McNemar test, decision level p = 0.05.";
    const sub = `14 scoring sets across U, S, X, and SX (same thinking mode, identical case_ids, and active pairing rule; prerequisites excluded). Raw accuracy followed by two-tailed exact paired McNemar comparison vs control U (H0: no difference in accuracy; H1: difference in accuracy; decision level p=0.05).`;

    const rawSecKey = "accuracy:raw";
    const cmpSecKey = "accuracy:cmp";
    const rawCols = 1 + ARMS_ALL.length; // n, U, S, X, SX
    const cmpCols = EDITORS_ALL.length; // S vs U, X vs U, SX vs U
    const rawTip = "Shows paired scoring case count n and raw task accuracy (%) for arms U, S, X, and SX on identical case_ids within the thinking mode under the active pairing rule (X and SX numeric on memory_kv and memory_vector, masked NA elsewhere).";
    const cmpTip = "Shows exact paired McNemar p-values comparing S, X, and SX against control U on identical scoring case_ids. H0: no difference in accuracy. H1: difference in accuracy. Two-tailed test, decision level p=0.05 (green marks p < 0.05).";
    const perMode = (isCollapsed(rawSecKey) ? 1 : rawCols) + (isCollapsed(cmpSecKey) ? 1 : cmpCols);

    function modeHead() {
      return modes.map((m) => {
        const rule = pairingFor(m);
        const lab = `thinking-${m} · pairing: ${rule}`;
        return `<th class="sep mode-th" colspan="${perMode}"><span class="mode-lbl">${esc(lab)}</span></th>`;
      }).join("");
    }

    function sectionHead() {
      return modes.map(() => {
        let h = "";
        h += secHeadCell(rawSecKey, "Raw accuracy", "same case_ids", "Raw accuracy", rawTip, rawCols, 2, true);
        h += secHeadCell(cmpSecKey, "Comparison vs control", "H0: no difference in accuracy · H1: difference in accuracy · two-tailed, decision level p=0.05", "Comparison vs control", cmpTip, cmpCols, 2, true);
        return h;
      }).join("");
    }

    function subHeads() {
      return modes.map(() => {
        let h = "";
        if (!isCollapsed(rawSecKey)) {
          h += `<th class="sep">n</th>`;
          ARMS_ALL.forEach((a) => { h += `<th>${a}</th>`; });
        }
        if (!isCollapsed(cmpSecKey)) {
          EDITORS_ALL.forEach((e, i) => {
            h += `<th class="${i === 0 ? "sep" : ""}">${e} vs U</th>`;
          });
        }
        return h;
      }).join("");
    }

    function cellsForMode(scope, m) {
      const rule = pairingFor(m);
      const xOk = XFULL.has(scope);
      const raw = IX.raw.get([m, scope, rule].join("|"));
      const nVal = raw ? raw.n_U : null;
      const nTot = raw && raw.n_total != null ? raw.n_total : nVal;
      let html = "";

      if (isCollapsed(rawSecKey)) {
        html += collapsedBodyCell("Raw accuracy", true);
      } else {
        const nTip = nVal == null
          ? ""
          : `thinking-${m} · ${fmtSameGroundN(nVal, nTot)} · pairing = ${rule} (prerequisites excluded)`;
        html += `<td class="num sep"${nTip ? ` title="${esc(nTip)}"` : ""}>${nVal != null ? esc(String(nVal)) : "—"}</td>`;
        ARMS_ALL.forEach((a) => {
          if ((a === "X" || a === "SX") && !xOk) {
            html += naCell(raw, false);
            return;
          }
          const key = "acc_" + a + "_pct";
          const cKey = "correct_" + a;
          const nKey = "n_" + a;
          const tip = raw ? `thinking-${m} · ${a}: ${raw[cKey]}/${raw[nKey]} · ${fmtSameGroundN(raw[nKey], nTot)} · pairing = ${rule}` : "";
          html += `<td class="num"${tip ? ` title="${esc(tip)}"` : ""}>${raw ? esc(fmtPct(raw[key])) : "—"}</td>`;
        });
      }

      if (isCollapsed(cmpSecKey)) {
        html += collapsedBodyCell("Comparison vs control", true);
      } else {
        EDITORS_ALL.forEach((e, i) => {
          const sep = i === 0;
          if ((e === "X" || e === "SX") && !xOk) {
            html += naCell(raw, sep);
            return;
          }
          const row = IX.acc.get([m, scope, rule, e + " vs U"].join("|"));
          if (!row) {
            html += `<td class="num${sep ? " sep" : ""}">—</td>`;
            return;
          }
          const pv = fnum(row.p_two_sided);
          const sig = pv != null && pv < 0.05;
          const tip = `thinking-${m} · ${row.pair} · ${fmtSameGroundN(row.n, row.n_total)} · pairing = ${rule} · H0: no difference in accuracy · H1: difference in accuracy · 2-tailed exact McNemar, decision level p=0.05 (${e}: ${row.correct_A}/${row.n}, U: ${row.correct_B}/${row.n}; discordant +${row.discordant_A_correct_B_wrong}/-${row.discordant_A_wrong_B_correct})`;
          html += `<td class="num${sep ? " sep" : ""}${sig ? " sig" : ""}" title="${esc(tip)}"><span class="p">${esc(fmtP(pv))}</span></td>`;
        });
      }

      return html;
    }

    const body = CATS.map((scope) =>
      renderSetRow(scope, modes.map((m) => cellsForMode(scope, m)).join(""))
    ).join("");

    const thead = `
      <tr>
        <th class="l" rowspan="3">Set</th>
        ${modeHead()}
      </tr>
      <tr class="sub">${sectionHead()}</tr>
      <tr class="sub2">${subHeads()}</tr>`;

    const footTxt = `Same-ground rule: every figure pairs identical scoring case_ids within the same thinking mode under the active pairing rule (Auto = all_ids on thinking-on, both_finished on thinking-off; 0 unfinished slots across all 3,127 cases/mode). Hypotheses: H0: no difference in accuracy; H1: difference in accuracy vs control U (two-tailed paired exact McNemar, decision level p=0.05). Diagonal NA where X &lt; 100%. Green: p &lt; 0.05. Grayed rows: small sets with n &lt; 30.`;

    return `${headHtml(title, sub, pageTip)}
      ${filtersHtml()}
      <div class="content"><div class="panel">
        <div class="ph"><h2>Accuracy comparisons vs control U</h2><span class="meta">U, S, X, SX raw accuracy &amp; two-tailed paired McNemar exact p-values (p=0.05) · X / SX numeric on memory_kv &amp; memory_vector</span></div>
        <div class="pb"><table class="mx"><thead>${thead}</thead><tbody>${body}</tbody></table></div>
        <div class="pf">${footTxt}</div>
      </div></div>`;
  }

  function indepTokZeroArmTip(row, m, compLabel) {
    if (!row) return "NA — arm component sum is 0 (multiplicative independence ratio undefined)";
    const nStr = fmtSameGroundN(row.n, row.n_total);
    return `NA — thinking-${m} · ${row.scope} · ${compLabel} (${row.token_field}) · ${nStr} · pairing = both_finished (4-arm) · all arm sums are 0 when thinking is disabled (multiplicative ratio undefined)`;
  }

  function indepTokCellTip(row, m, compLabel) {
    if (!row) return "";
    const nStr = fmtSameGroundN(row.n, row.n_total);
    const bUsed = row.boot_draws_used || packet.b_boot;
    const pv = fnum(row.p_two_sided);
    const gate = pv == null ? "—" : (pv < 0.05 ? "reject H0" : "retain H0");
    const obsSave = fmtSignedPct(row.observed_SX_savings_pct, 1);
    const predSave = fmtSignedPct(row.predicted_SX_savings_pct_if_multiplicative, 1);
    const ratioStr = row.interaction_ratio_observed_over_predicted != null
      ? Number(row.interaction_ratio_observed_over_predicted).toFixed(3) + "×"
      : "—";
    const ciLo = row.boot_log_interaction_ci95_low != null ? Number(row.boot_log_interaction_ci95_low).toFixed(3) : "—";
    const ciHi = row.boot_log_interaction_ci95_high != null ? Number(row.boot_log_interaction_ci95_high).toFixed(3) : "—";
    return `thinking-${m} · U, S, X, SX · ${compLabel} (${row.token_field}) · ${nStr} · pairing = both_finished (4-arm) · H0: (M_SX/M_U) = (M_S/M_U)·(M_X/M_U) (M_SX·M_U = M_S·M_X) · H1: M_SX·M_U ≠ M_S·M_X · two-sided case bootstrap (B=${bUsed}), decision level p=0.05 (${gate}) · observed SX save = ${obsSave}, predicted multiplicative SX save = ${predSave}, obs/pred ratio = ${ratioStr}, 95% CI log interaction = [${ciLo}, ${ciHi}] · ΣU=${fmtInt(row.sum_U)}, ΣS=${fmtInt(row.sum_S)}, ΣX=${fmtInt(row.sum_X)}, ΣSX=${fmtInt(row.sum_SX)}`;
  }

  function renderIndepTokens() {
    const modes = viewModes();
    const one = modes.length === 1;
    const title = `Independence · token use · ${one ? "thinking " + modes[0] : "side by side"}`;
    const pageTip = "Tests four-arm multiplicative independence of S and X (SX = S × X) on exact succeeded-run Input and grouped Output token components (Reasoning, Out excl. reasoning, Consolidated output) across all 14 scoring sets on identical both_finished case_ids within each thinking mode. H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U), equivalently M_SX × M_U = M_S × M_X; H1: (M_SX / M_U) ≠ (M_S / M_U) × (M_X / M_U), equivalently M_SX × M_U ≠ M_S × M_X — two-sided paired 4-arm case bootstrap (B = 10,000), decision level p = 0.05. X, SX, and Independence cells are numeric only where X applies at 100% (memory_kv, memory_vector) and masked diagonal NA elsewhere (and on thinking-off Reasoning where arm sums are 0). Use the Independence view toggle to switch to Accuracy (one view at a time).";
    const sub = `14 scoring sets (same thinking mode, identical case_ids, pairing = both_finished; exact succeeded-run tokens, prerequisites &amp; failed trials excluded). Four-arm multiplicative independence: <b>H0:</b> (M<sub>SX</sub> / M<sub>U</sub>) = (M<sub>S</sub> / M<sub>U</sub>) × (M<sub>X</sub> / M<sub>U</sub>), equivalently M<sub>SX</sub> · M<sub>U</sub> = M<sub>S</sub> · M<sub>X</sub>; <b>H1:</b> M<sub>SX</sub> · M<sub>U</sub> ≠ M<sub>S</sub> · M<sub>X</sub> — two-sided, decision level p = 0.05. Raw token sums for U, S, X, SX followed by two-sided independence p-values on Input and grouped Output (Reasoning, Out excl. reasoning, Consolidated output); X, SX, and Independence numeric only on memory_kv &amp; memory_vector, otherwise NA.`;

    const indepCols = [
      ["input", "Input", "Two-sided 4-arm multiplicative independence p-value on exact Input tokens (prompt_tokens): H0: (M_SX/M_U) = (M_S/M_U)·(M_X/M_U), equivalently M_SX·M_U = M_S·M_X; H1: M_SX·M_U ≠ M_S·M_X; two-sided, decision level p = 0.05", false, false],
      ["reasoning", "Reasoning", "Two-sided 4-arm multiplicative independence p-value on Reasoning tokens: H0: M_SX·M_U = M_S·M_X; H1: M_SX·M_U ≠ M_S·M_X; two-sided, decision level p = 0.05 (NA when arm sums are 0)", true, true],
      ["sole_output", "Out (excl. reas.)", "Two-sided 4-arm multiplicative independence p-value on Output excluding reasoning (output_tokens − reasoning_tokens): H0: M_SX·M_U = M_S·M_X; H1: M_SX·M_U ≠ M_S·M_X; two-sided, decision level p = 0.05", true, false],
      ["consolidated_output", "Cons. out", "Two-sided 4-arm multiplicative independence p-value on Consolidated output (output_tokens): H0: M_SX·M_U = M_S·M_X; H1: M_SX·M_U ≠ M_S·M_X; two-sided, decision level p = 0.05", true, false],
    ];

    const sections = [];
    ARMS_ALL.forEach((a) => {
      sections.push({
        kind: "raw",
        arm: a,
        secKey: `indep:raw_${a}`,
        plain: `Raw token use · ${a}`,
        titleText: `Raw token use · ${a}`,
        subText: "set sum · succeeded run",
        infoTip: `Shows exact succeeded-run token sums per set for ${ARM_DESC[a]} on paired both_finished scoring case_ids, split into Input (prompt_tokens) and grouped Output: Reasoning, Out (excl. reasoning), and Consolidated output (output_tokens).`,
        cols: RAW_TOK_COLS.length,
      });
    });
    sections.push({
      kind: "indep_tok",
      secKey: "indep:tok_test",
      plain: "Independence · SX = S × X",
      titleText: "Independence · SX = S × X",
      subText: "H0: M_SX·M_U = M_S·M_X · H1: M_SX·M_U ≠ M_S·M_X · two-sided, p=0.05",
      infoTip: "Tests four-arm multiplicative independence of S and X on exact succeeded-run token components (Input on the left; grouped Output on the right: Reasoning, Out excl. reasoning, Consolidated output) using paired 4-arm case bootstrap (B = 10,000, exact integer cross-products) on identical both_finished case_ids. H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U), equivalently M_SX × M_U = M_S × M_X. H1: (M_SX / M_U) ≠ (M_S / M_U) × (M_X / M_U), equivalently M_SX × M_U ≠ M_S × M_X. Two-sided test, decision level p = 0.05 (green marks p < 0.05). Numeric only on memory_kv and memory_vector where X applies at 100%; masked diagonal NA elsewhere and on thinking-off Reasoning where all arm sums are 0.",
      cols: indepCols.length,
    });

    const perMode = sections.reduce((acc, s) => acc + (isCollapsed(s.secKey) ? 1 : s.cols), 0);

    function modeHead() {
      return modes.map((m) => {
        const lab = `thinking-${m} · pairing: both_finished · exact succeeded-run tokens`;
        return `<th class="sep mode-th" colspan="${perMode}"><span class="mode-lbl">${esc(lab)}</span></th>`;
      }).join("");
    }

    function sectionHead() {
      return modes.map(() =>
        sections.map((s) => secHeadCell(s.secKey, s.titleText, s.subText, s.plain, s.infoTip, s.cols, 3, true)).join("")
      ).join("");
    }

    function groupHead() {
      return modes.map(() => {
        let h = "";
        sections.forEach((s) => {
          if (isCollapsed(s.secKey)) return;
          if (s.kind === "raw") {
            const inCol = RAW_TOK_COLS[0];
            h += `<th class="sep" rowspan="2" title="${esc(inCol[2])}">${esc(inCol[1])}</th>`;
            h += `<th class="out-grp-th" colspan="3" title="Output tokens: Reasoning, Output excluding reasoning (sole output), and Consolidated output (sole + reasoning)">Output</th>`;
          } else {
            const inCol = indepCols[0];
            h += `<th class="sep in-grp-th" rowspan="2" title="${esc(inCol[2])}">${esc(inCol[1])}<span class="hyp">p (2-sided)</span></th>`;
            h += `<th class="out-grp-th" colspan="3" title="Output token components (Reasoning, Out excl. reasoning, Consolidated output) — H0: (M_SX/M_U) = (M_S/M_U)·(M_X/M_U), equivalently M_SX·M_U = M_S·M_X; H1: M_SX·M_U ≠ M_S·M_X; two-sided, decision level p = 0.05">Output<span class="hyp">p (2-sided)</span></th>`;
          }
        });
        return h;
      }).join("");
    }

    function leafHead() {
      return modes.map(() => {
        let h = "";
        sections.forEach((s) => {
          if (isCollapsed(s.secKey)) return;
          const cols = s.kind === "raw" ? RAW_TOK_COLS : indepCols;
          for (let k = 1; k < cols.length; k++) {
            const [_ck, clab, cdesc, _isOut, isOutFirst] = cols[k];
            h += `<th class="out-sub-th${isOutFirst ? " out-first" : ""}" title="${esc(cdesc)}">${esc(clab)}</th>`;
          }
        });
        return h;
      }).join("");
    }

    function cellsForMode(scope, m) {
      const rule = "both_finished";
      const xOk = XFULL.has(scope);
      const raw = IX.raw.get([m, scope, rule].join("|"));
      const rawTok = IX.rawTok.get([m, scope, rule].join("|"));
      let html = "";

      sections.forEach((s) => {
        if (isCollapsed(s.secKey)) {
          html += collapsedBodyCell(s.plain, true);
          return;
        }
        if (s.kind === "raw") {
          html += renderRawTokenArmCells(rawTok, raw, s.arm, xOk, true);
          return;
        }
        if (!xOk) {
          indepCols.forEach(([_ck, _clab, _cdesc, _isOut, isOutFirst], k) => {
            html += naCell(raw, k === 0, null, isOutFirst ? "out-first" : "");
          });
          return;
        }
        indepCols.forEach(([ckey, clab, _cdesc, isOut, isOutFirst], k) => {
          const row = IX.indCompT.get([m, scope, ckey].join("|"));
          const sep = k === 0;
          const extraCls = isOutFirst ? "out-first" : "";
          if (row && row.ratio_defined === false) {
            html += naCell(null, sep, indepTokZeroArmTip(row, m, clab), extraCls);
            return;
          }
          if (!row) {
            html += `<td class="num${sep ? " sep" : ""}${isOut ? " out-cell" : ""}${isOutFirst ? " out-first" : ""}">—</td>`;
            return;
          }
          const pv = fnum(row.p_two_sided);
          const sig = pv != null && pv < 0.05;
          const tip = indepTokCellTip(row, m, clab);
          const cls = "num" + (sep ? " sep" : "") + (isOut ? " out-cell" : "") + (isOutFirst ? " out-first" : "") + (sig ? " sig" : "");
          html += `<td class="${cls}" title="${esc(tip)}"><span class="p">${esc(fmtP(pv))}</span></td>`;
        });
      });

      return html;
    }

    const body = CATS.map((scope) =>
      renderSetRow(scope, modes.map((m) => cellsForMode(scope, m)).join(""))
    ).join("");

    const thead = `
      <tr>
        <th class="l" rowspan="4">Set</th>
        ${modeHead()}
      </tr>
      <tr class="sub">${sectionHead()}</tr>
      <tr class="sub2">${groupHead()}</tr>
      <tr class="sub3">${leafHead()}</tr>`;

    const footTxt = `Same-ground rule: identical scoring case_ids across U, S, X, SX within each thinking mode (pairing = both_finished; 0 unfinished slots across 3,127 cases/mode; exact succeeded-run tokens, failed trials excluded). Four-arm multiplicative independence: H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U), equivalently M_SX · M_U = M_S · M_X; H1: M_SX · M_U ≠ M_S · M_X — two-sided paired 4-arm case bootstrap (B = ${esc(packet.b_boot)}, exact integer cross-products, SHA-256 seed ${esc(packet.seed)}), decision level p = 0.05 (green: p &lt; 0.05). Diagonal NA where X &lt; 100% or any arm sum is 0 (thinking-off Reasoning). Grayed rows: small sets with n &lt; 30.`;

    return `${headHtml(title, sub, pageTip)}
      ${filtersHtml()}
      <div class="content"><div class="panel">
        <div class="ph"><h2>Independence · token use (SX = S × X)</h2><span class="meta">Succeeded-run tokens · U, S, X, SX raw components &amp; two-sided 4-arm multiplicative independence p-values (p=0.05) · X / SX numeric on memory_kv &amp; memory_vector</span></div>
        <div class="pb"><table class="mx"><thead>${thead}</thead><tbody>${body}</tbody></table></div>
        <div class="pf">${footTxt}</div>
      </div></div>`;
  }

  function renderIndepAccuracy() {
    const modes = viewModes();
    const one = modes.length === 1;
    const title = `Independence · accuracy · ${one ? "thinking " + modes[0] : "side by side"}`;
    const pageTip = "Tests four-arm multiplicative independence of S and X (SX = S × X) on task accuracy across all 14 scoring sets on identical case_ids within each thinking mode under the active pairing rule. H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U), equivalently M_SX × M_U = M_S × M_X (where M_a is arm accuracy / correct count); H1: (M_SX / M_U) ≠ (M_S / M_U) × (M_X / M_U), equivalently M_SX × M_U ≠ M_S × M_X — two-sided paired 4-arm case bootstrap (B = 10,000), decision level p = 0.05. X, SX, and Independence cells are numeric only where X applies at 100% (memory_kv, memory_vector) and masked diagonal NA elsewhere. Use the Independence view toggle to switch to Token use (one view at a time).";
    const sub = `14 scoring sets across U, S, X, and SX (same thinking mode, identical case_ids, and active pairing rule; prerequisites excluded). Four-arm multiplicative independence on accuracy: <b>H0:</b> (M<sub>SX</sub> / M<sub>U</sub>) = (M<sub>S</sub> / M<sub>U</sub>) × (M<sub>X</sub> / M<sub>U</sub>), equivalently M<sub>SX</sub> · M<sub>U</sub> = M<sub>S</sub> · M<sub>X</sub>; <b>H1:</b> M<sub>SX</sub> · M<sub>U</sub> ≠ M<sub>S</sub> · M<sub>X</sub> — two-sided, decision level p = 0.05. Raw accuracy for U, S, X, SX followed by multiplicative Predicted SX and two-sided independence p-value; X, SX, and Independence numeric only on memory_kv &amp; memory_vector, otherwise NA.`;

    const rawSecKey = "indep:acc_raw";
    const indSecKey = "indep:acc_test";
    const rawCols = 1 + ARMS_ALL.length; // n, U, S, X, SX
    const indCols = 2; // Predicted SX, p (2-sided)
    const rawTip = "Shows paired scoring case count n and raw task accuracy (%) for arms U, S, X, and SX on identical case_ids within the thinking mode under the active pairing rule (X and SX numeric on memory_kv and memory_vector, masked NA elsewhere).";
    const indTip = "Tests four-arm multiplicative independence of S and X on task accuracy using paired 4-arm case bootstrap (B = 10,000, exact integer cross-products) on identical scoring case_ids under the active pairing rule. Shows multiplicative Predicted SX = (acc_S × acc_X) / acc_U and the two-sided p-value. H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U), equivalently M_SX × M_U = M_S × M_X. H1: (M_SX / M_U) ≠ (M_S / M_U) × (M_X / M_U), equivalently M_SX × M_U ≠ M_S × M_X. Two-sided test, decision level p = 0.05 (green marks p < 0.05). Numeric only on memory_kv and memory_vector where X applies at 100%; masked diagonal NA elsewhere.";
    const perMode = (isCollapsed(rawSecKey) ? 1 : rawCols) + (isCollapsed(indSecKey) ? 1 : indCols);

    function modeHead() {
      return modes.map((m) => {
        const rule = pairingFor(m);
        const lab = `thinking-${m} · pairing: ${rule}`;
        return `<th class="sep mode-th" colspan="${perMode}"><span class="mode-lbl">${esc(lab)}</span></th>`;
      }).join("");
    }

    function sectionHead() {
      return modes.map(() => {
        let h = "";
        h += secHeadCell(rawSecKey, "Raw accuracy", "same case_ids", "Raw accuracy", rawTip, rawCols, 2, true);
        h += secHeadCell(indSecKey, "Independence · SX = S × X", "H0: M_SX·M_U = M_S·M_X · H1: M_SX·M_U ≠ M_S·M_X\\ntwo-sided, decision level p=0.05", "Independence · SX = S × X", indTip, indCols, 2, true);
        return h;
      }).join("");
    }

    function subHeads() {
      return modes.map(() => {
        let h = "";
        if (!isCollapsed(rawSecKey)) {
          h += `<th class="sep">n</th>`;
          ARMS_ALL.forEach((a) => { h += `<th>${a}</th>`; });
        }
        if (!isCollapsed(indSecKey)) {
          h += `<th class="sep" title="Multiplicative null expectation for SX accuracy: (acc_S / acc_U) × (acc_X / acc_U) × acc_U = (acc_S × acc_X) / acc_U">Predicted SX</th>`;
          h += `<th title="Two-sided 4-arm paired case-bootstrap p-value (B = 10,000, exact integer cross-products) for H0: M_SX·M_U = M_S·M_X vs H1: M_SX·M_U ≠ M_S·M_X, decision level p = 0.05">p (2-sided)</th>`;
        }
        return h;
      }).join("");
    }

    function cellsForMode(scope, m) {
      const rule = pairingFor(m);
      const xOk = XFULL.has(scope);
      const raw = IX.raw.get([m, scope, rule].join("|"));
      const nVal = raw ? raw.n_U : null;
      const nTot = raw && raw.n_total != null ? raw.n_total : nVal;
      let html = "";

      if (isCollapsed(rawSecKey)) {
        html += collapsedBodyCell("Raw accuracy", true);
      } else {
        const nTip = nVal == null
          ? ""
          : `thinking-${m} · ${fmtSameGroundN(nVal, nTot)} · pairing = ${rule} (prerequisites excluded)`;
        html += `<td class="num sep"${nTip ? ` title="${esc(nTip)}"` : ""}>${nVal != null ? esc(String(nVal)) : "—"}</td>`;
        ARMS_ALL.forEach((a) => {
          if ((a === "X" || a === "SX") && !xOk) {
            html += naCell(raw, false);
            return;
          }
          const key = "acc_" + a + "_pct";
          const cKey = "correct_" + a;
          const nKey = "n_" + a;
          const tip = raw ? `thinking-${m} · ${a}: ${raw[cKey]}/${raw[nKey]} · ${fmtSameGroundN(raw[nKey], nTot)} · pairing = ${rule}` : "";
          html += `<td class="num"${tip ? ` title="${esc(tip)}"` : ""}>${raw ? esc(fmtPct(raw[key])) : "—"}</td>`;
        });
      }

      if (isCollapsed(indSecKey)) {
        html += collapsedBodyCell("Independence · SX = S × X", true);
      } else if (!xOk) {
        html += naCell(raw, true);
        html += naCell(raw, false);
      } else {
        const row = IX.indA.get([m, scope, rule].join("|"));
        if (!row) {
          html += `<td class="num sep">—</td><td class="num">—</td>`;
        } else {
          const pv = fnum(row.p_two_sided);
          const sig = pv != null && pv < 0.05;
          const gate = pv == null ? "—" : (pv < 0.05 ? "reject H0" : "retain H0");
          const predPct = row.predicted_acc_SX_if_multiplicative != null ? 100 * row.predicted_acc_SX_if_multiplicative : null;
          const ratioStr = row.interaction_ratio_observed_over_predicted != null
            ? Number(row.interaction_ratio_observed_over_predicted).toFixed(3) + "×"
            : "—";
          const ciLo = row.boot_log_interaction_ci95_low != null ? Number(row.boot_log_interaction_ci95_low).toFixed(3) : "—";
          const ciHi = row.boot_log_interaction_ci95_high != null ? Number(row.boot_log_interaction_ci95_high).toFixed(3) : "—";
          const nStr = fmtSameGroundN(row.n, row.n_total);
          const baseTip = `thinking-${m} · U, S, X, SX · ${nStr} · pairing = ${rule} (4-arm; U:${row.correct_U}/${row.n}, S:${row.correct_S}/${row.n}, X:${row.correct_X}/${row.n}, SX:${row.correct_SX}/${row.n}) · H0: (M_SX/M_U) = (M_S/M_U)·(M_X/M_U) (M_SX·M_U = M_S·M_X) · H1: M_SX·M_U ≠ M_S·M_X · two-sided case bootstrap (B=${row.boot_draws_used}), decision level p=0.05 (${gate}) · observed SX = ${fmtPct(100 * row.acc_SX, 1)}, predicted SX = ${fmtPct(predPct, 1)}, obs/pred ratio = ${ratioStr}, 95% CI log interaction = [${ciLo}, ${ciHi}]`;
          html += `<td class="num sep" title="${esc(baseTip)}">${esc(fmtPct(predPct, 1))}</td>`;
          html += `<td class="num${sig ? " sig" : ""}" title="${esc(baseTip)}"><span class="p">${esc(fmtP(pv))}</span></td>`;
        }
      }

      return html;
    }

    const body = CATS.map((scope) =>
      renderSetRow(scope, modes.map((m) => cellsForMode(scope, m)).join(""))
    ).join("");

    const thead = `
      <tr>
        <th class="l" rowspan="3">Set</th>
        ${modeHead()}
      </tr>
      <tr class="sub">${sectionHead()}</tr>
      <tr class="sub2">${subHeads()}</tr>`;

    const footTxt = `Same-ground rule: every figure pairs identical scoring case_ids across U, S, X, SX within the same thinking mode under the active pairing rule (Auto = all_ids on thinking-on, both_finished on thinking-off; 0 unfinished slots across all 3,127 cases/mode). Four-arm multiplicative independence: H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U), equivalently M_SX · M_U = M_S · M_X; H1: M_SX · M_U ≠ M_S · M_X — two-sided paired 4-arm case bootstrap (B = ${esc(packet.b_boot)}, exact integer cross-products, SHA-256 seed ${esc(packet.seed)}), decision level p = 0.05 (green: p &lt; 0.05). Diagonal NA where X &lt; 100%. Grayed rows: small sets with n &lt; 30.`;

    return `${headHtml(title, sub, pageTip)}
      ${filtersHtml()}
      <div class="content"><div class="panel">
        <div class="ph"><h2>Independence · accuracy (SX = S × X)</h2><span class="meta">U, S, X, SX raw accuracy, multiplicative Predicted SX &amp; two-sided 4-arm independence p-values (p=0.05) · X / SX numeric on memory_kv &amp; memory_vector</span></div>
        <div class="pb"><table class="mx"><thead>${thead}</thead><tbody>${body}</tbody></table></div>
        <div class="pf">${footTxt}</div>
      </div></div>`;
  }

  function renderIndep() {
    return state.indepMetric === "accuracy" ? renderIndepAccuracy() : renderIndepTokens();
  }

  function fmtMethodsP(v) {
    const s = fmtP(v);
    return s.startsWith("<") ? "p " + s : "p = " + s;
  }

  function renderMethods() {
    const lcInOn = IX.compTok.get("on|multi_turn_long_context|S vs U|input");
    const lcInOff = IX.compTok.get("off|multi_turn_long_context|S vs U|input");
    const dOn = IX.lcBase.get("on|multi_turn_long_context|S vs U");
    const dOff = IX.lcBase.get("off|multi_turn_long_context|S vs U");

    const lcOnTxt = lcInOn
      ? `${fmtSignedTok(lcInOn.saved_tok_per_case)} input tok/case (${fmtSignedPct(lcInOn.savings_point_pct, 1)}, ${fmtMethodsP(lcInOn.p_perm_one_sided_saving_gt_0)})`
      : "—";
    const lcOffTxt = lcInOff
      ? `${fmtSignedTok(lcInOff.saved_tok_per_case)} input tok/case (${fmtSignedPct(lcInOff.savings_point_pct, 1)}, ${fmtMethodsP(lcInOff.p_perm_one_sided_saving_gt_0)})`
      : "—";
    const inflOn = dOn ? dOn.payload_inflation_ratio_U.toFixed(2) + "×" : "—";
    const inflOff = dOff ? dOff.payload_inflation_ratio_U.toFixed(2) + "×" : "—";

    const pageTip = "Reference documentation defining succeeded-run token components, same-ground pairing rules, X/SX and zero-control NA masking, and the statistical estimators and hypothesis tests (decision level p = 0.05) shown on the Token save, Accuracy, and Independence dashboards.";

    return `${headHtml("Data & methods", "Same-ground pairing rule, succeeded-run token component definitions, estimators, and hypothesis tests", pageTip)}
      ${filtersHtml()}
      <div class="content"><div class="panel"><div class="pb"><div class="methods">
        <section><h2>Token definitions (Input, Reasoning, Output excl. reasoning, Consolidated output)</h2>
          <ul>
            <li><b>Four raw token components (succeeded run only):</b> (1) <b>Input</b> = <code>prompt_tokens</code>; (2) <b>Reasoning</b> = <code>reasoning_tokens</code> from succeeded-session bills; (3) <b>Out (excl. reas.)</b> / sole output = <code>output_tokens − reasoning_tokens</code>; (4) <b>Cons. out</b> / consolidated output = provider <code>output_tokens</code> (sole output + reasoning). On the <b>Token save</b> dashboard, each arm's raw token section displays Input followed by the three grouped Output columns (no Total column in raw token use).</li>
            <li><b>No double counting of reasoning:</b> reasoning tokens are already billed inside provider <code>output_tokens</code> (<code>Consolidated output = Out excl. reasoning + Reasoning</code>).</li>
            <li><b>Thinking-off reasoning null resolution:</b> every thinking-off request enforces <code>"thinking": {"type": "disabled"}</code> (verified by request SHA-256). DeepSeek omits <code>completion_tokens_details.reasoning_tokens</code> on 99.72% of succeeded-session scoring bills and reports explicit <code>0</code> on 0.28% (with 0 positive values across all 56,755 thinking-off bills and exact 0-token output difference across 33/33 identical-output sibling request pairs). Thus thinking-off reasoning is verified <code>0</code> and sole output equals consolidated output; because control U reasoning sum is <code>0</code>, thinking-off reasoning tests are undefined and shown as diagonal <b>NA</b>.</li>
          </ul>
        </section>
        <section><h2>Same-ground &amp; succeeded-run rules (enforced on every comparison)</h2>
          <ul>
            <li>Every displayed p-value and bound compares arms under the <b>same thinking mode</b>, on the <b>exact same scoring case_ids</b>, using a <b>single pairing rule</b>. Hover any section info icon or table cell to inspect hypotheses, tails, decision level (<code>p = 0.05</code>), thinking mode, paired <i>n</i>, sums, and pairing rule.</li>
            <li><b>Succeeded-run tokens only:</b> failed or interrupted trials are evaluation procedure, not study results. Every scored slot counts exact provider tokens strictly from the succeeded session matching the scored BFCL trajectory (zero USD weighting, zero cache-hit discounting).</li>
            <li><b>Prerequisites excluded:</b> non-scoring prerequisite chain steps (<code>*_prereq_*</code>) are excluded from all 14 sets (3,127 scoring cases per mode; 0 unfinished scoring slots across all 4 arms in both modes).</li>
          </ul>
        </section>
        <section><h2>Dashboards, collapsible sections, information tooltips &amp; NA masking</h2>
          <p>Main table rows are the 14 scoring sets across three results views: <b>Token save</b>, <b>Accuracy</b>, and <b>Independence</b> (which toggles between <b>Token use</b> and <b>Accuracy</b>, one view at a time). Each set label shows its scoring-case count (for example, <code>live_parallel (n = 2)</code>), and sets with <code>n &lt; 30</code> (<code>live_parallel</code>, <code>live_relevance</code>, and <code>live_parallel_multiple</code>) are grayed out while keeping all numbers readable. Arms <b>U, S, X, SX</b> are all shown by default, every major heading includes an information tooltip icon, and every main column-group section has a top-right minimize icon button that collapses it to a minimum-width column with a circle-plus button to expand it back. Because <b>X</b> is applied on 100% of cases only on <code>memory_kv</code> and <code>memory_vector</code>, X, SX, and Independence cells remain masked diagonal NA on the other 12 sets.</p>
        </section>
        <section><h2>Token save dashboard</h2>
          <ul>
            <li><b>Raw token use (<code>U, S, X, SX</code>):</b> exact succeeded-run set sums on paired <b>both_finished</b> case_ids across <b>Input</b> and grouped <b>Output</b> (<b>Reasoning</b>, <b>Out excl. reas.</b>, <b>Cons. out</b>).</li>
            <li><b>Hypothesis sections (<code>S vs U</code>, <code>X vs U</code>, <code>SX vs U</code>):</b> each comparison section mirrors the raw token column layout — <b>Input</b> on the left and grouped <b>Output</b> on the right, all paired on <b>both_finished</b> identical case_ids at decision level <code>p = 0.05</code>.</li>
            <li><b>Input tokens (one-tailed; <code>H0: no token save</code>, <code>H1: token save</code>):</b> cohort estimand <code>Save = 1 − ΣInput_editor / ΣInput_U</code> across five columns: (1) <b>0%</b> — one-tailed paired within-case sign-flip permutation p-value for <code>H1: Save &gt; 0%</code> (exact 2<sup>n</sup> flips for n ≤ 16; Monte Carlo B = ${esc(packet.b_perm)} for n &gt; 16); (2–4) <b>10%</b>, <b>15%</b>, <b>20%</b> — one-tailed paired case-bootstrap p-values for <code>H1: Save &gt; 10% / 15% / 20%</code> on exact input tokens (green for p &lt; 0.05); (5) <b>@ p=0.05</b> — one-tailed 95% lower case-bootstrap saving bound (5th percentile).</li>
            <li><b>Output tokens (two-tailed; <code>H0: token use is the same</code>, <code>H1: token use is not the same</code>):</b> one p-value per set for each output component (<b>Reasoning</b>, <b>Out excl. reas.</b>, <b>Cons. out</b>) from a two-tailed paired within-case sign-flip test of no difference (<code>|ΣC*_U − ΣC*_editor| ≥ |ΣC_U − ΣC_editor|</code>, using the exact same sign-flip machinery and SHA-256 seeds as the one-sided component test, extended to two sides; green for p &lt; 0.05; diagonal <b>NA</b> when control sum is 0).</li>
            <li><b>Long-context denominator note:</b> on <code>multi_turn_long_context</code>, S compresses Turn-0 Step-0 tool schemas identically to <code>multi_turn_base</code> and saves <b>${esc(lcOnTxt)}</b> in thinking-on and <b>${esc(lcOffTxt)}</b> in thinking-off, while large post-Step-0 tool-return payloads inflate control U exact totals by ${esc(inflOn)} (on) and ${esc(inflOff)} (off).</li>
            <li><b>Interpretation notes:</b> on <code>memory_rec_sum</code>, all 155 finished cases are retained under same-ground pairing (tokens reflect upstream recursive-summary state carryover and multi-step loop tails alongside schema edits). Resampling uses collision-free length-prefixed SHA-256 PRNG streams (B = ${esc(packet.b_boot)}, seed = ${esc(packet.seed)}).</li>
          </ul>
        </section>
        <section><h2>Accuracy dashboard</h2>
          <ul>
            <li>Displays raw accuracy for <b>U, S, X, SX</b> followed by pairwise comparisons vs control <b>U</b> (<code>S vs U</code>, <code>X vs U</code>, <code>SX vs U</code>).</li>
            <li><b>Hypotheses:</b> <code>H0: no difference in accuracy</code>; <code>H1: difference in accuracy</code> between the editor and control U, tested by two-tailed exact paired McNemar on discordant pairs at decision level <code>p = 0.05</code> (green for p &lt; 0.05).</li>
            <li>Default <b>Auto</b> pairing: <i>all_ids</i> on thinking-on and <i>both_finished</i> on thinking-off (identical 3,127 scoring case_ids per mode).</li>
          </ul>
        </section>
        <section><h2>Independence dashboard (SX = S × X)</h2>
          <ul>
            <li><b>Single-page toggle:</b> switches between <b>Token use</b> (formatted like <b>Token save</b>: raw succeeded-run sums for <b>U, S, X, SX</b> and two-sided independence p-values on <b>Input</b> and grouped <b>Output</b> — <b>Reasoning</b>, <b>Out excl. reas.</b>, <b>Cons. out</b>, without a displayed Total-token test block) and <b>Accuracy</b> (formatted like <b>Accuracy</b>: raw accuracy for <b>U, S, X, SX</b> with multiplicative <b>Predicted SX</b> and two-sided independence p-value), showing one view at a time (never side by side).</li>
            <li><b>Four-arm multiplicative hypotheses:</b> <code>H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U)</code> (equivalently <code>M_SX · M_U = M_S · M_X</code>); <code>H1: (M_SX / M_U) ≠ (M_S / M_U) × (M_X / M_U)</code> (equivalently <code>M_SX · M_U ≠ M_S · M_X</code>), where <i>M<sub>a</sub></i> is arm <i>a</i>'s cohort token-component sum or correct-case count on identical 4-arm paired case_ids within the thinking mode.</li>
            <li><b>Estimator &amp; decision level:</b> two-sided paired 4-arm case bootstrap (B = ${esc(packet.b_boot)}, exact integer cross-products, collision-free SHA-256 seed = ${esc(packet.seed)}), decision level <code>p = 0.05</code> (green for p &lt; 0.05; MC SE ~0.0032 near p = 0.05). Masked diagonal <b>NA</b> outside <code>memory_kv</code> and <code>memory_vector</code> and on <code>thinking-off</code> <b>Reasoning</b> where all arm sums are 0.</li>
          </ul>
        </section>
        <section><h2>Arms</h2>
          <p><b>U</b> unmodified tools. <b>S</b> edits one tool at a time. <b>X</b> appends at most one contrast cue. <b>SX</b> is S, then that cue.</p>
        </section>
      </div></div></div></div>`;
  }

  let activeTipBtn = null;

  function hideTipPop() {
    activeTipBtn = null;
    if (tipPop) tipPop.hidden = true;
  }

  function positionTipPop(btn) {
    if (!tipPop || !btn || !btn.isConnected) return;
    const r = btn.getBoundingClientRect();
    if (r.bottom < 0 || r.top > window.innerHeight || r.right < 0 || r.left > window.innerWidth) {
      tipPop.hidden = true;
      return;
    }
    tipPop.hidden = false;
    const pr = tipPop.getBoundingClientRect();
    let top = r.bottom + 7;
    if (top + pr.height > window.innerHeight - 8 && r.top - pr.height - 7 >= 8) {
      top = r.top - pr.height - 7;
    }
    let left = r.left + r.width / 2 - pr.width / 2;
    if (left < 8) left = 8;
    if (left + pr.width > window.innerWidth - 8) left = Math.max(8, window.innerWidth - pr.width - 8);
    tipPop.style.top = `${Math.round(top)}px`;
    tipPop.style.left = `${Math.round(left)}px`;
  }

  function showTipPop(btn) {
    if (!tipPop || !btn) return;
    const tip = btn.getAttribute("data-tip");
    if (!tip) return;
    activeTipBtn = btn;
    tipPop.textContent = tip;
    positionTipPop(btn);
  }

  function render() {
    hideTipPop();
    document.querySelectorAll(".nav").forEach((b) => {
      const on = b.dataset.view === state.view;
      b.classList.toggle("on", on);
      if (on) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    let html;
    if (state.view === "tokens") html = renderTokens();
    else if (state.view === "accuracy") html = renderAccuracy();
    else if (state.view === "indep") html = renderIndep();
    else html = renderMethods();
    main.innerHTML = html;
  }

  document.querySelector(".rail").addEventListener("click", (e) => {
    const nav = e.target.closest("[data-view]");
    if (!nav) return;
    state.view = nav.dataset.view;
    render();
  });

  main.addEventListener("mouseover", (e) => {
    const ib = e.target.closest(".info-btn");
    if (ib) showTipPop(ib);
  });
  main.addEventListener("mouseout", (e) => {
    const ib = e.target.closest(".info-btn");
    if (ib && !ib.contains(e.relatedTarget)) hideTipPop();
  });
  main.addEventListener("focusin", (e) => {
    const ib = e.target.closest(".info-btn");
    if (ib) showTipPop(ib);
  });
  main.addEventListener("focusout", (e) => {
    const ib = e.target.closest(".info-btn");
    if (ib) hideTipPop();
  });
  window.addEventListener("scroll", () => {
    if (!activeTipBtn || !activeTipBtn.isConnected) {
      hideTipPop();
      return;
    }
    if (activeTipBtn.matches(":hover") || document.activeElement === activeTipBtn) {
      positionTipPop(activeTipBtn);
    } else {
      hideTipPop();
    }
  }, true);
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") hideTipPop();
  });

  main.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-act]");
    if (!btn) return;
    const act = btn.dataset.act;
    if (act === "mode") state.mode = btn.dataset.value;
    else if (act === "pair") state.pairingMode = btn.dataset.value;
    else if (act === "indepMetric") state.indepMetric = btn.dataset.value;
    else if (act === "toggleSec") {
      const sec = btn.dataset.sec;
      if (sec) {
        if (state.collapsed.has(sec)) state.collapsed.delete(sec);
        else state.collapsed.add(sec);
      }
    }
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
