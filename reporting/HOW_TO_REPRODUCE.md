# How to Reproduce the Reported Results From Source Code and Results Folders

- **Settlement Status:** `official_settlement: false` across all datasets, scripts, reports, and dashboards (reporting-readiness package; **not** official settlement under Evaluation Protocol v1.1 and **not** a READY claim).
- **Execution Mode:** **100% offline.** Every command below executes locally without API keys, without network access, without starting or resuming any evaluation fly, and without making any paid provider call.
- **Path Convention:** All repository paths below are **repository-relative** (run commands from the repository root).

---

## 1. Source-Code Paths (Reusable Evaluation, Scoring, Statistical & Dashboard Package)

| Stage | Repository-Relative Source-Code Path | Role |
|---|---|---|
| **Unified runner** | [`reporting/reproduce_and_verify.py`](reproduce_and_verify.py) | Verifies committed SHA-256 digests, `0` unfinished slots across `6,254` rows (`25,016` slots), the `4` multi-session `thinking-off` succeeded-run slots, token component additivity, `official_settlement == false`, absence of mixed/superseded artifacts, and (`--reproduce-scratch`) rebuilds all CSVs, statistical tables, and `dashboard.html` byte-for-byte in an isolated temporary directory. |
| **Retry-39 result merger** | [`studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py) | Verifies input SHA-256 digests, rejects duplicate or `*_prereq_*` IDs, and merges baseline `thinking-off` + `retry39-live` BFCL result files in `plan.json` catalog order (`125 + 30 = 155` for `U \| memory_rec_sum`; `199 + 1 = 200` for `SX \| multi_turn_miss_func`). |
| **Retry-39 CSV patcher** | [`studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/patch_per_case_csv.py`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/patch_per_case_csv.py) | Rebuilds `per_case_accuracy_tokens.csv` and dynamically validates `patch_report.json` metrics against offline-scored `eval-out/`. |
| **Per-case & Step-0 table builder** | [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py) | Fail-closed succeeded-session binder matching `bills.jsonl` `(prompt_tokens, output_tokens)` step-for-step against `BFCL_v4_<category>_result.json`; writes `per_case_accuracy_tokens.csv` and `per_case_step0_pre_payload_tokens.csv` (`0` failed-trial tokens, `0` prerequisites, `0` USD/cache adjustments). |
| **Token component extractor** | [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_token_components_csv.py`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_token_components_csv.py) | Extracts `input_tokens`, `reasoning_tokens`, `sole_output_tokens`, `consolidated_output_tokens`, `total_tokens`, and `reasoning_field_status` from succeeded sessions into `per_case_token_components.csv`. |
| **Statistical test engine** | [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/stat_tests.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/stat_tests.py) | Computes paired exact McNemar accuracy tests, one-sided sign-flip permutation and case-bootstrap token-save tests, 4-arm multiplicative independence tests, and X-fire strata tables (`SEED = 20261204`, `B = 10,000`, length-prefixed SHA-256 PRNG seeding). |
| **25,016-slot ledger verifier** | [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/verify_stat_tests.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/verify_stat_tests.py) | Independently recomputes all `25,016` scoring slots directly from raw `bills.jsonl` and BFCL `*_result.json` / `*_score.json` files and checks consistency across the per-case and statistical CSVs. |
| **JSON & Markdown table builders** | [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_dashboard_data.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_dashboard_data.py), [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/make_report.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/make_report.py) | Build tidy `dashboard_data.json` and Markdown summary tables from `--data-dir`. |
| **Reporting dashboard builder** | [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_reaudit_split_dashboard.py`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_reaudit_split_dashboard.py) | Deterministically computes all `19` `#packet` datasets (`2,594` records, `766` unique length-prefixed SHA-256 PRNG seeds) and writes the self-contained perspectives HTML dashboard (`Results`: `Token save`, `Accuracy`, `Independence`; `Reference`: `Data & methods`). |
| **Independent auditors & regression tests** | [`reporting/audit_dashboard_perspectives.py`](audit_dashboard_perspectives.py), [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py), [`studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py`](../studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py) | Independent raw-bill, `#packet`, and headless-Chrome DOM auditors (`24` interactive table states, `5,880` rendered data cells, `121` heading tooltips, `21` hover popovers, `16` collapsible sections, set `n` labels and `n < 30` graying, `Independence` `Token use`/`Accuracy` toggle exclusivity, absence of `Overview`, `S vs X`, and `All cases` summary rows) plus `7` negative-injection token-binding regression unit tests. |
| **Accepted study report (LaTeX)** | [`reporting/report/tool-compression-report.tex`](report/tool-compression-report.tex) | Self-contained two-column LaTeX manuscript (inline bibliography, TikZ/PGFPlots Figure 1, and Tables 1–7) compiling offline via two passes of `pdflatex` to the 12-page [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf). |
| **Protocol v1.1 scaffold** | [`src/tool_compression/`](../src/tool_compression) | Unpaid Evaluation Protocol v1.1 & Week 1 compression, grouping, suffix-inspection, and manifest CLI (`PYTHONPATH=src python3 -m tool_compression`). |

---

## 2. Results Folders & Canonical Artifacts

### 2.1 In-Repository Results, Dashboard & Report Folders (Repository-Relative)

| Folder / File Path | Contents & Role | Expected SHA-256 / Reference |
|---|---|---|
| [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf) | Accepted 12-page two-column study report PDF (`A4`, `224,590` bytes, `pdfTeX-1.40.26`; single-column abstract + two-column body, Figure 1, Tables 1–7, no `All cases` summary row) | `5d0fe404d496741ff056846ebc863665895eb73ec5dd858c09e05c5e24995ec7` |
| [`reporting/report/tool-compression-report.tex`](report/tool-compression-report.tex) | Self-contained LaTeX source for the accepted study report (`661` lines; inline `\begin{thebibliography}` and PGFPlots coordinates; no external `.bib` or image files) | `5a4125407236b2fcb74bf22fb1ff07d28505d2196507334b37e57ef6322eeade` |
| [`reporting/dashboard.html`](dashboard.html) | Self-contained perspectives reporting dashboard (`Token save`, `Accuracy`, `Independence` [with `Token use` / `Accuracy` single-page toggle], `Data & methods`; `14` scoring-set rows with `(n = N)` labels, `n < 30` rows grayed out, no `All cases` summary row; open directly in any browser) | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` |
| [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html) | Builder-location copy of the reporting dashboard (byte-for-byte identical to `reporting/dashboard.html`) | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` |
| [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) | Canonical per-case accuracy & succeeded-run tokens CSV (`6,254` rows × `42` cols; `25,016` scoring slots; `0` unfinished; `0` prerequisites) | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` |
| [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) | Canonical Turn-0 Step-0 pre-payload companion CSV (`6,254` rows × `16` cols; `bills × P(0,0)`) | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` |
| [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) | Canonical per-case token component split CSV (`6,254` rows × `40` cols; `Input`, `Reasoning`, `Sole output`, `Consolidated output`, `Total`) | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` |
| [`studies/consolidated-2026-12-11/raw-data/`](../studies/consolidated-2026-12-11/raw-data) | Derived tidy statistical test CSVs (`9` tables), `dashboard_data.json`, `verify_result.json`, and `packet_manifest.json` | Listed in [`studies/consolidated-2026-12-11/raw-data/packet_manifest.json`](../studies/consolidated-2026-12-11/raw-data/packet_manifest.json) (and Step 4 below) |
| [`studies/consolidated-2026-12-11/retry-score-2026-12-11/inputs/`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/inputs) | Staged `baseline-thinking-off-result/` (`125` `U \| memory_rec_sum` + `199` `SX \| multi_turn_miss_func`) and `retry39-live/` (`207` bills, `30 + 1` completed scoring results) | Verified against [`studies/consolidated-2026-12-11/retry-score-2026-12-11/refs/EXPECTED_HASHES.txt`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/refs/EXPECTED_HASHES.txt) |
| [`studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out) | Merged `result/` and offline-scored BFCL `score/` JSON files + `evaluate_summary.json` (`ok: true`, `official_settlement: false`) | Documented in [`studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md) (and Step 1 below) |
| [`studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs) | Retry-patch verification ledger (`patch_report.json`) and byte-identical `per_case_accuracy_tokens.csv` copy | `per_case_accuracy_tokens.csv`: `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` |
| [`studies/consolidated-2026-12-11/package-fix-2026-12-12/`](../studies/consolidated-2026-12-11/package-fix-2026-12-12) | Offline rerun verification outputs (`package_fix_verification.json`, `verify_stat_tests_rerun.json`) checked by `verify_succeeded_token_binding.py --verify-rerun` | Documented in [`studies/consolidated-2026-12-11/package-fix-2026-12-12/PACKAGE_FIX_REPORT.md`](../studies/consolidated-2026-12-11/package-fix-2026-12-12/PACKAGE_FIX_REPORT.md) |

### 2.2 External Read-Only Full-Set Run-Output Folders Indexed by Path

Because `/workspace` is ~89% full, the multi-hundred-megabyte full-set baseline `bills.jsonl`, `attempts.jsonl`, and 14-set BFCL `result/` + `score/` trees remain in their read-only host folders indexed in [`studies/consolidated-2026-12-11/TRACES_INDEX.md`](../studies/consolidated-2026-12-11/TRACES_INDEX.md):

- **Thinking-on full-set run folder (`65,054` bills; `53,973` succeeded scoring bills):** `/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on/`
- **Thinking-off baseline full-set run folder (`56,548` bills):** `/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off/`
- **Canonical 14-set study catalog (`plan.json`, `3,127` scoring IDs/mode):** `/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json`

*(Standalone git checkout vs. study-host raw-ledger boundary:*
- *On **any standalone git checkout** without `/home/box/cos/` mounted (requiring `python3` with `numpy` + `pandas`, and TeX Live `pdflatex` for PDF compilation): Step 4a (`stat_tests.py`) and Step 4b (`build_dashboard_data.py`), Step 5 (`build_reaudit_split_dashboard.py`), Step 6 (two-pass `pdflatex` compilation of `reporting/report/tool-compression-report.tex`), the `7` synthetic negative-injection regression unit tests (`python3 studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py`), and the Protocol v1.1 scaffold CLI (`PYTHONPATH=src python3 -m tool_compression {manifest, inspect-suffix, groups}`) run **solely** from the committed files in this repository.*
- *Full raw-bill & BFCL score cross-verification — `python3 reporting/reproduce_and_verify.py` (which also invokes `verify_succeeded_token_binding.py --verify-rerun`), `python3 reporting/reproduce_and_verify.py --reproduce-scratch`, Steps 1–3, Step 4c (`verify_stat_tests.py`), and the raw-bill + headless-Chrome DOM auditors in §5 (`audit_dashboard_perspectives.py`, `verify_reaudit_split_dashboard.py`) — additionally read the `/home/box/cos/` full-set ledgers above.)*

---

## 3. Quick-Start: One-Command Offline Verification & Scratch Reproduction

Run from the repository root:

```bash
# 1. Fast offline integrity check of committed SHA-256 digests, 6,254 rows / 25,016 slots,
#    0 unfinished slots, 4 multi-session thinking-off slots, component additivity,
#    absence of mixed/superseded artifacts or leftover prompts, and 7 regression unit tests:
python3 reporting/reproduce_and_verify.py

# 2. Full end-to-end offline scratch reproduction: rebuilds all 3 canonical per-case CSVs,
#    all 9 derived statistical test tables, independent 25,016-slot bill verification,
#    and dashboard.html in an isolated temporary directory and asserts byte-for-byte
#    SHA-256 equality against every committed reporting artifact:
python3 reporting/reproduce_and_verify.py --reproduce-scratch
```

**Expected output (`--reproduce-scratch`, exit code `0`):** JSON summary reporting:
- `committed_verification.rows_verified`: `6254`, `scoring_slots_verified`: `25016`, `unfinished_slots`: `0`, `official_settlement`: `false`
- `committed_verification.four_thinking_off_succeeded_slots`:
  - `off|multi_turn_miss_func_178|SX`: `66,195` prompt + `2,705` output = `68,900` total (`13` bills)
  - `off|multi_turn_miss_param_178|SX`: `69,963` prompt + `1,643` output = `71,606` total (`15` bills)
  - `off|multi_turn_long_context_67|SX`: `103,278` prompt + `1,050` output = `104,328` total (`13` bills)
  - `off|multi_turn_long_context_69|S`: `76,300` prompt + `796` output = `77,096` total (`11` bills)
- `scratch_reproduction.verify_stat_tests_checks`: `603` (`0` failed)
- `scratch_reproduction.all_exact_byte_matches`: `true`, with `scratch_reproduced_shas`:
  - `per_case_accuracy_tokens.csv`: `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`
  - `per_case_step0_pre_payload_tokens.csv`: `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6`
  - `per_case_token_components.csv`: `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db`
  - `dashboard.html`: `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`

To view the dashboard, open `reporting/dashboard.html` directly in any web browser (no server or network access required).

---

## 4. Step-by-Step Offline Reproduction Commands & Expected Outputs

All commands below write into an isolated scratch directory (`/tmp/tc-reporting-repro`) from the repository root so committed files remain untouched while you verify exact byte-for-byte reproducibility:

```bash
mkdir -p /tmp/tc-reporting-repro
```

### Step 1 (Optional): Re-Merge & Offline-Score `retry39-live` BFCL Results

Offline-scored outputs are already committed under `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/`. To re-create `eval-out/` from `studies/consolidated-2026-12-11/retry-score-2026-12-11/inputs/` and run BFCL AST/state evaluation strictly offline:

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

sha256sum \
  /tmp/tc-reporting-repro/eval-out/result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json \
  /tmp/tc-reporting-repro/eval-out/result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json \
  /tmp/tc-reporting-repro/eval-out/score/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_score.json \
  /tmp/tc-reporting-repro/eval-out/score/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_score.json
```

**Expected outputs (SHA-256):**
- `BFCL_v4_memory_rec_sum_result.json` (`155` scoring rows): `154d94a3fe85be86f653d368af27de43353614e5adc21fa6ac3491bbe9deed22`
- `BFCL_v4_multi_turn_miss_func_result.json` (`200` scoring rows): `1f73de74d3e2f0d409260f0547bd487ec6535ccb338a371d64aaa0ca3df7e475`
- `BFCL_v4_memory_rec_sum_score.json` (`101 / 155` correct): `2a1f91f7abb04952f73e4102212cded4840629d29e030c8c561e651b38286b49`
- `BFCL_v4_multi_turn_miss_func_score.json` (`100 / 200` correct): `36b19a98197a6cd6930125b9d36e5f1c653184d4ab5e54a95f6eab0976050c17`

### Step 2: Build Canonical Per-Case Accuracy/Tokens CSV & Step-0 Pre-Payload CSV

Reads the baseline `/home/box/cos/` packets plus `studies/consolidated-2026-12-11/retry-score-2026-12-11/{inputs/retry39-live,eval-out}` (pass `--eval-out /tmp/tc-reporting-repro/eval-out` if running after Step 1):

```bash
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py \
  --out-csv /tmp/tc-reporting-repro/per_case_accuracy_tokens.csv \
  --out-step0-csv /tmp/tc-reporting-repro/per_case_step0_pre_payload_tokens.csv

sha256sum \
  /tmp/tc-reporting-repro/per_case_accuracy_tokens.csv \
  /tmp/tc-reporting-repro/per_case_step0_pre_payload_tokens.csv
```

**Expected outputs:**
- `per_case_accuracy_tokens.csv` (`6,254` data rows, `0` unfinished slots): `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`
- `per_case_step0_pre_payload_tokens.csv` (`6,254` data rows): `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6`

### Step 3: Build the Per-Case Token Component Split CSV

```bash
python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_token_components_csv.py \
  --raw-csv /tmp/tc-reporting-repro/per_case_accuracy_tokens.csv \
  --step0-csv /tmp/tc-reporting-repro/per_case_step0_pre_payload_tokens.csv \
  --out-csv /tmp/tc-reporting-repro/per_case_token_components.csv

sha256sum /tmp/tc-reporting-repro/per_case_token_components.csv
```

**Expected output:**
- `per_case_token_components.csv` (`6,254` data rows): `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db`

### Step 4: Build Derived Statistical Test Tables, Tidy JSON Packet & 25,016-Slot Verification

*(Note: To run Step 4a and Step 4b on a standalone checkout without Steps 1–3 or `/home/box/cos/`, copy `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` and `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` into `/tmp/tc-reporting-repro/` first. Step 4c `verify_stat_tests.py` cross-checks against the read-only `/home/box/cos/` raw bill ledgers.)*

```bash
# Step 4a (standalone CSV-only): regenerate all 9 derived statistical test CSVs
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/stat_tests.py \
  --data-dir /tmp/tc-reporting-repro

# Step 4b (standalone CSV-only): bundle tidy CSVs into dashboard_data.json
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_dashboard_data.py \
  --data-dir /tmp/tc-reporting-repro \
  --out-json /tmp/tc-reporting-repro/dashboard_data.json

# Step 4c (requires /home/box/cos/ raw bill ledgers): 25,016-slot raw-bill cross-check
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/verify_stat_tests.py \
  --data-dir /tmp/tc-reporting-repro \
  --out-json /tmp/tc-reporting-repro/verify_result.json

sha256sum \
  /tmp/tc-reporting-repro/accuracy_pairwise_tests.csv \
  /tmp/tc-reporting-repro/token_pairwise_tests.csv \
  /tmp/tc-reporting-repro/s_vs_u_15pct_tests.csv \
  /tmp/tc-reporting-repro/s_vs_u_prompt_token_tests.csv \
  /tmp/tc-reporting-repro/independence_tokens.csv \
  /tmp/tc-reporting-repro/independence_accuracy.csv \
  /tmp/tc-reporting-repro/xfire_strata_accuracy_tests.csv \
  /tmp/tc-reporting-repro/xfire_strata_token_tests.csv \
  /tmp/tc-reporting-repro/xfire_summary_by_set.csv \
  /tmp/tc-reporting-repro/dashboard_data.json
```

**Expected outputs (matching `studies/consolidated-2026-12-11/raw-data/packet_manifest.json`):**
- `accuracy_pairwise_tests.csv`: `042799693777979c632cb38ff879ab5f17b8daae6e9aa39f574f3a07eb5a968c`
- `token_pairwise_tests.csv`: `6511fabd196bfb112296ad1a0157460ea9f962e74265d2bf8ca03d761f0aca74`
- `s_vs_u_15pct_tests.csv`: `4f037a059dbd4a05063e0771de3f7ba679e0e94ab33599136a6e9bf80fc7bebc`
- `s_vs_u_prompt_token_tests.csv`: `2158064cd9969b4413dd7458bb21546662b34fae7a548c7cf9b7cf7ab0ac17c6`
- `independence_tokens.csv`: `45353481e5e236e1631fc12e11413678b7529f191dfb83d1daa4c1890246839b`
- `independence_accuracy.csv`: `b688d3e26d609b03792116912ae43c731a65469eac7a7a3620ef4a096602a7b9`
- `xfire_strata_accuracy_tests.csv`: `7c20868f0da28a0bd23764aab950c03f28ac48ba9ea60f6c238b88c177b345d5`
- `xfire_strata_token_tests.csv`: `05be44b5b4910bbe86801e78e3afdeac6df00742139c68aae7c97d51fcac3343`
- `xfire_summary_by_set.csv`: `3566fca351545b1fdeb8bd5644e23d8115ad6dda42b705bd13ca72c801836627`
- `dashboard_data.json`: `73bd192240ff56791f1988faf099cce98a7336d4c24e2d9434f7c574bc4b5d29`
- `verify_result.json`: `checks_total: 603` (or `585` without `per_case_step0_pre_payload_tokens.csv`), `checks_failed: 0`, `official_settlement: false`

### Step 5: Build the Perspectives Reporting Dashboard (`dashboard.html`)

*(Note: To rebuild `dashboard.html` directly from the committed canonical CSVs without running Steps 1–3, pass `--raw-csv studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv --step0-csv studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv --comp-csv studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`.)*

```bash
python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_reaudit_split_dashboard.py \
  --raw-csv /tmp/tc-reporting-repro/per_case_accuracy_tokens.csv \
  --step0-csv /tmp/tc-reporting-repro/per_case_step0_pre_payload_tokens.csv \
  --comp-csv /tmp/tc-reporting-repro/per_case_token_components.csv \
  --out-html /tmp/tc-reporting-repro/dashboard.html

sha256sum /tmp/tc-reporting-repro/dashboard.html reporting/dashboard.html
```

**Expected output (identical on both paths):**
- `unique_prng_seeds=766`
- `dashboard.html`: `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`

### Step 6: Compile & Verify the Accepted 12-Page Study Report PDF (`tool-compression-report.pdf`)

`reporting/report/tool-compression-report.tex` (`SHA-256: 5a4125407236b2fcb74bf22fb1ff07d28505d2196507334b37e57ef6322eeade`) is completely self-contained (inline `\begin{thebibliography}{99}`, TikZ/PGFPlots Figure 1, and Tables 1–7; requires standard TeX Live packages `mathptmx`, `txfonts`, `microtype`, `booktabs`, `multirow`, `threeparttable`, `xcolor`, `tikz`, `pgfplots`, `hyperref`, and `cuted`). Compile in `/tmp/tc-reporting-repro/report` so the committed `reporting/report/tool-compression-report.pdf` (`SHA-256: 5d0fe404d496741ff056846ebc863665895eb73ec5dd858c09e05c5e24995ec7`) is never overwritten:

```bash
mkdir -p /tmp/tc-reporting-repro/report
cp reporting/report/tool-compression-report.tex /tmp/tc-reporting-repro/report/

(
  cd /tmp/tc-reporting-repro/report
  pdflatex -interaction=nonstopmode -halt-on-error tool-compression-report.tex
  pdflatex -interaction=nonstopmode -halt-on-error tool-compression-report.tex
)

# Verify page count (12 pages, A4), exact extracted text parity, and rendered 150-DPI page parity:
pdfinfo /tmp/tc-reporting-repro/report/tool-compression-report.pdf | grep -E '^(Pages|Page size|File size):'
diff -u \
  <(pdftotext reporting/report/tool-compression-report.pdf -) \
  <(pdftotext /tmp/tc-reporting-repro/report/tool-compression-report.pdf -)

mkdir -p /tmp/tc-reporting-repro/report/committed_png /tmp/tc-reporting-repro/report/rebuilt_png
pdftoppm -png -r 150 reporting/report/tool-compression-report.pdf /tmp/tc-reporting-repro/report/committed_png/p
pdftoppm -png -r 150 /tmp/tc-reporting-repro/report/tool-compression-report.pdf /tmp/tc-reporting-repro/report/rebuilt_png/p
diff -qr /tmp/tc-reporting-repro/report/committed_png /tmp/tc-reporting-repro/report/rebuilt_png
```

**Expected output:**
- Exit code `0` on both `pdflatex` passes (`0` LaTeX warnings, `0` undefined references, `0` overfull boxes), `Pages: 12`, `Page size: 595.276 x 841.89 pts (A4)`, `File size: 224590 bytes`.
- `diff -u` on `pdftotext` (`70,671` characters) and `diff -qr` across all `12 / 12` rendered 150-DPI page PNGs both exit `0` with **zero differences** (`pdflatex` embeds current `/CreationDate`, `/ModDate`, and a timestamp-derived PDF trailer `/ID` across `72` metadata bytes, so content and visual page comparisons verify exact parity without altering the committed PDF).

### Step 7: Clean Up Scratch Reproduction Folder

```bash
rm -rf /tmp/tc-reporting-repro
```

---

## 5. Independent Headless-DOM, Token-Binding & Scaffold Audits

Run from the repository root:

```bash
# 1. Negative-injection succeeded-session token-binding regression tests (7 unit tests) + 25,016-slot rerun check:
python3 studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py --verify-rerun

# 2. Independent number, #packet, and headless-Chrome DOM audit of reporting/dashboard.html
#    (24 table states, 5,880 rendered cells, 121 heading tooltips, 21 hover popovers, 16 collapsible sections,
#    set n labels & n < 30 graying on live_parallel/live_relevance/live_parallel_multiple,
#    Independence Token use / Accuracy toggle exclusivity, absence of All cases summary row / Overview / S vs X,
#    25,016 bill-bound slots, 80 output + 18 independence fresh-seed B=100,000 MC checks):
python3 reporting/audit_dashboard_perspectives.py

# 3. Companion raw-bill component & headless-Chrome DOM verifier:
python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py

# 4. Unpaid Evaluation Protocol v1.1 scaffold CLI checks (no network, no model calls):
PYTHONPATH=src python3 -m tool_compression manifest
PYTHONPATH=src python3 -m tool_compression inspect-suffix
PYTHONPATH=src python3 -m tool_compression groups
```

**Expected outputs:** Exit code `0` on every command, `mismatch_count: 0`, `header_overlaps: 0`, `official_settlement: false`, and unchanged SHA-256 digests across `reporting/dashboard.html` (`485d0050…`) and all three canonical CSVs (`90cb5c30…`, `0ab8961c…`, `ba5d3fc2…`).
