#!/usr/bin/env python3
"""Build companion per-case token component split CSV on succeeded-run sessions only.

Reads (read-only, SHA-256 verified):
  - studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv
      SHA-256: 90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f
  - studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv
      SHA-256: 0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6
  - /home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on/{bills.jsonl, result/**}
  - /home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off/{bills.jsonl, result/**}
  - studies/consolidated-2026-12-11/retry-score-2026-12-11/{inputs/retry39-live/bills.jsonl, eval-out/result/**}

Writes:
  - studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv

Does NOT modify per_case_accuracy_tokens.csv or per_case_step0_pre_payload_tokens.csv.
Enforces official_settlement = false on every row.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DASHBOARD_DIR = SCRIPT_DIR.parent
STUDY_DIR = DASHBOARD_DIR.parent.parent

RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
STEP0_CSV = STUDY_DIR / "raw-data" / "per_case_step0_pre_payload_tokens.csv"
OUT_CSV = STUDY_DIR / "raw-data" / "per_case_token_components.csv"
RETRY_DIR = STUDY_DIR / "retry-score-2026-12-11"

EXPECTED_RAW_SHA256 = "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f"
EXPECTED_STEP0_SHA256 = "0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6"

PACKETS = {
    "on": Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on"),
    "off": Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off"),
}

ARMS = ("U", "S", "X", "SX")
CATS = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel",
    "live_parallel_multiple", "live_irrelevance", "live_relevance",
    "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
    "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def flatten_tokens(val: object) -> list[int]:
    if isinstance(val, int):
        return [val]
    if isinstance(val, list):
        out: list[int] = []
        for item in val:
            out.extend(flatten_tokens(item))
        return out
    raise ValueError(f"Unexpected BFCL token sequence: {val!r}")


def load_category_results(result_root: Path, model: str, allowed_cats: set[str]) -> dict[str, dict[str, dict]]:
    by_cat: dict[str, dict[str, dict]] = {}
    pattern = str(result_root / model / "**" / "BFCL_v4_*_result.json")
    for fpath in sorted(glob.glob(pattern, recursive=True)):
        pf = Path(fpath)
        cat = pf.name[len("BFCL_v4_"):-len("_result.json")]
        if cat not in allowed_cats:
            continue
        if cat in by_cat:
            raise SystemExit(f"Duplicate category result file for {model} {cat}: {pf}")
        cmap: dict[str, dict] = {}
        for rec in load_jsonl(pf):
            cid = rec["id"]
            if cid in cmap:
                raise SystemExit(f"Duplicate case_id {cid!r} in {pf}")
            cmap[cid] = rec
        by_cat[cat] = cmap
    return by_cat


def extract_mode_components(
    mode: str,
    canonical_rows: list[dict],
    retry_dir: Path = RETRY_DIR,
    eval_out_dir: Path | None = None,
) -> list[dict]:
    root = PACKETS[mode]
    allowed_cats = set(CATS)
    scoring_ids = {r["case_id"] for r in canonical_rows}
    if len(scoring_ids) != 3127:
        raise SystemExit(f"Expected 3,127 unique scoring case_ids for mode={mode}, got {len(scoring_ids)}")
    if any("prereq" in cid.lower() for cid in scoring_ids):
        raise SystemExit(f"Prerequisite case_id found in canonical rows for mode={mode}")

    resolved_eval_out = eval_out_dir if eval_out_dir is not None else (retry_dir / "eval-out")
    result_objs: dict[tuple[str, str], dict] = {}
    for arm in ARMS:
        model = f"deepseek-flash-thinking-{mode}-{arm}"
        per_cat = load_category_results(root / "result", model, allowed_cats)
        if mode == "off":
            retry_res_root = resolved_eval_out / "result"
            retry_cat = load_category_results(retry_res_root, model, allowed_cats)
            for cat, cmap in retry_cat.items():
                per_cat[cat] = cmap
        for cat in CATS:
            if cat not in per_cat:
                raise SystemExit(f"Missing result category {cat} for {model}")
            for cid, robj in per_cat[cat].items():
                if cid in scoring_ids:
                    result_objs[(cid, arm)] = robj

    bill_sources: list[tuple[int, Path]] = [(0, root / "bills.jsonl")]
    if mode == "off":
        bill_sources.append((1, retry_dir / "inputs" / "retry39-live" / "bills.jsonl"))

    bills_by_session: dict[tuple[str, str], dict[tuple[int, int], list[dict]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for src_rank, b_path in bill_sources:
        for b in load_jsonl(b_path):
            if b.get("thinking") != mode:
                raise SystemExit(f"Thinking mismatch in {b_path}: {b.get('thinking')} != {mode}")
            if not b.get("billed", False) or b.get("usage_inconsistent"):
                raise SystemExit(f"Unbilled or usage-inconsistent bill row in {b_path}: {b}")
            rt = b.get("reasoning_tokens")
            if mode == "on" and rt is None:
                raise SystemExit(f"Unexpected null reasoning_tokens in thinking-on bill: {b}")
            if mode == "off" and rt is not None and int(rt) != 0:
                raise SystemExit(f"Unexpected non-zero reasoning_tokens in thinking-off bill: {b}")
            if rt is not None and not (0 <= int(rt) <= int(b["output_tokens"])):
                raise SystemExit(f"reasoning_tokens out of [0, output_tokens] bounds in {b_path}: {b}")
            cid = b["case_id"]
            if cid in scoring_ids:
                bills_by_session[(cid, b["arm"])][(src_rank, int(b["session"]))].append(b)

    out_rows: list[dict] = []
    for crow in canonical_rows:
        cid = crow["case_id"]
        cat = crow["category"]
        rec: dict[str, object] = {
            "thinking_mode": mode,
            "category": cat,
            "case_id": cid,
        }
        for arm in ARMS:
            if int(crow[f"finished_{arm}"]) != 1:
                raise SystemExit(f"Unfinished slot in canonical CSV: {mode} {cid} {arm}")
            robj = result_objs.get((cid, arm))
            if robj is None:
                raise SystemExit(f"Missing BFCL result object for {mode} {cid} {arm}")
            in_seq = flatten_tokens(robj["input_token_count"])
            out_seq = flatten_tokens(robj["output_token_count"])
            if len(in_seq) != len(out_seq) or not in_seq:
                raise SystemExit(f"Invalid BFCL token sequences for {mode} {cid} {arm}")

            smap = bills_by_session.get((cid, arm))
            if not smap:
                raise SystemExit(f"No bills found for {mode} {cid} {arm}")
            matched_keys = [
                sk
                for sk, blist in sorted(smap.items())
                if [int(x["prompt_tokens"]) for x in blist] == in_seq
                and [int(x["output_tokens"]) for x in blist] == out_seq
            ]
            if len(matched_keys) != 1:
                raise SystemExit(
                    f"Expected unique succeeded session for {mode} {cid} {arm}, got {matched_keys}"
                )
            best_sk = matched_keys[0]
            if best_sk != max(smap.keys()):
                raise SystemExit(
                    f"Matched session {best_sk} != max session {max(smap.keys())} for {mode} {cid} {arm}"
                )
            succ_bills = smap[best_sk]
            steps = [(int(x["turn"]), int(x["step"])) for x in succ_bills]
            if len(set(steps)) != len(steps) or steps[0] != (0, 0):
                raise SystemExit(f"Invalid step sequence for {mode} {cid} {arm}: {steps}")

            input_tok = sum(in_seq)
            cons_out_tok = sum(out_seq)
            total_tok = input_tok + cons_out_tok
            bills_cnt = len(succ_bills)

            if input_tok != int(crow[f"prompt_tokens_{arm}"]):
                raise SystemExit(f"prompt_tokens mismatch on {mode} {cid} {arm}")
            if cons_out_tok != int(crow[f"output_tokens_{arm}"]):
                raise SystemExit(f"output_tokens mismatch on {mode} {cid} {arm}")
            if total_tok != int(crow[f"total_tokens_{arm}"]):
                raise SystemExit(f"total_tokens mismatch on {mode} {cid} {arm}")
            if bills_cnt != int(crow[f"bills_{arm}"]):
                raise SystemExit(f"bills mismatch on {mode} {cid} {arm}")

            rep_bills = sum(1 for x in succ_bills if x.get("reasoning_tokens") is not None)
            all_rep = int(rep_bills == bills_cnt)
            # On thinking-on, 100% of bills explicitly report reasoning_tokens.
            # On thinking-off, thinking={"type":"disabled"} is enforced on every request;
            # provider omits completion_tokens_details.reasoning_tokens (null) on 99.72% of
            # succeeded-session bills and explicitly reports 0 on 0.28%, with 0 positive values.
            reas_tok = sum(int(x["reasoning_tokens"] or 0) for x in succ_bills)
            sole_out_tok = cons_out_tok - reas_tok
            if reas_tok < 0 or sole_out_tok < 0 or reas_tok + sole_out_tok != cons_out_tok:
                raise SystemExit(f"Output component identity failed on {mode} {cid} {arm}")

            if rep_bills == bills_cnt:
                status = "reported"
            elif rep_bills == 0:
                status = "omitted_thinking_disabled"
            else:
                status = "partial_zero_and_omitted_disabled"

            rec[f"input_tokens_{arm}"] = input_tok
            rec[f"reasoning_tokens_{arm}"] = reas_tok
            rec[f"sole_output_tokens_{arm}"] = sole_out_tok
            rec[f"consolidated_output_tokens_{arm}"] = cons_out_tok
            rec[f"total_tokens_{arm}"] = total_tok
            rec[f"bills_{arm}"] = bills_cnt
            rec[f"reasoning_reported_{arm}"] = all_rep
            rec[f"reasoning_reported_bills_{arm}"] = rep_bills
            rec[f"reasoning_field_status_{arm}"] = status

        rec["official_settlement"] = "false"
        out_rows.append(rec)
    return out_rows


def main() -> None:
    ap = argparse.ArgumentParser(description="Build per-case token component split CSV on succeeded-run sessions.")
    ap.add_argument("--raw-csv", type=Path, default=RAW_CSV, help="Input canonical per_case_accuracy_tokens.csv.")
    ap.add_argument("--step0-csv", type=Path, default=STEP0_CSV, help="Input per_case_step0_pre_payload_tokens.csv.")
    ap.add_argument("--out-csv", type=Path, default=OUT_CSV, help="Output per_case_token_components.csv path.")
    ap.add_argument("--retry-dir", type=Path, default=RETRY_DIR, help="Retry-score packet directory.")
    ap.add_argument("--eval-out", type=Path, default=None, help="Optional isolated eval-out directory.")
    args = ap.parse_args()

    raw_sha = sha256_file(args.raw_csv)
    step0_sha = sha256_file(args.step0_csv)
    if raw_sha != EXPECTED_RAW_SHA256:
        raise SystemExit(f"Canonical raw CSV SHA-256 mismatch: {raw_sha}")
    if step0_sha != EXPECTED_STEP0_SHA256:
        raise SystemExit(f"Canonical Step-0 CSV SHA-256 mismatch: {step0_sha}")

    with args.raw_csv.open(encoding="utf-8", newline="") as fh:
        canonical = list(csv.DictReader(fh))
    if len(canonical) != 6254:
        raise SystemExit(f"Expected 6,254 canonical rows, got {len(canonical)}")

    on_canon = [r for r in canonical if r["thinking_mode"] == "on"]
    off_canon = [r for r in canonical if r["thinking_mode"] == "off"]
    if len(on_canon) != 3127 or len(off_canon) != 3127:
        raise SystemExit("Expected 3,127 rows per thinking mode")

    out_rows = (
        extract_mode_components("on", on_canon, retry_dir=args.retry_dir, eval_out_dir=args.eval_out)
        + extract_mode_components("off", off_canon, retry_dir=args.retry_dir, eval_out_dir=args.eval_out)
    )
    if [r["case_id"] for r in out_rows] != [r["case_id"] for r in canonical]:
        raise SystemExit("Row order mismatch against canonical per_case_accuracy_tokens.csv")
    if [r["thinking_mode"] for r in out_rows] != [r["thinking_mode"] for r in canonical]:
        raise SystemExit("Mode order mismatch against canonical per_case_accuracy_tokens.csv")

    fieldnames = ["thinking_mode", "category", "case_id"]
    for arm in ARMS:
        fieldnames.extend([
            f"input_tokens_{arm}",
            f"reasoning_tokens_{arm}",
            f"sole_output_tokens_{arm}",
            f"consolidated_output_tokens_{arm}",
            f"total_tokens_{arm}",
            f"bills_{arm}",
            f"reasoning_reported_{arm}",
            f"reasoning_reported_bills_{arm}",
            f"reasoning_field_status_{arm}",
        ])
    fieldnames.append("official_settlement")

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out_rows)

    # Re-verify canonical CSVs stayed untouched
    assert sha256_file(args.raw_csv) == EXPECTED_RAW_SHA256
    assert sha256_file(args.step0_csv) == EXPECTED_STEP0_SHA256
    comp_sha = sha256_file(args.out_csv)
    print(f"Wrote {args.out_csv} ({args.out_csv.stat().st_size:,} bytes, {len(out_rows)} rows)")
    print(f"SHA-256: {comp_sha}")


if __name__ == "__main__":
    main()
