"""Selective retry of the 39 prepared thinking-off slots.

Default / --dry-plan: no provider contact.
--live --authorize-live: stock execute() into a fresh live out, seeded with
U customer memory from the finished prior (prereq_1 checkpoint). Does not
modify the finished prior or the prepared copy's quarantine staging beyond
appending a live pointer file.

Outside git checkouts. official_settlement stays false.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from decimal import Decimal
from pathlib import Path

WORKTREE = Path(r"C:\Users\jackywong\Projects\tool-compression-53204afc")
VENV_PYTHON_HINT = Path(r"C:\Users\jackywong\Projects\tool-compression\.venv\Scripts\python.exe")
PRIOR = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2")
PREPARED = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39")
LIVE_OUT = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39-live")
BFCL_ROOT = Path(r"C:\Users\jackywong\gorilla")
CEILING = Decimal("68.54")
KEY_ENV = "DEEPSEEK_API_KEY"
KEY_FILE = Path(r"C:\Users\jackywong\Projects\tool-compression\studies\clean-start-usx\.secrets\deepseek_api_key")
_KEY_FILE_LIMIT = 4096


def apply_local_provider_key(environ: dict) -> str:
    if KEY_ENV in environ:
        if str(environ.get(KEY_ENV) or "").strip():
            return "environment"
        return "missing"
    try:
        if not KEY_FILE.is_file() or KEY_FILE.stat().st_size > _KEY_FILE_LIMIT:
            return "missing"
        text = KEY_FILE.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return "missing"
    values: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if line.startswith(f"{KEY_ENV}="):
            value = line.split("=", 1)[1].strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
                value = value[1:-1]
            values.append(value.strip())
            continue
        if "=" in line:
            return "rejected"
        values.append(line)
    if len(values) != 1:
        return "rejected"
    key = values[0].strip()
    if not key or key == KEY_ENV:
        return "rejected"
    environ[KEY_ENV] = key
    return "file"


def load_manifest(prepared: Path) -> dict:
    path = prepared / "retry39_prep" / "manifest.json"
    if not path.is_file():
        raise SystemExit("refusing: missing prepared manifest; run prepare_retry39.py first")
    return json.loads(path.read_text(encoding="utf-8"))


def build_selective_plan(manifest: dict) -> dict:
    src = str(WORKTREE / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from tool_compression.clean_start.__main__ import _select_cases
    from tool_compression.clean_start.runner import build_slots
    from tool_compression.clean_start.categories import is_trajectory

    cases_all = _select_cases(pilot=False, memory_prereqs="matched")
    by_id = {c["id"]: c for c in cases_all}
    full_slots = build_slots(cases_all, ("off",))
    index = {(s["thinking"], s["arm"], s["case_id"]): (i, s) for i, s in enumerate(full_slots)}

    ordered = []
    missing = []
    for row in manifest["slots"]:
        key = (row["thinking"], row["arm"], row["case_id"])
        if key not in index:
            missing.append(key)
            continue
        i, slot = index[key]
        ordered.append((i, slot))
    if missing:
        raise SystemExit(f"refusing: slots missing from full plan: {missing}")
    ordered.sort(key=lambda item: item[0])
    slots = [slot for _, slot in ordered]
    case_ids = []
    seen = set()
    for slot in slots:
        if slot["case_id"] not in seen:
            seen.add(slot["case_id"])
            case_ids.append(slot["case_id"])
    cases = [by_id[cid] for cid in case_ids]
    return {
        "cases": cases,
        "slots": slots,
        "ordered_indices": [i for i, _ in ordered],
        "would_send": [
            {
                "index": i,
                "thinking": slot["thinking"],
                "arm": slot["arm"],
                "case_id": slot["case_id"],
                "prereq": bool(slot.get("prereq")),
                "kind": slot["kind"],
                "category": slot["category"],
            }
            for i, slot in ordered
        ],
        "trajectory": any(is_trajectory(c["category"]) for c in cases),
    }


def seed_live_out(live_out: Path, prior: Path) -> dict:
    if live_out.exists():
        raise SystemExit(f"refusing: live out already exists: {live_out}")
    snap_rel = Path("result") / "deepseek-flash-thinking-off-U" / "agentic" / "memory" / "rec_sum" / "memory_snapshot"
    src_final = prior / snap_rel / "customer_final.json"
    src_p1 = prior / snap_rel / "prereq_checkpoints" / "memory_rec_sum_prereq_1-customer-1.json"
    if not src_final.is_file() or not src_p1.is_file():
        raise SystemExit("refusing: prior missing U customer memory final/prereq_1")
    if src_final.read_bytes() != src_p1.read_bytes():
        raise SystemExit("refusing: prior customer_final != prereq_1; refusing to seed")
    dest_dir = live_out / snap_rel
    dest_dir.mkdir(parents=True, exist_ok=False)
    (dest_dir / "prereq_checkpoints").mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_p1, dest_dir / "prereq_checkpoints" / "memory_rec_sum_prereq_1-customer-1.json")
    shutil.copy2(src_p1, dest_dir / "customer_final.json")
    # Also keep prereq_0 checkpoint for audit trail (not required to load).
    src_p0 = prior / snap_rel / "prereq_checkpoints" / "memory_rec_sum_prereq_0-customer-0.json"
    if src_p0.is_file():
        shutil.copy2(src_p0, dest_dir / "prereq_checkpoints" / "memory_rec_sum_prereq_0-customer-0.json")
    return {
        "seeded_customer_final_from": "prereq_1",
        "seed_sha256_matches_prereq1": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepared", type=Path, default=PREPARED)
    parser.add_argument("--prior", type=Path, default=PRIOR)
    parser.add_argument("--live-out", type=Path, default=LIVE_OUT)
    parser.add_argument("--bfcl-root", type=Path, default=BFCL_ROOT)
    parser.add_argument("--ceiling-usd", default=str(CEILING))
    parser.add_argument("--dry-plan", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--authorize-live", action="store_true")
    args = parser.parse_args(argv)

    if args.live != args.authorize_live:
        print("refusing: --live and --authorize-live are both required", file=sys.stderr)
        return 2

    manifest = load_manifest(args.prepared)
    if len(manifest.get("slots") or []) != 39:
        print("refusing: prepared manifest is not 39 slots", file=sys.stderr)
        return 2
    if Path(manifest["prior"]) != args.prior:
        print("refusing: manifest prior mismatch", file=sys.stderr)
        return 2

    plan = build_selective_plan(manifest)
    payload = {
        "provider_contacted": False,
        "official_settlement": False,
        "would_send_count": len(plan["would_send"]),
        "would_send": plan["would_send"],
        "scoring_count": sum(1 for s in plan["would_send"] if not s["prereq"]),
        "prereq_count": sum(1 for s in plan["would_send"] if s["prereq"]),
        "live_out": str(args.live_out),
        "prepared": str(args.prepared),
        "prior": str(args.prior),
        "same_ground": {
            "thinking": "off",
            "policy": "FULL_FLY_POLICY",
            "arms_retrying": sorted({s["arm"] for s in plan["would_send"]}),
            "note": "comparisons must use same case ids on both arms; prereqs are not scoring",
        },
    }
    if args.dry_plan or not args.live:
        print(json.dumps(payload, indent=2))
        return 0 if len(plan["would_send"]) == 39 else 1

    # Live path
    if args.live_out.resolve() == args.prior.resolve() or args.live_out.resolve() == args.prepared.resolve():
        print("refusing: live out must be a distinct directory", file=sys.stderr)
        return 2
    # no second writer on prepared/prior
    try:
        import psutil
        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            name = (proc.info.get("name") or "").lower()
            if "python" not in name:
                continue
            joined = " ".join(str(x) for x in (proc.info.get("cmdline") or [])).lower()
            for target in (args.prior, args.prepared, args.live_out):
                if str(target).lower() in joined and "run_retry39.py" not in joined:
                    print(f"refusing: existing python may target {target} pid={proc.info['pid']}", file=sys.stderr)
                    return 2
    except ImportError:
        pass

    environ = os.environ.copy()
    source = apply_local_provider_key(environ)
    print(f"provider_key_source={source}")
    if source in {"missing", "rejected"}:
        print("refusing_to_start: provider key not loaded", file=sys.stderr)
        return 2
    environ["HF_HUB_OFFLINE"] = "1"
    environ["TRANSFORMERS_OFFLINE"] = "1"
    environ["SERPAPI_API_KEY"] = ""
    os.environ.clear()
    os.environ.update(environ)

    seed = seed_live_out(args.live_out, args.prior)
    src = str(WORKTREE / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from tool_compression.clean_start.__main__ import run_identity
    from tool_compression.clean_start.runner import (
        FULL_FLY_POLICY,
        OfficialBfclExecutor,
        RunStopped,
        authorized_transport,
        execute,
        preflight,
        resolve_bfcl_package,
    )

    cases = plan["cases"]
    slots = plan["slots"]
    identity = run_identity(
        cases,
        pilot=False,
        memory_prereqs="matched",
        full=True,
    )
    identity = dict(identity)
    identity["retry39"] = True
    identity["retry39_of"] = str(args.prior)
    identity["retry39_slot_count"] = len(slots)

    problems = preflight(cases, slots, bfcl_root=args.bfcl_root, environ=environ)
    # SERPAPI not needed for these 39
    problems = [p for p in problems if not p.startswith("serpapi_key_missing")]
    if problems:
        for problem in problems:
            print(f"refusing before any request: {problem}", file=sys.stderr)
        return 2
    try:
        package = resolve_bfcl_package(args.bfcl_root)
        executor = OfficialBfclExecutor(package, "deepseek_flash")
    except (FileNotFoundError, ImportError) as exc:
        print(f"refusing before any request: {exc}", file=sys.stderr)
        return 2

    (args.prepared / "retry39_prep" / "live_pointer.json").write_text(
        json.dumps({
            "live_out": str(args.live_out),
            "seed": seed,
            "would_send_count": len(slots),
            "official_settlement": False,
        }, indent=2) + "\n",
        encoding="utf-8",
    )

    transport = authorized_transport()
    ceiling = Decimal(args.ceiling_usd)
    try:
        result = execute(
            cases,
            slots,
            args.live_out,
            transport,
            ceiling_usd=ceiling,
            thinking_modes=("off",),
            executor=executor,
            identity=identity,
            resume=False,
            policy=FULL_FLY_POLICY,
        )
    except RunStopped as stopped:
        print(f"stopped: {stopped.reason}", file=sys.stderr)
        return 2
    print(json.dumps({
        "complete": result["complete"],
        "status": result["status"],
        "reason": result["reason"],
        "running_usd": result["running_usd"],
        "slots_sent": result.get("slots_sent"),
        "slots_skipped": result.get("slots_skipped", 0),
        "slots_total": result.get("slots_total"),
        "official_settlement": False,
        "live_out": str(args.live_out),
    }, sort_keys=True))
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
