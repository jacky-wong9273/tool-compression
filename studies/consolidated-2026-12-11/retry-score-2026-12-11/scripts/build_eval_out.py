#!/usr/bin/env python3
"""Build minimal eval-out directory merging baseline + retry-39 result lines.

Unofficial consolidation: official_settlement = false.
Does not touch original live outs or staged inputs (read-only).
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

RETRY_DIR = Path(__file__).resolve().parent.parent
INPUTS_DIR = RETRY_DIR / "inputs"
REFS_DIR = RETRY_DIR / "refs"
EVAL_OUT = RETRY_DIR / "eval-out"

EXPECTED_INPUT_SHA256 = {
    INPUTS_DIR / "retry39-live" / "run.json": "e289b7a34cbe66e18a5de8d89b41fc65b98be3adb3a14db141f0489225f36be8",
    INPUTS_DIR / "retry39-live" / "spend.json": "ace0514c2462f45b0ce92f6dd548b718670aad8ca596a398c3b940e26a174f22",
    INPUTS_DIR / "retry39-live" / "bills.jsonl": "82602cda3d220cc8e8b427470049abeb6e4d66c503efd004214a3d52ac752a69",
    INPUTS_DIR / "retry39-live" / "attempts.jsonl": "b6aa3dfd256b39f4258def1c3596b397a842924a341e5a57673e303213f99399",
    INPUTS_DIR / "retry39-live" / "result" / "deepseek-flash-thinking-off-U" / "agentic" / "memory" / "rec_sum" / "BFCL_v4_memory_rec_sum_result.json": "5992394f144e2f2bc86595e392b3f829297ee48a73636f7db33f8692af97dcfd",
    INPUTS_DIR / "retry39-live" / "result" / "deepseek-flash-thinking-off-SX" / "multi_turn" / "BFCL_v4_multi_turn_miss_func_result.json": "ada6e16271e915c8cc5c0b1d4606c199393c1f016fb67b675e8ecb0702e1e080",
    REFS_DIR / "per_case_accuracy_tokens.csv": "6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_raw_jsonl_by_id(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        obj = json.loads(line)
        cid = obj["id"]
        if cid in out:
            raise ValueError(f"Duplicate id {cid!r} in {path}")
        out[cid] = line
    return out


def catalog_order_from_ref_csv(category: str) -> list[str]:
    ids: list[str] = []
    with (REFS_DIR / "per_case_accuracy_tokens.csv").open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["thinking_mode"] == "off" and row["category"] == category:
                ids.append(row["case_id"])
    return ids


def merge_category(
    baseline_path: Path,
    retry_path: Path,
    dest_path: Path,
    expected_baseline_n: int,
    expected_retry_n: int,
    expected_order: list[str],
) -> dict:
    base_map = load_raw_jsonl_by_id(baseline_path)
    retry_map = load_raw_jsonl_by_id(retry_path)
    if len(base_map) != expected_baseline_n:
        raise ValueError(f"Expected {expected_baseline_n} baseline rows in {baseline_path}, got {len(base_map)}")
    if len(retry_map) != expected_retry_n:
        raise ValueError(f"Expected {expected_retry_n} retry rows in {retry_path}, got {len(retry_map)}")
    overlap = set(base_map) & set(retry_map)
    if overlap:
        raise ValueError(f"Unexpected overlapping ids between baseline and retry: {sorted(overlap)}")

    merged = {**base_map, **retry_map}
    if set(merged) != set(expected_order) or len(merged) != len(expected_order):
        missing = sorted(set(expected_order) - set(merged))
        extra = sorted(set(merged) - set(expected_order))
        raise ValueError(f"Merged id mismatch for {dest_path.name}: missing={missing}, extra={extra}")

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    ordered_lines = [merged[cid] for cid in expected_order]
    dest_path.write_text("\n".join(ordered_lines) + "\n", encoding="utf-8")
    return {
        "dest": str(dest_path.relative_to(RETRY_DIR)),
        "sha256": sha256_file(dest_path),
        "baseline_count": len(base_map),
        "retry_count": len(retry_map),
        "merged_count": len(ordered_lines),
        "retry_ids": [cid for cid in expected_order if cid in retry_map],
    }


def main() -> None:
    for path, exp_sha in EXPECTED_INPUT_SHA256.items():
        actual = sha256_file(path)
        if actual != exp_sha:
            raise SystemExit(f"SHA-256 mismatch on {path}:\n  expected {exp_sha}\n  actual   {actual}")

    if EVAL_OUT.exists():
        shutil.rmtree(EVAL_OUT)
    EVAL_OUT.mkdir(parents=True, exist_ok=True)

    # Copy retry ledgers for evaluate summary; empty failures.jsonl (retry skipped 0)
    for fname in ("run.json", "spend.json", "bills.jsonl", "attempts.jsonl"):
        shutil.copy2(INPUTS_DIR / "retry39-live" / fname, EVAL_OUT / fname)
    (EVAL_OUT / "failures.jsonl").write_text("", encoding="utf-8")

    rec_sum_order = catalog_order_from_ref_csv("memory_rec_sum")
    miss_func_order = catalog_order_from_ref_csv("multi_turn_miss_func")

    u_info = merge_category(
        baseline_path=INPUTS_DIR / "baseline-thinking-off-result" / "deepseek-flash-thinking-off-U" / "agentic" / "memory" / "rec_sum" / "BFCL_v4_memory_rec_sum_result.json",
        retry_path=INPUTS_DIR / "retry39-live" / "result" / "deepseek-flash-thinking-off-U" / "agentic" / "memory" / "rec_sum" / "BFCL_v4_memory_rec_sum_result.json",
        dest_path=EVAL_OUT / "result" / "deepseek-flash-thinking-off-U" / "agentic" / "memory" / "rec_sum" / "BFCL_v4_memory_rec_sum_result.json",
        expected_baseline_n=125,
        expected_retry_n=30,
        expected_order=rec_sum_order,
    )
    sx_info = merge_category(
        baseline_path=INPUTS_DIR / "baseline-thinking-off-result" / "deepseek-flash-thinking-off-SX" / "multi_turn" / "BFCL_v4_multi_turn_miss_func_result.json",
        retry_path=INPUTS_DIR / "retry39-live" / "result" / "deepseek-flash-thinking-off-SX" / "multi_turn" / "BFCL_v4_multi_turn_miss_func_result.json",
        dest_path=EVAL_OUT / "result" / "deepseek-flash-thinking-off-SX" / "multi_turn" / "BFCL_v4_multi_turn_miss_func_result.json",
        expected_baseline_n=199,
        expected_retry_n=1,
        expected_order=miss_func_order,
    )

    manifest = {
        "official_settlement": False,
        "eval_out": str(EVAL_OUT),
        "merged_files": [u_info, sx_info],
    }
    (EVAL_OUT / "merge_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
