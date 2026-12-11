# Carbon-High Figure & Previous-Style Dashboard Audit (`DASHBOARD_AUDIT.md`)

- **Audit Date:** `2026-12-12`
- **Worktree:** `/workspace/worktrees/personal/tool-compression/carbon-dashboard-audit-recovered-2026-12-12`
- **Branch:** `agy/carbon-dashboard-audit-recovered-2026-12-12` (base `82d1d71678f6b68df54eb98c07390fa6120b64c8`)
- **Settlement Status:** `official_settlement: false` everywhere (unofficial consolidation; **not** official and **not** READY)
- **Execution & Git Governance:** Strictly offline (`0` live API/provider calls; `0` evaluation flies started, stopped, or resumed). Local commit only on `agy/carbon-dashboard-audit-recovered-2026-12-12`; **nothing pushed, nothing merged, no PR opened, `pr_open.sh` not run** (`remote.origin.pushurl = disabled://no-push-jacky-forbid`; `main` remains `d6be196`).

---

## 1. Audited & Delivered Artifacts (SHA-256 Integrity Ledger)

| Role | Path | SHA-256 | `official_settlement` | Status |
|---|---|---|---|---|
| **Canonical recovered per-case CSV** (`6,254` rows, `25,016` scoring slots, `0` unfinished, succeeded-run tokens only) | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `false` (`6,254 / 6,254` rows) | **VERIFIED CLEAN (untouched)** |
| **Companion Turn-0 Step-0 pre-payload CSV** (`bills × P(0,0)`) | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | `false` (`6,254 / 6,254` rows) | **VERIFIED CLEAN (untouched)** |
| **Locked previous-style UI reference** (`[t84u]` layout) | `/workspace/tc-dashboard-fix/src/dashboard.html` | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | `false` | **READ-ONLY STYLE LOCK (untouched)** |
| **Recovered dashboard audited** (in-tree baseline) | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd` | `false` (top-level & `862 / 862` records) | **AUDITED & KEPT UNTOUCHED** *(see §2.4)* |
| **New audited recreated dashboard** (`[t84u]` previous style + `D1–D5` fixes) | `studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/dashboard.html` | `2690833d1b998ca6aca96224ebbfca510fa90b059be6658f9aa52e7f0161af99` | `false` (top-level & `862 / 862` records) | **BUILT & DOM-VERIFIED (`144` states, `0` mismatches)** |
| **Reproducible builder & headless-DOM verifier** | `studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/scripts/{build_audited_dashboard.py, verify_audited_dashboard.py}` | — | `false` enforced | **VERIFIED** |

---

## 2. Independent Audit of Recovered Per-Case Figures (`90cb5c30…` & `0ab8961c…`)

Without importing `build_case_table.py`, all `6,254` rows × `42` columns (`262,668` cells) of `raw-data/per_case_accuracy_tokens.csv` and all `6,254` rows × `16` columns (`100,064` cells) of `raw-data/per_case_step0_pre_payload_tokens.csv` were independently verified against:
- Study catalog `/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json`
- Raw bill & attempt ledgers (`121,809` completed billed HTTP-200 requests across `3` files):
  1. `/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on/{bills.jsonl, attempts.jsonl, result/**, score/**}` (`65,054` bills; `5` failed HTTP attempts in `attempts.jsonl`, `0` in `bills.jsonl`)
  2. `/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off/{bills.jsonl, attempts.jsonl, result/**, score/**}` (`56,548` bills; `199` failed HTTP attempts in `attempts.jsonl`, `0` in `bills.jsonl`)
  3. `studies/consolidated-2026-12-11/retry-score-2026-12-11/{inputs/retry39-live/bills.jsonl, inputs/retry39-live/attempts.jsonl, eval-out/result/**, eval-out/score/**}` (`207` bills; `0` failed HTTP attempts)

### 2.1 Whole-Table Invariants Verified (`0` Errors Found in `90cb5c30…`)

1. **Catalog & completeness (`3,127` scoring cases × `2` modes = `6,254` rows across `14` sets):**
   - Exact `14` scoring sets in catalog order: `multiple` (`200`), `parallel_multiple` (`200`), `live_multiple` (`1,053`), `live_parallel` (`2`), `live_parallel_multiple` (`24`), `live_irrelevance` (`372`), `live_relevance` (`11`), `multi_turn_base` (`200`), `multi_turn_miss_func` (`200`), `multi_turn_miss_param` (`200`), `multi_turn_long_context` (`200`), `memory_kv` (`155`), `memory_vector` (`155`), `memory_rec_sum` (`155`).
   - `finished_U = finished_S = finished_X = finished_SX = 1` on `6,254 / 6,254` rows (`0` unfinished scoring slots out of `25,016`).
2. **Succeeded-run-only token binding (`25,016 / 25,016` slots):**
   - Every scored `(thinking_mode, case_id, arm)` slot matches **1-to-1 and step-for-step** the single succeeded `(source, session)` in `bills.jsonl` whose `(prompt_tokens, output_tokens)` sequence equals `flatten(input_token_count)` and `flatten(output_token_count)` in `BFCL_v4_<category>_result.json` (`len(matched_sessions) == 1` and `matched_session == max_session` on all `25,016` slots).
   - Zero failed HTTP attempts (`0 / 204`) and zero aborted/interrupted earlier-session bills enter any scored column.
3. **Exact token accounting (`prompt_tokens + output_tokens`, no cost, no cache-hit adjustment):**
   - `prompt_tokens_{arm} + output_tokens_{arm} == total_tokens_{arm}` holds identically on `25,016 / 25,016` slots (`0` discrepancies).
   - Across all `121,809` bills, `prompt_cache_hit_tokens + prompt_cache_miss_tokens == prompt_tokens` (`0` inconsistencies) and `0 <= reasoning_tokens <= output_tokens` (`0` bounds errors; `reasoning_tokens` is billed inside `output_tokens` and never double-added). Zero USD conversion and zero cache-hit discounting are applied anywhere.
   - In `per_case_step0_pre_payload_tokens.csv`, `t0s0_prompt_tokens_{arm}` equals the exact `(turn=0, step=0)` bill's `prompt_tokens` from that succeeded session, `bills_{arm}` equals the succeeded session's bill count, and `pre_payload_tokens_{arm} == bills_{arm} * t0s0_prompt_tokens_{arm}` on `25,016 / 25,016` slots.
4. **Accuracy & fire-flag consistency (`25,016 / 25,016` slots & `62,540 / 62,540` fire-flag cells):**
   - Every `correct_{arm}` and `correct_allids_{arm}` value matches `BFCL_v4_<category>_score.json` (`off` `memory_rec_sum` `U` and `multi_turn_miss_func` `SX` overlaid from `retry-score-2026-12-11/eval-out/score/**`).
   - All `10` `tools_sha256` fire-flag columns (`x_cue_present`, `x_fired`, `sx_x_fired`, `s_changed`, and the `6` `*_turns_compared` / `*_turns_changed` columns) match succeeded-session `attempts.jsonl` `sent` events `100%` (`memory_kv` `155/155 = 100%`, `memory_vector` `155/155 = 100%`, `4` partial-X single-turn sets at `1.2%–2.2%`, `8` zero-X sets at `0%`).
5. **Prerequisite isolation (`0` leakage):**
   - All `111` prerequisite IDs per mode (`888` prerequisite slots across `memory_kv`, `memory_vector`, `memory_rec_sum`, including multi-session `on | memory_kv_prereq_22-student-0 | X` across `on_base` sessions `1..3` and `off | memory_rec_sum_prereq_2-customer-2 | U` across `off_base` s10 + `retry39` s1..s2) are completely absent from `per_case_accuracy_tokens.csv` and `per_case_step0_pre_payload_tokens.csv` (`0` rows, `0` tokens).

### 2.2 Spot-Check of All Four Multi-Session `thinking-off` Scoring Slots

Scanning all `121,809` bills confirms there are **only 4 scoring `(thinking_mode, case_id, arm)` slots** with bills in more than one `(source, session)`. Every one matches the succeeded session exclusively in `per_case_accuracy_tokens.csv` (`90cb5c30…`):

| Mode | Case ID (`CSV Line`) | Arm | Excluded Failed / Interrupted Session | Succeeded Session Kept | `prompt_tokens` | `output_tokens` | `total_tokens / bills` | `(0,0)` `P0` (`bills × P0`) | `correct` | Audit Verdict |
|---|---|---|---|---|---:|---:|---|---:|---:|---|
| `off` | `multi_turn_miss_func_178` (`L5369`) | `SX` | `off_base` s3: `33,374 + 1,459 = 34,833 / 8` *(skipped)* | `retry39-live` **s1** (`13` steps) | `66,195` | `2,705` | **`68,900 / 13`** | `3,391` (`44,083`) | `0` | **EXACT MATCH** |
| `off` | `multi_turn_miss_param_178` (`L5569`) | `SX` | `off_base` s6: `70,686 + 1,775 = 72,461 / 15` *(interrupted)* | `off_base` **s7** (`15` steps) | `69,963` | `1,643` | **`71,606 / 15`** | `3,530` (`52,950`) | `0` | **EXACT MATCH** |
| `off` | `multi_turn_long_context_67` (`L5658`) | `SX` | `off_base` s7: `5,527 + 162 = 5,689 / 2` *(interrupted)* | `off_base` **s8** (`13` steps) | `103,278` | `1,050` | **`104,328 / 13`** | `2,693` (`35,009`) | `1` | **EXACT MATCH** |
| `off` | `multi_turn_long_context_69` (`L5660`) | `S` | `off_base` s8: `28,790 + 348 = 29,138 / 5` *(interrupted)* | `off_base` **s9** (`11` steps) | `76,300` | `796` | **`77,096 / 11`** | `3,218` (`35,398`) | `1` | **EXACT MATCH** |

---

## 3. Audit of Comparisons, p-Value Tests, Hypotheses, Layout, and Long-Context Thresholds

### 3.1 Same-Ground Rule & `[t84u]` Layout Audit

| Requirement | `recreated/dashboard.html` (`36a29b82…`) | `audited-recreated-2026-12-12/dashboard.html` (`2690833d…`) |
|---|---|---|
| Previous visual style (`/workspace/tc-dashboard-fix/src/dashboard.html` `aa1582a8…`), **not** special-analysis chapter layout | **PASS** (`620,933` bytes; 200px dark left rail, 5 views, compact control matrix) | **PASS** (`640,411` bytes; identical CSS palette, rail, and compact control matrix) |
| Clean UI; no overwhelming disclaimers; `official_settlement: false` in JSON | **PASS** | **PASS** |
| `14` scoring sets in catalog order; prerequisites excluded | **PASS** (`3,127` cases/mode) | **PASS** (`3,127` cases/mode) |
| Same-ground rule (`same thinking_mode`, `same ordered case_id vector`, `same pairing_rule`) | **PASS** (`0` unfinished slots → `all_ids` and `both_finished` share all `3,127` `case_id`s per mode) | **PASS** |
| Section 1: **Raw accuracy** (`n`, `U`, `S`, `X`, `SX`; `both_finished` paired with control `U`) | **PASS** | **PASS** |
| Section 2: **Accuracy hypothesis tests** under heading **Comparison vs control** (`H0`: equal accuracy, two-sided exact McNemar) | **MINOR HEADING DRIFT (`D5`)** — shortened to `Accuracy H0 / equal (2-sided)`, omitting `Comparison vs control` | **FIXED (`D5`)** — heading states `Comparison vs control` with `H0: accuracy equal (2-sided)` and directed subcolumns `S vs U`, `X vs U`, `SX vs U` |
| Section 3: **Token-save vs control** (`Summary` `Save \| Tok/case \| @ p=0.05 \| p (>0%)` on exact total tokens; `Thresholds` `10% \| 15% \| 20% \| @ p=0.05` defaulting to `Pre-payload` with toggle to `Total tokens`) | **PASS** *(table cells exact; `@ p=0.05` tooltip had scale mismatch `D4`)* | **PASS** *(table cells exact + `@ p=0.05` `Pre-payload` tooltip fixed)* |
| `Thinking on`, `Thinking off`, and `Side by side` tabs | **PASS** | **PASS** |
| Main columns collapsible; **default collapse `X` and `SX`** | **PASS** (`state.expandX = false`, `state.expandSX = false`) | **PASS** |
| Gray + black diagonal `NA` on `X` and `SX` outside `memory_kv` & `memory_vector`, with partial-X vs zero-X tooltips | **PASS** (`10,368` `.na` cells across 144 states) | **PASS** (`10,368` `.na` cells across 144 states) |
| **Independence** (`S × X = SX` multiplicative on tokens & accuracy, two-sided, gate `p = 0.05`) **only** on `memory_kv` & `memory_vector` | **FLOAT64 TIE BUG (`D2`)** — 4-log float64 sum dropped exact integer ties on accuracy (`0` gate flips) | **FIXED (`D2`)** — exact integer cross-product `c_SX · c_U` vs `c_S · c_X` (`0` ties dropped, `0` gate flips) |
| **S vs X** special analysis (same structure, **only** on `memory_kv` & `memory_vector`) | **PASS** | **PASS** |
| **Remove** `S 15%` token-cut special analysis | **PASS** (removed from UI and `#packet`) | **PASS** (absent from UI and `#packet`) |
| `@ p=0.05` dual presentation alongside sign-flip `p (>0%)` in `Summary` (`P1`) | **PASS** (preserved as locked) | **PASS** (preserved as locked) |

### 3.2 Long-Context Threshold Behavior & `Pre-Payload` Basis Audit

We audited whether `recreated/dashboard.html` (`36a29b82…`) actually implements the accepted long-context threshold behavior and how its numbers compare against alternative pre-payload formulations from raw `bills.jsonl`:

1. **Confirmed UI & estimator behavior:**
   - **`Summary` view (default):** Uses **exact succeeded-run `total_tokens`** (`prompt_tokens + output_tokens`), displaying `Save | Tok/case | @ p=0.05 | p (>0%)`. On `multi_turn_long_context` (`S vs U`, `n = 200`), `S` saves **`+13.3%` (`+21.9k` tok/case, `@ p=0.05 = +7.1%`, sign-flip `p = 0.0002`)** in `thinking-on` and **`+9.6%` (`+10.1k` tok/case, `@ p=0.05 = +6.0%`, sign-flip `p < 0.0001`)** in `thinking-off`.
   - **`Thresholds` view (`10% | 15% | 20% | @ p=0.05`):** Defaults `Threshold basis` (`state.thrBasis = "pre_payload"`) to **`Pre-payload`**, defined from `per_case_step0_pre_payload_tokens.csv` (`0ab8961c…`) as:
     $$\widehat{\text{Save}}_{\text{pre}, A \text{ vs } B} = 1 - \frac{\sum_{i=1}^n B_{A,i}\, P_{A,i}(0,0)}{\sum_{i=1}^n B_{B,i}\, P_{B,i}(0,0)},$$
     where $P_{\text{arm},i}(0,0)$ is the exact provider-billed `(turn=0, step=0)` `prompt_tokens` (prior to any `step >= 1` tool-return payload entering `messages`) and $B_{\text{arm},i}$ is the succeeded-run `bills` count, with a 1-click **`[Pre-payload] [Total tokens]`** toggle in `.filters` to inspect unadjusted `total_tokens` thresholds.
2. **Cross-check of `multi_turn_long_context` vs `multi_turn_base` across denominator bases (`S vs U`, `n = 200`):**

| Basis / Metric (`S vs U`, `n = 200`, `SEED = 20261204`, `B = 10,000`) | `on`: `multi_turn_base` | `on`: `multi_turn_long_context` | `off`: `multi_turn_base` | `off`: `multi_turn_long_context` |
|---|---:|---:|---:|---:|
| Exact `total_tokens` `ΣT_S / ΣT_U` | `9,769,566 / 12,608,225` | `28,515,037 / 32,894,288` (`2.61× U`) | `7,416,482 / 9,660,219` | `19,154,884 / 21,180,286` (`2.19× U`) |
| `Summary`: `Save \| Tok/case \| @ p=0.05 \| p (>0%)` | `+22.5% \| +14.2k \| +20.3% \| <0.0001` | **`+13.3% \| +21.9k \| +7.1% \| 0.0002`** | `+23.2% \| +11.2k \| +21.9% \| <0.0001` | **`+9.6% \| +10.1k \| +6.0% \| <0.0001`** |
| `Thresholds` default **`Pre-payload` (`bills × P(0,0)`)**: `Save` (`@ p=0.05`) / `10%\|15%\|20%` | `+29.1%` (`+27.7%`) / `<0.0001\|<0.0001\|<0.0001` | **`+27.3%` (`+25.8%`) / `<0.0001\|<0.0001\|<0.0001`** | `+28.0%` (`+27.0%`) / `<0.0001\|<0.0001\|<0.0001` | **`+27.5%` (`+26.2%`) / `<0.0001\|<0.0001\|<0.0001`** |
| Pure `(0,0)` prompt bill `P(0,0)` only (`1` bill/case): `Save` (`@ p=0.05`) / `10%\|15%\|20%` | `+27.7%` (`+27.2%`) / `<0.0001\|<0.0001\|<0.0001` | **`+27.7%` (`+27.2%`) / `<0.0001\|<0.0001\|<0.0001`** | `+27.9%` (`+27.4%`) / `<0.0001\|<0.0001\|<0.0001` | **`+27.9%` (`+27.4%`) / `<0.0001\|<0.0001\|<0.0001`** |
| Pure `(0,0)` total bill `P(0,0) + O(0,0)`: `Save` (`@ p=0.05`) / `10%\|15%\|20%` | `+26.5%` (`+25.9%`) / `<0.0001\|<0.0001\|<0.0001` | **`+26.7%` (`+26.2%`) / `<0.0001\|<0.0001\|<0.0001`** | `+27.4%` (`+26.9%`) / `<0.0001\|<0.0001\|<0.0001` | **`+27.4%` (`+26.8%`) / `<0.0001\|<0.0001\|<0.0001`** |
| Scenario-paired saving vs matched `multi_turn_base` `U` (`ratio vs base saved`) | `1.00×` (`+22.5%` of base `U`) | **`1.54×` (`+34.7%` of base `U`, `@0.05: +17.7%`)** | `1.00×` (`+23.2%` of base `U`) | **`0.90×` (`+21.0%` of base `U`, `@0.05: +12.8%`)** |
| `Thresholds` toggle **`Total tokens`** (payload-diluted): `10%\|15%\|20%` (`@ p=0.05`) | `<0.0001\|<0.0001\|0.027` (`+20.3%`) | `0.197\|0.686\|0.968` (`+7.1%`) | `<0.0001\|<0.0001\|<0.0001` (`+21.9%`) | `0.573\|0.996\|1.000` (`+6.0%`) |

3. **Methodological boundary notes on `Pre-payload` (`bills × P(0,0)`):**
   - On `multi_turn_long_context`, `bills × P(0,0)`, pure `P(0,0)`, and `P(0,0) + O(0,0)` agree tightly (`+26.7%–+27.9%` saving, all `<0.0001` across `10% / 15% / 20%`), while preserving trajectory step-count weighting (`bills_arm`).
   - Because `Threshold basis: Pre-payload` applies across all 14 sets whenever `Thresholds` is active: (a) on the 7 single-turn sets (`bills == 1`, zero tool-return payloads), `bills × P(0,0)` equals `prompt_tokens` only (excluding `output_tokens`), shifting `@ p=0.05` slightly (e.g., `on | multiple` `+3.2%` total → `+4.1%` pre-payload; `10%/15%/20%` p-values remain `1.000`); (b) on `on | memory_vector | SX vs U`, replacing a single `645k`-token multi-turn `U` outlier with `bills × P(0,0)` shifts `@ p=0.05` from `-26.1%` (`Total tokens`) to `+8.9%` (`Pre-payload`), and on `on | memory_kv | S vs U` `10%` shifts from `0.304` (`Total tokens`) to `0.040` (`Pre-payload`); (c) on `multi_turn_miss_func`, mid-turn holdout tools injected after `(0,0)` are not present in `P(0,0)`. Exact `step >= 1` separation of `tool_schema_tokens` vs `tool_return_payload_tokens` is unobservable from provider `bills.jsonl`; switching the 1-click `[Total tokens]` pill displays unadjusted `prompt_tokens + output_tokens` thresholds across all sets.

### 3.3 Mismatches & Defects Found Against `recreated/dashboard.html` (`36a29b82…`) and `recreated/METHODS.md`

Across all `862` JSON records in `recreated/dashboard.html` (`36a29b82…`), `854 / 862` records (`99.07%` — all raw accuracies, all `176` McNemar tests, all `88` total-token `Summary` tests, all `528` `Pre-payload` & `Total tokens` threshold tests, all `4` token-independence tests, and both `long_context_vs_matched_base` diagnostics) matched independent exact-integer/rational recomputation from `90cb5c30…` and `0ab8961c…` to `< 10^{-13}`. However, our audit uncovered **five concrete defects in `recreated/dashboard.html` (`D1–D5`)** and **one set of stale table numbers in companion `recreated/METHODS.md` (`D6`)**:

| ID | Location in `recreated/` (`36a29b82…`) | Mismatch / Defect Found | Value in `recreated/` (`36a29b82…`) | Audited Ground Truth / Fix in `audited-recreated-2026-12-12/dashboard.html` (`2690833d…`) |
|---|---|---|---|---|
| **D1** | `dashboard.html` (`Data & methods` view, `build_recreated_dashboard.py:1473`) | Hardcoded stale pre-seed-fix permutation p-value in `Data & methods` prose for `on \| multi_turn_long_context \| S vs U`, contradicting the dashboard's own `#packet` and `Results` (`Summary`) table cell | Prose states **`p = 0.0003`** (legacy character-sum PRNG `3/10001` when `"perm"` collided with `"boot"`) while `Results` table displays **`0.0002`** | Dynamically formatted from `IX.tok` (`2 / 10001 = 0.00019998` → **`p = 0.0002`**), matching `Results` cell `0.0002` identically |
| **D2** | `dashboard.html` (`Independence` accuracy bootstrap, `build_recreated_dashboard.py:519`; also `stat_tests.py:216`) | `boot = ((np.log(s["SX"]) + np.log(s["U"])) - np.log(s["S"])) - np.log(s["X"])` suffers IEEE-754 float64 left-to-right non-associativity on exact integer null ties $c_{SX}\cdot c_U = c_S\cdot c_X$ (e.g., `on \| memory_kv` draw `598`: `U=S=116, X=SX=121` gives `+8.88e-16 > 0.0`), dropping `18/51`, `26/64`, `1/2`, and `6/13` exact ties from `boot <= 0.0` / `boot >= 0.0` | `Independence` accuracy `p two-sided`:<br>• `on \| memory_kv`: **`0.702`** (`0.70213`)<br>• `on \| memory_vector`: **`0.663`** (`0.66293`)<br>• `off \| memory_kv`: **`0.053`** (`0.05279`)<br>• `off \| memory_vector`: **`0.480`** (`0.48015`) | Exact integer cross-products `c_SX * c_U <= c_S * c_X` & `>=` (`0` ties dropped; **`0` gate flips**, all 4 remain `retain`):<br>• `on \| memory_kv`: **`0.704`** (`0.70433`)<br>• `on \| memory_vector`: **`0.666`** (`0.66613`)<br>• `off \| memory_kv`: **`0.053`** (`0.05299`)<br>• `off \| memory_vector`: **`0.481`** (`0.48075`) |
| **D3** | `dashboard.html` (`Data & methods`, `build_recreated_dashboard.py:1481`) & `recreated/METHODS.md:59` | Two-sided `Independence` Monte Carlo SE near `p = 0.05` (`B = 10,000`) understated by $\sqrt{2}$ by plugging $p_2 = 0.05$ into one-sided $\sqrt{p(1-p)/B}$ instead of $2\sqrt{p_1(1-p_1)/B}$ ($p_1 \approx 0.025\text{–}0.028$) | States `MC standard error ~0.0022` | Corrected to `MC standard error ~0.0032` ($2\sqrt{0.026 \times 0.974 / 10000} \approx 0.0032$) |
| **D4** | `dashboard.html` (`Thresholds` `[Pre-payload]` `@ p=0.05` cell tooltip, `build_recreated_dashboard.py:1076-1080`) | Hovering `@ p=0.05` in `Pre-payload` mode (`792` cells across 144 states) displayed **total-token** `tok/case` and median case `%` without showing the `Pre-payload` point saving or `pre-tok/case` (e.g., showing `median case = +13.7%` next to a `+25.8%` 95% lower bound) | Calls `tokenSummaryTip(tokRow)` (total-token scale only) | Dedicated `tokenThrBoundTip()` reports `Pre-payload save`, `@ p=0.05`, and both arms' `pre-tok/case` alongside raw cohort total saving |
| **D5** | `dashboard.html` (`Results` Section 2 header, `build_recreated_dashboard.py:1162`) | Section 2 group header omitted `[t84u]`'s locked `Comparison vs control` heading and the word `accuracy` | `Accuracy H0` / `equal (2-sided)` | Restored `Comparison vs control` / `H0: accuracy equal (2-sided)` (with `0` sticky-header overlap across all 108 `Results` DOM states) |
| **D6** | Companion doc `studies/consolidated-2026-12-11/dashboards/recreated/METHODS.md` (`lines 70, 73`) | Five cells in `METHODS.md` §4 prose table retained pre-seed-fix / pre-recovery values that disagree with `36a29b82…`'s own `#packet` and `AUDIT.md` | `on base @0.05 = +20.4%`; `Total tokens 10\|15\|20`: `on base 0.028`, `on LC 0.197\|0.684\|0.969`, `off base <0.0001\|<0.0001\|0.0003`, `off LC 0.551\|0.996\|1.000` | Documented here; exact recovered values in both `#packet`s: `on base @0.05 = +20.3%`; `Total tokens`: `on base 0.027`, `on LC 0.197\|0.686\|0.968`, `off base <0.0001\|<0.0001\|<0.0001`, `off LC 0.573\|0.996\|1.000` |

### 3.4 Disposition of Baseline `recreated/dashboard.html` (`36a29b82…`)

Per deliverable instructions, **`studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` (`36a29b82…`) is left untouched in place**, and the audited recreated dashboard is written under the new path **`studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/dashboard.html` (`2690833d…`)**:
- `recreated/dashboard.html` (`36a29b82…`) already consumes the clean succeeded-run CSVs (`90cb5c30…` and `0ab8961c…`) with `0` failed-session contamination and `0` significance/gate flips relative to `2690833d…`, and is referenced by SHA-256 in prior verification logs.
- For reporting, **`studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/dashboard.html` (`2690833d…`)** supersedes `36a29b82…` with fixes `D1–D5` applied.

---

## 4. Complete Audited Figure Reference (`90cb5c30…` & `0ab8961c…`)

With `0` unfinished scoring slots in both `thinking-on` and `thinking-off`, `all_ids` and `both_finished` evaluate on the exact same `case_id` vectors on every set (`n = n_total`).

### 4.1 `Results` — Raw Accuracy & Two-Sided Exact McNemar (`Comparison vs control`)

| Mode | Set | `n` | `U` (`c/n`) | `S` (`c/n`) | `S vs U` (`+b/-c`, `p`) | `X` / `X vs U` (`100%-X` only) | `SX` / `SX vs U` (`100%-X` only) | `36a29b82` vs `2690833d` |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `on` | `multiple` | `200` | `92.5%` (`185/200`) | `93.0%` (`186/200`) | `+5/-4`, `p=1.000` | `NA` *(4/200 = 2.0%)* | `NA` | **IDENTICAL** |
| `on` | `parallel_multiple` | `200` | `81.5%` (`163/200`) | `84.0%` (`168/200`) | `+10/-5`, `p=0.302` | `NA` *(3/200 = 1.5%)* | `NA` | **IDENTICAL** |
| `on` | `live_multiple` | `1053` | `75.5%` (`795/1053`) | `76.1%` (`801/1053`) | `+43/-37`, `p=0.576` | `NA` *(13/1053 = 1.2%)* | `NA` | **IDENTICAL** |
| `on` | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `p=1.000` | `NA` *(0/2)* | `NA` | **IDENTICAL** |
| `on` | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `66.7%` (`16/24`) | `+2/-3`, `p=1.000` | `NA` *(0/24)* | `NA` | **IDENTICAL** |
| `on` | `live_irrelevance` | `372` | `76.6%` (`285/372`) | `75.5%` (`281/372`) | `+4/-8`, `p=0.388` | `NA` *(8/372 = 2.2%)* | `NA` | **IDENTICAL** |
| `on` | `live_relevance` | `11` | `63.6%` (`7/11`) | `72.7%` (`8/11`) | `+1/-0`, `p=1.000` | `NA` *(0/11)* | `NA` | **IDENTICAL** |
| `on` | `multi_turn_base` | `200` | `63.0%` (`126/200`) | `59.5%` (`119/200`) | `+18/-25`, `p=0.360` | `NA` *(0/200)* | `NA` | **IDENTICAL** |
| `on` | `multi_turn_miss_func` | `200` | `51.5%` (`103/200`) | `48.5%` (`97/200`) | `+20/-26`, `p=0.461` | `NA` *(0/200)* | `NA` | **IDENTICAL** |
| `on` | `multi_turn_miss_param` | `200` | `47.5%` (`95/200`) | `47.0%` (`94/200`) | `+24/-25`, `p=1.000` | `NA` *(0/200)* | `NA` | **IDENTICAL** |
| `on` | `multi_turn_long_context` | `200` | `57.5%` (`115/200`) | `54.5%` (`109/200`) | `+19/-25`, `p=0.451` | `NA` *(0/200)* | `NA` | **IDENTICAL** |
| `on` | `memory_kv` | `155` | `77.4%` (`120/155`) | `74.2%` (`115/155`) | `+13/-18`, `p=0.473` | `79.4%` (`123/155`), `p=0.736` | `78.1%` (`121/155`), `p=1.000` | **IDENTICAL** |
| `on` | `memory_vector` | `155` | `79.4%` (`123/155`) | `78.1%` (`121/155`) | `+14/-16`, `p=0.856` | `83.9%` (`130/155`), `p=0.210` | `84.5%` (`131/155`), `p=0.169` | **IDENTICAL** |
| `on` | `memory_rec_sum` | `155` | `80.0%` (`124/155`) | `79.4%` (`123/155`) | `+11/-12`, `p=1.000` | `NA` *(0/155)* | `NA` | **IDENTICAL** |
| `off` | `multiple` | `200` | `93.5%` (`187/200`) | `93.0%` (`186/200`) | `+0/-1`, `p=1.000` | `NA` *(4/200 = 2.0%)* | `NA` | **IDENTICAL** |
| `off` | `parallel_multiple` | `200` | `87.5%` (`175/200`) | `88.0%` (`176/200`) | `+3/-2`, `p=1.000` | `NA` *(3/200 = 1.5%)* | `NA` | **IDENTICAL** |
| `off` | `live_multiple` | `1053` | `77.6%` (`817/1053`) | `77.0%` (`811/1053`) | `+12/-18`, `p=0.362` | `NA` *(13/1053 = 1.2%)* | `NA` | **IDENTICAL** |
| `off` | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `p=1.000` | `NA` *(0/2)* | `NA` | **IDENTICAL** |
| `off` | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `75.0%` (`18/24`) | `+1/-0`, `p=1.000` | `NA` *(0/24)* | `NA` | **IDENTICAL** |
| `off` | `live_irrelevance` | `372` | `79.6%` (`296/372`) | `79.3%` (`295/372`) | `+8/-9`, `p=1.000` | `NA` *(8/372 = 2.2%)* | `NA` | **IDENTICAL** |
| `off` | `live_relevance` | `11` | `81.8%` (`9/11`) | `72.7%` (`8/11`) | `+0/-1`, `p=1.000` | `NA` *(0/11)* | `NA` | **IDENTICAL** |
| `off` | `multi_turn_base` | `200` | `68.5%` (`137/200`) | `67.0%` (`134/200`) | `+12/-15`, `p=0.701` | `NA` *(0/200)* | `NA` | **IDENTICAL** |
| `off` | `multi_turn_miss_func` | `200` | `50.5%` (`101/200`) | `50.0%` (`100/200`) | `+19/-20`, `p=1.000` | `NA` *(0/200)* | `NA` | **IDENTICAL** |
| `off` | `multi_turn_miss_param` | `200` | `48.0%` (`96/200`) | `50.5%` (`101/200`) | `+15/-10`, `p=0.424` | `NA` *(0/200)* | `NA` | **IDENTICAL** |
| `off` | `multi_turn_long_context` | `200` | `61.0%` (`122/200`) | `57.0%` (`114/200`) | `+9/-17`, `p=0.169` | `NA` *(0/200)* | `NA` | **IDENTICAL** |
| `off` | `memory_kv` | `155` | `45.2%` (`70/155`) | `34.8%` (`54/155`) | `+16/-32`, **`p=0.029`** *(sig)* | `52.9%` (`82/155`), `p=0.081` | `52.3%` (`81/155`), `p=0.126` | **IDENTICAL** |
| `off` | `memory_vector` | `155` | `49.7%` (`77/155`) | `58.1%` (`90/155`) | `+28/-15`, `p=0.066` | `49.7%` (`77/155`), `p=1.000` | `52.9%` (`82/155`), `p=0.542` | **IDENTICAL** |
| `off` | `memory_rec_sum` | `155` | `65.2%` (`101/155`) | `68.4%` (`106/155`) | `+20/-15`, `p=0.500` | `NA` *(0/155)* | `NA` | **IDENTICAL** |

### 4.2 `Results` — Succeeded-Run Token-Save vs Control `U` (`Summary` & `Thresholds`, `both_finished`)

| Mode | Set | Pair | `n` | `ΣT_A` / `ΣT_B` | `Save` | `Tok/case` | `@ p=0.05` | `p (>0%)` | `Pre-payload 10%\|15%\|20%` (`@0.05`) | `Total 10%\|15%\|20%` (`@0.05`) | `36a29b82` vs `2690833d` |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `on` | `multiple` | `S vs U` | `200` | `147,791` / `153,719` | `+3.9%` | `+30` | `+3.2%` | `<0.0001` | `1.000\|1.000\|1.000` (`+4.1%`) | `1.000\|1.000\|1.000` (`+3.2%`) | **IDENTICAL** |
| `on` | `parallel_multiple` | `S vs U` | `200` | `188,073` / `192,493` | `+2.3%` | `+22` | `+0.8%` | `0.004` | `1.000\|1.000\|1.000` (`+3.5%`) | `1.000\|1.000\|1.000` (`+0.8%`) | **IDENTICAL** |
| `on` | `live_multiple` | `S vs U` | `1053` | `1,408,601` / `1,449,148` | `+2.8%` | `+39` | `+2.2%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.1%`) | `1.000\|1.000\|1.000` (`+2.2%`) | **IDENTICAL** |
| `on` | `live_parallel` | `S vs U` | `2` | `1,316` / `1,317` | `+0.1%` | `+1` | `-0.9%` | `0.500` | `1.000\|1.000\|1.000` (`+2.1%`) | `1.000\|1.000\|1.000` (`-0.9%`) | **IDENTICAL** |
| `on` | `live_parallel_multiple` | `S vs U` | `24` | `30,672` / `31,480` | `+2.6%` | `+34` | `+1.7%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.2%`) | `1.000\|1.000\|1.000` (`+1.7%`) | **IDENTICAL** |
| `on` | `live_irrelevance` | `S vs U` | `372` | `533,210` / `543,836` | `+2.0%` | `+29` | `+0.6%` | `0.004` | `1.000\|1.000\|1.000` (`+3.4%`) | `1.000\|1.000\|1.000` (`+0.6%`) | **IDENTICAL** |
| `on` | `live_relevance` | `S vs U` | `11` | `16,324` / `16,566` | `+1.5%` | `+22` | `-4.2%` | `0.375` | `1.000\|1.000\|1.000` (`+2.4%`) | `0.994\|1.000\|1.000` (`-4.2%`) | **IDENTICAL** |
| `on` | `multi_turn_base` | `S vs U` | `200` | `9,769,566` / `12,608,225` | `+22.5%` | `+14.2k` | `+20.3%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+27.7%`) | `<0.0001\|<0.0001\|0.027` (`+20.3%`) | **IDENTICAL** |
| `on` | `multi_turn_miss_func` | `S vs U` | `200` | `16,227,716` / `20,106,034` | `+19.3%` | `+19.4k` | `+14.4%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+27.0%`) | `0.002\|0.077\|0.593` (`+14.4%`) | **IDENTICAL** |
| `on` | `multi_turn_miss_param` | `S vs U` | `200` | `12,798,287` / `15,784,407` | `+18.9%` | `+14.9k` | `+16.1%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+25.9%`) | `<0.0001\|0.011\|0.732` (`+16.1%`) | **IDENTICAL** |
| `on` | `multi_turn_long_context` | `S vs U` | `200` | `28,515,037` / `32,894,288` | `+13.3%` | `+21.9k` | `+7.1%` | `0.0002` | `<0.0001\|<0.0001\|<0.0001` (`+25.8%`) | `0.197\|0.686\|0.968` (`+7.1%`) | **CELLS IDENTICAL** *(Methods prose fixed `0.0003 → 0.0002`)* |
| `on` | `memory_kv` | `S vs U` | `155` | `1,592,555` / `1,823,324` | `+12.7%` | `+1.5k` | `+3.7%` | `0.012` | `0.040\|0.330\|0.836` (`+10.4%`) | `0.304\|0.673\|0.929` (`+3.7%`) | **IDENTICAL** |
| `on` | `memory_kv` | `X vs U` | `155` | `1,872,407` / `1,823,324` | `-2.7%` | `-317` | `-15.6%` | `0.650` | `0.999\|1.000\|1.000` (`-13.6%`) | `0.974\|0.997\|1.000` (`-15.6%`) | **IDENTICAL** |
| `on` | `memory_kv` | `SX vs U` | `155` | `1,707,301` / `1,823,324` | `+6.4%` | `+749` | `-2.0%` | `0.110` | `0.541\|0.929\|0.999` (`+2.9%`) | `0.779\|0.967\|0.999` (`-2.0%`) | **IDENTICAL** |
| `on` | `memory_vector` | `S vs U` | `155` | `1,229,291` / `2,054,075` | `+40.2%` | `+5.3k` | `+2.0%` | `0.053` | `0.132\|0.485\|0.871` (`+7.4%`) | `0.141\|0.212\|0.283` (`+2.0%`) | **IDENTICAL** |
| `on` | `memory_vector` | `X vs U` | `155` | `1,430,741` / `2,054,075` | `+30.3%` | `+4.0k` | `-14.6%` | `0.269` | `0.994\|1.000\|1.000` (`-11.6%`) | `0.317\|0.357\|0.392` (`-14.6%`) | **IDENTICAL** |
| `on` | `memory_vector` | `SX vs U` | `155` | `1,592,128` / `2,054,075` | `+22.5%` | `+3.0k` | `-26.1%` | `0.383` | `0.095\|0.560\|0.952` (`+8.9%`) | `0.382\|0.433\|0.500` (`-26.1%`) | **IDENTICAL** |
| `on` | `memory_rec_sum` | `S vs U` | `155` | `984,005` / `1,029,303` | `+4.4%` | `+292` | `-12.5%` | `0.328` | `0.936\|0.989\|0.999` (`-14.6%`) | `0.738\|0.894\|0.974` (`-12.5%`) | **IDENTICAL** |
| `off` | `multiple` | `S vs U` | `200` | `138,644` / `144,451` | `+4.0%` | `+29` | `+3.8%` | `<0.0001` | `1.000\|1.000\|1.000` (`+4.2%`) | `1.000\|1.000\|1.000` (`+3.8%`) | **IDENTICAL** |
| `off` | `parallel_multiple` | `S vs U` | `200` | `169,737` / `174,835` | `+2.9%` | `+25` | `+2.7%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.7%`) | `1.000\|1.000\|1.000` (`+2.7%`) | **IDENTICAL** |
| `off` | `live_multiple` | `S vs U` | `1053` | `1,318,528` / `1,359,035` | `+3.0%` | `+38` | `+2.9%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.1%`) | `1.000\|1.000\|1.000` (`+2.9%`) | **IDENTICAL** |
| `off` | `live_parallel` | `S vs U` | `2` | `1,219` / `1,241` | `+1.8%` | `+11` | `+1.6%` | `0.250` | `1.000\|1.000\|1.000` (`+2.2%`) | `1.000\|1.000\|1.000` (`+1.6%`) | **IDENTICAL** |
| `off` | `live_parallel_multiple` | `S vs U` | `24` | `28,744` / `29,645` | `+3.0%` | `+38` | `+2.6%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.3%`) | `1.000\|1.000\|1.000` (`+2.6%`) | **IDENTICAL** |
| `off` | `live_irrelevance` | `S vs U` | `372` | `467,121` / `483,915` | `+3.5%` | `+45` | `+3.2%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.4%`) | `1.000\|1.000\|1.000` (`+3.2%`) | **IDENTICAL** |
| `off` | `live_relevance` | `S vs U` | `11` | `13,843` / `14,276` | `+3.0%` | `+39` | `+2.3%` | `0.0005` | `1.000\|1.000\|1.000` (`+2.4%`) | `1.000\|1.000\|1.000` (`+2.3%`) | **IDENTICAL** |
| `off` | `multi_turn_base` | `S vs U` | `200` | `7,416,482` / `9,660,219` | `+23.2%` | `+11.2k` | `+21.9%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+27.0%`) | `<0.0001\|<0.0001\|<0.0001` (`+21.9%`) | **IDENTICAL** |
| `off` | `multi_turn_miss_func` | `S vs U` | `200` | `9,921,222` / `12,683,043` | `+21.8%` | `+13.8k` | `+19.2%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+25.9%`) | `<0.0001\|<0.0001\|0.125` (`+19.2%`) | **IDENTICAL** |
| `off` | `multi_turn_miss_param` | `S vs U` | `200` | `9,047,464` / `11,573,123` | `+21.8%` | `+12.6k` | `+20.2%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+25.9%`) | `<0.0001\|<0.0001\|0.036` (`+20.2%`) | **IDENTICAL** |
| `off` | `multi_turn_long_context` | `S vs U` | `200` | `19,154,884` / `21,180,286` | `+9.6%` | `+10.1k` | `+6.0%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+26.2%`) | `0.573\|0.996\|1.000` (`+6.0%`) | **IDENTICAL** |
| `off` | `memory_kv` | `S vs U` | `155` | `735,103` / `878,243` | `+16.3%` | `+923` | `+6.8%` | `0.003` | `0.021\|0.154\|0.538` (`+12.0%`) | `0.133\|0.401\|0.748` (`+6.8%`) | **IDENTICAL** |
| `off` | `memory_kv` | `X vs U` | `155` | `1,251,274` / `878,243` | `-42.5%` | `-2.4k` | `-58.6%` | `1.000` | `1.000\|1.000\|1.000` (`-48.7%`) | `1.000\|1.000\|1.000` (`-58.6%`) | **IDENTICAL** |
| `off` | `memory_kv` | `SX vs U` | `155` | `944,667` / `878,243` | `-7.6%` | `-429` | `-17.0%` | `0.925` | `0.999\|1.000\|1.000` (`-11.3%`) | `1.000\|1.000\|1.000` (`-17.0%`) | **IDENTICAL** |
| `off` | `memory_vector` | `S vs U` | `155` | `531,321` / `639,719` | `+16.9%` | `+699` | `+10.8%` | `<0.0001` | `0.001\|0.133\|0.822` (`+13.6%`) | `0.031\|0.301\|0.809` (`+10.8%`) | **IDENTICAL** |
| `off` | `memory_vector` | `X vs U` | `155` | `715,073` / `639,719` | `-11.8%` | `-486` | `-21.9%` | `0.981` | `1.000\|1.000\|1.000` (`-13.6%`) | `1.000\|1.000\|1.000` (`-21.9%`) | **IDENTICAL** |
| `off` | `memory_vector` | `SX vs U` | `155` | `513,401` / `639,719` | `+19.7%` | `+815` | `+13.5%` | `<0.0001` | `<0.0001\|0.009\|0.445` (`+16.7%`) | `0.006\|0.101\|0.528` (`+13.5%`) | **IDENTICAL** |
| `off` | `memory_rec_sum` | `S vs U` | `155` | `904,534` / `686,381` | `-31.8%` | `-1.4k` | `-69.3%` | `0.999` | `1.000\|1.000\|1.000` (`-42.4%`) | `1.000\|1.000\|1.000` (`-69.3%`) | **IDENTICAL** |

### 4.3 Special Analyses (`memory_kv` & `memory_vector` Only)

#### A. Multiplicative `Independence` (`H0: S × X = SX`, Two-Sided Gate `p = 0.05`, `n = 155`)

| Mode | Set | `SX save` | `Predicted save` | Token `p` (`gate`) | `SX acc` | `Predicted acc` | Acc `p` in `36a29b82` *(4-log float64)* | Acc `p` in `2690833d` *(exact int)* | Gate (`0.05`) |
|---|---|---:|---:|---|---:|---:|---:|---:|---|
| `on` | `memory_kv` | `+6.4%` | `+10.3%` | `0.629` (`retain`) | `78.1%` | `76.0%` | `0.702` (`0.70213`) | **`0.704`** (`0.70433`) | `retain` *(unchanged)* |
| `on` | `memory_vector` | `+22.5%` | `+58.3%` | `0.057` (`retain`) | `84.5%` | `82.5%` | `0.663` (`0.66293`) | **`0.666`** (`0.66613`) | `retain` *(unchanged)* |
| `off` | `memory_kv` | `-7.6%` | `-19.3%` | `0.192` (`retain`) | `52.3%` | `40.8%` | `0.053` (`0.05279`) | **`0.053`** (`0.05299`) | `retain` *(unchanged)* |
| `off` | `memory_vector` | `+19.7%` | `+7.2%` | **`0.046` (`reject`)** | `52.9%` | `58.1%` | `0.480` (`0.48015`) | **`0.481`** (`0.48075`) | `retain` *(unchanged)* |

#### B. `S vs X` Special Analysis (`arm_A = S`, `arm_B = X`, `n = 155`)

| Mode | Set | `S` Acc | `X` Acc | McNemar `p` (`+b/-c`) | `ΣT_S / ΣT_X` | `Summary`: `Save \| Tok/case \| @0.05 \| p(>0%)` | `Pre-payload 10%\|15%\|20%` (`@0.05`) | `Total 10%\|15%\|20%` (`@0.05`) | `36a29b82` vs `2690833d` |
|---|---|---:|---:|---:|---:|---|---:|---:|---|
| `on` | `memory_kv` | `74.2%` | `79.4%` | `0.229` (`+13/-21`) | `1,592,555 / 1,872,407` | `+14.9% \| +1.8k \| +5.6% \| 0.006` | `0.005\|0.091\|0.492` (`+13.8%`) | `0.188\|0.501\|0.834` (`+5.6%`) | **IDENTICAL** |
| `on` | `memory_vector` | `78.1%` | `83.9%` | `0.163` (`+12/-21`) | `1,229,291 / 1,430,741` | `+14.1% \| +1.3k \| -3.3% \| 0.097` | `0.070\|0.340\|0.750` (`+9.2%`) | `0.345\|0.547\|0.740` (`-3.3%`) | **IDENTICAL** |
| `off` | `memory_kv` | `34.8%` | `52.9%` | **`0.0005`** (`+17/-45`) | `735,103 / 1,251,274` | `+41.3% \| +3.3k \| +33.5% \| <0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+34.7%`) | `<0.0001\|<0.0001\|<0.0001` (`+33.5%`) | **IDENTICAL** |
| `off` | `memory_vector` | `58.1%` | `49.7%` | `0.105` (`+34/-21`) | `531,321 / 715,073` | `+25.7% \| +1.2k \| +19.2% \| <0.0001` | `<0.0001\|0.001\|0.099` (`+19.0%`) | `0.0003\|0.005\|0.075` (`+19.2%`) | **IDENTICAL** |

---

## 5. Independent Headless-Chrome Verification Summary (`verify_audited_dashboard.py`)

Executed offline via `studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/scripts/verify_audited_dashboard.py` (`playwright-core` + `/usr/bin/google-chrome` at `1600×1000`):

- **Embedded JSON datasets / records verified:** `12` datasets / `862` records (`official_settlement === false` on top-level `#packet` and all `862` records; `verify_15pct_s_vs_u` absent; `262` unique collision-free length-prefixed SHA-256 PRNG streams).
- **Interactive table DOM states swept:** `144` (`108` `Results` + `9` `Independence` + `27` `S vs X` across `Thinking on/off/side-by-side`, `Auto/All ids/Both finished`, `Summary`, `Thresholds [Pre-payload]`, `Thresholds [Total tokens]`, and all 4 `Expand X / Expand SX` combinations), plus `Overview` and `Data & methods`.
- **Rendered DOM cells verified:** `29,016` (`18,648` numeric + `10,368` diagonal `.na`), **`0` mismatches**.
- **Tooltips & headers verified:** `7,968 / 7,968` same-ground p-value tooltips, `792 / 792` `Pre-payload` `@ p=0.05` lower-bound tooltips (`D4`), `108 / 108` `Comparison vs control` `[t84u]` headers (`D5`), dynamic `Data & methods` figures (`p = 0.0002` and `MC standard error ~0.0032`, `D1` & `D3`), `0` sticky-header overlaps, `0` console/page errors, and `0` reintroduced removed disclaimers.
