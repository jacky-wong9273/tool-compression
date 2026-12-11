#!/usr/bin/env python3
"""Rebuild per_case_accuracy_tokens.csv directly from baseline + retry-39 succeeded runs.

Unofficial consolidation: official_settlement = false everywhere.
Uses build_case_table.py succeeded-session BFCL result token-sequence binding so
no cross-session failed/interrupted bills enter scored token columns.
Computes all patch_report.json metrics dynamically from the built rows (no
hardcoded token constants) and supports isolated scratch --out-dir / --eval-out.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

RETRY_DIR = Path(__file__).resolve().parent.parent
STUDY_DIR = RETRY_DIR.parent
REPO_ROOT = STUDY_DIR.parent.parent
DEFAULT_RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
DEFAULT_OUT_DIR = RETRY_DIR / "outputs"
DEFAULT_EVAL_OUT = RETRY_DIR / "eval-out"
BUILD_CASE_TABLE = (
    REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "build_case_table.py"
)

CUSTOMER_IDS = {f"memory_rec_sum_{i}-customer-{i}" for i in range(30)}
MISS_FUNC_ID = "multi_turn_miss_func_178"
KNOWN_MULTI_SESSION_SLOTS = (
    ("off", "multi_turn_miss_func_178", "SX"),
    ("off", "multi_turn_miss_param_178", "SX"),
    ("off", "multi_turn_long_context_67", "SX"),
    ("off", "multi_turn_long_context_69", "S"),
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_builder():
    spec = importlib.util.spec_from_file_location("build_case_table", BUILD_CASE_TABLE)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_patch(
    eval_out: Path = DEFAULT_EVAL_OUT,
    out_dir: Path = DEFAULT_OUT_DIR,
    raw_csv: Path = DEFAULT_RAW_CSV,
    write_raw: bool = True,
) -> dict:
    eval_summary = json.loads((eval_out / "evaluate_summary.json").read_text(encoding="utf-8"))
    if eval_summary.get("official_settlement") is not False:
        raise SystemExit("evaluate_summary.json official_settlement is not False")
    if eval_summary.get("ok") is not True:
        raise SystemExit("evaluate_summary.json ok is not True")

    builder = load_builder()
    rows = builder.build_all_rows(retry_dir=RETRY_DIR, eval_out_dir=eval_out)
    if len(rows) != 6254:
        raise SystemExit(f"Expected 6,254 rows, got {len(rows)}")

    u_score_path = (
        eval_out / "score" / "deepseek-flash-thinking-off-U" / "agentic" / "memory" / "rec_sum" / "BFCL_v4_memory_rec_sum_score.json"
    )
    sx_score_path = (
        eval_out / "score" / "deepseek-flash-thinking-off-SX" / "multi_turn" / "BFCL_v4_multi_turn_miss_func_score.json"
    )
    u_srows = load_jsonl(u_score_path)
    sx_srows = load_jsonl(sx_score_path)
    u_header = u_srows[0]
    sx_header = sx_srows[0]

    unfinished_slots = 0
    customer_correct_ids: list[str] = []
    customer_wrong_ids: list[str] = []
    u_cust_prompt = 0
    u_cust_output = 0
    u_cust_total = 0
    u_cust_bills = 0
    sx_178_row: dict | None = None
    row_by_mode_cid: dict[tuple[str, str], dict] = {}

    for r in rows:
        if r.get("official_settlement") != "false":
            raise SystemExit(f"Row missing official_settlement='false': {r}")
        cid = str(r["case_id"])
        if "_prereq_" in cid or "prereq" in cid.lower():
            raise SystemExit(f"Prerequisite leaked into scored CSV rows: {cid}")
        row_by_mode_cid[(str(r["thinking_mode"]), cid)] = r
        for arm in ("U", "S", "X", "SX"):
            if int(r[f"finished_{arm}"]) != 1:
                unfinished_slots += 1
        if r["thinking_mode"] == "off" and cid in CUSTOMER_IDS:
            if int(r["correct_U"]) == 1:
                customer_correct_ids.append(cid)
            else:
                customer_wrong_ids.append(cid)
            u_cust_prompt += int(r["prompt_tokens_U"])
            u_cust_output += int(r["output_tokens_U"])
            u_cust_total += int(r["total_tokens_U"])
            u_cust_bills += int(r["bills_U"])
        if r["thinking_mode"] == "off" and cid == MISS_FUNC_ID:
            sx_178_row = r

    if unfinished_slots != 0:
        raise SystemExit(f"Expected 0 unfinished scoring slots, got {unfinished_slots}")
    if len(customer_correct_ids) + len(customer_wrong_ids) != 30:
        raise SystemExit("Did not find all 30 customer scoring IDs in thinking-off rows")
    if sx_178_row is None:
        raise SystemExit(f"Did not find {MISS_FUNC_ID} in thinking-off rows")
    if u_cust_prompt + u_cust_output != u_cust_total:
        raise SystemExit("Customer prompt + output != total")

    sx_178_tokens = {
        "prompt_tokens": int(sx_178_row["prompt_tokens_SX"]),
        "output_tokens": int(sx_178_row["output_tokens_SX"]),
        "total_tokens": int(sx_178_row["total_tokens_SX"]),
        "bills": int(sx_178_row["bills_SX"]),
    }
    if sx_178_tokens["prompt_tokens"] + sx_178_tokens["output_tokens"] != sx_178_tokens["total_tokens"]:
        raise SystemExit("SX case 178 prompt + output != total")

    four_slot_summary = {}
    for mode, cid, arm in KNOWN_MULTI_SESSION_SLOTS:
        rr = row_by_mode_cid[(mode, cid)]
        four_slot_summary[f"{mode}|{cid}|{arm}"] = {
            "prompt_tokens": int(rr[f"prompt_tokens_{arm}"]),
            "output_tokens": int(rr[f"output_tokens_{arm}"]),
            "total_tokens": int(rr[f"total_tokens_{arm}"]),
            "bills": int(rr[f"bills_{arm}"]),
            "correct": int(rr[f"correct_{arm}"]),
        }

    out_dir.mkdir(parents=True, exist_ok=True)
    out_csv = out_dir / "per_case_accuracy_tokens.csv"
    fields = list(rows[0].keys())
    with out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)

    new_sha = sha256_file(out_csv)
    if write_raw:
        raw_csv.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out_csv, raw_csv)
        assert sha256_file(raw_csv) == new_sha

    report = {
        "official_settlement": False,
        "billing_rule": "succeeded_run_only_bfcl_result_sequence_bound",
        "recovered_csv_sha256": new_sha,
        "archived_mixed_csv_sha256_on_reference_branch": "ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b",
        "reference_branch": "agy/reference-mixed-token-intermediaries-2026-12-12",
        "rows_total": len(rows),
        "patched_u_customer_rows": len(customer_correct_ids) + len(customer_wrong_ids),
        "patched_sx_miss_func_rows": 1,
        "recovered_contaminated_baseline_off_slots": 3,
        "unfinished_scoring_slots_remaining": unfinished_slots,
        "u_memory_rec_sum_score_header": u_header,
        "u_customer_30_correct_count": len(customer_correct_ids),
        "u_customer_30_correct_ids": customer_correct_ids,
        "u_customer_30_wrong_ids": customer_wrong_ids,
        "u_customer_30_tokens": {
            "prompt_tokens": u_cust_prompt,
            "output_tokens": u_cust_output,
            "total_tokens": u_cust_total,
            "bills": u_cust_bills,
        },
        "sx_multi_turn_miss_func_score_header": sx_header,
        "sx_case_178_correct": int(sx_178_row["correct_SX"]),
        "sx_case_178_tokens": sx_178_tokens,
        "verified_multi_session_scoring_slots": four_slot_summary,
        "fire_flags_bound_to_succeeded_sessions": True,
    }
    (out_dir / "patch_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Rebuild succeeded-run per_case_accuracy_tokens.csv from baseline + retry-39.")
    ap.add_argument("--eval-out", type=Path, default=DEFAULT_EVAL_OUT)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--raw-csv", type=Path, default=DEFAULT_RAW_CSV)
    ap.add_argument(
        "--no-write-raw",
        action="store_true",
        help="Write only into --out-dir without overwriting canonical raw-data/per_case_accuracy_tokens.csv.",
    )
    args = ap.parse_args()
    report = run_patch(
        eval_out=args.eval_out,
        out_dir=args.out_dir,
        raw_csv=args.raw_csv,
        write_raw=not args.no_write_raw,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
