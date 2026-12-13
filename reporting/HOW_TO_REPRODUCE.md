# How-To Documentation — Offline Reproduction & Verification Guide

- **Settlement Status:** `official_settlement: false` (reporting package; **not** official settlement and **not** READY)
- **Execution Mode:** **100% offline.** Every command below runs locally without API keys, without network access, without starting or resuming any evaluation fly, and without making any paid provider call.

---

## 1. Stable Reporting Paths & Expected SHA-256 Digests

| Artifact | Path | Expected SHA-256 |
|---|---|---|
| **Reporting dashboard** *(self-contained HTML; open directly in browser)* | [`reporting/dashboard.html`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/reporting/dashboard.html) *(and [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html))* | `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d` |
| **Canonical per-case accuracy & succeeded-run tokens CSV** (`6,254` rows, `0` unfinished) | [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` |
| **Step-0 pre-payload companion CSV** (`bills × P(0,0)`) | [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` |
| **Per-case token component split CSV** (`Input`, `Reasoning`, `Sole out`, `Cons. out`, `Total`) | [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` |
| **Retry-39 inputs & offline-scored BFCL outputs** | [`studies/consolidated-2026-12-11/retry-score-2026-12-11/`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/retry-score-2026-12-11) | See [`refs/EXPECTED_HASHES.txt`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/retry-score-2026-12-11/refs/EXPECTED_HASHES.txt) |

### Read-Only Host Inputs Indexed by Path (Not Duplicated in Git)

The full-set baseline `bills.jsonl`, `attempts.jsonl`, and BFCL `result/` + `score/` directories live in read-only host storage (indexed in [`studies/consolidated-2026-12-11/TRACES_INDEX.md`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/TRACES_INDEX.md)):

- Thinking-on baseline (`65,054` bills): `/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on/`
- Thinking-off baseline (`56,548` bills): `/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off/`
- Canonical 14-set study plan (`plan.json`): `/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json`

---

## 2. Quick-Start: One-Command Offline Verification & Scratch Reproduction

From the repository root:

```bash
# 1. Fast offline verification of committed hashes, 0 unfinished slots, 4 succeeded-run slots,
#    component additivity, absence of pre-retry/mixed files, and 7 token-binding regression unit tests:
python3 reporting/reproduce_and_verify.py

# 2. Full end-to-end offline scratch reproduction: rebuilds all 3 per-case CSVs, all 9 statistical
#    test tables, independent 25,016-slot bill verification, and dashboard.html in a temporary
#    directory and asserts byte-for-byte SHA-256 equality against every committed reporting file:
python3 reporting/reproduce_and_verify.py --reproduce-scratch
```

To view the reporting dashboard, open [`reporting/dashboard.html`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/reporting/dashboard.html) directly in any browser (no local web server or network connection is needed).

---

## 3. Step-by-Step Offline Reproduction Using the Reusable Package

All commands below write into an isolated scratch folder (`/tmp/tc-reporting-repro`) so committed files remain read-only while you verify exact SHA-256 reproducibility:

```bash
mkdir -p /tmp/tc-reporting-repro
```

### Step 1 (Optional): Re-Merge & Offline-Score `retry39-live` BFCL Outputs

Committed offline-scored outputs are already included at `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/`. To re-run the merge and BFCL AST/state evaluator strictly offline from `inputs/`:

```bash
python3 studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py \
  --eval-out /tmp/tc-reporting-repro/eval-out

PYTHONPATH=/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/src \
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
/home/box/cos/clean-start-usx-validation-2026-11-25/evaluator-env/bin/python \
  -m tool_compression.clean_start evaluate \
  --out /tmp/tc-reporting-repro/eval-out \
  --bfcl-root /workspace/tool-compression-flash-2026-11-17/gorilla \
  --thinking off
```

### Step 2: Build the Succeeded-Run Per-Case CSV & Step-0 Pre-Payload Companion CSV

[`build_case_table.py`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py) binds every finished scoring slot (`25,016 / 25,016`) strictly to the single succeeded `(source_rank, session)` matching `BFCL_v4_<category>_result.json`:

```bash
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py \
  --out-csv /tmp/tc-reporting-repro/per_case_accuracy_tokens.csv \
  --out-step0-csv /tmp/tc-reporting-repro/per_case_step0_pre_payload_tokens.csv

sha256sum /tmp/tc-reporting-repro/per_case_accuracy_tokens.csv \
          /tmp/tc-reporting-repro/per_case_step0_pre_payload_tokens.csv
# Expected:
# 90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f  per_case_accuracy_tokens.csv
# 0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6  per_case_step0_pre_payload_tokens.csv
```

### Step 3: Build the Per-Case Token Component Split CSV

[`build_token_components_csv.py`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_token_components_csv.py) extracts `Input`, `Reasoning`, `Sole output`, `Consolidated output`, and `Total` tokens plus `reasoning_field_status` provenance flags from the succeeded sessions:

```bash
python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_token_components_csv.py \
  --raw-csv /tmp/tc-reporting-repro/per_case_accuracy_tokens.csv \
  --step0-csv /tmp/tc-reporting-repro/per_case_step0_pre_payload_tokens.csv \
  --out-csv /tmp/tc-reporting-repro/per_case_token_components.csv

sha256sum /tmp/tc-reporting-repro/per_case_token_components.csv
# Expected:
# ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db  per_case_token_components.csv
```

### Step 4: Run Derived Statistical Tables & Independent 25,016-Slot Ledger Verification

```bash
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/stat_tests.py \
  --data-dir /tmp/tc-reporting-repro

python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/verify_stat_tests.py \
  --data-dir /tmp/tc-reporting-repro \
  --out-json /tmp/tc-reporting-repro/verify_result.json
```

### Step 5: Build the Token-Split Previous-Style Reporting Dashboard

[`build_reaudit_split_dashboard.py`](file:///workspace/worktrees/personal/tool-compression/carbon-reporting-cleanup-main-2026-12-13/studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_reaudit_split_dashboard.py) deterministically computes all `18` datasets (`2,342` records, `SEED = 20261204`, `766` unique length-prefixed SHA-256 PRNG seeds) and writes the self-contained HTML file:

```bash
python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_reaudit_split_dashboard.py \
  --raw-csv /tmp/tc-reporting-repro/per_case_accuracy_tokens.csv \
  --step0-csv /tmp/tc-reporting-repro/per_case_step0_pre_payload_tokens.csv \
  --comp-csv /tmp/tc-reporting-repro/per_case_token_components.csv \
  --out-html /tmp/tc-reporting-repro/dashboard.html

sha256sum /tmp/tc-reporting-repro/dashboard.html reporting/dashboard.html
# Expected (identical on both):
# 709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d  dashboard.html
```

Clean up the temporary reproduction folder when done:

```bash
rm -rf /tmp/tc-reporting-repro
```

---

## 4. Deep Verification & Independent Headless-DOM / P-Value Audits

To run the full suite of independent verifiers (including headless-Chrome sweeps across all `342` / `558` interactive table states, `B = 100,000` fresh-seed Monte Carlo cross-checks, and the Protocol v1.1 unit tests):

```bash
# 1. Succeeded-run token-binding regression suite + 25,016-slot offline rerun check
python3 studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py --verify-rerun

# 2. Headless-Chrome 342-state DOM & raw-bill component verifier
python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py

# 3. Independent Carbon p-value audit (558 DOM states, 309,264 cells, B=100,000 MC cross-check)
python3 studies/consolidated-2026-12-11/dashboards/pvalue-audit-token-split-2026-12-12/audit_pvalues_token_split.py

# 4. Repository Evaluation Protocol v1.1 scaffold verification (no network, no model calls)
PYTHONPATH=src python3 -m tool_compression manifest
PYTHONPATH=src python3 -m tool_compression inspect-suffix
PYTHONPATH=src python3 -m tool_compression groups
```
