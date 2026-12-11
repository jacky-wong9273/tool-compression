#!/usr/bin/env python3
"""Independent Carbon-High numerical critique and DOM verifier for post-retry scored numbers.

Strictly read-only on all delivered study artifacts:
  - studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv
  - studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html
  - studies/consolidated-2026-12-11/retry-score-2026-12-11/**
  - /workspace/tc-dashboard-fix/src/dashboard.html

Does NOT import or invoke build_recreated_dashboard.py, verify_dashboards.py,
generate_audit_report.py, or carbon-audit-2026-12-11/independent_audit.py.
Runnable 100% offline. Writes outputs exclusively inside its own directory:
  studies/consolidated-2026-12-11/dashboards/recreated/carbon-critique-scored-2026-12-11/
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

import numpy as np

THIS_DIR = Path(__file__).resolve().parent
RECREATED_DIR = THIS_DIR.parent
STUDY_DIR = RECREATED_DIR.parent.parent
RAW_DATA_DIR = STUDY_DIR / "raw-data"
RETRY_DIR = STUDY_DIR / "retry-score-2026-12-11"

SCORED_CSV = RAW_DATA_DIR / "per_case_accuracy_tokens.csv"
DASHBOARD_HTML = RECREATED_DIR / "dashboard.html"
PRE_RETRY_CSV = RETRY_DIR / "refs" / "per_case_accuracy_tokens.csv"
PREF_STYLE_MIRROR = RETRY_DIR / "refs" / "preferred-previous-style-dashboard.html"
PREF_STYLE_ORIG = Path("/workspace/tc-dashboard-fix/src/dashboard.html")
BASELINE_OFF_DIR = Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off")

EXPECTED_SHA256 = {
    "scored_csv": (SCORED_CSV, "ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b"),
    "dashboard_html": (DASHBOARD_HTML, "6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67"),
    "pre_retry_csv": (PRE_RETRY_CSV, "6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54"),
    "pref_style_mirror": (PREF_STYLE_MIRROR, "aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29"),
}

SEED = 20261204
B_BOOT = 10_000
B_PERM = 10_000
EXACT_MAX_N = 16

ARMS = ("U", "S", "X", "SX")
MODES = ("on", "off")
RULES = ("all_ids", "both_finished")
THRESHOLDS = (0.10, 0.15, 0.20)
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
CONTROL_PAIRS = [("S", "U"), ("X", "U"), ("SX", "U")]

PLAYWRIGHT_CORE_JS = "/usr/local/lib/pnpm/5/.pnpm/playwright-core@1.59.1/node_modules/playwright-core/index.js"
CHROME_BIN = "/usr/bin/google-chrome"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_locked_hashes(stage: str) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    items = dict(EXPECTED_SHA256)
    if PREF_STYLE_ORIG.exists():
        items["pref_style_orig"] = (
            PREF_STYLE_ORIG,
            "aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29",
        )
    for name, (path, expected) in items.items():
        actual = sha256_file(path)
        ok = actual == expected
        results[name] = {
            "path": str(path),
            "expected": expected,
            "actual": actual,
            "match": ok,
        }
        if not ok:
            raise SystemExit(
                f"[{stage}] FATAL SHA-256 mismatch on {path}:\n"
                f"  expected: {expected}\n"
                f"  actual:   {actual}"
            )
    return results


# ---------------------------------------------------------------------------
# Independent formatting functions matching JavaScript toFixed / UI rules
# ---------------------------------------------------------------------------
def js_to_fixed(val: float, digits: int) -> str:
    """Replicate JS Number(val).toFixed(digits) on finite IEEE-754 floats."""
    # Convert binary float exact value via Decimal for deterministic half-up formatting,
    # matching JS toFixed across all tested values (verified against headless Chrome).
    q = Decimal(10) ** (-digits)
    # Use 17 significant digits string representation as JS IEEE-754 decimal conversion does
    d = Decimal(f"{val:.17g}").quantize(q, rounding=ROUND_HALF_UP)
    if d == Decimal(0) and digits == 0:
        return "0"
    return f"{d:.{digits}f}"


def round_half_away_from_zero_js(v: float) -> int:
    # JS: v < 0 ? -Math.round(-v) : Math.round(v), where Math.round(x) = floor(x + 0.5)
    if v < 0:
        return -int(math.floor(-v + 0.5))
    return int(math.floor(v + 0.5))


def fmt_p(v: float | None) -> str:
    if v is None or not math.isfinite(v):
        return "—"
    if v < 0.0001:
        return "<0.0001"
    if v < 0.001:
        return js_to_fixed(v, 4)
    if v < 0.05:
        for d in range(3, 7):
            s = js_to_fixed(v, d)
            if float(s) < 0.05:
                return s
        return "<0.05"
    return js_to_fixed(v, 3)


def fmt_pct(v: float | None, d: int = 1) -> str:
    if v is None or not math.isfinite(v):
        return "—"
    return f"{js_to_fixed(v, d)}%"


def fmt_signed_pct(v: float | None, d: int = 1) -> str:
    if v is None or not math.isfinite(v):
        return "—"
    mag_num = js_to_fixed(abs(v), d)
    if float(mag_num) == 0.0:
        return f"{js_to_fixed(0.0, d)}%"
    return ("+" if v > 0 else "-") + mag_num + "%"


def fmt_signed_tok(v: float | None) -> str:
    if v is None or not math.isfinite(v):
        return "—"
    a = abs(v)
    if a >= 999.5:
        return ("+" if v >= 0 else "-") + js_to_fixed(a / 1000.0, 1) + "k"
    r = round_half_away_from_zero_js(v)
    if r == 0:
        return "0"
    return (f"+{r}" if r > 0 else str(r))


def fmt_unsigned_tok(v: float | None) -> str:
    if v is None or not math.isfinite(v):
        return "—"
    if abs(v) >= 999.5:
        return js_to_fixed(v / 1000.0, 1) + "k"
    return str(round_half_away_from_zero_js(v))


# ---------------------------------------------------------------------------
# Keyed PRNG & independent statistical estimators
# ---------------------------------------------------------------------------
def keyed_seed(*keys: object) -> int:
    acc = SEED
    for key in keys:
        acc = (acc * 1_000_003 + sum(ord(ch) for ch in str(key))) % (1 << 32)
    return acc


def keyed_rng(*keys: object) -> np.random.Generator:
    return np.random.default_rng(keyed_seed(*keys))


def exact_mcnemar_two_sided(b_a1_b0: int, c_a0_b1: int) -> float:
    discordant = b_a1_b0 + c_a0_b1
    if discordant == 0:
        return 1.0
    lo = min(b_a1_b0, c_a0_b1)
    # Exact rational numerator over 2**discordant
    num = sum(math.comb(discordant, k) for k in range(lo + 1))
    p = 2.0 * (num / (2**discordant))
    return 1.0 if p >= 1.0 else float(p)


# ---------------------------------------------------------------------------
# Section 1: CSV Completeness & Pre-Retry vs Post-Retry Cell-by-Cell Audit
# ---------------------------------------------------------------------------
def audit_csv_completeness_and_diff() -> tuple[list[dict[str, str]], dict[str, Any]]:
    with PRE_RETRY_CSV.open(encoding="utf-8", newline="") as f_old:
        r_old = csv.DictReader(f_old)
        cols_old = list(r_old.fieldnames or [])
        rows_old = list(r_old)

    with SCORED_CSV.open(encoding="utf-8", newline="") as f_new:
        r_new = csv.DictReader(f_new)
        cols_new = list(r_new.fieldnames or [])
        rows_new = list(r_new)

    assert cols_old == cols_new, f"Column mismatch: {cols_old} vs {cols_new}"
    assert len(cols_new) == 42, f"Expected 42 columns, got {len(cols_new)}"
    assert len(rows_old) == 6254 and len(rows_new) == 6254, "Expected 6,254 data rows"

    # Check mode, category, case_id ordering, unfinished slots, blank cells, invariants
    unfinished_slots_new = 0
    unfinished_slots_old = 0
    blank_cells_new = 0
    non_false_settlement = 0
    prereq_rows = 0
    token_sum_errors = 0
    correct_mismatch_errors = 0

    by_mode_ids: dict[str, list[tuple[str, str]]] = {"on": [], "off": []}
    by_mode_cat_counts: dict[str, dict[str, int]] = {"on": defaultdict(int), "off": defaultdict(int)}

    for idx, row in enumerate(rows_new, start=2):
        mode = row["thinking_mode"]
        cat = row["category"]
        cid = row["case_id"]
        assert mode in ("on", "off"), f"Invalid mode at line {idx}: {mode}"
        by_mode_ids[mode].append((cat, cid))
        by_mode_cat_counts[mode][cat] += 1

        if "prereq" in cid.lower():
            prereq_rows += 1
        if row["official_settlement"] != "false":
            non_false_settlement += 1
        for k, val in row.items():
            if val == "":
                blank_cells_new += 1

        for arm in ARMS:
            if rows_old[idx - 2][f"finished_{arm}"] != "1":
                unfinished_slots_old += 1
            if row[f"finished_{arm}"] != "1":
                unfinished_slots_new += 1
            c1 = row[f"correct_{arm}"]
            c2 = row[f"correct_allids_{arm}"]
            if c1 not in ("0", "1") or c1 != c2:
                correct_mismatch_errors += 1
            pt = int(row[f"prompt_tokens_{arm}"])
            ot = int(row[f"output_tokens_{arm}"])
            tt = int(row[f"total_tokens_{arm}"])
            bl = int(row[f"bills_{arm}"])
            if pt + ot != tt or bl <= 0:
                token_sum_errors += 1

    assert by_mode_ids["on"] == by_mode_ids["off"], "on and off case_id sequences differ"
    assert len(by_mode_ids["on"]) == 3127, "Expected 3,127 unique scoring cases per mode"
    seen_cats_order = []
    for cat, _ in by_mode_ids["on"]:
        if not seen_cats_order or seen_cats_order[-1] != cat:
            seen_cats_order.append(cat)
    assert seen_cats_order == CATS, f"Catalog set order mismatch: {seen_cats_order}"

    # Cell-by-cell diff between pre-retry and post-retry CSV
    expected_customer_ids = {f"memory_rec_sum_{i}-customer-{i}" for i in range(30)}
    expected_miss_id = "multi_turn_miss_func_178"

    unchanged_rows = 0
    changed_u_customer_rows = []
    changed_sx_miss_rows = []
    unexpected_changed_rows = []
    other_arm_drift_on_changed_rows = []

    allowed_u_customer_cols = {
        "finished_U",
        "correct_U",
        "correct_allids_U",
        "prompt_tokens_U",
        "output_tokens_U",
        "total_tokens_U",
        "bills_U",
        "x_cue_present",
        "x_fired",
        "s_changed",
        "x_vs_u_turns_compared",
        "x_vs_u_turns_changed",
        "s_vs_u_turns_compared",
        "s_vs_u_turns_changed",
    }
    allowed_sx_miss_cols = {
        "finished_SX",
        "correct_SX",
        "correct_allids_SX",
        "prompt_tokens_SX",
        "output_tokens_SX",
        "total_tokens_SX",
        "bills_SX",
        "sx_x_fired",
        "sx_vs_s_turns_compared",
        "sx_vs_s_turns_changed",
    }

    total_cells_changed = 0
    for line_no, (ro, rn) in enumerate(zip(rows_old, rows_new), start=2):
        diffs = {col: (ro[col], rn[col]) for col in cols_new if ro[col] != rn[col]}
        if not diffs:
            unchanged_rows += 1
            continue
        total_cells_changed += len(diffs)
        mode = rn["thinking_mode"]
        cat = rn["category"]
        cid = rn["case_id"]
        if mode == "off" and cat == "memory_rec_sum" and cid in expected_customer_ids:
            changed_u_customer_rows.append((line_no, cid, diffs))
            disallowed = set(diffs) - allowed_u_customer_cols
            if disallowed:
                other_arm_drift_on_changed_rows.append((line_no, cid, sorted(disallowed)))
        elif mode == "off" and cat == "multi_turn_miss_func" and cid == expected_miss_id:
            changed_sx_miss_rows.append((line_no, cid, diffs))
            disallowed = set(diffs) - allowed_sx_miss_cols
            if disallowed:
                other_arm_drift_on_changed_rows.append((line_no, cid, sorted(disallowed)))
        else:
            unexpected_changed_rows.append((line_no, mode, cat, cid, diffs))

    assert unchanged_rows == 6223
    assert len(changed_u_customer_rows) == 30
    assert len(changed_sx_miss_rows) == 1
    assert not unexpected_changed_rows
    assert not other_arm_drift_on_changed_rows
    assert unfinished_slots_old == 31
    assert unfinished_slots_new == 0
    assert blank_cells_new == 0
    assert non_false_settlement == 0
    assert prereq_rows == 0
    assert token_sum_errors == 0
    assert correct_mismatch_errors == 0

    summary = {
        "rows_total": len(rows_new),
        "rows_thinking_on": 3127,
        "rows_thinking_off": 3127,
        "columns_total": len(cols_new),
        "sets_count": len(seen_cats_order),
        "sets_order": seen_cats_order,
        "set_case_counts": dict(by_mode_cat_counts["on"]),
        "scoring_slots_total": len(rows_new) * 4,
        "unfinished_slots_pre_retry": unfinished_slots_old,
        "unfinished_slots_post_retry": unfinished_slots_new,
        "blank_cells_post_retry": blank_cells_new,
        "prereq_rows_in_csv": prereq_rows,
        "official_settlement_all_false": non_false_settlement == 0,
        "unchanged_rows_count": unchanged_rows,
        "changed_rows_count": len(changed_u_customer_rows) + len(changed_sx_miss_rows),
        "changed_u_customer_rows_count": len(changed_u_customer_rows),
        "changed_sx_miss_func_rows_count": len(changed_sx_miss_rows),
        "unexpected_changed_rows_count": len(unexpected_changed_rows),
        "other_arm_drift_on_changed_rows_count": len(other_arm_drift_on_changed_rows),
        "total_cells_compared": len(rows_new) * len(cols_new),
        "total_cells_changed": total_cells_changed,
    }
    return rows_new, summary


# ---------------------------------------------------------------------------
# Section 2: BFCL Score Files, Result Merge, Bills/Attempts, Packet Prose Audit
# ---------------------------------------------------------------------------
def audit_bfcl_scores_and_retry_packet(
    csv_rows: list[dict[str, str]],
    ledger: list[dict[str, Any]],
    mismatches: list[dict[str, Any]],
) -> dict[str, Any]:
    eval_out = RETRY_DIR / "eval-out"
    inputs_dir = RETRY_DIR / "inputs"
    outputs_dir = RETRY_DIR / "outputs"

    # 1. Verify EXPECTED_HASHES.txt
    exp_hashes_txt = (RETRY_DIR / "refs" / "EXPECTED_HASHES.txt").read_text(encoding="utf-8")
    hash_name_map = {
        "per_case_accuracy_tokens.csv": RETRY_DIR / "refs" / "per_case_accuracy_tokens.csv",
        "preferred-previous-style-dashboard.html": RETRY_DIR / "refs" / "preferred-previous-style-dashboard.html",
        "RETRY_run.json": inputs_dir / "retry39-live" / "run.json",
        "RETRY_spend.json": inputs_dir / "retry39-live" / "spend.json",
        "RETRY_bills.jsonl": inputs_dir / "retry39-live" / "bills.jsonl",
        "RETRY_attempts.jsonl": inputs_dir / "retry39-live" / "attempts.jsonl",
    }
    expected_hash_checks = 0
    for line in exp_hashes_txt.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if len(parts) == 2 and re.fullmatch(r"[0-9a-fA-F]{64}", parts[1]):
            label, digest = parts[0], parts[1].lower()
            if label in hash_name_map:
                cand = hash_name_map[label]
                assert sha256_file(cand) == digest, f"EXPECTED_HASHES mismatch on {cand}"
                expected_hash_checks += 1
    assert expected_hash_checks == 6

    # Verify outputs/per_case_accuracy_tokens.csv matches raw-data/per_case_accuracy_tokens.csv
    out_csv_sha = sha256_file(outputs_dir / "per_case_accuracy_tokens.csv")
    assert out_csv_sha == EXPECTED_SHA256["scored_csv"][1]

    # 2. Verify lossless result merges (125 + 30 = 155; 199 + 1 = 200)
    def load_jsonl(p: Path) -> list[dict[str, Any]]:
        return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]

    def load_raw_by_id(p: Path) -> dict[str, str]:
        out: dict[str, str] = {}
        for line in p.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s:
                continue
            cid = json.loads(s)["id"]
            assert cid not in out, f"Duplicate id {cid} in {p}"
            out[cid] = s
        return out

    u_base_res = load_raw_by_id(
        inputs_dir / "baseline-thinking-off-result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json"
    )
    u_retry_res = load_raw_by_id(
        inputs_dir / "retry39-live/result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json"
    )
    u_merged_res = load_raw_by_id(
        eval_out / "result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json"
    )
    assert len(u_base_res) == 125 and len(u_retry_res) == 30 and len(u_merged_res) == 155
    assert not (set(u_base_res) & set(u_retry_res))
    assert u_merged_res == {**u_base_res, **u_retry_res}

    sx_base_res = load_raw_by_id(
        inputs_dir / "baseline-thinking-off-result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json"
    )
    sx_retry_res = load_raw_by_id(
        inputs_dir / "retry39-live/result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json"
    )
    sx_merged_res = load_raw_by_id(
        eval_out / "result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json"
    )
    assert len(sx_base_res) == 199 and len(sx_retry_res) == 1 and len(sx_merged_res) == 200
    assert set(sx_retry_res) == {"multi_turn_miss_func_178"}
    assert not (set(sx_base_res) & set(sx_retry_res))
    assert sx_merged_res == {**sx_base_res, **sx_retry_res}

    # 3. Independently parse BFCL score JSONs
    u_score_rows = load_jsonl(
        eval_out / "score/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_score.json"
    )
    u_hdr = u_score_rows[0]
    u_wrong_ids = set()
    for r in u_score_rows[1:]:
        assert r.get("valid") is False
        assert r["id"] not in u_wrong_ids
        u_wrong_ids.add(r["id"])
    assert u_wrong_ids.issubset(set(u_merged_res))
    u_total_rederived = len(u_merged_res)
    u_correct_rederived = u_total_rederived - len(u_wrong_ids)
    assert u_total_rederived == 155 and u_correct_rederived == 101
    assert u_hdr["total_count"] == 155 and u_hdr["correct_count"] == 101
    assert abs(u_hdr["accuracy"] - (101 / 155)) < 1e-15

    cust_ids_ordered = [f"memory_rec_sum_{i}-customer-{i}" for i in range(30)]
    cust_correct_ids = [cid for cid in cust_ids_ordered if cid not in u_wrong_ids]
    cust_wrong_ids = [cid for cid in cust_ids_ordered if cid in u_wrong_ids]

    sx_score_rows = load_jsonl(
        eval_out / "score/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_score.json"
    )
    sx_hdr = sx_score_rows[0]
    sx_wrong_ids = set()
    for r in sx_score_rows[1:]:
        assert r.get("valid") is False
        assert r["id"] not in sx_wrong_ids
        sx_wrong_ids.add(r["id"])
    assert sx_wrong_ids.issubset(set(sx_merged_res))
    sx_total_rederived = len(sx_merged_res)
    sx_correct_rederived = sx_total_rederived - len(sx_wrong_ids)
    assert sx_total_rederived == 200 and sx_correct_rederived == 100
    assert sx_hdr["total_count"] == 200 and sx_hdr["correct_count"] == 100
    assert abs(sx_hdr["accuracy"] - 0.5) < 1e-15
    sx_178_correct = int("multi_turn_miss_func_178" not in sx_wrong_ids)
    assert sx_178_correct == 0

    # 4. Cross-check against CSV rows, evaluate_summary.json, patch_report.json, score/data_*.csv
    csv_by_mode_id = {(r["thinking_mode"], r["case_id"]): r for r in csv_rows}
    for cid in u_merged_res:
        r = csv_by_mode_id[("off", cid)]
        exp = str(int(cid not in u_wrong_ids))
        assert r["finished_U"] == "1" and r["correct_U"] == exp and r["correct_allids_U"] == exp
    for cid in sx_merged_res:
        r = csv_by_mode_id[("off", cid)]
        exp = str(int(cid not in sx_wrong_ids))
        assert r["finished_SX"] == "1" and r["correct_SX"] == exp and r["correct_allids_SX"] == exp

    eval_summary = json.loads((eval_out / "evaluate_summary.json").read_text(encoding="utf-8"))
    patch_report = json.loads((outputs_dir / "patch_report.json").read_text(encoding="utf-8"))
    merge_manifest = json.loads((eval_out / "merge_manifest.json").read_text(encoding="utf-8"))
    assert eval_summary["official_settlement"] is False
    assert patch_report["official_settlement"] is False
    assert merge_manifest["official_settlement"] is False

    assert patch_report["u_memory_rec_sum_score_header"]["correct_count"] == u_correct_rederived
    assert patch_report["u_memory_rec_sum_score_header"]["total_count"] == u_total_rederived
    assert patch_report["u_customer_30_correct_count"] == len(cust_correct_ids)
    assert patch_report["u_customer_30_correct_ids"] == cust_correct_ids
    assert patch_report["u_customer_30_wrong_ids"] == cust_wrong_ids
    assert patch_report["sx_multi_turn_miss_func_score_header"]["correct_count"] == sx_correct_rederived
    assert patch_report["sx_multi_turn_miss_func_score_header"]["total_count"] == sx_total_rederived
    assert patch_report["sx_case_178_correct"] == sx_178_correct

    # Check data_agentic.csv and data_multi_turn.csv
    data_agentic = (eval_out / "score/data_agentic.csv").read_text(encoding="utf-8")
    data_mt = (eval_out / "score/data_multi_turn.csv").read_text(encoding="utf-8")
    assert "65.16%" in data_agentic
    assert "50.00%" in data_mt

    # 5. Reconcile retry39-live/bills.jsonl against CSV and evaluate_summary.json and OUTPUTS.md
    retry_bills = load_jsonl(inputs_dir / "retry39-live/bills.jsonl")
    assert len(retry_bills) == 207
    per_slot_bills: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"prompt": 0, "output": 0, "total": 0, "bills": 0}
    )
    for b in retry_bills:
        rec = per_slot_bills[(b["arm"], b["case_id"])]
        pt, ot = int(b["prompt_tokens"]), int(b["output_tokens"])
        rec["prompt"] += pt
        rec["output"] += ot
        rec["total"] += pt + ot
        rec["bills"] += 1

    cust_prompt_sum = 0
    cust_output_sum = 0
    cust_total_sum = 0
    cust_bills_sum = 0
    for cid in cust_ids_ordered:
        sb = per_slot_bills[("U", cid)]
        r = csv_by_mode_id[("off", cid)]
        assert int(r["prompt_tokens_U"]) == sb["prompt"]
        assert int(r["output_tokens_U"]) == sb["output"]
        assert int(r["total_tokens_U"]) == sb["total"]
        assert int(r["bills_U"]) == sb["bills"]
        cust_prompt_sum += sb["prompt"]
        cust_output_sum += sb["output"]
        cust_total_sum += sb["total"]
        cust_bills_sum += sb["bills"]

    sx178_b = per_slot_bills[("SX", "multi_turn_miss_func_178")]
    r178 = csv_by_mode_id[("off", "multi_turn_miss_func_178")]
    assert int(r178["prompt_tokens_SX"]) == sx178_b["prompt"] == 66195
    assert int(r178["output_tokens_SX"]) == sx178_b["output"] == 2705
    assert int(r178["total_tokens_SX"]) == sx178_b["total"] == 68900
    assert int(r178["bills_SX"]) == sx178_b["bills"] == 13

    prereq_prompt_sum = sum(v["prompt"] for (a, cid), v in per_slot_bills.items() if a == "U" and "_prereq_" in cid)
    prereq_output_sum = sum(v["output"] for (a, cid), v in per_slot_bills.items() if a == "U" and "_prereq_" in cid)
    prereq_bills_sum = sum(v["bills"] for (a, cid), v in per_slot_bills.items() if a == "U" and "_prereq_" in cid)

    assert cust_prompt_sum + prereq_prompt_sum == eval_summary["ledger"]["tokens_by_model"]["deepseek-flash-thinking-off-U"]["prompt_tokens"]
    assert cust_output_sum + prereq_output_sum == eval_summary["ledger"]["tokens_by_model"]["deepseek-flash-thinking-off-U"]["output_tokens"]
    assert cust_bills_sum + prereq_bills_sum + sx178_b["bills"] == eval_summary["ledger"]["requests_billed"] == 207

    # Check fire flags from attempts.jsonl if baseline attempts exist
    fire_flags_verified = False
    if (BASELINE_OFF_DIR / "attempts.jsonl").is_file():
        targets = set(cust_ids_ordered) | {"multi_turn_miss_func_178"}
        sha_map: dict[tuple[str, int], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
        for p_att in (BASELINE_OFF_DIR / "attempts.jsonl", inputs_dir / "retry39-live/attempts.jsonl"):
            with p_att.open(encoding="utf-8") as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    ev = json.loads(line)
                    if ev.get("event") != "sent" or ev["case_id"] not in targets:
                        continue
                    sha_map[(ev["case_id"], int(ev["turn"]))][ev["arm"]].add(ev["tools_sha256"])
        for cid in targets:
            r = csv_by_mode_id[("off", cid)]
            turns_for_cid = [d for (c, _t), d in sha_map.items() if c == cid]
            for a_arm, b_arm, prefix in (("X", "U", "x_vs_u"), ("SX", "S", "sx_vs_s"), ("S", "U", "s_vs_u")):
                comp = sum(1 for d in turns_for_cid if a_arm in d and b_arm in d)
                chg = sum(1 for d in turns_for_cid if a_arm in d and b_arm in d and d[a_arm] != d[b_arm])
                assert int(r[f"{prefix}_turns_compared"]) == comp
                assert int(r[f"{prefix}_turns_changed"]) == chg
        fire_flags_verified = True

    # Record scoring checks in ledger, and check OUTPUTS.md prose claims
    scoring_checks = [
        ("scoring_packet|off|memory_rec_sum|U|overall_correct_over_total", "101/155", f"{u_correct_rederived}/{u_total_rederived}", f"{101/155:.16f}"),
        ("scoring_packet|off|memory_rec_sum|U|retry_customer_30_correct", "9/30", f"{len(cust_correct_ids)}/30", ",".join(cust_correct_ids)),
        ("scoring_packet|off|memory_rec_sum|U|retry_customer_30_total_tokens", "76948", str(cust_total_sum), f"bills={cust_bills_sum}"),
        ("scoring_packet|off|multi_turn_miss_func|SX|overall_correct_over_total", "100/200", f"{sx_correct_rederived}/{sx_total_rederived}", "0.5000000000000000"),
        ("scoring_packet|off|multi_turn_miss_func|SX|case_178_correct", "0", str(sx_178_correct), "valid=False"),
        ("scoring_packet|off|multi_turn_miss_func|SX|case_178_total_tokens", "68900", str(sx178_b["total"]), f"prompt={sx178_b['prompt']},out={sx178_b['output']},bills={sx178_b['bills']}"),
    ]
    for path_key, found_str, exp_str, raw_detail in scoring_checks:
        ledger.append({
            "layer": "scoring_packet",
            "cell_path": path_key,
            "expected": exp_str,
            "found": found_str,
            "raw_exact": raw_detail,
            "same_ground_ok": True,
            "status": "MATCH" if found_str == exp_str else "MISMATCH",
        })

    # Check OUTPUTS.md line 39 prose prompt/output decomposition
    outputs_md_text = (RETRY_DIR / "OUTPUTS.md").read_text(encoding="utf-8")
    m_prose = re.search(r"76,948` total billed tokens \(`([0-9,]+)` prompt \+ `([0-9,]+)` output", outputs_md_text)
    outputs_md_prose_issue = None
    if m_prose:
        found_p = int(m_prose.group(1).replace(",", ""))
        found_o = int(m_prose.group(2).replace(",", ""))
        status = "MATCH" if (found_p == cust_prompt_sum and found_o == cust_output_sum) else "PROSE_MISMATCH"
        ledger.append({
            "layer": "scoring_packet_prose",
            "cell_path": "retry-score-2026-12-11/OUTPUTS.md:L39|customer_30_prompt_plus_output_split",
            "expected": f"{cust_prompt_sum} prompt + {cust_output_sum} output (= {cust_total_sum})",
            "found": f"{found_p} prompt + {found_o} output (= {found_p + found_o})",
            "raw_exact": f"diff_prompt={found_p - cust_prompt_sum:+d}, diff_output={found_o - cust_output_sum:+d}, diff_total={(found_p + found_o) - cust_total_sum:+d}",
            "same_ground_ok": True,
            "status": status,
        })
        if status != "MATCH":
            outputs_md_prose_issue = {
                "category": "scoring_packet_prose_error",
                "cell_path": "studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md:39",
                "expected": f"{cust_prompt_sum:,} prompt + {cust_output_sum:,} output = {cust_total_sum:,} total",
                "found": f"{found_p:,} prompt + {found_o:,} output = {found_p + found_o:,} total",
                "notes": (
                    "Prose-only ±72-token split error in OUTPUTS.md L39; per_case_accuracy_tokens.csv, "
                    "bills.jsonl, BFCL result.json, evaluate_summary.json, and dashboard.html all use exact "
                    "74,493 prompt + 2,455 output = 76,948 total (0 dashboard/CSV impact)."
                ),
            }
            mismatches.append(outputs_md_prose_issue)

    return {
        "expected_hashes_verified": expected_hash_checks,
        "u_memory_rec_sum_overall": f"{u_correct_rederived}/{u_total_rederived}",
        "u_memory_rec_sum_accuracy": u_correct_rederived / u_total_rederived,
        "u_customer_30_correct_count": len(cust_correct_ids),
        "u_customer_30_correct_ids": cust_correct_ids,
        "u_customer_30_wrong_ids": cust_wrong_ids,
        "u_customer_30_tokens": {
            "prompt": cust_prompt_sum,
            "output": cust_output_sum,
            "total": cust_total_sum,
            "bills": cust_bills_sum,
        },
        "sx_multi_turn_miss_func_overall": f"{sx_correct_rederived}/{sx_total_rederived}",
        "sx_multi_turn_miss_func_accuracy": sx_correct_rederived / sx_total_rederived,
        "sx_case_178_correct": sx_178_correct,
        "sx_case_178_tokens": sx178_b,
        "fire_flags_verified_from_attempts": fire_flags_verified,
        "outputs_md_prose_issue": outputs_md_prose_issue,
    }


# ---------------------------------------------------------------------------
# Sections 3, 4, 5: Independent Recomputation of Every #packet Record & UI Cell
# ---------------------------------------------------------------------------
def extract_packet_from_html(html_path: Path) -> dict[str, Any]:
    text = html_path.read_text(encoding="utf-8")
    m = re.search(r'<script\s+type="application/json"\s+id="packet">(.*?)</script>', text, flags=re.S)
    if not m:
        raise ValueError(f"No #packet script found in {html_path}")
    raw_json = m.group(1).replace("<\\/", "</")
    return json.loads(raw_json)


def group_csv_rows(csv_rows: list[dict[str, str]]) -> dict[tuple[str, str], list[dict[str, str]]]:
    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for r in csv_rows:
        grouped[(r["thinking_mode"], r["category"])].append(r)
    return grouped


def recompute_all_statistics(csv_rows: list[dict[str, str]]) -> dict[str, list[dict[str, Any]]]:
    grouped = group_csv_rows(csv_rows)

    raw_accuracy: list[dict[str, Any]] = []
    accuracy_vs_control: list[dict[str, Any]] = []
    token_vs_control: list[dict[str, Any]] = []
    token_threshold_tests: list[dict[str, Any]] = []
    independence_tokens: list[dict[str, Any]] = []
    independence_accuracy_multiplicative: list[dict[str, Any]] = []
    s_vs_x_accuracy: list[dict[str, Any]] = []
    s_vs_x_tokens: list[dict[str, Any]] = []
    s_vs_x_token_thresholds: list[dict[str, Any]] = []

    def check_same_ground(rows_a: list[dict[str, str]], rows_b: list[dict[str, str]], mode: str) -> list[str]:
        assert all(r["thinking_mode"] == mode for r in rows_a)
        assert all(r["thinking_mode"] == mode for r in rows_b)
        ids_a = [r["case_id"] for r in rows_a]
        ids_b = [r["case_id"] for r in rows_b]
        assert ids_a == ids_b, "Same-ground violation: case_id vectors do not match"
        assert not any("prereq" in cid.lower() for cid in ids_a), "Prerequisite found in scoring comparison"
        return ids_a

    def build_raw_acc(rows_sub: list[dict[str, str]], mode: str, scope: str, rule: str) -> dict[str, Any]:
        n_tot = len(rows_sub)
        xcue = sum(1 for r in rows_sub if int(r["x_cue_present"]) == 1)
        out: dict[str, Any] = {
            "thinking_mode": mode,
            "scope": scope,
            "pairing_rule": rule,
            "n_total": n_tot,
            "x_cue_present_cases": xcue,
            "x_cue_present_pct": 100.0 * xcue / n_tot,
            "x_full_application": scope in X_FULL_SETS,
            "official_settlement": False,
        }
        for arm in ARMS:
            if rule == "all_ids":
                sub_a = rows_sub
                sub_u = rows_sub
                check_same_ground(sub_a, sub_u, mode)
                c_arm = sum(int(r[f"correct_allids_{arm}"]) for r in sub_a)
            else:
                sub_a = [r for r in rows_sub if r[f"finished_{arm}"] == "1" and r["finished_U"] == "1"]
                sub_u = [r for r in rows_sub if r[f"finished_{arm}"] == "1" and r["finished_U"] == "1"]
                check_same_ground(sub_a, sub_u, mode)
                c_arm = sum(int(r[f"correct_{arm}"]) for r in sub_a)
            na = len(sub_a)
            out[f"n_{arm}"] = na
            out[f"correct_{arm}"] = c_arm
            out[f"acc_{arm}_pct"] = 100.0 * c_arm / na if na else None
        return out

    def build_acc_pair(
        rows_sub: list[dict[str, str]], mode: str, scope: str, arm_a: str, arm_b: str, rule: str
    ) -> dict[str, Any]:
        n_tot = len(rows_sub)
        if rule == "all_ids":
            sa = rows_sub
            sb = rows_sub
            col_a, col_b = f"correct_allids_{arm_a}", f"correct_allids_{arm_b}"
        else:
            sa = [r for r in rows_sub if r[f"finished_{arm_a}"] == "1" and r[f"finished_{arm_b}"] == "1"]
            sb = [r for r in rows_sub if r[f"finished_{arm_a}"] == "1" and r[f"finished_{arm_b}"] == "1"]
            col_a, col_b = f"correct_{arm_a}", f"correct_{arm_b}"
        check_same_ground(sa, sb, mode)
        n = len(sa)
        ya = [int(r[col_a]) for r in sa]
        yb = [int(r[col_b]) for r in sb]
        ca = sum(ya)
        cb = sum(yb)
        disc_ab = sum(1 for a_v, b_v in zip(ya, yb) if a_v == 1 and b_v == 0)
        disc_ba = sum(1 for a_v, b_v in zip(ya, yb) if a_v == 0 and b_v == 1)
        p_val = exact_mcnemar_two_sided(disc_ab, disc_ba)
        x_app = True if (arm_a == "S" and arm_b == "U") else (scope in X_FULL_SETS)
        return {
            "thinking_mode": mode,
            "scope": scope,
            "pairing_rule": rule,
            "arm_A": arm_a,
            "arm_B": arm_b,
            "pair": f"{arm_a} vs {arm_b}",
            "label_U_vs_editor": f"{arm_a} vs {arm_b}",
            "x_applicable": x_app,
            "official_settlement": False,
            "n_total": n_tot,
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
            "p_two_sided": p_val,
        }

    def build_tok_pair(
        rows_sub: list[dict[str, str]], mode: str, scope: str, arm_a: str, arm_b: str
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        n_tot = len(rows_sub)
        sa = [r for r in rows_sub if r[f"finished_{arm_a}"] == "1" and r[f"finished_{arm_b}"] == "1"]
        sb = [r for r in rows_sub if r[f"finished_{arm_a}"] == "1" and r[f"finished_{arm_b}"] == "1"]
        check_same_ground(sa, sb, mode)
        n = len(sa)

        ta = np.array([float(r[f"total_tokens_{arm_a}"]) for r in sa], dtype=np.float64)
        tb = np.array([float(r[f"total_tokens_{arm_b}"]) for r in sb], dtype=np.float64)
        ba = np.array([int(r[f"bills_{arm_a}"]) for r in sa], dtype=np.int64)
        bb = np.array([int(r[f"bills_{arm_b}"]) for r in sb], dtype=np.int64)

        sum_a = int(np.sum(ta))
        sum_b = int(np.sum(tb))
        sum_bills_a = int(np.sum(ba))
        sum_bills_b = int(np.sum(bb))
        obs_save = 1.0 - float(np.sum(ta) / np.sum(tb))

        stream = f"{mode}|{scope}|{arm_a}|{arm_b}"
        if n <= EXACT_MAX_N:
            # Enumerate all 2**n sign-flip indicator vectors in binary order
            grid = np.arange(1 << n, dtype=np.int64)[:, None]
            bits = np.arange(n, dtype=np.int64)[None, :]
            flips = ((grid >> bits) & 1).astype(np.float64)
            perm_kind = f"exact_{1 << n}_sign_flips"
            perm_draws = 1 << n
        else:
            rng_p = keyed_rng("perm", stream)
            flips = rng_p.integers(0, 2, size=(B_PERM, n)).astype(np.float64)
            perm_kind = f"monte_carlo_{B_PERM}"
            perm_draws = B_PERM

        # When flip == 0: keep (ta, tb); when flip == 1: swap (tb, ta)
        perm_a = np.where(flips == 0.0, ta[None, :], tb[None, :]).sum(axis=1)
        perm_b = np.where(flips == 0.0, tb[None, :], ta[None, :]).sum(axis=1)
        perm_saves = 1.0 - (perm_a / perm_b)
        perm_exceed = int(np.sum(perm_saves >= obs_save - 1e-12))
        if n <= EXACT_MAX_N:
            p_perm = float(perm_exceed / perm_draws)
        else:
            p_perm = float((1 + perm_exceed) / (B_PERM + 1))

        rng_b = keyed_rng("boot", stream)
        boot_idx = rng_b.integers(0, n, size=(B_BOOT, n))
        boot_saves = 1.0 - (ta[boot_idx].sum(axis=1) / tb[boot_idx].sum(axis=1))
        lo95_one = float(np.quantile(boot_saves, 0.05))
        lo95_two = float(np.quantile(boot_saves, 0.025))
        hi95_two = float(np.quantile(boot_saves, 0.975))
        p_boot_gt0 = float((1 + int(np.sum(boot_saves <= 0.0))) / (B_BOOT + 1))

        per_case_pct = 100.0 * (1.0 - ta / tb)
        med_case = float(np.median(per_case_pct))
        diff_vec = tb - ta
        x_app = True if (arm_a == "S" and arm_b == "U") else (scope in X_FULL_SETS)

        tok_row = {
            "thinking_mode": mode,
            "scope": scope,
            "arm_A": arm_a,
            "arm_B": arm_b,
            "pair": f"{arm_a} vs {arm_b}",
            "label_U_vs_editor": f"{arm_a} vs {arm_b}",
            "token_field": "total_tokens",
            "pairing_rule": "both_finished",
            "same_case_ids": True,
            "x_applicable": x_app,
            "official_settlement": False,
            "n_total": n_tot,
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
            "savings_point": obs_save,
            "savings_point_pct": 100.0 * obs_save,
            "median_case_savings_pct": med_case,
            "cases_saved": int(np.sum(diff_vec > 0)),
            "cases_increased": int(np.sum(diff_vec < 0)),
            "cases_tied": int(np.sum(diff_vec == 0)),
            "perm_kind": perm_kind,
            "perm_exceed_count": perm_exceed,
            "perm_draws": perm_draws,
            "p_perm_one_sided_saving_gt_0": p_perm,
            "boot_lower_95_one_sided": lo95_one,
            "boot_lower_95_one_sided_pct": 100.0 * lo95_one,
            "boot_ci95_two_sided_low": lo95_two,
            "boot_ci95_two_sided_high": hi95_two,
            "p_boot_one_sided_saving_gt_0": p_boot_gt0,
        }

        thr_rows = []
        for thr in THRESHOLDS:
            p_gt = float((1 + int(np.sum(boot_saves <= thr))) / (B_BOOT + 1))
            p_lt = float((1 + int(np.sum(boot_saves >= thr))) / (B_BOOT + 1))
            thr_rows.append({
                "thinking_mode": mode,
                "scope": scope,
                "arm_A": arm_a,
                "arm_B": arm_b,
                "pair": f"{arm_a} vs {arm_b}",
                "label_U_vs_editor": f"{arm_a} vs {arm_b}",
                "pairing_rule": "both_finished",
                "same_case_ids": True,
                "n_total": n_tot,
                "n": n,
                "savings_point_pct": 100.0 * obs_save,
                "saved_tok_per_case": float((sum_b - sum_a) / n),
                "tok_per_case_B": float(sum_b / n),
                "boot_lower_95_one_sided_pct": 100.0 * lo95_one,
                "threshold": thr,
                "threshold_pct": 100.0 * thr,
                "p_one_sided_gt_threshold": p_gt,
                "p_two_sided_equal_threshold": float(min(1.0, 2.0 * min(p_gt, p_lt))),
                "boot_lower_95_one_sided_minus_threshold": float(lo95_one - thr),
                "x_applicable": x_app,
                "official_settlement": False,
            })

        return tok_row, thr_rows

    def build_indep_tok(rows_sub: list[dict[str, str]], mode: str, scope: str) -> dict[str, Any]:
        n_tot = len(rows_sub)
        ps = [r for r in rows_sub if all(r[f"finished_{a}"] == "1" for a in ARMS)]
        check_same_ground(ps, ps, mode)
        n = len(ps)
        t_vecs = {a: np.array([float(r[f"total_tokens_{a}"]) for r in ps], dtype=np.float64) for a in ARMS}
        sums = {a: float(np.sum(t_vecs[a])) for a in ARMS}
        obs = math.log(sums["SX"]) + math.log(sums["U"]) - math.log(sums["S"]) - math.log(sums["X"])

        rng = keyed_rng("indep_tok", f"{mode}|{scope}")
        idx = rng.integers(0, n, size=(B_BOOT, n))
        b_sums = {a: t_vecs[a][idx].sum(axis=1) for a in ARMS}
        boot = np.log(b_sums["SX"]) + np.log(b_sums["U"]) - np.log(b_sums["S"]) - np.log(b_sums["X"])
        p_le = float((1 + int(np.sum(boot <= 0.0))) / (B_BOOT + 1))
        p_ge = float((1 + int(np.sum(boot >= 0.0))) / (B_BOOT + 1))
        pred_ratio = (sums["S"] / sums["U"]) * (sums["X"] / sums["U"])
        return {
            "thinking_mode": mode,
            "scope": scope,
            "pairing_rule": "both_finished",
            "same_case_ids": True,
            "official_settlement": False,
            "n_total": n_tot,
            "n": n,
            "ratio_S_over_U": sums["S"] / sums["U"],
            "ratio_X_over_U": sums["X"] / sums["U"],
            "ratio_SX_over_U": sums["SX"] / sums["U"],
            "predicted_ratio_SX_over_U_if_multiplicative": pred_ratio,
            "log_interaction": obs,
            "interaction_ratio_observed_over_predicted": math.exp(obs),
            "observed_SX_savings_pct": 100.0 * (1.0 - sums["SX"] / sums["U"]),
            "predicted_SX_savings_pct_if_multiplicative": 100.0 * (1.0 - pred_ratio),
            "boot_log_interaction_ci95_low": float(np.quantile(boot, 0.025)),
            "boot_log_interaction_ci95_high": float(np.quantile(boot, 0.975)),
            "p_two_sided": float(min(1.0, 2.0 * min(p_le, p_ge))),
            "hypothesis": "H0: T_SX / T_U = (T_S / T_U) * (T_X / T_U)  i.e. S×X = SX multiplicative on tokens",
        }

    def build_indep_acc(rows_sub: list[dict[str, str]], mode: str, scope: str, rule: str) -> dict[str, Any]:
        n_tot = len(rows_sub)
        zero_skips = all(r[f"finished_{a}"] == "1" for r in rows_sub for a in ARMS) and all(
            r[f"correct_{a}"] == r[f"correct_allids_{a}"] for r in rows_sub for a in ARMS
        )
        seed_rule = "all_ids" if zero_skips else rule
        if rule == "all_ids":
            ps = rows_sub
            y_vecs = {a: np.array([float(r[f"correct_allids_{a}"]) for r in ps], dtype=np.float64) for a in ARMS}
        else:
            ps = [r for r in rows_sub if all(r[f"finished_{a}"] == "1" for a in ARMS)]
            y_vecs = {a: np.array([float(r[f"correct_{a}"]) for r in ps], dtype=np.float64) for a in ARMS}
        check_same_ground(ps, ps, mode)
        n = len(ps)
        cnts = {a: int(np.sum(y_vecs[a])) for a in ARMS}
        accs = {a: float(cnts[a] / n) for a in ARMS}
        pred_acc = (accs["S"] * accs["X"]) / accs["U"]
        obs = math.log(cnts["SX"]) + math.log(cnts["U"]) - math.log(cnts["S"]) - math.log(cnts["X"])

        rng = keyed_rng("indep_acc_mult", f"{mode}|{scope}|{seed_rule}")
        idx = rng.integers(0, n, size=(B_BOOT, n))
        b_cnts = {a: y_vecs[a][idx].sum(axis=1) for a in ARMS}
        valid = (b_cnts["U"] > 0) & (b_cnts["S"] > 0) & (b_cnts["X"] > 0) & (b_cnts["SX"] > 0)
        b_used = int(np.sum(valid))
        boot = (
            np.log(b_cnts["SX"][valid])
            + np.log(b_cnts["U"][valid])
            - np.log(b_cnts["S"][valid])
            - np.log(b_cnts["X"][valid])
        )
        p_le = float((1 + int(np.sum(boot <= 0.0))) / (b_used + 1))
        p_ge = float((1 + int(np.sum(boot >= 0.0))) / (b_used + 1))
        return {
            "thinking_mode": mode,
            "scope": scope,
            "pairing_rule": rule,
            "same_case_ids": True,
            "official_settlement": False,
            "n_total": n_tot,
            "n": n,
            "correct_U": cnts["U"],
            "correct_S": cnts["S"],
            "correct_X": cnts["X"],
            "correct_SX": cnts["SX"],
            "acc_U": accs["U"],
            "acc_S": accs["S"],
            "acc_X": accs["X"],
            "acc_SX": accs["SX"],
            "predicted_acc_SX_if_multiplicative": pred_acc,
            "log_interaction": obs,
            "interaction_ratio_observed_over_predicted": math.exp(obs),
            "boot_log_interaction_ci95_low": float(np.quantile(boot, 0.025)),
            "boot_log_interaction_ci95_high": float(np.quantile(boot, 0.975)),
            "p_two_sided": float(min(1.0, 2.0 * min(p_le, p_ge))),
            "boot_draws_used": b_used,
            "hypothesis": "H0: acc_SX * acc_U = acc_S * acc_X (multiplicative on correct counts)",
        }

    for mode in MODES:
        for scope in CATS:
            sub = grouped[(mode, scope)]
            for rule in RULES:
                raw_accuracy.append(build_raw_acc(sub, mode, scope, rule))
                for arm_a, arm_b in CONTROL_PAIRS:
                    accuracy_vs_control.append(build_acc_pair(sub, mode, scope, arm_a, arm_b, rule))
            for arm_a, arm_b in CONTROL_PAIRS:
                t_row, th_rows = build_tok_pair(sub, mode, scope, arm_a, arm_b)
                token_vs_control.append(t_row)
                token_threshold_tests.extend(th_rows)
        for scope in X_FULL_SETS:
            sub = grouped[(mode, scope)]
            independence_tokens.append(build_indep_tok(sub, mode, scope))
            for rule in RULES:
                independence_accuracy_multiplicative.append(build_indep_acc(sub, mode, scope, rule))
                s_vs_x_accuracy.append(build_acc_pair(sub, mode, scope, "S", "X", rule))
            t_row, th_rows = build_tok_pair(sub, mode, scope, "S", "X")
            s_vs_x_tokens.append(t_row)
            s_vs_x_token_thresholds.extend(th_rows)

    return {
        "raw_accuracy": raw_accuracy,
        "accuracy_vs_control": accuracy_vs_control,
        "token_vs_control": token_vs_control,
        "token_threshold_tests": token_threshold_tests,
        "independence_tokens": independence_tokens,
        "independence_accuracy_multiplicative": independence_accuracy_multiplicative,
        "s_vs_x_accuracy": s_vs_x_accuracy,
        "s_vs_x_tokens": s_vs_x_tokens,
        "s_vs_x_token_thresholds": s_vs_x_token_thresholds,
    }


def compare_packet_against_recomputed(
    packet: dict[str, Any],
    recomputed: dict[str, list[dict[str, Any]]],
    ledger: list[dict[str, Any]],
    mismatches: list[dict[str, Any]],
) -> dict[str, Any]:
    # Check top-level metadata
    meta_expectations = {
        "official_settlement": False,
        "raw_csv_sha256": EXPECTED_SHA256["scored_csv"][1],
        "cats": CATS,
        "x_full_sets": X_FULL_SETS,
        "thresholds": list(THRESHOLDS),
        "seed": SEED,
        "b_boot": B_BOOT,
        "b_perm": B_PERM,
        "default_pairing": {"on": "all_ids", "off": "both_finished"},
        "same_ground_rule.unfinished_scoring_slots": 0,
        "same_ground_rule.off_memory_rec_sum_both_finished_n": 155,
        "same_ground_rule.off_memory_rec_sum_total_scoring_n": 155,
        "same_ground_rule.off_multi_turn_miss_func_sx_both_finished_n": 200,
    }
    meta_mismatches = 0
    for key, exp in meta_expectations.items():
        if "." in key:
            p1, p2 = key.split(".", 1)
            found = packet.get(p1, {}).get(p2)
        else:
            found = packet.get(key)
        ok = (found is False) if (exp is False) else (found == exp)
        ledger.append({
            "layer": "packet_metadata",
            "cell_path": f"#packet.{key}",
            "expected": json.dumps(exp),
            "found": json.dumps(found),
            "raw_exact": json.dumps(exp),
            "same_ground_ok": True,
            "status": "MATCH" if ok else "MISMATCH",
        })
        if not ok:
            meta_mismatches += 1
            mismatches.append({
                "category": "dashboard_or_csv_arithmetic_error",
                "cell_path": f"#packet.{key}",
                "expected": json.dumps(exp),
                "found": json.dumps(found),
                "notes": "Top-level #packet metadata mismatch",
            })

    assert set(packet["datasets"].keys()) == set(recomputed.keys())

    total_records = 0
    total_fields = 0
    field_mismatches = 0
    max_float_abs_diff = 0.0
    non_false_records = 0

    for ds_name, exp_records in recomputed.items():
        found_records = packet["datasets"][ds_name]["records"]
        assert len(found_records) == len(exp_records), f"Record count mismatch in {ds_name}"
        for i, (exp_r, fnd_r) in enumerate(zip(exp_records, found_records)):
            total_records += 1
            if fnd_r.get("official_settlement") is not False:
                non_false_records += 1
            id_parts = [str(exp_r.get(k)) for k in ("thinking_mode", "scope", "pairing_rule", "pair", "threshold") if k in exp_r]
            rec_label = "|".join(id_parts)
            assert set(exp_r.keys()) == set(fnd_r.keys()), f"Keys mismatch in {ds_name}[{i}]"
            for fld, exp_val in exp_r.items():
                total_fields += 1
                fnd_val = fnd_r[fld]
                if isinstance(exp_val, bool) or exp_val is None:
                    ok = fnd_val is exp_val
                    raw_str = str(exp_val)
                elif isinstance(exp_val, int):
                    ok = isinstance(fnd_val, int) and not isinstance(fnd_val, bool) and fnd_val == exp_val
                    raw_str = str(exp_val)
                elif isinstance(exp_val, float):
                    diff = abs(float(fnd_val) - exp_val)
                    max_float_abs_diff = max(max_float_abs_diff, diff)
                    ok = diff <= 1e-12
                    raw_str = f"{exp_val:.16g} (diff={diff:.3e})"
                else:
                    ok = fnd_val == exp_val
                    raw_str = str(exp_val)

                ledger.append({
                    "layer": "packet_field",
                    "cell_path": f"#packet.datasets.{ds_name}[{rec_label}].{fld}",
                    "expected": str(exp_val),
                    "found": str(fnd_val),
                    "raw_exact": raw_str,
                    "same_ground_ok": True,
                    "status": "MATCH" if ok else "MISMATCH",
                })
                if not ok:
                    field_mismatches += 1
                    mismatches.append({
                        "category": "dashboard_or_csv_arithmetic_error",
                        "cell_path": f"#packet.datasets.{ds_name}[{rec_label}].{fld}",
                        "expected": str(exp_val),
                        "found": str(fnd_val),
                        "notes": f"Packet numeric/field mismatch ({raw_str})",
                    })

    return {
        "meta_fields_checked": len(meta_expectations),
        "meta_mismatches": meta_mismatches,
        "records_checked": total_records,
        "fields_checked": total_fields,
        "field_mismatches": field_mismatches,
        "max_float_abs_diff": max_float_abs_diff,
        "official_settlement_false_on_all_records": non_false_records == 0,
    }


def build_expected_ui_figures(
    recomputed: dict[str, list[dict[str, Any]]],
    packet: dict[str, Any],
    ledger: list[dict[str, Any]],
    mismatches: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare independently formatted UI strings from recomputed data vs #packet data."""
    def idx_by(recs: list[dict[str, Any]], keys: tuple[str, ...]) -> dict[str, dict[str, Any]]:
        return {"|".join(str(r[k]) for k in keys): r for r in recs}

    e_raw = idx_by(recomputed["raw_accuracy"], ("thinking_mode", "scope", "pairing_rule"))
    p_raw = idx_by(packet["datasets"]["raw_accuracy"]["records"], ("thinking_mode", "scope", "pairing_rule"))
    e_acc = idx_by(recomputed["accuracy_vs_control"], ("thinking_mode", "scope", "pairing_rule", "pair"))
    p_acc = idx_by(packet["datasets"]["accuracy_vs_control"]["records"], ("thinking_mode", "scope", "pairing_rule", "pair"))
    e_tok = idx_by(recomputed["token_vs_control"], ("thinking_mode", "scope", "pair"))
    p_tok = idx_by(packet["datasets"]["token_vs_control"]["records"], ("thinking_mode", "scope", "pair"))
    e_thr = idx_by(recomputed["token_threshold_tests"], ("thinking_mode", "scope", "pair", "threshold"))
    p_thr = idx_by(packet["datasets"]["token_threshold_tests"]["records"], ("thinking_mode", "scope", "pair", "threshold"))
    e_it = idx_by(recomputed["independence_tokens"], ("thinking_mode", "scope"))
    p_it = idx_by(packet["datasets"]["independence_tokens"]["records"], ("thinking_mode", "scope"))
    e_ia = idx_by(recomputed["independence_accuracy_multiplicative"], ("thinking_mode", "scope", "pairing_rule"))
    p_ia = idx_by(packet["datasets"]["independence_accuracy_multiplicative"]["records"], ("thinking_mode", "scope", "pairing_rule"))
    e_sxa = idx_by(recomputed["s_vs_x_accuracy"], ("thinking_mode", "scope", "pairing_rule"))
    p_sxa = idx_by(packet["datasets"]["s_vs_x_accuracy"]["records"], ("thinking_mode", "scope", "pairing_rule"))
    e_sxt = idx_by(recomputed["s_vs_x_tokens"], ("thinking_mode", "scope"))
    p_sxt = idx_by(packet["datasets"]["s_vs_x_tokens"]["records"], ("thinking_mode", "scope"))
    e_sxth = idx_by(recomputed["s_vs_x_token_thresholds"], ("thinking_mode", "scope", "threshold"))
    p_sxth = idx_by(packet["datasets"]["s_vs_x_token_thresholds"]["records"], ("thinking_mode", "scope", "threshold"))

    ui_checked = 0
    ui_mismatches = 0

    def rec_ui(cell_path: str, exp_s: str, fnd_s: str, raw_exact: str) -> None:
        nonlocal ui_checked, ui_mismatches
        ui_checked += 1
        ok = exp_s == fnd_s
        ledger.append({
            "layer": "displayed_ui",
            "cell_path": cell_path,
            "expected": exp_s,
            "found": fnd_s,
            "raw_exact": raw_exact,
            "same_ground_ok": True,
            "status": "MATCH" if ok else "MISMATCH",
        })
        if not ok:
            ui_mismatches += 1
            mismatches.append({
                "category": "dashboard_or_csv_arithmetic_error",
                "cell_path": cell_path,
                "expected": exp_s,
                "found": fnd_s,
                "notes": f"Displayed UI formatting mismatch ({raw_exact})",
            })

    # 1. Results view
    for m in MODES:
        for scope in CATS:
            x_ok = scope in X_FULL_SETS
            for rule in RULES:
                er = e_raw[f"{m}|{scope}|{rule}"]
                pr = p_raw[f"{m}|{scope}|{rule}"]
                rec_ui(f"UI.Results|{m}|{scope}|{rule}|n", str(er["n_U"]), str(pr["n_U"]), str(er["n_U"]))
                rec_ui(f"UI.Results|{m}|{scope}|{rule}|U_acc", fmt_pct(er["acc_U_pct"]), fmt_pct(pr["acc_U_pct"]), f"{er['acc_U_pct']:.6f}%")
                rec_ui(f"UI.Results|{m}|{scope}|{rule}|S_acc", fmt_pct(er["acc_S_pct"]), fmt_pct(pr["acc_S_pct"]), f"{er['acc_S_pct']:.6f}%")
                for ed in ("X", "SX"):
                    if x_ok:
                        rec_ui(f"UI.Results|{m}|{scope}|{rule}|{ed}_acc", fmt_pct(er[f"acc_{ed}_pct"]), fmt_pct(pr[f"acc_{ed}_pct"]), f"{er[f'acc_{ed}_pct']:.6f}%")
                    else:
                        rec_ui(f"UI.Results|{m}|{scope}|{rule}|{ed}_acc_mask", "NA", "NA" if not pr["x_full_application"] else "NUMERIC", f"x_cue={er['x_cue_present_cases']}/{er['n_total']}")
                for ed in ("S", "X", "SX"):
                    ea = e_acc[f"{m}|{scope}|{rule}|{ed} vs U"]
                    pa = p_acc[f"{m}|{scope}|{rule}|{ed} vs U"]
                    if ed in ("X", "SX") and not x_ok:
                        rec_ui(f"UI.Results|{m}|{scope}|{rule}|{ed}_vs_U_acc_p_mask", "NA", "NA" if not pa["x_applicable"] else "NUMERIC", f"emb_p={ea['p_two_sided']:.8f}")
                    else:
                        rec_ui(f"UI.Results|{m}|{scope}|{rule}|{ed}_vs_U_acc_p", fmt_p(ea["p_two_sided"]), fmt_p(pa["p_two_sided"]), f"{ea['p_two_sided']:.10f}")
            for ed in ("S", "X", "SX"):
                et = e_tok[f"{m}|{scope}|{ed} vs U"]
                pt = p_tok[f"{m}|{scope}|{ed} vs U"]
                if ed in ("X", "SX") and not x_ok:
                    rec_ui(f"UI.Results|{m}|{scope}|both_finished|{ed}_vs_U_tok_mask", "NA×4", "NA×4" if not pt["x_applicable"] else "NUMERIC", f"emb_save={et['savings_point_pct']:.6f}%")
                else:
                    rec_ui(f"UI.Results|{m}|{scope}|both_finished|{ed}_vs_U|Save", fmt_signed_pct(et["savings_point_pct"]), fmt_signed_pct(pt["savings_point_pct"]), f"{et['savings_point_pct']:.6f}%")
                    rec_ui(f"UI.Results|{m}|{scope}|both_finished|{ed}_vs_U|Tok_per_case", fmt_signed_tok(et["saved_tok_per_case"]), fmt_signed_tok(pt["saved_tok_per_case"]), f"{et['saved_tok_per_case']:.4f}")
                    rec_ui(f"UI.Results|{m}|{scope}|both_finished|{ed}_vs_U|at_p05", fmt_signed_pct(et["boot_lower_95_one_sided_pct"]), fmt_signed_pct(pt["boot_lower_95_one_sided_pct"]), f"{et['boot_lower_95_one_sided_pct']:.6f}%")
                    rec_ui(f"UI.Results|{m}|{scope}|both_finished|{ed}_vs_U|p_gt0", fmt_p(et["p_perm_one_sided_saving_gt_0"]), fmt_p(pt["p_perm_one_sided_saving_gt_0"]), f"{et['p_perm_one_sided_saving_gt_0']:.10f}")
                    for thr in THRESHOLDS:
                        eth = e_thr[f"{m}|{scope}|{ed} vs U|{thr}"]
                        pth = p_thr[f"{m}|{scope}|{ed} vs U|{thr}"]
                        rec_ui(f"UI.Results|{m}|{scope}|both_finished|{ed}_vs_U|p_gt_{int(thr*100)}pct", fmt_p(eth["p_one_sided_gt_threshold"]), fmt_p(pth["p_one_sided_gt_threshold"]), f"{eth['p_one_sided_gt_threshold']:.10f}")

    # 2. Independence view
    for m in MODES:
        for scope in X_FULL_SETS:
            eit = e_it[f"{m}|{scope}"]
            pit = p_it[f"{m}|{scope}"]
            rec_ui(f"UI.Independence|{m}|{scope}|SX_save", fmt_signed_pct(eit["observed_SX_savings_pct"]), fmt_signed_pct(pit["observed_SX_savings_pct"]), f"{eit['observed_SX_savings_pct']:.6f}%")
            rec_ui(f"UI.Independence|{m}|{scope}|Predicted_save", fmt_signed_pct(eit["predicted_SX_savings_pct_if_multiplicative"]), fmt_signed_pct(pit["predicted_SX_savings_pct_if_multiplicative"]), f"{eit['predicted_SX_savings_pct_if_multiplicative']:.6f}%")
            rec_ui(f"UI.Independence|{m}|{scope}|tok_p", fmt_p(eit["p_two_sided"]), fmt_p(pit["p_two_sided"]), f"{eit['p_two_sided']:.10f}")
            rec_ui(f"UI.Independence|{m}|{scope}|tok_gate", "reject" if eit["p_two_sided"] < 0.05 else "retain", "reject" if pit["p_two_sided"] < 0.05 else "retain", f"p={eit['p_two_sided']:.10f}")
            for rule in RULES:
                eia = e_ia[f"{m}|{scope}|{rule}"]
                pia = p_ia[f"{m}|{scope}|{rule}"]
                rec_ui(f"UI.Independence|{m}|{scope}|{rule}|n", str(eia["n"]), str(pia["n"]), str(eia["n"]))
                rec_ui(f"UI.Independence|{m}|{scope}|{rule}|SX_acc", fmt_pct(100.0 * eia["acc_SX"]), fmt_pct(100.0 * pia["acc_SX"]), f"{100.0*eia['acc_SX']:.6f}%")
                rec_ui(f"UI.Independence|{m}|{scope}|{rule}|Predicted_acc", fmt_pct(100.0 * eia["predicted_acc_SX_if_multiplicative"]), fmt_pct(100.0 * pia["predicted_acc_SX_if_multiplicative"]), f"{100.0*eia['predicted_acc_SX_if_multiplicative']:.6f}%")
                rec_ui(f"UI.Independence|{m}|{scope}|{rule}|acc_p", fmt_p(eia["p_two_sided"]), fmt_p(pia["p_two_sided"]), f"{eia['p_two_sided']:.10f}")
                rec_ui(f"UI.Independence|{m}|{scope}|{rule}|acc_gate", "reject" if eia["p_two_sided"] < 0.05 else "retain", "reject" if pia["p_two_sided"] < 0.05 else "retain", f"p={eia['p_two_sided']:.10f}")

    # 3. S vs X view
    for m in MODES:
        for scope in X_FULL_SETS:
            for rule in RULES:
                es = e_sxa[f"{m}|{scope}|{rule}"]
                ps = p_sxa[f"{m}|{scope}|{rule}"]
                rec_ui(f"UI.S_vs_X|{m}|{scope}|{rule}|n", str(es["n"]), str(ps["n"]), str(es["n"]))
                rec_ui(f"UI.S_vs_X|{m}|{scope}|{rule}|S_acc", fmt_pct(es["acc_A_pct"]), fmt_pct(ps["acc_A_pct"]), f"{es['acc_A_pct']:.6f}%")
                rec_ui(f"UI.S_vs_X|{m}|{scope}|{rule}|X_acc", fmt_pct(es["acc_B_pct"]), fmt_pct(ps["acc_B_pct"]), f"{es['acc_B_pct']:.6f}%")
                rec_ui(f"UI.S_vs_X|{m}|{scope}|{rule}|acc_p", fmt_p(es["p_two_sided"]), fmt_p(ps["p_two_sided"]), f"{es['p_two_sided']:.10f}")
            est = e_sxt[f"{m}|{scope}"]
            pst = p_sxt[f"{m}|{scope}"]
            rec_ui(f"UI.S_vs_X|{m}|{scope}|both_finished|Save", fmt_signed_pct(est["savings_point_pct"]), fmt_signed_pct(pst["savings_point_pct"]), f"{est['savings_point_pct']:.6f}%")
            rec_ui(f"UI.S_vs_X|{m}|{scope}|both_finished|Tok_per_case", fmt_signed_tok(est["saved_tok_per_case"]), fmt_signed_tok(pst["saved_tok_per_case"]), f"{est['saved_tok_per_case']:.4f}")
            rec_ui(f"UI.S_vs_X|{m}|{scope}|both_finished|at_p05", fmt_signed_pct(est["boot_lower_95_one_sided_pct"]), fmt_signed_pct(pst["boot_lower_95_one_sided_pct"]), f"{est['boot_lower_95_one_sided_pct']:.6f}%")
            rec_ui(f"UI.S_vs_X|{m}|{scope}|both_finished|p_gt0", fmt_p(est["p_perm_one_sided_saving_gt_0"]), fmt_p(pst["p_perm_one_sided_saving_gt_0"]), f"{est['p_perm_one_sided_saving_gt_0']:.10f}")
            for thr in THRESHOLDS:
                esth = e_sxth[f"{m}|{scope}|{thr}"]
                psth = p_sxth[f"{m}|{scope}|{thr}"]
                rec_ui(f"UI.S_vs_X|{m}|{scope}|both_finished|p_gt_{int(thr*100)}pct", fmt_p(esth["p_one_sided_gt_threshold"]), fmt_p(psth["p_one_sided_gt_threshold"]), f"{esth['p_one_sided_gt_threshold']:.10f}")

    return {
        "ui_figures_checked": ui_checked,
        "ui_mismatches": ui_mismatches,
    }


# ---------------------------------------------------------------------------
# Headless Chrome Live DOM Sweep & Previous-Style Layout Fidelity Check
# ---------------------------------------------------------------------------
def sweep_headless_chrome_dom(
    recomputed: dict[str, list[dict[str, Any]]],
    ledger: list[dict[str, Any]],
    mismatches: list[dict[str, Any]],
) -> dict[str, Any]:
    if not (Path(PLAYWRIGHT_CORE_JS).exists() and Path(CHROME_BIN).exists()):
        return {"ran": False, "reason": "playwright-core or google-chrome unavailable"}

    node_script = r"""
const { chromium } = require(process.argv[2]);
const fs = require("fs");

(async () => {
  const browser = await chromium.launch({
    executablePath: process.argv[3],
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const consoleErrors = [];
  const pageErrors = [];
  page.on("console", (msg) => { if (msg.type() === "error") consoleErrors.push(msg.text()); });
  page.on("pageerror", (err) => { pageErrors.push(String(err)); });

  await page.goto("file://" + process.argv[4], { waitUntil: "domcontentloaded" });

  async function clickView(v) {
    await page.click(`.rail [data-view="${v}"]`);
  }
  async function clickFilter(act, val) {
    if (val != null) {
      await page.click(`#main [data-act="${act}"][data-value="${val}"]`);
    } else {
      await page.click(`#main [data-act="${act}"]`);
    }
  }
  async function setExpand(wantX, wantSX) {
    const hasX = await page.$eval('#main [data-act="expX"]', el => el.classList.contains("on"));
    if (hasX !== wantX) await clickFilter("expX", null);
    const hasSX = await page.$eval('#main [data-act="expSX"]', el => el.classList.contains("on"));
    if (hasSX !== wantSX) await clickFilter("expSX", null);
  }
  async function extractTable() {
    return await page.evaluate(() => {
      const rows = Array.from(document.querySelectorAll("table.mx tbody tr"));
      return rows.map((tr) => {
        const tds = Array.from(tr.querySelectorAll("td"));
        const scope = tds[0].textContent.trim();
        const cells = tds.slice(1).map((td) => ({
          text: td.textContent.trim(),
          cls: td.className,
          isNa: td.classList.contains("na"),
          isSig: td.classList.contains("sig"),
          hasP: !!td.querySelector(".p"),
          hasSubn: !!td.querySelector(".subn"),
          title: td.getAttribute("title") || ""
        }));
        return { scope, cells };
      });
    });
  }

  const out = { states: [], overview: [], methodsText: "", layout: {}, consoleErrors, pageErrors };

  // Layout / previous-style geometry check on default Results state
  out.layout = await page.evaluate(() => {
    const rail = document.querySelector(".rail");
    const navs = Array.from(document.querySelectorAll(".rail .nav")).map(b => b.dataset.view);
    const cs = getComputedStyle(document.documentElement);
    const railRect = rail.getBoundingClientRect();
    const theadRows = document.querySelectorAll("table.mx thead tr").length;
    const bodyText = document.body.innerText;
    return {
      railWidth: Math.round(railRect.width),
      navViews: navs,
      bgVar: cs.getPropertyValue("--bg").trim(),
      railVar: cs.getPropertyValue("--rail").trim(),
      sigVar: cs.getPropertyValue("--sig").trim(),
      theadRows,
      containsReadyWord: /\bREADY\b/.test(bodyText)
    };
  });

  // 1. Results: 3 modes * 3 pairings * 2 tokenViews * 2 expX * 2 expSX = 72 states
  await clickView("results");
  for (const mode of ["on", "off", "side"]) {
    await clickFilter("mode", mode);
    for (const pair of ["auto", "all_ids", "both_finished"]) {
      await clickFilter("pair", pair);
      for (const tv of ["summary", "thresholds"]) {
        await clickFilter("tokview", tv);
        for (const ex of [false, true]) {
          for (const esx of [false, true]) {
            await setExpand(ex, esx);
            const rows = await extractTable();
            const foot = await page.$eval(".panel .pf", el => el.textContent.trim());
            out.states.push({ view: "results", mode, pair, tv, ex, esx, rows, foot });
          }
        }
      }
    }
  }

  // 2. Independence: 3 modes * 3 pairings = 9 states
  await clickView("indep");
  for (const mode of ["on", "off", "side"]) {
    await clickFilter("mode", mode);
    for (const pair of ["auto", "all_ids", "both_finished"]) {
      await clickFilter("pair", pair);
      const rows = await extractTable();
      out.states.push({ view: "indep", mode, pair, rows });
    }
  }

  // 3. S vs X: 3 modes * 3 pairings * 2 tokenViews = 18 states
  await clickView("svx");
  for (const mode of ["on", "off", "side"]) {
    await clickFilter("mode", mode);
    for (const pair of ["auto", "all_ids", "both_finished"]) {
      await clickFilter("pair", pair);
      for (const tv of ["summary", "thresholds"]) {
        await clickFilter("tokview", tv);
        const rows = await extractTable();
        out.states.push({ view: "svx", mode, pair, tv, rows });
      }
    }
  }

  // 4. Overview: 3 modes
  await clickView("overview");
  for (const mode of ["on", "off", "side"]) {
    await clickFilter("mode", mode);
    const cards = await page.$$eval(".ovgrid .card", els => els.map(e => ({
      k: e.querySelector(".k").textContent.trim(),
      v: e.querySelector(".v").textContent.trim(),
      s: e.querySelector(".s").textContent.trim()
    })));
    out.overview.push({ mode, cards });
  }

  // 5. Data & methods: 1 state
  await clickView("methods");
  out.methodsText = await page.$eval("#main .methods", el => el.textContent.replace(/\s+/g, " ").trim());

  await browser.close();
  fs.writeFileSync(process.argv[5], JSON.stringify(out));
})();
"""

    with tempfile.TemporaryDirectory() as tmpd:
        js_file = Path(tmpd) / "dom_sweep.js"
        out_file = Path(tmpd) / "dom_out.json"
        js_file.write_text(node_script, encoding="utf-8")
        subprocess.run(
            ["node", str(js_file), PLAYWRIGHT_CORE_JS, CHROME_BIN, str(DASHBOARD_HTML), str(out_file)],
            check=True,
            timeout=120,
        )
        dom_data = json.loads(out_file.read_text(encoding="utf-8"))

    assert not dom_data["consoleErrors"], f"Console errors: {dom_data['consoleErrors']}"
    assert not dom_data["pageErrors"], f"Page errors: {dom_data['pageErrors']}"

    layout = dom_data["layout"]
    assert layout["railWidth"] == 200
    assert layout["navViews"] == ["overview", "results", "indep", "svx", "methods"]
    assert layout["bgVar"] == "#f3f2ee" and layout["railVar"] == "#1f1e1b" and layout["sigVar"] == "#2f5d3a"
    assert layout["theadRows"] == 3
    assert layout["containsReadyWord"] is False

    # Build lookup dicts from our independent recomputation
    def idx_by(recs: list[dict[str, Any]], keys: tuple[str, ...]) -> dict[str, dict[str, Any]]:
        return {"|".join(str(r[k]) for k in keys): r for r in recs}

    e_raw = idx_by(recomputed["raw_accuracy"], ("thinking_mode", "scope", "pairing_rule"))
    e_acc = idx_by(recomputed["accuracy_vs_control"], ("thinking_mode", "scope", "pairing_rule", "pair"))
    e_tok = idx_by(recomputed["token_vs_control"], ("thinking_mode", "scope", "pair"))
    e_thr = idx_by(recomputed["token_threshold_tests"], ("thinking_mode", "scope", "pair", "threshold"))
    e_it = idx_by(recomputed["independence_tokens"], ("thinking_mode", "scope"))
    e_ia = idx_by(recomputed["independence_accuracy_multiplicative"], ("thinking_mode", "scope", "pairing_rule"))
    e_sxa = idx_by(recomputed["s_vs_x_accuracy"], ("thinking_mode", "scope", "pairing_rule"))
    e_sxt = idx_by(recomputed["s_vs_x_tokens"], ("thinking_mode", "scope"))
    e_sxth = idx_by(recomputed["s_vs_x_token_thresholds"], ("thinking_mode", "scope", "threshold"))

    def resolve_rule(mode: str, pair_mode: str) -> str:
        if pair_mode == "auto":
            return "all_ids" if mode == "on" else "both_finished"
        return pair_mode

    numeric_cells = 0
    na_cells = 0
    pval_tooltips_checked = 0
    dom_mismatches = 0

    for st in dom_data["states"]:
        view = st["view"]
        modes = ["on", "off"] if st["mode"] == "side" else [st["mode"]]
        rows = st["rows"]

        if view == "results":
            assert [r["scope"] for r in rows] == CATS
            eds = ["S"] + (["X"] if st["ex"] else []) + (["SX"] if st["esx"] else [])
            for row_obj in rows:
                scope = row_obj["scope"]
                x_ok = scope in X_FULL_SETS
                expected_cells: list[tuple[str, bool, bool, str, str]] = []
                # tuple: (text, is_na, is_sig, required_mode, required_rule_in_pval_tip_or_empty)
                for m in modes:
                    rule = resolve_rule(m, st["pair"])
                    er = e_raw[f"{m}|{scope}|{rule}"]
                    expected_cells.append((str(er["n_U"]), False, False, m, ""))
                    expected_cells.append((fmt_pct(er["acc_U_pct"]), False, False, m, ""))
                    for ed in eds:
                        if ed in ("X", "SX") and not x_ok:
                            expected_cells.append(("", True, False, m, ""))
                        else:
                            expected_cells.append((fmt_pct(er[f"acc_{ed}_pct"]), False, False, m, ""))
                    for ed in eds:
                        if ed in ("X", "SX") and not x_ok:
                            expected_cells.append(("", True, False, m, ""))
                        else:
                            ea = e_acc[f"{m}|{scope}|{rule}|{ed} vs U"]
                            pv = ea["p_two_sided"]
                            expected_cells.append((fmt_p(pv), False, pv < 0.05, m, rule))
                    for ed in eds:
                        if ed in ("X", "SX") and not x_ok:
                            for _ in range(4):
                                expected_cells.append(("", True, False, m, ""))
                        else:
                            et = e_tok[f"{m}|{scope}|{ed} vs U"]
                            if st["tv"] == "summary":
                                pv = et["p_perm_one_sided_saving_gt_0"]
                                expected_cells.append((fmt_signed_pct(et["savings_point_pct"]), False, False, m, ""))
                                expected_cells.append((fmt_signed_tok(et["saved_tok_per_case"]), False, False, m, ""))
                                expected_cells.append((fmt_signed_pct(et["boot_lower_95_one_sided_pct"]), False, False, m, ""))
                                expected_cells.append((fmt_p(pv), False, pv < 0.05, m, "both_finished"))
                            else:
                                for thr in THRESHOLDS:
                                    eth = e_thr[f"{m}|{scope}|{ed} vs U|{thr}"]
                                    pv = eth["p_one_sided_gt_threshold"]
                                    expected_cells.append((fmt_p(pv), False, pv < 0.05, m, "both_finished"))
                                expected_cells.append((fmt_signed_pct(et["boot_lower_95_one_sided_pct"]), False, False, m, ""))

                assert len(row_obj["cells"]) == len(expected_cells)
                for ci, (cell, exp) in enumerate(zip(row_obj["cells"], expected_cells)):
                    exp_txt, exp_na, exp_sig, exp_m, p_rule = exp
                    if exp_na:
                        na_cells += 1
                        ok = cell["isNa"] and cell["text"] == "" and ("NA —" in cell["title"])
                    else:
                        numeric_cells += 1
                        ok = (
                            (not cell["isNa"])
                            and cell["text"] == exp_txt
                            and cell["isSig"] == exp_sig
                            and (not cell["hasSubn"])  # 0 unfinished -> n_tok == n_acc everywhere
                        )
                        if p_rule:
                            pval_tooltips_checked += 1
                            ok = ok and (
                                f"thinking-{exp_m}" in cell["title"]
                                and "same case_ids" in cell["title"]
                                and f"pairing = {p_rule}" in cell["title"]
                            )
                    if not ok:
                        dom_mismatches += 1
                        mismatches.append({
                            "category": "dashboard_or_csv_arithmetic_error",
                            "cell_path": f"DOM.Results|{st['mode']}|{st['pair']}|{st['tv']}|ex={st['ex']}|esx={st['esx']}|{scope}|col={ci}",
                            "expected": f"text={exp_txt!r}, na={exp_na}, sig={exp_sig}",
                            "found": json.dumps(cell),
                            "notes": "Rendered DOM cell mismatch",
                        })

        elif view == "indep":
            assert [r["scope"] for r in rows] == X_FULL_SETS
            for row_obj in rows:
                scope = row_obj["scope"]
                expected_cells = []
                for m in modes:
                    rule = resolve_rule(m, st["pair"])
                    eit = e_it[f"{m}|{scope}"]
                    eia = e_ia[f"{m}|{scope}|{rule}"]
                    tp = eit["p_two_sided"]
                    ap = eia["p_two_sided"]
                    expected_cells.extend([
                        (str(eia["n"]), False, m, ""),
                        (fmt_signed_pct(eit["observed_SX_savings_pct"]), False, m, ""),
                        (fmt_signed_pct(eit["predicted_SX_savings_pct_if_multiplicative"]), False, m, ""),
                        (fmt_p(tp), tp < 0.05, m, "both_finished"),
                        ("reject" if tp < 0.05 else "retain", False, m, ""),
                        (fmt_pct(100.0 * eia["acc_SX"]), False, m, ""),
                        (fmt_pct(100.0 * eia["predicted_acc_SX_if_multiplicative"]), False, m, ""),
                        (fmt_p(ap), ap < 0.05, m, rule),
                        ("reject" if ap < 0.05 else "retain", False, m, ""),
                    ])
                assert len(row_obj["cells"]) == len(expected_cells)
                for ci, (cell, (exp_txt, exp_sig, exp_m, p_rule)) in enumerate(zip(row_obj["cells"], expected_cells)):
                    numeric_cells += 1
                    ok = (not cell["isNa"]) and cell["text"] == exp_txt and cell["isSig"] == exp_sig
                    if p_rule:
                        pval_tooltips_checked += 1
                        ok = ok and (
                            f"thinking-{exp_m}" in cell["title"]
                            and "same case_ids" in cell["title"]
                            and f"pairing = {p_rule}" in cell["title"]
                        )
                    if not ok:
                        dom_mismatches += 1
                        mismatches.append({
                            "category": "dashboard_or_csv_arithmetic_error",
                            "cell_path": f"DOM.Independence|{st['mode']}|{st['pair']}|{scope}|col={ci}",
                            "expected": f"text={exp_txt!r}, sig={exp_sig}",
                            "found": json.dumps(cell),
                            "notes": "Rendered DOM cell mismatch",
                        })

        elif view == "svx":
            assert [r["scope"] for r in rows] == X_FULL_SETS
            for row_obj in rows:
                scope = row_obj["scope"]
                expected_cells = []
                for m in modes:
                    rule = resolve_rule(m, st["pair"])
                    es = e_sxa[f"{m}|{scope}|{rule}"]
                    est = e_sxt[f"{m}|{scope}"]
                    ap = es["p_two_sided"]
                    expected_cells.extend([
                        (str(es["n"]), False, m, ""),
                        (fmt_pct(es["acc_A_pct"]), False, m, ""),
                        (fmt_pct(es["acc_B_pct"]), False, m, ""),
                        (fmt_p(ap), ap < 0.05, m, rule),
                    ])
                    if st["tv"] == "summary":
                        pv = est["p_perm_one_sided_saving_gt_0"]
                        expected_cells.extend([
                            (fmt_signed_pct(est["savings_point_pct"]), False, m, ""),
                            (fmt_signed_tok(est["saved_tok_per_case"]), False, m, ""),
                            (fmt_signed_pct(est["boot_lower_95_one_sided_pct"]), False, m, ""),
                            (fmt_p(pv), pv < 0.05, m, "both_finished"),
                        ])
                    else:
                        for thr in THRESHOLDS:
                            esth = e_sxth[f"{m}|{scope}|{thr}"]
                            pv = esth["p_one_sided_gt_threshold"]
                            expected_cells.append((fmt_p(pv), pv < 0.05, m, "both_finished"))
                        expected_cells.append((fmt_signed_pct(est["boot_lower_95_one_sided_pct"]), False, m, ""))
                assert len(row_obj["cells"]) == len(expected_cells)
                for ci, (cell, (exp_txt, exp_sig, exp_m, p_rule)) in enumerate(zip(row_obj["cells"], expected_cells)):
                    numeric_cells += 1
                    ok = (not cell["isNa"]) and cell["text"] == exp_txt and cell["isSig"] == exp_sig
                    if p_rule:
                        pval_tooltips_checked += 1
                        ok = ok and (
                            f"thinking-{exp_m}" in cell["title"]
                            and "same case_ids" in cell["title"]
                            and f"pairing = {p_rule}" in cell["title"]
                        )
                    if not ok:
                        dom_mismatches += 1
                        mismatches.append({
                            "category": "dashboard_or_csv_arithmetic_error",
                            "cell_path": f"DOM.S_vs_X|{st['mode']}|{st['pair']}|{st['tv']}|{scope}|col={ci}",
                            "expected": f"text={exp_txt!r}, sig={exp_sig}",
                            "found": json.dumps(cell),
                            "notes": "Rendered DOM cell mismatch",
                        })

    # Verify Overview and Data & methods prose numerical claims
    ov0 = dom_data["overview"][0]["cards"]
    prose_checks = [
        ("DOM.Overview|card_scoring_sets", "14", ov0[0]["v"]),
        ("DOM.Overview|card_scoring_cases", "3,127 scoring cases per mode · catalog order", ov0[0]["s"]),
        ("DOM.Methods|zero_unfinished_claim", "True", str("3,127 / 3,127 scoring cases (0 unfinished scoring slots" in dom_data["methodsText"])),
        ("DOM.Methods|off_rec_sum_n155_claim", "True", str("memory_rec_sum → shared paired n = 155" in dom_data["methodsText"])),
        ("DOM.Methods|off_miss_func_n200_claim", "True", str("multi_turn_miss_func_178 → shared paired n = 200" in dom_data["methodsText"])),
        ("DOM.Methods|lc_on_claim", "True", str("+21.9k tok/case (+13.3%, p = 0.0003)" in dom_data["methodsText"])),
        ("DOM.Methods|lc_off_claim", "True", str("+10.0k tok/case (+9.4%, p < 0.0001)" in dom_data["methodsText"])),
        ("DOM.Methods|lc_dilution_claim", "True", str("2.61× (on) and 2.19× (off)" in dom_data["methodsText"])),
        ("DOM.Methods|seed_b_claim", "True", str("B = 10000, deterministic seed = 20261204" in dom_data["methodsText"])),
        ("DOM.NoReadyClaim", "False", str(layout["containsReadyWord"])),
    ]
    for cpath, exp_s, fnd_s in prose_checks:
        ok = exp_s == fnd_s
        ledger.append({
            "layer": "displayed_prose",
            "cell_path": cpath,
            "expected": exp_s,
            "found": fnd_s,
            "raw_exact": exp_s,
            "same_ground_ok": True,
            "status": "MATCH" if ok else "MISMATCH",
        })
        if not ok:
            dom_mismatches += 1
            mismatches.append({
                "category": "dashboard_or_csv_arithmetic_error",
                "cell_path": cpath,
                "expected": exp_s,
                "found": fnd_s,
                "notes": "Prose claim mismatch in rendered DOM",
            })

    return {
        "ran": True,
        "interactive_table_states": len(dom_data["states"]),
        "overview_states": len(dom_data["overview"]),
        "methods_states": 1,
        "total_ui_states": len(dom_data["states"]) + len(dom_data["overview"]) + 1,
        "numeric_cells_checked": numeric_cells,
        "na_cells_checked": na_cells,
        "total_dom_cells_checked": numeric_cells + na_cells,
        "pval_tooltips_checked": pval_tooltips_checked,
        "dom_mismatches": dom_mismatches,
        "layout_check": layout,
    }


# ---------------------------------------------------------------------------
# Section 6: Quantitative Diagnostics for Methodology Criticisms
# ---------------------------------------------------------------------------
def compute_methodology_diagnostics(
    csv_rows: list[dict[str, str]],
    recomputed: dict[str, list[dict[str, Any]]],
    mismatches: list[dict[str, Any]],
) -> dict[str, Any]:
    grouped = group_csv_rows(csv_rows)

    # M1. Keyed PRNG ASCII-sum collision ("perm" == "boot" == 436; anagram S|X == X|S)
    ord_perm = sum(ord(c) for c in "perm")
    ord_boot = sum(ord(c) for c in "boot")
    stream_seeds: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for mode in MODES:
        for cat in CATS:
            for a, b in CONTROL_PAIRS:
                for p in ("perm", "boot"):
                    k = (p, f"{mode}|{cat}|{a}|{b}")
                    stream_seeds[keyed_seed(*k)].append(k)
        for cat in X_FULL_SETS:
            stream_seeds[keyed_seed("indep_tok", f"{mode}|{cat}")].append(("indep_tok", f"{mode}|{cat}"))
            stream_seeds[keyed_seed("indep_acc_mult", f"{mode}|{cat}|all_ids")].append(
                ("indep_acc_mult", f"{mode}|{cat}|all_ids")
            )
            for p in ("perm", "boot"):
                k = (p, f"{mode}|{cat}|S|X")
                stream_seeds[keyed_seed(*k)].append(k)
    colliding_seeds = {s: ks for s, ks in stream_seeds.items() if len(ks) > 1}
    anagram_sx = keyed_seed("boot", "on|memory_kv|S|X")
    anagram_xs = keyed_seed("boot", "on|memory_kv|X|S")
    assert ord_perm == ord_boot == 436
    assert len(colliding_seeds) == 88
    assert anagram_sx == anagram_xs

    # Sensitivity check with SHA-256 collision-free keying across all 36 unmasked Results token rows + 4 S vs X rows
    def sha256_rng(*keys: object) -> np.random.Generator:
        payload = "\x1f".join([str(SEED), *(str(k) for k in keys)]).encode("utf-8")
        seed64 = int.from_bytes(hashlib.sha256(payload).digest()[:8], "little")
        return np.random.default_rng(seed64)

    max_lb_diff_pp = 0.0
    max_perm_p_diff = 0.0
    sig_flips_under_sha256 = []
    for rec in recomputed["token_vs_control"] + recomputed["s_vs_x_tokens"]:
        if not rec["x_applicable"] and rec["pair"] != "S vs X":
            continue
        m, sc, a, b = rec["thinking_mode"], rec["scope"], rec["arm_A"], rec["arm_B"]
        sub = grouped[(m, sc)]
        ta = np.array([float(r[f"total_tokens_{a}"]) for r in sub], dtype=np.float64)
        tb = np.array([float(r[f"total_tokens_{b}"]) for r in sub], dtype=np.float64)
        n = len(sub)
        obs = 1.0 - float(ta.sum() / tb.sum())
        key = f"{m}|{sc}|{a}|{b}"
        gb = sha256_rng("boot", key)
        idx = gb.integers(0, n, size=(B_BOOT, n))
        boot_alt = 1.0 - ta[idx].sum(1) / tb[idx].sum(1)
        lb_alt_pct = 100.0 * float(np.quantile(boot_alt, 0.05))
        max_lb_diff_pp = max(max_lb_diff_pp, abs(lb_alt_pct - rec["boot_lower_95_one_sided_pct"]))
        if n > EXACT_MAX_N:
            gp = sha256_rng("perm", key)
            fl = gp.integers(0, 2, size=(B_PERM, n))
            pa = np.where(fl == 0, ta[None, :], tb[None, :]).sum(1)
            pb = np.where(fl == 0, tb[None, :], ta[None, :]).sum(1)
            ps = 1.0 - pa / pb
            p_alt = float((1 + int(np.sum(ps >= obs - 1e-12))) / (B_PERM + 1))
            max_perm_p_diff = max(max_perm_p_diff, abs(p_alt - rec["p_perm_one_sided_saving_gt_0"]))
            if (p_alt < 0.05) != (rec["p_perm_one_sided_saving_gt_0"] < 0.05):
                sig_flips_under_sha256.append((key, rec["p_perm_one_sided_saving_gt_0"], p_alt))

    # M2. Prerequisite chain carryover + single-case loop outlier on off | memory_rec_sum
    rec_sum_off = grouped[("off", "memory_rec_sum")]
    cust_off = [r for r in rec_sum_off if "-customer-" in r["case_id"]]
    noncust_off = [r for r in rec_sum_off if "-customer-" not in r["case_id"]]
    b1_prompt_diffs = [
        int(r["prompt_tokens_S"]) - int(r["prompt_tokens_U"])
        for r in cust_off
        if int(r["bills_U"]) == 1 and int(r["bills_S"]) == 1
    ]
    assert set(b1_prompt_diffs) == {790}  # Exact +790 prompt token offset on every 1-bill pair!
    without_c14 = [r for r in rec_sum_off if r["case_id"] != "memory_rec_sum_14-customer-14"]
    sum_s_no14 = sum(int(r["total_tokens_S"]) for r in without_c14)
    sum_u_no14 = sum(int(r["total_tokens_U"]) for r in without_c14)
    save_no14_pct = 100.0 * (1.0 - sum_s_no14 / sum_u_no14)

    # M3. Billing aggregation inconsistency across aborted/resumed sessions
    billing_session_diag: dict[str, Any] = {}
    if (BASELINE_OFF_DIR / "bills.jsonl").is_file():
        slot_by_sess: dict[tuple[str, str], dict[int, int]] = defaultdict(lambda: defaultdict(int))
        with (BASELINE_OFF_DIR / "bills.jsonl").open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                b = json.loads(line)
                if "_prereq_" in b["case_id"]:
                    continue
                slot_by_sess[(b["case_id"], b["arm"])][int(b["session"])] += int(b["prompt_tokens"]) + int(b["output_tokens"])
        multi_sess_baseline = {
            f"{cid}|{arm}": dict(sdict) for (cid, arm), sdict in slot_by_sess.items() if len(sdict) > 1
        }
        aborted_miss178_sx_tok = sum(slot_by_sess[("multi_turn_miss_func_178", "SX")].values())
        aborted_lc69_s_tok = slot_by_sess[("multi_turn_long_context_69", "S")][8]
        lc_off = grouped[("off", "multi_turn_long_context")]
        lc_s_sum = sum(int(r["total_tokens_S"]) for r in lc_off)
        lc_u_sum = sum(int(r["total_tokens_U"]) for r in lc_off)
        mf_off = grouped[("off", "multi_turn_miss_func")]
        mf_sx_sum = sum(int(r["total_tokens_SX"]) for r in mf_off)
        mf_u_sum = sum(int(r["total_tokens_U"]) for r in mf_off)
        billing_session_diag = {
            "baseline_multi_session_slots": multi_sess_baseline,
            "miss_func_178_sx_aborted_baseline_tokens": aborted_miss178_sx_tok,
            "miss_func_sx_vs_u_save_retry_only_pct": 100.0 * (1.0 - mf_sx_sum / mf_u_sum),
            "miss_func_sx_vs_u_save_if_cumulative_pct": 100.0 * (1.0 - (mf_sx_sum + aborted_miss178_sx_tok) / mf_u_sum),
            "long_context_69_s_aborted_session8_tokens": aborted_lc69_s_tok,
            "long_context_s_vs_u_save_reported_pct": 100.0 * (1.0 - lc_s_sum / lc_u_sum),
            "long_context_s_vs_u_save_if_clean_trajectory_pct": 100.0 * (1.0 - (lc_s_sum - aborted_lc69_s_tok) / lc_u_sum),
        }

    # M4. Bootstrap @ p=0.05 vs Sign-flip p (>0%) duality disagreements & discrete quantile index 499 check
    duality_disagreements = []
    quantile_499_rounding_diffs = []
    for rec in recomputed["token_vs_control"] + recomputed["s_vs_x_tokens"]:
        if not rec["x_applicable"] and rec["pair"] != "S vs X":
            continue
        lb_pos = rec["boot_lower_95_one_sided_pct"] > 0.0
        perm_sig = rec["p_perm_one_sided_saving_gt_0"] < 0.05
        if lb_pos != perm_sig:
            duality_disagreements.append({
                "key": f"{rec['thinking_mode']}|{rec['scope']}|{rec['pair']}",
                "n": rec["n"],
                "save_pct": rec["savings_point_pct"],
                "boot_lb_pct": rec["boot_lower_95_one_sided_pct"],
                "p_boot_gt0": rec["p_boot_one_sided_saving_gt_0"],
                "p_perm_gt0": rec["p_perm_one_sided_saving_gt_0"],
            })
        # Check order statistic index 499 vs np.quantile(..., 0.05)
        m, sc, a, b = rec["thinking_mode"], rec["scope"], rec["arm_A"], rec["arm_B"]
        sub = grouped[(m, sc)]
        ta = np.array([float(r[f"total_tokens_{a}"]) for r in sub], dtype=np.float64)
        tb = np.array([float(r[f"total_tokens_{b}"]) for r in sub], dtype=np.float64)
        n = len(sub)
        gb = keyed_rng("boot", f"{m}|{sc}|{a}|{b}")
        idx = gb.integers(0, n, size=(B_BOOT, n))
        boots = np.sort(1.0 - ta[idx].sum(1) / tb[idx].sum(1))
        s_interp = fmt_signed_pct(100.0 * float(np.quantile(boots, 0.05)))
        s_idx499 = fmt_signed_pct(100.0 * float(boots[499]))
        if s_interp != s_idx499:
            quantile_499_rounding_diffs.append({
                "key": f"{m}|{sc}|{a} vs {b}",
                "interp_display": s_interp,
                "idx499_display": s_idx499,
                "interp_raw": 100.0 * float(np.quantile(boots, 0.05)),
                "idx499_raw": 100.0 * float(boots[499]),
            })

    # M5. Stale pre-retry sibling files in studies/consolidated-2026-12-11/raw-data/
    stale_sibling_files = []
    manifest_p = RAW_DATA_DIR / "packet_manifest.json"
    if manifest_p.exists():
        mf_obj = json.loads(manifest_p.read_text(encoding="utf-8"))
        for entry in mf_obj.get("files", []):
            rel_name = Path(entry.get("path", "")).name
            sib_p = RAW_DATA_DIR / rel_name
            if rel_name == "per_case_accuracy_tokens.csv" and entry.get("sha256") != EXPECTED_SHA256["scored_csv"][1]:
                stale_sibling_files.append(f"raw-data/packet_manifest.json (points to pre-retry SHA {entry.get('sha256')[:12]}…)")
            elif sib_p.is_file() and rel_name != "per_case_accuracy_tokens.csv":
                if sha256_file(sib_p) == entry.get("sha256"):
                    stale_sibling_files.append(f"raw-data/{rel_name} (unchanged pre-retry 2026-12-04 snapshot)")

    # Record structured methodology criticisms in mismatches.csv (distinct from arithmetic errors!)
    method_entries = [
        {
            "category": "methodology_criticism",
            "cell_path": "PRNG:rng_for('perm', key) vs rng_for('boot', key) [all 88 token pairs]",
            "expected": "Distinct independent PRNG seeds per test family and arm direction",
            "found": "sum(ord(c) in 'perm') == 436 == sum(ord(c) in 'boot') -> 88/88 seed collisions (184 streams -> 96 unique seeds); S|X == X|S anagram collision",
            "notes": f"Matches locked METHODS.md spec arithmetically, but couples perm & boot bitstreams. SHA-256 re-keying sensitivity: max |Δ(@p=0.05)| = {max_lb_diff_pp:.3f} pp, max |Δp_perm| = {max_perm_p_diff:.4f}, 0 significance flips.",
        },
        {
            "category": "methodology_criticism",
            "cell_path": "Results|off|memory_rec_sum|S vs U|Token-save (Save=-31.8%, @p=0.05=-70.2%)",
            "expected": "Isolate tool-schema compression from upstream prerequisite forced_quit summary truncation & cluster correlation",
            "found": "Save = -31.8% (-31.7831%), @ p=0.05 = -70.2% (-70.1545%), p(>0%) = 1.000 (0.999500)",
            "notes": f"U hit forced_quit=true on prereq_4 & prereq_5, leaving an invariant +790 prompt-token summary offset on every 1-bill customer pair (S vs U) and U=9/30 correct; plus 1 runaway loop (customer-14: S=132,391 vs U=2,420 tok = 59.6% of deficit; excluding customer-14 gives Save={save_no14_pct:+.2f}%).",
        },
        {
            "category": "methodology_criticism",
            "cell_path": "per_case_accuracy_tokens.csv|off|multi_turn_miss_func_178(SX) vs baseline multi-session slots",
            "expected": "Uniform billing rule across all 6,254 rows (either completed-trajectory bills only, or cumulative across aborted sessions)",
            "found": "miss_func_178 SX uses retry-only 68,900 tok (13 bills, dropping 8 baseline aborted bills = 34,833 tok), whereas 3 baseline slots include aborted-session bills (incl. displayed off|multi_turn_long_context_69|S +29,138 tok)",
            "notes": f"If cumulative on miss_func_178 SX (NA-masked): Save +24.77% -> +24.49%. If clean-trajectory on off|multi_turn_long_context_69 S (displayed): Save +9.43% (+9.4%) -> +9.56% (+9.6%).",
        },
        {
            "category": "methodology_criticism",
            "cell_path": "Results|Summary Token-save (@ p=0.05 bootstrap LB juxtaposed with sign-flip p(>0%))",
            "expected": "Confidence bound and p-value at 0% derived from same test, or small-n / skewness caveat noted",
            "found": f"{len(duality_disagreements)} unmasked rows have @ p=0.05 > 0% while p_perm(>0%) >= 0.05 (on|memory_vector|S vs U: +1.8% vs p=0.055; off|live_parallel|S vs U: n=2, +1.6% vs p=0.250)",
            "notes": f"Percentile bootstrap at n=2 is bounded above min case saving (+1.6%), under-covering severely; also np.quantile(0.05) vs discrete order-stat[499] differs by 0.1% on {len(quantile_499_rounding_diffs)} row(s).",
        },
        {
            "category": "methodology_criticism",
            "cell_path": "Results|Thresholds toggle|multi_turn_long_context|S vs U (10% | 15% | 20%)",
            "expected": "Context-scale visibility in table or context-stripped denominator for fixed % hurdles",
            "found": "Summary fixes default (+13.3%/+21.9k/p=0.0003 on; +9.4%/+10.0k/p<0.0001 off), but Thresholds toggle still tests unadjusted 10/15/20% against 2.61x/2.19x payload-diluted ΣT_U (0.193|0.687|0.967 on; 0.589|0.996|1.000 off) and hides U tok/case & median case (+15.1% off) in hover tooltips",
            "notes": "Size-weighted ratio 1 - ΣT_S/ΣT_U also lets single heavy cases dominate (off|long_context cohort +9.4% vs median +15.1%; on|memory_vector cohort +40.2% vs median +12.5%).",
        },
        {
            "category": "methodology_criticism",
            "cell_path": "Independence|on|memory_vector|tok_p (0.0498 -> reject) & Results|off|memory_kv|S vs U|acc_p (0.029)",
            "expected": "Acknowledge Monte Carlo boundary precision & multiplicity across 14 sets / 2 modes",
            "found": "on|memory_vector token indep p = 498/10001 = 0.049795 (MC SE ≈ 0.0022 at B=10,000, <0.1 SD from 0.05 gate); accuracy indep uses risk-ratio multiplicativity (non-invariant to pass/fail flip); 0 multiplicity adjustment across 36 accuracy tests (sole p<0.05 is 0.029, Holm p=0.41)",
            "notes": "Arithmetic matches METHODS.md 100%, including threshold-consistent fmtP() = 0.0498.",
        },
        {
            "category": "governance_and_packaging_criticism",
            "cell_path": "studies/consolidated-2026-12-11/raw-data/{packet_manifest.json,accuracy_pairwise_tests.csv,token_pairwise_tests.csv,dashboard_data.json}",
            "expected": "All sibling derived files in raw-data/ either refreshed post-retry or marked pre-retry deprecated",
            "found": f"{len(stale_sibling_files)} sibling artifacts in raw-data/ still reflect pre-retry SHA 6ec92559… (off|memory_rec_sum n=125)",
            "notes": "dashboard.html does NOT read these sibling files (it reads per_case_accuracy_tokens.csv directly), and Accuracy pairing UI toggle is now a pure numeric no-op because all_ids == both_finished everywhere (0 skips).",
        },
    ]
    mismatches.extend(method_entries)

    return {
        "prng_ord_perm": ord_perm,
        "prng_ord_boot": ord_boot,
        "prng_total_streams": sum(len(v) for v in stream_seeds.values()),
        "prng_unique_seeds": len(stream_seeds),
        "prng_colliding_pairs": len(colliding_seeds),
        "prng_anagram_sx_equals_xs": anagram_sx == anagram_xs,
        "prng_sha256_sensitivity_max_lb_diff_pp": max_lb_diff_pp,
        "prng_sha256_sensitivity_max_perm_p_diff": max_perm_p_diff,
        "prng_sha256_sensitivity_sig_flips": sig_flips_under_sha256,
        "rec_sum_off_b1_prompt_offset_tokens": 790,
        "rec_sum_off_save_without_customer14_pct": save_no14_pct,
        "rec_sum_off_noncustomer125_u_acc": f"{sum(int(r['correct_U']) for r in noncust_off)}/125",
        "rec_sum_off_customer30_u_acc": f"{sum(int(r['correct_U']) for r in cust_off)}/30",
        "rec_sum_off_customer30_s_acc": f"{sum(int(r['correct_S']) for r in cust_off)}/30",
        "billing_session_diagnostics": billing_session_diag,
        "duality_disagreements": duality_disagreements,
        "quantile_499_rounding_diffs": quantile_499_rounding_diffs,
        "stale_sibling_files_in_raw_data": stale_sibling_files,
    }


def extract_changed_post_retry_figures(recomputed: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Collect full-precision re-derived values for all post-retry changed slices."""
    out: dict[str, Any] = {"off_memory_rec_sum": {}, "off_multi_turn_miss_func_SX_vs_U": {}}
    for r in recomputed["raw_accuracy"]:
        if r["thinking_mode"] == "off" and r["scope"] == "memory_rec_sum" and r["pairing_rule"] == "both_finished":
            out["off_memory_rec_sum"]["raw_accuracy_both_finished"] = r
    for r in recomputed["accuracy_vs_control"]:
        if r["thinking_mode"] == "off" and r["scope"] == "memory_rec_sum" and r["pairing_rule"] == "both_finished":
            out["off_memory_rec_sum"][f"acc_{r['pair']}"] = r
        if r["thinking_mode"] == "off" and r["scope"] == "multi_turn_miss_func" and r["pairing_rule"] == "both_finished" and r["pair"] == "SX vs U":
            out["off_multi_turn_miss_func_SX_vs_U"]["accuracy_both_finished"] = r
    for r in recomputed["token_vs_control"]:
        if r["thinking_mode"] == "off" and r["scope"] == "memory_rec_sum":
            out["off_memory_rec_sum"][f"tok_{r['pair']}"] = r
        if r["thinking_mode"] == "off" and r["scope"] == "multi_turn_miss_func" and r["pair"] == "SX vs U":
            out["off_multi_turn_miss_func_SX_vs_U"]["tokens_both_finished"] = r
    for r in recomputed["token_threshold_tests"]:
        if r["thinking_mode"] == "off" and r["scope"] == "memory_rec_sum":
            out["off_memory_rec_sum"].setdefault(f"thr_{r['pair']}", []).append(r)
        if r["thinking_mode"] == "off" and r["scope"] == "multi_turn_miss_func" and r["pair"] == "SX vs U":
            out["off_multi_turn_miss_func_SX_vs_U"].setdefault("thresholds_both_finished", []).append(r)
    return out


def main() -> None:
    hashes_before = verify_locked_hashes("START")

    ledger: list[dict[str, Any]] = []
    mismatches: list[dict[str, Any]] = []

    csv_rows, completeness = audit_csv_completeness_and_diff()
    scoring_audit = audit_bfcl_scores_and_retry_packet(csv_rows, ledger, mismatches)

    packet = extract_packet_from_html(DASHBOARD_HTML)
    recomputed = recompute_all_statistics(csv_rows)
    packet_audit = compare_packet_against_recomputed(packet, recomputed, ledger, mismatches)
    ui_audit = build_expected_ui_figures(recomputed, packet, ledger, mismatches)
    dom_audit = sweep_headless_chrome_dom(recomputed, ledger, mismatches)
    method_diag = compute_methodology_diagnostics(csv_rows, recomputed, mismatches)
    changed_figures = extract_changed_post_retry_figures(recomputed)

    # Write machine-readable ledgers exclusively inside THIS_DIR
    checked_csv_path = THIS_DIR / "checked_figures.csv"
    with checked_csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["layer", "cell_path", "expected", "found", "raw_exact", "same_ground_ok", "status"],
        )
        writer.writeheader()
        writer.writerows(ledger)

    mismatches_csv_path = THIS_DIR / "mismatches.csv"
    with mismatches_csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["category", "cell_path", "expected", "found", "notes"],
        )
        writer.writeheader()
        writer.writerows(mismatches)

    hashes_after = verify_locked_hashes("END")
    assert hashes_before == hashes_after

    dashboard_arith_errors = [m for m in mismatches if m["category"] == "dashboard_or_csv_arithmetic_error"]
    packet_prose_errors = [m for m in mismatches if m["category"] == "scoring_packet_prose_error"]
    method_criticisms = [
        m for m in mismatches if m["category"] in ("methodology_criticism", "governance_and_packaging_criticism")
    ]

    summary = {
        "official_settlement": False,
        "verdict_dashboard_and_csv_arithmetic": (
            "NO ARITHMETIC ERRORS" if not dashboard_arith_errors else f"{len(dashboard_arith_errors)} ARITHMETIC ERRORS"
        ),
        "dashboard_and_csv_arithmetic_error_count": len(dashboard_arith_errors),
        "scoring_packet_prose_error_count": len(packet_prose_errors),
        "methodology_and_governance_criticism_count": len(method_criticisms),
        "checked_ledger_rows": len(ledger),
        "hashes_unchanged": hashes_before == hashes_after,
        "hashes_before": hashes_before,
        "hashes_after": hashes_after,
        "completeness": completeness,
        "scoring_audit": scoring_audit,
        "packet_audit": packet_audit,
        "ui_audit": ui_audit,
        "dom_audit": dom_audit,
        "changed_post_retry_figures": changed_figures,
        "methodology_diagnostics": method_diag,
    }
    summary_path = THIS_DIR / "critique_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "official_settlement": summary["official_settlement"],
                "verdict_dashboard_and_csv_arithmetic": summary["verdict_dashboard_and_csv_arithmetic"],
                "dashboard_and_csv_arithmetic_error_count": summary["dashboard_and_csv_arithmetic_error_count"],
                "scoring_packet_prose_error_count": summary["scoring_packet_prose_error_count"],
                "methodology_and_governance_criticism_count": summary["methodology_and_governance_criticism_count"],
                "unfinished_slots_post_retry": completeness["unfinished_slots_post_retry"],
                "checked_ledger_rows": summary["checked_ledger_rows"],
                "dom_cells_checked": dom_audit.get("total_dom_cells_checked"),
                "hashes_unchanged": summary["hashes_unchanged"],
            },
            indent=2,
        )
    )

    if dashboard_arith_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
