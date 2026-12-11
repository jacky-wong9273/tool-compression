#!/usr/bin/env python3
"""Run unofficial matched-prefix analysis for the 2026-12-02 04:00 cuts."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, "/workspace/full-fly-status-20261201")
from analyze_cuts import analyze, parse, hkt_label, load_jsonl, is_peak_hkt
from collections import Counter

HKT = timezone(timedelta(hours=8))

off_cut = Path("/home/box/cos/full-fly-4h-status/fly-cuts/live-53204afc-it191-2-cut-2026-12-02-0400")
on_cut = Path("/home/box/cos/full-fly-4h-status/fly-cuts/thinking-on-20261130-cut-2026-12-02-0400")

# Reconstruct the last delivered thinking-off baseline from the 02:56 report:
# 9,768 slots, spend $4.510163295, which matches attempt 35142 miss_param_180 X
# completed 02:54:53 HKT; at 02:55:12 that slot was finished and 180 SX was in flight.
bills = load_jsonl(off_cut / "bills.jsonl")
usd_target = Decimal("4.510163295")
idx = next(i for i, b in enumerate(bills) if Decimal(str(b["running_usd"])) == usd_target)
assert bills[idx]["attempt"] == 35142
prefix = bills[: idx + 1]
assert len(prefix) == idx + 1
tok = Counter()
band_usd = Counter()
band_n = Counter()
usd_sum = Decimal("0")
for b in prefix:
    usd = Decimal(str(b["usd"]))
    usd_sum += usd
    band = b.get("band") or "unknown"
    band_usd[band] += usd
    band_n[band] += 1
    for k in (
        "prompt_tokens",
        "prompt_cache_hit_tokens",
        "prompt_cache_miss_tokens",
        "output_tokens",
        "reasoning_tokens",
    ):
        tok[k] += int(b.get(k) or 0)
tok["total_tokens"] = tok["prompt_tokens"] + tok["output_tokens"]
assert usd_sum == usd_target, (usd_sum, usd_target)

prev_off = {
    "label": "02:55:12 HKT Asia/Hong_Kong 2 Dec delivered cut (last finished 02:54:53, miss_param_180 X)",
    "slots": 9768,
    "billed": len(prefix),
    "skipped": 1,
    "usd": usd_target,
    "offpeak": Decimal(str(band_usd["off_peak"])),
    "peak": Decimal(str(band_usd["peak"])),
    "peak_bills": band_n["peak"],
    "offpeak_bills": band_n["off_peak"],
    "tokens_total": tok["total_tokens"],
    "prompt": tok["prompt_tokens"],
    "hit": tok["prompt_cache_hit_tokens"],
    "miss": tok["prompt_cache_miss_tokens"],
    "output": tok["output_tokens"],
    "reasoning": tok["reasoning_tokens"],
    "last_attempt": 35142,
    "cut_at": parse(bills[idx]["completed_at"]),
    "known_401_attempts": [4134, 27866, 27867],
    "known_skips": [("multi_turn_miss_func_178", "SX")],
}
print("PREV OFF RECON", json.dumps({k: str(v) if isinstance(v, Decimal) else (v.isoformat() if isinstance(v, datetime) else v) for k, v in prev_off.items()}, indent=2))

prev_on = {
    "label": "22:08:42 HKT Asia/Hong_Kong 1 Dec (delivered 00:03 2 Dec)",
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

# thinking-off: include unflushed completed bills; leave last in-flight slot out
off = analyze(off_cut, prev_off, "thinking-off", use_all_bills=True, force_include_last=None)
(off_cut / "analysis.json").write_text(json.dumps(off, indent=2, default=str) + "\n")

# thinking-on: identical files to last delivered full cut; include unflushed tail, exclude in-flight prereq
on = analyze(on_cut, prev_on, "thinking-on", use_all_bills=True, force_include_last=False)
(on_cut / "analysis.json").write_text(json.dumps(on, indent=2, default=str) + "\n")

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
    print("NEW true gaps:", json.dumps(out["new_true_gaps"], indent=2, default=str))
    print("ALL GAPS:", json.dumps(out["gaps"], indent=2, default=str))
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
    if fly == "thinking-on":
        print("TIMEOUTS:", json.dumps(out["timeouts"], indent=2, default=str))
        print("RETRIES:", json.dumps(out["retries"], indent=2, default=str))
    else:
        # print any new retries/timeouts after 35142
        new_retries = [x for x in out["retries"] if x["attempt"] > 35142]
        new_timeouts = [x for x in out["timeouts"] if x["attempt"] > 35142]
        print("NEW RETRIES after 35142:", json.dumps(new_retries, indent=2, default=str))
        print("NEW TIMEOUTS after 35142:", json.dumps(new_timeouts, indent=2, default=str))
