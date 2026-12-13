# Evaluation & Scoring Package Durability Fix Report (`PACKAGE_FIX_REPORT.md`)

- **Date:** `2026-12-12`
- **Branch:** `agy/carbon-fix-eval-package-2026-12-12` (base commit `87ab8fb609250eb2ae8b4d07097ecf590f606b45`)
- **Worktree:** `/workspace/worktrees/personal/tool-compression/carbon-fix-eval-package-2026-12-12`
- **Settlement Status:** `official_settlement = false` everywhere (unofficial consolidation; **not** official and **not** READY)
- **Live / Provider Calls:** **0** (all reruns and checks executed strictly offline from existing read-only bills and BFCL result/score ledgers)
- **Git / Push Governance:** Local commit only on `agy/carbon-fix-eval-package-2026-12-12`. **Not pushed, not merged, no PR opened, `pr_open.sh` not run.** `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`.
- **2026-12-13 Reporting-Cleanup Note:** Superseded pre-token-split `dashboards/recreated/dashboard.html` (`36a29b82…`) referenced below was removed from the cleaned reporting branch (preserved on `agy/carbon-dashboard-audit-recovered-2026-12-12`); `verify_succeeded_token_binding.py` now verifies the current reporting dashboard `reporting/dashboard.html` (`709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d`).

---

## 1. Independent Audit: What Was Already Fixed on `87ab8fb` vs. Remaining Defects Found

### 1.1 Already Fixed on Base `87ab8fb`

1. **`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py` (core token-binding logic):**
   - Already replaced unconditional `(case_id, arm)` cross-session `bills.jsonl` summation (`PROCESS_AUDIT.md` Blocker **B1**) with succeeded-session binding matching `bills.jsonl` step-by-step `(prompt_tokens, output_tokens)` against `BFCL_v4_<category>_result.json` `(input_token_count, output_token_count)`, restricted `x_fire_flags` to `succeeded_session`, excluded `*_prereq_*` cases, and used exact `prompt_tokens + output_tokens` (no USD conversion, no cache-hit adjustment).
2. **`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/stat_tests.py` (`NB1` PRNG seeding):**
   - Already replaced character-code summing (`sum(ord(c))`) with length-prefixed `hashlib.sha256` 32-bit seeding (`0` collisions between `"perm"` and `"boot"` or `"S|X"` and `"X|S"`), defaulting `--data-dir` to `studies/consolidated-2026-12-11/raw-data`.
3. **`studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py` & `patch_per_case_csv.py` (core merge & builder delegation):**
   - `build_eval_out.py` already read canonical catalog ordering from `plan.json` and merged `125 + 30 = 155` `off | memory_rec_sum | U` and `199 + 1 = 200` `off | multi_turn_miss_func | SX` result rows without overlap.
   - `patch_per_case_csv.py` already delegated table generation to `build_case_table.build_all_rows()`.

### 1.2 Remaining Defects & Durability Gaps Found on Base `87ab8fb`

1. **Unfixed Blocker B1 + external `/home/box/cos` write path in `studies/unofficial-on-off-stat-tests-2026-12-04/scripts/verify_stat_tests.py`:**
   - `independent_recompute()` (`lines 58–62`) still unconditionally summed **all** `bills.jsonl` entries by `(case_id, arm)` across sessions without session filtering, BFCL `*_result.json` sequence binding, or `retry39-live` / `eval-out` overlay.
   - Hardcoded `HERE = Path("/home/box/cos/unofficial-on-off-stat-tests-2026-12-04")`, reading pre-retry mixed tables and writing `verify_result.json` outside the worktree into `/home/box/cos/unofficial-on-off-stat-tests-2026-12-04/` (which exists on disk).
   - Asserted pre-retry contaminated token savings (`16.50%`, `-1.53%`, `15.94%`) and pre-retry `off` `U` accuracy (`2198/3127`), and exited `0` even when `checks_failed > 0`.
2. **Stale `/home/box/cos` write paths & broken multiplicative schema in `build_dashboard_data.py` and `make_report.py`:**
   - Both `studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_dashboard_data.py` and `make_report.py` still hardcoded `HERE = Path("/home/box/cos/unofficial-on-off-stat-tests-2026-12-04")`.
   - `build_dashboard_data.py` omitted `"billing_rule"` and `"prng_seeding"` metadata and wrote `"source_csv": "data/..."` instead of `"raw-data/..."`.
   - `make_report.py` (`indep_acc_table`) referenced removed additive columns (`r.effect_S_pp`, `r.additive_prediction_SX_pp`, `r.p_signflip_two_sided`), crashing with `AttributeError` against the current multiplicative `independence_accuracy.csv`.
3. **Silent retry-overlay degradation & missing isolated `--eval-out` flag in `build_case_table.py`:**
   - `use_retry` checked `(retry_dir / "eval-out").is_dir()` and silently fell back to `use_retry = False` (producing 31 unfinished `thinking-off` slots without error) if `eval-out` was absent or not yet evaluated when `--no-retry39` was not requested.
   - Appended `eval-out` result files after baseline result files without checking for duplicate `id`s inside individual `*_result.json` files or replacing per-`(category, arm)` maps atomically, and lacked `--eval-out` / `--retry-dir` / `--out-step0-csv` CLI flags for isolated offline reruns.
4. **Hardcoded report token constants & non-isolated write paths in `patch_per_case_csv.py` and `build_eval_out.py`:**
   - `patch_per_case_csv.py` (`lines 115–118`) hardcoded `u_customer_30_tokens` (`74,493 / 2,455 / 76,948 / 33`), `sx_case_178_correct` (`0`), and `sx_case_178_tokens` (`66,195 / 2,705 / 68,900 / 13`) as literal constants in `patch_report.json` instead of computing and asserting them from the built rows, and unconditionally overwrote `raw-data/per_case_accuracy_tokens.csv` without CLI path overrides.
   - `build_eval_out.py` unconditionally ran `shutil.rmtree(RETRY_DIR / "eval-out")` without an `--eval-out` flag and did not verify `baseline-thinking-off-result` SHA-256 digests or token-array lengths at merge time.
5. **Unchecked `smap[max(smap.keys())]` session selection in helper scripts:**
   - `studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/scripts/refresh_raw_data_tables.py` (`independent_recompute_succeeded_post_retry`) and `studies/consolidated-2026-12-11/long-context-carbon/generate_supporting_tables.py` (`load_succeeded_t0s0_and_traces`) selected `smap[max(smap.keys())]` without matching step-by-step `(prompt_tokens, output_tokens)` against `BFCL_v4_<category>_result.json`.

---

## 2. What Was Changed on This Branch

1. **`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py`:**
   - Removed silent retry-overlay fallback: when `--no-retry39` is not set, missing `eval-out/{result,score,evaluate_summary.json}` or `retry39-live/{bills.jsonl,attempts.jsonl}` (or `official_settlement != False` / `ok != True`) fails fast with `SystemExit`.
   - Enforced duplicate-ID rejection inside every `BFCL_v4_*_result.json` and `*_score.json` file, atomic per-`(category, arm)` replacement for retry-scored categories, cache/reasoning token accounting assertions on every bill, and `0` unfinished scoring slots on post-retry builds.
   - Added `--retry-dir`, `--eval-out`, and `--out-step0-csv` CLI flags while preserving default CLI behavior (`--out-csv` alone).
2. **`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/verify_stat_tests.py`:**
   - Removed `/home/box/cos/unofficial-on-off-stat-tests-2026-12-04` paths and replaced cross-session `bills.jsonl` summation with independent step-by-step BFCL `*_result.json` sequence binding across all `25,016` scoring slots (`on_base`, `off_base`, and `retry39-live` / `eval-out`).
   - Added explicit assertions for all 4 known multi-session scoring slots (and explicit rejection of mixed-session totals), `0` prerequisite rows, Step-0 companion CSV consistency, post-retry accuracy totals, post-recovery token-saving headlines, `official_settlement == false`, and non-zero exit (`SystemExit(1)`) on any failed check.
3. **`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_dashboard_data.py` & `make_report.py`:**
   - Repointed defaults strictly to worktree `studies/consolidated-2026-12-11/raw-data` with `--data-dir` / `--out-json` CLI flags (zero `/home/box/cos` writes).
   - Aligned `build_dashboard_data.py` metadata (`billing_rule`, `prng_seeding`, `source_csv`) byte-for-byte with `raw-data/dashboard_data.json`, and updated `make_report.py` (`indep_acc_table`) to format multiplicative `independence_accuracy.csv`.
4. **`studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py` & `patch_per_case_csv.py`:**
   - Added `--eval-out` to `build_eval_out.py`, plus `baseline-thinking-off-result` SHA-256 verification, prerequisite exclusion checks, and non-empty BFCL token-sequence length checks.
   - Added `--eval-out`, `--out-dir`, `--raw-csv`, and `--no-write-raw` to `patch_per_case_csv.py`, and replaced hardcoded `patch_report.json` token constants with values dynamically computed and validated from the built rows (including all 4 multi-session scoring slots).
5. **`studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/scripts/refresh_raw_data_tables.py`, `studies/consolidated-2026-12-11/long-context-carbon/generate_supporting_tables.py`, & `studies/unofficial-on-off-stat-tests-2026-12-04/README.md`:**
   - Replaced unchecked `smap[max(smap.keys())]` bill selection with strict BFCL `*_result.json` `(input_token_count, output_token_count)` sequence binding (`len(matched) == 1` and `matched[0] == max(smap.keys())`), and updated package README documentation.
6. **Deterministic Offline Regression & Rerun Verifier (`studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py`):**
   - Added 7 synthetic negative-injection & positive regression unit tests (earlier interrupted session exclusion, trailing aborted session rejection, BFCL token-sequence mismatch rejection, duplicate matching session rejection, missing `eval-out` fail-fast check, duplicate result ID rejection, and tampered mixed-session CSV detection in `verify_stat_tests.py`) plus full 25,016-slot offline rerun SHA verification (`--verify-rerun`).

---

## 3. Exact Offline Rerun Commands Executed

All commands below ran strictly offline (`0` live API calls, `0` provider or HuggingFace network calls, `0` writes outside this worktree):

```bash
# 1. Merge baseline + retry39-live result files into isolated package-fix eval-out
python3 studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py \
  --eval-out studies/consolidated-2026-12-11/package-fix-2026-12-12/eval-out

# 2. Run offline BFCL AST/state evaluation (no network / no live API calls)
PYTHONPATH=/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/src \
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
/home/box/cos/clean-start-usx-validation-2026-11-25/evaluator-env/bin/python \
  -m tool_compression.clean_start evaluate \
  --out studies/consolidated-2026-12-11/package-fix-2026-12-12/eval-out \
  --bfcl-root /workspace/tool-compression-flash-2026-11-17/gorilla \
  --thinking off \
  > studies/consolidated-2026-12-11/package-fix-2026-12-12/eval-out/evaluate.stdout.log \
  2> studies/consolidated-2026-12-11/package-fix-2026-12-12/eval-out/evaluate.stderr.log

# 3a. Primary offline table-builder entrypoint (default retry-score eval-out)
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py \
  --out-csv studies/consolidated-2026-12-11/package-fix-2026-12-12/rerun_per_case_accuracy_tokens.csv

# 3b. End-to-end table build bound to freshly scored package-fix eval-out (+ Step-0 companion CSV)
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py \
  --eval-out studies/consolidated-2026-12-11/package-fix-2026-12-12/eval-out \
  --out-csv studies/consolidated-2026-12-11/package-fix-2026-12-12/rerun_per_case_accuracy_tokens.csv \
  --out-step0-csv studies/consolidated-2026-12-11/package-fix-2026-12-12/rerun_per_case_step0_pre_payload_tokens.csv

# 4. Exercise patch_per_case_csv.py offline path against freshly scored eval-out
python3 studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/patch_per_case_csv.py \
  --eval-out studies/consolidated-2026-12-11/package-fix-2026-12-12/eval-out \
  --out-dir studies/consolidated-2026-12-11/package-fix-2026-12-12/patch-outputs \
  --no-write-raw

# 5. Exercise stat_tests.py, build_dashboard_data.py, make_report.py, verify_stat_tests.py, and regression suite
python3 studies/unofficial-on-off-stat-tests-2026-12-04/scripts/stat_tests.py \
  --data-dir studies/consolidated-2026-12-11/package-fix-2026-12-12/stat-tests
python3 studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py --verify-rerun
```

*(Note: transient duplicate `per_case_accuracy_tokens.csv` copies inside `patch-outputs/` and `stat-tests/`, and the verified `6.2 MB` `stat-tests/dashboard_data.json` copy, were removed after SHA verification to conserve `/workspace` disk space.)*

---

## 4. SHA-256 Comparison vs. Cleaned Canonical Artifacts

| Artifact | Offline Rerun Path | Offline Rerun SHA-256 | Canonical Cleaned SHA-256 | Exact Byte Match? |
|---|---|---|---|---|
| **Per-case accuracy & tokens CSV (`build_case_table.py`, default `eval-out`)** | `package-fix-2026-12-12/rerun_per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **YES (`6,254` rows, `0` diffs)** |
| **Per-case accuracy & tokens CSV (`build_case_table.py --eval-out`)** | `package-fix-2026-12-12/rerun_per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **YES** |
| **Per-case accuracy & tokens CSV (`patch_per_case_csv.py`)** | `package-fix-2026-12-12/patch-outputs/patch_report.json` (`recovered_csv_sha256`) | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **YES** |
| **Step-0 pre-payload companion CSV (`build_case_table.py --out-step0-csv`)** | `package-fix-2026-12-12/rerun_per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **YES** |
| **Merged `off \| U \| memory_rec_sum` result (`125 + 30`)** | `package-fix-2026-12-12/eval-out/result/.../BFCL_v4_memory_rec_sum_result.json` | `154d94a3fe85be86f653d368af27de43353614e5adc21fa6ac3491bbe9deed22` | `154d94a3fe85be86f653d368af27de43353614e5adc21fa6ac3491bbe9deed22` | **YES** |
| **Merged `off \| SX \| multi_turn_miss_func` result (`199 + 1`)** | `package-fix-2026-12-12/eval-out/result/.../BFCL_v4_multi_turn_miss_func_result.json` | `1f73de74d3e2f0d409260f0547bd487ec6535ccb338a371d64aaa0ca3df7e475` | `1f73de74d3e2f0d409260f0547bd487ec6535ccb338a371d64aaa0ca3df7e475` | **YES** |
| **Offline BFCL `off \| U \| memory_rec_sum` score** | `package-fix-2026-12-12/eval-out/score/.../BFCL_v4_memory_rec_sum_score.json` | `2a1f91f7abb04952f73e4102212cded4840629d29e030c8c561e651b38286b49` | `2a1f91f7abb04952f73e4102212cded4840629d29e030c8c561e651b38286b49` | **YES** |
| **Offline BFCL `off \| SX \| multi_turn_miss_func` score** | `package-fix-2026-12-12/eval-out/score/.../BFCL_v4_multi_turn_miss_func_score.json` | `36b19a98197a6cd6930125b9d36e5f1c653184d4ab5e54a95f6eab0976050c17` | `36b19a98197a6cd6930125b9d36e5f1c653184d4ab5e54a95f6eab0976050c17` | **YES** |
| **`accuracy_pairwise_tests.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/accuracy_pairwise_tests.csv` | `042799693777979c632cb38ff879ab5f17b8daae6e9aa39f574f3a07eb5a968c` | `042799693777979c632cb38ff879ab5f17b8daae6e9aa39f574f3a07eb5a968c` | **YES** |
| **`token_pairwise_tests.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/token_pairwise_tests.csv` | `6511fabd196bfb112296ad1a0157460ea9f962e74265d2bf8ca03d761f0aca74` | `6511fabd196bfb112296ad1a0157460ea9f962e74265d2bf8ca03d761f0aca74` | **YES** |
| **`s_vs_u_15pct_tests.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/s_vs_u_15pct_tests.csv` | `4f037a059dbd4a05063e0771de3f7ba679e0e94ab33599136a6e9bf80fc7bebc` | `4f037a059dbd4a05063e0771de3f7ba679e0e94ab33599136a6e9bf80fc7bebc` | **YES** |
| **`s_vs_u_prompt_token_tests.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/s_vs_u_prompt_token_tests.csv` | `2158064cd9969b4413dd7458bb21546662b34fae7a548c7cf9b7cf7ab0ac17c6` | `2158064cd9969b4413dd7458bb21546662b34fae7a548c7cf9b7cf7ab0ac17c6` | **YES** |
| **`independence_tokens.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/independence_tokens.csv` | `45353481e5e236e1631fc12e11413678b7529f191dfb83d1daa4c1890246839b` | `45353481e5e236e1631fc12e11413678b7529f191dfb83d1daa4c1890246839b` | **YES** |
| **`independence_accuracy.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/independence_accuracy.csv` | `b688d3e26d609b03792116912ae43c731a65469eac7a7a3620ef4a096602a7b9` | `b688d3e26d609b03792116912ae43c731a65469eac7a7a3620ef4a096602a7b9` | **YES** |
| **`xfire_strata_accuracy_tests.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/xfire_strata_accuracy_tests.csv` | `7c20868f0da28a0bd23764aab950c03f28ac48ba9ea60f6c238b88c177b345d5` | `7c20868f0da28a0bd23764aab950c03f28ac48ba9ea60f6c238b88c177b345d5` | **YES** |
| **`xfire_strata_token_tests.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/xfire_strata_token_tests.csv` | `05be44b5b4910bbe86801e78e3afdeac6df00742139c68aae7c97d51fcac3343` | `05be44b5b4910bbe86801e78e3afdeac6df00742139c68aae7c97d51fcac3343` | **YES** |
| **`xfire_summary_by_set.csv` (`stat_tests.py`)** | `package-fix-2026-12-12/stat-tests/xfire_summary_by_set.csv` | `3566fca351545b1fdeb8bd5644e23d8115ad6dda42b705bd13ca72c801836627` | `3566fca351545b1fdeb8bd5644e23d8115ad6dda42b705bd13ca72c801836627` | **YES** |
| **`dashboard_data.json` (`build_dashboard_data.py`, verified & removed)** | *(temporary in `stat-tests/`, removed to save 6.2 MB)* | `73bd192240ff56791f1988faf099cce98a7336d4c24e2d9434f7c574bc4b5d29` | `73bd192240ff56791f1988faf099cce98a7336d4c24e2d9434f7c574bc4b5d29` | **YES** |

Protected files verified untouched in this worktree:
- `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`: `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` (**unchanged**; differs on exactly the 3 recovered rows from archived reference mixed CSV `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b`)
- `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html`: `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd` (**unchanged**)

---

## 5. Four Multi-Session Scoring Slot Totals from the Offline Rerun

Extracted directly from `studies/consolidated-2026-12-11/package-fix-2026-12-12/rerun_per_case_accuracy_tokens.csv` (and cross-checked in `package_fix_verification.json` and `verify_stat_tests_rerun.json`):

| thinking | case_id | arm | prompt_tokens | output_tokens | rerun total / bills | expected cleaned total / bills | correct | Exact Match? |
|---|---|---|---:|---:|---|---|---:|---|
| `off` | `multi_turn_miss_func_178` | `SX` | `66,195` | `2,705` | **`68,900 / 13`** | **`68,900 / 13`** | `0` | **YES (`retry39` s1; `off_base` s3 `34,833/8` excluded)** |
| `off` | `multi_turn_miss_param_178` | `SX` | `69,963` | `1,643` | **`71,606 / 15`** | **`71,606 / 15`** | `0` | **YES (`off_base` s7; interrupted s6 `72,461/15` excluded)** |
| `off` | `multi_turn_long_context_67` | `SX` | `103,278` | `1,050` | **`104,328 / 13`** | **`104,328 / 13`** | `1` | **YES (`off_base` s8; interrupted s7 `5,689/2` excluded)** |
| `off` | `multi_turn_long_context_69` | `S` | `76,300` | `796` | **`77,096 / 11`** | **`77,096 / 11`** | `1` | **YES (`off_base` s9; interrupted s8 `29,138/5` excluded)** |

All `888` prerequisite slots (`111` prerequisite IDs/mode × `4` arms × `2` modes, including multi-session `on | memory_kv_prereq_22-student-0 | X` and `off | memory_rec_sum_prereq_2-customer-2 | U`) have **`0` rows and `0` tokens** in `rerun_per_case_accuracy_tokens.csv`.

---

## 6. Remaining Mismatches & Operational Boundary Notes

- **Remaining mismatches vs. cleaned recovered CSV (`90cb5c30…`) and derived statistical tables:** **`0`** (`25,016 / 25,016` scoring slots match BFCL `*_result.json` token sequences and `*_score.json` accuracy labels 1-to-1; `602 / 602` `verify_stat_tests.py` checks pass; `7 / 7` synthetic negative-injection regression unit tests pass).
- **Non-scoring run-spend ledger note (`evaluate_summary.json["ledger"]`):** In the read-only upstream evaluation tree (`/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/src/tool_compression/clean_start/evaluate.py`), `evaluate_summary.json["ledger"]` records cumulative financial `spend_usd` and `requests_billed` (`207` bills = `1,667,554` tokens across scoring + prerequisite bills) from `eval-out/bills.jsonl` for ceiling-audit accounting. No table builder, statistical test script, or dashboard builder reads `evaluate_summary.json["ledger"]["tokens"]`; `build_case_table.py` and `patch_per_case_csv.py` read `evaluate_summary.json` solely to enforce `official_settlement is False` and `ok is True`.

---

## 7. Governance & Git Confirmation

- **`official_settlement`:** Remains boolean/`"false"` across every script, CSV row, JSON verification summary, and report. No official settlement or READY claim is made.
- **No live calls or external writes:** Zero live API/provider calls, zero fly operations, zero writes to `/home/box/cos/*` or sibling worktrees, and zero changes to `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html`.
- **No push / no merge / no PR:** Committed locally on `agy/carbon-fix-eval-package-2026-12-12` only. `remote.origin.pushurl` verified as `disabled://no-push-jacky-forbid`. Nothing pushed, nothing merged, no PR opened, `pr_open.sh` not executed.
