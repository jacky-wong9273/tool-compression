#!/usr/bin/env python3
"""Independent unofficial matched-prefix cut analysis from ledgers.

Counts unique (case_id, arm) slots, not billed requests by category,
and not unique conversation turns as a substitute for slots.
Does not write into a live out. official_settlement stays false.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

HKT = timezone(timedelta(hours=8))
SLOTS_TOTAL = 12952
CNY_PER_USD_CGB_26NOV = Decimal("6.6649")

LOCK_OTHER = {6676, 16173, 18732, 19107, 25000, 25564}
LOCK_SHORT_STALL = {16438}
LOCK_CLEAN_MATCH = {
    4352, 6365, 6389, 6497, 18903, 20326, 20747, 21024,
    21631, 21884, 21953, 21978, 22286, 23875, 24467, 24696,
    25235, 25268,
}
LOCK_OVERRUN = {22284, 22514, 22599, 23906, 24895, 25628, 26058, 26282}
LOCK_STALL = {
    22301, 22529, 23851, 23927, 24422, 24479, 24693, 24908,
    25294, 25481, 25661, 26306,
}
SSLEOF_NOT_TDE = {8715}
KNOWN_TRUE_GAPS = {(7193, 7194), (8670, 8671), (10333, 10334), (15978, 15979)}
KNOWN_CUTOVER_GAPS = {(4134, 4135)}
CAT_PREFIXES = (
    "multi_turn_miss_func",
    "multi_turn_miss_param",
    "multi_turn_long_context",
    "memory_kv_prereq",
    "multi_turn_base",
    "live_parallel_multiple",
    "live_parallel",
    "live_multiple",
    "live_irrelevance",
    "live_relevance",
    "parallel_multiple",
    "multiple",
    "parallel",
)
ARMS = ("U", "S", "X", "SX")


def hkt(dt):
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    return dt.astimezone(HKT).strftime("%Y-%m-%d %H:%M:%S")


def hkt_label(dt):
    return hkt(dt) + " HKT Asia/Hong_Kong"


def parse(s):
    return datetime.fromisoformat(s)


def cat_of(cid: str) -> str:
    for p in CAT_PREFIXES:
        if cid == p or cid.startswith(p + "_"):
            return p
    return cid.split("_")[0] if cid else "unknown"


def case_num(cid: str):
    try:
        return int(cid.rsplit("_", 1)[-1])
    except (ValueError, IndexError):
        return None


def collapse_ranges(nums):
    nums = sorted(nums)
    if not nums:
        return []
    out = []
    start = prev = nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
            continue
        out.append([start, prev] if start != prev else [start])
        start = prev = n
    out.append([start, prev] if start != prev else [start])
    return out


def format_ranges(ranges):
    parts = []
    for r in ranges:
        if len(r) == 1:
            parts.append(str(r[0]))
        else:
            parts.append(f"{r[0]}-{r[1]}")
    return ",".join(parts) if parts else None


def is_peak_hkt(dt) -> bool:
    local = dt.astimezone(HKT)
    if local.weekday() >= 5:  # Sat/Sun
        return False
    t = local.timetz() if False else local.time()
    morning = (t >= datetime.strptime("09:00:00", "%H:%M:%S").time() and
               t < datetime.strptime("12:00:00", "%H:%M:%S").time())
    afternoon = (t >= datetime.strptime("14:00:00", "%H:%M:%S").time() and
                 t < datetime.strptime("18:00:00", "%H:%M:%S").time())
    return morning or afternoon


def classify_20s_tde(error, elapsed, wall, deadline, attempt):
    if attempt in LOCK_OTHER:
        return "other"
    if attempt in LOCK_SHORT_STALL or attempt in LOCK_STALL:
        return "stall" if attempt not in LOCK_SHORT_STALL else "short_stall"
    if attempt in LOCK_CLEAN_MATCH:
        return "clean_match"
    if attempt in LOCK_OVERRUN:
        return "overrun"
    if error == "SSLEOFError":
        return "ssleof"
    if error != "TotalDeadlineExceeded":
        return "other_error"
    el = elapsed if elapsed is not None else 0
    dl = deadline if deadline is not None else 20.0
    if abs(wall - dl) <= 0.15 and abs(el - dl) <= 0.15:
        return "clean_match"
    if wall >= el * 3 and (wall - el) >= 30:
        return "stall"
    if abs(wall - el) <= 1.0 and wall > dl + 1:
        return "overrun"
    return "other"


def heuristic_raw(error, elapsed, wall, deadline):
    el = elapsed if elapsed is not None else 0
    dl = deadline if deadline is not None else 20.0
    if error == "SSLEOFError":
        return "ssleof"
    if error != "TotalDeadlineExceeded":
        return "other_error"
    if abs(wall - dl) <= 0.15 and abs(el - dl) <= 0.15:
        return "clean_match"
    if wall >= el * 3 and (wall - el) >= 30:
        return "stall"
    if abs(wall - el) <= 1.0 and wall > dl + 1:
        return "overrun"
    return "other"


def load_jsonl(path: Path):
    rows = []
    if not path.exists():
        return rows
    with path.open() as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def arm_case_progress(finished_by_cat, category):
    by_case = defaultdict(set)
    for cid, arm in finished_by_cat.get(category, []):
        n = case_num(cid)
        if n is not None:
            by_case[n].add(arm)
    arm_counts = Counter()
    for cid, arm in finished_by_cat.get(category, []):
        arm_counts[arm] += 1
    complete, partial, missing_in_span = [], [], []
    if by_case:
        maxc = max(by_case)
        for i in range(0, maxc + 1):
            arms = by_case.get(i, set())
            if arms == set(ARMS):
                complete.append(i)
            elif arms:
                partial.append({"case": i, "arms": [a for a in ARMS if a in arms]})
            else:
                missing_in_span.append(i)
    return {
        "unique": len(finished_by_cat.get(category, [])),
        "arm_counts": {a: arm_counts.get(a, 0) for a in ARMS if arm_counts.get(a)},
        "complete_n": len(complete),
        "complete_ranges": format_ranges(collapse_ranges(complete)),
        "partial": partial,
        "missing_cases_inside_span": missing_in_span,
        "max_case_seen": max(by_case) if by_case else None,
        "cases_touched": len(by_case),
    }


def analyze(cut: Path, prev: dict, fly: str, use_all_bills: bool = False, force_include_last=None):
    run = json.loads((cut / "run.json").read_text())
    spend = json.loads((cut / "spend.json").read_text())
    assert run["requests_billed"] == spend["requests_billed"]
    assert Decimal(str(run["running_usd"])) == Decimal(str(spend["running_usd"]))
    assert run.get("official_settlement") is False
    target_n = int(spend["requests_billed"])
    target_usd = Decimal(str(spend["running_usd"]))
    ceiling = Decimal(str(run.get("ceiling_usd") or spend.get("ceiling_usd")))

    all_bills = load_jsonl(cut / "bills.jsonl")
    spend_prefix_n = target_n
    spend_prefix_usd = target_usd
    if use_all_bills and len(all_bills) > target_n:
        extra = all_bills[target_n:]
        assert all(b.get("billed", True) for b in extra)
        ledger_usd = sum(Decimal(str(b["usd"])) for b in all_bills)
        assert Decimal(str(all_bills[-1]["running_usd"])) == ledger_usd, (
            all_bills[-1]["running_usd"], str(ledger_usd)
        )
        target_n = len(all_bills)
        target_usd = ledger_usd
    bills = all_bills[:target_n]
    rest_bills = all_bills[target_n:]
    assert len(bills) == target_n, (len(bills), target_n, len(all_bills))
    last_bill = bills[-1]
    assert Decimal(str(last_bill["running_usd"])) == target_usd, (
        last_bill["running_usd"], str(target_usd)
    )
    cut_attempt = last_bill["attempt"]
    cut_at = parse(last_bill["completed_at"])

    tok = Counter()
    usd_sum = Decimal("0")
    band_usd = defaultdict(lambda: Decimal("0"))
    band_n = Counter()
    recomputed_peak_usd = Decimal("0")
    recomputed_off_usd = Decimal("0")
    band_mismatch = 0
    not_billed = 0
    for b in bills:
        if not b.get("billed", True):
            not_billed += 1
        usd = Decimal(str(b["usd"]))
        usd_sum += usd
        band = b.get("band") or "unknown"
        band_usd[band] += usd
        band_n[band] += 1
        sent_at = parse(b["sent_at"])
        expected = "peak" if is_peak_hkt(sent_at) else "off_peak"
        if expected == "peak":
            recomputed_peak_usd += usd
        else:
            recomputed_off_usd += usd
        if band != expected and b.get("band_at_send", band) != expected:
            band_mismatch += 1
        for k in (
            "prompt_tokens",
            "prompt_cache_hit_tokens",
            "prompt_cache_miss_tokens",
            "output_tokens",
            "reasoning_tokens",
        ):
            v = b.get(k)
            tok[k] += int(v or 0)
    tok["total_tokens"] = tok["prompt_tokens"] + tok["output_tokens"]
    assert usd_sum == target_usd, (usd_sum, target_usd)
    rt = run["tokens"]
    token_match = (
        int(rt["prompt_tokens"]) == tok["prompt_tokens"]
        and int(rt["prompt_cache_hit_tokens"]) == tok["prompt_cache_hit_tokens"]
        and int(rt["prompt_cache_miss_tokens"]) == tok["prompt_cache_miss_tokens"]
        and int(rt["output_tokens"]) == tok["output_tokens"]
        and int(rt.get("reasoning_tokens") or 0) == tok["reasoning_tokens"]
        and int(rt["total_tokens"]) == tok["total_tokens"]
    )
    assert tok["total_tokens"] == tok["prompt_tokens"] + tok["output_tokens"]
    # reasoning counted inside output, not twice
    assert tok["reasoning_tokens"] <= tok["output_tokens"]

    all_attempts = load_jsonl(cut / "attempts.jsonl")
    by_att = defaultdict(dict)
    sent_order = []
    later_sent = []
    later_events = []
    for o in all_attempts:
        ev = o["event"]
        att = o["attempt"]
        if att > cut_attempt:
            later_events.append(o)
            if ev == "sent":
                later_sent.append(o)
            continue
        by_att[att][ev] = o
        if ev == "sent":
            sent_order.append(o)

    skipped_slots = set()
    skipped_records = []
    for o in load_jsonl(cut / "failures.jsonl"):
        if o.get("kind") == "skipped":
            skipped_slots.add((o["case_id"], o["arm"]))
            skipped_records.append(o)

    finished_keys = []
    skipped_keys = []
    current = None
    current_meta = None
    for sent in sent_order:
        key = (sent["case_id"], sent["arm"])
        if current is None:
            current = key
            current_meta = sent
            continue
        if key != current:
            if current in skipped_slots:
                skipped_keys.append((current, current_meta))
            else:
                finished_keys.append((current, current_meta))
            current = key
            current_meta = sent
    inflight_slot = current
    inflight_sent = current_meta
    if inflight_slot in skipped_slots:
        skipped_keys.append((inflight_slot, inflight_sent))
        inflight_slot = None
        inflight_sent = None

    last_key = (last_bill["case_id"], last_bill["arm"])
    next_after = later_sent[0] if later_sent else None
    include_last = False
    include_reason = None
    if force_include_last is True:
        include_last = True
        include_reason = "force_include_last_completed_slot_unflushed"
    elif force_include_last is False:
        include_last = False
        include_reason = "force_exclude_last_inflight_unflushed"
    elif inflight_slot == last_key:
        if next_after is not None:
            next_key = (next_after["case_id"], next_after["arm"])
            if next_key != last_key:
                include_last = True
                include_reason = "next_slot_already_sent_after_cut"
            else:
                include_reason = "next_is_same_slot_still_inflight"
        elif int(run["slots_finished"]) == len(finished_keys) + 1:
            include_last = True
            include_reason = "run_slots_finished_is_unique_plus_one_no_next_yet"
        else:
            include_reason = "no_next_and_run_does_not_indicate_finish"
    if include_last:
        finished_keys.append((inflight_slot, inflight_sent))
        inflight_slot = None
        inflight_sent = None

    unique_finished = len(set(k for k, _ in finished_keys))
    assert unique_finished == len(finished_keys)

    slot_cat = Counter()
    slot_arm = Counter()
    slot_cat_arm = defaultdict(Counter)
    finished_by_cat = defaultdict(list)
    for (cid, arm), meta in finished_keys:
        cat = cat_of(cid)
        slot_cat[cat] += 1
        slot_arm[arm] += 1
        slot_cat_arm[cat][arm] += 1
        finished_by_cat[cat].append((cid, arm))

    single_turn_unique = sum(v for c, v in slot_cat.items() if not str(c).startswith("multi_turn"))

    # Failures / 401 / TDE from prefix attempts
    fail_items = []
    http_401 = []
    for att, recs in by_att.items():
        failed = recs.get("failed")
        sent = recs.get("sent")
        if not failed or not sent:
            continue
        wall = (parse(failed["at"]) - parse(sent["sent_at"])).total_seconds()
        retry_att = att + 1 if failed.get("retried") else None
        retry_sent = by_att.get(retry_att, {}).get("sent") if retry_att else None
        if retry_att and not retry_sent:
            for o in later_sent:
                if o["attempt"] == retry_att:
                    retry_sent = o
                    break
        retry_billed = None
        retry_wall = None
        retry_event = None
        if retry_sent:
            term = by_att.get(retry_att, {}).get("completed") or by_att.get(retry_att, {}).get("failed")
            if not term:
                recs_later = defaultdict(dict)
                for o in all_attempts:
                    if o["attempt"] == retry_att:
                        recs_later[o["event"]] = o
                term = recs_later.get("completed") or recs_later.get("failed")
            if term:
                retry_event = term["event"]
                ts = term.get("at") or term.get("completed_at")
                retry_wall = (parse(ts) - parse(retry_sent["sent_at"])).total_seconds()
                if term["event"] == "completed":
                    retry_billed = term.get("billed", True)
                else:
                    retry_billed = bool(term.get("billed"))
        dl = failed.get("deadline_seconds") or sent.get("deadline_seconds")
        err = failed.get("error")
        item = {
            "attempt": att,
            "error": err,
            "http_status": failed.get("http_status"),
            "elapsed": failed.get("elapsed_seconds"),
            "wall": round(wall, 3),
            "case_id": sent.get("case_id"),
            "arm": sent.get("arm"),
            "from": hkt(sent["sent_at"]),
            "to": hkt(failed["at"]),
            "deadline": dl,
            "try": sent.get("try"),
            "turn": sent.get("turn"),
            "step": sent.get("step"),
            "session": sent.get("session"),
            "retried": bool(failed.get("retried")),
            "may_be_billed": bool(failed.get("may_be_billed")),
            "retry": retry_att if failed.get("retried") else None,
            "retry_wall": round(retry_wall, 3) if retry_wall is not None else None,
            "retry_billed": retry_billed,
            "retry_event": retry_event,
            "retry_try": retry_sent.get("try") if retry_sent else None,
            "retry_deadline": retry_sent.get("deadline_seconds") if retry_sent else None,
            "kind": classify_20s_tde(err, failed.get("elapsed_seconds"), wall, dl, att),
            "heuristic_raw": heuristic_raw(err, failed.get("elapsed_seconds"), wall, dl),
        }
        fail_items.append(item)
        if failed.get("http_status") == 401 or "401" in str(err or ""):
            http_401.append(item)
    fail_items.sort(key=lambda x: x["attempt"])

    first_try_20_tde = [
        x for x in fail_items
        if x["error"] == "TotalDeadlineExceeded"
        and x["try"] == 1
        and (x["deadline"] == 20 or x["deadline"] == 20.0)
        and x["attempt"] not in SSLEOF_NOT_TDE
    ]
    ssleof = [x for x in fail_items if x["error"] == "SSLEOFError" or x["attempt"] in SSLEOF_NOT_TDE]
    kinds = Counter(x["kind"] for x in first_try_20_tde)
    raw_kinds = Counter(x["heuristic_raw"] for x in first_try_20_tde)
    known_fte = LOCK_OTHER | LOCK_SHORT_STALL | LOCK_CLEAN_MATCH | LOCK_OVERRUN | LOCK_STALL
    new_fte = [x for x in first_try_20_tde if x["attempt"] not in known_fte and x["attempt"] > prev.get("last_attempt", 0)]
    # also any first-try 20s TDE after previous cut even if somehow locked
    new_fte_after_prev = [
        x for x in first_try_20_tde
        if x["attempt"] > prev["last_attempt"] or parse(x["to"].replace(" ", "T") + "+08:00") > prev["cut_at"]
    ]

    timeouts = [
        x for x in fail_items
        if x["error"] == "TotalDeadlineExceeded"
    ]
    retries = [x for x in fail_items if x["retried"]]

    # Gaps: >= 120s between previous terminal event and next sent
    gaps = []
    prev_sent = None
    for sent in sent_order:
        if prev_sent is not None:
            recs = by_att[prev_sent["attempt"]]
            term = recs.get("completed") or recs.get("failed")
            if term and "at" in term:
                gap = (parse(sent["sent_at"]) - parse(term["at"])).total_seconds()
                if gap >= 120:
                    pair = (prev_sent["attempt"], sent["attempt"])
                    kind = "true_gap"
                    if pair in KNOWN_TRUE_GAPS:
                        kind = "known_true_gap"
                    elif pair in KNOWN_CUTOVER_GAPS:
                        kind = "session_cutover"
                    elif prev_sent.get("session") != sent.get("session"):
                        kind = "session_cutover_or_resume"
                    gaps.append({
                        "after_attempt": prev_sent["attempt"],
                        "after_event": term["event"],
                        "after_at": hkt(term["at"]),
                        "next_attempt": sent["attempt"],
                        "next_sent_at": hkt(sent["sent_at"]),
                        "gap_seconds": round(gap, 3),
                        "after_case": prev_sent.get("case_id"),
                        "after_arm": prev_sent.get("arm"),
                        "next_case": sent.get("case_id"),
                        "next_arm": sent.get("arm"),
                        "after_session": prev_sent.get("session"),
                        "next_session": sent.get("session"),
                        "kind": kind,
                    })
        prev_sent = sent
    new_true_gaps = [g for g in gaps if g["kind"] == "true_gap"]

    open_atts = [
        att for att, recs in by_att.items()
        if "sent" in recs and "completed" not in recs and "failed" not in recs
    ]

    last_fin = finished_keys[-1] if finished_keys else None
    last_finished = None
    if last_fin:
        cid, arm = last_fin[0]
        # last billed attempt for that slot in prefix
        last_att = None
        last_completed = None
        for b in reversed(bills):
            if b["case_id"] == cid and b["arm"] == arm:
                last_att = b["attempt"]
                last_completed = b["completed_at"]
                break
        last_finished = {
            "case_id": cid,
            "arm": arm,
            "attempt": last_att,
            "completed_at": last_completed,
            "completed_at_hkt": hkt_label(parse(last_completed)) if last_completed else None,
        }

    inflight = None
    if inflight_slot:
        inflight = {
            "case_id": inflight_slot[0],
            "arm": inflight_slot[1],
            "from_attempt": inflight_sent.get("attempt") if inflight_sent else None,
            "turn": inflight_sent.get("turn") if inflight_sent else None,
            "step": inflight_sent.get("step") if inflight_sent else None,
            "session": inflight_sent.get("session") if inflight_sent else None,
        }
    next_info = None
    if next_after:
        next_info = {
            "attempt": next_after["attempt"],
            "case_id": next_after.get("case_id"),
            "arm": next_after.get("arm"),
            "turn": next_after.get("turn"),
            "step": next_after.get("step"),
            "try": next_after.get("try"),
            "session": next_after.get("session"),
            "deadline_seconds": next_after.get("deadline_seconds"),
            "sent_at_hkt": hkt_label(parse(next_after["sent_at"])),
        }

    off = band_usd["off_peak"]
    peak = band_usd["peak"]
    miss_func = arm_case_progress(finished_by_cat, "multi_turn_miss_func")
    miss_param = arm_case_progress(finished_by_cat, "multi_turn_miss_param")
    base = arm_case_progress(finished_by_cat, "multi_turn_base")
    long_ctx = arm_case_progress(finished_by_cat, "multi_turn_long_context")

    new_401s = [x for x in http_401 if x["attempt"] not in set(prev.get("known_401_attempts") or [])]
    new_skips = []
    for rec in skipped_records:
        key = (rec["case_id"], rec["arm"])
        if key not in set(tuple(x) for x in prev.get("known_skips") or []):
            # compare against known skip list of [case_id, arm]
            new_skips.append({"case_id": rec["case_id"], "arm": rec["arm"], "recorded_at": rec.get("recorded_at")})
    # fix new_skips properly
    known_skip_set = {tuple(x) for x in prev.get("known_skips") or []}
    new_skips = [
        {"case_id": rec["case_id"], "arm": rec["arm"], "recorded_at": rec.get("recorded_at"),
         "attempts": rec.get("attempts"), "billed_steps_before_skip": rec.get("billed_steps_before_skip")}
        for rec in skipped_records
        if (rec["case_id"], rec["arm"]) not in known_skip_set
    ]

    out = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "fly": fly,
        "cut_hkt": hkt_label(cut_at),
        "copied_at_hkt": (cut / "copied_at.txt").read_text().strip() if (cut / "copied_at.txt").exists() else None,
        "cut_dir": str(cut),
        "run_status": run.get("status"),
        "complete": run.get("complete"),
        "reason": run.get("reason"),
        "session": run.get("session"),
        "sessions": run.get("sessions"),
        "retry_policy": run["retry_policy"]["name"] if isinstance(run.get("retry_policy"), dict) else run.get("retry_policy"),
        "retries_run": run.get("retries"),
        "ceiling_usd": str(ceiling),
        "cny_per_usd_locked_26nov_cgb_middle": str(CNY_PER_USD_CGB_26NOV),
        "slots_total": int(run.get("slots_total") or SLOTS_TOTAL),
        "slots_finished_run": run.get("slots_finished"),
        "slots_sent_run": run.get("slots_sent"),
        "slots_skipped_run": run.get("slots_skipped"),
        "unique_finished": unique_finished,
        "unique_finished_matches_run": unique_finished == run.get("slots_finished"),
        "include_last": include_last,
        "include_reason": include_reason,
        "inflight_slot": inflight,
        "open_attempts_in_prefix": open_atts,
        "requests_billed": target_n,
        "not_billed_in_prefix": not_billed,
        "skipped_unique": [{"case_id": c, "arm": a} for (c, a), _ in skipped_keys],
        "skipped_records_n": len(skipped_records),
        "running_usd": str(target_usd),
        "remaining_usd": str(ceiling - target_usd),
        "token_match": token_match,
        "tokens": {
            "prompt_tokens": tok["prompt_tokens"],
            "prompt_cache_hit_tokens": tok["prompt_cache_hit_tokens"],
            "prompt_cache_miss_tokens": tok["prompt_cache_miss_tokens"],
            "output_tokens": tok["output_tokens"],
            "reasoning_tokens": tok["reasoning_tokens"],
            "total_tokens": tok["total_tokens"],
            "rule": "total = prompt + output; reasoning counted inside output, not twice",
        },
        "band_n": dict(band_n),
        "band_usd": {k: str(v) for k, v in band_usd.items()},
        "band_recomputed_from_send_hkt": {
            "off_peak": str(recomputed_off_usd),
            "peak": str(recomputed_peak_usd),
            "mismatch_vs_bill_band_or_band_at_send": band_mismatch,
        },
        "slot_cat": dict(slot_cat),
        "slot_arm": dict(slot_arm),
        "slot_cat_arm": {c: dict(a) for c, a in slot_cat_arm.items()},
        "single_turn_unique": single_turn_unique,
        "multi_turn_base": base,
        "multi_turn_miss_func": miss_func,
        "multi_turn_miss_param": miss_param,
        "multi_turn_long_context": long_ctx,
        "last_finished": last_finished,
        "cut_bill": {
            "attempt": last_bill["attempt"],
            "case_id": last_bill["case_id"],
            "arm": last_bill["arm"],
            "turn": last_bill["turn"],
            "step": last_bill["step"],
            "band": last_bill.get("band"),
            "session": last_bill.get("session"),
            "completed_at_hkt": hkt_label(cut_at),
            "usd": last_bill.get("usd"),
            "running_usd": last_bill.get("running_usd"),
        },
        "next_after_cut": next_info,
        "later_sent_n": len(later_sent),
        "spend_prefix_n": spend_prefix_n,
        "spend_prefix_usd": str(spend_prefix_usd),
        "used_all_bills_after_unflushed_tail": bool(use_all_bills and target_n != spend_prefix_n),
        "unflushed_bills_n": target_n - spend_prefix_n if use_all_bills else len(rest_bills),
        "rest_bills_after_prefix": len(rest_bills),
        "rest_bills_tail": [
            {
                "attempt": b["attempt"],
                "case_id": b["case_id"],
                "arm": b["arm"],
                "completed_at_hkt": hkt(parse(b["completed_at"])),
                "usd": b["usd"],
                "running_usd": b["running_usd"],
            }
            for b in rest_bills[-3:]
        ],
        "http_401": http_401,
        "new_401s": new_401s,
        "fails_total": len(fail_items),
        "fail_errors": dict(Counter(x["error"] for x in fail_items)),
        "timeouts": timeouts,
        "retries": retries,
        "first_try_20s_tde_n": len(first_try_20_tde),
        "first_try_20s_tde_kinds": dict(kinds),
        "first_try_20s_tde_raw_kinds": dict(raw_kinds),
        "first_try_20s_tde_attempts": [x["attempt"] for x in first_try_20_tde],
        "ssleof_attempts": [x["attempt"] for x in ssleof],
        "new_first_try_20s_tde": new_fte_after_prev,
        "new_first_try_20s_tde_not_in_locked_lists": new_fte,
        "new_skips": new_skips,
        "gaps": gaps,
        "new_true_gaps": new_true_gaps,
        "unbilled_run_count": len(run.get("unbilled_attempts") or []),
        "uncertain_run_count": len(run.get("uncertain_attempts") or []),
        "compared_to": prev["label"],
        "delta": {
            "slots": unique_finished - prev["slots"],
            "billed": target_n - prev["billed"],
            "skipped": len(skipped_slots) - prev["skipped"],
            "usd": str(target_usd - prev["usd"]),
            "offpeak_usd": str(off - prev["offpeak"]),
            "peak_usd": str(peak - prev["peak"]),
            "peak_bills": band_n["peak"] - prev["peak_bills"],
            "offpeak_bills": band_n["off_peak"] - prev["offpeak_bills"],
            "tokens_total": tok["total_tokens"] - prev["tokens_total"],
            "prompt": tok["prompt_tokens"] - prev["prompt"],
            "hit": tok["prompt_cache_hit_tokens"] - prev["hit"],
            "miss": tok["prompt_cache_miss_tokens"] - prev["miss"],
            "output": tok["output_tokens"] - prev["output"],
            "reasoning": tok["reasoning_tokens"] - prev["reasoning"],
        },
    }
    return out


def main():
    prev_off = {
        "label": "17:09:43 HKT Asia/Hong_Kong 1 Dec stop cut",
        "slots": 9145,
        "billed": 27673,
        "skipped": 1,
        "usd": Decimal("3.816922665"),
        "offpeak": Decimal("2.080721367"),
        "peak": Decimal("1.736201298"),
        "peak_bills": 7653,
        "offpeak_bills": 20020,
        "tokens_total": 93800942,
        "prompt": 91067105,
        "hit": 84024122,
        "miss": 7042983,
        "output": 2733837,
        "reasoning": 0,
        "last_attempt": 27865,
        "cut_at": parse("2026-12-01T09:09:43.506476+00:00"),
        "known_401_attempts": [4134, 27866, 27867],
        "known_skips": [("multi_turn_miss_func_178", "SX")],
    }
    prev_on = {
        "label": "15:56:42 HKT Asia/Hong_Kong 1 Dec",
        "slots": 9838,
        "billed": 40141,
        "skipped": 0,
        "usd": Decimal("8.544666279"),
        "offpeak": Decimal("5.538882699"),
        "peak": Decimal("3.005783580"),
        "peak_bills": 8299,
        "offpeak_bills": 40141 - 8299,
        "tokens_total": 185098679,
        "prompt": 176963360,
        "hit": 165877013,
        "miss": 11086347,
        "output": 8135319,
        "reasoning": 4075326,
        "last_attempt": 40146,
        "cut_at": parse("2026-12-01T07:56:42+00:00"),  # 15:56:42 HKT; exact us not required for TDE filter
        "known_401_attempts": [],
        "known_skips": [],
    }

    pairs = [
        (
            Path("/home/box/cos/full-fly-4h-status/fly-cuts/live-53204afc-it191-2-cut-2026-12-01-1919"),
            Path("/tmp/live-53204afc-it191-2-cut-2026-12-01-1919"),
            prev_off,
            "thinking-off",
        ),
        (
            Path("/home/box/cos/full-fly-4h-status/fly-cuts/thinking-on-20261130-cut-2026-12-01-1919"),
            Path("/tmp/thinking-on-20261130-cut-2026-12-01-1919"),
            prev_on,
            "thinking-on",
        ),
    ]
    results = {}
    for dest, tmp, prev, fly in pairs:
        out = analyze(dest, prev, fly)
        text = json.dumps(out, indent=2, default=str) + "\n"
        (dest / "analysis.json").write_text(text)
        (tmp / "analysis.json").write_text(text)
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
        print("NEW SKIPS:", json.dumps(out["new_skips"], indent=2, default=str))
        if fly == "thinking-on":
            print("TIMEOUTS:", json.dumps(out["timeouts"], indent=2, default=str))
            print("RETRIES:", json.dumps(out["retries"], indent=2, default=str))


if __name__ == "__main__":
    main()
