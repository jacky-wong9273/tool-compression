# Independent Carbon-High Numerical & Same-Ground Audit (`CARBON_AUDIT.md`)

- **Audit Date:** 2026-12-11
- **Branch / Worktree:** `agy/carbon-number-audit-2026-12-11` (`jacky-wong9273/tool-compression`)
- **Settlement Status:** `official_settlement = false` (unofficial consolidation; not official and not READY)
- **Audit Mode:** Strictly read-only on all previously delivered files, raw data, methods, and dashboards; zero live calls or paid retries started.
- **Total Numerical / Same-Ground Mismatches Found:** **`0`**

---

## 1. File Integrity & Unchanged Digest Verification

Both required digests matched at the start of the audit and remained bit-for-bit unchanged after independent extraction, headless-Chrome DOM sweeping, and recomputation:

| File | Role | Expected SHA-256 | Verified Start & End SHA-256 | `official_settlement` | Status |
|---|---|---|---|---|---|
| `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | Audited recreated previous-style dashboard | `dd713a84b57bc0da550be198eef44ddf7f15f753caf799d38d0c510c3333ec54` | `dd713a84b57bc0da550be198eef44ddf7f15f753caf799d38d0c510c3333ec54` | `false` (top-level + all `596` embedded records) | **UNCHANGED / MATCH** |
| `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | Raw per-case source of truth (`6,254` data rows, header line `1`, data lines `2–6255`) | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` | `false` (`6,254 / 6,254` rows) | **UNCHANGED / MATCH** |

Prior self-audit documents (`recreated/AUDIT.md`, `recreated/METHODS.md`) and scripts (`verify_dashboards.py`, `generate_audit_report.py`, `build_recreated_dashboard.py`) were not reused as computation or proof. All figures were independently recomputed from `per_case_accuracy_tokens.csv` by `carbon-audit-2026-12-11/independent_audit.py` and compared against both the embedded `<script id="packet">` JSON and the live DOM rendered by `/usr/bin/google-chrome` (`playwright-core`).

---

## 2. Summary of Counts Checked (`0` Mismatches)

| Verification Layer | Scope Checked | Checked Count | Mismatches |
|---|---|---:|---:|
| **Raw CSV row & slot invariants** | `6,254` rows (`3,127` `on` + `3,127` `off`), `4` arms (`25,016` scoring slots: `24,985` finished + `31` unfinished) | `25,016` slots | **`0`** |
| **Same-ground test audits** | `168` accuracy vs `U` + `84` token vs `U` + `4` token indep + `8` acc indep + `8` `S vs X` acc + `4` `S vs X` tok | `276` tests | **`0`** |
| **Embedded `#packet` metadata** | Top-level flags (`official_settlement=false`, `raw_csv_sha256`, `seed`, `b_boot`, `b_perm`, `default_pairing`, `same_ground_rule`) | `10` fields | **`0`** |
| **Embedded `#packet` dataset fields** | All `9` datasets / `596` records (`raw_accuracy` `56`, `accuracy_vs_control` `168`, `token_vs_control` `84`, `token_threshold_tests` `252`, `independence_tokens` `4`, `independence_accuracy_multiplicative` `8`, `s_vs_x_accuracy` `8`, `s_vs_x_tokens` `4`, `s_vs_x_token_thresholds` `12`) | `10,328` fields | **`0`** |
| **Canonical displayed UI table figures** | Distinct `(view, mode, set, pairing_rule, arm/pair, metric)` figures across `Results` (`1,121`), `Independence` (`56`), and `S vs X` (`60`) | `1,237` figures | **`0`** |
| **Displayed prose figures** | `Overview` summary cards (`2`) + `Data & methods` numerical/dilution claims (`8`) | `10` figures | **`0`** |
| **Total rows in `checked_figures.csv`** | Complete figure-by-figure audit ledger (`10 + 10,328 + 1,237 + 10`) | **`11,585` figures** | **`0`** |
| **Headless-Chrome interactive states** | `72` `Results` states + `9` `Independence` states + `18` `S vs X` states + `3` `Overview` states + `1` `Data & methods` state | `103` UI states | **`0`** |
| **Rendered DOM `<td>` cells swept** | `12,504` numeric/decision cells + `6,912` masked diagonal `NA` cells across all `99` interactive table states | **`19,416` cells** | **`0`** |
| **Rendered p-value same-ground tooltips** | `title` attributes on `100%` of rendered p-value cells (`thinking-<mode>`, `n = <paired>[/<total>] same case_ids`, `pairing = <rule>`) | `4,800` cells | **`0`** |
| **Secondary published CSV cross-check** | `raw-data/accuracy_pairwise_tests.csv`, `token_pairwise_tests.csv`, `independence_tokens.csv` overlapping records | `224` records | **`0`** |

---

## 3. Raw Source-of-Truth & Unfinished-Slot Verification

Independent row-by-row scan of `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` (`42` columns, header at line `1`, data at lines `2–6255`):

1. **Scoring case structure & zero prerequisites:**
   - `3,127` scoring `case_id`s in `thinking_mode = on` (CSV lines `2–3128`) and `3,127` scoring `case_id`s in `thinking_mode = off` (CSV lines `3129–6255`), appearing in identical ordered sequence across the `14` catalog sets.
   - `0` rows contain `prereq` in `case_id` (the 8 unfinished `thinking-off` `memory_rec_sum_prereq_2..9` chain steps are properly excluded from the scoring table).
2. **Finished vs. unfinished scoring slots (`31` unfinished, all `thinking-off`):**
   - `thinking-on`: **`0` unfinished slots** (`12,508 / 12,508` finished across `U, S, X, SX`). Consequently, `all_ids` and `both_finished` share the exact same `3,127` `case_id`s and produce identical accuracy counts and p-values on every set.
   - `thinking-off`: **`31` unfinished slots** (`12,477 / 12,508` finished):
     - **`30` slots on `off | memory_rec_sum | U`** (CSV lines `6101–6130`, `memory_rec_sum_0-customer-0` through `memory_rec_sum_29-customer-29`): `finished_U = 0`, `bills_U = 0`, `correct_U = ""`, `correct_allids_U = 0`, `total_tokens_U = ""`. Arms `S`, `X`, and `SX` finished all `155 / 155` cases (`CSV lines 6101–6255`). The `both_finished` paired basis against `U` is therefore strictly the **`125` U-finished rows on CSV lines `6131–6255`**.
     - **`1` slot on `off | multi_turn_miss_func | SX`** (CSV line `5369`, `multi_turn_miss_func_178`): `finished_SX = 0`, `bills_SX = 8`, `correct_SX = ""`, `correct_allids_SX = 0`, `total_tokens_SX = ""`. Arms `U`, `S`, and `X` finished all `200 / 200` cases (`CSV lines 5191–5390`; on `multi_turn_miss_func_178`, `U`, `S`, and `X` all scored `0` with `81,412`, `69,652`, and `88,874` total tokens respectively). Because `multi_turn_miss_func` has `0 / 200` X cues, `SX` is masked diagonal `NA` in the UI.
   - Across all `24,985` finished `(mode, case_id, arm)` slots: `prompt_tokens + output_tokens == total_tokens` (`0` mismatches) and `correct == correct_allids` (`0` mismatches). Across all `31` unfinished slots: `correct_allids == 0` (`0` mismatches).
3. **X-cue applicability across the 14 sets:**
   - `100.0%` coverage (`155 / 155` cases): `memory_kv` and `memory_vector` only (unmasked numeric `X` and `SX` in `Results`, and the sole two sets included in `Independence` and `S vs X`).
   - Partial coverage (`1.2%–2.2%`): `multiple` (`4 / 200 = 2.0%`), `parallel_multiple` (`3 / 200 = 1.5%`), `live_multiple` (`13 / 1053 = 1.2%`), `live_irrelevance` (`8 / 372 = 2.2%`) — rendered as diagonal `NA` with exact `c/n (pct%)` partial-coverage tooltips.
   - Zero coverage (`0.0%`): remaining `8` sets (`live_parallel`, `live_parallel_multiple`, `live_relevance`, `multi_turn_base`, `multi_turn_miss_func`, `multi_turn_miss_param`, `multi_turn_long_context`, `memory_rec_sum`) — rendered as diagonal `NA` with exact `0/n` tooltips.

---

## 4. Audit of Statistical Procedures Implemented vs. `METHODS.md`

Every displayed and embedded figure follows the exact locked procedures documented in `recreated/METHODS.md` (and matches the locked 2026-12-04 resampling implementation in `raw-data/token_pairwise_tests.csv` and `raw-data/independence_tokens.csv` to machine precision, max float difference `0.0`):

1. **Keyed deterministic PRNG from `SEED = 20261204` (`METHODS.md` §3):**
   - Rather than reusing a single unkeyed stream across different tests, each test derives an independent NumPy `PCG64` generator via:
     `s = 20261204; for k in keys: s = (s * 1_000_003 + sum(ord(c) for c in str(k))) % 2**32; rng = np.random.default_rng(s)`.
   - Stream keys implemented:
     - Token paired case bootstrap ($B = 10{,}000$, `rng.integers(0, n, size=(10000, n))`): `("boot", f"{mode}|{scope}|{A}|{B}")`.
     - Token within-case sign-flip permutation ($n > 16$, $B = 10{,}000$, `rng.integers(0, 2, size=(10000, n))`): `("perm", f"{mode}|{scope}|{A}|{B}")`. For $n \le 16$ (`live_parallel` $n=2 \implies 4$ flips; `live_relevance` $n=11 \implies 2{,}048$ flips), all $2^n$ sign configurations are enumerated exactly without Monte Carlo error.
     - 4-arm multiplicative independence ($B = 10{,}000$): `("indep_tok", f"{mode}|{scope}")` for tokens and `("indep_acc_mult", f"{mode}|{scope}|all_ids")` for accuracy (`memory_kv` and `memory_vector` have `0` unfinished slots in both modes, so `all_ids` and `both_finished` share the identical data vector and canonical RNG key; `boot_draws_used = 10,000` on every row).
2. **`@ p=0.05` (one-sided 95% lower bootstrap bound) and fixed thresholds (`10%`, `15%`, `20%`):**
   - On `both_finished` paired cases $\mathcal{C}_{AB}$, cohort token saving is $\widehat{\text{Save}} = 1 - \sum_{i \in \mathcal{C}_{AB}} T_{A,i} / \sum_{i \in \mathcal{C}_{AB}} T_{B,i}$ and $\widehat{\text{Tok/case}} = (\sum T_{B,i} - \sum T_{A,i}) / n$ (positive = arm $A$ used fewer tokens than arm $B$).
   - `@ p=0.05` is computed as `100 * np.quantile(boot_saves, 0.05)` (NumPy default linear interpolation at 0-based order-statistic index `0.05 * 9999 = 499.95`), and threshold p-values as $p(>\tau) = (1 + \#\{b : \widehat{\text{Save}}^{(b)} \le \tau\}) / (B + 1)$ for $\tau \in \{0.10, 0.15, 0.20\}$.
   - *Sensitivity check:* Comparing `np.quantile(boot_saves, 0.05)` against discrete order-statistic index `499` (exact inversion of $(1 + k)/10001 \le 0.05$) yields identical 1-decimal displayed strings on `39 / 40` unmasked rows (the sole `0.1%` rounding-boundary difference is `off | memory_kv | X vs U`: `-58.539% -> -58.5%` vs `-58.572% -> -58.6%`). Cross-checking with an unkeyed fresh `default_rng(20261204)` stream also agrees within $\le 0.08\text{ pp}$ Monte Carlo noise on all spot-checked sets. All displayed numbers follow the locked `METHODS.md` procedure 100%.
3. **One-sided sign-flip permutation `p (>0%)`:**
   - Within each paired case $i \in \mathcal{C}_{AB}$, $(T_{A,i}, T_{B,i})$ are swapped independently with probability $1/2$. Notice $T_{A,i} + T_{B,i}$ is invariant under within-case swaps, so $\widetilde{\text{Save}} \ge \widehat{\text{Save}}$ is strictly monotone in $\sum_i (\widetilde{T}_{B,i} - \widetilde{T}_{A,i})$. Exact $p = \#\{\widetilde{\text{Save}} \ge \widehat{\text{Save}} - 10^{-12}\} / 2^n$ for $n \le 16$; Monte Carlo $p = (1 + \#\{\widetilde{\text{Save}}^{(b)} \ge \widehat{\text{Save}} - 10^{-12}\}) / (B + 1)$ for $n > 16$.
4. **Two-sided exact paired McNemar (`Accuracy H0` and `S vs X`):**
   - Exact binomial tail $p = \min\!\big(1,\, 2 \sum_{k=0}^{\min(b,c)} \binom{b+c}{k} 2^{-(b+c)}\big)$ on discordant counts $b = \#\{Y_A=1, Y_B=0\}$ and $c = \#\{Y_A=0, Y_B=1\}$ ($p = 1.0$ when $b + c = 0$).
5. **Secondary `raw-data/*.csv` alignment note:**
   - `224 / 224` overlapping pairwise accuracy, pairwise token, and token-independence records match `raw-data/accuracy_pairwise_tests.csv`, `raw-data/token_pairwise_tests.csv`, and `raw-data/independence_tokens.csv` to `< 10^{-12}` (`0` mismatches). Note that `raw-data/independence_accuracy.csv` from the 2026-12-04 packet tested *additive* percentage-point interaction, whereas both `preferred-previous-style/dashboard.html` and `recreated/dashboard.html` implement and explicitly label *multiplicative* accuracy independence ($H_0: \log c_{SX} + \log c_U - \log c_S - \log c_X = 0$).

---

## 5. Same-Ground Rule Audit

Every one of the `276` embedded statistical comparisons and all `4,800` rendered p-value cells across `Results`, `Independence`, and `S vs X` passed strict same-ground verification (`0` violations):

1. **Same thinking mode:** Every test subsets strictly within `thinking_mode == "on"` or `thinking_mode == "off"`.
2. **Same ordered scoring `case_id`s (prerequisites excluded):** Before any numerator, denominator, discordant pair count, sign-flip, or bootstrap draw is evaluated, both arms (or all 4 arms in `Independence`) are restricted to the exact same ordered list of scoring `case_id`s.
3. **Same pairing rule & clear denominator disclosure:**
   - Default `Auto` accuracy pairing resolves to `all_ids` for `thinking-on` (`= both_finished`, `0` skips) and `both_finished` for `thinking-off`. Token tests always use `both_finished`.
   - In `Results`, `DS.raw_accuracy` under `both_finished` pairs each arm against control `U` (`finished_arm == 1 & finished_U == 1`) so displayed raw accuracies never mix unequal finished sets against `U`:
     - On `off | memory_rec_sum` under `both_finished` (default): `n = 125`, `U = 73.6%` (`92/125`), `S = 74.4%` (`93/125`), McNemar `S vs U` `p = 1.000` (`+14/-13`), and token-save `S vs U` (`n = 125`) all share the exact same `125` `case_id`s (`CSV lines 6131–6255`). Marginal `S = 106/155` (`68.4%`) is never juxtaposed against `U = 92/125` (`73.6%`).
     - On `off | memory_rec_sum` when `Accuracy pairing` is toggled to `All ids`: `n = 155`, `U = 59.4%` (`92/155`), `S = 68.4%` (`106/155`), and McNemar `S vs U` `p = 0.038` (`+27/-13`) all share the exact same `155` `case_id`s (`CSV lines 6101–6255`). Because the 30 unfinished `U` cases have no billed tokens, the token-save block stays on `both_finished` (`n = 125`, `CSV lines 6131–6255`) and renders an explicit inline `n=125` badge inside the first token-save cell (`n=125 -6.9%` in `Summary`; `n=125 1.000` in `Thresholds`), reinforced by the mode header `thinking-off · acc: all_ids · tok: both_finished` and cell tooltips.
     - On `off | multi_turn_miss_func` (`CSV lines 5191–5390`): unmasked arms `U` and `S` both finished `200 / 200` (`n = 200` across accuracy and token-save). For `SX` (masked diagonal `NA` in UI because X-cue coverage is `0 / 200`), the embedded `#packet` records for `both_finished` (`DS.raw_accuracy` `n_SX = 199`, `DS.accuracy_vs_control` `SX vs U` `n = 199`, `DS.token_vs_control` `SX vs U` `n = 199`) strictly exclude `multi_turn_miss_func_178` (CSV line `5369`) on **both** `SX` and `U` (`SX = 100/199 = 50.251%` vs `U = 101/199 = 50.754%`, `+19/-20`, `p = 1.000`; `ΣT_SX = 10,006,625` vs `ΣT_U = 12,601,631`, `Save = +20.593%`).

---

## 6. Mandatory Deep-Dive Rechecks (Check 4)

### 6.1 `multi_turn_long_context` — `S vs U` (`thinking-on` and `thinking-off`)

- **Source rows (`thinking-on`):** `per_case_accuracy_tokens.csv` lines `2464–2663` (`200` scoring rows, `0` skips; `all_ids` and `both_finished` are identical on all `200` `case_id`s).
- **Source rows (`thinking-off`):** `per_case_accuracy_tokens.csv` lines `5591–5790` (`200` scoring rows, `0` skips on `U` and `S`; `all_ids` and `both_finished` are identical on all `200` `case_id`s).

| Metric (`S vs U`, same `n = 200` `case_id`s) | `thinking-on` Displayed | `thinking-on` Recomputed (Exact) | `thinking-off` Displayed | `thinking-off` Recomputed (Exact) | Verdict |
|---|---:|---:|---:|---:|---|
| Displayed paired `n` | `200` | `200` (`200/200` finished) | `200` | `200` (`200/200` finished) | **MATCH** |
| Control `U` raw accuracy | `57.5%` | `57.5000%` (`115 / 200`) | `61.0%` | `61.0000%` (`122 / 200`) | **MATCH** |
| Editor `S` raw accuracy | `54.5%` | `54.5000%` (`109 / 200`) | `57.0%` | `57.0000%` (`114 / 200`) | **MATCH** |
| McNemar discordant (`+S_only / -U_only`) | tooltip `+19/-25` | `+19 / -25` (`44` discordant) | tooltip `+9/-17` | `+9 / -17` (`26` discordant) | **MATCH** |
| Two-sided exact McNemar `p` (`S vs U`) | `0.451` | `0.451380832396126` | `0.169` | `0.168637543916702` | **MATCH** |
| `Σ total_tokens_S` (`prompt` + `output`) | embedded `28515037` | `28,515,037` (`27,920,939` + `594,098`) | embedded `19184022` | `19,184,022` (`18,908,796` + `275,226`) | **MATCH** |
| `Σ total_tokens_U` (`prompt` + `output`) | embedded `32894288` | `32,894,288` (`32,315,726` + `578,562`) | embedded `21180286` | `21,180,286` (`20,898,744` + `281,542`) | **MATCH** |
| Total tokens saved (`ΣT_U − ΣT_S`) | embedded `4379251` | `+4,379,251` (`155/200` cases saved) | embedded `1996264` | `+1,996,264` (`175/200` cases saved) | **MATCH** |
| Cohort `Save` (`1 − ΣT_S / ΣT_U`) | `+13.3%` | `+13.3131046946509%` | `+9.4%` | `+9.4251040802754%` | **MATCH** |
| `Tok/case` (`(ΣT_U − ΣT_S) / 200`) | `+21.9k` | `+21,896.255` tok/case | `+10.0k` | `+9,981.320` tok/case | **MATCH** |
| `@ p=0.05` (95% 1-sided boot LB) | `+7.0%` | `+7.0124434151045%` | `+5.7%` | `+5.7409642269227%` | **MATCH** |
| Sign-flip permutation `p (>0%)` | `0.0003` *(green `.sig`)* | `3 / 10001 = 0.000299970` (`2` exceed) | `<0.0001` *(green `.sig`)* | `1 / 10001 = 0.000099990` (`0` exceed) | **MATCH** |
| Threshold `p (>10%)` (`Thresholds` view) | `0.193` | `1929 / 10001 = 0.192880712` | `0.589` | `5888 / 10001 = 0.588741126` | **MATCH** |
| Threshold `p (>15%)` (`Thresholds` view) | `0.687` | `6871 / 10001 = 0.687031297` | `0.996` | `9957 / 10001 = 0.995600440` | **MATCH** |
| Threshold `p (>20%)` (`Thresholds` view) | `0.967` | `9671 / 10001 = 0.967003300` | `1.000` | `10001 / 10001 = 1.000000000` | **MATCH** |

Also verified `Data & methods` prose claims on `multi_turn_long_context` vs `multi_turn_base`: control `U` token denominator is `32,894,288 / 12,608,225 = 2.60895×` (`2.61×` in prose) in `thinking-on` and `21,180,286 / 9,660,219 = 2.19253×` (`2.19×` in prose) in `thinking-off`, and bootstrap SD widens from `1.301%` to `3.696%` (`2.84×`) in `on` and `0.794%` to `2.210%` (`2.78×`) in `off` (`~2.8×` in prose).

### 6.2 `thinking-off` `memory_rec_sum` — `S vs U` (`both_finished` default & `all_ids` toggle)

- **Source rows (`all_ids`, `n = 155`):** `per_case_accuracy_tokens.csv` lines `6101–6255` (`155` scoring rows).
  - Lines `6101–6130` (`30` customer cases `memory_rec_sum_0-customer-0` … `29-customer-29`): `U` unfinished (`finished_U = 0`, `correct_allids_U = 0`, `bills_U = 0`); `S` finished all `30 / 30` and scored `13 / 30` (`43.33%`).
  - Lines `6131–6255` (`125` non-customer cases): both `U` and `S` finished all `125 / 125` (`both_finished` paired basis); `U` scored `92 / 125` (`73.60%`) and `S` scored `93 / 125` (`74.40%`).
  - Notice why same-ground pairing is essential here: on the `30` harder customer cases that `U` skipped, `S` scored `13 / 30` (`43.3%`), pulling `S`'s `155`-case marginal accuracy to `106 / 155 = 68.4%`. Comparing marginal `S = 68.4%` (`n = 155`) against finished-only `U = 73.6%` (`n = 125`) would manufacture an invalid `-5.2 pp` penalty from incompatible case sets, whereas on the identical `125` finished cases `S` is `+0.8 pp` higher (`74.4%` vs `73.6%`, `p = 1.000`).

| Metric (`thinking-off | memory_rec_sum | S vs U`) | `both_finished` (Default `Auto`) Displayed | `both_finished` Recomputed (`lines 6131–6255`) | `all_ids` Toggle Displayed | `all_ids` Recomputed (`lines 6101–6255` acc / `6131–6255` tok) | Verdict |
|---|---:|---:|---:|---:|---|
| Row `n` cell | `125` | `125` (`125/155` shared finished) | `155` | `155` (`155/155` all scoring IDs) | **MATCH** |
| Control `U` raw accuracy | `73.6%` | `73.6000%` (`92 / 125`) | `59.4%` | `59.3548387%` (`92 / 155`, `30` skips = `0`) | **MATCH** |
| Editor `S` raw accuracy | `74.4%` | `74.4000%` (`93 / 125`) | `68.4%` | `68.3870968%` (`106 / 155`) | **MATCH** |
| McNemar discordant (`+S_only / -U_only`) | tooltip `+14/-13` | `+14 / -13` (`27` discordant) | tooltip `+27/-13` | `+27 / -13` (`40` discordant) | **MATCH** |
| Two-sided exact McNemar `p` (`S vs U`) | `1.000` | `1.000000000000000` | `0.038` *(green `.sig`)* | `0.038477308284200` | **MATCH** |
| Token-save basis & inline `n` badge | no badge (matches row `n=125`) | `n = 125` `both_finished` | inline badge `n=125` | `n = 125` `both_finished` (`n_tok != n_acc`) | **MATCH** |
| `Σ total_tokens_S` / `Σ total_tokens_U` | embedded `651320` / `609433` | `651,320` (`640,568`p + `10,752`o) / `609,433` (`597,821`p + `11,612`o) | embedded `651320` / `609433` | `651,320` / `609,433` (same `125` rows) | **MATCH** |
| Cohort `Save` (`1 − ΣT_S / ΣT_U`) | `-6.9%` | `-6.8731099234863%` (`31` saved, `94` increased) | `n=125` `-6.9%` | `-6.8731099234863%` | **MATCH** |
| `Tok/case` (`(ΣT_U − ΣT_S) / 125`) | `-335` | `-335.096` tok/case (`-41,887 / 125`) | `-335` | `-335.096` tok/case | **MATCH** |
| `@ p=0.05` (95% 1-sided boot LB) | `-13.3%` | `-13.3253496338180%` | `-13.3%` | `-13.3253496338180%` | **MATCH** |
| Sign-flip permutation `p (>0%)` | `0.967` | `9672 / 10001 = 0.967103290` (`9671` exceed) | `0.967` | `9672 / 10001 = 0.967103290` | **MATCH** |
| Thresholds `10% \| 15% \| 20%` | `1.000 \| 1.000 \| 1.000` | `1.0 \| 1.0 \| 1.0` (`10000/10000 <= thr`) | `n=125 1.000 \| 1.000 \| 1.000` | `1.0 \| 1.0 \| 1.0` | **MATCH** |

---

## 7. Complete Figure-by-Figure Audit Tables

### 7.1 `Results` — Raw Accuracy & Two-Sided Exact McNemar vs. Control `U` (All 14 Sets)

In `thinking-on`, `all_ids` and `both_finished` are identical on all 14 sets (`0` skips); both pairing states were checked in `#packet` and Chrome DOM. For the 12 sets where X-cue coverage `< 100%`, the UI renders diagonal `NA` while the underlying embedded `#packet` values (shown in brackets `[emb: ...]`) were also verified against `per_case_accuracy_tokens.csv`.

| Mode | Pairing | Set | `n` | `U` Raw Acc (`c/n`) | `S` Raw Acc (`c/n`) | `S vs U` (`+b/-c`, `p`) | `X` / `X vs U` | `SX` / `SX vs U` | Source Rows (`per_case_accuracy_tokens.csv`) | Status |
|---|---|---|---:|---:|---:|---:|---|---|---|---|
| `on` | `all_ids` (`=both_fin`) | `multiple` | `200` | `92.5%` (`185/200`) | `93.0%` (`186/200`) | `+5/-4`, `1.000` | `NA` `[emb: 91.0% (182/200)]` | `NA` `[emb: 90.0% (180/200)]` | CSV lines `2–201` (`200` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `parallel_multiple` | `200` | `81.5%` (`163/200`) | `84.0%` (`168/200`) | `+10/-5`, `0.302` | `NA` `[emb: 82.0% (164/200)]` | `NA` `[emb: 82.5% (165/200)]` | CSV lines `202–401` (`200` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_multiple` | `1053` | `75.5%` (`795/1053`) | `76.1%` (`801/1053`) | `+43/-37`, `0.576` | `NA` `[emb: 75.0% (790/1053)]` | `NA` `[emb: 75.7% (797/1053)]` | CSV lines `402–1454` (`1053` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `1.000` | `NA` `[emb: 100.0% (2/2)]` | `NA` `[emb: 100.0% (2/2)]` | CSV lines `1455–1456` (`2` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `66.7%` (`16/24`) | `+2/-3`, `1.000` | `NA` `[emb: 66.7% (16/24)]` | `NA` `[emb: 66.7% (16/24)]` | CSV lines `1457–1480` (`24` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_irrelevance` | `372` | `76.6%` (`285/372`) | `75.5%` (`281/372`) | `+4/-8`, `0.388` | `NA` `[emb: 74.5% (277/372)]` | `NA` `[emb: 74.5% (277/372)]` | CSV lines `1481–1852` (`372` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_relevance` | `11` | `63.6%` (`7/11`) | `72.7%` (`8/11`) | `+1/-0`, `1.000` | `NA` `[emb: 72.7% (8/11)]` | `NA` `[emb: 63.6% (7/11)]` | CSV lines `1853–1863` (`11` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `multi_turn_base` | `200` | `63.0%` (`126/200`) | `59.5%` (`119/200`) | `+18/-25`, `0.360` | `NA` `[emb: 60.5% (121/200)]` | `NA` `[emb: 62.0% (124/200)]` | CSV lines `1864–2063` (`200` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `multi_turn_miss_func` | `200` | `51.5%` (`103/200`) | `48.5%` (`97/200`) | `+20/-26`, `0.461` | `NA` `[emb: 53.0% (106/200)]` | `NA` `[emb: 53.0% (106/200)]` | CSV lines `2064–2263` (`200` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `multi_turn_miss_param` | `200` | `47.5%` (`95/200`) | `47.0%` (`94/200`) | `+24/-25`, `1.000` | `NA` `[emb: 48.0% (96/200)]` | `NA` `[emb: 43.5% (87/200)]` | CSV lines `2264–2463` (`200` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `multi_turn_long_context` | `200` | `57.5%` (`115/200`) | `54.5%` (`109/200`) | `+19/-25`, `0.451` | `NA` `[emb: 56.0% (112/200)]` | `NA` `[emb: 53.5% (107/200)]` | CSV lines `2464–2663` (`200` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `memory_kv` | `155` | `77.4%` (`120/155`) | `74.2%` (`115/155`) | `+13/-18`, `0.473` | `79.4%` (`123/155`), `p=0.736` (`+19/-16`) | `78.1%` (`121/155`), `p=1.000` (`+20/-19`) | CSV lines `2664–2818` (`155` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `memory_vector` | `155` | `79.4%` (`123/155`) | `78.1%` (`121/155`) | `+14/-16`, `0.856` | `83.9%` (`130/155`), `p=0.210` (`+15/-8`) | `84.5%` (`131/155`), `p=0.169` (`+17/-9`) | CSV lines `2819–2973` (`155` rows) | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `memory_rec_sum` | `155` | `80.0%` (`124/155`) | `79.4%` (`123/155`) | `+11/-12`, `1.000` | `NA` `[emb: 68.4% (106/155)]` | `NA` `[emb: 71.0% (110/155)]` | CSV lines `2974–3128` (`155` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `multiple` | `200` | `93.5%` (`187/200`) | `93.0%` (`186/200`) | `+0/-1`, `1.000` | `NA` `[emb: 92.5% (185/200)]` | `NA` `[emb: 93.5% (187/200)]` | CSV lines `3129–3328` (`200` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `parallel_multiple` | `200` | `87.5%` (`175/200`) | `88.0%` (`176/200`) | `+3/-2`, `1.000` | `NA` `[emb: 87.0% (174/200)]` | `NA` `[emb: 86.0% (172/200)]` | CSV lines `3329–3528` (`200` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `live_multiple` | `1053` | `77.6%` (`817/1053`) | `77.0%` (`811/1053`) | `+12/-18`, `0.362` | `NA` `[emb: 77.6% (817/1053)]` | `NA` `[emb: 77.6% (817/1053)]` | CSV lines `3529–4581` (`1053` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `1.000` | `NA` `[emb: 100.0% (2/2)]` | `NA` `[emb: 100.0% (2/2)]` | CSV lines `4582–4583` (`2` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `75.0%` (`18/24`) | `+1/-0`, `1.000` | `NA` `[emb: 70.8% (17/24)]` | `NA` `[emb: 75.0% (18/24)]` | CSV lines `4584–4607` (`24` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `live_irrelevance` | `372` | `79.6%` (`296/372`) | `79.3%` (`295/372`) | `+8/-9`, `1.000` | `NA` `[emb: 79.3% (295/372)]` | `NA` `[emb: 79.0% (294/372)]` | CSV lines `4608–4979` (`372` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `live_relevance` | `11` | `81.8%` (`9/11`) | `72.7%` (`8/11`) | `+0/-1`, `1.000` | `NA` `[emb: 81.8% (9/11)]` | `NA` `[emb: 81.8% (9/11)]` | CSV lines `4980–4990` (`11` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `multi_turn_base` | `200` | `68.5%` (`137/200`) | `67.0%` (`134/200`) | `+12/-15`, `0.701` | `NA` `[emb: 69.0% (138/200)]` | `NA` `[emb: 66.0% (132/200)]` | CSV lines `4991–5190` (`200` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `multi_turn_miss_func` | `200` | `50.5%` (`101/200`) | `50.0%` (`100/200`) | `+19/-20`, `1.000` | `NA` `[emb: 50.5% (101/200)]` | `NA` `[emb: 50.25% (100/199)]` | CSV lines `5191–5390` (`200` rows; `SX` omits `5369`) | **MATCH** |
| `off` | `both_finished` *(default)* | `multi_turn_miss_param` | `200` | `48.0%` (`96/200`) | `50.5%` (`101/200`) | `+15/-10`, `0.424` | `NA` `[emb: 44.5% (89/200)]` | `NA` `[emb: 49.5% (99/200)]` | CSV lines `5391–5590` (`200` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `multi_turn_long_context` | `200` | `61.0%` (`122/200`) | `57.0%` (`114/200`) | `+9/-17`, `0.169` | `NA` `[emb: 60.5% (121/200)]` | `NA` `[emb: 57.0% (114/200)]` | CSV lines `5591–5790` (`200` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `memory_kv` | `155` | `45.2%` (`70/155`) | `34.8%` (`54/155`) | `+16/-32`, `0.029` | `52.9%` (`82/155`), `p=0.081` (`+26/-14`) | `52.3%` (`81/155`), `p=0.126` (`+27/-16`) | CSV lines `5791–5945` (`155` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `memory_vector` | `155` | `49.7%` (`77/155`) | `58.1%` (`90/155`) | `+28/-15`, `0.066` | `49.7%` (`77/155`), `p=1.000` (`+29/-29`) | `52.9%` (`82/155`), `p=0.542` (`+24/-19`) | CSV lines `5946–6100` (`155` rows) | **MATCH** |
| `off` | `both_finished` *(default)* | `memory_rec_sum` | `125` | `73.6%` (`92/125`) | `74.4%` (`93/125`) | `+14/-13`, `1.000` | `NA` `[emb: 75.2% (94/125)]` | `NA` `[emb: 87.2% (109/125)]` | CSV lines `6131–6255` (`125` U-finished rows) | **MATCH** |
| `off` | `all_ids` *(toggle)* | `memory_rec_sum` | `155` | `59.4%` (`92/155`) | `68.4%` (`106/155`) | `+27/-13`, `0.038` | `NA` `[emb: 67.7% (105/155)]` | `NA` `[emb: 76.8% (119/155)]` | CSV lines `6101–6255` (`155` rows; `30` U skips = `0`) | **MATCH** |
| `off` | `all_ids` *(toggle)* | `other 13 sets` | same as `both_fin` | identical to `off \| both_finished` | identical to `off \| both_finished` | identical to `off \| both_finished` | identical (`0` U/S/X skips) | identical (except embedded `miss_func` `SX = 100/200 = 50.0%`) | CSV lines `3129–6100` (`2,972` rows) | **MATCH** |

### 7.2 `Results` — Token-Save Audit (`Summary` & `Thresholds`, `both_finished`)

All `36` unmasked `(mode, set, editor vs U)` rows (`28` `S vs U` + `4` `X vs U` + `4` `SX vs U` on `memory_kv` and `memory_vector`) are listed below; the remaining `48` UI-masked `NA` embedded `token_vs_control` records (and `144` `token_threshold_tests` records) were also checked in `checked_figures.csv` with `0` mismatches.

| Mode | Set | Pair | `n` | `ΣT_A` / `ΣT_B` | `Save` *(Summary)* | `Tok/case` *(Summary)* | `@ p=0.05` *(Both)* | `p (>0%)` *(Summary)* | `10% \| 15% \| 20%` *(Thresholds)* | Source Rows (`per_case_accuracy_tokens.csv`) | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `on` | `multiple` | `S vs U` | `200` | `147,791` / `153,719` | `+3.9%` | `+30` | `+3.2%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | CSV lines `2–201` (`200` rows) | **MATCH** |
| `on` | `parallel_multiple` | `S vs U` | `200` | `188,073` / `192,493` | `+2.3%` | `+22` | `+0.8%` | `0.002` | `1.000 \| 1.000 \| 1.000` | CSV lines `202–401` (`200` rows) | **MATCH** |
| `on` | `live_multiple` | `S vs U` | `1053` | `1,408,601` / `1,449,148` | `+2.8%` | `+39` | `+2.2%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | CSV lines `402–1454` (`1053` rows) | **MATCH** |
| `on` | `live_parallel` | `S vs U` | `2` | `1,316` / `1,317` | `+0.1%` | `+1` | `-0.9%` | `0.500` | `1.000 \| 1.000 \| 1.000` | CSV lines `1455–1456` (`2` rows) | **MATCH** |
| `on` | `live_parallel_multiple` | `S vs U` | `24` | `30,672` / `31,480` | `+2.6%` | `+34` | `+1.7%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | CSV lines `1457–1480` (`24` rows) | **MATCH** |
| `on` | `live_irrelevance` | `S vs U` | `372` | `533,210` / `543,836` | `+2.0%` | `+29` | `+0.6%` | `0.006` | `1.000 \| 1.000 \| 1.000` | CSV lines `1481–1852` (`372` rows) | **MATCH** |
| `on` | `live_relevance` | `S vs U` | `11` | `16,324` / `16,566` | `+1.5%` | `+22` | `-4.2%` | `0.375` | `0.995 \| 1.000 \| 1.000` | CSV lines `1853–1863` (`11` rows) | **MATCH** |
| `on` | `multi_turn_base` | `S vs U` | `200` | `9,769,566` / `12,608,225` | `+22.5%` | `+14.2k` | `+20.3%` | `<0.0001` | `<0.0001 \| <0.0001 \| 0.029` | CSV lines `1864–2063` (`200` rows) | **MATCH** |
| `on` | `multi_turn_miss_func` | `S vs U` | `200` | `16,227,716` / `20,106,034` | `+19.3%` | `+19.4k` | `+14.3%` | `<0.0001` | `0.002 \| 0.082 \| 0.609` | CSV lines `2064–2263` (`200` rows) | **MATCH** |
| `on` | `multi_turn_miss_param` | `S vs U` | `200` | `12,798,287` / `15,784,407` | `+18.9%` | `+14.9k` | `+16.1%` | `<0.0001` | `<0.0001 \| 0.013 \| 0.732` | CSV lines `2264–2463` (`200` rows) | **MATCH** |
| `on` | `multi_turn_long_context` | `S vs U` | `200` | `28,515,037` / `32,894,288` | `+13.3%` | `+21.9k` | `+7.0%` | `0.0003` | `0.193 \| 0.687 \| 0.967` | CSV lines `2464–2663` (`200` rows) | **MATCH** |
| `on` | `memory_kv` | `S vs U` | `155` | `1,592,555` / `1,823,324` | `+12.7%` | `+1.5k` | `+3.5%` | `0.012` | `0.306 \| 0.675 \| 0.931` | CSV lines `2664–2818` (`155` rows) | **MATCH** |
| `on` | `memory_kv` | `X vs U` | `155` | `1,872,407` / `1,823,324` | `-2.7%` | `-317` | `-15.5%` | `0.650` | `0.972 \| 0.997 \| 1.000` | CSV lines `2664–2818` (`155` rows) | **MATCH** |
| `on` | `memory_kv` | `SX vs U` | `155` | `1,707,301` / `1,823,324` | `+6.4%` | `+749` | `-2.0%` | `0.106` | `0.769 \| 0.969 \| 0.999` | CSV lines `2664–2818` (`155` rows) | **MATCH** |
| `on` | `memory_vector` | `S vs U` | `155` | `1,229,291` / `2,054,075` | `+40.2%` | `+5.3k` | `+1.8%` | `0.055` | `0.138 \| 0.212 \| 0.287` | CSV lines `2819–2973` (`155` rows) | **MATCH** |
| `on` | `memory_vector` | `X vs U` | `155` | `1,430,741` / `2,054,075` | `+30.3%` | `+4.0k` | `-15.1%` | `0.273` | `0.316 \| 0.356 \| 0.397` | CSV lines `2819–2973` (`155` rows) | **MATCH** |
| `on` | `memory_vector` | `SX vs U` | `155` | `1,592,128` / `2,054,075` | `+22.5%` | `+3.0k` | `-25.9%` | `0.384` | `0.368 \| 0.423 \| 0.494` | CSV lines `2819–2973` (`155` rows) | **MATCH** |
| `on` | `memory_rec_sum` | `S vs U` | `155` | `984,005` / `1,029,303` | `+4.4%` | `+292` | `-12.3%` | `0.334` | `0.747 \| 0.894 \| 0.971` | CSV lines `2974–3128` (`155` rows) | **MATCH** |
| `off` | `multiple` | `S vs U` | `200` | `138,644` / `144,451` | `+4.0%` | `+29` | `+3.8%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | CSV lines `3129–3328` (`200` rows) | **MATCH** |
| `off` | `parallel_multiple` | `S vs U` | `200` | `169,737` / `174,835` | `+2.9%` | `+25` | `+2.7%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | CSV lines `3329–3528` (`200` rows) | **MATCH** |
| `off` | `live_multiple` | `S vs U` | `1053` | `1,318,528` / `1,359,035` | `+3.0%` | `+38` | `+2.9%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | CSV lines `3529–4581` (`1053` rows) | **MATCH** |
| `off` | `live_parallel` | `S vs U` | `2` | `1,219` / `1,241` | `+1.8%` | `+11` | `+1.6%` | `0.250` | `1.000 \| 1.000 \| 1.000` | CSV lines `4582–4583` (`2` rows) | **MATCH** |
| `off` | `live_parallel_multiple` | `S vs U` | `24` | `28,744` / `29,645` | `+3.0%` | `+38` | `+2.6%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | CSV lines `4584–4607` (`24` rows) | **MATCH** |
| `off` | `live_irrelevance` | `S vs U` | `372` | `467,121` / `483,915` | `+3.5%` | `+45` | `+3.2%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | CSV lines `4608–4979` (`372` rows) | **MATCH** |
| `off` | `live_relevance` | `S vs U` | `11` | `13,843` / `14,276` | `+3.0%` | `+39` | `+2.3%` | `0.0005` | `1.000 \| 1.000 \| 1.000` | CSV lines `4980–4990` (`11` rows) | **MATCH** |
| `off` | `multi_turn_base` | `S vs U` | `200` | `7,416,482` / `9,660,219` | `+23.2%` | `+11.2k` | `+21.9%` | `<0.0001` | `<0.0001 \| <0.0001 \| 0.0002` | CSV lines `4991–5190` (`200` rows) | **MATCH** |
| `off` | `multi_turn_miss_func` | `S vs U` | `200` | `9,921,222` / `12,683,043` | `+21.8%` | `+13.8k` | `+19.3%` | `<0.0001` | `<0.0001 \| <0.0001 \| 0.125` | CSV lines `5191–5390` (`200` rows) | **MATCH** |
| `off` | `multi_turn_miss_param` | `S vs U` | `200` | `9,047,464` / `11,573,123` | `+21.8%` | `+12.6k` | `+20.2%` | `<0.0001` | `<0.0001 \| <0.0001 \| 0.032` | CSV lines `5391–5590` (`200` rows) | **MATCH** |
| `off` | `multi_turn_long_context` | `S vs U` | `200` | `19,184,022` / `21,180,286` | `+9.4%` | `+10.0k` | `+5.7%` | `<0.0001` | `0.589 \| 0.996 \| 1.000` | CSV lines `5591–5790` (`200` rows) | **MATCH** |
| `off` | `memory_kv` | `S vs U` | `155` | `735,103` / `878,243` | `+16.3%` | `+923` | `+6.7%` | `0.002` | `0.136 \| 0.401 \| 0.752` | CSV lines `5791–5945` (`155` rows) | **MATCH** |
| `off` | `memory_kv` | `X vs U` | `155` | `1,251,274` / `878,243` | `-42.5%` | `-2.4k` | `-58.5%` | `1.000` | `1.000 \| 1.000 \| 1.000` | CSV lines `5791–5945` (`155` rows) | **MATCH** |
| `off` | `memory_kv` | `SX vs U` | `155` | `944,667` / `878,243` | `-7.6%` | `-429` | `-17.3%` | `0.925` | `1.000 \| 1.000 \| 1.000` | CSV lines `5791–5945` (`155` rows) | **MATCH** |
| `off` | `memory_vector` | `S vs U` | `155` | `531,321` / `639,719` | `+16.9%` | `+699` | `+10.7%` | `<0.0001` | `0.033 \| 0.307 \| 0.810` | CSV lines `5946–6100` (`155` rows) | **MATCH** |
| `off` | `memory_vector` | `X vs U` | `155` | `715,073` / `639,719` | `-11.8%` | `-486` | `-22.0%` | `0.982` | `1.000 \| 1.000 \| 1.000` | CSV lines `5946–6100` (`155` rows) | **MATCH** |
| `off` | `memory_vector` | `SX vs U` | `155` | `513,401` / `639,719` | `+19.7%` | `+815` | `+13.7%` | `<0.0001` | `0.006 \| 0.100 \| 0.528` | CSV lines `5946–6100` (`155` rows) | **MATCH** |
| `off` | `memory_rec_sum` | `S vs U` | `125` | `651,320` / `609,433` | `-6.9%` | `-335` | `-13.3%` | `0.967` | `1.000 \| 1.000 \| 1.000` | CSV lines `6131–6255` (`125` U-finished rows) | **MATCH** |

### 7.3 `Independence` (`S × X = SX`) Audit (`memory_kv` & `memory_vector` Only)

Verified that only `memory_kv` and `memory_vector` appear in `Independence`. All 4 arms (`U, S, X, SX`) finished `155 / 155` cases (`0` skips) in both modes, so `all_ids` and `both_finished` produce identical values. Note `on | memory_vector` token independence $p = 498 / 10001 = 0.04979502 < 0.05$, properly displayed at expanded precision `0.0498` (green `.sig`) to remain consistent with `reject` at $\alpha = 0.05$.

| Mode | Set | `n` | `SX save` | `Predicted save` | Token `p` (`at 0.05`) | `SX acc` | `Predicted acc` | Acc `p` (`at 0.05`) | Source Rows (`per_case_accuracy_tokens.csv`) | Status |
|---|---|---:|---:|---:|---|---:|---:|---|---|---|
| `on` | `memory_kv` | `155` | `+6.4%` | `+10.3%` | `0.637` (`retain`) | `78.1%` | `76.0%` | `0.693` (`retain`) | CSV lines `2664–2818` (`155` rows) | **MATCH** |
| `on` | `memory_vector` | `155` | `+22.5%` | `+58.3%` | `0.0498` (`reject`) | `84.5%` | `82.5%` | `0.645` (`retain`) | CSV lines `2819–2973` (`155` rows) | **MATCH** |
| `off` | `memory_kv` | `155` | `-7.6%` | `-19.3%` | `0.201` (`retain`) | `52.3%` | `40.8%` | `0.059` (`retain`) | CSV lines `5791–5945` (`155` rows) | **MATCH** |
| `off` | `memory_vector` | `155` | `+19.7%` | `+7.2%` | `0.045` (`reject`) | `52.9%` | `58.1%` | `0.469` (`retain`) | CSV lines `5946–6100` (`155` rows) | **MATCH** |

### 7.4 `S vs X` Special-Analysis Audit (`memory_kv` & `memory_vector` Only)

Verified `arm_A = S`, `arm_B = X` (`1 − ΣT_S / ΣT_X`, positive = `S` used fewer tokens than `X`), `155 / 155` finished on both arms in `thinking-on` and `thinking-off`:

| Mode | Set | `n` | `S` Acc (`c/n`) | `X` Acc (`c/n`) | McNemar `p` (`+b/-c`) | `Save` *(Summary)* | `Tok/case` *(Summary)* | `@ p=0.05` *(Both)* | `p (>0%)` *(Summary)* | `10% \| 15% \| 20%` *(Thresholds)* | Source Rows | Status |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---|
| `on` | `memory_kv` | `155` | `74.2%` (`115/155`) | `79.4%` (`123/155`) | `0.229` (`+13/-21`) | `+14.9%` | `+1.8k` | `+5.8%` | `0.007` | `0.194 \| 0.505 \| 0.834` | CSV lines `2664–2818` | **MATCH** |
| `on` | `memory_vector` | `155` | `78.1%` (`121/155`) | `83.9%` (`130/155`) | `0.163` (`+12/-21`) | `+14.1%` | `+1.3k` | `-3.4%` | `0.098` | `0.338 \| 0.545 \| 0.740` | CSV lines `2819–2973` | **MATCH** |
| `off` | `memory_kv` | `155` | `34.8%` (`54/155`) | `52.9%` (`82/155`) | `0.0005` (`+17/-45`) | `+41.3%` | `+3.3k` | `+33.6%` | `<0.0001` | `<0.0001 \| <0.0001 \| <0.0001` | CSV lines `5791–5945` | **MATCH** |
| `off` | `memory_vector` | `155` | `58.1%` (`90/155`) | `49.7%` (`77/155`) | `0.105` (`+34/-21`) | `+25.7%` | `+1.2k` | `+19.2%` | `<0.0001` | `0.0002 \| 0.004 \| 0.076` | CSV lines `5946–6100` | **MATCH** |

---

## 8. Mismatch Ledger (Check 5)

**Zero (`0`) mismatches found.** Every displayed cell, inline denominator badge, `.sig` / `.na` state, p-value same-ground tooltip, prose numerical claim, and embedded `#packet` field across all `11,585` canonical entries in `checked_figures.csv` and all `19,416` rendered DOM cells matched independent recomputation from `per_case_accuracy_tokens.csv`.

---

## 9. Deliverables in This Audit Folder

All new audit files reside exclusively under `studies/consolidated-2026-12-11/dashboards/recreated/carbon-audit-2026-12-11/`:

1. `CARBON_AUDIT.md` — this independent audit report (`official_settlement = false`).
2. `independent_audit.py` — standalone raw-CSV recomputation and headless-Chrome DOM extraction/verification script (does not import or invoke `build_recreated_dashboard.py`, `verify_dashboards.py`, or `generate_audit_report.py`).
3. `checked_figures.csv` — `11,585`-row machine-readable table of every checked embedded, displayed UI, and prose figure (`displayed`, `recomputed`, raw floats, CSV line spans, paired `n`, same-ground verification flag, DOM state count, and `MATCH`/`MISMATCH` status).
