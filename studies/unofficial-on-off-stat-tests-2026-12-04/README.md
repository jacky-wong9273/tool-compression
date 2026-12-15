# Reusable Scoring, Succeeded-Run Token Binding & Statistical Test Builders

`official_settlement = false`. Unofficial study package; **not** official and **not** READY.

## Overview

This directory holds the hardened offline table-building, statistical-testing, and verification scripts for the 14-set BFCL v4 thinking-on / thinking-off study (`3,127` scoring cases per mode, `6,254` rows, `25,016` scoring slots, `0` unfinished slots).

All pre-retry mixed-token data tables from 4 December 2026 (`data/per_case_accuracy_tokens.csv` SHA `6ec92559…`, mixed dashboard `771021dd…`, `SETTLEMENT.md`, `REPORT.md`, `CONSOLIDATED-OFFICIAL-RESULTS.md`, and `build_dashboard_html.py`) have been removed from this reporting tree and preserved on reference-only local branch `agy/reference-mixed-token-intermediaries-2026-12-12`.

## Entry Points (`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/`)

1. **`scripts/build_case_table.py`** — Builds `per_case_accuracy_tokens.csv` (`90cb5c30…`) and optional `per_case_step0_pre_payload_tokens.csv` (`0ab8961c…`).
   - Binds every finished `(thinking_mode, case_id, arm)` scoring slot strictly to the single `(source_rank, session)` in `bills.jsonl` whose step-by-step `(prompt_tokens, output_tokens)` sequence matches `BFCL_v4_<category>_result.json` (`0` cross-session failed/interrupted trial summing; `0` prerequisite leakage; exact `prompt_tokens + output_tokens`, no USD or cache-hit adjustment; fail-fast if retry overlay is incomplete).
2. **`scripts/stat_tests.py`** — Runs pairwise McNemar accuracy tests, token-saving sign-flip permutation and case-bootstrap tests, 4-arm multiplicative independence tests, and X-fire strata summaries using collision-free length-prefixed `hashlib.sha256` PRNG seeding (`SEED = 20261204`, `B = 10,000`).
3. **`scripts/verify_stat_tests.py`** — Independently recomputes all `25,016` scoring slots from raw `bills.jsonl` and BFCL `*_result.json` / `*_score.json` ledgers, rejects any mixed-session or additive-retry contamination, and exits non-zero on any check failure.
4. **`scripts/build_dashboard_data.py` & `scripts/make_report.py`** — Build tidy JSON and Markdown summaries under `--data-dir` (defaulting to `studies/consolidated-2026-12-11/raw-data/`).

## Companion Builders & Reporting Hub

- **Token component CSV & reporting dashboard builders:** `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/{build_token_components_csv.py, build_reaudit_split_dashboard.py, verify_reaudit_split_dashboard.py}`
- **Retry-39 result merger & CSV patcher:** `studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/{build_eval_out.py, patch_per_case_csv.py}`
- **Offline regression & rerun verifier:** `studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py`
- **Unified offline reproduction & verification runner:** `reporting/reproduce_and_verify.py`
- **Accepted study report (`80a3ceb8…` PDF, `e25fb9a9…` LaTeX), reporting dashboard (`485d0050…`) & documentation:** `reporting/report/tool-compression-report.pdf`, `reporting/report/tool-compression-report.tex`, `reporting/dashboard.html`, `reporting/RESEARCH_DOCUMENTATION.md`, `reporting/TECHNICAL_DOCUMENTATION.md`, `reporting/HOW_TO_REPRODUCE.md`, `reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md`, `reporting/DOCS_REVIEW_NOTES.md`, `reporting/DASHBOARD_PERSPECTIVES_AUDIT.md`, `reporting/INDEPENDENCE_PAGE_AUDIT.md`, `reporting/SUMMARY_ROW_REMOVAL_AUDIT.md`, and `reporting/SET_N_LABELS_AUDIT.md`
