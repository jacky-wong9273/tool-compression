# Reporting Tip Cleanup & Readiness Record (`REPORTING_CLEANUP.md`)

- **Date:** `2026-12-13` (updated `2026-12-14` for `Independence` dashboard page restoration; updated `2026-12-15` to index accepted study report `reporting/report/tool-compression-report.{tex,pdf}` and documentation review `reporting/DOCS_REVIEW_NOTES.md`)
- **Reporting Branch:** `agy/carbon-reporting-ready-2026-12-13` (from base `f7b5089e6692666c760ed4c45a3bbd0310782649`), followed by `agy/neon-independence-page-2026-12-13` (`abc5099`), accepted LaTeX report revision `fc3fd28`, and documentation review `agy/carbon-docs-review-2026-12-15`
- **Governance & Settlement Status:** `official_settlement = false` across all files, CSV rows, JSON packets, scripts, and documentation (cleaned and organized for reporting preparation; **not** Evaluation Protocol v1.1 settlement and **not** a READY claim).
- **Branch & Push Boundaries Verified:**
  - `main` was **not** checked out, committed to, merged into, or rewritten, and remains at `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`.
  - Reference-only archive branch `agy/reference-mixed-token-intermediaries-2026-12-12` was **not** deleted or rewritten, and remains at `4a656a2bf59988596b14cc02b659f17e303b4b51`.
  - **Nothing pushed, nothing merged, no PR opened, `pr_open.sh` not run.** `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`.
  - Strictly offline execution: `0` live provider calls, `0` evaluation flies started/stopped/resumed, `0` credentials read or printed.

---

## 1. What Is Included & Stable Repository-Relative Paths

| Deliverable Category | Repository-Relative Path(s) | Purpose |
|---|---|---|
| **Accepted Study Report (PDF & LaTeX)** | [`reporting/report/tool-compression-report.pdf`](reporting/report/tool-compression-report.pdf)<br>[`reporting/report/tool-compression-report.tex`](reporting/report/tool-compression-report.tex) | Accepted 12-page two-column study report (`A4`, `224,590` bytes; single-column abstract + two-column body, Figure 1, Tables 1–7, `11` primary `n >= 30` and `3` exploratory `n < 30` sets, no `All cases` summary row) and self-contained LaTeX source (compiles offline via two passes of `pdflatex`). *(Sibling `reporting/report/*.md` files are editorial review/revision history logs rather than reproduction instructions.)* |
| **Reporting Dashboard** | [`reporting/dashboard.html`](reporting/dashboard.html) *(byte-identical mirror of [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html))* | Self-contained perspectives reporting dashboard (`Results`: `Token save`, `Accuracy`, `Independence` [single-page toggle between `Token use` and `Accuracy`, one at a time]; `Reference`: `Data & methods`; `14` scoring-set rows labeled `(n = N)`, sets with `n < 30` grayed out, no `All cases` summary row, no `Overview` or `S vs X` views, heading tooltips, minimize/circle-plus controls, 5 one-tailed Input columns, 3 two-tailed Output sign-flip p-value columns, visible `X/SX` with `NA` outside `memory_kv` and `memory_vector`). |
| **Research Documentation** | [`reporting/RESEARCH_DOCUMENTATION.md`](reporting/RESEARCH_DOCUMENTATION.md) *(with detailed hypotheses review in [`reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md))* | Study objective, `U/S/X/SX` arms, 14 BFCL v4 sets (`3,127` cases/mode), hypotheses, same-ground rule, succeeded-run token counting, reported figures, and limitations / future-work hypotheses (`live_parallel` `n = 2` small-sample sign-flip limitation; `memory_rec_sum` and `memory_vector` hypotheses). |
| **Technical Documentation** | [`reporting/TECHNICAL_DOCUMENTATION.md`](reporting/TECHNICAL_DOCUMENTATION.md) | Scoring pipeline, BFCL token-sequence succeeded-session binding, token components (`thinking-off` `null -> 0` proof), pairing, statistical formulas, PRNG seeds (`SEED = 20261204`, `766` unique length-prefixed SHA-256 seeds), and `NA` rules. |
| **Reproduction Documentation** | [`reporting/HOW_TO_REPRODUCE.md`](reporting/HOW_TO_REPRODUCE.md) *(plus cleanliness & reproduction audit [`reporting/DOCS_REVIEW_NOTES.md`](reporting/DOCS_REVIEW_NOTES.md))* | Repository-relative source-code paths, results folders, 100% offline commands, and expected outputs / SHA-256 digests to realize the exact per-case CSVs, statistical test tables, `dashboard.html`, and 12-page `tool-compression-report.pdf`. |
| **Run Results (Per-Case & Derived Tables)** | [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv)<br>[`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv)<br>[`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv)<br>+ derived tidy test CSVs in [`studies/consolidated-2026-12-11/raw-data/`](studies/consolidated-2026-12-11/raw-data) & scored retry-39 outputs in [`studies/consolidated-2026-12-11/retry-score-2026-12-11/`](studies/consolidated-2026-12-11/retry-score-2026-12-11) | Recovered succeeded-run per-case results (`6,254` rows, `25,016` scoring slots, `0` unfinished), companion Step-0 and component split CSVs, offline-scored retry-39 outputs, and external trace index [`studies/consolidated-2026-12-11/TRACES_INDEX.md`](studies/consolidated-2026-12-11/TRACES_INDEX.md). |
| **Reusable Package & Active Verifiers** | [`reporting/reproduce_and_verify.py`](reporting/reproduce_and_verify.py)<br>[`reporting/audit_dashboard_perspectives.py`](reporting/audit_dashboard_perspectives.py)<br>[`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/`](studies/unofficial-on-off-stat-tests-2026-12-04/scripts)<br>[`studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/`](studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts)<br>[`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/`](studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts)<br>[`studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py`](studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py) | Hardened succeeded-session-bound evaluation, table building, component extraction, statistical testing, dashboard generation, negative-injection regression testing, and headless-Chrome DOM auditing (`24` interactive table states, `5,880` rendered cells, `0` mismatches). |
| **Repository Entry** | [`README.md`](README.md) | Root entry linking results, dashboard, reusable package, and documentation (`official_settlement = false`). |

---

## 2. SHA-256 Integrity Ledger

All canonical CSVs were hashed before cleanup and re-verified after all removals, Independence page restoration, documentation updates, scratch reproduction runs, and headless-Chrome DOM audits (`0` bytes altered on any canonical dataset; both `dashboard.html` copies byte-identical at `485d0050…`):

| Artifact | Repository-Relative Path | SHA-256 | Status |
|---|---|---|---|
| **Canonical per-case CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **UNCHANGED** |
| **Step-0 pre-payload CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **UNCHANGED** |
| **Token component split CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv` | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | **UNCHANGED** |
| **Reporting dashboard (stable copy)** | `reporting/dashboard.html` | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` | **UPDATED (Independence page restored; see `reporting/INDEPENDENCE_PAGE_AUDIT.md`)** |
| **Reporting dashboard (builder copy)** | `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` | **BYTE-IDENTICAL** |
| **Accepted study report (compiled PDF)** | `reporting/report/tool-compression-report.pdf` | `5d0fe404d496741ff056846ebc863665895eb73ec5dd858c09e05c5e24995ec7` | **CURRENT (updated after `fc3fd28`; 12 pages)** |
| **Accepted study report (LaTeX source)** | `reporting/report/tool-compression-report.tex` | `5a4125407236b2fcb74bf22fb1ff07d28505d2196507334b37e57ef6322eeade` | **CURRENT (updated after `fc3fd28`)** |

---

## 3. What Was Cleaned From This Reporting Tip

### 3.1 Removed on `agy/carbon-reporting-ready-2026-12-13` (vs. Base `f7b5089`)

1. **Leftover launcher prompt & transient bytecode removed:**
   - Removed untracked `CARBON_REPORTING_READY_PROMPT.md` from the repository root and cleaned transient `__pycache__` bytecode files; hardened `reporting/reproduce_and_verify.py` to fail closed if any `*_PROMPT.md` file or superseded intermediate dashboard hash (`709a695e…`, `e68593ea…`, `7425d66c…`, `6b48f7bc…`) appears in the tree.
2. **Superseded intermediate dashboard audit scripts & reports removed (`4` tracked files via `git rm`):**
   - `reporting/audit_dashboard_split.py` and `reporting/DASHBOARD_SPLIT_AUDIT.md` (targeted superseded split dashboard `e68593ea…` with removed `Overview` and `Independence` views).
   - `studies/consolidated-2026-12-11/dashboards/pvalue-audit-token-split-2026-12-12/audit_pvalues_token_split.py` and `studies/consolidated-2026-12-11/dashboards/pvalue-audit-token-split-2026-12-12/PVALUE_AUDIT.md` (targeted superseded 12 Dec combined dashboard `709a695e…` with `Overview`, `Independence`, `S vs X`, and `Summary | Thresholds` toggles).
3. **Absolute file-URI links, hardcoded worktree paths & stale dashboard hashes cleaned in documentation:**
   - Replaced absolute file-URI links and hardcoded worktree paths in `REPORTING_CLEANUP.md`, `reporting/SUMMARY_ROW_REMOVAL_AUDIT.md`, `reporting/SET_N_LABELS_AUDIT.md`, `studies/consolidated-2026-12-11/package-fix-2026-12-12/PACKAGE_FIX_REPORT.md`, and `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md` with repository-relative paths, and updated stale dashboard SHA references at `c3af391` to `ed53d4d163abadc8247256c03a517482a3e4ed5bda1a71197af14374bf89b2f7` *(subsequently superseded by `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` when the `Independence` page was restored on `abc5099`)*.

### 3.2 Previously Removed in Initial Reporting Cleanup (`f9ea890` vs. `37e561a`, `54` Tracked Files)

All pre-retry, mixed-token, mid-fly, and pre-token-split intermediaries remain excluded from this reporting tree (archived solely on local reference branch `agy/reference-mixed-token-intermediaries-2026-12-12`):

1. **4 Dec pre-retry mixed-figure note & legacy dashboard shell (`4` files):** `studies/unofficial-on-off-stat-tests-2026-12-04/{SETTLEMENT.md, build_dashboard_html.py, dashboard_src/app.js, dashboard_src/dash.css}` (along with the `20` 4 Dec pre-retry `data/*` files and `771021dd…` dashboard relative to `main`).
2. **11 Dec pre-retry / mixed-token working notes, mid-fly snapshots & retry launcher scratch (`28` files):** `studies/consolidated-2026-12-11/{CONSOLIDATED.md, long-context-carbon/**, unfinished/**, fly-status/**, retry-prep/**}`.
3. **Transition-only pre-recovery audit & diff ledgers (`12` files):** `studies/consolidated-2026-12-11/{process-audit-2026-12-12/**, recover-succeeded-tokens-2026-12-12/**}`.
4. **Superseded pre-token-split dashboards (`10` files):** `studies/consolidated-2026-12-11/dashboards/{recreated/** [36a29b82…], audited-recreated-2026-12-12/** [2690833d…]}`.

---

## 4. Verification Summary

1. **Completeness & zero unfinished slots:** `6,254` rows (`3,127` scoring cases × `2` modes across `14` sets) × `4` arms = `25,016` scoring slots; **`0` unfinished scoring slots** (`finished_U = finished_S = finished_X = finished_SX = 1` on all `6,254` rows) and **`0` prerequisite rows/tokens** in scored tables.
2. **Four `thinking-off` multi-session succeeded-run check values verified in `per_case_accuracy_tokens.csv` (`90cb5c30…`) and `per_case_token_components.csv` (`ba5d3fc2…`):**
   - `multi_turn_miss_func_178` `SX`: **`68,900` total tokens / `13` bills** (`66,195` input + `0` reasoning + `2,705` sole/consolidated output)
   - `multi_turn_miss_param_178` `SX`: **`71,606` total tokens / `15` bills** (`69,963` input + `0` reasoning + `1,643` sole/consolidated output)
   - `multi_turn_long_context_67` `SX`: **`104,328` total tokens / `13` bills** (`103,278` input + `0` reasoning + `1,050` sole/consolidated output)
   - `multi_turn_long_context_69` `S`: **`77,096` total tokens / `11` bills** (`76,300` input + `0` reasoning + `796` sole/consolidated output)
3. **Absence of mixed/pre-retry/superseded files & leftover prompts:** Whole-tree SHA-256, HTML, and filename scan confirms **zero** copies of pre-retry CSV `6ec92559…`, 4 Dec mixed dashboard `771021dd…`, post-retry mixed CSV `ab43ea20…`, pre-recovery dashboard `6cd4b9fb…`, rejected additive CSV `40af98cf…`, superseded dashboards (`36a29b82…`, `2690833d…`, `709a695e…`, `e68593ea…`, `7425d66c…`, `6b48f7bc…`, `ed53d4d1…`), or `*_PROMPT.md` files exist anywhere in this branch. Every `.html` file in the repository (`reporting/dashboard.html` and `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`) has SHA-256 `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`.
4. **Offline reproduction, regression & DOM audits:**
   - `python3 reporting/reproduce_and_verify.py --reproduce-scratch`: **PASS** (`100%` byte-for-byte SHA-256 reproduction of all 3 per-case CSVs, all 9 statistical tables, `603 / 603` `verify_stat_tests.py` checks, `7 / 7` negative-injection unit tests, and `dashboard.html`).
   - `python3 reporting/audit_dashboard_perspectives.py` (`24` headless-Chrome DOM states, `5,880` rendered cells, `121` heading tooltips, `21` hover popovers, `16` collapsible sections, `72` small-`n` grayed rows + `264` normal rows, `25,016` bill-bound slots, `80` output + `18` independence fresh-seed `B = 100,000` MC checks, `0` `Overview` / `S vs X` / `All cases` summary elements) & `verify_reaudit_split_dashboard.py`: **PASS (`0` mismatches)**.
   - `PYTHONPATH=src python3 -m tool_compression manifest`, `inspect-suffix`, and `groups`: **PASS**.
