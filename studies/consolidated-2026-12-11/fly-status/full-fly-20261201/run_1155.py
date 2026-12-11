#!/usr/bin/env python3
"""Unofficial matched-prefix analysis for the 2026-12-02 11:55 IT-191 cuts."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, "/workspace/full-fly-status-20261201")
from analyze_cuts import analyze, parse

HKT = timezone(timedelta(hours=8))
ROOT = Path("/home/box/cos/full-fly-4h-status/fly-cuts")
OFF_PREV = ROOT / "live-53204afc-it191-2-cut-2026-12-02-0800"
ON_PREV = ROOT / "thinking-on-20261130-cut-2026-12-02-0800"
OFF_CUT = ROOT / "live-53204afc-it191-2-cut-2026-12-02-1155"
ON_CUT = ROOT / "thinking-on-20261130-cut-2026-12-02-1155"

OFF_CUT.mkdir(parents=True, exist_ok=True)
ON_CUT.mkdir(parents=True, exist_ok=True)

# Hardlink unchanged ledger bytes from the 08:00 cut (SHA256 already matched live IT-191).
for name in ["bills.jsonl", "attempts.jsonl", "failures.jsonl", "resume.jsonl", "continue-from.json"]:
    src, dst = OFF_PREV / name, OFF_CUT / name
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    os.link(src, dst)

for name in ["bills.jsonl", "attempts.jsonl", "run.json", "spend.json"]:
    src, dst = ON_PREV / name, ON_CUT / name
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    os.link(src, dst)

copied_at = "2026-12-02T11:55:48+08:00"
(OFF_CUT / "copied_at.txt").write_text(copied_at + "\n")
(ON_CUT / "copied_at.txt").write_text(copied_at + "\n")

process_meta = {
    "collected_at_hkt": "2026-12-02T11:55:48+08:00",
    "rechecked_at_hkt": "2026-12-02T11:57:10+08:00",
    "machine": "IT-191",
    "machine_id": "307ba2e4-2fcc-4bbd-bd5a-b73ce7a19957",
    "official_settlement": False,
    "not_official": True,
    "not_ready": True,
    "tasklist_python": "no python.exe, pythonw.exe, or py.exe at 11:55:48 or 11:57:10 HKT",
    "known_pids_alive": [],
    "known_off_pids_missing": [21124, 39856, 18804, 21040, 26328, 20232, 43064, 3680],
    "known_on_pids_missing": [28624, 42344],
    "thinking_off": {
        "running": False,
        "session_in_run_json": 7,
        "out": r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2",
        "run_status": "incomplete",
        "run_complete": False,
        "run_reason": "writer_crash:PermissionError",
        "run_spend_settled_hkt": "2026-12-02 08:46:22 HKT Asia/Hong_Kong",
        "last_ledger_write_hkt": "2026-12-02 04:22:51 HKT Asia/Hong_Kong",
        "bills_attempts_sha256_match_0800_cut": True,
        "run_spend_copied_from_live_after_settle": True,
        "cut_hkt": "2026-12-02 04:22:51 HKT Asia/Hong_Kong",
    },
    "thinking_on": {
        "running": False,
        "session_in_run_json": 1,
        "out": r"C:\Users\jackywong\Projects\tool-compression\runs\thinking-on-20261130",
        "run_status_still": "running",
        "run_complete": False,
        "run_reason": None,
        "last_ledger_write_hkt": "2026-12-01 22:08:42 HKT Asia/Hong_Kong",
        "spend_run_flushed_hkt": "2026-12-01 22:07:06 HKT Asia/Hong_Kong",
        "files_unchanged_vs": "thinking-on-20261130-cut-2026-12-02-0800",
        "sha256_match": True,
    },
}
(OFF_CUT / "process_meta.json").write_text(json.dumps(process_meta, indent=2) + "\n")
(ON_CUT / "process_meta.json").write_text(json.dumps(process_meta, indent=2) + "\n")

prev_off = {
    "label": "04:22:51 HKT Asia/Hong_Kong 2 Dec delivered cut (settled 08:46; confirmed at 08:00/08:46)",
    "slots": 10117,
    "billed": 38932,
    "skipped": 1,
    "usd": Decimal("4.996467834"),
    "offpeak": Decimal("3.260266536"),
    "peak": Decimal("1.736201298"),
    "peak_bills": 7653,
    "offpeak_bills": 31279,
    "tokens_total": 145009400,
    "prompt": 141196416,
    "hit": 131557045,
    "miss": 9639371,
    "output": 3812984,
    "reasoning": 0,
    "last_attempt": 39125,
    "cut_at": parse("2026-12-02T04:22:51+08:00"),
    "known_401_attempts": [4134, 27866, 27867],
    "known_skips": [("multi_turn_miss_func_178", "SX")],
}

prev_on = {
    "label": "22:08:42 HKT Asia/Hong_Kong 1 Dec (delivered 00:03 2 Dec; confirmed unchanged at 04:01 and 08:00)",
    "slots": 10648,
    "billed": 49879,
    "skipped": 0,
    "usd": Decimal("12.834193041"),
    "offpeak": Decimal("8.363345775"),
    "peak": Decimal("4.470847266"),
    "peak_bills": 12442,
    "offpeak_bills": 37437,
    "tokens_total": 314135157,
    "prompt": 303547162,
    "hit": 280857836,
    "miss": 22689326,
    "output": 10587995,
    "reasoning": 5369070,
    "last_attempt": 49884,
    "cut_at": parse("2026-12-01T14:08:42+00:00"),
    "known_401_attempts": [],
    "known_skips": [],
}

# After settle, run/spend should match the full bill ledger. Still use_all_bills
# so an unflushed tail would be included if present. Exclude the in-flight last slot.
off = analyze(OFF_CUT, prev_off, "thinking-off", use_all_bills=True, force_include_last=False)
(OFF_CUT / "analysis.json").write_text(json.dumps(off, indent=2, default=str) + "\n")

on = analyze(ON_CUT, prev_on, "thinking-on", use_all_bills=True, force_include_last=False)
(ON_CUT / "analysis.json").write_text(json.dumps(on, indent=2, default=str) + "\n")

def brief(out):
    skip = {
        "sessions", "first_try_20s_tde_attempts", "retries", "timeouts",
        "slot_cat_arm", "gaps",
    }
    return {k: out[k] for k in out if k not in skip}

for fly, out in (("thinking-off", off), ("thinking-on", on)):
    print("=" * 20, fly, "=" * 20)
    print(json.dumps(brief(out), indent=2, default=str))
    print("NEW 20s TDE after prev:", json.dumps(out["new_first_try_20s_tde"], indent=2, default=str))
    print("NEW TDE not in locked lists:", json.dumps(out["new_first_try_20s_tde_not_in_locked_lists"], indent=2, default=str))
    print("first_try_20s_tde_kinds:", json.dumps(out["first_try_20s_tde_kinds"], indent=2, default=str))
    print("first_try_20s_tde_n:", out["first_try_20s_tde_n"])
    print("NEW true gaps:", json.dumps(out["new_true_gaps"], indent=2, default=str))
    print("HTTP 401:", json.dumps(out["http_401"], indent=2, default=str))
    print("NEW 401s:", json.dumps(out["new_401s"], indent=2, default=str))
    print("NEW SKIPS:", json.dumps(out["new_skips"], indent=2, default=str))
    print("FAIL ERRORS:", json.dumps(out["fail_errors"], indent=2, default=str))
    print("INCLUDE", out.get("include_last"), out.get("include_reason"))
    print("INFLIGHT", json.dumps(out.get("inflight_slot"), indent=2, default=str))
    print("NEXT", json.dumps(out.get("next_after_cut"), indent=2, default=str))
    print("LAST FINISHED", json.dumps(out.get("last_finished"), indent=2, default=str))
    print("CUT BILL", json.dumps(out.get("cut_bill"), indent=2, default=str))
    print("DELTA", json.dumps(out.get("delta"), indent=2, default=str))
    print("MISS PARAM", json.dumps(out.get("multi_turn_miss_param"), indent=2, default=str))
    print("MISS FUNC", json.dumps(out.get("multi_turn_miss_func"), indent=2, default=str))
    print("BASE", json.dumps(out.get("multi_turn_base"), indent=2, default=str))
    print("LONG CTX", json.dumps(out.get("multi_turn_long_context"), indent=2, default=str))
    print("SLOT CAT", json.dumps(out.get("slot_cat"), indent=2, default=str))
    print("TOKEN MATCH", out.get("token_match"))
    print("USED ALL BILLS", out.get("used_all_bills_after_unflushed_tail"), "unflushed", out.get("unflushed_bills_n"))
    print("SPEND PREFIX", out.get("spend_prefix_n"), out.get("spend_prefix_usd"))
    if fly == "thinking-on":
        print("TIMEOUTS:", json.dumps(out["timeouts"], indent=2, default=str))
        print("RETRIES n", len(out["retries"]))
        print("RETRIES:", json.dumps(out["retries"], indent=2, default=str))

