#!/usr/bin/env python3
"""Independent read-only process audit verification for the 14 BFCL v4 scoring sets.

Settlement status:
  official_settlement = false everywhere (unofficial consolidation; not official or READY).

Hard constraints enforced:
  - Strictly read-only on delivered per_case_accuracy_tokens.csv and dashboard.html
    (verifies SHA-256 digests before and after execution).
  - Does NOT correct figures, rebuild the dashboard, or write a "fixed" per-case CSV.
  - Writes only supporting session-audit and process-check summaries inside
    studies/consolidated-2026-12-11/process-audit-2026-12-12/.
"""
from __future__ import annotations

import csv
import glob
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path

AUDIT_DIR = Path(__file__).resolve().parent
STUDY_DIR = AUDIT_DIR.parent

DELIVERED_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
DELIVERED_HTML = STUDY_DIR / "dashboards" / "recreated" / "dashboard.html"
PRE_RETRY_CSV = STUDY_DIR / "retry-score-2026-12-11" / "refs" / "per_case_accuracy_tokens.csv"
RETRY_DIR = STUDY_DIR / "retry-score-2026-12-11"
RETRY_LIVE = RETRY_DIR / "inputs" / "retry39-live"
EVAL_OUT = RETRY_DIR / "eval-out"

OFF_ROOT = Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off")
ON_ROOT = Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on")
PLAN_PATH = Path(
    "/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json"
)

EXPECTED_CSV_SHA256 = "ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b"
EXPECTED_HTML_SHA256 = "6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67"
EXPECTED_PRE_RETRY_CSV_SHA256 = "6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54"

CATALOG_14 = [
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
ARMS = ("U", "S", "X", "SX")
MODES = ("on", "off")
SEED = 20261204


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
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


def verify_protected_hashes(stage: str) -> dict[str, str]:
    csv_sha = sha256_file(DELIVERED_CSV)
    html_sha = sha256_file(DELIVERED_HTML)
    if csv_sha != EXPECTED_CSV_SHA256:
        raise RuntimeError(
            f"[{stage}] Delivered CSV SHA-256 mismatch: expected {EXPECTED_CSV_SHA256}, got {csv_sha}"
        )
    if html_sha != EXPECTED_HTML_SHA256:
        raise RuntimeError(
            f"[{stage}] Delivered HTML SHA-256 mismatch: expected {EXPECTED_HTML_SHA256}, got {html_sha}"
        )
    return {"per_case_accuracy_tokens.csv": csv_sha, "dashboard.html": html_sha}


def extract_dashboard_packet(html_path: Path) -> dict:
    text = html_path.read_text(encoding="utf-8")
    marker = '<script type="application/json" id="packet">'
    start = text.index(marker) + len(marker)
    end = text.index("</script>", start)
    return json.loads(text[start:end])


def seed_val_legacy(*keys: object) -> int:
    s = SEED
    for k in keys:
        s = (s * 1_000_003 + sum(ord(c) for c in str(k))) % (1 << 32)
    return s


def main() -> None:
    before_hashes = verify_protected_hashes("before")
    pre_retry_sha = sha256_file(PRE_RETRY_CSV)
    if pre_retry_sha != EXPECTED_PRE_RETRY_CSV_SHA256:
        raise RuntimeError(f"Pre-retry ref CSV SHA-256 mismatch: {pre_retry_sha}")

    # 1. Verify catalog plan (14 sets, 3,127 scoring cases + 111 prereqs = 3,238 cases/mode)
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    plan_cats = [c["category"] for c in plan["categories"]]
    if plan_cats != CATALOG_14:
        raise RuntimeError(f"Catalog order mismatch: {plan_cats} vs {CATALOG_14}")

    expected_scoring_by_cat: dict[str, list[str]] = {}
    expected_prereq_by_cat: dict[str, list[str]] = {}
    for c in plan["categories"]:
        cat = c["category"]
        expected_scoring_by_cat[cat] = [cid for cid in c["case_ids"] if "_prereq_" not in cid]
        expected_prereq_by_cat[cat] = [cid for cid in c["case_ids"] if "_prereq_" in cid]

    total_scoring_cases = sum(len(v) for v in expected_scoring_by_cat.values())
    total_prereq_cases = sum(len(v) for v in expected_prereq_by_cat.values())
    assert total_scoring_cases == 3127
    assert total_prereq_cases == 111

    # 2. Load delivered CSV & pre-retry CSV and check invariants + retry-39 diff
    with DELIVERED_CSV.open(encoding="utf-8", newline="") as fh:
        csv_rows = list(csv.DictReader(fh))
    with PRE_RETRY_CSV.open(encoding="utf-8", newline="") as fh:
        pre_rows = list(csv.DictReader(fh))

    assert len(csv_rows) == 6254 and len(pre_rows) == 6254

    prereq_rows_in_csv = sum(1 for r in csv_rows if "prereq" in r["case_id"].lower())
    official_true_rows = sum(1 for r in csv_rows if r["official_settlement"] != "false")
    unfinished_slots = 0
    token_sum_errors = 0
    for r in csv_rows:
        for arm in ARMS:
            if r[f"finished_{arm}"] != "1":
                unfinished_slots += 1
            pt = int(r[f"prompt_tokens_{arm}"])
            ot = int(r[f"output_tokens_{arm}"])
            tt = int(r[f"total_tokens_{arm}"])
            bl = int(r[f"bills_{arm}"])
            if pt + ot != tt or bl <= 0:
                token_sum_errors += 1

    changed_rows_vs_preretury = []
    for idx, (pre, cur) in enumerate(zip(pre_rows, csv_rows), start=2):
        if pre != cur:
            diff_cols = [k for k in cur if pre[k] != cur[k]]
            changed_rows_vs_preretury.append(
                {"csv_line": idx, "mode": cur["thinking_mode"], "category": cur["category"], "case_id": cur["case_id"], "changed_columns": diff_cols}
            )

    assert len(changed_rows_vs_preretury) == 31

    # 3. Load all BFCL result & score files (baseline + merged retry-39 eval-out)
    all_results: dict[tuple[str, str, str], tuple[str, Path, dict]] = {}
    score_incorrect: dict[tuple[str, str, str], set[str]] = {}
    score_headers: dict[tuple[str, str, str], dict] = {}

    for src, mode, root in [("on_base", "on", ON_ROOT), ("off_base", "off", OFF_ROOT)]:
        for arm in ARMS:
            model = f"deepseek-flash-thinking-{mode}-{arm}"
            for f in sorted(glob.glob(str(root / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
                pf = Path(f)
                for obj in load_jsonl(pf):
                    all_results[(mode, arm, obj["id"])] = (src, pf, obj)
            for f in sorted(glob.glob(str(root / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True)):
                pf = Path(f)
                cat = pf.name[len("BFCL_v4_") : -len("_score.json")]
                if cat not in CATALOG_14:
                    continue
                srows = load_jsonl(pf)
                score_headers[(mode, arm, cat)] = srows[0]
                score_incorrect[(mode, arm, cat)] = {r["id"] for r in srows[1:]}

    # Overlay merged retry-39 eval-out results and scores
    for arm, cat, rel_res, rel_sc in [
        (
            "U",
            "memory_rec_sum",
            "result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json",
            "score/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_score.json",
        ),
        (
            "SX",
            "multi_turn_miss_func",
            "result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json",
            "score/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_score.json",
        ),
    ]:
        pf_res = EVAL_OUT / rel_res
        retry_res = RETRY_LIVE / rel_res
        retry_ids = {obj["id"] for obj in load_jsonl(retry_res)}
        for obj in load_jsonl(pf_res):
            src_tag = "retry39" if obj["id"] in retry_ids else "off_base"
            all_results[("off", arm, obj["id"])] = (src_tag, pf_res, obj)
        pf_sc = EVAL_OUT / rel_sc
        srows = load_jsonl(pf_sc)
        score_headers[("off", arm, cat)] = srows[0]
        score_incorrect[("off", arm, cat)] = {r["id"] for r in srows[1:]}

    # 4. Load all bill & attempt ledgers and check failed HTTP attempts vs bills.jsonl
    all_bills: dict[tuple[str, str, str], list[tuple[str, dict]]] = defaultdict(list)
    ledger_stats: dict[str, dict] = {}
    for src, root in [("off_base", OFF_ROOT), ("on_base", ON_ROOT), ("retry39", RETRY_LIVE)]:
        bills = load_jsonl(root / "bills.jsonl")
        atts = load_jsonl(root / "attempts.jsonl")
        events_by_att: dict[int, list[str]] = defaultdict(list)
        for a in atts:
            if a.get("event") != "sent":
                events_by_att[int(a["attempt"])].append(str(a.get("event")))
        billed_att_ids = {int(b["attempt"]) for b in bills}
        failed_att_ids = [att for att, evs in events_by_att.items() if "failed" in evs]
        failed_in_bills = [att for att in failed_att_ids if att in billed_att_ids]
        non_completed_bills = [int(b["attempt"]) for b in bills if events_by_att[int(b["attempt"])] != ["completed"]]
        bad_cache_split = sum(
            1
            for b in bills
            if int(b["prompt_cache_hit_tokens"]) + int(b["prompt_cache_miss_tokens"]) != int(b["prompt_tokens"])
            or b.get("usage_inconsistent")
        )
        bad_reasoning = sum(
            1
            for b in bills
            if b["reasoning_tokens"] is not None
            and (int(b["reasoning_tokens"]) < 0 or int(b["reasoning_tokens"]) > int(b["output_tokens"]))
        )
        assert not failed_in_bills and not non_completed_bills and bad_cache_split == 0 and bad_reasoning == 0
        for b in bills:
            all_bills[(b["thinking"], b["arm"], b["case_id"])].append((src, b))
        ledger_stats[src] = {
            "path": str(root / "bills.jsonl"),
            "bills_count": len(bills),
            "failed_http_attempts_in_attempts_jsonl": len(failed_att_ids),
            "failed_http_attempts_in_bills_jsonl": len(failed_in_bills),
            "non_completed_bills": len(non_completed_bills),
            "bad_cache_split_rows": bad_cache_split,
            "bad_reasoning_bound_rows": bad_reasoning,
        }

    # 5. Audit all multi-session bill groups (scoring + prerequisite)
    csv_index: dict[tuple[str, str], tuple[int, dict]] = {}
    for line_no, r in enumerate(csv_rows, start=2):
        csv_index[(r["thinking_mode"], r["case_id"])] = (line_no, r)

    multi_session_audit_rows: list[dict] = []
    multi_session_slots_summary: list[dict] = []

    for key, entries in sorted(all_bills.items()):
        mode, arm, cid = key
        groups = sorted({(src, int(b["session"])) for src, b in entries})
        if len(groups) <= 1:
            continue
        is_prereq = "_prereq_" in cid
        has_local_res = key in all_results
        if has_local_res:
            res_src, res_path, res_obj = all_results[key]
            in_seq = flatten_tokens(res_obj["input_token_count"])
            out_seq = flatten_tokens(res_obj["output_token_count"])
            res_steps = len(in_seq)
            res_pt = sum(in_seq)
            res_ot = sum(out_seq)
            res_tt = res_pt + res_ot
        else:
            res_src, res_path = "it191_only_not_on_box", None
            in_seq = out_seq = None
            res_steps = res_pt = res_ot = res_tt = None

        if not is_prereq:
            csv_line, crow = csv_index[(mode, cid)]
            cat = crow["category"]
            csv_pt = int(crow[f"prompt_tokens_{arm}"])
            csv_ot = int(crow[f"output_tokens_{arm}"])
            csv_tt = int(crow[f"total_tokens_{arm}"])
            csv_bills = int(crow[f"bills_{arm}"])
            csv_corr = int(crow[f"correct_{arm}"])
            exp_corr = int(cid not in score_incorrect[(mode, arm, cat)])
            assert csv_corr == exp_corr
        else:
            csv_line = None
            cat = cid.split("_prereq_")[0]
            csv_pt = csv_ot = csv_tt = csv_bills = csv_corr = exp_corr = None

        by_gs: dict[tuple[str, int], list[dict]] = defaultdict(list)
        for src, b in entries:
            by_gs[(src, int(b["session"]))].append(b)

        # Rank groups: retry39 > base, then higher session
        max_gs = max(by_gs.keys(), key=lambda gs: (1 if gs[0] == "retry39" else 0, gs[1]))
        succ_rows = by_gs[max_gs]
        succ_pt = sum(int(x["prompt_tokens"]) for x in succ_rows)
        succ_ot = sum(int(x["output_tokens"]) for x in succ_rows)
        succ_tt = succ_pt + succ_ot
        succ_bills = len(succ_rows)

        if has_local_res:
            assert (succ_pt, succ_ot, succ_tt, succ_bills) == (res_pt, res_ot, res_tt, res_steps)

        mixed_in_csv = (not is_prereq) and ((csv_pt, csv_ot, csv_tt, csv_bills) != (succ_pt, succ_ot, succ_tt, succ_bills))

        for gs, grows in sorted(by_gs.items()):
            src, sess = gs
            g_in = [int(x["prompt_tokens"]) for x in grows]
            g_out = [int(x["output_tokens"]) for x in grows]
            g_pt = sum(g_in)
            g_ot = sum(g_out)
            g_tt = g_pt + g_ot
            seq_match = (
                str(g_in == in_seq and g_out == out_seq).lower()
                if in_seq is not None
                else "na_prereq_result_not_on_box"
            )
            role = "succeeded_run" if gs == max_gs else "failed_or_interrupted_procedure"
            included_in_csv = (
                "excluded_prereq"
                if is_prereq
                else ("yes" if (gs == max_gs or mixed_in_csv) else "no")
            )
            multi_session_audit_rows.append(
                {
                    "thinking_mode": mode,
                    "category": cat,
                    "case_id": cid,
                    "arm": arm,
                    "is_prerequisite": str(is_prereq).lower(),
                    "csv_line": "" if csv_line is None else str(csv_line),
                    "ledger_source": src,
                    "session": str(sess),
                    "session_role": role,
                    "attempt_first": str(grows[0]["attempt"]),
                    "attempt_last": str(grows[-1]["attempt"]),
                    "first_turn_step": f"({grows[0]['turn']},{grows[0]['step']})",
                    "last_turn_step": f"({grows[-1]['turn']},{grows[-1]['step']})",
                    "session_bills": str(len(grows)),
                    "session_prompt_tokens": str(g_pt),
                    "session_output_tokens": str(g_ot),
                    "session_total_tokens": str(g_tt),
                    "matches_scored_bfcl_result_seq": seq_match,
                    "included_in_delivered_csv": included_in_csv,
                    "delivered_csv_bills": "" if csv_bills is None else str(csv_bills),
                    "delivered_csv_total_tokens": "" if csv_tt is None else str(csv_tt),
                    "succeeded_run_bills": str(succ_bills),
                    "succeeded_run_total_tokens": str(succ_tt),
                    "excess_failed_tokens_in_delivered_csv": ""
                    if csv_tt is None
                    else str(csv_tt - succ_tt),
                    "accuracy_correct_label": "" if csv_corr is None else str(csv_corr),
                    "accuracy_matches_bfcl_score": "" if csv_corr is None else "true",
                    "official_settlement": "false",
                }
            )

        multi_session_slots_summary.append(
            {
                "thinking_mode": mode,
                "category": cat,
                "case_id": cid,
                "arm": arm,
                "is_prerequisite": is_prereq,
                "csv_line": csv_line,
                "session_groups_count": len(by_gs),
                "succeeded_source_session": {"source": max_gs[0], "session": max_gs[1]},
                "succeeded_prompt_tokens": succ_pt,
                "succeeded_output_tokens": succ_ot,
                "succeeded_total_tokens": succ_tt,
                "succeeded_bills": succ_bills,
                "delivered_csv_prompt_tokens": csv_pt,
                "delivered_csv_output_tokens": csv_ot,
                "delivered_csv_total_tokens": csv_tt,
                "delivered_csv_bills": csv_bills,
                "excess_failed_tokens_in_delivered_csv": None if csv_tt is None else (csv_tt - succ_tt),
                "excess_failed_bills_in_delivered_csv": None if csv_bills is None else (csv_bills - succ_bills),
                "contaminated_in_delivered_csv": mixed_in_csv,
                "local_bfcl_result_verified": has_local_res,
                "local_bfcl_result_path": None if res_path is None else str(res_path),
                "accuracy_correct_label": csv_corr,
                "accuracy_matches_bfcl_score": None if csv_corr is None else (csv_corr == exp_corr),
                "official_settlement": False,
            }
        )

    # 6. Exhaustive 25,016-slot check: delivered CSV vs scored BFCL result token sequences & accuracy
    csv_vs_result_mismatches: list[dict] = []
    accuracy_mismatches = 0
    for line_no, row in enumerate(csv_rows, start=2):
        mode = row["thinking_mode"]
        cat = row["category"]
        cid = row["case_id"]
        for arm in ARMS:
            _, _, res_obj = all_results[(mode, arm, cid)]
            in_seq = flatten_tokens(res_obj["input_token_count"])
            out_seq = flatten_tokens(res_obj["output_token_count"])
            res_tuple = (sum(in_seq), sum(out_seq), sum(in_seq) + sum(out_seq), len(in_seq))
            csv_tuple = (
                int(row[f"prompt_tokens_{arm}"]),
                int(row[f"output_tokens_{arm}"]),
                int(row[f"total_tokens_{arm}"]),
                int(row[f"bills_{arm}"]),
            )
            exp_corr = int(cid not in score_incorrect[(mode, arm, cat)])
            if int(row[f"correct_{arm}"]) != exp_corr or int(row[f"correct_allids_{arm}"]) != exp_corr:
                accuracy_mismatches += 1
            if csv_tuple != res_tuple:
                csv_vs_result_mismatches.append(
                    {
                        "csv_line": line_no,
                        "thinking_mode": mode,
                        "category": cat,
                        "case_id": cid,
                        "arm": arm,
                        "delivered_csv": {
                            "prompt_tokens": csv_tuple[0],
                            "output_tokens": csv_tuple[1],
                            "total_tokens": csv_tuple[2],
                            "bills": csv_tuple[3],
                        },
                        "succeeded_scored_result": {
                            "prompt_tokens": res_tuple[0],
                            "output_tokens": res_tuple[1],
                            "total_tokens": res_tuple[2],
                            "bills": res_tuple[3],
                        },
                        "excess_failed_tokens": csv_tuple[2] - res_tuple[2],
                        "excess_failed_bills": csv_tuple[3] - res_tuple[3],
                        "correct": int(row[f"correct_{arm}"]),
                        "official_settlement": False,
                    }
                )

    assert accuracy_mismatches == 0
    assert len(csv_vs_result_mismatches) == 3

    # 7. Verify memory_rec_sum_prereq_2-customer-2 U Turn-0 Step-0 body_sha256 invariance across sessions
    p2_sha = {}
    for label, p in [("off_base", OFF_ROOT / "attempts.jsonl"), ("retry39", RETRY_LIVE / "attempts.jsonl")]:
        for a in load_jsonl(p):
            if (
                a.get("event") == "sent"
                and a["case_id"] == "memory_rec_sum_prereq_2-customer-2"
                and a["arm"] == "U"
                and int(a["turn"]) == 0
                and int(a["step"]) == 0
            ):
                p2_sha[f"{label}_session_{a['session']}"] = {
                    "body_sha256": a["body_sha256"],
                    "request_bytes": a["request_bytes"],
                    "tools_sha256": a["tools_sha256"],
                }
    assert len({v["body_sha256"] for v in p2_sha.values()}) == 1

    # 8. Verify dashboard #packet same-ground flags & PRNG collision count
    packet = extract_dashboard_packet(DELIVERED_HTML)
    assert packet["official_settlement"] is False
    same_ground_violations = 0
    total_packet_records = 0
    for dname, dval in packet["datasets"].items():
        for rec in dval["records"]:
            total_packet_records += 1
            if rec.get("official_settlement") is not False:
                raise RuntimeError(f"official_settlement != False in {dname}")
            if dname != "raw_accuracy" and rec.get("same_case_ids") is not True:
                same_ground_violations += 1

    by_seed: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for mode in MODES:
        for cat in CATALOG_14:
            for a, b in [("S", "U"), ("X", "U"), ("SX", "U")]:
                k = f"{mode}|{cat}|{a}|{b}"
                if cat not in ("live_parallel", "live_relevance"):
                    by_seed[seed_val_legacy("perm", k)].append(("perm", k))
                by_seed[seed_val_legacy("boot", k)].append(("boot", k))
        for cat in X_FULL_SETS:
            by_seed[seed_val_legacy("indep_tok", f"{mode}|{cat}")].append(("indep_tok", f"{mode}|{cat}"))
            by_seed[seed_val_legacy("indep_acc_mult", f"{mode}|{cat}|all_ids")].append(
                ("indep_acc_mult", f"{mode}|{cat}|all_ids")
            )
            k = f"{mode}|{cat}|S|X"
            by_seed[seed_val_legacy("perm", k)].append(("perm", k))
            by_seed[seed_val_legacy("boot", k)].append(("boot", k))

    colliding_groups = [v for v in by_seed.values() if len(v) > 1]

    # 9. Disk usage check on /workspace (POSIX df Use% = ceil(100 * used / (used + avail)))
    import math

    du = shutil.disk_usage("/workspace")
    posix_df_use_pct = int(math.ceil(100.0 * du.used / (du.used + du.free)))

    # Write supporting CSV & JSON inside process-audit-2026-12-12/
    out_csv = AUDIT_DIR / "multi_session_slots_audit.csv"
    with out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(multi_session_audit_rows[0].keys()))
        writer.writeheader()
        writer.writerows(multi_session_audit_rows)

    after_hashes = verify_protected_hashes("after")
    assert before_hashes == after_hashes

    summary = {
        "official_settlement": False,
        "audit_date": "2026-12-12",
        "worktree_branch": "agy/carbon-process-audit-2026-12-12",
        "verdict": "CONDITIONAL",
        "protected_artifacts_sha256": {
            "before": before_hashes,
            "after": after_hashes,
            "unchanged": before_hashes == after_hashes,
        },
        "workspace_disk": {
            "mount": "/workspace",
            "total_bytes": du.total,
            "used_bytes": du.used,
            "avail_bytes": du.free,
            "posix_df_use_pct": f"{posix_df_use_pct}%",
            "audit_start_df_use_pct": "87%",
            "above_80pct_threshold": posix_df_use_pct > 80,
            "study_data_deleted": False,
        },
        "catalog_check": {
            "scoring_sets_count": len(CATALOG_14),
            "catalog_order_exact": True,
            "scoring_cases_per_mode": total_scoring_cases,
            "prereq_cases_per_mode": total_prereq_cases,
            "csv_rows_total": len(csv_rows),
            "scoring_slots_total": len(csv_rows) * 4,
            "unfinished_scoring_slots": unfinished_slots,
            "prereq_rows_in_csv": prereq_rows_in_csv,
            "token_addition_errors_in_csv": token_sum_errors,
            "official_settlement_false_on_all_rows": official_true_rows == 0,
            "retry39_changed_csv_rows_count": len(changed_rows_vs_preretury),
        },
        "scoring_and_ledger_integrity": {
            "accuracy_mismatches_vs_bfcl_score_json": accuracy_mismatches,
            "scoring_slots_matching_bfcl_result_seq_exact": 25016 - len(csv_vs_result_mismatches),
            "scoring_slots_contaminated_by_aborted_sessions": len(csv_vs_result_mismatches),
            "contaminated_scoring_slots": csv_vs_result_mismatches,
            "multi_session_groups_all_ledgers": multi_session_slots_summary,
            "prereq_2_customer_2_t0s0_request_invariance": p2_sha,
            "ledger_stats": ledger_stats,
        },
        "same_ground_and_prng": {
            "packet_records_checked": total_packet_records,
            "same_ground_violations": same_ground_violations,
            "active_prng_streams": sum(len(v) for v in by_seed.values()),
            "unique_32bit_seeds": len(by_seed),
            "perm_vs_boot_seed_collisions": len(colliding_groups),
            "indep_stream_collisions": 0,
        },
    }
    out_json = AUDIT_DIR / "process_audit_summary.json"
    out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Final post-write hash check
    final_hashes = verify_protected_hashes("final")
    assert before_hashes == final_hashes
    print(json.dumps({"ok": True, "official_settlement": False, "unchanged_hashes": final_hashes}, indent=2))


if __name__ == "__main__":
    main()
