# Independent Carbon-High Numerical & Methodological Critique: Post-Retry Scored Numbers & Recalculated Previous-Style Dashboard (`CARBON_CRITIQUE.md`)

## Summary Block

- **VERDICT (Canonical CSV & Recalculated Dashboard Arithmetic):** **`NO ARITHMETIC ERRORS`**
- **Canonical CSV & Dashboard Arithmetic Mismatches (`per_case_accuracy_tokens.csv`, `#packet`, live DOM):** **`0`** across **`14,858`** checked ledger items (`596` `#packet` records / `13,964` fields, `864` canonical displayed UI figures, `10` prose claims, `13` metadata fields, `7` scoring-packet checks) and **`19,416`** headless-Chrome rendered `<td>` cells across all **`103`** interactive UI states (`max |float diff| = 0.0`).
- **Scoring-Packet Prose Mismatches (`retry-score-2026-12-11/OUTPUTS.md`):** **`1`** prose-only prompt/output split typo at `OUTPUTS.md:39` (`74,565 prompt + 2,383 output` written in prose vs. exact `74,493 prompt + 2,455 output` in `bills.jsonl`, `result.json`, and `per_case_accuracy_tokens.csv`; sum `76,948` unchanged; **`0`** impact on CSV or dashboard).
- **Methodology & Packaging Criticisms (Separated from Arithmetic):** **`7`** (`6` statistical/methodological criticisms + `1` data-packaging governance criticism; catalogued in §7 and `mismatches.csv`).
- **Unfinished Scoring Slots in Updated CSV:** **`0`** (`25,016 / 25,016` finished slots across `6,254` rows × `4` arms; `0` blank cells across `262,668` cells).
- **Observed Settlement Status:** `official_settlement = false` everywhere (`6,254 / 6,254` CSV rows, `evaluate_summary.json`, `patch_report.json`, `merge_manifest.json`, `#packet` top-level + all `596` dataset records; zero `"READY"` or official claims in UI).
- **Protected Artifact SHA-256 Hashes Unchanged (Before & After):** **`YES`** (`per_case_accuracy_tokens.csv` = `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b`; `dashboard.html` = `6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67`).
- **Independence from Pre-Retry Audit:** **Confirmed.** The pre-retry Carbon audit (`agy/carbon-number-audit-2026-12-11` at `5182261`, which audited pre-retry CSV `6ec92559…` and old dashboard `dd713a84…`) was **not** treated as covering any post-retry figure, and neither `carbon-audit-2026-12-11/independent_audit.py` nor `build_recreated_dashboard.py` was reused as proof. Every post-retry figure was independently re-derived from raw sources by `independent_critique.py`.

---

## 1. Integrity Digests (Verified Read-Only Before & After)

All protected deliverables and reference inputs were hashed before any critique work began and re-hashed after `independent_critique.py` and headless-Chrome DOM verification completed:

| Artifact | Path | Expected SHA-256 | Start SHA-256 | End SHA-256 | Unchanged? |
|---|---|---|---|---|---|
| **Scored per-case CSV (canonical)** | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b` | `ab43ea20…86def2b` | `ab43ea20…86def2b` | **YES** |
| **Recalculated previous-style dashboard** | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67` | `6cd4b9fb…659ac67` | `6cd4b9fb…659ac67` | **YES** |
| **Preserved pre-retry CSV (`31` unfinished)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/refs/per_case_accuracy_tokens.csv` | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` | `6ec92559…5109e54` | `6ec92559…5109e54` | **YES** |
| **Preferred previous-style reference (orig)** | `/workspace/tc-dashboard-fix/src/dashboard.html` | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | `aa1582a8…ce91178d29` | `aa1582a8…ce91178d29` | **YES** |
| **Preferred previous-style reference (mirror)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/refs/preferred-previous-style-dashboard.html` | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | `aa1582a8…ce91178d29` | `aa1582a8…ce91178d29` | **YES** |
| **Retry-score output CSV mirror** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/per_case_accuracy_tokens.csv` | `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b` | `ab43ea20…86def2b` | `ab43ea20…86def2b` | **YES** |

All 6 local staged input digests in `retry-score-2026-12-11/refs/EXPECTED_HASHES.txt` (`RETRY_run.json`, `RETRY_spend.json`, `RETRY_bills.jsonl`, `RETRY_attempts.jsonl`, `per_case_accuracy_tokens.csv`, `preferred-previous-style-dashboard.html`) also matched bit-for-bit. `remote.origin.pushurl` remained `disabled://no-push-jacky-forbid`, zero live calls or flies were run, and no external repositories were touched.

---

## 2. Completeness & Cell-by-Cell Diff vs. Pre-Retry CSV (Check 1)

Independent row-by-row and cell-by-cell comparison of `raw-data/per_case_accuracy_tokens.csv` (`ab43ea20…`) against `retry-score-2026-12-11/refs/per_case_accuracy_tokens.csv` (`6ec92559…`):

1. **Row, set, mode, and slot completeness (`0` unfinished):**
   - **Data rows:** `6,254` (`header` at line `1`, data at lines `2–6255`), split into `3,127` `thinking_mode = on` rows (lines `2–3128`) and `3,127` `thinking_mode = off` rows (lines `3129–6255`) with identical ordered `(category, case_id)` sequences.
   - **Scoring sets (`14` sets in catalog order):** `multiple` (`200`), `parallel_multiple` (`200`), `live_multiple` (`1,053`), `live_parallel` (`2`), `live_parallel_multiple` (`24`), `live_irrelevance` (`372`), `live_relevance` (`11`), `multi_turn_base` (`200`), `multi_turn_miss_func` (`200`), `multi_turn_miss_param` (`200`), `multi_turn_long_context` (`200`), `memory_kv` (`155`), `memory_vector` (`155`), `memory_rec_sum` (`155`). Sum = `3,127` cases/mode.
   - **Prerequisites excluded:** `0` rows contain `prereq` in `case_id`.
   - **Unfinished scoring slots:** **`0`** across all `25,016` `(mode, case_id, arm)` slots (`finished_U == finished_S == finished_X == finished_SX == "1"` on `6,254 / 6,254` rows; `0` blank cells across all `6,254 × 42 = 262,668` cells).
   - **Row-level accounting invariants:** Across all `25,016` slots, `prompt_tokens + output_tokens == total_tokens` (`0` errors), `bills > 0` (`0` errors), `correct == correct_allids ∈ {"0", "1"}` (`0` errors), and `official_settlement == "false"` (`6,254 / 6,254` rows).
2. **Proof that ONLY the 31 previously unfinished `thinking-off` slots changed:**
   - Out of `6,254` rows (`262,668` cells):
     - **`6,223` rows are 100% bit-for-bit identical** across all `42` columns (`0` changed cells).
     - **Exactly `31` rows changed** (`346` cells total), matching the 31 pre-retry unfinished slots:
       1. **`30` rows — `off | memory_rec_sum` customer cases (`memory_rec_sum_0-customer-0` … `memory_rec_sum_29-customer-29`, CSV lines `6101–6130`):** Only arm-`U` fields (`finished_U: 0→1`, `correct_U`, `correct_allids_U`, `prompt_tokens_U`, `output_tokens_U`, `total_tokens_U`, `bills_U`) and `U`-paired turn-comparison fire flags (`x_fired: ""→0`, `s_changed: ""→1`, `x_vs_u_turns_compared: 0→1`, `s_vs_u_turns_compared: 0→1`, `s_vs_u_turns_changed: 0→1`) changed. All `S`, `X`, and `SX` columns on those 30 rows are **100% untouched**.
       2. **`1` row — `off | multi_turn_miss_func | multi_turn_miss_func_178` (CSV line `5369`):** Only arm-`SX` fields (`finished_SX: 0→1`, `correct_SX: ""→0`, `prompt_tokens_SX: ""→66195`, `output_tokens_SX: ""→2705`, `total_tokens_SX: ""→68900`, `bills_SX: 8→13`) and `sx_vs_s_turns_compared` (`4→6`) changed. All `U`, `S`, and `X` columns on line `5369` are **100% untouched**.

---

## 3. Scoring Correctness & Retry Packet Reconciliation (Check 2)

Independent parsing of the merged BFCL result files, BFCL `_score.json` outputs, `eval-out/score/data_*.csv`, `evaluate_summary.json`, `patch_report.json`, `retry39-live/bills.jsonl`, and `retry39-live/attempts.jsonl`:

| Quantity Re-derived from Raw BFCL Outputs | Independent Re-derivation | CSV / `patch_report.json` / `evaluate_summary.json` | Match? |
|---|---|---|---|
| `off \| memory_rec_sum \| U` result merge | `125` baseline + `30` retry = **`155`** unique IDs (`0` overlap, `0` baseline byte drift) | `155` finished rows (`merge_manifest.json`: `125 + 30 = 155`) | **MATCH** |
| `off \| memory_rec_sum \| U` overall correct / total | **`101 / 155`** (`65.16129032258065%`; `54` rows with `valid: false` in `_score.json`; `92/125` baseline + `9/30` retry) | CSV `sum(correct_U) = 101/155`; `_score.json` header `101/155`; `data_agentic.csv` `65.16%` | **MATCH** |
| Newly finished `30` customer `U` cases correct | **`9 / 30`** (`30.0%`; correct IDs: `customer-0, 1, 2, 4, 8, 9, 10, 14, 26`; `21` wrong) | CSV `9 / 30` on exact same 9 IDs; `patch_report.json` `u_customer_30_correct_count = 9` | **MATCH** |
| Newly finished `30` customer `U` billed tokens | **`76,948`** total (`74,493` prompt + `2,455` output across `33` bills; `+1,521,706` across `161` prereq bills = `1,598,654` model `U` total) | CSV `74,493` prompt + `2,455` output = `76,948` total (`33` bills); `evaluate_summary.json` `U` = `1,598,654` | **MATCH** *(see prose note below)* |
| `off \| multi_turn_miss_func \| SX` result merge | `199` baseline + `1` retry (`178`) = **`200`** unique IDs (`0` overlap, `0` baseline byte drift) | `200` finished rows (`merge_manifest.json`: `199 + 1 = 200`) | **MATCH** |
| `off \| multi_turn_miss_func \| SX` overall correct / total | **`100 / 200`** (`50.00000000000000%`; `100` rows with `valid: false` in `_score.json`; `100/199` baseline + `0/1` retry) | CSV `sum(correct_SX) = 100/200`; `_score.json` header `100/200`; `data_multi_turn.csv` `50.00%` | **MATCH** |
| Case `multi_turn_miss_func_178` (`SX`) correctness | **`0` (incorrect)** (`valid: false`, `multi_turn:instance_state_mismatch` on `TravelAPI` card balance `44620` vs `44420.0`) | CSV `correct_SX = 0`, `correct_allids_SX = 0`; `patch_report.json` `sx_case_178_correct = 0` | **MATCH** |
| Case `multi_turn_miss_func_178` (`SX`) billed tokens | **`68,900`** total (`66,195` prompt + `2,705` output across `13` bills in `retry39-live`) | CSV `66,195` prompt + `2,705` output = `68,900` total (`13` bills); `evaluate_summary.json` `SX` = `68,900` | **MATCH** |
| `tools_sha256` fire flags on 31 patched rows | Recomputed from baseline + `retry39-live` `attempts.jsonl` (`event == "sent"`) | `0` discrepancies across all 10 fire-flag columns on all 31 rows | **MATCH** |

### Flagged Scoring-Packet Prose Discrepancy (`0` CSV / Dashboard Impact)

- **Location:** `studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md`, line `39`.
- **Expected (from `retry39-live/bills.jsonl`, `BFCL_v4_memory_rec_sum_result.json`, and `per_case_accuracy_tokens.csv`):** `76,948` total billed tokens = **`74,493` prompt + `2,455` output** across `33` bills.
- **Found (in `OUTPUTS.md:39` prose):** `76,948` total billed tokens = **`74,565` prompt + `2,383` output** across `33` bills (`+72` prompt / `-72` output prose transcription split error).
- **Impact:** **Zero** on `per_case_accuracy_tokens.csv` (which stores the exact per-case `prompt_tokens_U` summing to `74,493` and `output_tokens_U` summing to `2,455`), **zero** on `evaluate_summary.json` (`74,493 + 1,449,847 prereq = 1,524,340` prompt; `2,455 + 71,859 prereq = 74,314` output), and **zero** on `dashboard.html` (which uses `total_tokens = 76,948`).

---

## 4. Same-Ground Rule & Keyed PRNG Audit (Checks 3 & 5)

### 4.1 Same-Ground Invariants (`0` Violations)

Across all `276` statistical tests in `#packet` (`168` `accuracy_vs_control` + `84` `token_vs_control` + `4` `independence_tokens` + `8` `independence_accuracy_multiplicative` + `8` `s_vs_x_accuracy` + `4` `s_vs_x_tokens`) and all `4,800` rendered p-value cells swept in headless Chrome:

1. **Same thinking mode:** Every test filters strictly to `thinking_mode == "on"` or `thinking_mode == "off"`.
2. **Same ordered scoring `case_id`s (`prerequisites excluded`):** Every pairwise or 4-arm comparison subsets all compared arms to the exact same ordered vector of scoring `case_id`s (`assert ids_A == ids_B`).
3. **Same pairing rule & UI defaults:** Default `Auto` accuracy pairing resolves to `all_ids` for `thinking-on` and `both_finished` for `thinking-off`; token tests always use `both_finished`. With `0` unfinished scoring slots remaining in either thinking mode (`25,016 / 25,016` finished), `all_ids` and `both_finished` evaluate on the exact same `3,127` scoring `case_id`s per mode (`n_tok == n_acc` on every set, including `off | memory_rec_sum` `n = 155` and `off | multi_turn_miss_func` `n = 200`).

### 4.2 Keyed PRNG Implementation Verification

Independent recomputation confirmed that `#packet` matches the locked PRNG formula to machine precision (`max |float diff| = 0.0` across all `13,964` packet fields):
- Initial state `acc = 20261204`; for each `key` in `keys`, `acc = (acc * 1_000_003 + sum(ord(ch) for ch in str(key))) % (1 << 32)`, seeding `numpy.random.default_rng(acc)` (`PCG64`).
- Verified exact stream keys:
  - Token sign-flip permutation ($n > 16$, $B = 10{,}000$): `("perm", f"{mode}|{cat}|{arm_a}|{arm_b}")` (exact $2^n$ enumeration used for $n \le 16$: `live_parallel` $n=2$, `live_relevance` $n=11$).
  - Token paired case bootstrap ($B = 10{,}000$): `("boot", f"{mode}|{cat}|{arm_a}|{arm_b}")`.
  - Token multiplicative independence ($B = 10{,}000$): `("indep_tok", f"{mode}|{cat}")`.
  - Accuracy multiplicative independence ($B = 10{,}000$, zero skips): `("indep_acc_mult", f"{mode}|{cat}|all_ids")`.
- *(Note: While the arithmetic matches this specification 100%, `rng_for` contains a structural ASCII-sum collision bug between `"perm"` and `"boot"` — documented under Methodology Criticism **M1** in §7.)*

---

## 5. Complete Re-derivation of `#packet`, Changed Slices & Live DOM (Check 4)

### 5.1 Verification Scope Summary (`0` Dashboard / Packet Mismatches)

| Verification Layer | Scope Checked | Count Checked | Mismatches |
|---|---|---:|---:|
| `#packet` top-level metadata | `official_settlement`, `raw_csv_sha256`, `seed`, `b_boot`, `b_perm`, `default_pairing`, `same_ground_rule` | `13` fields | **`0`** |
| `#packet` dataset records & fields | `raw_accuracy` (`56`), `accuracy_vs_control` (`168`), `token_vs_control` (`84`), `token_threshold_tests` (`252`), `independence_tokens` (`4`), `independence_accuracy_multiplicative` (`8`), `s_vs_x_accuracy` (`8`), `s_vs_x_tokens` (`4`), `s_vs_x_token_thresholds` (`12`) | `596` records (`13,964` fields) | **`0`** |
| Canonical formatted UI table figures | All distinct `(view, mode, set, pairing_rule, arm/pair, metric)` values + NA masks across `Results`, `Independence`, `S vs X` | `864` figures | **`0`** |
| Rendered prose & layout invariants | `Overview` cards, `Data & methods` numerical claims, `200px` previous-style dark rail, CSS palette, 3-row sticky `thead`, zero `"READY"` text | `10` checks | **`0`** |
| Headless-Chrome interactive states | `72` `Results` + `9` `Independence` + `18` `S vs X` + `3` `Overview` + `1` `Data & methods` (`/usr/bin/google-chrome` via `playwright-core`) | `103` states | **`0`** |
| Headless-Chrome rendered `<td>` cells | `12,504` numeric/decision cells (`.sig` iff unrounded `p < 0.05`) + `6,912` diagonal `.na` cells + `4,800` p-value tooltips | **`19,416` cells** | **`0`** |

### 5.2 Independently Re-derived Post-Retry Changed Slices (`thinking-off`)

Because all `25,016` scoring slots are now finished, `both_finished` (default for `thinking-off`) and `all_ids` yield identical statistics on every set:

| Slice (`thinking-off`, `both_finished` = `all_ids`) | UI State | `n` | Accuracy (`arm` vs `U`, discordant `+b/-c`, exact 2-sided McNemar `p`) | `ΣT_A` / `ΣT_B` | `Save` (`exact` → UI) | `Tok/case` (`exact` → UI) | `@ p=0.05` (`exact` → UI) | `p (>0%)` (`exact` → UI) | Thresholds `10% \| 15% \| 20%` | Verdict |
|---|---|---:|---|---:|---|---|---|---|---|---|
| `memory_rec_sum` · `Raw U, S, X, SX` | `U, S` shown; `X, SX` `NA` | `155` | `U`: `101/155` (`65.1613%` → **`65.2%`**); `S`: `106/155` (`68.3871%` → **`68.4%`**); `[emb X: 105/155 = 67.7419% → 67.7%; SX: 119/155 = 76.7742% → 76.8%]` | — | — | — | — | — | — | **MATCH** |
| `memory_rec_sum` · `S vs U` | **Displayed** | `155` | `106/155` vs `101/155`, `+20/-15`, `p = 0.499560` → **`0.500`** | `904,534` / `686,381` | `-31.7831%` → **`-31.8%`** | `-1407.439` → **`-1.4k`** | `-70.1545%` → **`-70.2%`** | `0.99950005` (`9995/10000` ≥ obs) → **`1.000`** | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `memory_rec_sum` · `X vs U` | Masked `NA` (`0/155` X cues; in `#packet`) | `155` | `105/155` vs `101/155`, `+12/-8`, `p = 0.503445` (`0.503`) | `711,846` / `686,381` | `-3.7100%` (`-3.7%`) | `-164.290` (`-164`) | `-11.4481%` (`-11.4%`) | `0.803820` (`8038/10000`) (`0.804`) | `1.000 \| 1.000 \| 1.000` (`p>10% = 0.9998`) | **MATCH** |
| `memory_rec_sum` · `SX vs U` | Masked `NA` (`0/155` X cues; in `#packet`) | `155` | `119/155` vs `101/155`, `+24/-6`, `p = 0.001431` (`0.001`) | `941,740` / `686,381` | `-37.2037%` (`-37.2%`) | `-1647.477` (`-1.6k`) | `-49.6901%` (`-49.7%`) | `1.000000` (`10000/10000`) (`1.000`) | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `multi_turn_miss_func` · `SX vs U` | Masked `NA` (`0/200` X cues; in `#packet`) | `200` | `100/200` (`50.0%`) vs `101/200` (`50.5%`), `+19/-20`, `p = 1.000000` (`1.000`) | `9,541,938` / `12,683,043` | `+24.7662%` (`+24.8%`) | `+15705.525` (`+15.7k`) | `+22.3053%` (`+22.3%`) | `0.00009999` (`0/10000` ≥ obs) (`<0.0001`) | `<0.0001 \| <0.0001 \| 0.0005` (`p>20% = 0.000500`) | **MATCH** |

### 5.3 Full 14-Set Verification Across Both Modes (`Results`, `Independence`, `S vs X`)

All `14` sets in `thinking-on` and the remaining `13` unmasked `S vs U` rows in `thinking-off` were independently recomputed from `per_case_accuracy_tokens.csv` (see full 14,858-row ledger in `checked_figures.csv`):

- **`Results` (`S vs U`, all 14 sets × 2 modes + `X vs U` & `SX vs U` on `memory_kv` and `memory_vector`):**
  - `thinking-on` (`n = 3,127` across 14 sets): `multiple` (`92.5%` vs `93.0%`, `p=1.000`, `Save=+3.9%`, `+30`, `@p=0.05=+3.2%`, `p<0.0001`), `parallel_multiple` (`81.5%` vs `84.0%`, `p=0.302`, `+2.3%`, `+22`, `+0.8%`, `p=0.002`), `live_multiple` (`75.5%` vs `76.1%`, `p=0.576`, `+2.8%`, `+39`, `+2.2%`, `p<0.0001`), `live_parallel` (`n=2`, `100.0%` vs `100.0%`, `p=1.000`, `+0.1%`, `+1`, `-0.9%`, exact `p=0.500`), `live_parallel_multiple` (`n=24`, `70.8%` vs `66.7%`, `p=1.000`, `+2.6%`, `+34`, `+1.7%`, `p<0.0001`), `live_irrelevance` (`76.6%` vs `75.5%`, `p=0.388`, `+2.0%`, `+29`, `+0.6%`, `p=0.006`), `live_relevance` (`n=11`, `63.6%` vs `72.7%`, `p=1.000`, `+1.5%`, `+22`, `-4.2%`, exact `p=0.375`), `multi_turn_base` (`63.0%` vs `59.5%`, `p=0.360`, `+22.5%`, `+14.2k`, `+20.3%`, `p<0.0001`), `multi_turn_miss_func` (`51.5%` vs `48.5%`, `p=0.461`, `+19.3%`, `+19.4k`, `+14.3%`, `p<0.0001`), `multi_turn_miss_param` (`47.5%` vs `47.0%`, `p=1.000`, `+18.9%`, `+14.9k`, `+16.1%`, `p<0.0001`), `multi_turn_long_context` (`57.5%` vs `54.5%`, `p=0.451`, `+13.3%`, `+21.9k`, `+7.0%`, `p=0.0003`), `memory_kv` (`U=77.4%`, `S=74.2% p=0.473 Save=+12.7% p=0.012`; `X=79.4% p=0.736 Save=-2.7% p=0.650`; `SX=78.1% p=1.000 Save=+6.4% p=0.106`), `memory_vector` (`U=79.4%`, `S=78.1% p=0.856 Save=+40.2% p=0.055`; `X=83.9% p=0.210 Save=+30.3% p=0.273`; `SX=84.5% p=0.169 Save=+22.5% p=0.384`), `memory_rec_sum` (`80.0%` vs `79.4%`, `p=1.000`, `+4.4%`, `+292`, `-12.3%`, `p=0.334`).
  - `thinking-off` (`n = 3,127` across 14 sets): `multiple` (`93.5%` vs `93.0%`, `p=1.000`, `+4.0%`, `+29`, `+3.8%`, `p<0.0001`), `parallel_multiple` (`87.5%` vs `88.0%`, `p=1.000`, `+2.9%`, `+25`, `+2.7%`, `p<0.0001`), `live_multiple` (`77.6%` vs `77.0%`, `p=0.362`, `+3.0%`, `+38`, `+2.9%`, `p<0.0001`), `live_parallel` (`n=2`, `100.0%` vs `100.0%`, `p=1.000`, `+1.8%`, `+11`, `+1.6%`, exact `p=0.250`), `live_parallel_multiple` (`n=24`, `70.8%` vs `75.0%`, `p=1.000`, `+3.0%`, `+38`, `+2.6%`, `p<0.0001`), `live_irrelevance` (`79.6%` vs `79.3%`, `p=1.000`, `+3.5%`, `+45`, `+3.2%`, `p<0.0001`), `live_relevance` (`n=11`, `81.8%` vs `72.7%`, `p=1.000`, `+3.0%`, `+39`, `+2.3%`, exact `p=0.0005`), `multi_turn_base` (`68.5%` vs `67.0%`, `p=0.701`, `+23.2%`, `+11.2k`, `+21.9%`, `p<0.0001`), `multi_turn_miss_func` (`50.5%` vs `50.0%`, `p=1.000`, `+21.8%`, `+13.8k`, `+19.3%`, `p<0.0001`), `multi_turn_miss_param` (`48.0%` vs `50.5%`, `p=0.424`, `+21.8%`, `+12.6k`, `+20.2%`, `p<0.0001`), `multi_turn_long_context` (`61.0%` vs `57.0%`, `p=0.169`, `+9.4%`, `+10.0k`, `+5.7%`, `p<0.0001`), `memory_kv` (`U=45.2%`, `S=34.8% p=0.029 Save=+16.3% p=0.002`; `X=52.9% p=0.081 Save=-42.5% p=1.000`; `SX=52.3% p=0.126 Save=-7.6% p=0.925`), `memory_vector` (`U=49.7%`, `S=58.1% p=0.066 Save=+16.9% p<0.0001`; `X=49.7% p=1.000 Save=-11.8% p=0.982`; `SX=52.9% p=0.542 Save=+19.7% p<0.0001`), `memory_rec_sum` (`65.2%` vs `68.4%`, `p=0.500`, `-31.8%`, `-1.4k`, `-70.2%`, `p=1.000`).
- **`Independence` (`memory_kv` & `memory_vector` only, `n = 155`, 2-sided multiplicative $S \times X = SX$, gate $p = 0.05$):**
  - `on | memory_kv`: tok `+6.4%` vs pred `+10.3%`, `p = 0.637` (`retain`); acc `78.1%` vs pred `76.0%`, `p = 0.693` (`retain`).
  - `on | memory_vector`: tok `+22.5%` vs pred `+58.3%`, `p = 0.0498` (`498/10001 = 0.049795 < 0.05`, expanded precision, `reject`); acc `84.5%` vs pred `82.5%`, `p = 0.645` (`retain`).
  - `off | memory_kv`: tok `-7.6%` vs pred `-19.3%`, `p = 0.201` (`retain`); acc `52.3%` vs pred `40.8%`, `p = 0.059` (`retain`).
  - `off | memory_vector`: tok `+19.7%` vs pred `+7.2%`, `p = 0.045` (`reject`); acc `52.9%` vs pred `58.1%`, `p = 0.469` (`retain`).
- **`S vs X` (`memory_kv` & `memory_vector` only, `n = 155`, `arm_A = S`, `arm_B = X`):**
  - `on | memory_kv`: `74.2%` vs `79.4%` (`p = 0.229`); `Save = +14.9%`, `+1.8k`, `@ p=0.05 = +5.8%`, `p(>0%) = 0.007`; thresholds `0.194 | 0.505 | 0.834`.
  - `on | memory_vector`: `78.1%` vs `83.9%` (`p = 0.163`); `Save = +14.1%`, `+1.3k`, `@ p=0.05 = -3.4%`, `p(>0%) = 0.098`; thresholds `0.338 | 0.545 | 0.740`.
  - `off | memory_kv`: `34.8%` vs `52.9%` (`p = 0.0005`); `Save = +41.3%`, `+3.3k`, `@ p=0.05 = +33.6%`, `p(>0%) < 0.0001`; thresholds `<0.0001 | <0.0001 | <0.0001`.
  - `off | memory_vector`: `58.1%` vs `49.7%` (`p = 0.105`); `Save = +25.7%`, `+1.2k`, `@ p=0.05 = +19.2%`, `p(>0%) < 0.0001`; thresholds `0.0002 | 0.004 | 0.076`.
- **NA masking & previous-style preservation:** Confirmed in headless Chrome that `X` and `SX` render as gray-and-diagonal `.na` on all 12 sets outside `memory_kv` and `memory_vector` (with exact partial-coverage tooltips on `multiple` `4/200 = 2.0%`, `parallel_multiple` `3/200 = 1.5%`, `live_multiple` `13/1053 = 1.2%`, `live_irrelevance` `8/372 = 2.2%`, and `0/n` on the remaining 8 sets), and that the `200px` dark left rail, 5-view navigation, CSS palette (`#f3f2ee` / `#1f1e1b` / `#2f5d3a`), sticky 3-row `thead`, and `colspan="4"` token-save geometry match `preferred-previous-style-dashboard.html` (`aa1582a8…`).

---

## 6. Explicit Verdict on Arithmetic vs. Methodology (Check 6)

1. **Canonical CSV & Dashboard Arithmetic Verdict:** **`NO ARITHMETIC ERRORS`** (`0` mismatches across `per_case_accuracy_tokens.csv`, `#packet`, and `dashboard.html`). Also verified: `0` same-ground pairing violations, `0` sign reversals of token savings (`Save = 1 − ΣT_A/ΣT_B` and `Tok/case = (ΣT_B − ΣT_A)/n` consistently positive iff `A` uses fewer tokens than `B`), and `0` accidental one-sided vs. two-sided mixups (McNemar and `Independence` strictly two-sided; token-saving `p (>0%)` and `10%/15%/20%` thresholds strictly one-sided).
2. **Scoring-Packet Prose Discrepancy (`1` item, `0` CSV/dashboard impact):** `retry-score-2026-12-11/OUTPUTS.md:39` (`74,565 prompt + 2,383 output` written in prose vs. exact `74,493 prompt + 2,455 output` = `76,948` total; detailed in §3).
3. **Methodology & Packaging Criticisms (`7` items):** Even though every displayed figure matches `METHODS.md` arithmetically, independent review identified **7 methodological and packaging criticisms** listed in §7 below (and machine-readably in `mismatches.csv`).

---

## 7. Methodology & Packaging Criticisms (Even Where Arithmetic Matches `METHODS.md`)

| ID | Cell / Component Path | Ideal / Expected Methodological Reference | Found in Implementation / Dashboard | Critique & Quantitative Sensitivity |
|---|---|---|---|---|
| **M1** | `PRNG: rng_for("perm", key)` vs `rng_for("boot", key)` *(all `88` token pairs)* | Statistically independent PRNG seeds across distinct test families (`perm` vs `boot`) and non-commutative hashing across arm order (`S\|X` vs `X\|S`) | `sum(ord(c) for c in "perm") == 436 == sum(ord(c) for c in "boot")` (`112+101+114+109 == 98+111+111+116`), causing **`88 / 88` (`100%`) seed collisions** (`184` streams → only `96` unique 32-bit seeds) + anagram collision (`"on\|memory_kv\|S\|X"` == `"on\|memory_kv\|X\|S"` = `1036550885`) | Because `rng_for` sums character code points without position weights, `rng_for("perm", stream)` and `rng_for("boot", stream)` initialize `PCG64` with the **identical seed** on every pair, drawing sign-flips and bootstrap indices from the exact same underlying random word sequence. *Sensitivity check:* Re-keying all unmasked pairs with collision-free `SHA-256` seeds moves `@ p=0.05` by at most `1.265 pp`, moves `p_perm` by at most `0.0084`, and flips **`0`** `p < 0.05` decisions. |
| **M2** | `Results \| off \| memory_rec_sum \| S vs U \| Token-save` *(and masked `X/SX vs U`)* | Isolate tool-schema compression from upstream prerequisite `forced_quit` summary truncation, account for persona-chain cluster correlation, and guard heavy-tailed loop outliers | `Save = -31.8%` (`-31.7831%`), `Tok/case = -1.4k` (`-1407.4`), `@ p=0.05 = -70.2%` (`-70.1545%`), `p (>0%) = 1.000` (`0.999500`) | Two non-tool artifacts drive the post-retry jump from `-6.9%` (`n=125`) to `-31.8%` (`n=155`): **(a)** In `retry39-live`, `U` hit BFCL's 20-step `forced_quit=true` cap on `prereq_4` and `prereq_5`, leaving `U` with a shorter/degraded recursive summary injected into all 30 downstream customer queries — creating an **exact invariant `+790` prompt-token offset on every 1-bill `S vs U` customer pair** (`S` `~2,930` vs `U` `~2,140` prompt tokens despite `S` compressing tools, while `U` scored `9/30 = 30.0%` vs `S` `13/30 = 43.3%`). Case-level i.i.d. resampling treats one shared upstream prerequisite state across 30 customer queries as 30 independent draws. **(b)** One runaway 21-bill loop on `memory_rec_sum_14-customer-14` (`S = 132,391` vs `U = 2,420` tok = `59.6%` of the entire `-218,153` 155-case deficit) drags `Save` from **`-12.89%`** (other 154 cases) to **`-31.78%`** and plunges percentile-bootstrap `@ p=0.05` to **`-70.2%`**. |
| **M3** | `per_case_accuracy_tokens.csv \| off \| multi_turn_miss_func_178 (SX)` vs `3` baseline multi-session slots | Uniform billing rule across all `6,254` rows: either completed-trajectory bills only, or cumulative provider bills across aborted + restarted sessions | `miss_func_178` (`SX`) uses retry-only `68,900` tok (`13` bills, dropping `8` baseline aborted session-3 bills = `34,833` tok), whereas `build_case_table.py` summed aborted + completed sessions on `3` baseline `off` slots, including **displayed** `multi_turn_long_context_69` (`S`: `+29,138` aborted session-8 tok + `77,096` session-9 tok = `106,234` tok, `16` bills) | Creates a minor within-CSV estimand inconsistency (`30` `memory_rec_sum` `U` customer rows are unaffected because baseline `bills_U = 0` and `retry39-live` had `0` partial bills on scoring customer cases). *Sensitivity:* Adding the `34,833` aborted tokens to `miss_func_178` (`SX`, NA-masked in UI) changes `SX vs U` `Save` from `+24.77%` (`+24.8%`) to `+24.49%` (`+24.5%`). Stripping the `29,138` aborted tokens from displayed `off \| multi_turn_long_context_69` (`S`) raises `S vs U` `Save` from `+9.43%` (**`+9.4%`**) to `+9.56%` (**`+9.6%`**). |
| **M4** | `Results \| Summary Token-save` (`@ p=0.05` vs `p (>0%)`) | Confidence bound and p-value at `0%` derived from dual test families, with small-$n$ / heavy-skewness calibration caveats | `@ p=0.05` (case-level percentile bootstrap) sits adjacent to `p (>0%)` (within-case sign-flip permutation), producing **`2` unmasked duality disagreements** where `@ p=0.05 > 0%` yet `p (>0%) >= 0.05`: `on \| memory_vector \| S vs U` (`+1.8%` vs `p = 0.055`) and `off \| live_parallel \| S vs U` (`n = 2`, `+1.6%` vs `p = 0.250`) | On `on \| memory_vector`, `~36.8%` ($e^{-1}$) of bootstrap draws omit the single `645k`-token outlier (`p_boot(>0%) = 0.0365 < 0.05`), whereas every sign-flip permutation retains it (`p_perm = 0.0552`). At $n = 2$ (`off \| live_parallel`), naive percentile bootstrap cannot fall below $\min_i s_i = +1.6\%$, severely under-covering relative to exact $2^{-2} = 0.250$ permutation bounds. Also, `np.quantile(boot, 0.05)` (linear interpolation at index `499.95`) vs. discrete order statistic `boot[499]` (exact inverse of `(1+k)/10001 <= 0.05`) shifts 1-decimal display by `0.1%` on `1` unmasked row (`off \| memory_kv \| X vs U`: `-58.5%` vs `-58.6%`). |
| **M5** | `Results \| multi_turn_long_context \| S vs U` (`Thresholds` toggle & ratio-of-sums weighting) | Visible baseline denominator scale / unweighted case-median diagnostic, and caution against evaluating fixed `10%/15%/20%` total-token cutoffs on payload-inflated denominators | Default `Summary` view properly shows `+13.3% \| +21.9k \| +7.0% \| 0.0003` (`on`) and `+9.4% \| +10.0k \| +5.7% \| <0.0001` (`off`), **but** toggling `Thresholds` still renders unadjusted `0.193 \| 0.687 \| 0.967` (`on`) and `0.589 \| 0.996 \| 1.000` (`off`) against `2.61×` / `2.19×` payload-diluted `ΣT_U`, while hiding `U tok/case` and median case saving in hover-only tooltips | Fixed `10%/15%/20%` total-token thresholds conflate `~27.8%` Step-0 tool-schema compression (`217,274` tokens saved at `(0,0)`, identical to `multi_turn_base`) with `~55%–63%` uncompressible post-Step-0 tool-return payloads and `~2.8×` wider bootstrap SD. Moreover, size-weighted `1 − ΣT_A/ΣT_B` weights cases by `T_{U,i}`, pulling `off \| multi_turn_long_context` cohort `Save` to `+9.4%` when unweighted median per-case saving is **`+15.1%`** (`175/200` cases saved), and inflating `on \| memory_vector` cohort `Save` to `+40.2%` when median per-case saving is **`+12.5%`**. |
| **M6** | `Independence \| on \| memory_vector \| tok_p` (`0.0498 → reject`) & `Results \| Accuracy H0` | Report Monte Carlo boundary uncertainty near `0.05`, note pass/fail asymmetry of risk-ratio accuracy multiplicativity, and note unadjusted multiplicity | `on \| memory_vector` token indep `p = 498/10001 = 0.049795` (`0.0498`, green `reject`); accuracy indep tests `acc_SX * acc_U = acc_S * acc_X`; green `.sig` uses unadjusted per-cell $\alpha = 0.05$ across `36` unmasked accuracy tests | At $B = 10{,}000$ and $p \approx 0.05$, Monte Carlo SE is $\sqrt{0.05\times 0.95/10000} \approx 0.00218$, so `p = 0.049795` sits `< 0.1` MC SD below the hard `0.05` `reject`/`retain` gate. Accuracy risk-ratio multiplicativity is not invariant to flipping pass ($Y$) vs. error ($1-Y$) and allows `predicted_acc_SX > 100%`. Across all `36` unmasked McNemar accuracy tests vs. `U`, only `1` cell has $p < 0.05$ (`off \| memory_kv \| S vs U`, $p = 0.029$), which does not survive 14-set Holm correction ($p_{\text{Holm}} = 0.406$). |
| **M7** | `studies/consolidated-2026-12-11/raw-data/*` sibling files & UI `Accuracy pairing` toggle | Keep sibling derived tables in `raw-data/` synchronized with `per_case_accuracy_tokens.csv` (or clearly archived as pre-retry) | `12` sibling derived files in `raw-data/` (`packet_manifest.json`, `accuracy_pairwise_tests.csv`, `token_pairwise_tests.csv`, `dashboard_data.json`, `s_vs_u_15pct_tests.csv`, `s_vs_u_prompt_token_tests.csv`, `independence_*.csv`, `xfire_*.csv`, `verify_result.json`) still reflect pre-retry SHA `6ec92559…` (`off \| memory_rec_sum` `n = 125`) | `recreated/dashboard.html` reads `per_case_accuracy_tokens.csv` directly and is **unaffected**, but co-locating stale pre-retry derived CSVs beside the updated canonical CSV in `raw-data/` risks downstream confusion. Also note that with `0` unfinished slots remaining, the UI `Accuracy pairing: Auto \| All ids \| Both finished` control is now a pure numeric no-op across all views. |

---

## 8. Deliverables in This Critique Folder

All files written by this review reside under `studies/consolidated-2026-12-11/dashboards/recreated/carbon-critique-scored-2026-12-11/`:

1. `CARBON_CRITIQUE.md` — this independent critique report (`official_settlement = false`).
2. `independent_critique.py` — deterministic, offline standalone recomputation and headless-Chrome DOM verification script (verifies before/after SHA-256 digests of all protected files).
3. `checked_figures.csv` — `14,858`-row machine-readable verification ledger covering `#packet` metadata, all `596` `#packet` records (`13,964` fields), all `864` canonical displayed UI figures, `10` DOM prose/layout checks, and `7` scoring-packet checks.
4. `mismatches.csv` — structured machine-readable ledger separating canonical CSV/dashboard arithmetic errors (`0` rows), scoring-packet prose errors (`1` row: `OUTPUTS.md:39`), and methodology/governance criticisms (`7` rows).
5. `critique_summary.json` — complete JSON digest of hashes, completeness counts, re-derived BFCL scores, full-precision post-retry changed slices, DOM sweep counts, and methodology sensitivity diagnostics.
