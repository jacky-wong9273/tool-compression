# Reporting Repository Cleanup Report (`REPORTING_CLEANUP.md`)

- **Date:** `2026-12-13`
- **Candidate Branch:** `agy/carbon-reporting-cleanup-main-2026-12-13` (branched from `37e561a77ed683ca0bb669535d973865598955c0`)
- **Worktree:** `/workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13`
- **Governance & Settlement Status:** `official_settlement = false` across all files, CSV rows, JSON packets, scripts, and documentation (cleaned and organized for reporting; **not** Evaluation Protocol v1.1 settlement and **not** a readiness claim).
- **Branch & Push Boundaries Verified:**
  - `main` was **not** checked out, committed to, merged into, or rewritten, and remains at `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`.
  - Reference-only archive branch `agy/reference-mixed-token-intermediaries-2026-12-12` was **not** deleted or rewritten, and remains at `4a656a2bf59988596b14cc02b659f17e303b4b51`.
  - **Nothing pushed, nothing merged, no PR opened, `pr_open.sh` not run.** `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`.
  - Strictly offline execution: `0` live provider calls, `0` evaluation flies started/stopped/resumed, `0` credentials read or printed.

---

## 1. What Is Included & Stable Reporting Paths

| Deliverable Category | Stable Path(s) | Purpose |
|---|---|---|
| **Reporting Dashboard** | [`reporting/dashboard.html`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/reporting/dashboard.html) *(byte-identical mirror of [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html))* | Self-contained token-split previous-style reporting dashboard (`14` sets, `U/S/X/SX`, `Summary \| Thresholds`, `Pre-payload \| Total`, raw token split & component tests). |
| **Research Documentation** | [`reporting/RESEARCH_DOCUMENTATION.md`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/reporting/RESEARCH_DOCUMENTATION.md) | Study objective, `U/S/X/SX` arms, 14 BFCL v4 sets (`3,127` cases/mode), hypotheses, same-ground rule, succeeded-run token counting, and complete reported figures. |
| **Technical Documentation** | [`reporting/TECHNICAL_DOCUMENTATION.md`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/reporting/TECHNICAL_DOCUMENTATION.md) | Scoring pipeline, BFCL token-sequence succeeded-session binding, token components (`thinking-off` `null -> 0` proof), pairing, statistical formulas, PRNG seeds (`SEED = 20261204`), and `NA` rules. |
| **How-To Documentation** | [`reporting/HOW_TO_REPRODUCE.md`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/reporting/HOW_TO_REPRODUCE.md) | Offline, zero-cost commands and file paths to verify and reproduce all per-case CSVs, statistical test tables, and `dashboard.html` byte-for-byte. |
| **Run Results (Per-Case & Derived Tables)** | [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv)<br>[`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv)<br>[`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv)<br>+ derived tidy test CSVs in [`studies/consolidated-2026-12-11/raw-data/`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/raw-data) & scored retry-39 outputs in [`studies/consolidated-2026-12-11/retry-score-2026-12-11/`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/retry-score-2026-12-11) | Recovered succeeded-run per-case results (`6,254` rows, `25,016` scoring slots, `0` unfinished), companion Step-0 and component split CSVs, offline-scored retry-39 outputs, and external trace index [`TRACES_INDEX.md`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/TRACES_INDEX.md). |
| **Reusable Package & Verifiers** | [`reporting/reproduce_and_verify.py`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/reporting/reproduce_and_verify.py)<br>[`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/unofficial-on-off-stat-tests-2026-12-04/scripts)<br>[`studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts)<br>[`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts)<br>[`studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py)<br>[`studies/consolidated-2026-12-11/dashboards/pvalue-audit-token-split-2026-12-12/audit_pvalues_token_split.py`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/dashboards/pvalue-audit-token-split-2026-12-12/audit_pvalues_token_split.py) | Hardened succeeded-session-bound evaluation, table building, component extraction, statistical testing, dashboard generation, negative-injection regression testing, and headless-Chrome DOM / p-value auditing. |
| **Repository Entry** | [`README.md`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/README.md) | Root entry linking results, dashboard, reusable package, and documentation (`official_settlement = false`). |

---

## 2. SHA-256 Integrity Ledger (Before & After Cleanup)

All canonical CSVs and the reporting dashboard were hashed before cleanup and re-verified after all removals, edits, and scratch reproduction checks completed (`0` bytes altered on any canonical dataset or on `dashboard.html`):

| Artifact | Path | SHA-256 Before Cleanup | SHA-256 After Cleanup | Status |
|---|---|---|---|---|
| **Canonical per-case CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **UNCHANGED** |
| **Step-0 pre-payload CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **UNCHANGED** |
| **Token component split CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv` | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | **UNCHANGED** |
| **Reporting dashboard (builder path)** | `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` | `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d` | `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d` | **UNCHANGED** |
| **Reporting dashboard (stable copy)** | `reporting/dashboard.html` | *(copied from above)* | `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d` | **BYTE-IDENTICAL** |

**Note on `REAUDIT_REPORT.md` prose-only typo corrections:** As noted in `PVALUE_AUDIT.md`, two manual prose numbers in [`REAUDIT_REPORT.md`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md) were corrected during this cleanup to match the exact stored CSV and `#packet` figures (`§3.3` bootstrap draw count `7,513` → `7,499` [`2,501` zero-control draws] on `on | live_parallel | S vs U | reasoning`, and `§6.1–§6.2` `Pre-payload` token sums updated to the exact stored `9,355,187 / 6,802,979` and `8,143,706 / 5,903,539` sums). **No byte or number in `dashboard.html` was modified.**

---

## 3. Files Removed Inside This Candidate Branch (vs. Base `37e561a`)

To ensure no mixed-token, pre-retry, mid-fly, or superseded dashboard file remains in the reporting tree, **54 tracked files** were removed (`git rm`) from base commit `37e561a` (all pre-retry/mixed/additive intermediaries remain preserved on `agy/reference-mixed-token-intermediaries-2026-12-12`, and superseded pre-token-split dashboards remain preserved on `agy/carbon-dashboard-audit-recovered-2026-12-12`):

1. **4 Dec pre-retry mixed-figure acceptance note & legacy dashboard shell (`4` files removed):**
   - `studies/unofficial-on-off-stat-tests-2026-12-04/SETTLEMENT.md` (quoted pre-retry `16.50%`, `14.87%`, `12,913 / 12,952`, `39` skips, `3,096` complete-case N, and `30` `memory_rec_sum` skips as results).
   - `studies/unofficial-on-off-stat-tests-2026-12-04/build_dashboard_html.py` and `dashboard_src/{app.js, dash.css}` (legacy 4 Dec dashboard shell including removed `S vs 15% reduction` tab and targeting removed `data/dashboard_data.json`).
2. **11 Dec pre-retry / mixed-token working notes, mid-fly snapshots & ideation proposals (`28` files removed):**
   - `studies/consolidated-2026-12-11/CONSOLIDATED.md` (11 Dec working diary containing pre-retry CSV `6ec92559…`, `31` unfinished slots, `125/155` `memory_rec_sum`, mixed-token `+9.4% | +10.0k | +5.7%`, and superseded `recreated/dashboard.html`).
   - `studies/consolidated-2026-12-11/long-context-carbon/{REVIEW.md, TASK.md, generate_supporting_tables.py, tables/*.csv}` (`6` files; `REVIEW.md` presented full 14-set and multi-turn tables computed from pre-retry mixed CSV `6ec92559…`, and `tables/` held pre-lock candidate layout options).
   - `studies/consolidated-2026-12-11/unfinished/{INVENTORY.md, csv_unfinished_slots.json, missing_slots.txt, thinking-off-session-11.stdout.log}` (`4` files; pre-retry `31`-unfinished-slot inventory from `6ec92559…`).
   - `studies/consolidated-2026-12-11/fly-status/**` (`13` files; 1–2 Dec 2026 mid-run incomplete polling snapshots with `10,694` finished slots and running USD cuts).
   - `studies/consolidated-2026-12-11/retry-prep/{RETRY_PREP.md, prepare_report.json, dry_continue.py, prepare_retry39.py, run_retry39.py}` (`5` files; pre-retry `125/155` dry-plan note and Windows IT-191 live-retry launcher scripts).
3. **Transition-only pre-recovery audit & diff ledgers (`12` files removed):**
   - `studies/consolidated-2026-12-11/process-audit-2026-12-12/**` (`4` files; pre-recovery audit against mixed CSV `ab43ea20…` and `6cd4b9fb…`, preserved on `agy/reference-mixed-token-intermediaries-2026-12-12`).
   - `studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/**` (`8` files; transition diff ledgers targeting superseded `recreated/dashboard.html` `36a29b82…`, preserved on `agy/carbon-recover-succeeded-tokens-2026-12-12`).
4. **Superseded pre-token-split dashboards (`10` files removed):**
   - `studies/consolidated-2026-12-11/dashboards/recreated/{dashboard.html [36a29b82…], AUDIT.md, METHODS.md, scripts/*}` (`6` files; superseded pre-reaudit dashboard lacking raw token component splits).
   - `studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/{dashboard.html [2690833d…], DASHBOARD_AUDIT.md, scripts/*}` (`4` files; superseded pre-token-split dashboard lacking raw token component splits).

*(The untracked launcher prompt file `CARBON_REPORTING_CLEANUP_PROMPT.md` in the worktree root was also removed prior to committing.)*

---

## 4. Files on Current `main` (`d6be196`) Replaced or Removed When This Candidate Is Applied to `main`

Current `main` (`d6be1969a114c460a09f2d8a9d8f9cc6a868b046`) contains the 4 Dec pre-retry mixed packet under `studies/unofficial-on-off-stat-tests-2026-12-04/`. Applying this candidate branch to `main` later would perform the following replacements relative to `main`:

1. **Removed from `main` (`20` pre-retry mixed-token files under `studies/unofficial-on-off-stat-tests-2026-12-04/`):**
   - `data/per_case_accuracy_tokens.csv` (`SHA-256: 6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` — `31` unfinished slots and `3` mixed failed-session `thinking-off` slots)
   - `data/{accuracy_pairwise_tests.csv, token_pairwise_tests.csv, s_vs_u_15pct_tests.csv, s_vs_u_prompt_token_tests.csv, independence_accuracy.csv, independence_tokens.csv, xfire_strata_accuracy_tests.csv, xfire_strata_token_tests.csv, xfire_summary_by_set.csv, dashboard_data.json}` (`10` derived pre-retry mixed tables)
   - `dashboard.html` (`SHA-256: 771021ddf61f8e70ac7ac52f0cdd7fdae17bc795a95a20ac42b236dda974f6cc` — 4 Dec pre-retry mixed dashboard), `build_dashboard_html.py`, and `dashboard_src/{app.js, dash.css}`
   - `REPORT.md`, `CONSOLIDATED-OFFICIAL-RESULTS.md`, `SETTLEMENT.md`, `packet_manifest.json`, and `verify_result.json`
2. **Updated in place relative to `main` (`8` files):**
   - `README.md` (updated repository entry pointing to `reporting/`, cleaned `studies/consolidated-2026-12-11/`, and the hardened reusable package, with `official_settlement = false`)
   - `.gitignore` (allows tracked `studies/consolidated-2026-12-11/**`)
   - `studies/unofficial-on-off-stat-tests-2026-12-04/README.md` and `scripts/{build_case_table.py, stat_tests.py, verify_stat_tests.py, build_dashboard_data.py, make_report.py}` (hardened with BFCL token-sequence succeeded-session binding, fail-fast retry overlay checks, and length-prefixed SHA-256 PRNG seeding)
3. **Added relative to `main`:**
   - `REPORTING_CLEANUP.md`
   - `reporting/{dashboard.html, RESEARCH_DOCUMENTATION.md, TECHNICAL_DOCUMENTATION.md, HOW_TO_REPRODUCE.md, reproduce_and_verify.py}`
   - Cleaned `studies/consolidated-2026-12-11/{TRACES_INDEX.md, raw-data/*, retry-score-2026-12-11/**, package-fix-2026-12-12/**, dashboards/reaudit-token-split-2026-12-12/**, dashboards/pvalue-audit-token-split-2026-12-12/**}`

---

## 5. Verification Summary

1. **Completeness & zero unfinished slots:** `6,254` rows (`3,127` scoring cases × `2` modes across `14` sets) × `4` arms = `25,016` scoring slots; **`0` unfinished scoring slots** (`finished_U = finished_S = finished_X = finished_SX = 1` on all `6,254` rows) and **`0` prerequisite rows/tokens** in scored tables.
2. **Four `thinking-off` multi-session succeeded-run check values verified in `per_case_accuracy_tokens.csv` (`90cb5c30…`) and `per_case_token_components.csv` (`ba5d3fc2…`):**
   - `multi_turn_miss_func_178` `SX`: **`68,900` total tokens / `13` bills** (`66,195` input + `0` reasoning + `2,705` sole/consolidated output)
   - `multi_turn_miss_param_178` `SX`: **`71,606` total tokens / `15` bills** (`69,963` input + `0` reasoning + `1,643` sole/consolidated output)
   - `multi_turn_long_context_67` `SX`: **`104,328` total tokens / `13` bills** (`103,278` input + `0` reasoning + `1,050` sole/consolidated output)
   - `multi_turn_long_context_69` `S`: **`77,096` total tokens / `11` bills** (`76,300` input + `0` reasoning + `796` sole/consolidated output)
3. **Absence of mixed/pre-retry/superseded files:** Whole-tree SHA-256 and HTML scan confirms **zero** copies of pre-retry CSV `6ec92559…`, 4 Dec mixed dashboard `771021dd…`, post-retry mixed CSV `ab43ea20…`, pre-recovery dashboard `6cd4b9fb…`, rejected additive CSV `40af98cf…`, or superseded dashboards `36a29b82…` / `2690833d…` exist anywhere in this branch. Every `.html` file in the repository (`reporting/dashboard.html` and `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`) has SHA-256 `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d`.
4. **Offline reproduction, regression & DOM/p-value audits:**
   - `python3 reporting/reproduce_and_verify.py --reproduce-scratch`: **PASS** (`100%` byte-for-byte SHA-256 reproduction of all 3 per-case CSVs, all 9 statistical tables, `603 / 603` `verify_stat_tests.py` checks, `7 / 7` negative-injection unit tests, and `dashboard.html`).
   - `verify_reaudit_split_dashboard.py` (`342` headless-Chrome DOM states, `216,528` cells) & `audit_pvalues_token_split.py` (`558` DOM states, `309,264` cells, `B = 100,000` fresh-seed MC check): **PASS (`0` mismatches)**.
   - `PYTHONPATH=src python3 -m tool_compression manifest`, `inspect-suffix`, and `groups`: **PASS**.
