#!/usr/bin/env python3
"""Bundle tidy CSVs into one JSON for dashboard consumers.

Unofficial; official_settlement = false.
Defaults strictly to worktree studies/consolidated-2026-12-11/raw-data
(never reads or writes /home/box/cos/...).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent
DEFAULT_DATA = REPO_ROOT / "studies" / "consolidated-2026-12-11" / "raw-data"

FILES = {
    "per_case": "per_case_accuracy_tokens.csv",
    "accuracy_pairwise_tests": "accuracy_pairwise_tests.csv",
    "token_pairwise_tests": "token_pairwise_tests.csv",
    "s_vs_u_15pct_tests": "s_vs_u_15pct_tests.csv",
    "s_vs_u_prompt_token_tests": "s_vs_u_prompt_token_tests.csv",
    "independence_tokens": "independence_tokens.csv",
    "independence_accuracy": "independence_accuracy.csv",
    "xfire_summary_by_set": "xfire_summary_by_set.csv",
    "xfire_strata_accuracy_tests": "xfire_strata_accuracy_tests.csv",
    "xfire_strata_token_tests": "xfire_strata_token_tests.csv",
}


def clean(v):
    if isinstance(v, float) and pd.isna(v):
        return None
    if isinstance(v, str) and v.lower() == "false":
        return False
    return v


def build_bundle(data_dir: Path = DEFAULT_DATA, out_json: Path | None = None, source_prefix: str = "raw-data") -> Path:
    out = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "billing_rule": "succeeded_run_only_exact_prompt_plus_output_no_cost_no_cache_adjustment",
        "prng_seeding": "length_prefixed_sha256_seed_20261204",
        "description": (
            "Recovered unofficial post-retry on/off statistical tests for Jacky's tool-compression study "
            "(succeeded-run tokens only; collision-free SHA-256 PRNG seed). "
            "thinking_mode separates thinking-on and thinking-off; never mix them."
        ),
        "sign_convention": (
            "Token savings > 0 means arm A used fewer tokens than arm B (ratio of cohort means, 1 - sum(T_A)/sum(T_B)). "
            "Accuracy delta_pp = A minus B in percentage points."
        ),
        "datasets": {},
    }
    for key, fn in FILES.items():
        df = pd.read_csv(data_dir / fn)
        recs = [{k: clean(v) for k, v in r.items()} for r in df.to_dict(orient="records")]
        out["datasets"][key] = {
            "source_csv": f"{source_prefix}/{fn}",
            "rows": len(recs),
            "columns": list(df.columns),
            "records": recs,
        }
    dest = out_json if out_json is not None else (data_dir / "dashboard_data.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=None, default=str), encoding="utf-8")
    print("wrote", dest)
    return dest


def main() -> None:
    ap = argparse.ArgumentParser(description="Bundle tidy CSVs into dashboard_data.json.")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args()
    build_bundle(data_dir=args.data_dir, out_json=args.out_json)


if __name__ == "__main__":
    main()
