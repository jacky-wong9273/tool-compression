#!/usr/bin/env python3
"""Unofficial matched-prefix analysis for the 2026-12-02 ~20:01 IT-191 cuts.

Compares each fly to the last cut actually delivered to Jacky:
18:38:57 HKT Asia/Hong_Kong thinking-off and 18:38:51 HKT thinking-on.
official_settlement stays false. Does not write into a live out.
"""
from __future__ import annotations

import json
import sys
from datetime import timezone, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, "/workspace/full-fly-status-20261201")
from analyze_cuts import analyze, parse

HKT = timezone(timedelta(hours=8))
ROOT = Path("/home/box/cos/full-fly-4h-status/fly-cuts")
OFF_CUT = ROOT / "live-53204afc-it191-2-cut-2026-12-02-2001"
ON_CUT = ROOT / "thinking-on-20261130-cut-2026-12-02-2001"

prev_off = {
    "label": "18:38:57 HKT Asia/Hong_Kong 2 Dec delivered cut",
    "slots": 10176,
    "billed": 39581,
    "skipped": 1,
    "usd": Decimal("5.093881623"),
    "offpeak": Decimal("3.357680325"),
    "peak": Decimal("1.736201298"),
    "peak_bills": 7653,
    "offpeak_bills": 31928,
    "tokens_total": 149976216,
    "prompt": 146111386,
    "hit": 136121258,
    "miss": 9990128,
    "output": 3864830,
    "reasoning": 0,
    "last_attempt": 39776,
    "cut_at": parse("2026-12-02T10:38:57+00:00"),
    "known_401_attempts": [4134, 27866, 27867],
    "known_skips": [("multi_turn_miss_func_178", "SX")],
}

prev_on = {
    "label": "18:38:51 HKT Asia/Hong_Kong 2 Dec delivered cut",
    "slots": 10655,
    "billed": 50109,
    "skipped": 0,
    "usd": Decimal("12.903851679"),
    "offpeak": Decimal("8.433004413"),
    "peak": Decimal("4.470847266"),
    "peak_bills": 12442,
    "offpeak_bills": 37667,
    "tokens_total": 316055479,
    "prompt": 305376523,
    "hit": 282621932,
    "miss": 22754591,
    "output": 10678956,
    "reasoning": 5404849,
    "last_attempt": 50114,
    "cut_at": parse("2026-12-02T10:38:51+00:00"),
    "known_401_attempts": [],
    "known_skips": [],
}

def brief(out: dict) -> dict:
    skip = {
        "sessions", "first_try_20s_tde_attempts", "retries", "timeouts",
        "slot_cat_arm", "gaps",
    }
    return {k: out[k] for k in out if k not in skip}

def main() -> None:
    results = {}
    for dest, prev, fly in (
        (OFF_CUT, prev_off, "thinking-off"),
        (ON_CUT, prev_on, "thinking-on"),
    ):
        out = analyze(dest, prev, fly, use_all_bills=False)
        text = json.dumps(out, indent=2, default=str) + "\n"
        (dest / "analysis.json").write_text(text)
        results[fly] = out
        print("=" * 20, fly, "=" * 20)
        print(json.dumps(brief(out), indent=2, default=str))
        print("NEW 20s TDE after prev:", json.dumps(out["new_first_try_20s_tde"], indent=2, default=str))
        print("NEW 20s TDE not in locked lists:", json.dumps(out["new_first_try_20s_tde_not_in_locked_lists"], indent=2, default=str))
        print("NEW true gaps:", json.dumps(out["new_true_gaps"], indent=2, default=str))
        print("ALL GAPS:", json.dumps(out["gaps"], indent=2, default=str))
        print("HTTP 401:", json.dumps(out["http_401"], indent=2, default=str))
        print("NEW 401s:", json.dumps(out["new_401s"], indent=2, default=str))
        print("NEW SKIPS:", json.dumps(out["new_skips"], indent=2, default=str))
        print("LONG CONTEXT:", json.dumps(out.get("multi_turn_long_context"), indent=2, default=str))
        if fly == "thinking-on":
            print("TIMEOUTS:", json.dumps(out["timeouts"], indent=2, default=str))
            print("RETRIES:", json.dumps(out["retries"], indent=2, default=str))
            if "memory" in json.dumps({k: out.get(k) for k in out if "memory" in k or "slot_cat" in k}):
                print("SLOT CAT:", json.dumps(out.get("slot_cat"), indent=2, default=str))
                print("SLOT CAT ARM memory-like:")
                sca = out.get("slot_cat_arm") or {}
                for k, v in sca.items():
                    if "memory" in k or "prereq" in k:
                        print(k, json.dumps(v, default=str))

if __name__ == "__main__":
    main()
