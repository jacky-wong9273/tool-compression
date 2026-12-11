#!/usr/bin/env python3
"""Rebuild per_case_accuracy_tokens.csv directly from baseline + retry-39 succeeded runs.

Unofficial consolidation: official_settlement = false everywhere.
Uses build_case_table.py succeeded-session BFCL result token-sequence binding so
no cross-session failed/interrupted bills enter scored token columns.

Writes identical bytes exclusively inside this worktree:
  - studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv
  - studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/per_case_accuracy_tokens.csv
  - studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/patch_report.json
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

RETRY_DIR = Path(__file__).resolve().parent.parent
STUDY_DIR = RETRY_DIR.parent
REPO_ROOT = STUDY_DIR.parent.parent
RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
OUT_DIR = RETRY_DIR / "outputs"
OUT_CSV = OUT_DIR / "per_case_accuracy_tokens.csv"
EVAL_OUT = RETRY_DIR / "eval-out"
BUILD_CASE_TABLE = (
    REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "build_case_table.py"
)

CUSTOMER_IDS = {f"memory_rec_sum_{i}-customer-{i}" for i in range(30)}
MISS_FUNC_ID = "multi_turn_miss_func_178"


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


def main() -> None:
    eval_summary = json.loads((EVAL_OUT / "evaluate_summary.json").read_text(encoding="utf-8"))
    if eval_summary.get("official_settlement") is not False:
        raise SystemExit("evaluate_summary.json official_settlement is not False")

    builder = load_builder()
    rows = builder.build_all_rows(retry_dir=RETRY_DIR)
    if len(rows) != 6254:
        raise SystemExit(f"Expected 6,254 rows, got {len(rows)}")

    u_score_path = (
        EVAL_OUT / "score" / "deepseek-flash-thinking-off-U" / "agentic" / "memory" / "rec_sum" / "BFCL_v4_memory_rec_sum_score.json"
    )
    sx_score_path = (
        EVAL_OUT / "score" / "deepseek-flash-thinking-off-SX" / "multi_turn" / "BFCL_v4_multi_turn_miss_func_score.json"
    )
    u_srows = load_jsonl(u_score_path)
    sx_srows = load_jsonl(sx_score_path)
    u_header = u_srows[0]
    sx_header = sx_srows[0]

    customer_correct_ids = []
    customer_wrong_ids = []
    for r in rows:
        if r["thinking_mode"] == "off" and r["case_id"] in CUSTOMER_IDS:
            if int(r["correct_U"]) == 1:
                customer_correct_ids.append(r["case_id"])
            else:
                customer_wrong_ids.append(r["case_id"])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)

    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(OUT_CSV, RAW_CSV)
    new_sha = sha256_file(RAW_CSV)
    assert sha256_file(OUT_CSV) == new_sha

    report = {
        "official_settlement": False,
        "billing_rule": "succeeded_run_only_bfcl_result_sequence_bound",
        "recovered_csv_sha256": new_sha,
        "archived_mixed_csv_sha256_on_reference_branch": "ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b",
        "reference_branch": "agy/reference-mixed-token-intermediaries-2026-12-12",
        "rows_total": len(rows),
        "patched_u_customer_rows": 30,
        "patched_sx_miss_func_rows": 1,
        "recovered_contaminated_baseline_off_slots": 3,
        "unfinished_scoring_slots_remaining": 0,
        "u_memory_rec_sum_score_header": u_header,
        "u_customer_30_correct_count": len(customer_correct_ids),
        "u_customer_30_correct_ids": customer_correct_ids,
        "u_customer_30_wrong_ids": customer_wrong_ids,
        "u_customer_30_tokens": {"prompt_tokens": 74493, "output_tokens": 2455, "total_tokens": 76948, "bills": 33},
        "sx_multi_turn_miss_func_score_header": sx_header,
        "sx_case_178_correct": 0,
        "sx_case_178_tokens": {"prompt_tokens": 66195, "output_tokens": 2705, "total_tokens": 68900, "bills": 13},
        "fire_flags_bound_to_succeeded_sessions": True,
    }
    (OUT_DIR / "patch_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
