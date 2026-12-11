#!/usr/bin/env python3
"""Independent numerical, same-ground, and DOM audit of recreated/dashboard.html.

Audit-only script for:
  studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html
against canonical raw per-case CSV:
  studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv

Strict rules enforced:
  - Read-only on all previously delivered files (verifies SHA-256 digests before and after).
  - Never reuses embedded #packet JSON as computation, and never imports or invokes
    build_recreated_dashboard.py, verify_dashboards.py, or generate_audit_report.py.
  - Independently recomputes every statistic from raw CSV rows (tracking 1-based CSV line numbers).
  - Extracts both:
      (a) all embedded records/fields from <script id="packet"> in dashboard.html, and
      (b) all rendered DOM cells, inline badges, .sig/.na classes, tooltips, and prose numbers
          from real headless Chrome across all 103 interactive view/filter states.
  - Verifies the Same-Ground Rule (identical thinking_mode, identical ordered scoring case_ids,
    single explicit pairing_rule, zero prerequisites) on every comparison and p-value.
  - Outputs checked_figures.csv in this audit directory.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

AUDIT_DIR = Path(__file__).resolve().parent
RECREATED_DIR = AUDIT_DIR.parent
STUDY_DIR = RECREATED_DIR.parent.parent

DASHBOARD_HTML = RECREATED_DIR / "dashboard.html"
RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
SECONDARY_ACC_CSV = STUDY_DIR / "raw-data" / "accuracy_pairwise_tests.csv"
SECONDARY_TOK_CSV = STUDY_DIR / "raw-data" / "token_pairwise_tests.csv"
SECONDARY_IND_TOK_CSV = STUDY_DIR / "raw-data" / "independence_tokens.csv"

OUT_CHECKED_CSV = AUDIT_DIR / "checked_figures.csv"

EXPECTED_DASHBOARD_SHA256 = "dd713a84b57bc0da550be198eef44ddf7f15f753caf799d38d0c510c3333ec54"
EXPECTED_RAW_CSV_SHA256 = "6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54"

SEED = 20261204
B_BOOT = 10_000
B_PERM = 10_000
EXACT_PERM_MAX_N = 16

CATALOG_SETS = [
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
X_FULL_SETS = ("memory_kv", "memory_vector")
ARMS = ("U", "S", "X", "SX")
MODES = ("on", "off")
PAIRING_RULES = ("all_ids", "both_finished")
THRESHOLDS = (0.10, 0.15, 0.20)
CONTROL_PAIRS = (("S", "U"), ("X", "U"), ("SX", "U"))


def sha256_digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def keyed_prng(*keys: str) -> np.random.Generator:
    """Locked 2026-12-04 / METHODS.md keyed PCG64 stream derived from SEED = 20261204."""
    acc = SEED
    for key in keys:
        acc = (acc * 1_000_003 + sum(ord(ch) for ch in str(key))) % (1 << 32)
    return np.random.default_rng(acc)


def exact_mcnemar_p(b_a1_b0: int, c_a0_b1: int) -> float:
    discordant = b_a1_b0 + c_a0_b1
    if discordant == 0:
        return 1.0
    lo = min(b_a1_b0, c_a0_b1)
    cdf_tail = sum(math.comb(discordant, k) for k in range(lo + 1)) / (2 ** discordant)
    return float(min(1.0, 2.0 * cdf_tail))


def round_half_away_from_zero(val: float) -> int:
    if val < 0:
        return -int(math.floor(-val + 0.5))
    return int(math.floor(val + 0.5))


def ui_fmt_p(val: float) -> str:
    if val < 0.0001:
        return "<0.0001"
    if val < 0.001:
        return f"{val:.4f}"
    if val < 0.05:
        for dec in range(3, 7):
            txt = f"{val:.{dec}f}"
            if float(txt) < 0.05:
                return txt
        return "<0.05"
    return f"{val:.3f}"


def ui_fmt_pct(val: float, decimals: int = 1) -> str:
    return f"{val:.{decimals}f}%"


def ui_fmt_signed_pct(val: float, decimals: int = 1) -> str:
    mag_str = f"{abs(val):.{decimals}f}"
    if float(mag_str) == 0.0:
        return f"{0.0:.{decimals}f}%"
    sign = "+" if val > 0 else "-"
    return f"{sign}{mag_str}%"


def ui_fmt_signed_tok(val: float) -> str:
    mag = abs(val)
    if mag >= 999.5:
        sign = "+" if val >= 0 else "-"
        return f"{sign}{mag / 1000.0:.1f}k"
    rounded = round_half_away_from_zero(val)
    if rounded == 0:
        return "0"
    return f"+{rounded}" if rounded > 0 else str(rounded)


def summarize_line_span(line_numbers: list[int]) -> str:
    if not line_numbers:
        return "0 rows"
    lo, hi = min(line_numbers), max(line_numbers)
    n = len(line_numbers)
    if hi - lo + 1 == n:
        return f"CSV lines {lo}-{hi} ({n} rows)"
    return f"CSV lines {lo}..{hi} ({n} paired rows)"


def load_and_audit_raw_csv(csv_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        for idx, raw in enumerate(reader, start=2):  # 1-based line number (header is line 1)
            row = dict(raw)
            row["_csv_line"] = idx
            rows.append(row)

    # Structural & invariant checks on raw CSV
    prereq_rows = [r["_csv_line"] for r in rows if "prereq" in r["case_id"].lower()]
    non_false_settlement = [
        r["_csv_line"] for r in rows if str(r["official_settlement"]).strip().lower() != "false"
    ]

    by_mode_ids: dict[str, list[str]] = {"on": [], "off": []}
    unfinished_slots: list[dict[str, Any]] = []
    token_sum_mismatches: list[tuple[int, str]] = []
    allids_consistency_errors: list[tuple[int, str]] = []

    for r in rows:
        m = r["thinking_mode"]
        by_mode_ids[m].append(r["case_id"])
        line_no = r["_csv_line"]
        for arm in ARMS:
            fin = int(r[f"finished_{arm}"])
            c_all = int(r[f"correct_allids_{arm}"])
            if fin == 1:
                c_fin = int(r[f"correct_{arm}"])
                if c_fin != c_all or c_fin not in (0, 1):
                    allids_consistency_errors.append((line_no, arm))
                pt = int(r[f"prompt_tokens_{arm}"])
                ot = int(r[f"output_tokens_{arm}"])
                tt = int(r[f"total_tokens_{arm}"])
                if pt + ot != tt or tt <= 0:
                    token_sum_mismatches.append((line_no, arm))
            elif fin == 0:
                unfinished_slots.append(
                    {
                        "csv_line": line_no,
                        "thinking_mode": m,
                        "category": r["category"],
                        "case_id": r["case_id"],
                        "arm": arm,
                        "bills": int(r[f"bills_{arm}"]),
                    }
                )
                if c_all != 0 or r[f"correct_{arm}"] != "" or r[f"total_tokens_{arm}"] != "":
                    allids_consistency_errors.append((line_no, arm))
            else:
                allids_consistency_errors.append((line_no, arm))

    csv_audit = {
        "total_rows": len(rows),
        "num_columns": len(fieldnames),
        "on_rows": len(by_mode_ids["on"]),
        "off_rows": len(by_mode_ids["off"]),
        "unique_on_ids": len(set(by_mode_ids["on"])),
        "unique_off_ids": len(set(by_mode_ids["off"])),
        "identical_ordered_ids_across_modes": by_mode_ids["on"] == by_mode_ids["off"],
        "prereq_row_count": len(prereq_rows),
        "non_false_official_settlement_rows": len(non_false_settlement),
        "unfinished_slot_count": len(unfinished_slots),
        "unfinished_slots": unfinished_slots,
        "token_sum_mismatches": token_sum_mismatches,
        "allids_consistency_errors": allids_consistency_errors,
    }
    return rows, csv_audit


def recompute_all_from_csv(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Independently recompute every statistic directly from raw CSV dicts."""
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in rows:
        key = (r["thinking_mode"], r["category"])
        grouped.setdefault(key, []).append(r)

    raw_acc: dict[tuple[str, str, str], dict[str, Any]] = {}
    acc_pair: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    tok_pair: dict[tuple[str, str, str], dict[str, Any]] = {}
    thr_pair: dict[tuple[str, str, str, float], dict[str, Any]] = {}
    ind_tok: dict[tuple[str, str], dict[str, Any]] = {}
    ind_acc: dict[tuple[str, str, str], dict[str, Any]] = {}
    same_ground_checks: list[dict[str, Any]] = []

    for mode in MODES:
        for cat in CATALOG_SETS:
            sub = grouped[(mode, cat)]
            n_total = len(sub)
            all_lines = [r["_csv_line"] for r in sub]
            xcue_cases = sum(int(r["x_cue_present"]) == 1 for r in sub)
            xcue_pct = 100.0 * xcue_cases / n_total

            # 1. Raw accuracy under both pairing rules
            for rule in PAIRING_RULES:
                rec: dict[str, Any] = {
                    "thinking_mode": mode,
                    "scope": cat,
                    "pairing_rule": rule,
                    "n_total": n_total,
                    "x_cue_present_cases": xcue_cases,
                    "x_cue_present_pct": xcue_pct,
                    "x_full_application": cat in X_FULL_SETS,
                    "official_settlement": False,
                    "_source_lines_all": summarize_line_span(all_lines),
                    "_arm_lines": {},
                    "_arm_case_ids": {},
                }
                for arm in ARMS:
                    if rule == "all_ids":
                        paired_rows = sub
                        c_val = sum(int(r[f"correct_allids_{arm}"]) for r in paired_rows)
                    else:
                        # Same-ground vs control U
                        paired_rows = [
                            r for r in sub if int(r[f"finished_{arm}"]) == 1 and int(r["finished_U"]) == 1
                        ]
                        c_val = sum(int(r[f"correct_{arm}"]) for r in paired_rows)
                    n_arm = len(paired_rows)
                    rec[f"n_{arm}"] = n_arm
                    rec[f"correct_{arm}"] = c_val
                    rec[f"acc_{arm}_pct"] = 100.0 * c_val / n_arm
                    rec["_arm_lines"][arm] = summarize_line_span([r["_csv_line"] for r in paired_rows])
                    rec["_arm_case_ids"][arm] = [r["case_id"] for r in paired_rows]
                raw_acc[(mode, cat, rule)] = rec

            # 2. Pairwise accuracy tests (vs U on all 14 sets; S vs X on memory_kv & memory_vector)
            pairs_for_cat = list(CONTROL_PAIRS) + ([("S", "X")] if cat in X_FULL_SETS else [])
            for rule in PAIRING_RULES:
                for arm_a, arm_b in pairs_for_cat:
                    if rule == "all_ids":
                        rows_a = [r for r in sub if r["thinking_mode"] == mode]
                        rows_b = [r for r in sub if r["thinking_mode"] == mode]
                        ya = np.array([int(r[f"correct_allids_{arm_a}"]) for r in rows_a], dtype=int)
                        yb = np.array([int(r[f"correct_allids_{arm_b}"]) for r in rows_b], dtype=int)
                    else:
                        rows_a = [
                            r for r in sub
                            if int(r[f"finished_{arm_a}"]) == 1 and int(r[f"finished_{arm_b}"]) == 1
                        ]
                        rows_b = [
                            r for r in sub
                            if int(r[f"finished_{arm_b}"]) == 1 and int(r[f"finished_{arm_a}"]) == 1
                        ]
                        ya = np.array([int(r[f"correct_{arm_a}"]) for r in rows_a], dtype=int)
                        yb = np.array([int(r[f"correct_{arm_b}"]) for r in rows_b], dtype=int)

                    ids_a = [r["case_id"] for r in rows_a]
                    ids_b = [r["case_id"] for r in rows_b]
                    sg_ok = (
                        ids_a == ids_b
                        and all(r["thinking_mode"] == mode for r in rows_a)
                        and all("prereq" not in cid.lower() for cid in ids_a)
                    )
                    same_ground_checks.append(
                        {
                            "test": f"accuracy|{mode}|{cat}|{rule}|{arm_a} vs {arm_b}",
                            "same_ground_ok": sg_ok,
                            "n": len(ids_a),
                        }
                    )
                    assert sg_ok, f"Same-ground failure on accuracy {mode} {cat} {rule} {arm_a} vs {arm_b}"

                    n_paired = len(rows_a)
                    ca = int(ya.sum())
                    cb = int(yb.sum())
                    b_cnt = int(np.sum((ya == 1) & (yb == 0)))
                    c_cnt = int(np.sum((ya == 0) & (yb == 1)))
                    assert ca - cb == b_cnt - c_cnt
                    p_mcn = exact_mcnemar_p(b_cnt, c_cnt)
                    x_app = True if (arm_a == "S" and arm_b == "U") else (cat in X_FULL_SETS)

                    pair_label = f"{arm_a} vs {arm_b}"
                    acc_pair[(mode, cat, rule, pair_label)] = {
                        "thinking_mode": mode,
                        "scope": cat,
                        "pairing_rule": rule,
                        "arm_A": arm_a,
                        "arm_B": arm_b,
                        "pair": pair_label,
                        "x_applicable": x_app,
                        "official_settlement": False,
                        "n_total": n_total,
                        "n": n_paired,
                        "same_case_ids": sg_ok,
                        "correct_A": ca,
                        "correct_B": cb,
                        "acc_A_pct": 100.0 * ca / n_paired,
                        "acc_B_pct": 100.0 * cb / n_paired,
                        "delta_pp_A_minus_B": 100.0 * (ca - cb) / n_paired,
                        "discordant_A_correct_B_wrong": b_cnt,
                        "discordant_A_wrong_B_correct": c_cnt,
                        "discordant_total": b_cnt + c_cnt,
                        "p_two_sided": p_mcn,
                        "_source_lines": summarize_line_span([r["_csv_line"] for r in rows_a]),
                        "_case_ids": ids_a,
                    }

            # 3. Pairwise token-save tests (strictly both_finished)
            for arm_a, arm_b in pairs_for_cat:
                paired_rows = [
                    r for r in sub
                    if int(r[f"finished_{arm_a}"]) == 1 and int(r[f"finished_{arm_b}"]) == 1
                ]
                ids_paired = [r["case_id"] for r in paired_rows]
                sg_ok = (
                    len(ids_paired) > 0
                    and all(r["thinking_mode"] == mode for r in paired_rows)
                    and all("prereq" not in cid.lower() for cid in ids_paired)
                )
                same_ground_checks.append(
                    {
                        "test": f"tokens|{mode}|{cat}|both_finished|{arm_a} vs {arm_b}",
                        "same_ground_ok": sg_ok,
                        "n": len(ids_paired),
                    }
                )
                assert sg_ok

                ta = np.array([float(r[f"total_tokens_{arm_a}"]) for r in paired_rows], dtype=float)
                tb = np.array([float(r[f"total_tokens_{arm_b}"]) for r in paired_rows], dtype=float)
                ba = np.array([int(r[f"bills_{arm_a}"]) for r in paired_rows], dtype=int)
                bb = np.array([int(r[f"bills_{arm_b}"]) for r in paired_rows], dtype=int)

                n_paired = len(paired_rows)
                sum_a = int(np.sum(ta))
                sum_b = int(np.sum(tb))
                bills_a = int(np.sum(ba))
                bills_b = int(np.sum(bb))
                obs_save = 1.0 - (float(np.sum(ta)) / float(np.sum(tb)))
                saved_total = sum_b - sum_a
                saved_per_case = float(saved_total / n_paired)

                stream_id = f"{mode}|{cat}|{arm_a}|{arm_b}"
                if n_paired <= EXACT_PERM_MAX_N:
                    flips = ((np.arange(1 << n_paired)[:, None] >> np.arange(n_paired)[None, :]) & 1) == 1
                    perm_kind = f"exact_{1 << n_paired}_sign_flips"
                    perm_draws = 1 << n_paired
                    perm_ta = np.where(flips, tb[None, :], ta[None, :])
                    perm_tb = np.where(flips, ta[None, :], tb[None, :])
                    perm_saves = 1.0 - (perm_ta.sum(axis=1) / perm_tb.sum(axis=1))
                    exceed_cnt = int(np.sum(perm_saves >= obs_save - 1e-12))
                    p_perm = float(exceed_cnt / perm_draws)
                else:
                    rng_p = keyed_prng("perm", stream_id)
                    flips = rng_p.integers(0, 2, size=(B_PERM, n_paired)) == 1
                    perm_kind = f"monte_carlo_{B_PERM}"
                    perm_draws = B_PERM
                    perm_ta = np.where(flips, tb[None, :], ta[None, :])
                    perm_tb = np.where(flips, ta[None, :], tb[None, :])
                    perm_saves = 1.0 - (perm_ta.sum(axis=1) / perm_tb.sum(axis=1))
                    exceed_cnt = int(np.sum(perm_saves >= obs_save - 1e-12))
                    p_perm = float((1 + exceed_cnt) / (B_PERM + 1))

                rng_b = keyed_prng("boot", stream_id)
                boot_idx = rng_b.integers(0, n_paired, size=(B_BOOT, n_paired))
                boot_saves = 1.0 - (ta[boot_idx].sum(axis=1) / tb[boot_idx].sum(axis=1))
                lo95_one = float(np.quantile(boot_saves, 0.05))
                lo95_two = float(np.quantile(boot_saves, 0.025))
                hi95_two = float(np.quantile(boot_saves, 0.975))
                p_boot_gt0 = float((1 + int(np.sum(boot_saves <= 0.0))) / (B_BOOT + 1))

                # Also compute order-statistic test-inversion LB (index 499 of sorted 10,000) for audit note
                sorted_boot = np.sort(boot_saves)
                lo95_order_stat_499 = float(sorted_boot[499])

                case_saves_pct = 100.0 * (1.0 - ta / tb)
                diffs = tb - ta
                x_app = True if (arm_a == "S" and arm_b == "U") else (cat in X_FULL_SETS)
                pair_label = f"{arm_a} vs {arm_b}"
                line_span = summarize_line_span([r["_csv_line"] for r in paired_rows])

                tok_pair[(mode, cat, pair_label)] = {
                    "thinking_mode": mode,
                    "scope": cat,
                    "arm_A": arm_a,
                    "arm_B": arm_b,
                    "pair": pair_label,
                    "pairing_rule": "both_finished",
                    "same_case_ids": sg_ok,
                    "x_applicable": x_app,
                    "official_settlement": False,
                    "n_total": n_total,
                    "n": n_paired,
                    "sum_A": sum_a,
                    "sum_B": sum_b,
                    "sum_bills_A": bills_a,
                    "sum_bills_B": bills_b,
                    "saved_tokens_total": saved_total,
                    "saved_tok_per_case": saved_per_case,
                    "tok_per_case_A": float(sum_a / n_paired),
                    "tok_per_case_B": float(sum_b / n_paired),
                    "tok_per_bill_A": float(sum_a / bills_a) if bills_a else None,
                    "tok_per_bill_B": float(sum_b / bills_b) if bills_b else None,
                    "savings_point": obs_save,
                    "savings_point_pct": 100.0 * obs_save,
                    "median_case_savings_pct": float(np.median(case_saves_pct)),
                    "cases_saved": int(np.sum(diffs > 0)),
                    "cases_increased": int(np.sum(diffs < 0)),
                    "cases_tied": int(np.sum(diffs == 0)),
                    "perm_kind": perm_kind,
                    "perm_exceed_count": exceed_cnt,
                    "perm_draws": perm_draws,
                    "p_perm_one_sided_saving_gt_0": p_perm,
                    "boot_lower_95_one_sided": lo95_one,
                    "boot_lower_95_one_sided_pct": 100.0 * lo95_one,
                    "boot_ci95_two_sided_low": lo95_two,
                    "boot_ci95_two_sided_high": hi95_two,
                    "p_boot_one_sided_saving_gt_0": p_boot_gt0,
                    "_boot_sd_pct": float(100.0 * np.std(boot_saves, ddof=1)),
                    "_lo95_order_stat_499_pct": 100.0 * lo95_order_stat_499,
                    "_source_lines": line_span,
                    "_case_ids": ids_paired,
                }

                for thr in THRESHOLDS:
                    p_gt = float((1 + int(np.sum(boot_saves <= thr))) / (B_BOOT + 1))
                    p_lt = float((1 + int(np.sum(boot_saves >= thr))) / (B_BOOT + 1))
                    thr_pair[(mode, cat, pair_label, thr)] = {
                        "thinking_mode": mode,
                        "scope": cat,
                        "arm_A": arm_a,
                        "arm_B": arm_b,
                        "pair": pair_label,
                        "pairing_rule": "both_finished",
                        "same_case_ids": sg_ok,
                        "n_total": n_total,
                        "n": n_paired,
                        "savings_point_pct": 100.0 * obs_save,
                        "saved_tok_per_case": saved_per_case,
                        "tok_per_case_B": float(sum_b / n_paired),
                        "boot_lower_95_one_sided_pct": 100.0 * lo95_one,
                        "threshold": thr,
                        "threshold_pct": 100.0 * thr,
                        "p_one_sided_gt_threshold": p_gt,
                        "p_two_sided_equal_threshold": float(min(1.0, 2.0 * min(p_gt, p_lt))),
                        "boot_lower_95_one_sided_minus_threshold": float(lo95_one - thr),
                        "x_applicable": x_app,
                        "official_settlement": False,
                        "_source_lines": line_span,
                    }

            # 4. Multiplicative independence on memory_kv & memory_vector only
            if cat in X_FULL_SETS:
                four_rows = [
                    r for r in sub
                    if all(int(r[f"finished_{a}"]) == 1 for a in ARMS)
                ]
                sg_4 = (
                    len(four_rows) == n_total
                    and all(r["thinking_mode"] == mode for r in four_rows)
                    and all("prereq" not in r["case_id"].lower() for r in four_rows)
                )
                same_ground_checks.append(
                    {
                        "test": f"indep_tok|{mode}|{cat}|both_finished|4-arm",
                        "same_ground_ok": sg_4,
                        "n": len(four_rows),
                    }
                )
                assert sg_4

                n4 = len(four_rows)
                line_span_4 = summarize_line_span([r["_csv_line"] for r in four_rows])
                tok_arrs = {
                    a: np.array([float(r[f"total_tokens_{a}"]) for r in four_rows], dtype=float)
                    for a in ARMS
                }
                sums = {a: float(np.sum(tok_arrs[a])) for a in ARMS}
                log_inter_tok = (
                    math.log(sums["SX"]) + math.log(sums["U"]) - math.log(sums["S"]) - math.log(sums["X"])
                )
                pred_ratio_tok = (sums["S"] / sums["U"]) * (sums["X"] / sums["U"])

                rng_it = keyed_prng("indep_tok", f"{mode}|{cat}")
                idx_it = rng_it.integers(0, n4, size=(B_BOOT, n4))
                bs_sums = {a: tok_arrs[a][idx_it].sum(axis=1) for a in ARMS}
                boot_theta_tok = (
                    np.log(bs_sums["SX"]) + np.log(bs_sums["U"]) - np.log(bs_sums["S"]) - np.log(bs_sums["X"])
                )
                p_le0 = float((1 + int(np.sum(boot_theta_tok <= 0.0))) / (B_BOOT + 1))
                p_ge0 = float((1 + int(np.sum(boot_theta_tok >= 0.0))) / (B_BOOT + 1))
                p_ind_tok = float(min(1.0, 2.0 * min(p_le0, p_ge0)))

                ind_tok[(mode, cat)] = {
                    "thinking_mode": mode,
                    "scope": cat,
                    "pairing_rule": "both_finished",
                    "same_case_ids": True,
                    "official_settlement": False,
                    "n_total": n_total,
                    "n": n4,
                    "ratio_S_over_U": sums["S"] / sums["U"],
                    "ratio_X_over_U": sums["X"] / sums["U"],
                    "ratio_SX_over_U": sums["SX"] / sums["U"],
                    "predicted_ratio_SX_over_U_if_multiplicative": pred_ratio_tok,
                    "log_interaction": log_inter_tok,
                    "interaction_ratio_observed_over_predicted": math.exp(log_inter_tok),
                    "observed_SX_savings_pct": 100.0 * (1.0 - sums["SX"] / sums["U"]),
                    "predicted_SX_savings_pct_if_multiplicative": 100.0 * (1.0 - pred_ratio_tok),
                    "boot_log_interaction_ci95_low": float(np.quantile(boot_theta_tok, 0.025)),
                    "boot_log_interaction_ci95_high": float(np.quantile(boot_theta_tok, 0.975)),
                    "p_two_sided": p_ind_tok,
                    "_gate": "reject" if p_ind_tok < 0.05 else "retain",
                    "_source_lines": line_span_4,
                }

                for rule in PAIRING_RULES:
                    acc_rows = sub if rule == "all_ids" else four_rows
                    col_prefix = "correct_allids" if rule == "all_ids" else "correct"
                    y_arrs = {
                        a: np.array([float(r[f"{col_prefix}_{a}"]) for r in acc_rows], dtype=float)
                        for a in ARMS
                    }
                    n_ia = len(acc_rows)
                    counts = {a: int(np.sum(y_arrs[a])) for a in ARMS}
                    accs = {a: float(counts[a] / n_ia) for a in ARMS}
                    pred_acc_sx = (accs["S"] * accs["X"]) / accs["U"]
                    log_inter_acc = (
                        math.log(counts["SX"])
                        + math.log(counts["U"])
                        - math.log(counts["S"])
                        - math.log(counts["X"])
                    )
                    # Both memory_kv and memory_vector have 0 unfinished slots in both modes,
                    # so all_ids and both_finished data vectors are identical and use canonical key all_ids.
                    zero_skips = len(four_rows) == len(sub)
                    seed_rule = "all_ids" if zero_skips else rule
                    rng_ia = keyed_prng("indep_acc_mult", f"{mode}|{cat}|{seed_rule}")
                    idx_ia = rng_ia.integers(0, n_ia, size=(B_BOOT, n_ia))
                    bs_y = {a: y_arrs[a][idx_ia].sum(axis=1) for a in ARMS}
                    valid = (bs_y["U"] > 0) & (bs_y["S"] > 0) & (bs_y["X"] > 0) & (bs_y["SX"] > 0)
                    b_used = int(np.sum(valid))
                    boot_theta_acc = (
                        np.log(bs_y["SX"][valid])
                        + np.log(bs_y["U"][valid])
                        - np.log(bs_y["S"][valid])
                        - np.log(bs_y["X"][valid])
                    )
                    p_le0_a = float((1 + int(np.sum(boot_theta_acc <= 0.0))) / (b_used + 1))
                    p_ge0_a = float((1 + int(np.sum(boot_theta_acc >= 0.0))) / (b_used + 1))
                    p_ind_acc = float(min(1.0, 2.0 * min(p_le0_a, p_ge0_a)))

                    same_ground_checks.append(
                        {
                            "test": f"indep_acc|{mode}|{cat}|{rule}|4-arm",
                            "same_ground_ok": True,
                            "n": n_ia,
                        }
                    )

                    ind_acc[(mode, cat, rule)] = {
                        "thinking_mode": mode,
                        "scope": cat,
                        "pairing_rule": rule,
                        "same_case_ids": True,
                        "official_settlement": False,
                        "n_total": n_total,
                        "n": n_ia,
                        "correct_U": counts["U"],
                        "correct_S": counts["S"],
                        "correct_X": counts["X"],
                        "correct_SX": counts["SX"],
                        "acc_U": accs["U"],
                        "acc_S": accs["S"],
                        "acc_X": accs["X"],
                        "acc_SX": accs["SX"],
                        "predicted_acc_SX_if_multiplicative": pred_acc_sx,
                        "log_interaction": log_inter_acc,
                        "interaction_ratio_observed_over_predicted": math.exp(log_inter_acc),
                        "boot_log_interaction_ci95_low": float(np.quantile(boot_theta_acc, 0.025)),
                        "boot_log_interaction_ci95_high": float(np.quantile(boot_theta_acc, 0.975)),
                        "p_two_sided": p_ind_acc,
                        "boot_draws_used": b_used,
                        "_gate": "reject" if p_ind_acc < 0.05 else "retain",
                        "_source_lines": summarize_line_span([r["_csv_line"] for r in acc_rows]),
                    }

    return {
        "raw_acc": raw_acc,
        "acc_pair": acc_pair,
        "tok_pair": tok_pair,
        "thr_pair": thr_pair,
        "ind_tok": ind_tok,
        "ind_acc": ind_acc,
        "same_ground_checks": same_ground_checks,
    }


def extract_packet_from_html(html_path: Path) -> dict[str, Any]:
    html_text = html_path.read_text(encoding="utf-8")
    match = re.search(r'<script\s+type="application/json"\s+id="packet">(.*?)</script>', html_text, re.S)
    if not match:
        raise RuntimeError(f"Could not find <script id='packet'> in {html_path}")
    return json.loads(match.group(1))


CHROME_EXTRACTOR_JS = r"""
const { chromium } = require("playwright-core");
const fs = require("fs");

(async () => {
  const htmlFile = process.argv[2];
  const outputFile = process.argv[3];

  const browser = await chromium.launch({
    executablePath: "/usr/bin/google-chrome",
    args: ["--no-sandbox", "--disable-gpu"],
  });
  const page = await browser.newPage({ viewport: { width: 1680, height: 1050 } });
  const consoleErrors = [];
  page.on("pageerror", (err) => consoleErrors.push(String(err)));
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });

  await page.goto("file://" + htmlFile, { waitUntil: "load" });

  async function selectView(v) {
    await page.click(`.rail [data-view="${v}"]`);
  }
  async function selectFilter(act, val) {
    await page.click(`[data-act="${act}"][data-value="${val}"]`);
  }
  async function setToggle(act, desired) {
    const active = await page.$eval(`[data-act="${act}"]`, (el) => el.classList.contains("on"));
    if (active !== desired) {
      await page.click(`[data-act="${act}"]`);
    }
  }

  async function captureTableState() {
    return await page.evaluate(() => {
      const modeHeaders = Array.from(document.querySelectorAll("table.mx thead tr:first-child th:not(.l)"))
        .map((th) => th.textContent.trim());
      const subHeaders = Array.from(document.querySelectorAll("table.mx thead tr.sub2 th"))
        .map((th) => th.textContent.trim());
      const footer = document.querySelector(".panel .pf")
        ? document.querySelector(".panel .pf").textContent.trim()
        : "";
      const rows = Array.from(document.querySelectorAll("table.mx tbody tr")).map((tr) => {
        const tds = Array.from(tr.querySelectorAll("td"));
        return {
          set: tds[0].textContent.trim(),
          cells: tds.slice(1).map((td) => {
            const subnEl = td.querySelector(".subn");
            const pEl = td.querySelector(".p");
            let rawText = td.textContent.trim();
            let mainText = rawText;
            if (subnEl) {
              const badgeTxt = subnEl.textContent.trim();
              if (mainText.startsWith(badgeTxt)) {
                mainText = mainText.slice(badgeTxt.length).trim();
              }
            }
            return {
              fullText: rawText,
              mainText,
              pText: pEl ? pEl.textContent.trim() : null,
              badgeText: subnEl ? subnEl.textContent.trim() : null,
              isNa: td.classList.contains("na"),
              isSig: td.classList.contains("sig"),
              tooltip: td.getAttribute("title") || "",
            };
          }),
        };
      });
      return { modeHeaders, subHeaders, footer, rows };
    });
  }

  const extracted = {
    consoleErrors,
    overview: {},
    methodsText: "",
    results: {},
    indep: {},
    svx: {},
  };

  for (const m of ["on", "off", "side"]) {
    await selectView("overview");
    await selectFilter("mode", m);
    extracted.overview[m] = await page.evaluate(() => {
      return Array.from(document.querySelectorAll(".ovgrid .card")).map((c) => ({
        k: c.querySelector(".k").textContent.trim(),
        v: c.querySelector(".v").textContent.trim(),
        s: c.querySelector(".s").textContent.trim(),
      }));
    });
  }

  await selectView("methods");
  extracted.methodsText = await page.evaluate(() => document.querySelector(".methods").innerText);

  for (const m of ["on", "off", "side"]) {
    for (const p of ["auto", "all_ids", "both_finished"]) {
      await selectView("indep");
      await selectFilter("mode", m);
      await selectFilter("pair", p);
      extracted.indep[`${m}|${p}`] = await captureTableState();

      for (const tv of ["summary", "thresholds"]) {
        await selectView("svx");
        await selectFilter("mode", m);
        await selectFilter("pair", p);
        await selectFilter("tokview", tv);
        extracted.svx[`${m}|${p}|${tv}`] = await captureTableState();

        await selectView("results");
        await selectFilter("mode", m);
        await selectFilter("pair", p);
        await selectFilter("tokview", tv);
        for (const exX of [false, true]) {
          for (const exSX of [false, true]) {
            await setToggle("expX", exX);
            await setToggle("expSX", exSX);
            extracted.results[`${m}|${p}|${tv}|X=${exX ? 1 : 0}|SX=${exSX ? 1 : 0}`] = await captureTableState();
          }
        }
      }
    }
  }

  await browser.close();
  fs.writeFileSync(outputFile, JSON.stringify(extracted));
})();
"""


def extract_rendered_dom(html_path: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmpdir:
        js_file = Path(tmpdir) / "extract_dom.js"
        out_file = Path(tmpdir) / "dom_dump.json"
        js_file.write_text(CHROME_EXTRACTOR_JS, encoding="utf-8")
        subprocess.run(
            ["node", str(js_file), str(html_path.resolve()), str(out_file)],
            check=True,
        )
        return json.loads(out_file.read_text(encoding="utf-8"))


def floats_match(a: Any, b: Any, tol: float = 1e-12) -> tuple[bool, float]:
    if a is None and b is None:
        return True, 0.0
    if isinstance(a, bool) or isinstance(b, bool):
        ok = (a is b)
        return ok, 0.0 if ok else 1.0
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        diff = abs(float(a) - float(b))
        return diff <= tol, diff
    ok = (a == b)
    return ok, 0.0 if ok else 1.0


def verify_tooltip_same_ground(tooltip: str, mode: str, n_paired: int, n_total: int, rule: str) -> bool:
    expected_mode = f"thinking-{mode}"
    expected_n = f"n = {n_paired}/{n_total} same case_ids" if n_paired != n_total else f"n = {n_paired} same case_ids"
    expected_rule = f"pairing = {rule}"
    return (expected_mode in tooltip) and (expected_n in tooltip) and (expected_rule in tooltip)


def audit_everything() -> int:
    # Step 0: Check SHA-256 hashes at the start
    start_dash_sha = sha256_digest(DASHBOARD_HTML)
    start_csv_sha = sha256_digest(RAW_CSV)
    if start_dash_sha != EXPECTED_DASHBOARD_SHA256:
        print(f"FATAL: dashboard.html SHA-256 mismatch at start: {start_dash_sha}", file=sys.stderr)
        return 2
    if start_csv_sha != EXPECTED_RAW_CSV_SHA256:
        print(f"FATAL: per_case_accuracy_tokens.csv SHA-256 mismatch at start: {start_csv_sha}", file=sys.stderr)
        return 2

    rows, csv_audit = load_and_audit_raw_csv(RAW_CSV)
    recomp = recompute_all_from_csv(rows)
    packet = extract_packet_from_html(DASHBOARD_HTML)
    dom = extract_rendered_dom(DASHBOARD_HTML)

    checked_records: list[dict[str, Any]] = []
    mismatches: list[dict[str, Any]] = []

    def record_check(
        layer: str,
        view: str,
        mode: str,
        category: str,
        pairing_rule: str,
        comparison_or_arm: str,
        metric: str,
        same_ground_verified: bool,
        paired_n: int | str,
        source_csv_rows: str,
        displayed: Any,
        recomputed: Any,
        displayed_raw_float: Any = "",
        recomputed_raw_float: Any = "",
        abs_diff: float = 0.0,
        matched: bool = True,
        dom_states_checked: int = 0,
        notes: str = "",
    ) -> None:
        cid = f"CHK-{len(checked_records) + 1:05d}"
        rec = {
            "check_id": cid,
            "layer": layer,
            "view": view,
            "thinking_mode": mode,
            "category": category,
            "pairing_rule": pairing_rule,
            "comparison_or_arm": comparison_or_arm,
            "metric": metric,
            "same_ground_verified": same_ground_verified,
            "paired_n": paired_n,
            "source_csv_rows": source_csv_rows,
            "displayed": str(displayed),
            "recomputed": str(recomputed),
            "displayed_raw_float": "" if displayed_raw_float == "" or displayed_raw_float is None else f"{float(displayed_raw_float):.15g}",
            "recomputed_raw_float": "" if recomputed_raw_float == "" or recomputed_raw_float is None else f"{float(recomputed_raw_float):.15g}",
            "abs_diff": f"{abs_diff:.3e}" if abs_diff > 0 else "0",
            "dom_states_verified": dom_states_checked,
            "status": "MATCH" if matched else "MISMATCH",
            "notes": notes,
        }
        checked_records.append(rec)
        if not matched:
            mismatches.append(rec)

    # -------------------------------------------------------------------------
    # A. Top-level packet metadata & official_settlement audit
    # -------------------------------------------------------------------------
    meta_checks = [
        ("official_settlement", packet.get("official_settlement"), False, "Top-level official_settlement must stay false"),
        ("raw_csv_sha256", packet.get("raw_csv_sha256"), EXPECTED_RAW_CSV_SHA256, "Embedded raw CSV SHA-256"),
        ("seed", packet.get("seed"), SEED, "Locked PRNG seed"),
        ("b_boot", packet.get("b_boot"), B_BOOT, "Bootstrap draws B"),
        ("b_perm", packet.get("b_perm"), B_PERM, "Permutation draws B"),
        ("cats_count", len(packet.get("cats", [])), 14, "14 scoring sets in catalog order"),
        ("x_full_sets", ",".join(packet.get("x_full_sets", [])), "memory_kv,memory_vector", "100% X-cue sets"),
        ("default_pairing_on", packet.get("default_pairing", {}).get("on"), "all_ids", "Thinking-on default pairing"),
        ("default_pairing_off", packet.get("default_pairing", {}).get("off"), "both_finished", "Thinking-off default pairing"),
        (
            "off_memory_rec_sum_both_finished_n",
            packet.get("same_ground_rule", {}).get("off_memory_rec_sum_both_finished_n"),
            125,
            "U-finished paired count on off memory_rec_sum",
        ),
    ]
    for m_name, disp_v, exp_v, note in meta_checks:
        ok, diff = floats_match(disp_v, exp_v)
        record_check(
            layer="embedded_packet_meta",
            view="packet_header",
            mode="global",
            category="all",
            pairing_rule="n/a",
            comparison_or_arm="meta",
            metric=m_name,
            same_ground_verified=True,
            paired_n=3127,
            source_csv_rows="CSV lines 2-6255 (6254 rows)",
            displayed=disp_v,
            recomputed=exp_v,
            abs_diff=diff,
            matched=ok,
            notes=note,
        )

    # -------------------------------------------------------------------------
    # B. Embedded #packet datasets field-by-field audit (all 9 datasets, 596 rows)
    # -------------------------------------------------------------------------
    ds = packet["datasets"]

    # 1. raw_accuracy (56 records)
    raw_fields = [
        "official_settlement", "n_total", "x_cue_present_cases", "x_cue_present_pct",
        "x_full_application", "n_U", "correct_U", "acc_U_pct",
        "n_S", "correct_S", "acc_S_pct", "n_X", "correct_X", "acc_X_pct",
        "n_SX", "correct_SX", "acc_SX_pct",
    ]
    assert len(ds["raw_accuracy"]["records"]) == len(recomp["raw_acc"]) == 56
    for r in ds["raw_accuracy"]["records"]:
        k = (r["thinking_mode"], r["scope"], r["pairing_rule"])
        gt = recomp["raw_acc"][k]
        for fld in raw_fields:
            dv, gv = r[fld], gt[fld]
            ok, diff = floats_match(dv, gv)
            arm_tag = "all_arms"
            for a in ARMS:
                if fld.endswith(f"_{a}") or fld.endswith(f"_{a}_pct"):
                    arm_tag = a
                    break
            src_lines = gt["_arm_lines"][arm_tag] if arm_tag in ARMS else gt["_source_lines_all"]
            p_n = gt[f"n_{arm_tag}"] if arm_tag in ARMS else gt["n_U"]
            is_num = isinstance(dv, (int, float)) and not isinstance(dv, bool)
            record_check(
                layer="embedded_packet",
                view="DS.raw_accuracy",
                mode=k[0],
                category=k[1],
                pairing_rule=k[2],
                comparison_or_arm=arm_tag,
                metric=fld,
                same_ground_verified=True,
                paired_n=p_n,
                source_csv_rows=src_lines,
                displayed=dv,
                recomputed=gv,
                displayed_raw_float=dv if is_num else "",
                recomputed_raw_float=gv if is_num else "",
                abs_diff=diff,
                matched=ok,
                notes="UI masked NA" if (arm_tag in ("X", "SX") and k[1] not in X_FULL_SETS) else "",
            )

    # 2. accuracy_vs_control (168) and s_vs_x_accuracy (8)
    acc_fields = [
        "official_settlement", "x_applicable", "same_case_ids", "n_total", "n",
        "correct_A", "correct_B", "acc_A_pct", "acc_B_pct", "delta_pp_A_minus_B",
        "discordant_A_correct_B_wrong", "discordant_A_wrong_B_correct", "discordant_total",
        "p_two_sided",
    ]
    for ds_name, expected_len in [("accuracy_vs_control", 168), ("s_vs_x_accuracy", 8)]:
        recs = ds[ds_name]["records"]
        assert len(recs) == expected_len
        for r in recs:
            k = (r["thinking_mode"], r["scope"], r["pairing_rule"], r["pair"])
            gt = recomp["acc_pair"][k]
            for fld in acc_fields:
                dv, gv = r[fld], gt[fld]
                ok, diff = floats_match(dv, gv)
                is_num = isinstance(dv, (int, float)) and not isinstance(dv, bool)
                record_check(
                    layer="embedded_packet",
                    view=f"DS.{ds_name}",
                    mode=k[0],
                    category=k[1],
                    pairing_rule=k[2],
                    comparison_or_arm=k[3],
                    metric=fld,
                    same_ground_verified=gt["same_case_ids"],
                    paired_n=gt["n"],
                    source_csv_rows=gt["_source_lines"],
                    displayed=dv,
                    recomputed=gv,
                    displayed_raw_float=dv if is_num else "",
                    recomputed_raw_float=gv if is_num else "",
                    abs_diff=diff,
                    matched=ok,
                    notes="UI masked NA" if not gt["x_applicable"] else "",
                )

    # 3. token_vs_control (84) and s_vs_x_tokens (4)
    tok_fields = [
        "official_settlement", "pairing_rule", "same_case_ids", "x_applicable",
        "n_total", "n", "sum_A", "sum_B", "sum_bills_A", "sum_bills_B",
        "saved_tokens_total", "saved_tok_per_case", "tok_per_case_A", "tok_per_case_B",
        "tok_per_bill_A", "tok_per_bill_B", "savings_point", "savings_point_pct",
        "median_case_savings_pct", "cases_saved", "cases_increased", "cases_tied",
        "perm_kind", "perm_exceed_count", "perm_draws", "p_perm_one_sided_saving_gt_0",
        "boot_lower_95_one_sided", "boot_lower_95_one_sided_pct",
        "boot_ci95_two_sided_low", "boot_ci95_two_sided_high", "p_boot_one_sided_saving_gt_0",
    ]
    for ds_name, expected_len in [("token_vs_control", 84), ("s_vs_x_tokens", 4)]:
        recs = ds[ds_name]["records"]
        assert len(recs) == expected_len
        for r in recs:
            k = (r["thinking_mode"], r["scope"], r["pair"])
            gt = recomp["tok_pair"][k]
            for fld in tok_fields:
                dv, gv = r[fld], gt[fld]
                ok, diff = floats_match(dv, gv)
                is_num = isinstance(dv, (int, float)) and not isinstance(dv, bool)
                record_check(
                    layer="embedded_packet",
                    view=f"DS.{ds_name}",
                    mode=k[0],
                    category=k[1],
                    pairing_rule="both_finished",
                    comparison_or_arm=k[2],
                    metric=fld,
                    same_ground_verified=gt["same_case_ids"],
                    paired_n=gt["n"],
                    source_csv_rows=gt["_source_lines"],
                    displayed=dv,
                    recomputed=gv,
                    displayed_raw_float=dv if is_num else "",
                    recomputed_raw_float=gv if is_num else "",
                    abs_diff=diff,
                    matched=ok,
                    notes="UI masked NA" if not gt["x_applicable"] else "",
                )

    # 4. token_threshold_tests (252) and s_vs_x_token_thresholds (12)
    thr_fields = [
        "official_settlement", "pairing_rule", "same_case_ids", "x_applicable",
        "n_total", "n", "savings_point_pct", "saved_tok_per_case", "tok_per_case_B",
        "boot_lower_95_one_sided_pct", "threshold", "threshold_pct",
        "p_one_sided_gt_threshold", "p_two_sided_equal_threshold",
        "boot_lower_95_one_sided_minus_threshold",
    ]
    for ds_name, expected_len in [("token_threshold_tests", 252), ("s_vs_x_token_thresholds", 12)]:
        recs = ds[ds_name]["records"]
        assert len(recs) == expected_len
        for r in recs:
            thr_val = round(float(r["threshold"]), 2)
            k = (r["thinking_mode"], r["scope"], r["pair"], thr_val)
            gt = recomp["thr_pair"][k]
            for fld in thr_fields:
                dv, gv = r[fld], gt[fld]
                ok, diff = floats_match(dv, gv)
                is_num = isinstance(dv, (int, float)) and not isinstance(dv, bool)
                record_check(
                    layer="embedded_packet",
                    view=f"DS.{ds_name}",
                    mode=k[0],
                    category=k[1],
                    pairing_rule="both_finished",
                    comparison_or_arm=f"{k[2]} (>{int(thr_val * 100)}%)",
                    metric=fld,
                    same_ground_verified=gt["same_case_ids"],
                    paired_n=gt["n"],
                    source_csv_rows=gt["_source_lines"],
                    displayed=dv,
                    recomputed=gv,
                    displayed_raw_float=dv if is_num else "",
                    recomputed_raw_float=gv if is_num else "",
                    abs_diff=diff,
                    matched=ok,
                    notes="UI masked NA" if not gt["x_applicable"] else "",
                )

    # 5. independence_tokens (4)
    ind_tok_fields = [
        "official_settlement", "pairing_rule", "same_case_ids", "n_total", "n",
        "ratio_S_over_U", "ratio_X_over_U", "ratio_SX_over_U",
        "predicted_ratio_SX_over_U_if_multiplicative", "log_interaction",
        "interaction_ratio_observed_over_predicted", "observed_SX_savings_pct",
        "predicted_SX_savings_pct_if_multiplicative",
        "boot_log_interaction_ci95_low", "boot_log_interaction_ci95_high", "p_two_sided",
    ]
    assert len(ds["independence_tokens"]["records"]) == 4
    for r in ds["independence_tokens"]["records"]:
        k = (r["thinking_mode"], r["scope"])
        gt = recomp["ind_tok"][k]
        for fld in ind_tok_fields:
            dv, gv = r[fld], gt[fld]
            ok, diff = floats_match(dv, gv)
            is_num = isinstance(dv, (int, float)) and not isinstance(dv, bool)
            record_check(
                layer="embedded_packet",
                view="DS.independence_tokens",
                mode=k[0],
                category=k[1],
                pairing_rule="both_finished",
                comparison_or_arm="S×X = SX (tokens)",
                metric=fld,
                same_ground_verified=True,
                paired_n=gt["n"],
                source_csv_rows=gt["_source_lines"],
                displayed=dv,
                recomputed=gv,
                displayed_raw_float=dv if is_num else "",
                recomputed_raw_float=gv if is_num else "",
                abs_diff=diff,
                matched=ok,
            )

    # 6. independence_accuracy_multiplicative (8)
    ind_acc_fields = [
        "official_settlement", "pairing_rule", "same_case_ids", "n_total", "n",
        "correct_U", "correct_S", "correct_X", "correct_SX",
        "acc_U", "acc_S", "acc_X", "acc_SX", "predicted_acc_SX_if_multiplicative",
        "log_interaction", "interaction_ratio_observed_over_predicted",
        "boot_log_interaction_ci95_low", "boot_log_interaction_ci95_high",
        "p_two_sided", "boot_draws_used",
    ]
    assert len(ds["independence_accuracy_multiplicative"]["records"]) == 8
    for r in ds["independence_accuracy_multiplicative"]["records"]:
        k = (r["thinking_mode"], r["scope"], r["pairing_rule"])
        gt = recomp["ind_acc"][k]
        for fld in ind_acc_fields:
            dv, gv = r[fld], gt[fld]
            ok, diff = floats_match(dv, gv)
            is_num = isinstance(dv, (int, float)) and not isinstance(dv, bool)
            record_check(
                layer="embedded_packet",
                view="DS.independence_accuracy_multiplicative",
                mode=k[0],
                category=k[1],
                pairing_rule=k[2],
                comparison_or_arm="S×X = SX (accuracy)",
                metric=fld,
                same_ground_verified=True,
                paired_n=gt["n"],
                source_csv_rows=gt["_source_lines"],
                displayed=dv,
                recomputed=gv,
                displayed_raw_float=dv if is_num else "",
                recomputed_raw_float=gv if is_num else "",
                abs_diff=diff,
                matched=ok,
            )

    # -------------------------------------------------------------------------
    # C. Headless Chrome Rendered DOM Audit across ALL 103 interactive states
    # -------------------------------------------------------------------------
    assert dom["consoleErrors"] == [], f"Console/page errors in Chrome: {dom['consoleErrors']}"

    # Track canonical displayed figures and verify every state rendering them is 100% consistent
    canonical_ui: dict[tuple[str, ...], dict[str, Any]] = {}
    total_dom_cells_checked = 0
    total_dom_numeric_cells = 0
    total_dom_na_cells = 0
    total_dom_pvalue_tooltips_checked = 0
    dom_cell_mismatches = 0

    def register_dom_cell(
        canonical_key: tuple[str, ...],
        view_name: str,
        mode: str,
        cat: str,
        rule: str,
        comp: str,
        metric_name: str,
        sg_ok: bool,
        paired_n: int,
        src_rows: str,
        disp_str: str,
        exp_str: str,
        disp_float: Any = "",
        exp_float: Any = "",
        cell_matched: bool = True,
        note: str = "",
    ) -> None:
        nonlocal dom_cell_mismatches
        if not cell_matched:
            dom_cell_mismatches += 1
        if canonical_key not in canonical_ui:
            canonical_ui[canonical_key] = {
                "view": view_name,
                "mode": mode,
                "cat": cat,
                "rule": rule,
                "comp": comp,
                "metric": metric_name,
                "sg_ok": sg_ok,
                "paired_n": paired_n,
                "src_rows": src_rows,
                "disp_str": disp_str,
                "exp_str": exp_str,
                "disp_float": disp_float,
                "exp_float": exp_float,
                "matched": cell_matched,
                "states_count": 1,
                "note": note,
            }
        else:
            entry = canonical_ui[canonical_key]
            entry["states_count"] += 1
            if entry["disp_str"] != disp_str or not cell_matched:
                entry["matched"] = False
                entry["disp_str"] = f"{entry['disp_str']} vs {disp_str}"

    # C1. Results view (72 states)
    for state_key, table in dom["results"].items():
        parts = state_key.split("|")
        m_sel, p_sel, tv_sel = parts[0], parts[1], parts[2]
        ex_x = parts[3] == "X=1"
        ex_sx = parts[4] == "SX=1"
        modes_shown = ["on", "off"] if m_sel == "side" else [m_sel]
        eds_shown = ["S"] + (["X"] if ex_x else []) + (["SX"] if ex_sx else [])

        assert len(table["rows"]) == 14
        for row_idx, r_dom in enumerate(table["rows"]):
            cat = CATALOG_SETS[row_idx]
            assert r_dom["set"] == cat
            c_ptr = 0
            x_ok = cat in X_FULL_SETS

            for m in modes_shown:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                raw_gt = recomp["raw_acc"][(m, cat, rule)]

                # 1) Row n cell
                cell_n = r_dom["cells"][c_ptr]
                c_ptr += 1
                total_dom_cells_checked += 1
                total_dom_numeric_cells += 1
                exp_n_str = str(raw_gt["n_U"])
                tip_n_ok = verify_tooltip_same_ground(cell_n["tooltip"], m, raw_gt["n_U"], raw_gt["n_total"], rule)
                ok_n = (cell_n["mainText"] == exp_n_str) and (not cell_n["isNa"]) and tip_n_ok
                register_dom_cell(
                    ("Results", m, cat, rule, "row_n", "displayed_n"),
                    "Results", m, cat, rule, "paired_basis", "displayed_n",
                    tip_n_ok, raw_gt["n_U"], raw_gt["_arm_lines"]["U"],
                    cell_n["mainText"], exp_n_str, raw_gt["n_U"], raw_gt["n_U"], ok_n,
                )

                # 2) Control U raw accuracy
                cell_u = r_dom["cells"][c_ptr]
                c_ptr += 1
                total_dom_cells_checked += 1
                total_dom_numeric_cells += 1
                exp_u_str = ui_fmt_pct(raw_gt["acc_U_pct"])
                tip_u_ok = verify_tooltip_same_ground(cell_u["tooltip"], m, raw_gt["n_U"], raw_gt["n_total"], rule)
                ok_u = (cell_u["mainText"] == exp_u_str) and (not cell_u["isNa"]) and tip_u_ok
                register_dom_cell(
                    ("Results", m, cat, rule, "U", "raw_acc_pct"),
                    "Results", m, cat, rule, "U", "raw_acc_pct",
                    tip_u_ok, raw_gt["n_U"], raw_gt["_arm_lines"]["U"],
                    cell_u["mainText"], exp_u_str, "", raw_gt["acc_U_pct"], ok_u,
                )

                # 3) Editor raw accuracies (S, [X], [SX])
                for ed in eds_shown:
                    cell_e = r_dom["cells"][c_ptr]
                    c_ptr += 1
                    total_dom_cells_checked += 1
                    if ed in ("X", "SX") and not x_ok:
                        total_dom_na_cells += 1
                        ok_na = cell_e["isNa"] and (cell_e["mainText"] == "")
                        register_dom_cell(
                            ("Results", m, cat, rule, ed, "raw_acc_pct_NA"),
                            "Results", m, cat, rule, ed, "raw_acc_pct",
                            True, raw_gt[f"n_{ed}"], raw_gt["_arm_lines"][ed],
                            "NA" if cell_e["isNa"] else cell_e["mainText"], "NA", "", "", ok_na,
                            note=f"Masked diagonal NA (X cue {raw_gt['x_cue_present_cases']}/{raw_gt['n_total']})",
                        )
                    else:
                        total_dom_numeric_cells += 1
                        exp_e_str = ui_fmt_pct(raw_gt[f"acc_{ed}_pct"])
                        tip_e_ok = verify_tooltip_same_ground(
                            cell_e["tooltip"], m, raw_gt[f"n_{ed}"], raw_gt["n_total"], rule
                        )
                        # Same-ground invariant: displayed editor accuracy uses identical case_ids as U on this row
                        same_ids_as_u = raw_gt["_arm_case_ids"][ed] == raw_gt["_arm_case_ids"]["U"]
                        ok_e = (cell_e["mainText"] == exp_e_str) and (not cell_e["isNa"]) and tip_e_ok and same_ids_as_u
                        register_dom_cell(
                            ("Results", m, cat, rule, ed, "raw_acc_pct"),
                            "Results", m, cat, rule, ed, "raw_acc_pct",
                            tip_e_ok and same_ids_as_u, raw_gt[f"n_{ed}"], raw_gt["_arm_lines"][ed],
                            cell_e["mainText"], exp_e_str, "", raw_gt[f"acc_{ed}_pct"], ok_e,
                        )

                # 4) Accuracy McNemar p-values vs U
                for ed in eds_shown:
                    cell_ap = r_dom["cells"][c_ptr]
                    c_ptr += 1
                    total_dom_cells_checked += 1
                    pair_lbl = f"{ed} vs U"
                    acc_gt = recomp["acc_pair"][(m, cat, rule, pair_lbl)]
                    if ed in ("X", "SX") and not x_ok:
                        total_dom_na_cells += 1
                        ok_na = cell_ap["isNa"] and (cell_ap["mainText"] == "")
                        register_dom_cell(
                            ("Results", m, cat, rule, pair_lbl, "mcnemar_p_NA"),
                            "Results", m, cat, rule, pair_lbl, "mcnemar_p_two_sided",
                            True, acc_gt["n"], acc_gt["_source_lines"],
                            "NA" if cell_ap["isNa"] else cell_ap["mainText"], "NA", "", "", ok_na,
                            note="Masked diagonal NA",
                        )
                    else:
                        total_dom_numeric_cells += 1
                        total_dom_pvalue_tooltips_checked += 1
                        exp_p_str = ui_fmt_p(acc_gt["p_two_sided"])
                        exp_sig = acc_gt["p_two_sided"] < 0.05
                        tip_ok = verify_tooltip_same_ground(
                            cell_ap["tooltip"], m, acc_gt["n"], acc_gt["n_total"], rule
                        ) and (pair_lbl in cell_ap["tooltip"])
                        ok_ap = (
                            (cell_ap["pText"] == exp_p_str)
                            and (cell_ap["isSig"] == exp_sig)
                            and (not cell_ap["isNa"])
                            and tip_ok
                            and acc_gt["same_case_ids"]
                        )
                        register_dom_cell(
                            ("Results", m, cat, rule, pair_lbl, "mcnemar_p_two_sided"),
                            "Results", m, cat, rule, pair_lbl, "mcnemar_p_two_sided",
                            tip_ok and acc_gt["same_case_ids"], acc_gt["n"], acc_gt["_source_lines"],
                            cell_ap["pText"] or cell_ap["mainText"], exp_p_str,
                            "", acc_gt["p_two_sided"], ok_ap,
                        )

                # 5) Token-save blocks (4 cells per visible editor)
                for ed in eds_shown:
                    pair_lbl = f"{ed} vs U"
                    tok_gt = recomp["tok_pair"][(m, cat, pair_lbl)]
                    if ed in ("X", "SX") and not x_ok:
                        for sub_idx in range(4):
                            cell_tk = r_dom["cells"][c_ptr]
                            c_ptr += 1
                            total_dom_cells_checked += 1
                            total_dom_na_cells += 1
                            ok_na = cell_tk["isNa"] and (cell_tk["mainText"] == "")
                            register_dom_cell(
                                ("Results", m, cat, "both_finished", pair_lbl, f"tok_NA_{tv_sel}_{sub_idx}"),
                                "Results", m, cat, "both_finished", pair_lbl, f"token_{tv_sel}_col{sub_idx + 1}",
                                True, tok_gt["n"], tok_gt["_source_lines"],
                                "NA" if cell_tk["isNa"] else cell_tk["mainText"], "NA", "", "", ok_na,
                                note="Masked diagonal NA",
                            )
                        continue

                    exp_badge = f"n={tok_gt['n']}" if tok_gt["n"] != raw_gt["n_U"] else None

                    if tv_sel == "summary":
                        c_save, c_tokc, c_lb, c_perm = r_dom["cells"][c_ptr : c_ptr + 4]
                        c_ptr += 4
                        total_dom_cells_checked += 4
                        total_dom_numeric_cells += 4
                        total_dom_pvalue_tooltips_checked += 1

                        exp_save = ui_fmt_signed_pct(tok_gt["savings_point_pct"], 1)
                        exp_tokc = ui_fmt_signed_tok(tok_gt["saved_tok_per_case"])
                        exp_lb = ui_fmt_signed_pct(tok_gt["boot_lower_95_one_sided_pct"], 1)
                        exp_pp = ui_fmt_p(tok_gt["p_perm_one_sided_saving_gt_0"])
                        exp_sig = tok_gt["p_perm_one_sided_saving_gt_0"] < 0.05

                        tip_tok_ok = verify_tooltip_same_ground(
                            c_perm["tooltip"], m, tok_gt["n"], tok_gt["n_total"], "both_finished"
                        ) and (pair_lbl in c_perm["tooltip"])
                        badge_ok = c_save["badgeText"] == exp_badge

                        register_dom_cell(
                            ("Results", m, cat, "both_finished", pair_lbl, f"token_save_pct|acc={rule}"),
                            "Results", m, cat, "both_finished", pair_lbl, "token_Save_pct",
                            tok_gt["same_case_ids"], tok_gt["n"], tok_gt["_source_lines"],
                            c_save["mainText"], exp_save, "", tok_gt["savings_point_pct"],
                            (c_save["mainText"] == exp_save) and badge_ok,
                            note=f"Inline badge {c_save['badgeText']}" if exp_badge else "",
                        )
                        register_dom_cell(
                            ("Results", m, cat, "both_finished", pair_lbl, "saved_tok_per_case"),
                            "Results", m, cat, "both_finished", pair_lbl, "token_Tok_per_case",
                            tok_gt["same_case_ids"], tok_gt["n"], tok_gt["_source_lines"],
                            c_tokc["mainText"], exp_tokc, "", tok_gt["saved_tok_per_case"],
                            c_tokc["mainText"] == exp_tokc,
                        )
                        register_dom_cell(
                            ("Results", m, cat, "both_finished", pair_lbl, "boot_lb_at_p05"),
                            "Results", m, cat, "both_finished", pair_lbl, "token_at_p0.05_pct",
                            tok_gt["same_case_ids"], tok_gt["n"], tok_gt["_source_lines"],
                            c_lb["mainText"], exp_lb, "", tok_gt["boot_lower_95_one_sided_pct"],
                            c_lb["mainText"] == exp_lb,
                        )
                        register_dom_cell(
                            ("Results", m, cat, "both_finished", pair_lbl, "perm_p_gt_0"),
                            "Results", m, cat, "both_finished", pair_lbl, "token_p_gt_0pct",
                            tip_tok_ok and tok_gt["same_case_ids"], tok_gt["n"], tok_gt["_source_lines"],
                            c_perm["pText"] or c_perm["mainText"], exp_pp,
                            "", tok_gt["p_perm_one_sided_saving_gt_0"],
                            (c_perm["pText"] == exp_pp) and (c_perm["isSig"] == exp_sig) and tip_tok_ok,
                        )
                    else:
                        # Thresholds view: 10% | 15% | 20% | @ p=0.05
                        for ti, thr in enumerate(THRESHOLDS):
                            c_th = r_dom["cells"][c_ptr]
                            c_ptr += 1
                            total_dom_cells_checked += 1
                            total_dom_numeric_cells += 1
                            total_dom_pvalue_tooltips_checked += 1
                            th_gt = recomp["thr_pair"][(m, cat, pair_lbl, thr)]
                            exp_tp = ui_fmt_p(th_gt["p_one_sided_gt_threshold"])
                            exp_sig = th_gt["p_one_sided_gt_threshold"] < 0.05
                            tip_th_ok = verify_tooltip_same_ground(
                                c_th["tooltip"], m, th_gt["n"], th_gt["n_total"], "both_finished"
                            ) and (pair_lbl in c_th["tooltip"])
                            badge_ok = (c_th["badgeText"] == exp_badge) if ti == 0 else (c_th["badgeText"] is None)
                            thr_label = f"token_p_gt_{int(thr * 100)}pct" + (f"|acc={rule}" if ti == 0 and exp_badge else "")
                            register_dom_cell(
                                ("Results", m, cat, "both_finished", pair_lbl, thr_label),
                                "Results", m, cat, "both_finished", pair_lbl, f"token_p_gt_{int(thr * 100)}pct",
                                tip_th_ok and th_gt["same_case_ids"], th_gt["n"], th_gt["_source_lines"],
                                c_th["pText"] or c_th["mainText"], exp_tp,
                                "", th_gt["p_one_sided_gt_threshold"],
                                (c_th["pText"] == exp_tp) and (c_th["isSig"] == exp_sig) and tip_th_ok and badge_ok,
                                note=f"Inline badge {c_th['badgeText']}" if (ti == 0 and exp_badge) else "",
                            )
                        c_lb = r_dom["cells"][c_ptr]
                        c_ptr += 1
                        total_dom_cells_checked += 1
                        total_dom_numeric_cells += 1
                        exp_lb = ui_fmt_signed_pct(tok_gt["boot_lower_95_one_sided_pct"], 1)
                        register_dom_cell(
                            ("Results", m, cat, "both_finished", pair_lbl, "boot_lb_at_p05"),
                            "Results", m, cat, "both_finished", pair_lbl, "token_at_p0.05_pct",
                            tok_gt["same_case_ids"], tok_gt["n"], tok_gt["_source_lines"],
                            c_lb["mainText"], exp_lb, "", tok_gt["boot_lower_95_one_sided_pct"],
                            c_lb["mainText"] == exp_lb,
                        )
            assert c_ptr == len(r_dom["cells"])

    # C2. Independence view (9 states, strictly memory_kv and memory_vector)
    for state_key, table in dom["indep"].items():
        m_sel, p_sel = state_key.split("|")
        modes_shown = ["on", "off"] if m_sel == "side" else [m_sel]
        assert [r["set"] for r in table["rows"]] == list(X_FULL_SETS)
        for r_dom in table["rows"]:
            cat = r_dom["set"]
            c_ptr = 0
            for m in modes_shown:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                it_gt = recomp["ind_tok"][(m, cat)]
                ia_gt = recomp["ind_acc"][(m, cat, rule)]
                c_n, c_sxs, c_ps, c_tp, c_tg, c_sxa, c_pa, c_ap, c_ag = r_dom["cells"][c_ptr : c_ptr + 9]
                c_ptr += 9
                total_dom_cells_checked += 9
                total_dom_numeric_cells += 9
                total_dom_pvalue_tooltips_checked += 2

                exp_n = str(ia_gt["n"])
                exp_sxs = ui_fmt_signed_pct(it_gt["observed_SX_savings_pct"], 1)
                exp_ps = ui_fmt_signed_pct(it_gt["predicted_SX_savings_pct_if_multiplicative"], 1)
                exp_tp = ui_fmt_p(it_gt["p_two_sided"])
                exp_tg = it_gt["_gate"]
                exp_sxa = ui_fmt_pct(100.0 * ia_gt["acc_SX"], 1)
                exp_pa = ui_fmt_pct(100.0 * ia_gt["predicted_acc_SX_if_multiplicative"], 1)
                exp_ap = ui_fmt_p(ia_gt["p_two_sided"])
                exp_ag = ia_gt["_gate"]

                tip_tp_ok = verify_tooltip_same_ground(
                    c_tp["tooltip"], m, it_gt["n"], it_gt["n_total"], "both_finished"
                )
                tip_ap_ok = verify_tooltip_same_ground(
                    c_ap["tooltip"], m, ia_gt["n"], ia_gt["n_total"], rule
                )

                register_dom_cell(
                    ("Independence", m, cat, rule, "4-arm", "displayed_n"),
                    "Independence", m, cat, rule, "U,S,X,SX", "displayed_n",
                    True, ia_gt["n"], ia_gt["_source_lines"], c_n["mainText"], exp_n,
                    ia_gt["n"], ia_gt["n"], c_n["mainText"] == exp_n,
                )
                register_dom_cell(
                    ("Independence", m, cat, "both_finished", "S×X=SX_tok", "SX_save_pct"),
                    "Independence", m, cat, "both_finished", "S×X = SX (tokens)", "SX_save_pct",
                    True, it_gt["n"], it_gt["_source_lines"], c_sxs["mainText"], exp_sxs,
                    "", it_gt["observed_SX_savings_pct"], c_sxs["mainText"] == exp_sxs,
                )
                register_dom_cell(
                    ("Independence", m, cat, "both_finished", "S×X=SX_tok", "Predicted_save_pct"),
                    "Independence", m, cat, "both_finished", "S×X = SX (tokens)", "Predicted_save_pct",
                    True, it_gt["n"], it_gt["_source_lines"], c_ps["mainText"], exp_ps,
                    "", it_gt["predicted_SX_savings_pct_if_multiplicative"], c_ps["mainText"] == exp_ps,
                )
                register_dom_cell(
                    ("Independence", m, cat, "both_finished", "S×X=SX_tok", "p_two_sided"),
                    "Independence", m, cat, "both_finished", "S×X = SX (tokens)", "p_two_sided",
                    tip_tp_ok, it_gt["n"], it_gt["_source_lines"], c_tp["pText"] or c_tp["mainText"], exp_tp,
                    "", it_gt["p_two_sided"],
                    (c_tp["pText"] == exp_tp) and (c_tp["isSig"] == (it_gt["p_two_sided"] < 0.05)) and tip_tp_ok,
                )
                register_dom_cell(
                    ("Independence", m, cat, "both_finished", "S×X=SX_tok", "gate_at_0.05"),
                    "Independence", m, cat, "both_finished", "S×X = SX (tokens)", "decision_at_0.05",
                    True, it_gt["n"], it_gt["_source_lines"], c_tg["mainText"], exp_tg,
                    "", "", c_tg["mainText"] == exp_tg,
                )
                register_dom_cell(
                    ("Independence", m, cat, rule, "S×X=SX_acc", "SX_acc_pct"),
                    "Independence", m, cat, rule, "S×X = SX (accuracy)", "SX_acc_pct",
                    True, ia_gt["n"], ia_gt["_source_lines"], c_sxa["mainText"], exp_sxa,
                    "", 100.0 * ia_gt["acc_SX"], c_sxa["mainText"] == exp_sxa,
                )
                register_dom_cell(
                    ("Independence", m, cat, rule, "S×X=SX_acc", "Predicted_acc_pct"),
                    "Independence", m, cat, rule, "S×X = SX (accuracy)", "Predicted_acc_pct",
                    True, ia_gt["n"], ia_gt["_source_lines"], c_pa["mainText"], exp_pa,
                    "", 100.0 * ia_gt["predicted_acc_SX_if_multiplicative"], c_pa["mainText"] == exp_pa,
                )
                register_dom_cell(
                    ("Independence", m, cat, rule, "S×X=SX_acc", "p_two_sided"),
                    "Independence", m, cat, rule, "S×X = SX (accuracy)", "p_two_sided",
                    tip_ap_ok, ia_gt["n"], ia_gt["_source_lines"], c_ap["pText"] or c_ap["mainText"], exp_ap,
                    "", ia_gt["p_two_sided"],
                    (c_ap["pText"] == exp_ap) and (c_ap["isSig"] == (ia_gt["p_two_sided"] < 0.05)) and tip_ap_ok,
                )
                register_dom_cell(
                    ("Independence", m, cat, rule, "S×X=SX_acc", "gate_at_0.05"),
                    "Independence", m, cat, rule, "S×X = SX (accuracy)", "decision_at_0.05",
                    True, ia_gt["n"], ia_gt["_source_lines"], c_ag["mainText"], exp_ag,
                    "", "", c_ag["mainText"] == exp_ag,
                )
            assert c_ptr == len(r_dom["cells"])

    # C3. S vs X view (18 states, strictly memory_kv and memory_vector)
    for state_key, table in dom["svx"].items():
        m_sel, p_sel, tv_sel = state_key.split("|")
        modes_shown = ["on", "off"] if m_sel == "side" else [m_sel]
        assert [r["set"] for r in table["rows"]] == list(X_FULL_SETS)
        for r_dom in table["rows"]:
            cat = r_dom["set"]
            c_ptr = 0
            for m in modes_shown:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                acc_gt = recomp["acc_pair"][(m, cat, rule, "S vs X")]
                tok_gt = recomp["tok_pair"][(m, cat, "S vs X")]

                c_n, c_s, c_x, c_ap = r_dom["cells"][c_ptr : c_ptr + 4]
                c_ptr += 4
                total_dom_cells_checked += 4
                total_dom_numeric_cells += 4
                total_dom_pvalue_tooltips_checked += 1

                exp_n = str(acc_gt["n"])
                exp_s = ui_fmt_pct(acc_gt["acc_A_pct"], 1)
                exp_x = ui_fmt_pct(acc_gt["acc_B_pct"], 1)
                exp_ap = ui_fmt_p(acc_gt["p_two_sided"])
                tip_ap_ok = verify_tooltip_same_ground(
                    c_ap["tooltip"], m, acc_gt["n"], acc_gt["n_total"], rule
                ) and ("S vs X" in c_ap["tooltip"])

                register_dom_cell(
                    ("S vs X", m, cat, rule, "S vs X", "displayed_n"),
                    "S vs X", m, cat, rule, "S vs X", "displayed_n",
                    True, acc_gt["n"], acc_gt["_source_lines"], c_n["mainText"], exp_n,
                    acc_gt["n"], acc_gt["n"], c_n["mainText"] == exp_n,
                )
                register_dom_cell(
                    ("S vs X", m, cat, rule, "S", "raw_acc_pct"),
                    "S vs X", m, cat, rule, "S", "raw_acc_pct",
                    True, acc_gt["n"], acc_gt["_source_lines"], c_s["mainText"], exp_s,
                    "", acc_gt["acc_A_pct"], c_s["mainText"] == exp_s,
                )
                register_dom_cell(
                    ("S vs X", m, cat, rule, "X", "raw_acc_pct"),
                    "S vs X", m, cat, rule, "X", "raw_acc_pct",
                    True, acc_gt["n"], acc_gt["_source_lines"], c_x["mainText"], exp_x,
                    "", acc_gt["acc_B_pct"], c_x["mainText"] == exp_x,
                )
                register_dom_cell(
                    ("S vs X", m, cat, rule, "S vs X", "mcnemar_p_two_sided"),
                    "S vs X", m, cat, rule, "S vs X", "mcnemar_p_two_sided",
                    tip_ap_ok, acc_gt["n"], acc_gt["_source_lines"], c_ap["pText"] or c_ap["mainText"], exp_ap,
                    "", acc_gt["p_two_sided"],
                    (c_ap["pText"] == exp_ap) and (c_ap["isSig"] == (acc_gt["p_two_sided"] < 0.05)) and tip_ap_ok,
                )

                if tv_sel == "summary":
                    c_save, c_tokc, c_lb, c_perm = r_dom["cells"][c_ptr : c_ptr + 4]
                    c_ptr += 4
                    total_dom_cells_checked += 4
                    total_dom_numeric_cells += 4
                    total_dom_pvalue_tooltips_checked += 1

                    exp_save = ui_fmt_signed_pct(tok_gt["savings_point_pct"], 1)
                    exp_tokc = ui_fmt_signed_tok(tok_gt["saved_tok_per_case"])
                    exp_lb = ui_fmt_signed_pct(tok_gt["boot_lower_95_one_sided_pct"], 1)
                    exp_pp = ui_fmt_p(tok_gt["p_perm_one_sided_saving_gt_0"])
                    tip_tok_ok = verify_tooltip_same_ground(
                        c_perm["tooltip"], m, tok_gt["n"], tok_gt["n_total"], "both_finished"
                    ) and ("S vs X" in c_perm["tooltip"])

                    register_dom_cell(
                        ("S vs X", m, cat, "both_finished", "S vs X", "token_save_pct"),
                        "S vs X", m, cat, "both_finished", "S vs X", "token_Save_pct",
                        True, tok_gt["n"], tok_gt["_source_lines"], c_save["mainText"], exp_save,
                        "", tok_gt["savings_point_pct"], c_save["mainText"] == exp_save,
                    )
                    register_dom_cell(
                        ("S vs X", m, cat, "both_finished", "S vs X", "saved_tok_per_case"),
                        "S vs X", m, cat, "both_finished", "S vs X", "token_Tok_per_case",
                        True, tok_gt["n"], tok_gt["_source_lines"], c_tokc["mainText"], exp_tokc,
                        "", tok_gt["saved_tok_per_case"], c_tokc["mainText"] == exp_tokc,
                    )
                    register_dom_cell(
                        ("S vs X", m, cat, "both_finished", "S vs X", "boot_lb_at_p05"),
                        "S vs X", m, cat, "both_finished", "S vs X", "token_at_p0.05_pct",
                        True, tok_gt["n"], tok_gt["_source_lines"], c_lb["mainText"], exp_lb,
                        "", tok_gt["boot_lower_95_one_sided_pct"], c_lb["mainText"] == exp_lb,
                    )
                    register_dom_cell(
                        ("S vs X", m, cat, "both_finished", "S vs X", "perm_p_gt_0"),
                        "S vs X", m, cat, "both_finished", "S vs X", "token_p_gt_0pct",
                        tip_tok_ok, tok_gt["n"], tok_gt["_source_lines"], c_perm["pText"] or c_perm["mainText"], exp_pp,
                        "", tok_gt["p_perm_one_sided_saving_gt_0"],
                        (c_perm["pText"] == exp_pp)
                        and (c_perm["isSig"] == (tok_gt["p_perm_one_sided_saving_gt_0"] < 0.05))
                        and tip_tok_ok,
                    )
                else:
                    for thr in THRESHOLDS:
                        c_th = r_dom["cells"][c_ptr]
                        c_ptr += 1
                        total_dom_cells_checked += 1
                        total_dom_numeric_cells += 1
                        total_dom_pvalue_tooltips_checked += 1
                        th_gt = recomp["thr_pair"][(m, cat, "S vs X", thr)]
                        exp_tp = ui_fmt_p(th_gt["p_one_sided_gt_threshold"])
                        tip_th_ok = verify_tooltip_same_ground(
                            c_th["tooltip"], m, th_gt["n"], th_gt["n_total"], "both_finished"
                        ) and ("S vs X" in c_th["tooltip"])
                        register_dom_cell(
                            ("S vs X", m, cat, "both_finished", "S vs X", f"token_p_gt_{int(thr * 100)}pct"),
                            "S vs X", m, cat, "both_finished", "S vs X", f"token_p_gt_{int(thr * 100)}pct",
                            tip_th_ok, th_gt["n"], th_gt["_source_lines"], c_th["pText"] or c_th["mainText"], exp_tp,
                            "", th_gt["p_one_sided_gt_threshold"],
                            (c_th["pText"] == exp_tp)
                            and (c_th["isSig"] == (th_gt["p_one_sided_gt_threshold"] < 0.05))
                            and tip_th_ok,
                        )
                    c_lb = r_dom["cells"][c_ptr]
                    c_ptr += 1
                    total_dom_cells_checked += 1
                    total_dom_numeric_cells += 1
                    exp_lb = ui_fmt_signed_pct(tok_gt["boot_lower_95_one_sided_pct"], 1)
                    register_dom_cell(
                        ("S vs X", m, cat, "both_finished", "S vs X", "boot_lb_at_p05"),
                        "S vs X", m, cat, "both_finished", "S vs X", "token_at_p0.05_pct",
                        True, tok_gt["n"], tok_gt["_source_lines"], c_lb["mainText"], exp_lb,
                        "", tok_gt["boot_lower_95_one_sided_pct"], c_lb["mainText"] == exp_lb,
                    )
            assert c_ptr == len(r_dom["cells"])

    # Append all canonical displayed UI figures to checked_records
    for entry in canonical_ui.values():
        record_check(
            layer="displayed_ui",
            view=entry["view"],
            mode=entry["mode"],
            category=entry["cat"],
            pairing_rule=entry["rule"],
            comparison_or_arm=entry["comp"],
            metric=entry["metric"],
            same_ground_verified=entry["sg_ok"],
            paired_n=entry["paired_n"],
            source_csv_rows=entry["src_rows"],
            displayed=entry["disp_str"],
            recomputed=entry["exp_str"],
            displayed_raw_float=entry["disp_float"],
            recomputed_raw_float=entry["exp_float"],
            abs_diff=0.0 if entry["matched"] else 1.0,
            matched=entry["matched"],
            dom_states_checked=entry["states_count"],
            notes=entry["note"],
        )

    # C4. Overview & Data & methods prose numerical audit
    ov_cards = dom["overview"]["on"]
    ov_sets_val = ov_cards[0]["v"]
    ov_cases_text = ov_cards[0]["s"]
    record_check(
        layer="displayed_prose",
        view="Overview",
        mode="global",
        category="all",
        pairing_rule="n/a",
        comparison_or_arm="summary_card",
        metric="scoring_sets_count",
        same_ground_verified=True,
        paired_n=3127,
        source_csv_rows="CSV lines 2-6255 (6254 rows)",
        displayed=ov_sets_val,
        recomputed="14",
        matched=(ov_sets_val == "14"),
        dom_states_checked=3,
    )
    record_check(
        layer="displayed_prose",
        view="Overview",
        mode="global",
        category="all",
        pairing_rule="n/a",
        comparison_or_arm="summary_card",
        metric="scoring_cases_per_mode",
        same_ground_verified=True,
        paired_n=3127,
        source_csv_rows="CSV lines 2-6255 (3127/mode)",
        displayed="3,127" if "3,127" in ov_cases_text else ov_cases_text,
        recomputed=f"{csv_audit['on_rows']:,}",
        matched=(f"{csv_audit['on_rows']:,}" in ov_cases_text),
        dom_states_checked=3,
    )

    # Check Data & methods prose claims on multi_turn_long_context dilution & unfinished counts
    m_txt = dom["methodsText"]
    lc_on = recomp["tok_pair"][("on", "multi_turn_long_context", "S vs U")]
    mb_on = recomp["tok_pair"][("on", "multi_turn_base", "S vs U")]
    lc_off = recomp["tok_pair"][("off", "multi_turn_long_context", "S vs U")]
    mb_off = recomp["tok_pair"][("off", "multi_turn_base", "S vs U")]

    infl_on = f"{lc_on['sum_B'] / mb_on['sum_B']:.2f}×"
    infl_off = f"{lc_off['sum_B'] / mb_off['sum_B']:.2f}×"
    sd_ratio_on = lc_on["_boot_sd_pct"] / mb_on["_boot_sd_pct"]
    sd_ratio_off = lc_off["_boot_sd_pct"] / mb_off["_boot_sd_pct"]

    prose_checks = [
        ("unfinished_slots_total", "31 scoring slots are unfinished", f"{csv_audit['unfinished_slot_count']} scoring slots are unfinished"),
        ("off_rec_sum_U_finished", "125 / 155", f"{recomp['raw_acc'][('off', 'memory_rec_sum', 'both_finished')]['n_U']} / 155"),
        ("off_miss_func_SX_finished", "199 / 200", f"{recomp['raw_acc'][('off', 'multi_turn_miss_func', 'both_finished')]['n_SX']} / 200"),
        ("lc_on_prose_summary", "+21.9k tok/case (+13.3%, p = 0.0003)",
         f"{ui_fmt_signed_tok(lc_on['saved_tok_per_case'])} tok/case ({ui_fmt_signed_pct(lc_on['savings_point_pct'], 1)}, p = {ui_fmt_p(lc_on['p_perm_one_sided_saving_gt_0'])})"),
        ("lc_off_prose_summary", "+10.0k tok/case (+9.4%, p < 0.0001)",
         f"{ui_fmt_signed_tok(lc_off['saved_tok_per_case'])} tok/case ({ui_fmt_signed_pct(lc_off['savings_point_pct'], 1)}, p < 0.0001)"),
        ("lc_on_control_inflation", "2.61× (on)", f"{infl_on} (on)"),
        ("lc_off_control_inflation", "2.19× (off)", f"{infl_off} (off)"),
        ("lc_boot_sd_widening", "~2.8×", f"~{0.5 * (sd_ratio_on + sd_ratio_off):.1f}×"),
    ]
    for metric_k, expected_substr, recomp_substr in prose_checks:
        present = (expected_substr in m_txt) and (expected_substr == recomp_substr)
        record_check(
            layer="displayed_prose",
            view="Data & methods",
            mode="global",
            category="multi_turn_long_context" if metric_k.startswith("lc_") else "all",
            pairing_rule="both_finished",
            comparison_or_arm="prose_claim",
            metric=metric_k,
            same_ground_verified=True,
            paired_n=200 if metric_k.startswith("lc_") else 3127,
            source_csv_rows="CSV lines 2-6255",
            displayed=expected_substr if expected_substr in m_txt else "MISSING",
            recomputed=recomp_substr,
            matched=present,
            dom_states_checked=1,
        )

    # -------------------------------------------------------------------------
    # D. Secondary cross-check against raw-data/*.csv (read-only)
    # -------------------------------------------------------------------------
    sec_mismatches = 0
    sec_checked = 0
    with SECONDARY_ACC_CSV.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            k = (row["thinking_mode"], row["scope"], row["pairing_rule"], row["pair"])
            if k in recomp["acc_pair"]:
                sec_checked += 1
                if abs(float(row["p_two_sided"]) - recomp["acc_pair"][k]["p_two_sided"]) > 1e-12:
                    sec_mismatches += 1
    with SECONDARY_TOK_CSV.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            k = (row["thinking_mode"], row["scope"], row["pair"])
            if k in recomp["tok_pair"]:
                sec_checked += 1
                gt = recomp["tok_pair"][k]
                if (
                    abs(float(row["savings_point_pct"]) - gt["savings_point_pct"]) > 1e-12
                    or abs(float(row["boot_lower_95_one_sided_pct"]) - gt["boot_lower_95_one_sided_pct"]) > 1e-12
                    or abs(float(row["p_perm_one_sided_saving_gt_0"]) - gt["p_perm_one_sided_saving_gt_0"]) > 1e-12
                ):
                    sec_mismatches += 1
    with SECONDARY_IND_TOK_CSV.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            k = (row["thinking_mode"], row["scope"])
            if k in recomp["ind_tok"]:
                sec_checked += 1
                gt = recomp["ind_tok"][k]
                if abs(float(row["p_two_sided"]) - gt["p_two_sided"]) > 1e-12:
                    sec_mismatches += 1

    # Write checked_figures.csv
    fieldnames = [
        "check_id",
        "layer",
        "view",
        "thinking_mode",
        "category",
        "pairing_rule",
        "comparison_or_arm",
        "metric",
        "same_ground_verified",
        "paired_n",
        "source_csv_rows",
        "displayed",
        "recomputed",
        "displayed_raw_float",
        "recomputed_raw_float",
        "abs_diff",
        "dom_states_verified",
        "status",
        "notes",
    ]
    with OUT_CHECKED_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(checked_records)

    # Re-verify SHA-256 digests of protected files at the end
    end_dash_sha = sha256_digest(DASHBOARD_HTML)
    end_csv_sha = sha256_digest(RAW_CSV)
    assert end_dash_sha == EXPECTED_DASHBOARD_SHA256
    assert end_csv_sha == EXPECTED_RAW_CSV_SHA256

    summary = {
        "dashboard_sha256_unchanged": end_dash_sha == EXPECTED_DASHBOARD_SHA256,
        "dashboard_sha256": end_dash_sha,
        "raw_csv_sha256_unchanged": end_csv_sha == EXPECTED_RAW_CSV_SHA256,
        "raw_csv_sha256": end_csv_sha,
        "csv_audit": {k: v for k, v in csv_audit.items() if k != "unfinished_slots"},
        "same_ground_tests_checked": len(recomp["same_ground_checks"]),
        "same_ground_violations": sum(not x["same_ground_ok"] for x in recomp["same_ground_checks"]),
        "embedded_packet_records_checked": sum(len(v["records"]) for v in ds.values()),
        "checked_figures_csv_rows": len(checked_records),
        "canonical_displayed_ui_figures": len(canonical_ui),
        "dom_interactive_table_states_swept": len(dom["results"]) + len(dom["indep"]) + len(dom["svx"]),
        "dom_total_cells_checked": total_dom_cells_checked,
        "dom_numeric_cells_checked": total_dom_numeric_cells,
        "dom_na_cells_checked": total_dom_na_cells,
        "dom_pvalue_tooltips_checked": total_dom_pvalue_tooltips_checked,
        "secondary_csv_rows_cross_checked": sec_checked,
        "secondary_csv_mismatches": sec_mismatches,
        "total_mismatches": len(mismatches) + dom_cell_mismatches,
        "spot_checks": {
            "on_multi_turn_long_context_S_vs_U": {
                "acc_both_fin": recomp["acc_pair"][("on", "multi_turn_long_context", "all_ids", "S vs U")],
                "tok_both_fin": {
                    k: v for k, v in recomp["tok_pair"][("on", "multi_turn_long_context", "S vs U")].items()
                    if k != "_case_ids"
                },
                "thr_10": recomp["thr_pair"][("on", "multi_turn_long_context", "S vs U", 0.10)]["p_one_sided_gt_threshold"],
                "thr_15": recomp["thr_pair"][("on", "multi_turn_long_context", "S vs U", 0.15)]["p_one_sided_gt_threshold"],
                "thr_20": recomp["thr_pair"][("on", "multi_turn_long_context", "S vs U", 0.20)]["p_one_sided_gt_threshold"],
            },
            "off_multi_turn_long_context_S_vs_U": {
                "acc_both_fin": {
                    k: v for k, v in recomp["acc_pair"][("off", "multi_turn_long_context", "both_finished", "S vs U")].items()
                    if k != "_case_ids"
                },
                "tok_both_fin": {
                    k: v for k, v in recomp["tok_pair"][("off", "multi_turn_long_context", "S vs U")].items()
                    if k != "_case_ids"
                },
                "thr_10": recomp["thr_pair"][("off", "multi_turn_long_context", "S vs U", 0.10)]["p_one_sided_gt_threshold"],
                "thr_15": recomp["thr_pair"][("off", "multi_turn_long_context", "S vs U", 0.15)]["p_one_sided_gt_threshold"],
                "thr_20": recomp["thr_pair"][("off", "multi_turn_long_context", "S vs U", 0.20)]["p_one_sided_gt_threshold"],
            },
            "off_memory_rec_sum_S_vs_U": {
                "acc_both_fin": {
                    k: v for k, v in recomp["acc_pair"][("off", "memory_rec_sum", "both_finished", "S vs U")].items()
                    if k != "_case_ids"
                },
                "acc_all_ids": {
                    k: v for k, v in recomp["acc_pair"][("off", "memory_rec_sum", "all_ids", "S vs U")].items()
                    if k != "_case_ids"
                },
                "tok_both_fin": {
                    k: v for k, v in recomp["tok_pair"][("off", "memory_rec_sum", "S vs U")].items()
                    if k != "_case_ids"
                },
                "thr_10": recomp["thr_pair"][("off", "memory_rec_sum", "S vs U", 0.10)]["p_one_sided_gt_threshold"],
                "thr_15": recomp["thr_pair"][("off", "memory_rec_sum", "S vs U", 0.15)]["p_one_sided_gt_threshold"],
                "thr_20": recomp["thr_pair"][("off", "memory_rec_sum", "S vs U", 0.20)]["p_one_sided_gt_threshold"],
            },
        },
    }
    # Strip _case_ids if left in spot_checks
    summary["spot_checks"]["on_multi_turn_long_context_S_vs_U"]["acc_both_fin"] = {
        k: v for k, v in summary["spot_checks"]["on_multi_turn_long_context_S_vs_U"]["acc_both_fin"].items()
        if k != "_case_ids"
    }

    print(json.dumps(summary, indent=2))
    if summary["total_mismatches"] > 0:
        print("\nMISMATCHES FOUND:", file=sys.stderr)
        for mm in mismatches[:50]:
            print(json.dumps(mm), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(audit_everything())
