#!/usr/bin/env python3
"""Deterministic offline regression test & full-package rerun verifier for succeeded-run token binding.

Unofficial consolidation: official_settlement = false everywhere (not official, not READY).
Zero live provider calls, zero network access, zero writes outside this worktree.

Runs two verification layers:
  1. Synthetic negative-injection & positive regression unit tests (unittest):
     - Excludes earlier interrupted/failed session bills (Blocker B1 prevention)
     - Rejects cross-session summed or sequence-mismatched bills
     - Rejects trailing partial/aborted sessions appended after a succeeded session
     - Rejects ambiguous duplicate sessions matching the same BFCL token sequence
     - Excludes multi-session prerequisite (*_prereq_*) slots from scored CSV rows/columns
     - Fails fast when retry overlay is enabled (default) and eval-out is missing
     - Rejects duplicate case IDs inside a BFCL result file
     - Detects tampered mixed-session token rows in verify_stat_tests.py
  2. Full 25,016-slot offline rerun verification (when --verify-rerun is passed):
     - Verifies offline rerun outputs in package-fix-2026-12-12 against canonical
       recovered CSV SHA 90cb5c30..., Step-0 CSV SHA 0ab8961c..., retry-score eval-out
       BFCL score/result SHAs, all 9 stat_tests.py CSV SHAs, dashboard_data.json SHA,
       all 4 known multi-session scoring slot totals, 888 excluded prerequisite slots,
       and protected dashboard.html SHA 36a29b82...
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY_DIR = HERE.parent
REPO_ROOT = STUDY_DIR.parent.parent

BUILD_CASE_TABLE_PY = REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "build_case_table.py"
VERIFY_STAT_TESTS_PY = REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "verify_stat_tests.py"
RAW_DATA_DIR = STUDY_DIR / "raw-data"
RETRY_SCORE_DIR = STUDY_DIR / "retry-score-2026-12-11"
CANONICAL_CSV = RAW_DATA_DIR / "per_case_accuracy_tokens.csv"
CANONICAL_STEP0_CSV = RAW_DATA_DIR / "per_case_step0_pre_payload_tokens.csv"
CANONICAL_COMP_CSV = RAW_DATA_DIR / "per_case_token_components.csv"
CANONICAL_DASHBOARD = REPO_ROOT / "reporting" / "dashboard.html"
BUILDER_DASHBOARD = STUDY_DIR / "dashboards" / "reaudit-token-split-2026-12-12" / "dashboard.html"
CANONICAL_MANIFEST = RAW_DATA_DIR / "packet_manifest.json"

EXPECTED_CLEANED_CSV_SHA256 = "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f"
EXPECTED_STEP0_CSV_SHA256 = "0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6"
EXPECTED_COMP_CSV_SHA256 = "ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db"
EXPECTED_DASHBOARD_SHA256 = "e68593ea3d2c17d8288f0bc9d53c2e9e368876b7b949f9eeea9ec55de6210ed2"
MIXED_DELIVERED_CSV_SHA256 = "ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b"

EXPECTED_EVAL_OUT_SHAS = {
    "result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json": "154d94a3fe85be86f653d368af27de43353614e5adc21fa6ac3491bbe9deed22",
    "result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json": "1f73de74d3e2f0d409260f0547bd487ec6535ccb338a371d64aaa0ca3df7e475",
    "score/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_score.json": "2a1f91f7abb04952f73e4102212cded4840629d29e030c8c561e651b38286b49",
    "score/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_score.json": "36b19a98197a6cd6930125b9d36e5f1c653184d4ab5e54a95f6eab0976050c17",
}

EXPECTED_FOUR_SLOTS = {
    ("off", "multi_turn_miss_func_178", "SX"): {
        "prompt_tokens": 66195,
        "output_tokens": 2705,
        "total_tokens": 68900,
        "bills": 13,
        "correct": 0,
    },
    ("off", "multi_turn_miss_param_178", "SX"): {
        "prompt_tokens": 69963,
        "output_tokens": 1643,
        "total_tokens": 71606,
        "bills": 15,
        "correct": 0,
    },
    ("off", "multi_turn_long_context_67", "SX"): {
        "prompt_tokens": 103278,
        "output_tokens": 1050,
        "total_tokens": 104328,
        "bills": 13,
        "correct": 1,
    },
    ("off", "multi_turn_long_context_69", "S"): {
        "prompt_tokens": 76300,
        "output_tokens": 796,
        "total_tokens": 77096,
        "bills": 11,
        "correct": 1,
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write_jsonl(path: Path, objs: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(o) for o in objs) + ("\n" if objs else ""), encoding="utf-8")


def _make_synthetic_fixture(root: Path, mode: str = "off") -> tuple[Path, dict[str, Path], list[str]]:
    """Build a minimal 2-category synthetic BFCL packet (1 multi-turn + 1 memory w/ prereq)."""
    cats = ["multi_turn_long_context", "memory_kv"]
    plan_path = root / "plan.json"
    plan = {
        "categories": [
            {"category": "multi_turn_long_context", "case_ids": ["multi_turn_long_context_69"]},
            {"category": "memory_kv", "case_ids": ["memory_kv_prereq_0-student-0", "memory_kv_0-student-0"]},
        ]
    }
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    pkt = root / f"thinking-{mode}"
    bills: list[dict] = []
    attempts: list[dict] = []

    for arm in ("U", "S", "X", "SX"):
        model = f"deepseek-flash-thinking-{mode}-{arm}"
        # multi_turn_long_context_69: 2 steps in succeeded session 2
        p0 = 1000 if arm in ("U", "X") else 750
        p1 = 2200 if arm in ("U", "X") else 1950
        o0, o1 = 40, 60
        _write_jsonl(
            pkt / "result" / model / "multi_turn" / "BFCL_v4_multi_turn_long_context_result.json",
            [{"id": "multi_turn_long_context_69", "input_token_count": [[p0, p1]], "output_token_count": [[o0, o1]]}],
        )
        _write_jsonl(
            pkt / "score" / model / "multi_turn" / "BFCL_v4_multi_turn_long_context_score.json",
            [{"accuracy": 1.0, "correct_count": 1, "total_count": 1}],
        )

        # memory_kv_0-student-0: 1 step in session 1 (incorrect on S only)
        mp0, mo0 = (500 if arm in ("U", "X") else 420), 25
        _write_jsonl(
            pkt / "result" / model / "agentic" / "BFCL_v4_memory_kv_result.json",
            [{"id": "memory_kv_0-student-0", "input_token_count": [[mp0]], "output_token_count": [[mo0]]}],
        )
        score_rows = (
            [{"accuracy": 0.0, "correct_count": 0, "total_count": 1}, {"id": "memory_kv_0-student-0", "valid": False}]
            if arm == "S"
            else [{"accuracy": 1.0, "correct_count": 1, "total_count": 1}]
        )
        _write_jsonl(pkt / "score" / model / "agentic" / "BFCL_v4_memory_kv_score.json", score_rows)

        # Multi-session prerequisite bills (sessions 1 and 2) — must be completely excluded
        for sess in (1, 2):
            bills.append({
                "thinking": mode, "arm": arm, "case_id": "memory_kv_prereq_0-student-0",
                "session": sess, "turn": 0, "step": 0,
                "prompt_tokens": 9999, "prompt_cache_hit_tokens": 9000, "prompt_cache_miss_tokens": 999,
                "output_tokens": 111, "reasoning_tokens": 0, "billed": True, "usage_inconsistent": False,
            })

        # Succeeded bills for multi_turn_long_context_69 in session 2
        for step_idx, (pt, ot) in enumerate(((p0, o0), (p1, o1))):
            bills.append({
                "thinking": mode, "arm": arm, "case_id": "multi_turn_long_context_69",
                "session": 2, "turn": 0, "step": step_idx,
                "prompt_tokens": pt, "prompt_cache_hit_tokens": pt - 100, "prompt_cache_miss_tokens": 100,
                "output_tokens": ot, "reasoning_tokens": 0, "billed": True, "usage_inconsistent": False,
            })
        attempts.append({
            "event": "sent", "thinking": mode, "arm": arm, "case_id": "multi_turn_long_context_69",
            "session": 2, "turn": 0, "step": 0,
            "tools_sha256": f"sha_{'compressed' if arm in ('S', 'SX') else 'unmodified'}",
        })

        # Succeeded bill for memory_kv_0-student-0 in session 1
        bills.append({
            "thinking": mode, "arm": arm, "case_id": "memory_kv_0-student-0",
            "session": 1, "turn": 0, "step": 0,
            "prompt_tokens": mp0, "prompt_cache_hit_tokens": mp0 - 50, "prompt_cache_miss_tokens": 50,
            "output_tokens": mo0, "reasoning_tokens": 0, "billed": True, "usage_inconsistent": False,
        })
        attempts.append({
            "event": "sent", "thinking": mode, "arm": arm, "case_id": "memory_kv_0-student-0",
            "session": 1, "turn": 0, "step": 0,
            "tools_sha256": f"sha_mem_{arm}",
        })

    _write_jsonl(pkt / "bills.jsonl", bills)
    _write_jsonl(pkt / "attempts.jsonl", attempts)
    return plan_path, {mode: pkt}, cats


class SucceededTokenBindingRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.builder = load_module("build_case_table", BUILD_CASE_TABLE_PY)
        cls.verifier = load_module("verify_stat_tests", VERIFY_STAT_TESTS_PY)

    def test_excludes_earlier_interrupted_session_bills_and_prereqs(self) -> None:
        """Blocker B1 regression check: interrupted session 1 bills must never sum into session 2."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, packets, cats = _make_synthetic_fixture(root, mode="off")
            bills_path = packets["off"] / "bills.jsonl"
            att_path = packets["off"] / "attempts.jsonl"

            # Prepend interrupted session 1 bills (+29,138 tokens) & conflicting tools_sha256 on arm S
            existing_bills = self.builder.load_jsonl(bills_path)
            interrupted_s1 = [
                {
                    "thinking": "off", "arm": "S", "case_id": "multi_turn_long_context_69",
                    "session": 1, "turn": 0, "step": 0,
                    "prompt_tokens": 28790, "prompt_cache_hit_tokens": 28000, "prompt_cache_miss_tokens": 790,
                    "output_tokens": 348, "reasoning_tokens": 0, "billed": True, "usage_inconsistent": False,
                }
            ]
            _write_jsonl(bills_path, interrupted_s1 + existing_bills)

            existing_atts = self.builder.load_jsonl(att_path)
            interrupted_att = [
                {
                    "event": "sent", "thinking": "off", "arm": "S", "case_id": "multi_turn_long_context_69",
                    "session": 1, "turn": 0, "step": 0,
                    "tools_sha256": "sha_unmodified",  # wrong fire flag if session 1 leaked!
                }
            ]
            _write_jsonl(att_path, interrupted_att + existing_atts)

            rows, step0 = self.builder.build_with_step0(
                "off",
                retry_dir=None,
                packets=packets,
                plan_path=plan_path,
                scoring_cats=cats,
                allow_unfinished=False,
            )
            self.assertEqual(len(rows), 2)  # prerequisite strictly excluded
            self.assertTrue(all("prereq" not in str(r["case_id"]).lower() for r in rows))

            lc_row = next(r for r in rows if r["case_id"] == "multi_turn_long_context_69")
            # Succeeded session 2 has 750+1950=2700 prompt, 40+60=100 output, 2800 total, 2 bills
            self.assertEqual(lc_row["prompt_tokens_S"], 2700)
            self.assertEqual(lc_row["output_tokens_S"], 100)
            self.assertEqual(lc_row["total_tokens_S"], 2800)
            self.assertEqual(lc_row["bills_S"], 2)
            self.assertEqual(lc_row["s_changed"], 1)  # bound to session 2 only!
            self.assertEqual(lc_row["official_settlement"], "false")

            lc_s0 = next(r for r in step0 if r["case_id"] == "multi_turn_long_context_69")
            self.assertEqual(lc_s0["t0s0_prompt_tokens_S"], 750)
            self.assertEqual(lc_s0["pre_payload_tokens_S"], 1500)

    def test_rejects_trailing_aborted_session_after_succeeded_session(self) -> None:
        """Unchecked max(session) would pick session 3; BFCL sequence binding must fail fast."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, packets, cats = _make_synthetic_fixture(root, mode="off")
            bills_path = packets["off"] / "bills.jsonl"
            existing_bills = self.builder.load_jsonl(bills_path)
            trailing_s3 = [
                {
                    "thinking": "off", "arm": "S", "case_id": "multi_turn_long_context_69",
                    "session": 3, "turn": 0, "step": 0,
                    "prompt_tokens": 750, "prompt_cache_hit_tokens": 650, "prompt_cache_miss_tokens": 100,
                    "output_tokens": 40, "reasoning_tokens": 0, "billed": True, "usage_inconsistent": False,
                }
            ]
            _write_jsonl(bills_path, existing_bills + trailing_s3)
            with self.assertRaises(SystemExit) as ctx:
                self.builder.build(
                    "off", retry_dir=None, packets=packets, plan_path=plan_path,
                    scoring_cats=cats, allow_unfinished=False,
                )
            self.assertIn("not latest session", str(ctx.exception))

    def test_rejects_sequence_mismatch_against_bfcl_result(self) -> None:
        """If bills do not match BFCL_v4_*_result.json step-for-step, builder must fail fast."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, packets, cats = _make_synthetic_fixture(root, mode="off")
            bills_path = packets["off"] / "bills.jsonl"
            existing_bills = self.builder.load_jsonl(bills_path)
            for b in existing_bills:
                if b["case_id"] == "multi_turn_long_context_69" and b["arm"] == "S" and b["step"] == 1:
                    b["prompt_tokens"] += 1
                    b["prompt_cache_miss_tokens"] += 1
            _write_jsonl(bills_path, existing_bills)
            with self.assertRaises(SystemExit) as ctx:
                self.builder.build(
                    "off", retry_dir=None, packets=packets, plan_path=plan_path,
                    scoring_cats=cats, allow_unfinished=False,
                )
            self.assertIn("Expected unique succeeded session", str(ctx.exception))

    def test_rejects_ambiguous_duplicate_matching_sessions(self) -> None:
        """If two sessions both match BFCL_v4_*_result.json identically, builder must refuse ambiguity."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, packets, cats = _make_synthetic_fixture(root, mode="off")
            bills_path = packets["off"] / "bills.jsonl"
            existing_bills = self.builder.load_jsonl(bills_path)
            dup_s1 = [
                {**b, "session": 1}
                for b in existing_bills
                if b["case_id"] == "multi_turn_long_context_69" and b["arm"] == "S"
            ]
            _write_jsonl(bills_path, dup_s1 + existing_bills)
            with self.assertRaises(SystemExit) as ctx:
                self.builder.build(
                    "off", retry_dir=None, packets=packets, plan_path=plan_path,
                    scoring_cats=cats, allow_unfinished=False,
                )
            self.assertIn("Expected unique succeeded session", str(ctx.exception))

    def test_rejects_missing_retry_eval_out_when_retry_enabled(self) -> None:
        """Missing eval-out must fail fast rather than silently dropping retry39 overlay."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, packets, cats = _make_synthetic_fixture(root, mode="off")
            empty_retry_dir = root / "missing_retry"
            empty_retry_dir.mkdir()
            with self.assertRaises(SystemExit) as ctx:
                self.builder.build(
                    "off", retry_dir=empty_retry_dir, packets=packets,
                    plan_path=plan_path, scoring_cats=cats,
                )
            self.assertIn("Retry overlay enabled", str(ctx.exception))

    def test_rejects_duplicate_case_ids_in_result_file(self) -> None:
        """Concatenated duplicate IDs inside BFCL_v4_*_result.json must fail fast."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, packets, cats = _make_synthetic_fixture(root, mode="off")
            rfile = (
                packets["off"]
                / "result"
                / "deepseek-flash-thinking-off-S"
                / "multi_turn"
                / "BFCL_v4_multi_turn_long_context_result.json"
            )
            objs = self.builder.load_jsonl(rfile)
            _write_jsonl(rfile, objs + objs)
            with self.assertRaises(SystemExit) as ctx:
                self.builder.build(
                    "off", retry_dir=None, packets=packets, plan_path=plan_path,
                    scoring_cats=cats, allow_unfinished=False,
                )
            self.assertIn("Duplicate case id", str(ctx.exception))

    def test_verifier_fails_when_csv_contaminated_with_mixed_session_tokens(self) -> None:
        """Tampering canonical CSV back to Blocker B1 mixed total must fail verify_stat_tests.py."""
        if not CANONICAL_CSV.is_file():
            self.skipTest("Canonical per_case_accuracy_tokens.csv not present")
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            tampered_csv = tdir / "per_case_accuracy_tokens.csv"
            with CANONICAL_CSV.open(encoding="utf-8", newline="") as fin:
                reader = csv.DictReader(fin)
                fields = list(reader.fieldnames or [])
                rows = list(reader)
            for r in rows:
                if r["thinking_mode"] == "off" and r["case_id"] == "multi_turn_long_context_69":
                    # Inject Blocker B1 mixed session 8+9 counts (106,234 / 16)
                    r["prompt_tokens_S"] = "105090"
                    r["output_tokens_S"] = "1144"
                    r["total_tokens_S"] = "106234"
                    r["bills_S"] = "16"
            with tampered_csv.open("w", encoding="utf-8", newline="") as fout:
                w = csv.DictWriter(fout, fieldnames=fields, lineterminator="\r\n")
                w.writeheader()
                w.writerows(rows)
            with self.assertRaises(SystemExit) as ctx:
                self.verifier.verify_directory(
                    data_dir=tdir,
                    retry_dir=RETRY_SCORE_DIR,
                    out_json=tdir / "verify_tampered.json",
                )
            self.assertEqual(ctx.exception.code, 1)


def verify_full_rerun(rerun_dir: Path) -> dict:
    """Verify offline rerun artifacts in rerun_dir against canonical cleaned study outputs."""
    rerun_csv = rerun_dir / "rerun_per_case_accuracy_tokens.csv"
    rerun_step0_csv = rerun_dir / "rerun_per_case_step0_pre_payload_tokens.csv"
    rerun_eval_out = rerun_dir / "eval-out"
    patch_out_dir = rerun_dir / "patch-outputs"
    stat_out_dir = rerun_dir / "stat-tests"

    for req in (rerun_csv, rerun_step0_csv, patch_out_dir / "patch_report.json"):
        if not req.is_file():
            raise SystemExit(f"Missing required offline rerun artifact: {req}")

    canonical_csv_sha = sha256_file(CANONICAL_CSV)
    canonical_step0_sha = sha256_file(CANONICAL_STEP0_CSV)
    canonical_comp_sha = sha256_file(CANONICAL_COMP_CSV)
    canonical_dash_sha = sha256_file(CANONICAL_DASHBOARD)
    builder_dash_sha = sha256_file(BUILDER_DASHBOARD)
    if canonical_csv_sha != EXPECTED_CLEANED_CSV_SHA256:
        raise SystemExit(f"Canonical CSV SHA changed! {canonical_csv_sha} != {EXPECTED_CLEANED_CSV_SHA256}")
    if canonical_step0_sha != EXPECTED_STEP0_CSV_SHA256:
        raise SystemExit(f"Canonical Step-0 CSV SHA changed! {canonical_step0_sha} != {EXPECTED_STEP0_CSV_SHA256}")
    if canonical_comp_sha != EXPECTED_COMP_CSV_SHA256:
        raise SystemExit(f"Canonical Component CSV SHA changed! {canonical_comp_sha} != {EXPECTED_COMP_CSV_SHA256}")
    if canonical_dash_sha != EXPECTED_DASHBOARD_SHA256 or builder_dash_sha != EXPECTED_DASHBOARD_SHA256:
        raise SystemExit(
            f"Reporting dashboard.html SHA changed! reporting={canonical_dash_sha}, builder={builder_dash_sha}, expected={EXPECTED_DASHBOARD_SHA256}"
        )

    rerun_csv_sha = sha256_file(rerun_csv)
    patch_report = json.loads((patch_out_dir / "patch_report.json").read_text(encoding="utf-8"))
    if patch_report.get("official_settlement") is not False:
        raise SystemExit("patch_report.json official_settlement is not False")
    patch_csv_path = patch_out_dir / "per_case_accuracy_tokens.csv"
    patch_csv_sha = sha256_file(patch_csv_path) if patch_csv_path.is_file() else str(patch_report["recovered_csv_sha256"])
    rerun_step0_sha = sha256_file(rerun_step0_csv)

    if rerun_csv_sha != EXPECTED_CLEANED_CSV_SHA256:
        raise SystemExit(
            f"build_case_table.py rerun CSV SHA mismatch: {rerun_csv_sha} != {EXPECTED_CLEANED_CSV_SHA256}"
        )
    if patch_csv_sha != EXPECTED_CLEANED_CSV_SHA256:
        raise SystemExit(
            f"patch_per_case_csv.py rerun CSV SHA mismatch: {patch_csv_sha} != {EXPECTED_CLEANED_CSV_SHA256}"
        )
    if rerun_step0_sha != EXPECTED_STEP0_CSV_SHA256:
        raise SystemExit(
            f"build_case_table.py rerun Step-0 CSV SHA mismatch: {rerun_step0_sha} != {EXPECTED_STEP0_CSV_SHA256}"
        )

    # Verify offline eval-out merged result & BFCL score file SHAs
    eval_out_sha_checks = {}
    for rel, exp_sha in EXPECTED_EVAL_OUT_SHAS.items():
        p = rerun_eval_out / rel
        if not p.is_file():
            raise SystemExit(f"Missing offline eval-out file: {p}")
        got_sha = sha256_file(p)
        if got_sha != exp_sha:
            raise SystemExit(f"Offline eval-out SHA mismatch on {rel}: {got_sha} != {exp_sha}")
        eval_out_sha_checks[rel] = {"sha256": got_sha, "matches_committed_eval_out": True}

    eval_summary = json.loads((rerun_eval_out / "evaluate_summary.json").read_text(encoding="utf-8"))
    if eval_summary.get("official_settlement") is not False or eval_summary.get("ok") is not True:
        raise SystemExit(f"Invalid rerun evaluate_summary.json: {eval_summary}")

    # Verify four named multi-session scoring slots & zero prerequisite leakage in rerun CSV
    with rerun_csv.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if len(rows) != 6254:
        raise SystemExit(f"Expected 6,254 rows in rerun CSV, got {len(rows)}")

    idx = {(r["thinking_mode"], r["case_id"]): r for r in rows}
    four_slots_verified = {}
    for (mode, cid, arm), exp in EXPECTED_FOUR_SLOTS.items():
        r = idx[(mode, cid)]
        got = {
            "prompt_tokens": int(r[f"prompt_tokens_{arm}"]),
            "output_tokens": int(r[f"output_tokens_{arm}"]),
            "total_tokens": int(r[f"total_tokens_{arm}"]),
            "bills": int(r[f"bills_{arm}"]),
            "correct": int(r[f"correct_{arm}"]),
        }
        if got != exp:
            raise SystemExit(f"Four-slot mismatch on {(mode, cid, arm)}: got {got} != expected {exp}")
        four_slots_verified[f"{mode}|{cid}|{arm}"] = {**got, "matches_cleaned": True}

    # Verify derived stat_tests.py CSVs & dashboard_data.json against raw-data/packet_manifest.json
    manifest = json.loads(CANONICAL_MANIFEST.read_text(encoding="utf-8"))
    expected_raw_shas = {
        Path(item["path"]).name: item["sha256"]
        for item in manifest["files"]
    }
    stat_table_comparisons = {}
    for fname in (
        "accuracy_pairwise_tests.csv",
        "token_pairwise_tests.csv",
        "s_vs_u_15pct_tests.csv",
        "s_vs_u_prompt_token_tests.csv",
        "independence_tokens.csv",
        "independence_accuracy.csv",
        "xfire_strata_accuracy_tests.csv",
        "xfire_strata_token_tests.csv",
        "xfire_summary_by_set.csv",
    ):
        p = stat_out_dir / fname
        if not p.is_file():
            raise SystemExit(f"Missing rerun stat_tests output: {p}")
        got_sha = sha256_file(p)
        exp_sha = expected_raw_shas[fname]
        if got_sha != exp_sha:
            raise SystemExit(f"Derived stat table SHA mismatch on {fname}: {got_sha} != {exp_sha}")
        stat_table_comparisons[fname] = {"sha256": got_sha, "matches_canonical_raw_data": True}

    verifier_mod = load_module("verify_stat_tests", VERIFY_STAT_TESTS_PY)
    with tempfile.TemporaryDirectory() as td:
        verify_stage = Path(td)
        shutil.copy2(rerun_csv, verify_stage / "per_case_accuracy_tokens.csv")
        shutil.copy2(rerun_step0_csv, verify_stage / "per_case_step0_pre_payload_tokens.csv")
        for fname in stat_table_comparisons:
            shutil.copy2(stat_out_dir / fname, verify_stage / fname)
        verify_res = verifier_mod.verify_directory(
            data_dir=verify_stage,
            retry_dir=RETRY_SCORE_DIR,
            eval_out_dir=rerun_eval_out,
            out_json=rerun_dir / "verify_stat_tests_rerun.json",
        )

    summary = {
        "official_settlement": False,
        "verification_date": "2026-12-12",
        "branch": "agy/carbon-fix-eval-package-2026-12-12",
        "billing_rule": "succeeded_run_only_bfcl_result_sequence_bound_exact_prompt_plus_output",
        "synthetic_regression_tests_passed": True,
        "canonical_comparison": {
            "canonical_cleaned_csv_sha256": canonical_csv_sha,
            "rerun_build_case_table_csv_sha256": rerun_csv_sha,
            "rerun_patch_per_case_csv_sha256": patch_csv_sha,
            "exact_byte_for_byte_csv_match": (
                rerun_csv_sha == canonical_csv_sha == patch_csv_sha == EXPECTED_CLEANED_CSV_SHA256
            ),
            "canonical_step0_csv_sha256": canonical_step0_sha,
            "rerun_step0_csv_sha256": rerun_step0_sha,
            "exact_byte_for_byte_step0_match": rerun_step0_sha == canonical_step0_sha,
            "archived_mixed_delivered_csv_sha256": MIXED_DELIVERED_CSV_SHA256,
            "protected_dashboard_html_sha256": canonical_dash_sha,
            "protected_dashboard_unchanged": canonical_dash_sha == EXPECTED_DASHBOARD_SHA256,
        },
        "four_named_slots_from_rerun": four_slots_verified,
        "offline_eval_out_sha_checks": eval_out_sha_checks,
        "derived_stat_tables_sha_checks": stat_table_comparisons,
        "verify_stat_tests_summary": {
            "checks_total": verify_res["checks_total"],
            "checks_failed": verify_res["checks_failed"],
        },
        "remaining_mismatches": 0,
    }
    out_summary_path = rerun_dir / "package_fix_verification.json"
    out_summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Full offline rerun verification PASSED ({verify_res['checks_total']} checks, 0 mismatches) -> {out_summary_path}")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="Run deterministic succeeded-run token binding regression tests and verify offline rerun.")
    ap.add_argument(
        "--verify-rerun",
        action="store_true",
        help="Also verify full 25,016-slot offline rerun outputs under --rerun-dir.",
    )
    ap.add_argument(
        "--rerun-dir",
        type=Path,
        default=HERE,
        help="Directory containing offline rerun artifacts (default: package-fix-2026-12-12).",
    )
    args = ap.parse_args()

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SucceededTokenBindingRegressionTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)

    if args.verify_rerun:
        verify_full_rerun(args.rerun_dir)


if __name__ == "__main__":
    main()
