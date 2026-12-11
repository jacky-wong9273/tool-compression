#!/usr/bin/env python3
from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path

from analyze_cuts import analyze, parse, hkt_label

HKT = timezone(timedelta(hours=8))

prev_off = {
    "label": "20:06:11 HKT Asia/Hong_Kong 1 Dec",
    "slots": 9337,
    "billed": 30151,
    "skipped": 1,
    "usd": Decimal("4.028342970"),
    "offpeak": Decimal("2.292141672"),
    "peak": Decimal("1.736201298"),
    "peak_bills": 7653,
    "offpeak_bills": 22498,
    "tokens_total": 104483673,
    "prompt": 101569721,
    "hit": 94038007,
    "miss": 7531714,
    "output": 2913952,
    "reasoning": 0,
    "last_attempt": 30345,
    "cut_at": parse("2026-12-01T12:06:11+00:00"),
    "known_401_attempts": [4134, 27866, 27867],
    "known_skips": [("multi_turn_miss_func_178", "SX")],
}

prev_on = {
    "label": "20:04:55 HKT Asia/Hong_Kong 1 Dec",
    "slots": 10401,
    "billed": 47140,
    "skipped": 0,
    "usd": Decimal("11.845945545"),
    "offpeak": Decimal("7.375098279"),
    "peak": Decimal("4.470847266"),
    "peak_bills": 12442,
    "offpeak_bills": 34698,
    "tokens_total": 284111790,
    "prompt": 274474596,
    "hit": 254033904,
    "miss": 20440692,
    "output": 9637194,
    "reasoning": 4833843,
    "last_attempt": 47145,
    "cut_at": parse("2026-12-01T12:04:55+00:00"),
    "known_401_attempts": [],
    "known_skips": [],
}

pairs = [
    (
        Path("/home/box/cos/full-fly-4h-status/fly-cuts/live-53204afc-it191-2-cut-2026-12-01-2359"),
        prev_off,
        "thinking-off",
        True,
        True,
    ),
    (
        Path("/home/box/cos/full-fly-4h-status/fly-cuts/thinking-on-20261130-cut-2026-12-01-2359"),
        prev_on,
        "thinking-on",
        True,
        False,
    ),
]

results = {}
for dest, prev, fly, use_all, force_last in pairs:
    out = analyze(dest, prev, fly, use_all_bills=use_all, force_include_last=force_last)
    text = json.dumps(out, indent=2, default=str) + "\n"
    (dest / "analysis.json").write_text(text)
    results[fly] = out
    print("=" * 20, fly, "=" * 20)
    skip = {
        "sessions", "first_try_20s_tde_attempts", "retries", "timeouts",
        "slot_cat_arm", "gaps",
    }
    brief = {k: out[k] for k in out if k not in skip}
    print(json.dumps(brief, indent=2, default=str))
    print("NEW 20s TDE after prev:", json.dumps(out["new_first_try_20s_tde"], indent=2, default=str))
    print("NEW true gaps:", json.dumps(out["new_true_gaps"], indent=2, default=str))
    print("ALL GAPS:", json.dumps(out["gaps"], indent=2, default=str))
    print("HTTP 401:", json.dumps(out["http_401"], indent=2, default=str))
    print("NEW 401s:", json.dumps(out["new_401s"], indent=2, default=str))
    print("NEW SKIPS:", json.dumps(out["new_skips"], indent=2, default=str))
    if fly == "thinking-on":
        print("TIMEOUTS:", json.dumps(out["timeouts"], indent=2, default=str))
        print("RETRIES:", json.dumps(out["retries"], indent=2, default=str))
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
