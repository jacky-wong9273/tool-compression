#!/usr/bin/env python3
"""Recover succeeded-run per-case token figures and independently verify all 25,016 scoring slots.

Settlement status:
  official_settlement = false everywhere (unofficial consolidation; not official, not READY).

Performs:
  1. Invokes fixed build_case_table.py & patch_per_case_csv.py to build succeeded-run
     studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv and
     studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/per_case_accuracy_tokens.csv.
  2. Extracts exact succeeded-session Turn-0 Step-0 provider prompt tokens into
     studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv
     (zero invented component tokens).
  3. Independently verifies every slot against raw bills.jsonl (on_base, off_base, retry39-live)
     and scored BFCL_v4_<category>_result.json / *_score.json files, scanning all 25,016
     scoring slots and 888 prerequisite slots.
  4. Writes recovery_verification.json and recovered_slots_ledger.csv under
     studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/.
"""
from __future__ import annotations

import csv
import glob
import hashlib
import io
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
RECOVER_DIR = SCRIPT_DIR.parent
STUDY_DIR = RECOVER_DIR.parent
REPO_ROOT = STUDY_DIR.parent.parent

RAW_DATA_DIR = STUDY_DIR / "raw-data"
RECOVERED_CSV = RAW_DATA_DIR / "per_case_accuracy_tokens.csv"
STEP0_CSV = RAW_DATA_DIR / "per_case_step0_pre_payload_tokens.csv"
RETRY_DIR = STUDY_DIR / "retry-score-2026-12-11"
RETRY_OUT_CSV = RETRY_DIR / "outputs" / "per_case_accuracy_tokens.csv"
RETRY_LIVE = RETRY_DIR / "inputs" / "retry39-live"
EVAL_OUT = RETRY_DIR / "eval-out"

BUILD_CASE_TABLE = (
    REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "build_case_table.py"
)
PATCH_SCRIPT = RETRY_DIR / "scripts" / "patch_per_case_csv.py"

ON_ROOT = Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on")
OFF_ROOT = Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off")
PLAN_PATH = Path("/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json")

BASE_COMMIT = "67fb5686ae6b6072e996771f8f311f9a85630a7a"
EXPECTED_PRE_RECOVERY_CSV_SHA256 = "ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b"
EXPECTED_RECOVERED_CSV_SHA256 = "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f"

CATALOG_14 = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel",
    "live_parallel_multiple", "live_irrelevance", "live_relevance",
    "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
    "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
]
ARMS = ("U", "S", "X", "SX")

EXPECTED_FOUR_NAMED_SLOTS = {
    ("off", "multi_turn_miss_func_178", "SX"): {
        "delivered": {"prompt_tokens": 66195, "output_tokens": 2705, "total_tokens": 68900, "bills": 13},
        "succeeded": {"prompt_tokens": 66195, "output_tokens": 2705, "total_tokens": 68900, "bills": 13},
        "expected_source": "retry39",
        "expected_session": 1,
    },
    ("off", "multi_turn_miss_param_178", "SX"): {
        "delivered": {"prompt_tokens": 140649, "output_tokens": 3418, "total_tokens": 144067, "bills": 30},
        "succeeded": {"prompt_tokens": 69963, "output_tokens": 1643, "total_tokens": 71606, "bills": 15},
        "expected_source": "off_base",
        "expected_session": 7,
    },
    ("off", "multi_turn_long_context_67", "SX"): {
        "delivered": {"prompt_tokens": 108805, "output_tokens": 1212, "total_tokens": 110017, "bills": 15},
        "succeeded": {"prompt_tokens": 103278, "output_tokens": 1050, "total_tokens": 104328, "bills": 13},
        "expected_source": "off_base",
        "expected_session": 8,
    },
    ("off", "multi_turn_long_context_69", "S"): {
        "delivered": {"prompt_tokens": 105090, "output_tokens": 1144, "total_tokens": 106234, "bills": 16},
        "succeeded": {"prompt_tokens": 76300, "output_tokens": 796, "total_tokens": 77096, "bills": 11},
        "expected_source": "off_base",
        "expected_session": 9,
    },
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
    raise ValueError(f"Unexpected token structure: {val!r}")


def load_pre_recovery_csv_from_git() -> tuple[str, list[dict]]:
    blob = subprocess.check_output(
        ["git", "-C", str(REPO_ROOT), "show", f"{BASE_COMMIT}:studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv"]
    )
    sha = sha256_bytes(blob)
    if sha != EXPECTED_PRE_RECOVERY_CSV_SHA256:
        raise SystemExit(f"Git base CSV SHA mismatch: {sha} != {EXPECTED_PRE_RECOVERY_CSV_SHA256}")
    rows = list(csv.DictReader(io.StringIO(blob.decode("utf-8"), newline="")))
    return sha, rows


def main() -> None:
    pre_sha, pre_rows = load_pre_recovery_csv_from_git()

    # 1. Run fixed build_case_table.py & patch_per_case_csv.py
    subprocess.run([sys.executable, str(BUILD_CASE_TABLE), "--out-csv", str(RECOVERED_CSV)], check=True)
    subprocess.run([sys.executable, str(PATCH_SCRIPT)], check=True)

    rec_sha = sha256_file(RECOVERED_CSV)
    retry_out_sha = sha256_file(RETRY_OUT_CSV)
    if rec_sha != EXPECTED_RECOVERED_CSV_SHA256 or retry_out_sha != EXPECTED_RECOVERED_CSV_SHA256:
        raise SystemExit(f"Recovered CSV SHA mismatch: raw={rec_sha}, retry_out={retry_out_sha}")

    with RECOVERED_CSV.open(encoding="utf-8", newline="") as fh:
        rec_rows = list(csv.DictReader(fh))
    assert len(rec_rows) == 6254 and len(pre_rows) == 6254

    # 2. Load catalog plan (3,127 scoring + 111 prereq = 3,238 cases/mode)
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    assert [c["category"] for c in plan["categories"]] == CATALOG_14
    scoring_ids = set()
    prereq_ids = set()
    for c in plan["categories"]:
        for cid in c["case_ids"]:
            if "_prereq_" in cid:
                prereq_ids.add(cid)
            else:
                scoring_ids.add(cid)
    assert len(scoring_ids) == 3127 and len(prereq_ids) == 111

    # 3. Load all scored BFCL results & scores
    results_map: dict[tuple[str, str, str], tuple[str, Path, dict]] = {}
    score_incorrect: dict[tuple[str, str, str], set[str]] = {}
    for src, mode, root in [("on_base", "on", ON_ROOT), ("off_base", "off", OFF_ROOT)]:
        for arm in ARMS:
            model = f"deepseek-flash-thinking-{mode}-{arm}"
            for f in sorted(glob.glob(str(root / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
                pf = Path(f)
                for obj in load_jsonl(pf):
                    results_map[(mode, arm, obj["id"])] = (src, pf, obj)
            for f in sorted(glob.glob(str(root / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True)):
                pf = Path(f)
                cat = pf.name[len("BFCL_v4_"):-len("_score.json")]
                if cat in CATALOG_14:
                    srows = load_jsonl(pf)
                    score_incorrect[(mode, arm, cat)] = {r["id"] for r in srows[1:]}

    for arm, cat, rel_res, rel_sc in [
        (
            "U", "memory_rec_sum",
            "result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json",
            "score/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_score.json",
        ),
        (
            "SX", "multi_turn_miss_func",
            "result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json",
            "score/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_score.json",
        ),
    ]:
        retry_ids = {o["id"] for o in load_jsonl(RETRY_LIVE / rel_res)}
        pf_res = EVAL_OUT / rel_res
        for obj in load_jsonl(pf_res):
            results_map[("off", arm, obj["id"])] = ("retry39" if obj["id"] in retry_ids else "off_base", pf_res, obj)
        srows = load_jsonl(EVAL_OUT / rel_sc)
        score_incorrect[("off", arm, cat)] = {r["id"] for r in srows[1:]}

    # 4. Load all bills across on_base, off_base, retry39-live and verify ledger accounting
    bills_by_slot: dict[tuple[str, str, str], dict[tuple[int, str, int], list[dict]]] = defaultdict(
        lambda: defaultdict(list)
    )
    ledger_summaries = []
    for mode, src_rank, src_name, root in [
        ("on", 0, "on_base", ON_ROOT),
        ("off", 0, "off_base", OFF_ROOT),
        ("off", 1, "retry39", RETRY_LIVE),
    ]:
        bpath = root / "bills.jsonl"
        spath = root / "spend.json"
        spend = json.loads(spath.read_text(encoding="utf-8"))
        total_lines = 0
        scoring_lines = 0
        prereq_lines = 0
        with bpath.open(encoding="utf-8") as fh:
            for ln, line in enumerate(fh, 1):
                if not line.strip():
                    continue
                total_lines += 1
                b = json.loads(line)
                assert b["thinking"] == mode and b.get("billed") is True and not b.get("usage_inconsistent")
                assert int(b["prompt_cache_hit_tokens"]) + int(b["prompt_cache_miss_tokens"]) == int(b["prompt_tokens"])
                if b["reasoning_tokens"] is not None:
                    assert 0 <= int(b["reasoning_tokens"]) <= int(b["output_tokens"])
                b["_line"] = ln
                cid = b["case_id"]
                if cid in prereq_ids:
                    prereq_lines += 1
                elif cid in scoring_ids:
                    scoring_lines += 1
                else:
                    raise SystemExit(f"Unknown case_id {cid} in {bpath}:{ln}")
                bills_by_slot[(mode, b["arm"], cid)][(src_rank, src_name, int(b["session"]))].append(b)
        assert total_lines == int(spend["requests_billed"])
        ledger_summaries.append({
            "source": src_name,
            "thinking_mode": mode,
            "bills_path": str(bpath),
            "bills_sha256": sha256_file(bpath),
            "total_billed_requests": total_lines,
            "scoring_billed_requests": scoring_lines,
            "prereq_billed_requests": prereq_lines,
            "matches_spend_requests_billed": True,
        })

    # 5. Whole-table scan across all 6,254 rows x 4 arms = 25,016 scoring slots + 888 prereq slots
    pre_index = {(r["thinking_mode"], r["case_id"]): (idx, r) for idx, r in enumerate(pre_rows, start=2)}
    rec_index = {(r["thinking_mode"], r["case_id"]): (idx, r) for idx, r in enumerate(rec_rows, start=2)}

    step0_rows: list[dict[str, Any]] = []
    exact_seq_matches = 0
    accuracy_matches = 0
    t0s0_matches = 0

    for line_no, (prow, rrow) in enumerate(zip(pre_rows, rec_rows), start=2):
        mode = rrow["thinking_mode"]
        cat = rrow["category"]
        cid = rrow["case_id"]
        assert "_prereq_" not in cid and "prereq" not in cid.lower()
        assert rrow["official_settlement"] == "false"

        s0_rec: dict[str, Any] = {"thinking_mode": mode, "category": cat, "case_id": cid}
        for arm in ARMS:
            assert rrow[f"finished_{arm}"] == "1"
            exp_corr = int(cid not in score_incorrect[(mode, arm, cat)])
            assert int(rrow[f"correct_{arm}"]) == exp_corr and int(rrow[f"correct_allids_{arm}"]) == exp_corr
            accuracy_matches += 1

            _, _, robj = results_map[(mode, arm, cid)]
            in_seq = flatten_tokens(robj["input_token_count"])
            out_seq = flatten_tokens(robj["output_token_count"])
            smap = bills_by_slot[(mode, arm, cid)]
            matched_sks = [
                sk for sk, blist in sorted(smap.items())
                if [int(x["prompt_tokens"]) for x in blist] == in_seq
                and [int(x["output_tokens"]) for x in blist] == out_seq
            ]
            assert len(matched_sks) == 1 and matched_sks[0] == max(smap.keys())
            exact_seq_matches += 1

            succ_blist = smap[matched_sks[0]]
            assert int(succ_blist[0]["turn"]) == 0 and int(succ_blist[0]["step"]) == 0
            t0s0_matches += 1
            p0 = int(succ_blist[0]["prompt_tokens"])
            bl = len(succ_blist)

            pt = int(rrow[f"prompt_tokens_{arm}"])
            ot = int(rrow[f"output_tokens_{arm}"])
            tt = int(rrow[f"total_tokens_{arm}"])
            csv_bl = int(rrow[f"bills_{arm}"])
            assert (pt, ot, tt, csv_bl) == (sum(in_seq), sum(out_seq), sum(in_seq) + sum(out_seq), bl)

            s0_rec[f"t0s0_prompt_tokens_{arm}"] = p0
            s0_rec[f"bills_{arm}"] = bl
            s0_rec[f"pre_payload_tokens_{arm}"] = bl * p0

        s0_rec["official_settlement"] = "false"
        step0_rows.append(s0_rec)

    assert exact_seq_matches == 25016 and accuracy_matches == 25016 and t0s0_matches == 25016

    # Write exact Step-0 pre-payload companion CSV
    step0_fields = [
        "thinking_mode", "category", "case_id",
        "t0s0_prompt_tokens_U", "bills_U", "pre_payload_tokens_U",
        "t0s0_prompt_tokens_S", "bills_S", "pre_payload_tokens_S",
        "t0s0_prompt_tokens_X", "bills_X", "pre_payload_tokens_X",
        "t0s0_prompt_tokens_SX", "bills_SX", "pre_payload_tokens_SX",
        "official_settlement",
    ]
    with STEP0_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=step0_fields)
        w.writeheader()
        w.writerows(step0_rows)

    # 6. Audit all multi-session bill groups (scoring + prerequisite) and cell-level CSV diff
    multi_session_scoring_checks = []
    multi_session_prereq_checks = []
    for (mode, arm, cid), smap in sorted(bills_by_slot.items()):
        if len(smap) <= 1:
            continue
        is_pre = cid in prereq_ids
        ordered_sks = sorted(smap.keys())
        succ_sk = ordered_sks[-1]
        sess_details = []
        for sk in ordered_sks:
            blist = smap[sk]
            pt = sum(int(x["prompt_tokens"]) for x in blist)
            ot = sum(int(x["output_tokens"]) for x in blist)
            sess_details.append({
                "source": sk[1],
                "session": sk[2],
                "role": "succeeded_run_kept" if sk == succ_sk else "failed_or_interrupted_procedure_excluded",
                "line_range": f"L{blist[0]['_line']}..L{blist[-1]['_line']}",
                "attempt_range": f"{blist[0]['attempt']}..{blist[-1]['attempt']}",
                "turn_step_range": f"({blist[0]['turn']},{blist[0]['step']})..({blist[-1]['turn']},{blist[-1]['step']})",
                "bills": len(blist),
                "prompt_tokens": pt,
                "output_tokens": ot,
                "total_tokens": pt + ot,
            })

        if is_pre:
            assert (mode, cid) not in rec_index
            multi_session_prereq_checks.append({
                "thinking_mode": mode,
                "case_id": cid,
                "arm": arm,
                "is_prerequisite": True,
                "present_in_scored_csv": False,
                "tokens_in_scored_csv": 0,
                "sessions": sess_details,
                "official_settlement": False,
            })
        else:
            line_no, prow = pre_index[(mode, cid)]
            _, rrow = rec_index[(mode, cid)]
            _, rpath, robj = results_map[(mode, arm, cid)]
            in_seq = flatten_tokens(robj["input_token_count"])
            out_seq = flatten_tokens(robj["output_token_count"])
            deliv = {
                "prompt_tokens": int(prow[f"prompt_tokens_{arm}"]),
                "output_tokens": int(prow[f"output_tokens_{arm}"]),
                "total_tokens": int(prow[f"total_tokens_{arm}"]),
                "bills": int(prow[f"bills_{arm}"]),
            }
            recov = {
                "prompt_tokens": int(rrow[f"prompt_tokens_{arm}"]),
                "output_tokens": int(rrow[f"output_tokens_{arm}"]),
                "total_tokens": int(rrow[f"total_tokens_{arm}"]),
                "bills": int(rrow[f"bills_{arm}"]),
            }
            exp_spec = EXPECTED_FOUR_NAMED_SLOTS.get((mode, cid, arm))
            assert exp_spec is not None, f"Unexpected additional multi-session scoring slot found: {(mode, cid, arm)}"
            assert deliv == exp_spec["delivered"], f"Delivered mismatch on {(mode, cid, arm)}: {deliv}"
            assert recov == exp_spec["succeeded"], f"Recovered mismatch on {(mode, cid, arm)}: {recov}"
            assert succ_sk[1] == exp_spec["expected_source"] and succ_sk[2] == exp_spec["expected_session"]

            multi_session_scoring_checks.append({
                "csv_line": line_no,
                "thinking_mode": mode,
                "category": rrow["category"],
                "case_id": cid,
                "arm": arm,
                "succeeded_source": succ_sk[1],
                "succeeded_session": succ_sk[2],
                "bfcl_result_path": str(rpath),
                "bfcl_result_steps": len(in_seq),
                "exact_step_by_step_bfcl_sequence_match": True,
                "delivered_pre_recovery": deliv,
                "recovered_succeeded_run": recov,
                "delta_vs_delivered": {
                    "prompt_tokens": recov["prompt_tokens"] - deliv["prompt_tokens"],
                    "output_tokens": recov["output_tokens"] - deliv["output_tokens"],
                    "total_tokens": recov["total_tokens"] - deliv["total_tokens"],
                    "bills": recov["bills"] - deliv["bills"],
                },
                "was_contaminated_in_delivered_csv": deliv != recov,
                "correct_label": int(rrow[f"correct_{arm}"]),
                "sessions": sess_details,
                "official_settlement": False,
            })

    assert len(multi_session_scoring_checks) == 4
    assert len(multi_session_prereq_checks) == 2

    # Check exact row-by-row diff between pre-recovery ab43ea20 and recovered 90cb5c30
    changed_csv_rows = []
    ledger_csv_rows = []
    for line_no, (prow, rrow) in enumerate(zip(pre_rows, rec_rows), start=2):
        if prow != rrow:
            diff_cols = {k: {"before": prow[k], "after": rrow[k]} for k in prow if prow[k] != rrow[k]}
            changed_csv_rows.append({
                "csv_line": line_no,
                "thinking_mode": rrow["thinking_mode"],
                "category": rrow["category"],
                "case_id": rrow["case_id"],
                "changed_columns": diff_cols,
            })

    assert len(changed_csv_rows) == 3

    for item in sorted(multi_session_scoring_checks, key=lambda x: x["csv_line"]):
        d = item["delivered_pre_recovery"]
        s = item["recovered_succeeded_run"]
        dl = item["delta_vs_delivered"]
        ledger_csv_rows.append({
            "csv_line": item["csv_line"],
            "thinking_mode": item["thinking_mode"],
            "category": item["category"],
            "case_id": item["case_id"],
            "arm": item["arm"],
            "status_in_delivered_csv": "contaminated_mixed_sessions" if item["was_contaminated_in_delivered_csv"] else "already_clean_succeeded_retry_only",
            "succeeded_source": item["succeeded_source"],
            "succeeded_session": item["succeeded_session"],
            "delivered_prompt_tokens": d["prompt_tokens"],
            "delivered_output_tokens": d["output_tokens"],
            "delivered_total_tokens": d["total_tokens"],
            "delivered_bills": d["bills"],
            "recovered_prompt_tokens": s["prompt_tokens"],
            "recovered_output_tokens": s["output_tokens"],
            "recovered_total_tokens": s["total_tokens"],
            "recovered_bills": s["bills"],
            "delta_prompt_tokens": dl["prompt_tokens"],
            "delta_output_tokens": dl["output_tokens"],
            "delta_total_tokens": dl["total_tokens"],
            "delta_bills": dl["bills"],
            "bfcl_sequence_match": "exact",
            "official_settlement": "false",
        })

    RECOVER_DIR.mkdir(parents=True, exist_ok=True)
    ledger_out = RECOVER_DIR / "recovered_slots_ledger.csv"
    with ledger_out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ledger_csv_rows[0].keys()))
        w.writeheader()
        w.writerows(ledger_csv_rows)

    verification = {
        "official_settlement": False,
        "verification_date": "2026-12-12",
        "reporting_branch": "agy/carbon-recover-succeeded-tokens-2026-12-12",
        "reference_branch": "agy/reference-mixed-token-intermediaries-2026-12-12",
        "billing_rule": "succeeded_run_only_exact_prompt_plus_output_no_cost_no_cache_adjustment",
        "artifacts": {
            "pre_recovery_mixed_csv_sha256": pre_sha,
            "recovered_per_case_csv_path": str(RECOVERED_CSV.relative_to(REPO_ROOT)),
            "recovered_per_case_csv_sha256": rec_sha,
            "retry_score_output_csv_path": str(RETRY_OUT_CSV.relative_to(REPO_ROOT)),
            "retry_score_output_csv_sha256": retry_out_sha,
            "step0_pre_payload_csv_path": str(STEP0_CSV.relative_to(REPO_ROOT)),
            "step0_pre_payload_csv_sha256": sha256_file(STEP0_CSV),
        },
        "whole_table_scan_summary": {
            "catalog_sets": 14,
            "scoring_cases_per_mode": 3127,
            "prerequisite_cases_per_mode": 111,
            "csv_rows_total": 6254,
            "scoring_slots_total": 25016,
            "prerequisite_slots_total": 888,
            "unfinished_scoring_slots": 0,
            "prerequisite_rows_in_scored_csv": 0,
            "prerequisite_tokens_in_scored_csv": 0,
            "bfcl_result_exact_token_sequence_matches": exact_seq_matches,
            "bfcl_score_exact_accuracy_matches": accuracy_matches,
            "turn0_step0_first_bill_verified_slots": t0s0_matches,
            "multi_session_scoring_slots_total": len(multi_session_scoring_checks),
            "additional_multi_session_scoring_slots_beyond_known_four": 0,
            "contaminated_slots_fixed": len(changed_csv_rows),
            "unchanged_rows_vs_pre_recovery_csv": 6254 - len(changed_csv_rows),
            "official_settlement_false_on_all_rows": True,
        },
        "four_named_slots_verification": sorted(multi_session_scoring_checks, key=lambda x: x["csv_line"]),
        "prerequisite_multi_session_exclusion_verification": multi_session_prereq_checks,
        "changed_csv_rows_vs_pre_recovery": changed_csv_rows,
        "raw_bill_ledgers": ledger_summaries,
    }
    ver_out = RECOVER_DIR / "recovery_verification.json"
    ver_out.write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    print(f"Verified 25,016/25,016 slots -> {ver_out} (CSV SHA-256: {rec_sha})")


if __name__ == "__main__":
    main()
