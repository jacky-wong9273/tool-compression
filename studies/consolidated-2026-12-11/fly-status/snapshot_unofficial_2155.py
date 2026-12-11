#!/usr/bin/env python3
"""Independent unofficial live snapshot for both IT-191 tool-compression flies.

Read-only vs live outs. Copies ledger files only (not dest sidecars) into a
cuts folder, then analyses the copies. Does not start, stop, resume,
continue-from, or merge. Does not change src/, launchers, or live outs.
official_settlement stays false. Not official, not READY.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

HKT = timezone(timedelta(hours=8))
SLOTS_TOTAL = 12952
CNY_PER_USD = Decimal("6.6649")

PYTHON = Path(r"C:\Users\jackywong\Projects\tool-compression\.venv\Scripts\python.exe")
OFF_OUT = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2")
ON_OUT = Path(r"C:\Users\jackywong\Projects\tool-compression\runs\thinking-on-20261130")
RUNS = Path(r"C:\Users\jackywong\Projects\tool-compression-runs")
DEST_ROOT = RUNS / "cuts"

EXPECTED_OFF_SHA = "eaebb38ac8532d6594a2b0b15cc713a8b39e6a9b643582e1a379195243cd243d"
EXPECTED_ON_SHA = "23ca5e1a34c372671e76c97aeb64c47c2cdc72128aa7eddc81fbc46d8b7a8801"

OFF_PIDS = {
    "launcher": 27472,
    "mid": 17620,
    "wrapper": 23220,
    "worker": 49140,
}
ON_PIDS = {
    "launcher": 29708,
    "mid": 29356,
    "wrapper": 50484,
    "worker": 29176,
}

OFF_LOGS = {
    "stdout": RUNS / "thinking-off-session-9.stdout.log",
    "stderr": RUNS / "thinking-off-session-9.stderr.log",
    "pidfile": RUNS / "thinking-off-session-9.pid",
}
ON_LOGS = {
    "stdout": RUNS / "thinking-on-session-3.stdout.log",
    "stderr": RUNS / "thinking-on-session-3.stderr.log",
    "pidfile": RUNS / "thinking-on-session-3.pid",
}

COPY_NAMES = (
    "spend.json",
    "run.json",
    "bills.jsonl",
    "attempts.jsonl",
    "failures.jsonl",
    "resume.jsonl",
    "continue-from.json",
)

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
KNOWN_OFF_401 = {4134, 27866, 27867}
KNOWN_ON_RETRIES = {34072, 36270, 36273, 36278, 37304}
PREV_OFF_20S = {41676, 42339}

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
SECRET_RE = re.compile(r"(?i)(sk-[A-Za-z0-9_\-]+|api[_-]?key\s*[:=]\s*\S+|bearer\s+\S+|deepseek_api_key=\S+)")
LOG_KEYWORDS = [
    "PermissionError",
    "WinError 5",
    "WinError",
    "Errno 9",
    "Bad file descriptor",
    "os.replace retry",
    "replace retry",
    "Traceback",
    "writer_crash",
    "401",
    "KeyboardInterrupt",
    "SystemExit",
    "Access is denied",
    "crashed",
    "FATAL",
    "wrapper",
]

PREV_OFF = {
    "label": "20:03 HKT Asia/Hong_Kong 2 Dec delivered cut",
    "slots": 10446,
    "billed": 42349,
    "skipped": 1,
    "usd": Decimal("6.256273146"),
    "offpeak": Decimal("4.520071848"),
    "peak": Decimal("1.736201298"),
    "peak_bills": 7653,
    "offpeak_bills": 34696,
    "prompt": 194140736,
    "hit": 179141349,
    "miss": 14999387,
    "output": 4334734,
    "reasoning": 0,
    "tokens_total": 198475470,
    "last_attempt": 42547,
    "cut_at": datetime.fromisoformat("2026-12-02T20:03:52+08:00"),
    "tde_n": 185,
    "tde_kinds": {"stall": 104, "overrun": 46, "clean_match": 22, "other": 12, "short_stall": 1},
}
PREV_ON = {
    "label": "20:03 HKT Asia/Hong_Kong 2 Dec delivered cut",
    "slots": 10685,
    "billed": 51051,
    "skipped": 0,
    "usd": Decimal("13.316655243"),
    "offpeak": Decimal("8.845807977"),
    "peak": Decimal("4.470847266"),
    "peak_bills": 12442,
    "offpeak_bills": 38609,
    "prompt": 318551629,
    "hit": 295523820,
    "miss": 23027809,
    "output": 11234148,
    "reasoning": 5638447,
    "tokens_total": 329785777,
    "last_attempt": 51056,
    "cut_at": datetime.fromisoformat("2026-12-02T20:01:52+08:00"),
}


def now_hkt() -> datetime:
    return datetime.now(HKT)


def hkt_label(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(HKT).strftime("%Y-%m-%d %H:%M:%S HKT Asia/Hong_Kong")


def parse_dt(value) -> datetime:
    dt = datetime.fromisoformat(str(value))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def money(value: Decimal) -> str:
    text = format(value, "f")
    if "." in text:
        whole, frac = text.split(".", 1)
        frac = frac.rstrip("0")
        if len(frac) < 9:
            frac = frac.ljust(9, "0")
        text = whole + "." + frac
    return text


def redact(text: str) -> str:
    return SECRET_RE.sub("[REDACTED]", text)


def file_stat(path: Path) -> dict | None:
    if not path.exists():
        return None
    st = path.stat()
    return {
        "path": str(path),
        "size": st.st_size,
        "mtime_hkt": hkt_label(datetime.fromtimestamp(st.st_mtime, tz=HKT)),
    }


def load_jsonl(path: Path) -> tuple[list[dict], int]:
    rows: list[dict] = []
    torn = 0
    if not path.exists():
        return rows, torn
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            raw = line.strip()
            if not raw:
                continue
            try:
                rows.append(json.loads(raw))
            except json.JSONDecodeError:
                torn += 1
    return rows, torn


def is_peak_hkt(dt: datetime) -> bool:
    local = dt.astimezone(HKT)
    if local.weekday() >= 5:
        return False
    t = local.time()
    morning = t >= datetime.strptime("09:00:00", "%H:%M:%S").time() and t < datetime.strptime("12:00:00", "%H:%M:%S").time()
    afternoon = t >= datetime.strptime("14:00:00", "%H:%M:%S").time() and t < datetime.strptime("18:00:00", "%H:%M:%S").time()
    return morning or afternoon


def cat_of(cid: str) -> str:
    for p in CAT_PREFIXES:
        if cid == p or cid.startswith(p + "_"):
            return p
    return cid.split("_")[0] if cid else "unknown"


def case_num(cid: str):
    m = re.search(r"_(\d+)$", cid)
    if m:
        return int(m.group(1))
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


def classify_20s_tde(error, elapsed, wall, deadline, attempt):
    if attempt in LOCK_OTHER:
        return "other"
    if attempt in LOCK_SHORT_STALL:
        return "short_stall"
    if attempt in LOCK_STALL:
        return "stall"
    if attempt in LOCK_CLEAN_MATCH:
        return "clean_match"
    if attempt in LOCK_OVERRUN:
        return "overrun"
    return heuristic_raw(error, elapsed, wall, deadline)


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
                partial.append({"case": i, "arms": [a for a in ARMS if a in arms], "case_ids": sorted({c for c, ar in finished_by_cat.get(category, []) if case_num(c) == i})})
            else:
                missing_in_span.append(i)
    return {
        "unique": len(finished_by_cat.get(category, [])),
        "arm_counts": {a: arm_counts.get(a, 0) for a in ARMS},
        "complete_n": len(complete),
        "complete_ranges": format_ranges(collapse_ranges(complete)),
        "partial": partial,
        "missing_cases_inside_span": missing_in_span,
        "max_case_seen": max(by_case) if by_case else None,
        "cases_touched": len(by_case),
    }


def memory_prereq_progress(finished_pairs):
    by_case = defaultdict(set)
    for cid, arm in finished_pairs:
        by_case[cid].add(arm)
    arm_counts = Counter(arm for _, arm in finished_pairs)
    complete = []
    partial = []
    for cid in sorted(by_case):
        arms = by_case[cid]
        if arms == set(ARMS):
            complete.append(cid)
        else:
            partial.append({"case_id": cid, "arms": [a for a in ARMS if a in arms]})
    return {
        "unique": len(finished_pairs),
        "arm_counts": {a: arm_counts.get(a, 0) for a in ARMS},
        "complete_n": len(complete),
        "complete_case_ids": complete,
        "partial": partial,
    }


def _ps_json(command: str) -> dict:
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        capture_output=True,
        text=True,
        timeout=60,
    )
    out = {
        "returncode": proc.returncode,
        "stderr": redact((proc.stderr or "").strip()[-2000:]),
    }
    raw = (proc.stdout or "").strip()
    if not raw:
        out["data"] = []
        return out
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]
        out["data"] = data
    except json.JSONDecodeError:
        out["data"] = None
        out["stdout_head"] = redact(raw[:2000])
    return out


def wmic_python_processes() -> list[dict]:
    # wmic is absent on this host; use CIM with no PowerShell dollar vars.
    cim = _ps_json(
        "Get-CimInstance Win32_Process -Filter \"Name = 'python.exe' OR Name = 'pythonw.exe'\" | "
        "Select-Object ProcessId,ParentProcessId,Name,ExecutablePath,CommandLine,CreationDate | "
        "ConvertTo-Json -Compress -Depth 4"
    )
    if cim.get("data") is None and cim.get("returncode") not in (0, None):
        return [{
            "error": "cim_failed",
            "returncode": cim.get("returncode"),
            "stderr": cim.get("stderr"),
            "stdout_head": cim.get("stdout_head"),
        }]
    rows = []
    for rec in cim.get("data") or []:
        cmd_text = rec.get("CommandLine") or ""
        if not isinstance(cmd_text, str):
            cmd_text = str(cmd_text or "")
        pid = rec.get("ProcessId")
        ppid = rec.get("ParentProcessId")
        try:
            pid_i = int(pid) if pid not in (None, "") else None
        except (ValueError, TypeError):
            pid_i = None
        try:
            ppid_i = int(ppid) if ppid not in (None, "") else None
        except (ValueError, TypeError):
            ppid_i = None
        rows.append({
            "pid": pid_i,
            "ppid": ppid_i,
            "name": rec.get("Name"),
            "exe": rec.get("ExecutablePath"),
            "creation": str(rec.get("CreationDate")) if rec.get("CreationDate") is not None else None,
            "cmd": redact(cmd_text)[:2000],
            "mentions_off_out": "live-53204afc-it191-2" in cmd_text,
            "mentions_on_out": "thinking-on-20261130" in cmd_text,
            "mentions_off_session9": "start_thinking_off_session9" in cmd_text or "thinking-off-session-9" in cmd_text,
            "mentions_on_session3": "start_thinking_on_session3" in cmd_text or "thinking-on-session-3" in cmd_text,
            "mentions_wrapper": "windows_safe_clean_start" in cmd_text,
            "cmd_present": bool(cmd_text),
        })
    return rows


def classify_process_role(row: dict) -> str:
    cmd = row.get("cmd") or ""
    if row.get("mentions_off_session9") or ("start_thinking_off_session9" in cmd):
        return "off_launcher"
    if row.get("mentions_on_session3") or ("start_thinking_on_session3" in cmd):
        return "on_launcher"
    if row.get("mentions_wrapper") or "windows_safe_clean_start" in cmd:
        if row.get("mentions_off_out"):
            return "off_wrapper"
        if row.get("mentions_on_out"):
            return "on_wrapper"
        return "wrapper"
    if row.get("mentions_off_out"):
        return "off_worker_or_child"
    if row.get("mentions_on_out"):
        return "on_worker_or_child"
    return "other"


def tree_status(expected: dict, procs: list[dict], fly: str) -> dict:
    by_pid = {p["pid"]: p for p in procs if p.get("pid") is not None}
    roles = {}
    for role, pid in expected.items():
        rec = by_pid.get(pid)
        roles[role] = {
            "expected_pid": pid,
            "alive": rec is not None,
            "ppid": rec.get("ppid") if rec else None,
            "classified": classify_process_role(rec) if rec else None,
            "mentions_off_out": rec.get("mentions_off_out") if rec else None,
            "mentions_on_out": rec.get("mentions_on_out") if rec else None,
            "mentions_wrapper": rec.get("mentions_wrapper") if rec else None,
            "cmd": rec.get("cmd")[:400] if rec and rec.get("cmd") else None,
        }
    all_alive = all(v["alive"] for v in roles.values())
    return {
        "fly": fly,
        "all_expected_alive": all_alive,
        "roles": roles,
    }


def scan_log(path: Path) -> dict:
    if not path.exists():
        return {"exists": False, "path": str(path)}
    text = redact(path.read_text(encoding="utf-8", errors="replace"))
    lines = text.splitlines()
    counts = Counter()
    hits = {kw: [] for kw in LOG_KEYWORDS}
    for idx, line in enumerate(lines, start=1):
        for kw in LOG_KEYWORDS:
            if kw in line:
                counts[kw] += 1
                if len(hits[kw]) < 8:
                    hits[kw].append({"line": idx, "text": line[:400]})
    tail = [ln[:400] for ln in lines[-12:]]
    return {
        "exists": True,
        "path": str(path),
        "size": path.stat().st_size,
        "mtime_hkt": hkt_label(datetime.fromtimestamp(path.stat().st_mtime, tz=HKT)),
        "lines": len(lines),
        "keyword_counts": dict(counts),
        "keyword_hits": {k: v for k, v in hits.items() if v},
        "tail": tail,
    }


def read_pidfile(path: Path) -> dict:
    if not path.exists():
        return {"exists": False, "path": str(path)}
    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    pid = None
    try:
        pid = int(raw.split()[0])
    except (ValueError, IndexError):
        pass
    return {
        "exists": True,
        "path": str(path),
        "pid": pid,
        "raw": raw[:80],
        "mtime_hkt": hkt_label(datetime.fromtimestamp(path.stat().st_mtime, tz=HKT)),
    }


def copy_out(src: Path, dest: Path, label: str) -> dict:
    dest.mkdir(parents=True, exist_ok=False)
    copied_at = now_hkt()
    files_meta = {}
    copied = []
    missing = []
    for name in COPY_NAMES:
        s = src / name
        if not s.exists():
            missing.append(name)
            files_meta[name] = {"exists": False}
            continue
        d = dest / name
        before = file_stat(s)
        shutil.copy2(s, d)
        after = file_stat(s)
        dst = file_stat(d)
        grew = (
            after is not None
            and before is not None
            and (after["size"] != before["size"] or after["mtime_hkt"] != before["mtime_hkt"])
        )
        files_meta[name] = {
            "exists": True,
            "src_before": before,
            "src_after": after,
            "dst": dst,
            "grew_during_copy": grew,
        }
        copied.append(name)
    done = now_hkt()
    meta = {
        "label": label,
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "src": str(src),
        "dst": str(dest),
        "copied_at_hkt": hkt_label(copied_at),
        "copied_done_hkt": hkt_label(done),
        "copied_files": copied,
        "missing_files": missing,
        "files": files_meta,
    }
    (dest / "copy_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    (dest / "copied_at.txt").write_text(hkt_label(copied_at) + "\n", encoding="utf-8")
    return meta


def analyze(cut: Path, prev: dict, fly: str) -> dict:
    run = json.loads((cut / "run.json").read_text(encoding="utf-8"))
    spend = json.loads((cut / "spend.json").read_text(encoding="utf-8"))
    if run.get("official_settlement") is not False:
        raise AssertionError("official_settlement is not false")
    run_n = int(run["requests_billed"])
    spend_n = int(spend["requests_billed"])
    run_usd = Decimal(str(run["running_usd"]))
    spend_usd = Decimal(str(spend["running_usd"]))
    run_spend_match = (run_n == spend_n) and (run_usd == spend_usd)
    ceiling = Decimal(str(run.get("ceiling_usd") or spend.get("ceiling_usd")))

    all_bills, torn_bills = load_jsonl(cut / "bills.jsonl")
    mismatches = []
    running = Decimal("0")
    billed_rows = []
    for b in all_bills:
        if not b.get("billed", True):
            continue
        usd = Decimal(str(b["usd"]))
        running += usd
        billed_rows.append(b)
        if Decimal(str(b.get("running_usd") or 0)) != running:
            if len(mismatches) < 8:
                mismatches.append({
                    "attempt": b.get("attempt"),
                    "ledger_running": str(b.get("running_usd")),
                    "sum": str(running),
                })

    ledger_n = len(billed_rows)
    ledger_usd = running
    # Matched prefix: first N billed rows whose last running_usd equals spend_usd
    prefix_n = None
    if run_spend_match:
        if ledger_n >= spend_n and spend_n > 0:
            cand = billed_rows[:spend_n]
            if cand and Decimal(str(cand[-1]["running_usd"])) == spend_usd:
                prefix_n = spend_n
    if prefix_n is None:
        # walk for a prefix whose running_usd equals spend_usd and count equals spend_n
        if spend_n <= ledger_n and spend_n > 0:
            cand = billed_rows[:spend_n]
            if cand and Decimal(str(cand[-1]["running_usd"])) == spend_usd:
                prefix_n = spend_n
    lag_n = ledger_n - (prefix_n if prefix_n is not None else 0)
    if prefix_n is None:
        lag_n = ledger_n - spend_n

    # Headline uses full consistent ledger (source of truth), plus report lag.
    bills = billed_rows
    target_n = ledger_n
    target_usd = ledger_usd
    if bills:
        if Decimal(str(bills[-1]["running_usd"])) != ledger_usd and not mismatches:
            # still use last running if sum drifted; record it
            pass

    last_bill = bills[-1] if bills else None
    cut_attempt = last_bill["attempt"] if last_bill else None
    cut_at = parse_dt(last_bill["completed_at"]) if last_bill else None

    tok = Counter()
    usd_sum = Decimal("0")
    band_usd = defaultdict(lambda: Decimal("0"))
    band_n = Counter()
    recomputed_peak_usd = Decimal("0")
    recomputed_off_usd = Decimal("0")
    recomputed_peak_n = 0
    recomputed_off_n = 0
    band_mismatch = 0
    sessions = Counter()
    for b in bills:
        usd = Decimal(str(b["usd"]))
        usd_sum += usd
        band = b.get("band") or "unknown"
        band_usd[band] += usd
        band_n[band] += 1
        sessions[int(b.get("session") or 0)] += 1
        sent_at = parse_dt(b["sent_at"])
        expected = "peak" if is_peak_hkt(sent_at) else "off_peak"
        if expected == "peak":
            recomputed_peak_usd += usd
            recomputed_peak_n += 1
        else:
            recomputed_off_usd += usd
            recomputed_off_n += 1
        band_at = b.get("band_at_send") or band
        if band != expected and band_at != expected:
            band_mismatch += 1
        for k in (
            "prompt_tokens",
            "prompt_cache_hit_tokens",
            "prompt_cache_miss_tokens",
            "output_tokens",
            "reasoning_tokens",
        ):
            tok[k] += int(b.get(k) or 0)
    tok["total_tokens"] = tok["prompt_tokens"] + tok["output_tokens"]

    all_attempts, torn_attempts = load_jsonl(cut / "attempts.jsonl")
    by_att = defaultdict(dict)
    sent_order = []
    later_sent = []
    later_events = []
    for o in all_attempts:
        ev = o["event"]
        att = o["attempt"]
        if cut_attempt is not None and att > cut_attempt:
            later_events.append(o)
            if ev == "sent":
                later_sent.append(o)
            continue
        by_att[att][ev] = o
        if ev == "sent":
            sent_order.append(o)

    skipped_slots = set()
    skipped_records = []
    fail_rows, torn_fail = load_jsonl(cut / "failures.jsonl")
    for o in fail_rows:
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

    last_key = (last_bill["case_id"], last_bill["arm"]) if last_bill else None
    next_after = later_sent[0] if later_sent else None
    include_last = False
    include_reason = None
    if inflight_slot == last_key and last_key is not None:
        if next_after is not None:
            next_key = (next_after["case_id"], next_after["arm"])
            if next_key != last_key:
                include_last = True
                include_reason = "next_slot_already_sent_after_cut"
            else:
                include_reason = "next_is_same_slot_still_inflight"
        elif int(run.get("slots_finished") or -1) == len(finished_keys) + 1 and lag_n <= 0:
            include_last = True
            include_reason = "run_slots_finished_is_unique_plus_one_no_next_yet"
        else:
            include_reason = "no_next_and_run_does_not_indicate_finish"
    if include_last:
        finished_keys.append((inflight_slot, inflight_sent))
        inflight_slot = None
        inflight_sent = None

    unique_finished = len(set(k for k, _ in finished_keys))
    if unique_finished != len(finished_keys):
        raise AssertionError("duplicate finished keys")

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

    single_turn_unique = sum(v for c, v in slot_cat.items() if not str(c).startswith("multi_turn") and c != "memory_kv_prereq")

    fail_items = []
    http_401 = []
    for att, recs in by_att.items():
        failed = recs.get("failed")
        sent = recs.get("sent")
        if not failed or not sent:
            continue
        wall = (parse_dt(failed["at"]) - parse_dt(sent["sent_at"])).total_seconds()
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
                recs_later = {}
                for o in all_attempts:
                    if o["attempt"] == retry_att:
                        recs_later[o["event"]] = o
                term = recs_later.get("completed") or recs_later.get("failed")
            if term:
                retry_event = term["event"]
                ts = term.get("at") or term.get("completed_at")
                retry_wall = (parse_dt(ts) - parse_dt(retry_sent["sent_at"])).total_seconds()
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
            "from": hkt_label(parse_dt(sent["sent_at"])),
            "to": hkt_label(parse_dt(failed["at"])),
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
    new_fte = [
        x for x in first_try_20_tde
        if x["attempt"] > prev["last_attempt"]
    ]
    first_try_180_tde = [
        x for x in fail_items
        if x["error"] == "TotalDeadlineExceeded"
        and x["try"] == 1
        and (x["deadline"] == 180 or x["deadline"] == 180.0)
    ]
    new_180 = [x for x in first_try_180_tde if x["attempt"] > prev["last_attempt"]]
    timeouts = [x for x in fail_items if x["error"] == "TotalDeadlineExceeded"]
    retries = [x for x in fail_items if x["retried"]]
    new_retries = [x for x in retries if x["attempt"] > prev["last_attempt"]]
    new_timeouts = [x for x in timeouts if x["attempt"] > prev["last_attempt"]]

    gaps = []
    prev_sent = None
    for sent in sent_order:
        if prev_sent is not None:
            recs = by_att[prev_sent["attempt"]]
            term = recs.get("completed") or recs.get("failed")
            if term and "at" in term:
                gap = (parse_dt(sent["sent_at"]) - parse_dt(term["at"])).total_seconds()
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
                        "after_at": hkt_label(parse_dt(term["at"])),
                        "next_attempt": sent["attempt"],
                        "next_sent_at": hkt_label(parse_dt(sent["sent_at"])),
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
        last_att = None
        last_completed = None
        last_turn = None
        last_step = None
        for b in reversed(bills):
            if b["case_id"] == cid and b["arm"] == arm:
                last_att = b["attempt"]
                last_completed = b["completed_at"]
                last_turn = b.get("turn")
                last_step = b.get("step")
                break
        last_finished = {
            "case_id": cid,
            "arm": arm,
            "attempt": last_att,
            "turn": last_turn,
            "step": last_step,
            "completed_at_hkt": hkt_label(parse_dt(last_completed)) if last_completed else None,
        }

    inflight = None
    if inflight_slot:
        inflight = {
            "case_id": inflight_slot[0],
            "arm": inflight_slot[1],
            "from_attempt": inflight_sent.get("attempt") if inflight_sent else None,
            "turn": inflight_sent.get("turn") if inflight_sent else None,
            "step": inflight_sent.get("step") if inflight_sent else None,
            "try": inflight_sent.get("try") if inflight_sent else None,
            "deadline_seconds": inflight_sent.get("deadline_seconds") if inflight_sent else None,
            "session": inflight_sent.get("session") if inflight_sent else None,
            "sent_at_hkt": hkt_label(parse_dt(inflight_sent["sent_at"])) if inflight_sent and inflight_sent.get("sent_at") else None,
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
            "sent_at_hkt": hkt_label(parse_dt(next_after["sent_at"])),
        }

    identity = run.get("identity") or {}
    source_sha256 = identity.get("source_sha256")
    expected_sha = EXPECTED_OFF_SHA if fly == "thinking-off" else EXPECTED_ON_SHA

    known_401 = KNOWN_OFF_401 if fly == "thinking-off" else set()
    new_401s = [x for x in http_401 if x["attempt"] not in known_401]
    known_skip_set = {("multi_turn_miss_func_178", "SX")} if fly == "thinking-off" else set()
    new_skips = [
        {
            "case_id": rec["case_id"],
            "arm": rec["arm"],
            "recorded_at": rec.get("recorded_at"),
            "attempts": rec.get("attempts"),
            "billed_steps_before_skip": rec.get("billed_steps_before_skip"),
        }
        for rec in skipped_records
        if (rec["case_id"], rec["arm"]) not in known_skip_set
    ]

    miss_func = arm_case_progress(finished_by_cat, "multi_turn_miss_func")
    miss_param = arm_case_progress(finished_by_cat, "multi_turn_miss_param")
    base = arm_case_progress(finished_by_cat, "multi_turn_base")
    long_ctx = arm_case_progress(finished_by_cat, "multi_turn_long_context")
    memory = memory_prereq_progress(finished_by_cat.get("memory_kv_prereq", []))

    # Also compute unique/spend on the matched spend prefix if ledger is ahead
    matched = None
    if prefix_n is not None and prefix_n != ledger_n:
        matched = {
            "requests_billed": prefix_n,
            "running_usd": money(Decimal(str(billed_rows[prefix_n - 1]["running_usd"]))),
            "last_attempt": billed_rows[prefix_n - 1]["attempt"],
            "last_case": billed_rows[prefix_n - 1]["case_id"],
            "last_arm": billed_rows[prefix_n - 1]["arm"],
            "completed_at_hkt": hkt_label(parse_dt(billed_rows[prefix_n - 1]["completed_at"])),
        }

    delta_usd = target_usd - prev["usd"]
    # spend added after prev cut, by recomputed band from send time
    added_off = Decimal("0")
    added_peak = Decimal("0")
    added_n = 0
    for b in bills:
        if int(b.get("attempt") or 0) <= prev["last_attempt"]:
            continue
        usd = Decimal(str(b["usd"]))
        added_n += 1
        sent_at = parse_dt(b["sent_at"])
        if is_peak_hkt(sent_at):
            added_peak += usd
        else:
            added_off += usd

    finished = unique_finished >= SLOTS_TOTAL
    hit_ceiling = target_usd >= ceiling

    out = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "fly": fly,
        "cut_hkt": hkt_label(cut_at) if cut_at else None,
        "copied_at_hkt": (cut / "copied_at.txt").read_text(encoding="utf-8").strip() if (cut / "copied_at.txt").exists() else None,
        "run_status": run.get("status"),
        "complete": run.get("complete"),
        "reason": run.get("reason"),
        "session": run.get("session"),
        "retry_policy": run["retry_policy"]["name"] if isinstance(run.get("retry_policy"), dict) else run.get("retry_policy"),
        "retries_run": run.get("retries"),
        "ceiling_usd": money(ceiling),
        "source_sha256": source_sha256,
        "source_sha256_matches_expected": source_sha256 == expected_sha,
        "expected_source_sha256": expected_sha,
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
        "skipped_unique": [{"case_id": c, "arm": a} for (c, a), _ in skipped_keys],
        "skipped_records_n": len(skipped_records),
        "running_usd": money(target_usd),
        "remaining_usd": money(ceiling - target_usd),
        "finished_all_slots": finished,
        "hit_ceiling": hit_ceiling,
        "tokens": {
            "prompt_tokens": tok["prompt_tokens"],
            "prompt_cache_hit_tokens": tok["prompt_cache_hit_tokens"],
            "prompt_cache_miss_tokens": tok["prompt_cache_miss_tokens"],
            "output_tokens": tok["output_tokens"],
            "reasoning_tokens": tok["reasoning_tokens"],
            "total_tokens": tok["total_tokens"],
            "rule": "total = prompt + output; reasoning counted inside output, not twice",
        },
        "token_match_run": (
            int((run.get("tokens") or {}).get("prompt_tokens") or -1) == tok["prompt_tokens"]
            and int((run.get("tokens") or {}).get("output_tokens") or -1) == tok["output_tokens"]
            and int((run.get("tokens") or {}).get("total_tokens") or -1) == tok["total_tokens"]
            and int((run.get("tokens") or {}).get("reasoning_tokens") or 0) == tok["reasoning_tokens"]
        ),
        "band_n": dict(band_n),
        "band_usd": {k: money(v) for k, v in band_usd.items()},
        "band_recomputed_from_send_hkt": {
            "off_peak_usd": money(recomputed_off_usd),
            "peak_usd": money(recomputed_peak_usd),
            "off_peak_bills": recomputed_off_n,
            "peak_bills": recomputed_peak_n,
            "mismatch_vs_bill_band_or_band_at_send": band_mismatch,
        },
        "session_bills": dict(sessions),
        "slot_cat": dict(slot_cat),
        "slot_arm": dict(slot_arm),
        "slot_cat_arm": {c: dict(a) for c, a in slot_cat_arm.items()},
        "single_turn_unique": single_turn_unique,
        "multi_turn_base": base,
        "multi_turn_miss_func": miss_func,
        "multi_turn_miss_param": miss_param,
        "multi_turn_long_context": long_ctx,
        "memory_kv_prereq": memory,
        "last_finished": last_finished,
        "cut_bill": {
            "attempt": last_bill["attempt"] if last_bill else None,
            "case_id": last_bill["case_id"] if last_bill else None,
            "arm": last_bill["arm"] if last_bill else None,
            "turn": last_bill.get("turn") if last_bill else None,
            "step": last_bill.get("step") if last_bill else None,
            "band": last_bill.get("band") if last_bill else None,
            "session": last_bill.get("session") if last_bill else None,
            "completed_at_hkt": hkt_label(cut_at) if cut_at else None,
            "usd": str(last_bill.get("usd")) if last_bill else None,
            "running_usd": str(last_bill.get("running_usd")) if last_bill else None,
        } if last_bill else None,
        "next_after_cut": next_info,
        "later_sent_n": len(later_sent),
        "later_events_n": len(later_events),
        "run_spend_match": run_spend_match,
        "spend_n": spend_n,
        "spend_usd": money(spend_usd),
        "run_n": run_n,
        "run_usd": money(run_usd),
        "ledger_n": ledger_n,
        "ledger_usd": money(ledger_usd),
        "matched_prefix_n": prefix_n,
        "bills_run_spend_behind": ledger_n - spend_n,
        "matched_prefix_if_lag": matched,
        "running_usd_mismatches": mismatches,
        "torn_lines": {"bills": torn_bills, "attempts": torn_attempts, "failures": torn_fail},
        "http_401": http_401,
        "new_401s": new_401s,
        "fail_errors": dict(Counter(x["error"] for x in fail_items)),
        "fails_total": len(fail_items),
        "timeouts_n": len(timeouts),
        "new_timeouts": new_timeouts,
        "retries_n": len(retries),
        "new_retries": new_retries,
        "first_try_20s_tde_n": len(first_try_20_tde),
        "first_try_20s_tde_kinds": dict(kinds),
        "first_try_20s_tde_raw_kinds": dict(raw_kinds),
        "new_first_try_20s_tde": new_fte,
        "ssleof_attempts": [x["attempt"] for x in ssleof],
        "first_try_180s_tde_n": len(first_try_180_tde),
        "first_try_180s_tde": first_try_180_tde,
        "new_first_try_180s_tde": new_180,
        "new_skips": new_skips,
        "gaps": gaps,
        "new_true_gaps": new_true_gaps,
        "compared_to": prev["label"],
        "delta": {
            "slots": unique_finished - prev["slots"],
            "billed": target_n - prev["billed"],
            "skipped": len(skipped_records) - prev["skipped"],
            "usd": money(delta_usd),
            "added_bills_after_prev_attempt": added_n,
            "added_usd_offpeak": money(added_off),
            "added_usd_peak": money(added_peak),
            "added_all_offpeak": added_peak == 0,
            "offpeak_usd": money(Decimal(str(band_usd.get("off_peak") or 0))),
            "peak_usd": money(Decimal(str(band_usd.get("peak") or 0))),
            "offpeak_bills": int(band_n.get("off_peak") or 0),
            "peak_bills": int(band_n.get("peak") or 0),
            "tokens_total": tok["total_tokens"] - prev["tokens_total"],
        },
    }
    return out


def collect_processes(tag: str) -> dict:
    at = now_hkt()
    procs = wmic_python_processes()
    clean = [p for p in procs if "error" not in p]
    off = tree_status(OFF_PIDS, clean, "thinking-off")
    on = tree_status(ON_PIDS, clean, "thinking-on")
    relevant = []
    other = []
    expected_ids = set(OFF_PIDS.values()) | set(ON_PIDS.values())
    for p in clean:
        role = classify_process_role(p)
        p2 = dict(p)
        p2["role"] = role
        if role != "other" or p.get("pid") in expected_ids:
            relevant.append(p2)
        else:
            other.append({"pid": p.get("pid"), "ppid": p.get("ppid"), "cmd": (p.get("cmd") or "")[:200]})
    return {
        "tag": tag,
        "collected_at_hkt": hkt_label(at),
        "wmic_error": procs[0] if procs and "error" in procs[0] else None,
        "python_process_count": len(clean),
        "thinking_off": off,
        "thinking_on": on,
        "relevant": relevant,
        "other_python": other,
    }


def main() -> None:
    stamp_dt = now_hkt()
    stamp = stamp_dt.strftime("%Y-%m-%d-%H%M")
    dest_root = DEST_ROOT / f"unofficial-live-{stamp}"
    dest_off = dest_root / "live-53204afc-it191-2"
    dest_on = dest_root / "thinking-on-20261130"
    dest_root.mkdir(parents=True, exist_ok=True)

    proc1 = collect_processes("before_copy")
    (dest_root / "process_before.json").write_text(json.dumps(proc1, indent=2) + "\n", encoding="utf-8")

    logs = {
        "thinking_off": {k: (scan_log(p) if k != "pidfile" else read_pidfile(p)) for k, p in OFF_LOGS.items()},
        "thinking_on": {k: (scan_log(p) if k != "pidfile" else read_pidfile(p)) for k, p in ON_LOGS.items()},
    }
    (dest_root / "session_logs.json").write_text(json.dumps(logs, indent=2) + "\n", encoding="utf-8")

    meta_off = copy_out(OFF_OUT, dest_off, "thinking-off")
    meta_on = copy_out(ON_OUT, dest_on, "thinking-on")

    proc2 = collect_processes("after_ledger_cut")
    (dest_root / "process_after.json").write_text(json.dumps(proc2, indent=2) + "\n", encoding="utf-8")

    off = analyze(dest_off, PREV_OFF, "thinking-off")
    on = analyze(dest_on, PREV_ON, "thinking-on")
    (dest_off / "analysis.json").write_text(json.dumps(off, indent=2) + "\n", encoding="utf-8")
    (dest_on / "analysis.json").write_text(json.dumps(on, indent=2) + "\n", encoding="utf-8")

    report = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "stamp": stamp,
        "started_at_hkt": hkt_label(stamp_dt),
        "finished_at_hkt": hkt_label(now_hkt()),
        "process_before": proc1,
        "process_after": proc2,
        "copy_off": meta_off,
        "copy_on": meta_on,
        "logs": logs,
        "thinking_off": off,
        "thinking_on": on,
        "dest_root": str(dest_root),
    }
    report_path = dest_root / "unofficial_status.json"
    # Keep the report smaller for console: write full, print a brief.
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    brief = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "dest_root": str(dest_root),
        "report_path": str(report_path),
        "started_at_hkt": report["started_at_hkt"],
        "finished_at_hkt": report["finished_at_hkt"],
        "process_before_at": proc1["collected_at_hkt"],
        "process_after_at": proc2["collected_at_hkt"],
        "off_alive_before": proc1["thinking_off"]["all_expected_alive"],
        "on_alive_before": proc1["thinking_on"]["all_expected_alive"],
        "off_alive_after": proc2["thinking_off"]["all_expected_alive"],
        "on_alive_after": proc2["thinking_on"]["all_expected_alive"],
        "off": {k: off[k] for k in (
            "cut_hkt", "unique_finished", "requests_billed", "skipped_unique",
            "running_usd", "remaining_usd", "ceiling_usd", "tokens",
            "band_n", "band_usd", "band_recomputed_from_send_hkt",
            "source_sha256", "source_sha256_matches_expected",
            "session", "retry_policy", "run_status", "complete",
            "include_last", "include_reason", "inflight_slot",
            "last_finished", "cut_bill", "next_after_cut",
            "single_turn_unique", "multi_turn_base", "multi_turn_miss_func",
            "multi_turn_miss_param", "multi_turn_long_context", "memory_kv_prereq",
            "slot_cat", "slot_cat_arm",
            "bills_run_spend_behind", "ledger_n", "spend_n", "run_n",
            "ledger_usd", "spend_usd", "run_usd", "run_spend_match",
            "matched_prefix_n", "matched_prefix_if_lag",
            "first_try_20s_tde_n", "first_try_20s_tde_kinds",
            "new_first_try_20s_tde", "new_401s", "new_skips", "new_true_gaps",
            "new_timeouts", "new_retries", "gaps", "http_401",
            "finished_all_slots", "hit_ceiling", "delta", "torn_lines",
            "unique_finished_matches_run", "slots_finished_run",
        ) if k in off},
        "on": {k: on[k] for k in (
            "cut_hkt", "unique_finished", "requests_billed", "skipped_unique",
            "running_usd", "remaining_usd", "ceiling_usd", "tokens",
            "band_n", "band_usd", "band_recomputed_from_send_hkt",
            "source_sha256", "source_sha256_matches_expected",
            "session", "retry_policy", "run_status", "complete",
            "include_last", "include_reason", "inflight_slot",
            "last_finished", "cut_bill", "next_after_cut",
            "single_turn_unique", "multi_turn_base", "multi_turn_miss_func",
            "multi_turn_miss_param", "multi_turn_long_context", "memory_kv_prereq",
            "slot_cat", "slot_cat_arm",
            "bills_run_spend_behind", "ledger_n", "spend_n", "run_n",
            "ledger_usd", "spend_usd", "run_usd", "run_spend_match",
            "matched_prefix_n", "matched_prefix_if_lag",
            "first_try_20s_tde_n", "first_try_20s_tde_kinds",
            "new_first_try_20s_tde", "new_401s", "new_skips", "new_true_gaps",
            "new_timeouts", "new_retries", "first_try_180s_tde_n",
            "first_try_180s_tde", "new_first_try_180s_tde",
            "retries_n", "finished_all_slots", "hit_ceiling", "delta",
            "torn_lines", "unique_finished_matches_run", "slots_finished_run",
        ) if k in on},
        "off_roles_after": proc2["thinking_off"]["roles"],
        "on_roles_after": proc2["thinking_on"]["roles"],
        "log_brief": {
            "off_stdout": {k: logs["thinking_off"]["stdout"].get(k) for k in ("exists", "size", "mtime_hkt", "lines", "keyword_counts", "tail") if logs["thinking_off"]["stdout"].get("exists") or k == "exists"},
            "off_stderr": {k: logs["thinking_off"]["stderr"].get(k) for k in ("exists", "size", "mtime_hkt", "lines", "keyword_counts", "keyword_hits", "tail") if True},
            "on_stdout": {k: logs["thinking_on"]["stdout"].get(k) for k in ("exists", "size", "mtime_hkt", "lines", "keyword_counts", "tail") if True},
            "on_stderr": {k: logs["thinking_on"]["stderr"].get(k) for k in ("exists", "size", "mtime_hkt", "lines", "keyword_counts", "keyword_hits", "tail") if True},
            "off_pidfile": logs["thinking_off"]["pidfile"],
            "on_pidfile": logs["thinking_on"]["pidfile"],
        },
    }
    brief_path = dest_root / "unofficial_status_brief.json"
    brief_path.write_text(json.dumps(brief, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(brief, indent=2))
    print("REPORT", str(report_path))
    print("BRIEF", str(brief_path))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("SNAPSHOT_FAILED:", type(exc).__name__, exc, file=sys.stderr)
        raise
