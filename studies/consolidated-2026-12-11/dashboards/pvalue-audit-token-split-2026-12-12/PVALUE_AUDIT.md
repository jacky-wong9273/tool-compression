# Independent Carbon-High Number Audit of P-Value Tests on the Token-Split Dashboard (`PVALUE_AUDIT.md`)

- **Audit Date:** `2026-12-12`
- **Auditor:** Gemini 4 Carbon (High) — independent run (did not build the dashboard or write its same-run verifier)
- **Worktree:** `/workspace/worktrees/personal/tool-compression/carbon-pvalue-audit-token-split-2026-12-12`
- **Branch:** `agy/carbon-pvalue-audit-token-split-2026-12-12` (branched from `5f69a1adf631594970c841628d7445d804cf0865`)
- **Dashboard Under Audit:** `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` (`SHA-256: 709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d`)
- **Independent Audit Script:** `studies/consolidated-2026-12-11/dashboards/pvalue-audit-token-split-2026-12-12/audit_pvalues_token_split.py`
- **Settlement Status:** `official_settlement: false` everywhere (unofficial consolidation; **not** official and **not** READY)
- **Git & Execution Governance:** Strictly offline (`0` provider/API calls; `0` evaluation flies started, stopped, or resumed; `0` API keys read or printed). Local commit only; **nothing pushed, nothing merged, no PR opened, `pr_open.sh` not run**; `remote.origin.pushurl` kept as `disabled://no-push-jacky-forbid`; `main` unchanged at `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`.
- **2026-12-13 Reporting-Cleanup Note:** The two report-only prose typos noted in §1(2) below (`b_used = 7,499` and stored `Pre-payload` sums in `REAUDIT_REPORT.md`) were corrected in `REAUDIT_REPORT.md` during the `2026-12-13` reporting cleanup without touching `dashboard.html` (`709a695e…`, mirrored byte-for-byte at `reporting/dashboard.html`). Superseded `audited-recreated-2026-12-12/dashboard.html` (`2690833d…`) was removed from the reporting tree (archived on `agy/carbon-dashboard-audit-recovered-2026-12-12`).

---

## 1. Plain-Language Executive Verdict

1. **Every audited p-value on `dashboard.html` matches independent recomputation:**
   - **Yes — 100% match (`0` mismatches).** Without importing the dashboard builder or the previous run's verifier, every p-value test, `@ p=0.05` lower case-bootstrap bound, cohort saving percentage, and tokens-per-case delta on the token-split dashboard was independently recomputed from the per-case CSVs and verified back to the three raw `bills.jsonl` ledgers (`121,809` billed HTTP-200 requests across `25,016` scored slots).
   - Across all **`18` embedded `#packet` datasets (`2,342` JSON records containing `3,904` non-null `p_*` values and `178` zero-denominator `null` test records)**, every numeric value matches independent exact rational / integer cross-product recomputation to within **`<= 10^-14` (`0` mismatches)**.
   - Across a **full-factorial headless-Chrome sweep of all `558` interactive table states** (`432` `Results` + `18` `Independence` + `108` `S vs X`, plus `Overview` and `Data & methods`), all **`309,264` rendered data cells** (`70,668` p-value cells, `26,136` `@ p=0.05` lower-bound cells, `123,600` diagonal `NA` cells, and `88,860` accuracy/saving/tok-per-case/gate/raw-token cells) match independent recomputation with **`0` cell mismatches**.
2. **Mismatches found on the dashboard:**
   - **None (`0` mismatches across all 7 audited test families).**
   - *(Note on companion `REAUDIT_REPORT.md`, audited as claims to check rather than proof: all `176` component summary/special-analysis table cells in `REAUDIT_REPORT.md` §7.1–§7.2 and all p-values in §6.1–§6.2 match `0` mismatches, while two non-p-value manual prose numbers in `REAUDIT_REPORT.md` — §3.3 quoting `b_used = 7,513` instead of `7,499` on `on | live_parallel | S vs U | reasoning`, and §6.1–§6.2 quoting illustrative `Pre-payload` token sums different from `Σ(bills_i × P0_i)` — are report-only typos; `dashboard.html` itself has the exact `boot_draws_used = 7,499` and exact `9,355,187 / 6,802,979` and `8,143,706 / 5,903,539` pre-payload sums in both `#packet` and cell tooltips.)*
3. **Same-ground and pairing verdict:**
   - **No same-ground violation (`0` violations, `0` pairing-label mismatches across `70,668` rendered p-value cells).** Every 2-arm and 4-arm p-value test compares the exact same ordered scoring `case_id` vector within a single `thinking_mode` under a single `pairing_rule`, with all `111` `*_prereq_*` prerequisite cases per mode excluded.
   - All token-save and token-independence tests (total, pre-payload, and all 4 components) are stored and rendered strictly as `both_finished`, whereas accuracy tests switch between `all_ids` and `both_finished` according to the `Accuracy pairing` toggle (`Auto` defaults to `all_ids` for `thinking-on` and `both_finished` for `thinking-off`). Every displayed p-value is explicitly labeled with the exact `pairing_rule` that produced it in **both** the top mode header banner (e.g., `thinking-on · acc & raw tok: all_ids · save tests: both_finished`) and each cell's `title` tooltip (`pairing = all_ids` vs `pairing = both_finished`). Moreover, because **`0` unfinished scoring slots exist across all `6,254` rows × `4` arms (`25,016 / 25,016` finished)** and `correct_allids == correct` on `25,016 / 25,016` slots, `all_ids` and `both_finished` select the **exact same `case_id` vectors (`n = n_total`) and identical per-case values** on every set in both thinking modes.
4. **`NA` vs numeric cell verdict:**
   - **Zero `NA`s that should have been numbers, and zero numbers that should have been `NA`.**
   - Every `X` and `SX` comparison on the `12` sets outside `memory_kv` and `memory_vector` is masked as diagonal `.na` in the rendered table with no p-value shown (`Expand X` and `Expand SX` collapsed by default, and masked `.na` when expanded).
   - Every `thinking-off` `Reasoning` test has control sum `0` (`Σ reasoning = 0` on all arms when thinking is disabled), stores `ratio_defined: false` and `null` p-values in `#packet`, and renders as diagonal `.na` in `Results`, `Independence`, and `S vs X` with **no invented p-value**. Every other unmasked test has strictly positive control sum and displays a valid numeric p-value in `[0, 1]`.

---

## 2. SHA-256 Integrity Ledger (Before & After Audit)

All read-only files under audit were hashed before any audit step ran and re-verified after all computations and headless-Chrome sweeps finished (`0` bytes altered):

| File Role | Path | SHA-256 Before | SHA-256 After | `official_settlement` | Status |
|---|---|---|---|---|---|
| **Token-split dashboard under audit** | `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` | `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d` | `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d` | `false` (`top` + `2,342/2,342`) | **UNCHANGED** |
| **Canonical recovered per-case CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `false` (`6,254/6,254`) | **UNCHANGED** |
| **Step-0 pre-payload CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | `false` (`6,254/6,254`) | **UNCHANGED** |
| **Token component CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv` | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | `false` (`6,254/6,254`) | **UNCHANGED** |
| **Previous audited dashboard (comparison)** | `studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/dashboard.html` | `2690833d1b998ca6aca96224ebbfca510fa90b059be6658f9aa52e7f0161af99` | `2690833d1b998ca6aca96224ebbfca510fa90b059be6658f9aa52e7f0161af99` | `false` (`top` + `862/862`) | **UNCHANGED** |

*(In addition, programmatic comparison confirms all `12` pre-existing datasets / `862` JSON records in `709a695e…` are bit-for-bit identical to `2690833d…`.)*

---

## 3. Audit Counts & Results by Test Family (Families 1–7)

Across `dashboard.html`, **`946` unique unmasked numeric p-values** (plus **`80` unique unmasked zero-denominator `NA` component test slots** on `thinking-off` `Reasoning` and **`888` X-masked `X/SX` test slots** rendered as diagonal `.na`) are backed by **`2,228` hypothesis-test records** (plus `56` `raw_accuracy`, `56` `raw_tokens`, and `2` `long_context_vs_matched_base` diagnostic records = **`2,342` total packet records**):

| Family | Test Description & Locked Direction | Packet Dataset(s) | Packet Records Checked | Unmasked Displayed Numeric Tests | Unmasked Zero-Control `NA` Tests | X-Masked (`NA` in UI) Records | Mismatches (Packet & DOM) |
|---|---|---|---:|---:|---:|---:|---:|
| **1. Accuracy vs control `U`** | 2-sided exact paired McNemar (`H0: acc_editor = acc_U`), `all_ids` & `both_finished`, `on` / `off` / `side-by-side` | `accuracy_vs_control` | **`168`** | **`72`** (`36`/rule: `14 S` + `2 X` + `2 SX` × `2` modes) | `0` | `96` (`12` sets × `2` arms × `2` modes × `2` rules) | **`0`** |
| **2. Existing total-token `Summary` vs control `U`** | `Save` (`1 − ΣT_A/ΣT_U`), `Tok/case`, 1-sided 95% lower boot bound (`@ p=0.05`), 1-sided sign-flip perm `p (>0%)` (+ aux `p_boot >0%`) | `token_vs_control` | **`84`** | **`36`** (`18`/mode × `2` modes; `144` summary cells) | `0` | `48` (`12` sets × `2` arms × `2` modes) | **`0`** |
| **3. Existing `Thresholds` vs control `U`** | 1-sided case bootstrap `H1: Save > 10%, 15%, 20%` + `@ p=0.05` on `Pre-payload` (`bills × P0`) and `Total tokens` (+ aux 2-sided `p` & `2` LC-vs-base diag records) | `token_pre_payload_threshold_tests` (`252`), `token_threshold_tests` (`252`), `long_context_vs_matched_base` (`2`) | **`506`** (`504` + `2` diag) | **`216`** p-tests (`108` Pre + `108` Total) + **`72`** `@ p=0.05` bounds | `0` | `288` (`144` Pre + `144` Total) | **`0`** |
| **4. Existing `Independence` & `S vs X`** (`memory_kv`, `memory_vector`) | **Indep:** 2-sided 4-arm case bootstrap `H0: S×X = SX` (`gate 0.05`) on Total tokens (`4`) & Accuracy (`8`); **`S vs X`:** 2-sided McNemar (`8`), 1-sided Summary (`4`), 1-sided Pre & Total Thresholds (`12 + 12`) | `independence_tokens`, `independence_accuracy_multiplicative`, `s_vs_x_accuracy`, `s_vs_x_tokens`, `s_vs_x_pre_payload_thresholds`, `s_vs_x_token_thresholds` | **`48`** | **`48`** p-tests (`4 + 8 + 8 + 4 + 12 + 12`) + **`12`** `@ p=0.05` bounds | `0` | `0` | **`0`** |
| **5a. New component `Summary` vs control `U`** (`Input`, `Reasoning`, `Sole out`, `Cons. out`) | `Save` (`1 − ΣC_A/ΣC_U`), `Tok/case`, 1-sided 95% lower boot bound (`@ p=0.05`), 1-sided sign-flip perm `p (>0%)`; `NA` if `ΣC_U = 0` | `component_token_vs_control` | **`336`** | **`126`** (`72` `on` across 4 comps + `54` `off` across 3 positive comps) | **`18`** (`off` `Reasoning`: `14 S` + `2 X` + `2 SX`) | `192` (`168` defined + `24` `off` `Reasoning` `NA`) | **`0`** |
| **5b. New component `Thresholds` vs control `U`** (`Input`, `Reasoning`, `Sole out`, `Cons. out`) | 1-sided case bootstrap `H1: Save > 10%, 15%, 20%` + `@ p=0.05` shown in `Results` `Thresholds` view; `NA` if `ΣC_U = 0` | `component_token_threshold_tests` | **`1,008`** | **`378`** p-tests (`126 × 3` thresholds) + **`126`** `@ p=0.05` bounds | **`54`** (`18 × 3` `off` `Reasoning`) | `576` (`504` defined + `72` `off` `Reasoning` `NA`) | **`0`** |
| **6. Component `Independence` & Component `S vs X`** (`memory_kv`, `memory_vector`) | **Comp Indep:** 2-sided 4-arm bootstrap `H0: S×X = SX` (`16`); **Comp `S vs X`:** 1-sided Summary (`16`) & 1-sided `10/15/20%` Thresholds (`48`); `NA` if arm/control sum `= 0` | `independence_component_tokens`, `s_vs_x_component_tokens`, `s_vs_x_component_thresholds` | **`80`** | **`70`** p-tests (`14` Indep + `14` `S vs X` Sum + `42` `S vs X` Thr) + **`28`** `@ p=0.05` bounds | **`10`** (`off` `Reasoning`: `2` Indep + `2` Sum + `6` Thr) | `0` | **`0`** |
| **7. Prose p-values in `Overview` & `Data & methods`** | Printed prose p-values and MC SE compared against rendered table cells and recomputed values | Rendered DOM (`Overview`, `Data & methods`) | **`7` mentions** (`2` empirical `p` + `5` `α/gate 0.05`) | **`2`** empirical test p-values (`0.0002`, `<0.0001`) + MC SE `~0.0032` | — | — | **`0`** |
| **Total Hypothesis-Test Scope** | **All 7 families combined** *(+ `112` raw accuracy/token sum records = `2,342` packet records; `558` DOM states / `309,264` cells)* | **All `18` datasets + Full DOM** | **`2,230` test records** (`2,342` total) | **`946` unique displayed p-values** (`70,668` DOM p-cells) | **`82` `NA` records** (`123,600` DOM `.na` cells incl. X-mask) | **`1,200` X-masked records** | **`0`** |

### Detailed Verification of Family 7 (Prose P-Values in `Overview` and `Data & methods`)

- **`Overview` view:** Prints `0` empirical test p-values (`14` scoring sets, `3,127` scoring cases per mode, `memory_kv, memory_vector` X at 100% — all verified exact).
- **`Data & methods` view:** Prints two empirical test p-values and one Monte Carlo standard error claim, all dynamically derived and matching the `Results` / `Independence` tables identically:
  1. `thinking-on` `multi_turn_long_context` (`S vs U` total-token `Summary`): prose prints **`+21.9k tok/case (+13.3%, p = 0.0002)`** (`1.54×` matched `multi_turn_base` absolute savings, `2.61×` control payload inflation) — exact match to `Results` table row (`Save = +13.3%`, `Tok/case = +21.9k`, `@ p=0.05 = +7.1%`, `p (>0%) = 0.0002`, underlying `2 / 10,001 = 0.00019998`).
  2. `thinking-off` `multi_turn_long_context` (`S vs U` total-token `Summary`): prose prints **`+10.1k tok/case (+9.6%, p <0.0001)`** (`0.90×` matched `multi_turn_base` absolute savings, `2.19×` control payload inflation) — exact match to `Results` table row (`Save = +9.6%`, `Tok/case = +10.1k`, `@ p=0.05 = +6.0%`, `p (>0%) = <0.0001`, underlying `1 / 10,001 = 0.00009999`).
  3. `Independence` prose prints **`decision gate p = 0.05 (MC standard error ~0.0032 near p = 0.05)`** — exact match to the two-sided doubled-tail bootstrap standard error $2\sqrt{p_1(1-p_1)/10,000} = 0.00312\text{–}0.00323$ for $p \in [0.046, 0.057]$ ($p_1 \in [0.023, 0.0285]$).

---

## 4. Methodological, Statistical, Pairing, Rounding & Monte Carlo Checks

### 4.1 Pairing Toggles & Same-Ground Audit

- **Packet storage:** `default_pairing` is `{"on": "all_ids", "off": "both_finished"}`. Accuracy datasets (`raw_accuracy`, `accuracy_vs_control`, `independence_accuracy_multiplicative`, `s_vs_x_accuracy`) and `raw_tokens` store both `all_ids` and `both_finished`. All token-save and token-independence datasets (`token_vs_control`, `token_threshold_tests`, `token_pre_payload_threshold_tests`, `component_token_vs_control` [`336` records], `component_token_threshold_tests` [`1,008` records], `independence_tokens`, `independence_component_tokens`, `s_vs_x_tokens`, `s_vs_x_token_thresholds`, `s_vs_x_pre_payload_thresholds`, `s_vs_x_component_tokens`, `s_vs_x_component_thresholds`) store `pairing_rule: "both_finished"`.
- **What the rendered dashboard shows across pairing toggles (`Auto`, `All ids`, `Both finished`) and thinking modes (`Thinking on`, `Thinking off`, `Side by side`):**
  1. The filter control is explicitly titled **`Accuracy pairing`** (`[Auto] [All ids] [Both finished]`).
  2. Every table's top mode banner explicitly states **both** active pairing rules:
     - `Results` & `S vs X`: `thinking-<mode> · acc & raw tok: <active_rule> · save tests: both_finished`
     - `Independence`: `thinking-<mode> · acc: <active_rule> · tok: both_finished`
  3. Every rendered p-value cell's `title` tooltip (`70,668 / 70,668` checked across all `558` states) explicitly labels the exact `thinking-<mode>`, `n = <n> same case_ids`, and `pairing = <rule>` that produced that p-value (`0` label mismatches).
  4. **Empirical case-set equivalence:** Across all `6,254` rows × `4` arms in `per_case_accuracy_tokens.csv`, there are **`0` unfinished scoring slots (`finished == 1` on `25,016 / 25,016` slots)** and **`0` differences between `correct_<arm>` and `correct_allids_<arm>`**. Consequently, `all_ids` and `both_finished` evaluate on the **exact same ordered `case_id` vector (`n = n_total`)** on every set and mode, so zero case-set divergence exists between accuracy and token columns on any row.

### 4.2 Thinking-Off Reasoning `null -> 0` Decision & Impact on Reasoning and Sole-Output Tests

Direct audit of raw `bills.jsonl` (`65,054` `thinking-on` bills, `56,548` `thinking-off` bills, `207` `retry39-live` bills), `run.json`, and `attempts.jsonl` confirms:
- In `thinking-on` (`thinking_modes_authorized: ["on"]`), `reasoning_tokens` is **never `null`** (`0` null, `14,890` explicit `0`, `50,164` positive; `0 <= reasoning_tokens <= output_tokens` on `100%` of bills).
- In `thinking-off` + `retry39-live` (`thinking_modes_authorized: ["off"]`, `100%` of `sent` attempts verified `"thinking": "off"`), DeepSeek omitted `reasoning_tokens` (`null`) on `56,602 / 56,755` bills and explicitly returned `0` on `153 / 56,755` bills (all `153` in succeeded scoring sessions `1` and `3`), with **`0` positive values anywhere**. Across `49` identical-`body_sha256` request groups in `thinking-off` sessions `1` and `3` where one request returned `reasoning_tokens: 0` and a sibling arm's bit-for-bit identical request returned `reasoning_tokens: null`, deterministic identical outputs have identical `output_tokens` (`0` hidden reasoning tokens).
- **Consequence for the two affected component test families:**
  1. **Reasoning tests (`thinking-off`):** Because $\sum \text{reasoning}_B = 0$ on every set and arm in `thinking-off` (whether `null` is resolved to `0` or treated as unobserved alongside explicit `0`s), the saving ratio $1 - 0/0$ and 4-arm multiplicative ratio are mathematically undefined. The dashboard rightly sets `ratio_defined: false` and `p = null` on all `thinking-off` reasoning records and renders diagonal `NA` on every cell (`0` invented p-values).
  2. **Sole-output tests (`sole_output = output_tokens − reasoning_tokens`, `thinking-off`):** Resolving `null -> 0` under disabled thinking is what makes `sole_output_tokens == output_tokens == consolidated_output_tokens` well-defined across all `12,508` `thinking-off` slots rather than `NA`. When `sole_output` and `consolidated_output` have identical per-case vectors (`thinking-off`), the locked implementation canonically shares the `"consolidated_output"` PRNG stream so identical data columns display identical Monte Carlo figures; re-testing with an independent `"sole_output"` PRNG seed confirms **`0` significance/gate flips** across all sets (`max |Δp| = 0.0101` far from `0.05`).

### 4.3 Directionality, Bounds, Rounding, and Significance Styling

- **Locked directionality (`100%` verified):**
  - Two-sided exact binomial McNemar (`min(1, 2 · Σ_{i=0}^{min(b,c)} C(b+c, i) / 2^{b+c})`) on `Results` and `S vs X` accuracy.
  - One-sided upper-tail paired within-case sign-flip permutation (`H1: Save > 0%`, exact $2^n$ enumeration for $n \le 16$ [`live_parallel` $n=2$, `live_relevance` $n=11$]; Monte Carlo $B = 10,000$ Phipson–Smyth `(1 + #{Save* >= Save_obs}) / (B_valid + 1)` for $n > 16$, evaluated via exact integer cross-product `new_A * sum_B <= sum_A * new_B`) on all `Summary` `p (>0%)` tests.
  - One-sided paired case-bootstrap (`H1: Save > τ` for $\tau \in \{10\%, 15\%, 20\%\}$, `(1 + #{(100 − τ_pct)·boot_B <= 100·boot_A}) / (B_valid + 1)`) on all `Thresholds` tests.
  - Two-sided paired 4-arm case-bootstrap (`H0: C_SX · C_U = C_S · C_X`, `min(1, 2 · min(p_le, p_ge))` using exact integer cross-products so zero exact ties are dropped) on all `Independence` tests.
- **Range & integer overflow check:** Every non-null `p_*` value (`3,904 / 3,904` in `#packet`) lies in `[0.0, 1.0]`. Every integer cross-product across all permutations and bootstraps satisfies `max_product < 2^51 << 2^63 − 1` (zero `int64` overflow, verified against arbitrary-precision Python `int`).
- **Rounding & `0.05` boundary separation:**
  - Underlying p-values were audited **unrounded** (`tol = 10^-14`), confirming displayed rounding never masks a different underlying p-value.
  - Across all `946` unique unmasked displayed numeric p-values, the largest value strictly below `0.05` is **`0.0469953…` -> `"0.047"`** (`on | memory_vector | X vs U | reasoning p(>0%)`), and the smallest value at or above `0.05` is **`0.0505949…` -> `"0.051"`** (`on | memory_vector | Independence | input`). No displayed p-value falls in `[0.0470, 0.0505)`, no value formats as `"0.050"`, and rounding **never** hides a crossing of `0.05`.
- **Significance styling:** Across all `70,668` rendered p-value cells in `558` DOM states, green `.sig` styling appears **if and only if** `p < 0.05` (`0` mismatches), and `Independence` gate cells display `"reject"` iff `p < 0.05` and `"retain"` iff `p >= 0.05` (`0` mismatches).

### 4.4 Bootstrap Lower Bounds (`@ p=0.05`) & Percentile Convention

- **Percentile convention:** Every `@ p=0.05` bound matches `100 * np.quantile(1 - boot_A / boot_B, 0.05)` (locked NumPy default Hyndman–Fan Type 7 linear interpolation at virtual order statistic `0.05 * (B_valid - 1)`) with `SEED = 20261204` (`766` unique length-prefixed SHA-256 32-bit PRNG seeds, `0` collisions). Conditioning on `boot_B > 0` occurs on only one unmasked test (`on | live_parallel | S vs U | reasoning`, $n=2$, $U=[33,0]$, $S=[38,18]$, `boot_draws_used = 7,499 / 10,000`, `@ p=0.05 = -69.7%`); every other positive-control test in the study has `boot_draws_used = 10,000 / 10,000`.
- **Threshold CI duality (`0` inversions):** Across all `1,584` threshold test records (`504` existing + `1,008` component + `24` `S vs X` + `48` component `S vs X`), `p_one_sided_gt_threshold < 0.05` agrees **100% (`0` differences)** with `boot_lower_95_one_sided_pct > threshold_pct`. Compare `method="lower"` / `"higher"` quantiles: differences at $B = 10,000$ are `< 0.02` percentage points on typical sets and produce `0` threshold gate changes.
- **Note on `Summary` dual `@ p=0.05` (case bootstrap) vs `p (>0%)` (sign-flip permutation):** As locked, `Summary` displays the case-bootstrap 95% lower bound (`@ p=0.05`) alongside the paired sign-flip permutation p-value (`p (>0%)`). While `p_boot_one_sided_saving_gt_0 < 0.05` agrees `100%` (`0` differences) with `@ p=0.05 > 0%`, there are `5` unmasked rows where `@ p=0.05 > 0%` while sign-flip `p (>0%) >= 0.05`: three on `live_parallel` ($n=2$, where $2^2 = 4$ exact sign flips have a discrete minimum attainable p-value of $1/4 = 0.250$ even when every case saves tokens) and two on `on | memory_vector | S vs U` (`Total`: `@ p=0.05 = +2.0%`, `p_boot = 0.035`, sign-flip `p = 0.053`; `Input`: `@ p=0.05 = +3.0%`, `p_boot = 0.031`, sign-flip `p = 0.052`, driven by a single heavy-tailed `645k`-token control `U` case). Both statistics are exact for their respective locked estimators.

### 4.5 Independent Fresh-Seed (`B = 100,000`) Monte Carlo Error & Near-`0.05` SE Audit

To verify that no Monte Carlo p-value suffers from seed coupling or implementation bias, all **`844` unique unmasked Monte Carlo p-values** (`n > 16` sign-flip permutations, threshold bootstraps, and 4-arm independence bootstraps) were independently re-run using an unrelated 128-bit SHA-256 PRNG stream (`SEED = 20261212`) with **`B = 100,000` draws**:
- **Theoretical MC standard errors at $B = 10,000$ near $p = 0.05$:**
  - **One-sided tests** (`Summary` `p (>0%)` for $n > 16$, and `Thresholds` `10% / 15% / 20%`): $\text{SE}_{\text{1-sided}}(0.05) = \sqrt{0.05 \times 0.95 / 10,000} = \mathbf{0.00218}$ (`~0.0022`).
  - **Two-sided doubled-tail tests** (`Independence` at $p \approx 0.05$, smaller tail $p_1 \approx 0.025$): $\text{SE}_{\text{2-sided}}(0.05) = 2\sqrt{0.025 \times 0.975 / 10,000} = \mathbf{0.00312}$ (`~0.0032` at $p = 0.053$).
- Across all `844` Monte Carlo comparisons, **every single difference between the dashboard's locked $B = 10,000$ p-value and the independent $B = 100,000$ p-value is strictly within normal Monte Carlo sampling error** (`max |z| = 2.713`, well below the $\mathbb{E}[\max_{1\le i\le 844}|Z_i|] \approx 3.85$ extreme-value expectation for `844` independent normal draws).
- **Every unmasked test near the `0.05` boundary (`0.03 <= p <= 0.06`):**

| Test (`Mode \| Set \| Arms \| Metric`) | Sided | Dashboard `B=10,000` `p` (Shown) | Independent `B=100,000` `p` | `B=10,000` MC SE | `|z|` Diff | Assessment |
|---|---:|---:|---:|---:|---:|---|
| `off \| memory_vector \| S vs U \| Total >10%` | 1-sided | `0.03080` (`0.031`) | `0.03152` | `0.00175` | `0.39` | Exact locked match; stable `< 0.05` |
| `off \| multi_turn_miss_param \| S vs U \| Total >20%` | 1-sided | `0.03590` (`0.036`) | `0.03426` | `0.00182` | `0.86` | Exact locked match; stable `< 0.05` |
| `on \| memory_kv \| S vs U \| Pre-payload >10%` | 1-sided | `0.04040` (`0.040`) | `0.04140` | `0.00199` | `0.48` | Exact locked match; stable `< 0.05` |
| `on \| multi_turn_miss_func \| S vs U \| Input >15%` | 1-sided | `0.04580` (`0.046`) | `0.04460` | `0.00206` | `0.55` | Exact locked match; stable `< 0.05` |
| `off \| memory_vector \| 4-arm \| Indep Total` | 2-sided | `0.04620` (`0.046`) | `0.04888` | `0.00309` | `0.83` | Exact locked match; `< 0.05` in both `10k` & `100k` (`~1.2 SE` below `0.05`) |
| `on \| memory_vector \| X vs U \| Reasoning p(>0%)` | 1-sided | `0.04700` (`0.047`) | `0.04609` | `0.00210` | `0.41` | Exact locked match; `< 0.05` in both `10k` & `100k` (`~1.4 SE` below `0.05`) |
| `on \| memory_vector \| 4-arm \| Indep Input` | 2-sided | `0.05059` (`0.051`) | `0.04874` | `0.00308` | `0.57` | Exact locked match; true $p \approx 0.049$ sits right on `0.05` within `0.6 SE` |
| `on \| memory_vector \| S vs U \| Input p(>0%)` | 1-sided | `0.05219` (`0.052`) | `0.05153` | `0.00221` | `0.29` | Exact locked match; stable `>= 0.05` |
| `off \| memory_kv \| 4-arm \| Indep Accuracy` | 2-sided | `0.05299` (`0.053`) | `0.05848` | `0.00337` | `1.55` | Exact locked match; stable `>= 0.05` |
| `off \| memory_vector \| 4-arm \| Indep Input` | 2-sided | `0.05299` (`0.053`) | `0.05218` | `0.00319` | `0.24` | Exact locked match; stable `>= 0.05` |
| `on \| memory_vector \| S vs U \| Total p(>0%)` | 1-sided | `0.05349` (`0.053`) | `0.05428` | `0.00227` | `0.33` | Exact locked match; stable `>= 0.05` |
| `on \| memory_vector \| 4-arm \| Indep Total` | 2-sided | `0.05659` (`0.057`) | `0.05374` | `0.00323` | `0.84` | Exact locked match; stable `>= 0.05` |
| `on \| multi_turn_miss_param \| S vs U \| Sole out p(>0%)` | 1-sided | `0.05969` (`0.060`) | `0.06021` | `0.00238` | `0.21` | Exact locked match; stable `>= 0.05` |

---

## 5. Required Worked Checks

### 5.1 Worked Check 1: `multi_turn_long_context` (`S vs U`, `n = 200` Paired Same-Ground Cases)

#### A. Accuracy Hypothesis Tests (`S vs U`, Two-Sided Exact McNemar)

| Thinking Mode | Pairing Rule | `n` | `S` Correct (`%`) | `U` Correct (`%`) | Discordant (`+S/-U`) | Exact Rational / Float `p_two_sided` | Displayed `p` | Match |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `thinking-on` | `all_ids` *(default)* & `both_finished` | `200` | `109` (`54.5%`) | `115` (`57.5%`) | `+19 / -25` (`44` total) | `0.4513808323961257` | **`0.451`** | **EXACT** |
| `thinking-off` | `both_finished` *(default)* & `all_ids` | `200` | `114` (`57.0%`) | `122` (`61.0%`) | `+9 / -17` (`26` total) | `0.16863754391670227` | **`0.169`** | **EXACT** |

#### B. `thinking-on` — Total-Token, Pre-Payload, and Four Component Tests (`S vs U`, `n = 200`, `both_finished`)

| Test Series | `ΣU` (`B`) | `ΣS` (`A`) | `Save` (Shown) | `Tok/case` (Shown) | `@ p=0.05` Unrounded (Shown) | Sign-Flip `p (>0%)` (`exceed/draws`, Shown) | Thresholds `10% \| 15% \| 20%` (Shown) | Match |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Total tokens** (`in + cons. out`) | `32,894,288` | `28,515,037` | `+13.3131%` (**`+13.3%`**) | `+21,896.26` (**`+21.9k`**) | `+7.1270%` (**`+7.1%`**) | `0.00019998` (`1/10,000`, **`0.0002`**) | `0.197 \| 0.686 \| 0.968` | **EXACT** |
| *Main `Thresholds` default: `Pre-payload` (`bills × P0`)* | `9,355,187` | `6,802,979` | `+27.2812%` (`+27.3%`) | `+12,761.04` *(pre)* | `+25.7515%` (**`+25.8%`**) | — | **`<0.0001 \| <0.0001 \| <0.0001`** (`0/10,000` each) | **EXACT** |
| **1. Input** (`prompt_tokens`) | `32,315,726` | `27,920,939` | `+13.5995%` (**`+13.6%`**) | `+21,973.94` (**`+22.0k`**) | `+7.2903%` (**`+7.3%`**) | `0.00029997` (`2/10,000`, **`0.0003`**) | `0.180 \| 0.653 \| 0.963` | **EXACT** |
| **2. Reasoning** (`reasoning_tokens`) | `304,510` | `306,352` | `-0.6049%` (**`-0.6%`**) | `-9.21` (**`-9`**) | `-16.2364%` (**`-16.2%`**) | `0.51944806` (`5,194/10,000`, **`0.519`**) | `0.895 \| 0.972 \| 0.996` | **EXACT** |
| **3. Sole output** (`out − reas`) | `274,052` | `287,746` | `-4.9969%` (**`-5.0%`**) | `-68.47` (**`-68`**) | `-11.4131%` (**`-11.4%`**) | `0.91010899` (`9,101/10,000`, **`0.910`**) | `1.000 \| 1.000 \| 1.000` | **EXACT** |
| **4. Consolidated output** (`out`) | `578,562` | `594,098` | `-2.6853%` (**`-2.7%`**) | `-77.68` (**`-78`**) | `-11.9761%` (**`-12.0%`**) | `0.67283272` (`6,728/10,000`, **`0.673`**) | `0.993 \| 1.000 \| 1.000` | **EXACT** |

- *Component additivity (`thinking-on`):* `U`: `304,510 + 274,052 = 578,562` and `32,315,726 + 578,562 = 32,894,288`; `S`: `306,352 + 287,746 = 594,098` and `27,920,939 + 594,098 = 28,515,037`.

#### C. `thinking-off` — Total-Token, Pre-Payload, and Four Component Tests (`S vs U`, `n = 200`, `both_finished`)

| Test Series | `ΣU` (`B`) | `ΣS` (`A`) | `Save` (Shown) | `Tok/case` (Shown) | `@ p=0.05` Unrounded (Shown) | Sign-Flip `p (>0%)` (`exceed/draws`, Shown) | Thresholds `10% \| 15% \| 20%` (Shown) | Match |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Total tokens** (`in + cons. out`) | `21,180,286` | `19,154,884` | `+9.5627%` (**`+9.6%`**) | `+10,127.01` (**`+10.1k`**) | `+5.9517%` (**`+6.0%`**) | `0.00009999` (`0/10,000`, **`<0.0001`**) | `0.573 \| 0.996 \| 1.000` | **EXACT** |
| *Main `Thresholds` default: `Pre-payload` (`bills × P0`)* | `8,143,706` | `5,903,539` | `+27.5080%` (`+27.5%`) | `+11,200.84` *(pre)* | `+26.2477%` (**`+26.2%`**) | — | **`<0.0001 \| <0.0001 \| <0.0001`** (`0/10,000` each) | **EXACT** |
| **1. Input** (`prompt_tokens`) | `20,898,744` | `18,880,006` | `+9.6596%` (**`+9.7%`**) | `+10,093.69` (**`+10.1k`**) | `+5.8182%` (**`+5.8%`**) | `0.00009999` (`0/10,000`, **`<0.0001`**) | `0.540 \| 0.996 \| 1.000` | **EXACT** |
| **2. Reasoning** (`reasoning_tokens`) | `0` | `0` | **`NA`** (`null`) | **`NA`** | **`NA`** (`null`) | **`NA`** (`null`, `ΣU = 0`) | **`NA \| NA \| NA`** | **EXACT (`NA`)** |
| **3. Sole output** (`out − reas`) | `281,542` | `274,878` | `+2.3670%` (**`+2.4%`**) | `+33.32` (**`+33`**) | `-4.8098%` (**`-4.8%`**) | `0.31426857` (`3,142/10,000`, **`0.314`**) | `0.958 \| 0.996 \| 1.000` | **EXACT** |
| **4. Consolidated output** (`out`) | `281,542` | `274,878` | `+2.3670%` (**`+2.4%`**) | `+33.32` (**`+33`**) | `-4.8098%` (**`-4.8%`**) | `0.31426857` (`3,142/10,000`, **`0.314`**) | `0.958 \| 0.996 \| 1.000` | **EXACT** |

- *Component additivity (`thinking-off`):* `U`: `0 + 281,542 = 281,542` and `20,898,744 + 281,542 = 21,180,286`; `S` (using succeeded session `9` `76,300 + 796 = 77,096` on `multi_turn_long_context_69`): `0 + 274,878 = 274,878` and `18,880,006 + 274,878 = 19,154,884`.

### 5.2 Worked Check 2: All `thinking-off` Reasoning Tests Are `NA`

Verified across both `#packet` and all `558` rendered DOM states:
- **`Results` (`component_token_vs_control` & `component_token_threshold_tests`):** All `42` `thinking-off` `Reasoning` summary records (`18` unmasked + `24` X-masked) and all `126` `thinking-off` `Reasoning` threshold records (`54` unmasked + `72` X-masked) have `sum_A = 0`, `sum_B = 0`, `ratio_defined = false`, `p_* = null`, and render strictly as `4` diagonal `.na` cells per block (`0` numbers or p-values shown).
- **`Independence` (`independence_component_tokens`):** Both `thinking-off` `Reasoning` records (`memory_kv`, `memory_vector`) have `sum_U = sum_S = sum_X = sum_SX = 0`, `ratio_defined = false`, `p_two_sided = null`, and render strictly as `4` diagonal `.na` cells per block.
- **`S vs X` (`s_vs_x_component_tokens` & `s_vs_x_component_thresholds`):** Both `thinking-off` `Reasoning` summary records (`2`) and all `6` threshold records (`memory_kv`, `memory_vector` × `10/15/20%`) have `sum_S = 0`, `sum_X = 0`, `ratio_defined = false`, `p_* = null`, and render strictly as `4` diagonal `.na` cells per block.

### 5.3 Worked Check 3: The Four Succeeded-Run `thinking-off` Multi-Session Slots

Re-scanning all `121,809` raw bills confirms there are `0` multi-session scoring slots in `thinking-on` and `4` multi-session scoring slots in `thinking-off`. Every one binds exclusively to its succeeded session (`68,900` / `71,606` / `104,328` / `77,096` total tokens):

| Case ID (`Set`, `Mode`) | Arm | Excluded Earlier Session (`Total / Bills`) | Succeeded Session Kept | Input (`prompt`) | Reasoning | Sole Output | Cons. Output (`output`) | **Total Tokens** | Bills | Status |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `multi_turn_miss_func_178` (`multi_turn_miss_func`, `off`) | `SX` | `off_base` s3 (`34,833 / 8`, skipped) | `retry39` **s1** | `66,195` | `0` | `2,705` | `2,705` | **`68,900`** | `13` | **VERIFIED** |
| `multi_turn_miss_param_178` (`multi_turn_miss_param`, `off`) | `SX` | `off_base` s6 (`72,461 / 15`, interrupted) | `off_base` **s7** | `69,963` | `0` | `1,643` | `1,643` | **`71,606`** | `15` | **VERIFIED** |
| `multi_turn_long_context_67` (`multi_turn_long_context`, `off`) | `SX` | `off_base` s7 (`5,689 / 2`, interrupted) | `off_base` **s8** | `103,278` | `0` | `1,050` | `1,050` | **`104,328`** | `13` | **VERIFIED** |
| `multi_turn_long_context_69` (`multi_turn_long_context`, `off`) | `S` | `off_base` s8 (`29,138 / 5`, interrupted) | `off_base` **s9** | `76,300` | `0` | `796` | `796` | **`77,096`** | `11` | **VERIFIED** |

---

## 6. Reproducibility & Final Governance Attestation

- **Re-run command (offline, read-only):**
  ```bash
  python3 studies/consolidated-2026-12-11/dashboards/pvalue-audit-token-split-2026-12-12/audit_pvalues_token_split.py
  ```
- **Governance checks verified:**
  - `official_settlement` remains **`false`** everywhere (top-level `#packet`, all `2,342` dashboard records, all three CSVs, and this audit). No official or READY claim is made.
  - Strictly offline execution; zero evaluation flies started, stopped, or resumed; zero provider calls; zero API keys printed; zero external repositories or sibling worktrees touched.
  - All five protected files (`reaudit-token-split-2026-12-12/dashboard.html` `709a695e…`, `per_case_accuracy_tokens.csv` `90cb5c30…`, `per_case_step0_pre_payload_tokens.csv` `0ab8961c…`, `per_case_token_components.csv` `ba5d3fc2…`, and `audited-recreated-2026-12-12/dashboard.html` `2690833d…`) have identical SHA-256 digests before and after this audit.
  - Committed locally on `agy/carbon-pvalue-audit-token-split-2026-12-12` only; **nothing pushed, nothing merged, no PR opened, `pr_open.sh` not run**; `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`; `main` remains `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`.
