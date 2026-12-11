#!/usr/bin/env python3
"""Read-only snapshot of both IT-191 fly outs. Does not write into live outs."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HKT = ZoneInfo("Asia/Hong_Kong")

OFF_SRC = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2")
ON_SRC = Path(r"C:\Users\jackywong\Projects\tool-compression\runs\thinking-on-20261130")
DEST_ROOT = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\cuts")
KNOWN_OFF = (26328, 20232, 43064, 3680)
KNOWN_ON = (28624, 42344)
COPY_NAMES = (
    "spend.json",
    "run.json",
    "bills.jsonl",
    "attempts.jsonl",
    "failures.jsonl",
    "resume.jsonl",
    "continue-from.json",
)


def now_hkt() -> datetime:
    return datetime.now(HKT)


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=HKT)
    return dt.astimezone(HKT).isoformat()


def ps_json(command: str):
    proc = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            command,
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    out = {
        "returncode": proc.returncode,
        "stderr": (proc.stderr or "").strip()[-4000:],
        "stdout_len": len(proc.stdout or ""),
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
        out["stdout_head"] = raw[:4000]
    return out


def redact_cmd(cmd):
    if not cmd:
        return {"present": False, "text": None, "mentions_off": False, "mentions_on": False}
    text = str(cmd)
    mentions_off = "live-53204afc-it191-2" in text
    mentions_on = "thinking-on-20261130" in text
    lowered = text.lower()
    redacted = text
    for needle in ("api_key", "authorization", "bearer ", "sk-", "deepseek_api"):
        if needle in lowered:
            redacted = "<redacted: possible secret in command line>"
            break
    if len(redacted) > 2000:
        redacted = redacted[:2000] + "...<truncated>"
    return {
        "present": True,
        "text": redacted,
        "mentions_off": mentions_off,
        "mentions_on": mentions_on,
    }


def file_stat(path: Path):
    if not path.exists():
        return None
    st = path.stat()
    return {
        "path": str(path),
        "size": st.st_size,
        "mtime": st.st_mtime,
        "mtime_hkt": iso(datetime.fromtimestamp(st.st_mtime, tz=HKT)),
    }


def copy_out(src: Path, dest: Path, label: str):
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
            and (
                after["size"] != before["size"]
                or after["mtime"] != before["mtime"]
            )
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
        "copied_at_hkt": iso(copied_at),
        "copied_done_hkt": iso(done),
        "copied_files": copied,
        "missing_files": missing,
        "files": files_meta,
    }
    (dest / "copy_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    (dest / "copied_at.txt").write_text(iso(copied_at) + "\n", encoding="utf-8")
    return meta


def main():
    stamp_dt = now_hkt()
    stamp = stamp_dt.strftime("%Y-%m-%d-%H%M")
    dest_off = DEST_ROOT / f"live-53204afc-it191-2-cut-{stamp}"
    dest_on = DEST_ROOT / f"thinking-on-20261130-cut-{stamp}"
    DEST_ROOT.mkdir(parents=True, exist_ok=True)

    known = list(KNOWN_OFF) + list(KNOWN_ON)
    id_list = ",".join(str(i) for i in known)
    get_process_known = ps_json(
        "Get-Process -Id %s -ErrorAction SilentlyContinue | "
        "Select-Object Id,ProcessName,StartTime,CPU,WorkingSet,Path,Responding | "
        "ConvertTo-Json -Compress" % id_list
    )
    get_process_python = ps_json(
        "Get-Process -Name python,pythonw -ErrorAction SilentlyContinue | "
        "Select-Object Id,ProcessName,StartTime,CPU,WorkingSet,Path,Responding | "
        "ConvertTo-Json -Compress"
    )
    cim = ps_json(
        "Get-CimInstance Win32_Process | "
        "Where-Object { $_.Name -match 'python' } | "
        "Select-Object ProcessId,ParentProcessId,Name,CreationDate,ExecutablePath,CommandLine | "
        "ConvertTo-Json -Compress"
    )

    cim_data = []
    for row in cim.get("data") or []:
        cmd = redact_cmd(row.get("CommandLine"))
        cim_data.append(
            {
                "ProcessId": row.get("ProcessId"),
                "ParentProcessId": row.get("ParentProcessId"),
                "Name": row.get("Name"),
                "CreationDate": str(row.get("CreationDate")) if row.get("CreationDate") is not None else None,
                "ExecutablePath": row.get("ExecutablePath"),
                "CommandLine": cmd,
            }
        )

    process_meta = {
        "collected_at_hkt": iso(now_hkt()),
        "known_off_pids": list(KNOWN_OFF),
        "known_on_pids": list(KNOWN_ON),
        "get_process_known": get_process_known,
        "get_process_python": get_process_python,
        "cim_python": {"returncode": cim.get("returncode"), "stderr": cim.get("stderr"), "data": cim_data},
        "src_listing": {
            "off": {p.name: file_stat(p) for p in sorted(OFF_SRC.iterdir()) if p.is_file()},
            "on": {p.name: file_stat(p) for p in sorted(ON_SRC.iterdir()) if p.is_file()},
        },
    }

    meta_off = copy_out(OFF_SRC, dest_off, "thinking-off")
    meta_on = copy_out(ON_SRC, dest_on, "thinking-on")

    process_meta["copied_done_hkt"] = iso(now_hkt())
    (dest_off / "process_meta.json").write_text(json.dumps(process_meta, indent=2, default=str) + "\n", encoding="utf-8")
    (dest_on / "process_meta.json").write_text(json.dumps(process_meta, indent=2, default=str) + "\n", encoding="utf-8")
    (dest_off / "process_meta.txt").write_text(json.dumps(process_meta, indent=2, default=str) + "\n", encoding="utf-8")
    (dest_on / "process_meta.txt").write_text(json.dumps(process_meta, indent=2, default=str) + "\n", encoding="utf-8")

    summary = {
        "stamp": stamp,
        "stamp_hkt": iso(stamp_dt),
        "dest_off": str(dest_off),
        "dest_on": str(dest_on),
        "off": meta_off,
        "on": meta_on,
        "known_off_alive": [
            p.get("Id") for p in (get_process_known.get("data") or []) if p.get("Id") in KNOWN_OFF
        ],
        "known_on_alive": [
            p.get("Id") for p in (get_process_known.get("data") or []) if p.get("Id") in KNOWN_ON
        ],
    }
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("SNAPSHOT_FAILED:", type(exc).__name__, exc, file=sys.stderr)
        raise
