"""Prepare a new-output-only retry of the 39 skipped thinking-off slots.

Does NOT contact a provider. Does NOT modify the finished prior run.
Edits skip records only inside the new output copy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HKT = ZoneInfo("Asia/Hong_Kong")
PRIOR = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2")
NEW_OUT = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39")
RETRY_DIR = Path(r"C:\Users\jackywong\Projects\tool-compression-runs\retry-skipped-39")
WORKTREE = Path(r"C:\Users\jackywong\Projects\tool-compression-53204afc")
REGISTRY = "deepseek-flash-thinking-off"
THINKING = "off"

INTEGRITY_NAMES = ("run.json", "spend.json", "failures.jsonl")
SAMPLE_SIDECARS = (
    "model_outputs/deepseek-flash-thinking-off/U/memory_rec_sum_prereq_0-customer-0.json",
    "model_outputs/deepseek-flash-thinking-off/U/memory_rec_sum_prereq_1-customer-1.json",
    "model_outputs/deepseek-flash-thinking-off/U/memory_rec_sum_prereq_2-customer-2.json",
    "model_outputs/deepseek-flash-thinking-off/SX/multi_turn_miss_func_178.json",
    "model_outputs/deepseek-flash-thinking-off/U/memory_rec_sum_0-customer-0.json",
)


def now_hkt() -> str:
    return datetime.now(HKT).strftime("%Y-%m-%d %H:%M:%S %Z")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_integrity(root: Path) -> dict:
    rows = {}
    for name in INTEGRITY_NAMES:
        path = root / name
        if not path.is_file():
            rows[name] = {"missing": True}
            continue
        st = path.stat()
        rows[name] = {
            "size": st.st_size,
            "mtime": st.st_mtime,
            "sha256": sha256_file(path),
        }
    samples = {}
    for rel in SAMPLE_SIDECARS:
        path = root / rel
        if not path.is_file():
            samples[rel] = {"missing": True}
            continue
        st = path.stat()
        samples[rel] = {
            "size": st.st_size,
            "mtime": st.st_mtime,
            "sha256": sha256_file(path),
        }
    return {"files": rows, "sample_sidecars": samples, "captured_at_hkt": now_hkt()}


def load_failures(root: Path) -> list[dict]:
    path = root / "failures.jsonl"
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def expected_retry_slots(failures: list[dict]) -> list[dict]:
    out = []
    for row in failures:
        if row.get("kind") not in {"skipped", "dependency_skipped"}:
            raise SystemExit(f"unexpected failure kind: {row}")
        if row.get("thinking") != THINKING:
            raise SystemExit(f"non-off thinking in failures: {row}")
        out.append(
            {
                "thinking": row["thinking"],
                "arm": row["arm"],
                "case_id": row["case_id"],
                "category": row["category"],
                "prereq": bool(row.get("prereq")),
                "kind": row["kind"],
                "scenario": row.get("scenario"),
                "depends_on": row.get("depends_on"),
            }
        )
    return out


def sidecar_path(root: Path, arm: str, case_id: str) -> Path:
    return root / "model_outputs" / REGISTRY / arm / f"{case_id}.json"


def assert_no_fly_on_outs(paths: list[Path]) -> None:
    try:
        import psutil
    except ImportError:
        # fall back: tasklist only shows presence; cmdline check skipped
        return
    targets = {str(p.resolve()).lower() for p in paths}
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        name = (proc.info.get("name") or "").lower()
        if "python" not in name:
            continue
        cmd = proc.info.get("cmdline") or []
        joined = " ".join(str(x) for x in cmd).lower()
        for target in targets:
            if target in joined:
                raise SystemExit(f"refusing: python fly appears to target {target} pid={proc.info['pid']}")


def copy_prior_to_new(prior: Path, new_out: Path) -> None:
    if new_out.exists():
        raise SystemExit(f"refusing: new out already exists: {new_out}")
    staging = new_out.with_name(f".{new_out.name}.prep-tmp")
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(prior, staging)
    os.rename(staging, new_out)


def stage_new_out(new_out: Path, retry_slots: list[dict]) -> dict:
    """Edit NEW only: quarantine skipped sidecars, clear failures, mark incomplete."""
    quarantine = new_out / "retry39_prep" / "quarantined_sidecars"
    quarantine.mkdir(parents=True, exist_ok=True)
    moved = []
    for slot in retry_slots:
        src = sidecar_path(new_out, slot["arm"], slot["case_id"])
        if not src.is_file():
            raise SystemExit(f"missing sidecar in new out: {src}")
        payload = json.loads(src.read_text(encoding="utf-8"))
        if payload.get("status") != "skipped":
            raise SystemExit(f"expected skipped sidecar, got {payload.get('status')}: {src}")
        dest = quarantine / slot["arm"] / src.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.replace(src, dest)
        moved.append(
            {
                "arm": slot["arm"],
                "case_id": slot["case_id"],
                "from": str(src.relative_to(new_out)).replace("\\", "/"),
                "to": str(dest.relative_to(new_out)).replace("\\", "/"),
            }
        )

    failures_path = new_out / "failures.jsonl"
    backup = new_out / "retry39_prep" / "failures.jsonl.before_clear"
    shutil.copy2(failures_path, backup)
    failures_path.write_text("", encoding="utf-8")

    # Memory chain: customer_final must equal last finished prereq (prereq_1).
    snap = (
        new_out
        / "result"
        / "deepseek-flash-thinking-off-U"
        / "agentic"
        / "memory"
        / "rec_sum"
        / "memory_snapshot"
    )
    final = snap / "customer_final.json"
    prereq1 = snap / "prereq_checkpoints" / "memory_rec_sum_prereq_1-customer-1.json"
    if not final.is_file() or not prereq1.is_file():
        raise SystemExit("missing U customer memory final or prereq_1 checkpoint in new out")
    if final.read_bytes() != prereq1.read_bytes():
        # restore from prereq_1 into new out only
        shutil.copy2(prereq1, final)
        memory_restored = True
    else:
        memory_restored = False

    run_path = new_out / "run.json"
    run = json.loads(run_path.read_text(encoding="utf-8"))
    if not run.get("complete"):
        raise SystemExit("expected prior copy to be complete before staging")
    run["complete"] = False
    run["status"] = "retry39_prepared"
    run["reason"] = "retry39_prepared_not_started"
    run["retry39"] = {
        "prepared_at_hkt": now_hkt(),
        "prior": str(PRIOR),
        "slots_to_retry": len(retry_slots),
        "note": "selective retry outside built-in resume; holes are not a resume prefix",
    }
    run_path.write_text(json.dumps(run, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    spend_path = new_out / "spend.json"
    spend = json.loads(spend_path.read_text(encoding="utf-8"))
    spend["complete"] = False
    spend["status"] = "retry39_prepared"
    spend["reason"] = "retry39_prepared_not_started"
    spend_path.write_text(json.dumps(spend, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    manifest = {
        "kind": "retry39_manifest",
        "prepared_at_hkt": now_hkt(),
        "prior": str(PRIOR),
        "new_out": str(new_out),
        "thinking": THINKING,
        "slots": retry_slots,
        "quarantined_sidecars": moved,
        "failures_backup": str(backup.relative_to(new_out)).replace("\\", "/"),
        "memory_customer_final_matched_prereq1": not memory_restored,
        "memory_customer_final_restored_from_prereq1": memory_restored,
        "official_settlement": False,
    }
    (new_out / "retry39_prep" / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def dry_check(prior: Path, new_out: Path, retry_slots: list[dict]) -> dict:
    """Prove only the 39 skipped slots are eligible to send; finished remain finished."""
    prior_failures = load_failures(prior)
    if len(prior_failures) != 39:
        raise SystemExit(f"prior failures expected 39, got {len(prior_failures)}")

    # Finished sidecars in prior must still exist and stay finished for non-retry slots.
    would_send = []
    for slot in retry_slots:
        prior_side = sidecar_path(prior, slot["arm"], slot["case_id"])
        new_side = sidecar_path(new_out, slot["arm"], slot["case_id"])
        if not prior_side.is_file():
            raise SystemExit(f"prior missing skipped sidecar: {prior_side}")
        prior_status = json.loads(prior_side.read_text(encoding="utf-8")).get("status")
        if prior_status != "skipped":
            raise SystemExit(f"prior sidecar not skipped: {prior_side} status={prior_status}")
        if new_side.exists():
            raise SystemExit(f"new out still has sidecar that should be quarantined: {new_side}")
        would_send.append(
            {
                "thinking": slot["thinking"],
                "arm": slot["arm"],
                "case_id": slot["case_id"],
                "category": slot["category"],
                "prereq": slot["prereq"],
                "prior_failure_kind": slot["kind"],
            }
        )

    # Census: every other model_outputs sidecar in NEW must remain finished.
    finished_kept = 0
    unexpected = []
    root = new_out / "model_outputs" / REGISTRY
    retry_keys = {(s["arm"], s["case_id"]) for s in retry_slots}
    for arm_dir in sorted(root.iterdir()):
        if not arm_dir.is_dir():
            continue
        for path in sorted(arm_dir.glob("*.json")):
            key = (arm_dir.name, path.stem)
            if key in retry_keys:
                unexpected.append({"problem": "retry_sidecar_still_present", "arm": key[0], "case_id": key[1]})
                continue
            status = json.loads(path.read_text(encoding="utf-8")).get("status")
            if status != "finished":
                unexpected.append(
                    {"problem": "non_finished_non_retry", "arm": key[0], "case_id": key[1], "status": status}
                )
            else:
                finished_kept += 1

    new_failures = load_failures(new_out)
    result = {
        "would_send_count": len(would_send),
        "would_send": would_send,
        "finished_sidecars_kept_in_new": finished_kept,
        "new_failures_jsonl_rows": len(new_failures),
        "unexpected": unexpected,
        "only_39_would_be_sent": len(would_send) == 39 and not unexpected and len(new_failures) == 0,
        "scoring_slots_in_would_send": sum(1 for s in would_send if not s["prereq"]),
        "prereq_slots_in_would_send": sum(1 for s in would_send if s["prereq"]),
        "checked_at_hkt": now_hkt(),
    }
    return result


def try_import_slot_order_check(retry_slots: list[dict]) -> dict:
    """Optional: confirm the 39 exist in the full slot plan and finished ones are not listed."""
    src = str(WORKTREE / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    try:
        from tool_compression.clean_start.__main__ import _select_cases
        from tool_compression.clean_start.runner import build_slots
    except Exception as exc:
        return {"ok": False, "reason": f"import_failed:{type(exc).__name__}:{exc}"}
    try:
        cases = _select_cases(pilot=False, memory_prereqs="matched")
        slots = build_slots(cases, ("off",))
    except Exception as exc:
        return {"ok": False, "reason": f"build_failed:{type(exc).__name__}:{exc}"}
    index = {(s["thinking"], s["arm"], s["case_id"]): i for i, s in enumerate(slots)}
    missing = []
    ordered = []
    for slot in retry_slots:
        key = (slot["thinking"], slot["arm"], slot["case_id"])
        if key not in index:
            missing.append(key)
        else:
            ordered.append({"index": index[key], **slot})
    ordered.sort(key=lambda r: r["index"])
    return {
        "ok": not missing,
        "slots_total": len(slots),
        "missing": missing,
        "ordered_retry_indices": [r["index"] for r in ordered],
        "first_retry_index": ordered[0]["index"] if ordered else None,
        "last_retry_index": ordered[-1]["index"] if ordered else None,
        "note": "built-in resume cannot fill these holes because finished slots exist after earlier skips",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prior", type=Path, default=PRIOR)
    parser.add_argument("--out", type=Path, default=NEW_OUT)
    parser.add_argument("--retry-dir", type=Path, default=RETRY_DIR)
    args = parser.parse_args()
    args.retry_dir.mkdir(parents=True, exist_ok=True)

    assert_no_fly_on_outs([args.prior, args.out])
    before = snapshot_integrity(args.prior)
    (args.retry_dir / "prior_integrity_before.json").write_text(
        json.dumps(before, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    failures = load_failures(args.prior)
    retry_slots = expected_retry_slots(failures)
    if len(retry_slots) != 39:
        raise SystemExit(f"expected 39 retry slots, got {len(retry_slots)}")

    copy_prior_to_new(args.prior, args.out)
    manifest = stage_new_out(args.out, retry_slots)
    dry = dry_check(args.prior, args.out, retry_slots)
    slot_order = try_import_slot_order_check(retry_slots)

    after = snapshot_integrity(args.prior)
    (args.retry_dir / "prior_integrity_after.json").write_text(
        json.dumps(after, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    prior_unchanged = before == after or (
        before["files"] == after["files"] and before["sample_sidecars"] == after["sample_sidecars"]
    )
    # timestamps in captured_at differ; compare file hashes only
    prior_unchanged = before["files"] == after["files"] and before["sample_sidecars"] == after["sample_sidecars"]

    report = {
        "prepared_at_hkt": now_hkt(),
        "prior": str(args.prior),
        "new_out": str(args.out),
        "retry_dir": str(args.retry_dir),
        "manifest": manifest,
        "dry_check": dry,
        "slot_order_check": slot_order,
        "prior_unchanged": prior_unchanged,
        "prior_integrity_before": before,
        "prior_integrity_after": after,
        "live_not_started": True,
        "provider_contacted": False,
        "official_settlement": False,
        "built_in_resume_usable": False,
        "method": (
            "copy prior to new out; in NEW only quarantine the 39 skipped sidecars and clear "
            "failures.jsonl; selective live runner required because built-in resume demands a "
            "finished+skipped prefix and finished slots exist after earlier holes"
        ),
    }
    (args.retry_dir / "prepare_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (args.out / "retry39_prep" / "dry_check.json").write_text(
        json.dumps(dry, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    print(json.dumps({
        "ok": dry.get("only_39_would_be_sent") and prior_unchanged,
        "new_out": str(args.out),
        "would_send_count": dry.get("would_send_count"),
        "only_39_would_be_sent": dry.get("only_39_would_be_sent"),
        "finished_kept": dry.get("finished_sidecars_kept_in_new"),
        "prior_unchanged": prior_unchanged,
        "slot_order_ok": slot_order.get("ok"),
        "report": str(args.retry_dir / "prepare_report.json"),
    }, indent=2))
    return 0 if dry.get("only_39_would_be_sent") and prior_unchanged else 1


if __name__ == "__main__":
    raise SystemExit(main())
