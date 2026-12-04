"""Bundle tidy CSVs into one JSON for a later dashboard. Unofficial; official_settlement = false."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

HERE = Path("/home/box/cos/unofficial-on-off-stat-tests-2026-12-04")
DATA = HERE / "data"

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


def main():
    out = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "description": "Unofficial on/off statistical tests for Jacky's tool-compression study. "
                       "thinking_mode separates thinking-on and thinking-off; never mix them.",
        "sign_convention": "Token savings > 0 means arm A used fewer tokens than arm B (ratio of cohort means, 1 - sum(T_A)/sum(T_B)). "
                           "Accuracy delta_pp = A minus B in percentage points.",
        "datasets": {},
    }
    for key, fn in FILES.items():
        df = pd.read_csv(DATA / fn)
        recs = [{k: clean(v) for k, v in r.items()} for r in df.to_dict(orient="records")]
        out["datasets"][key] = {"source_csv": f"data/{fn}", "rows": len(recs), "columns": list(df.columns), "records": recs}
    (DATA / "dashboard_data.json").write_text(json.dumps(out, indent=None, default=str))
    print("wrote", DATA / "dashboard_data.json")


if __name__ == "__main__":
    main()
