#!/usr/bin/env python3
"""Patch per_case_accuracy_tokens.csv with the 31 newly scored retry-39 cases.

Unofficial consolidation: official_settlement = false everywhere.
Reads:
  - refs/per_case_accuracy_tokens.csv (locked baseline CSV)
  - eval-out/evaluate_summary.json & eval-out/score/**_score.json
  - inputs/retry39-live/bills.jsonl & attempts.jsonl
  - (optional read-only if present) /home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off/attempts.jsonl
    for exact tools_sha256 fire-flag completion on the 31 retried cases.

Writes identical bytes to:
  - studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv
  - studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/per_case_accuracy_tokens.csv
  - /workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv (if writable)
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
from collections import defaultdict
from pathlib import Path

RETRY_DIR = Path(__file__).resolve().parent.parent
STUDY_DIR = RETRY_DIR.parent
REF_CSV = RETRY_DIR / "refs" / "per_case_accuracy_tokens.csv"
RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
OUT_DIR = RETRY_DIR / "outputs"
OUT_CSV = OUT_DIR / "per_case_accuracy_tokens.csv"
CANONICAL_BOX_CSV = Path("/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv")
BASELINE_OFF_ATTEMPTS = Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off/attempts.jsonl")

EVAL_OUT = RETRY_DIR / "eval-out"
RETRY_LIVE = RETRY_DIR / "inputs" / "retry39-live"

EXPECTED_PRIOR_CSV_SHA256 = "6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54"
CUSTOMER_IDS = {f"memory_rec_sum_{i}-customer-{i}" for i in range(30)}
MISS_FUNC_ID = "multi_turn_miss_func_178"
TARGET_31 = CUSTOMER_IDS | {MISS_FUNC_ID}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_score_file(path: Path, expected_total: int) -> tuple[dict, set[str]]:
    rows = load_jsonl(path)
    if not rows:
        raise ValueError(f"Empty score file: {path}")
    header = rows[0]
    if int(header["total_count"]) != expected_total:
        raise ValueError(f"Expected total_count={expected_total} in {path}, got {header}")
    incorrect: set[str] = set()
    for r in rows[1:]:
        if r.get("valid") is not False:
            raise ValueError(f"Expected valid=False on non-header score row in {path}: {r}")
        incorrect.add(r["id"])
    if int(header["correct_count"]) != expected_total - len(incorrect):
        raise ValueError(
            f"Header correct_count={header['correct_count']} != {expected_total} - {len(incorrect)} in {path}"
        )
    return header, incorrect


def compute_fire_flags_for_targets(targets: set[str]) -> dict[str, dict]:
    """Compute exact tools_sha256 fire flags from baseline + retry sent attempts (build_case_table.py rule)."""
    if not BASELINE_OFF_ATTEMPTS.is_file():
        return {}
    sha: dict[tuple[str, int], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for path in (BASELINE_OFF_ATTEMPTS, RETRY_LIVE / "attempts.jsonl"):
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("event") != "sent":
                    continue
                cid = r["case_id"]
                if cid not in targets:
                    continue
                sha[(cid, int(r["turn"]))][r["arm"]].add(r["tools_sha256"])

    per_case: dict[str, dict] = {
        cid: {
            "x_vs_u_turns_compared": 0,
            "x_vs_u_turns_changed": 0,
            "sx_vs_s_turns_compared": 0,
            "sx_vs_s_turns_changed": 0,
            "s_vs_u_turns_compared": 0,
            "s_vs_u_turns_changed": 0,
        }
        for cid in targets
    }
    for (cid, _turn), d in sha.items():
        rec = per_case[cid]
        for a, b, key in (("X", "U", "x_vs_u"), ("SX", "S", "sx_vs_s"), ("S", "U", "s_vs_u")):
            if a in d and b in d:
                rec[f"{key}_turns_compared"] += 1
                if d[a] != d[b]:
                    rec[f"{key}_turns_changed"] += 1

    out: dict[str, dict] = {}
    for cid, rec in per_case.items():
        x_fired = (rec["x_vs_u_turns_changed"] > 0) if rec["x_vs_u_turns_compared"] else None
        sx_x_fired = (rec["sx_vs_s_turns_changed"] > 0) if rec["sx_vs_s_turns_compared"] else None
        s_changed = (rec["s_vs_u_turns_changed"] > 0) if rec["s_vs_u_turns_compared"] else None
        comb = x_fired if x_fired is not None else sx_x_fired
        out[cid] = {
            "x_cue_present": "" if comb is None else str(int(comb)),
            "x_fired": "" if x_fired is None else str(int(x_fired)),
            "sx_x_fired": "" if sx_x_fired is None else str(int(sx_x_fired)),
            "s_changed": "" if s_changed is None else str(int(s_changed)),
            "x_vs_u_turns_compared": str(rec["x_vs_u_turns_compared"]),
            "x_vs_u_turns_changed": str(rec["x_vs_u_turns_changed"]),
            "sx_vs_s_turns_compared": str(rec["sx_vs_s_turns_compared"]),
            "sx_vs_s_turns_changed": str(rec["sx_vs_s_turns_changed"]),
            "s_vs_u_turns_compared": str(rec["s_vs_u_turns_compared"]),
            "s_vs_u_turns_changed": str(rec["s_vs_u_turns_changed"]),
        }
    return out


def main() -> None:
    ref_sha = sha256_file(REF_CSV)
    if ref_sha != EXPECTED_PRIOR_CSV_SHA256:
        raise SystemExit(f"Reference CSV SHA-256 mismatch: {ref_sha}")

    eval_summary = json.loads((EVAL_OUT / "evaluate_summary.json").read_text(encoding="utf-8"))
    if eval_summary.get("official_settlement") is not False:
        raise SystemExit("evaluate_summary.json official_settlement is not False")
    runs_by_key = {(r["model"], r["category"]): r for r in eval_summary["runs"] if r["category"] is not None}
    for req_key in (
        ("deepseek-flash-thinking-off-U", "memory_rec_sum"),
        ("deepseek-flash-thinking-off-SX", "multi_turn_miss_func"),
    ):
        if req_key not in runs_by_key or not runs_by_key[req_key].get("ok"):
            raise SystemExit(f"Missing or failed evaluate run for {req_key}: {runs_by_key.get(req_key)}")

    u_score_path = (
        EVAL_OUT / "score" / "deepseek-flash-thinking-off-U" / "agentic" / "memory" / "rec_sum" / "BFCL_v4_memory_rec_sum_score.json"
    )
    sx_score_path = (
        EVAL_OUT / "score" / "deepseek-flash-thinking-off-SX" / "multi_turn" / "BFCL_v4_multi_turn_miss_func_score.json"
    )
    u_header, u_incorrect = load_score_file(u_score_path, expected_total=155)
    sx_header, sx_incorrect = load_score_file(sx_score_path, expected_total=200)

    # Sum retry bills per (case_id, arm)
    retry_tok: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"prompt_tokens": 0, "output_tokens": 0, "bills": 0}
    )
    for b in load_jsonl(RETRY_LIVE / "bills.jsonl"):
        key = (b["case_id"], b["arm"])
        retry_tok[key]["prompt_tokens"] += int(b["prompt_tokens"])
        retry_tok[key]["output_tokens"] += int(b["output_tokens"])
        retry_tok[key]["bills"] += 1

    fire_updates = compute_fire_flags_for_targets(TARGET_31)

    with REF_CSV.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    if len(rows) != 6254:
        raise SystemExit(f"Expected 6,254 rows, got {len(rows)}")

    patched_u = 0
    patched_sx = 0
    customer_correct_ids: list[str] = []
    customer_wrong_ids: list[str] = []

    for row in rows:
        mode = row["thinking_mode"]
        cat = row["category"]
        cid = row["case_id"]

        # Verify zero drift on previously finished cases in the two rescored categories
        if mode == "off" and cat == "memory_rec_sum" and cid not in CUSTOMER_IDS:
            exp_c = str(int(cid not in u_incorrect))
            if row["finished_U"] != "1" or row["correct_U"] != exp_c:
                raise SystemExit(f"Baseline U memory_rec_sum drift on {cid}: was {row['correct_U']}, now {exp_c}")

        if mode == "off" and cat == "multi_turn_miss_func" and cid != MISS_FUNC_ID:
            exp_c = str(int(cid not in sx_incorrect))
            if row["finished_SX"] != "1" or row["correct_SX"] != exp_c:
                raise SystemExit(f"Baseline SX multi_turn_miss_func drift on {cid}: was {row['correct_SX']}, now {exp_c}")

        if mode == "off" and cat == "memory_rec_sum" and cid in CUSTOMER_IDS:
            if row["finished_U"] != "0":
                raise SystemExit(f"Expected prior finished_U=0 on {cid}")
            t = retry_tok[(cid, "U")]
            if t["bills"] <= 0:
                raise SystemExit(f"No retry U bills found for {cid}")
            corr = int(cid not in u_incorrect)
            if corr:
                customer_correct_ids.append(cid)
            else:
                customer_wrong_ids.append(cid)
            row["finished_U"] = "1"
            row["correct_U"] = str(corr)
            row["correct_allids_U"] = str(corr)
            row["prompt_tokens_U"] = str(t["prompt_tokens"])
            row["output_tokens_U"] = str(t["output_tokens"])
            row["total_tokens_U"] = str(t["prompt_tokens"] + t["output_tokens"])
            row["bills_U"] = str(t["bills"])
            if cid in fire_updates:
                row.update(fire_updates[cid])
            row["official_settlement"] = "false"
            patched_u += 1

        elif mode == "off" and cat == "multi_turn_miss_func" and cid == MISS_FUNC_ID:
            if row["finished_SX"] != "0":
                raise SystemExit(f"Expected prior finished_SX=0 on {cid}")
            t = retry_tok[(cid, "SX")]
            if t["bills"] <= 0:
                raise SystemExit(f"No retry SX bills found for {cid}")
            corr = int(cid not in sx_incorrect)
            row["finished_SX"] = "1"
            row["correct_SX"] = str(corr)
            row["correct_allids_SX"] = str(corr)
            row["prompt_tokens_SX"] = str(t["prompt_tokens"])
            row["output_tokens_SX"] = str(t["output_tokens"])
            row["total_tokens_SX"] = str(t["prompt_tokens"] + t["output_tokens"])
            row["bills_SX"] = str(t["bills"])
            if cid in fire_updates:
                row.update(fire_updates[cid])
            row["official_settlement"] = "false"
            patched_sx += 1

    if patched_u != 30 or patched_sx != 1:
        raise SystemExit(f"Unexpected patched counts: U={patched_u}, SX={patched_sx}")

    # Global post-patch invariant checks
    for row in rows:
        if "prereq" in row["case_id"].lower():
            raise SystemExit(f"Prerequisite found in CSV: {row['case_id']}")
        if row["official_settlement"] != "false":
            raise SystemExit(f"official_settlement != false on {row['case_id']}")
        for arm in ("U", "S", "X", "SX"):
            if row[f"finished_{arm}"] != "1":
                raise SystemExit(f"Unfinished slot remains: {row['thinking_mode']} {row['case_id']} {arm}")
            if row[f"correct_{arm}"] not in ("0", "1") or row[f"correct_{arm}"] != row[f"correct_allids_{arm}"]:
                raise SystemExit(f"Invalid correctness on {row['thinking_mode']} {row['case_id']} {arm}")
            pt = int(row[f"prompt_tokens_{arm}"])
            ot = int(row[f"output_tokens_{arm}"])
            tt = int(row[f"total_tokens_{arm}"])
            bl = int(row[f"bills_{arm}"])
            if pt + ot != tt or bl <= 0:
                raise SystemExit(f"Invalid token/bill fields on {row['thinking_mode']} {row['case_id']} {arm}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    shutil.copyfile(OUT_CSV, RAW_CSV)
    new_sha = sha256_file(RAW_CSV)
    assert sha256_file(OUT_CSV) == new_sha

    canonical_updated = False
    if CANONICAL_BOX_CSV.parent.is_dir() and os.access(CANONICAL_BOX_CSV if CANONICAL_BOX_CSV.exists() else CANONICAL_BOX_CSV.parent, os.W_OK):
        shutil.copyfile(OUT_CSV, CANONICAL_BOX_CSV)
        assert sha256_file(CANONICAL_BOX_CSV) == new_sha
        canonical_updated = True

    report = {
        "official_settlement": False,
        "prior_csv_sha256": EXPECTED_PRIOR_CSV_SHA256,
        "new_csv_sha256": new_sha,
        "rows_total": len(rows),
        "patched_u_customer_rows": patched_u,
        "patched_sx_miss_func_rows": patched_sx,
        "unfinished_scoring_slots_remaining": 0,
        "u_memory_rec_sum_score_header": u_header,
        "u_customer_30_correct_count": len(customer_correct_ids),
        "u_customer_30_correct_ids": customer_correct_ids,
        "u_customer_30_wrong_ids": customer_wrong_ids,
        "sx_multi_turn_miss_func_score_header": sx_header,
        "sx_case_178_correct": int(MISS_FUNC_ID not in sx_incorrect),
        "fire_flags_refreshed_from_attempts_sha256": bool(fire_updates),
        "canonical_box_csv_updated": canonical_updated,
        "canonical_box_csv_path": str(CANONICAL_BOX_CSV),
    }
    (OUT_DIR / "patch_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
