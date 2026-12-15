#!/usr/bin/env python3
"""Offline reproduction and verification entry point for the cleaned reporting tree.

official_settlement = false everywhere (unofficial study reporting; not official, not READY).
Zero paid provider calls, zero network calls, zero evaluation flies started/resumed/stopped.

Modes:
  1. Default (`python3 reporting/reproduce_and_verify.py`):
     Verifies SHA-256 digests of the canonical CSVs and reporting dashboard, checks 0 unfinished
     scoring slots across 6,254 rows (25,016 slots), verifies the 4 thinking-off succeeded-run
     multi-session slots, checks component token additivity, verifies official_settlement == false,
     confirms zero pre-retry / mixed-token result files exist in the tree, and runs the 7 synthetic
     negative-injection token-binding regression tests.
  2. Full offline scratch reproduction (`python3 reporting/reproduce_and_verify.py --reproduce-scratch`):
     Runs the reusable table builders, component extractor, statistical test suite, independent
     25,016-slot bill/score verifier, and reporting dashboard builder into an isolated temporary
     directory (using the read-only local bill ledgers and offline-scored retry39 eval-out), and
     verifies byte-for-byte SHA-256 equality with all committed reporting artifacts.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
STUDY_DIR = REPO_ROOT / "studies" / "consolidated-2026-12-11"
RAW_DIR = STUDY_DIR / "raw-data"

CANONICAL_ACC_TOK_CSV = RAW_DIR / "per_case_accuracy_tokens.csv"
CANONICAL_STEP0_CSV = RAW_DIR / "per_case_step0_pre_payload_tokens.csv"
CANONICAL_COMP_CSV = RAW_DIR / "per_case_token_components.csv"
CANONICAL_MANIFEST = RAW_DIR / "packet_manifest.json"

REPORTING_DASHBOARD = REPO_ROOT / "reporting" / "dashboard.html"
BUILDER_DASHBOARD = STUDY_DIR / "dashboards" / "reaudit-token-split-2026-12-12" / "dashboard.html"

BUILD_CASE_TABLE_PY = REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "build_case_table.py"
STAT_TESTS_PY = REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "stat_tests.py"
VERIFY_STAT_TESTS_PY = REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "verify_stat_tests.py"
BUILD_COMP_CSV_PY = STUDY_DIR / "dashboards" / "reaudit-token-split-2026-12-12" / "scripts" / "build_token_components_csv.py"
BUILD_DASHBOARD_PY = STUDY_DIR / "dashboards" / "reaudit-token-split-2026-12-12" / "scripts" / "build_reaudit_split_dashboard.py"
REGRESSION_SUITE_PY = STUDY_DIR / "package-fix-2026-12-12" / "verify_succeeded_token_binding.py"

EXPECTED_SHAS = {
    "per_case_accuracy_tokens.csv": "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f",
    "per_case_step0_pre_payload_tokens.csv": "0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6",
    "per_case_token_components.csv": "ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db",
    "dashboard.html": "485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38",
}

FORBIDDEN_ARTIFACT_SHAS = {
    "6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54": "4 Dec pre-retry mixed CSV",
    "771021ddf61f8e70ac7ac52f0cdd7fdae17bc795a95a20ac42b236dda974f6cc": "4 Dec pre-retry mixed dashboard",
    "ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b": "11 Dec post-retry mixed-session CSV",
    "6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67": "11 Dec pre-recovery mixed dashboard",
    "40af98cf233a9955b3b267ce24b89a5e90b214f263a625198151afd8199f7e04": "Rejected additive-retry CSV",
    "36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd": "Superseded pre-reaudit dashboard",
    "2690833d1b998ca6aca96224ebbfca510fa90b059be6658f9aa52e7f0161af99": "Superseded pre-token-split dashboard",
    "709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d": "Superseded 12 Dec combined token-split dashboard",
    "e68593ea3d2c17d8288f0bc9d53c2e9e368876b7b949f9eeea9ec55de6210ed2": "Superseded intermediate split dashboard with Overview/Independence",
    "7425d66cf8c6bf13861a2da53396f459a632a66be4882e4f3d8007dc18f0d179": "Superseded temporary summary-row dashboard",
    "6b48f7bc66f571273b9d5d2fd41df3277979fade90da3772d0c55547912db991": "Superseded pre-set-n-labels perspectives dashboard",
    "ed53d4d163abadc8247256c03a517482a3e4ed5bda1a71197af14374bf89b2f7": "Superseded pre-independence-page perspectives dashboard",
}

EXPECTED_FOUR_SLOTS = {
    ("off", "multi_turn_miss_func_178", "SX"): (66195, 2705, 68900, 13),
    ("off", "multi_turn_miss_param_178", "SX"): (69963, 1643, 71606, 15),
    ("off", "multi_turn_long_context_67", "SX"): (103278, 1050, 104328, 13),
    ("off", "multi_turn_long_context_69", "S"): (76300, 796, 77096, 11),
}

ARMS = ("U", "S", "X", "SX")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: list[str]) -> None:
    res = subprocess.run(cmd, cwd=REPO_ROOT, text=True, capture_output=True)
    if res.returncode != 0:
        sys.stderr.write(res.stdout)
        sys.stderr.write(res.stderr)
        raise SystemExit(f"Command failed (exit {res.returncode}): {' '.join(cmd)}")


def verify_committed_artifacts() -> dict:
    checks = {
        "per_case_accuracy_tokens.csv": sha256_file(CANONICAL_ACC_TOK_CSV),
        "per_case_step0_pre_payload_tokens.csv": sha256_file(CANONICAL_STEP0_CSV),
        "per_case_token_components.csv": sha256_file(CANONICAL_COMP_CSV),
        "reporting/dashboard.html": sha256_file(REPORTING_DASHBOARD),
        "builder/dashboard.html": sha256_file(BUILDER_DASHBOARD),
    }
    assert checks["per_case_accuracy_tokens.csv"] == EXPECTED_SHAS["per_case_accuracy_tokens.csv"]
    assert checks["per_case_step0_pre_payload_tokens.csv"] == EXPECTED_SHAS["per_case_step0_pre_payload_tokens.csv"]
    assert checks["per_case_token_components.csv"] == EXPECTED_SHAS["per_case_token_components.csv"]
    assert checks["reporting/dashboard.html"] == EXPECTED_SHAS["dashboard.html"]
    assert checks["builder/dashboard.html"] == EXPECTED_SHAS["dashboard.html"]

    # Scan entire repository for any forbidden mixed/pre-retry/superseded artifact content hashes or leftover prompts
    for p in sorted(REPO_ROOT.rglob("*")):
        if not p.is_file() or ".git" in p.parts:
            continue
        if p.name.endswith("_PROMPT.md"):
            raise SystemExit(f"Leftover launcher prompt file found at {p.relative_to(REPO_ROOT)}")
        digest = sha256_file(p)
        if digest in FORBIDDEN_ARTIFACT_SHAS:
            raise SystemExit(
                f"Forbidden artifact found at {p.relative_to(REPO_ROOT)}: {FORBIDDEN_ARTIFACT_SHAS[digest]} ({digest})"
            )
        if p.suffix == ".html" and digest != EXPECTED_SHAS["dashboard.html"]:
            raise SystemExit(
                f"Unexpected non-canonical HTML dashboard at {p.relative_to(REPO_ROOT)}: {digest}"
            )

    # Check 6,254 rows, 0 unfinished slots, official_settlement=false, and 4 succeeded-run slots
    with CANONICAL_ACC_TOK_CSV.open(encoding="utf-8", newline="") as fh:
        acc_rows = list(csv.DictReader(fh))
    with CANONICAL_COMP_CSV.open(encoding="utf-8", newline="") as fh:
        comp_rows = list(csv.DictReader(fh))
    assert len(acc_rows) == 6254, f"Expected 6,254 rows, got {len(acc_rows)}"
    assert len(comp_rows) == 6254, f"Expected 6,254 component rows, got {len(comp_rows)}"

    unfinished = 0
    row_by_key = {}
    for r, cr in zip(acc_rows, comp_rows):
        assert r["official_settlement"].lower() == "false"
        assert cr["official_settlement"].lower() == "false"
        assert "_prereq_" not in r["case_id"]
        assert (r["thinking_mode"], r["case_id"]) == (cr["thinking_mode"], cr["case_id"])
        row_by_key[(r["thinking_mode"], r["case_id"])] = r
        for arm in ARMS:
            if int(r[f"finished_{arm}"]) != 1:
                unfinished += 1
            inp = int(cr[f"input_tokens_{arm}"])
            reas = int(cr[f"reasoning_tokens_{arm}"])
            sole = int(cr[f"sole_output_tokens_{arm}"])
            cons = int(cr[f"consolidated_output_tokens_{arm}"])
            tot = int(cr[f"total_tokens_{arm}"])
            assert inp == int(r[f"prompt_tokens_{arm}"])
            assert cons == int(r[f"output_tokens_{arm}"])
            assert sole + reas == cons
            assert inp + cons == tot
            if r["thinking_mode"] == "off":
                assert reas == 0
    assert unfinished == 0, f"Expected 0 unfinished slots, got {unfinished}"

    four_slots = {}
    for (mode, cid, arm), exp_tuple in EXPECTED_FOUR_SLOTS.items():
        r = row_by_key[(mode, cid)]
        got_tuple = (
            int(r[f"prompt_tokens_{arm}"]),
            int(r[f"output_tokens_{arm}"]),
            int(r[f"total_tokens_{arm}"]),
            int(r[f"bills_{arm}"]),
        )
        assert got_tuple == exp_tuple, f"Slot {(mode, cid, arm)} mismatch: {got_tuple} != {exp_tuple}"
        four_slots[f"{mode}|{cid}|{arm}"] = {
            "prompt_tokens": got_tuple[0],
            "output_tokens": got_tuple[1],
            "total_tokens": got_tuple[2],
            "bills": got_tuple[3],
        }

    # Check dashboard embedded packet official_settlement == false
    html_txt = REPORTING_DASHBOARD.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="packet">(.*?)</script>', html_txt, re.S)
    assert m is not None
    pkt = json.loads(m.group(1))
    assert pkt.get("official_settlement") is False
    for ds in pkt["datasets"].values():
        for rec in ds["records"]:
            assert rec.get("official_settlement") is False

    return {
        "hashes": checks,
        "rows_verified": len(acc_rows),
        "scoring_slots_verified": len(acc_rows) * 4,
        "unfinished_slots": unfinished,
        "four_thinking_off_succeeded_slots": four_slots,
        "official_settlement": False,
    }


def reproduce_in_scratch() -> dict:
    manifest = json.loads(CANONICAL_MANIFEST.read_text(encoding="utf-8"))
    expected_stat_shas = {Path(f["path"]).name: f["sha256"] for f in manifest["files"]}

    with tempfile.TemporaryDirectory(prefix="tc_reporting_repro_") as tmp:
        tdir = Path(tmp)
        acc_csv = tdir / "per_case_accuracy_tokens.csv"
        step0_csv = tdir / "per_case_step0_pre_payload_tokens.csv"
        comp_csv = tdir / "per_case_token_components.csv"
        dash_html = tdir / "dashboard.html"
        verify_json = tdir / "verify_result.json"

        run_cmd([
            sys.executable, str(BUILD_CASE_TABLE_PY),
            "--out-csv", str(acc_csv),
            "--out-step0-csv", str(step0_csv),
        ])
        run_cmd([
            sys.executable, str(BUILD_COMP_CSV_PY),
            "--raw-csv", str(acc_csv),
            "--step0-csv", str(step0_csv),
            "--out-csv", str(comp_csv),
        ])
        run_cmd([
            sys.executable, str(STAT_TESTS_PY),
            "--data-dir", str(tdir),
        ])
        run_cmd([
            sys.executable, str(VERIFY_STAT_TESTS_PY),
            "--data-dir", str(tdir),
            "--out-json", str(verify_json),
        ])
        run_cmd([
            sys.executable, str(BUILD_DASHBOARD_PY),
            "--raw-csv", str(acc_csv),
            "--step0-csv", str(step0_csv),
            "--comp-csv", str(comp_csv),
            "--out-html", str(dash_html),
        ])

        reproduced = {
            "per_case_accuracy_tokens.csv": sha256_file(acc_csv),
            "per_case_step0_pre_payload_tokens.csv": sha256_file(step0_csv),
            "per_case_token_components.csv": sha256_file(comp_csv),
            "dashboard.html": sha256_file(dash_html),
        }
        for k, exp in EXPECTED_SHAS.items():
            assert reproduced[k] == exp, f"Scratch reproduction SHA mismatch on {k}: {reproduced[k]} != {exp}"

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
            got = sha256_file(tdir / fname)
            assert got == expected_stat_shas[fname], f"Derived stat table {fname} SHA mismatch: {got}"

        vres = json.loads(verify_json.read_text(encoding="utf-8"))
        assert vres["checks_failed"] == 0 and vres["official_settlement"] is False
        return {
            "scratch_reproduced_shas": reproduced,
            "verify_stat_tests_checks": vres["checks_total"],
            "all_exact_byte_matches": True,
        }


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify or reproduce offline reporting artifacts and dashboard.")
    ap.add_argument(
        "--reproduce-scratch",
        action="store_true",
        help="Reproduce all per-case CSVs, statistical tables, and dashboard.html in an isolated scratch directory.",
    )
    args = ap.parse_args()

    committed = verify_committed_artifacts()
    run_cmd([sys.executable, str(REGRESSION_SUITE_PY), "--verify-rerun"])

    out = {"committed_verification": committed}
    if args.reproduce_scratch:
        out["scratch_reproduction"] = reproduce_in_scratch()

    # Re-verify committed files remained untouched after all steps
    after = verify_committed_artifacts()
    assert committed["hashes"] == after["hashes"]
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
