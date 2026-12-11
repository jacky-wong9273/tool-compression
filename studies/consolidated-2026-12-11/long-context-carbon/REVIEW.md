# Carbon High Review & Presentation Proposal: Token-Save p-Values on Long-Context Sets

> **2026-12-12 Succeeded-Run Recovery Update (`official_settlement = false`):** The companion tables in `tables/*.csv` have been regenerated from the recovered succeeded-run per-case CSV (`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`, SHA-256 `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`, `0` unfinished slots, failed/interrupted procedure sessions excluded, length-prefixed SHA-256 PRNG). On `thinking-off | multi_turn_long_context | S vs U` (`n = 200`), succeeded-run figures are **`Save = +9.6%` (`+9.56%`), `Tok/case = +10.1k` (`+2,025,402` tokens), `@ p=0.05 = +6.0%`, `p (>0%) < 0.0001`**, and `Pre-payload (bills × Step-0 prompt)` thresholds clear `10% / 15% / 20%` at `<0.0001` (`@ p=0.05 = +26.2%`). Pre-retry mixed-token tables (`6ec92559…`) quoted in the historical 11 Dec prose below are archived on reference-only branch `agy/reference-mixed-token-intermediaries-2026-12-12`.

> **Study Status & Scope Notice (`official_settlement = false`):** This document is a **review and presentation proposal only**. `official_settlement` remains `false` across all supporting tables. The tool-compression study is **unofficial, not settled, and not READY**. No files outside [`/workspace/tc-long-context-carbon/`](file:///workspace/tc-long-context-carbon/) were modified, and no git commit, merge, or push was performed.

- **Baseline previous-style dashboard (preferred layout):** [`/workspace/tc-dashboard-fix/src/dashboard.html`](file:///workspace/tc-dashboard-fix/src/dashboard.html) (`SHA-256: aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29`)
- **Raw per-case data audited (`6,254` rows × `42` columns):** [`/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv`](file:///workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv) (`SHA-256: 6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54`)
- **Prior special analysis audited (not copied):** [`/workspace/tc-special-analysis/FINDINGS.md`](file:///workspace/tc-special-analysis/FINDINGS.md), [`long_context_and_pvalue_diagnostics.csv`](file:///workspace/tc-special-analysis/data/long_context_and_pvalue_diagnostics.csv), [`long_context_vs_base_paired.csv`](file:///workspace/tc-special-analysis/data/long_context_vs_base_paired.csv)
- **Supporting tables generated in this review (`official_settlement = False`):**
  1. [`tables/multi_turn_long_context_vs_base_audit.csv`](file:///workspace/tc-long-context-carbon/tables/multi_turn_long_context_vs_base_audit.csv) — full decomposition of all four `multi_turn_*` sets in `thinking-on` and `thinking-off`
  2. [`tables/paired_scenario_dilution_diagnostics.csv`](file:///workspace/tc-long-context-carbon/tables/paired_scenario_dilution_diagnostics.csv) — scenario-paired (`0..199`) `multi_turn_long_context` vs. `multi_turn_base` dilution and variance strata
  3. [`tables/all_sets_candidate_presentations.csv`](file:///workspace/tc-long-context-carbon/tables/all_sets_candidate_presentations.csv) — exact rendered numbers across all `40` unmasked token-save rows (`Results` and `S vs X`) under current and candidate presentations

---

## Executive Summary

Jacky's observation is **confirmed by independent recomputation from the raw data**, with two important structural refinements that directly shape how the previous-style dashboard should present token savings:

1. **What makes the current `multi_turn_long_context` row misleading:**
   In [`/workspace/tc-dashboard-fix/src/dashboard.html`](file:///workspace/tc-dashboard-fix/src/dashboard.html), the `Token-save · S vs U` block (`10% | 15% | 20% | @ p=0.05`) tests **only** whether the cohort total-token ratio saving $1 - \sum T_S / \sum T_U$ exceeds fixed cutoffs of **10%, 15%, and 20%**, while **omitting the point saving `%`, any test of $>0\%$ saving, and any absolute token scale**. On `multi_turn_long_context`, `S` compresses initial Turn-0 Step-0 tool schemas by the **exact same `217,274` tokens (`27.74%` `on`, `27.91%` `off`)** across all 200 scenarios as `multi_turn_base`, and saves **`4.38M` total tokens (`+21.9k`/case, $p_{\text{perm}}(>0\%) = 0.0003$) in `thinking-on`** and **`2.00M` total tokens (`+10.0k`/case, $p_{\text{perm}}(>0\%) = 0.0001$, `175/200` cases) in `thinking-off`**. Yet every `10% / 15% / 20%` p-value renders unhighlighted (`0.193 | 0.687 | 0.967` in `on`; `0.589 | 0.996 | 1.000` in `off`) for **two** distinct reasons:
   - **Denominator dilution (mean compression toward 0%):** Large synthetic tool-execution return payloads injected at `step >= 1` inflate $\sum T_U$ by **`2.61×` (`on`)** and **`2.19×` (`off`)** relative to `multi_turn_base` (`~54.5%–62.5%` excess prompt share; `~73%–78%` total non-tool prompt share), mechanically diluting pure tool-schema compression from **`20.97% → 7.97%` (`on`)** and **`23.77% → 10.83%` (`off`)** of $T_U$. Switching from `total_tokens` to `prompt_tokens` does **not** fix this because `prompt_tokens` already accounts for **`98.24%` (`on`)** and **`98.67%` (`off`)** of `total_tokens_U`.
   - **Payload-amplified trajectory variance & size-weighted leverage (2.8× wider bootstrap CI):** Beyond `FINDINGS.md`'s static dilution account, individual tool returns of `20k–80k` tokens entering `messages` on slightly different steps (even when `bills_U == bills_S`) inflate per-case token-difference SD by **`6.74×` (`on`)** and **`4.25×` (`off`)**, widening the bootstrap SD of `%` saving by **`2.84×` (`1.30 pp → 3.70 pp` in `on`)** and **`2.78×` (`0.79 pp → 2.21 pp` in `off`)**. That widened CI pushes `@ p=0.05` down to **`+7.0%` (`on`)** (making `p(>10%) = 0.193` fail despite a `+13.31%` point estimate) and drags the size-weighted `thinking-off` cohort ratio down to **`+9.43%`** (`@ p=0.05 = +5.7%`) even though the **median per-case saving is `+15.09%`**.
2. **Separability with current columns:**
   Exact context separation is **not possible** from [`per_case_accuracy_tokens.csv`](file:///workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv) (which stores only case-summed `prompt_tokens_*`, `output_tokens_*`, `total_tokens_*`, and `bills_*`), nor from upstream `bills.jsonl` (which gives `(turn=0, step=0)` pre-payload calibration deltas $\Delta D_0 = D_U - D_S$, but still receives only one aggregate `prompt_tokens` integer per API call from the provider). Exact context-stripped denominators require per-component provider-tokenized counts (`tool_schema_tokens_*`, `tool_return_payload_tokens_*`, `system_and_memory_tokens_*`, `user_query_tokens_*`, `assistant_history_tokens_*`).
3. **Recommended presentation (fitting `/workspace/tc-dashboard-fix/src/dashboard.html` with zero layout churn):**
   Keep the left-rail 5-view shell, table geometry, `4`-column `Token-save` width, and all prior audit fixes completely intact. Replace the default 4 subcolumns (`10% | 15% | 20% | @ p=0.05`) with the 4-column **Scale-Aware Cohort Summary** — **`Save | Tok/case | @ p=0.05 | p (>0%)`** (cohort point saving `%`, mean tokens saved per paired case, one-sided 95% lower bootstrap bound, and locked sign-flip permutation $p$ for $H_1: \text{Save} > 0\%$, with `U tok/case`, `U tok/step`, and `median case %` in hover tooltips) — and add a compact **`Token view: Summary | Thresholds`** segmented toggle in `.filters` so the legacy `10% | 15% | 20% | @ p=0.05` block remains one click away. Every primary number required for this default view is **already embedded** inside `dashboard.html`'s JSON `#packet` (`DS.token_vs_control` and `DS.s_vs_x_tokens`).

---

## 1. What the Current Dashboard Token-Save Columns Actually Test & Their Denominator

Inspection of [`stat_tests.py`](file:///workspace/tc-dashboard-fix/src/scripts/stat_tests.py#L85-L140), [`generate_revision_data.py`](file:///workspace/tc-dashboard-fix/src/scripts/generate_revision_data.py#L212-L255), and [`build_dashboard.py`](file:///workspace/tc-dashboard-fix/src/scripts/build_dashboard.py#L400-L421) establishes the exact statistical specification rendered in [`/workspace/tc-dashboard-fix/src/dashboard.html`](file:///workspace/tc-dashboard-fix/src/dashboard.html):

### 1.1 Pairing Filter, Estimand, and Implicit Case Weighting

- **Strict `both_finished` pairing:** For any directed pair `A vs B` (`A ∈ {S, X, SX}`, `B = U` in `Results`; `A = S, B = X` in `S vs X`), `token_test()` filters strictly to scoring cases where both arms finished (`finished_A == 1 & finished_B == 1`, denoted $\mathcal{C}_{AB}$, size $n$). Unlike accuracy columns, token-save columns **never** switch to `all_ids` when the toolbar `Accuracy pairing` toggle changes (`finished = 0` cases have blank token cells in `per_case_accuracy_tokens.csv`). Prerequisite runs (`*_prereq_*`) are excluded.
- **Cohort ratio-of-sums estimand:**
  $$\widehat{\text{Save}}_{A \text{ vs } B} = 1 - \frac{\sum_{i \in \mathcal{C}_{AB}} T_{A,i}}{\sum_{i \in \mathcal{C}_{AB}} T_{B,i}} = \frac{\sum_{i \in \mathcal{C}_{AB}} (T_{B,i} - T_{A,i})}{\sum_{i \in \mathcal{C}_{AB}} T_{B,i}} = \sum_{i \in \mathcal{C}_{AB}} w_i \, s_i,$$
  where $T_{\text{arm},i} = \texttt{total\_tokens}_{\text{arm},i}$, $s_i = 1 - T_{A,i}/T_{B,i}$ is case $i$'s percentage saving, and $w_i = T_{B,i} / \sum_{j \in \mathcal{C}_{AB}} T_{B,j}$ is case $i$'s share of control tokens.
- **Consequence of token-size weighting ($w_i$):** Because $\widehat{\text{Save}}$ is a ratio of cohort sums rather than an equal-weighted mean or median of $s_i$, multi-hundred-thousand-token cases carry massive leverage. In `on | multi_turn_long_context`, the single largest case (`multi_turn_long_context_109`, $T_U = 1{,}789{,}139$) carries **`5.44%`** of the entire 200-case denominator (`10.9×` an average case; `40×` a typical short case), compared to a maximum case share of **`1.43%`** in `multi_turn_base` (and **`31.40%`** for a single `645k`-token outlier in `on | memory_vector`).

### 1.2 Exact Composition of the Denominator ($\sum_{i} T_{U,i}$)

In [`build_case_table.py`](file:///workspace/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py#L110-L134), `total_tokens_U = prompt_tokens_U + output_tokens_U` sums every billed request in `bills.jsonl` for scoring case $i$ (with `reasoning_tokens` already included inside `output_tokens` in `thinking-on`). Across a case with $B_{U,i} = \texttt{bills\_U}_i$ billed LLM API steps (`step = 0, 1, ...` within each user `turn = 0, 1, ...`), the denominator $\sum_i T_{U,i}$ aggregates **six distinct token components**, only the first of which is directly targeted by tool compression `S`:

$$\sum_{i=1}^n T_{U,i} = \sum_{i=1}^n \sum_{k=1}^{B_{U,i}} \Big( \underbrace{D_{U,i,k}}_{\substack{\text{(1) Tool-schema}\\\text{definitions}}} + \underbrace{M_{U,i,k}}_{\substack{\text{(2) System prompt}\\\text{+ injected memory}}} + \underbrace{Q_{U,i,k}}_{\substack{\text{(3) User turn}\\\text{queries}}} + \underbrace{R_{U,i,k}}_{\substack{\text{(4) Cumulative tool-}\\\text{return payloads}}} + \underbrace{H_{U,i,k}}_{\substack{\text{(5) Prior assistant}\\\text{call/thought history}}} \Big) + \sum_{i=1}^n \underbrace{O_{U,i}}_{\substack{\text{(6) Output +}\\\text{reasoning tokens}}}.$$

Because the Chat Completions API is stateless across steps, any large tool-execution response appended to `messages` at step $k_0$ enters $R_{U,i,k}$ for **every subsequent step** $k > k_0$, compounding quadratically in cumulative `prompt_tokens`.

### 1.3 What `10%`, `15%`, `20%`, and `@ p=0.05` Compute

For each `(thinking_mode, scope, arm_A, arm_B)` cell, `token_test()` draws $B = 10{,}000$ paired case-level bootstrap samples (sampling $n$ case indices $I_b = (i_{b,1}, \dots, i_{b,n})$ uniformly with replacement using deterministic RNG key `rng_for("boot", f"{mode}|{scope}|{A}|{B}")` anchored at `SEED = 20261204`) and evaluates $\widehat{\text{Save}}^{(b)} = 1 - \sum_{j=1}^n T_{A, i_{b,j}} / \sum_{j=1}^n T_{B, i_{b,j}}$:

| Dashboard Subcolumn | Formula in `stat_tests.py` | Statistical Hypothesis / Quantity | Highlighting & Display Behavior |
|---|---|---|---|
| **`10%`** | $\frac{1 + \#\{b : \widehat{\text{Save}}^{(b)} \le 0.10\}}{10{,}001}$ | One-sided percentile-bootstrap p-value for $H_0: \text{Save} \le 10\%$ vs. $H_1: \text{Save} > 10\%$ | Green `.sig` iff $p < 0.05$; floor `<0.0001` (`1/10001`) |
| **`15%`** | $\frac{1 + \#\{b : \widehat{\text{Save}}^{(b)} \le 0.15\}}{10{,}001}$ | One-sided percentile-bootstrap p-value for $H_0: \text{Save} \le 15\%$ vs. $H_1: \text{Save} > 15\%$ | Green `.sig` iff $p < 0.05$; floor `<0.0001` |
| **`20%`** | $\frac{1 + \#\{b : \widehat{\text{Save}}^{(b)} \le 0.20\}}{10{,}001}$ | One-sided percentile-bootstrap p-value for $H_0: \text{Save} \le 20\%$ vs. $H_1: \text{Save} > 20\%$ | Green `.sig` iff $p < 0.05$; floor `<0.0001` |
| **`@ p=0.05`** | $100 \times \text{Quantile}_{0.05}\big(\{\widehat{\text{Save}}^{(b)}\}_{b=1}^{10{,}000}\big)$ | One-sided 95% lower confidence bound on cohort `%` saving (largest cutoff $\tau$ rejected at $\alpha = 0.05$) | Signed percentage (`+7.0%`, `-12.3%`), never green-highlighted |

**Two structural blind spots in the current 4-column block:**
1. **Redundancy without the point estimate or zero-threshold test:** Up to the $+1/(B+1)$ discrete grid adjustment, `p(>τ) < 0.05` holds **if and only if `@ p=0.05 > τ`**. Thus `10%`, `15%`, and `20%` are three binarized slices of `@ p=0.05`, while the actual cohort saving $\widehat{\text{Save}}$ (`savings_point_pct`) and the locked sign-flip permutation test of whether the editor saves tokens at all ($H_1: \text{Save} > 0\%$, `p_perm_one_sided_saving_gt_0`) — **both already embedded inside `dashboard.html`'s `#packet` (`DS.token_vs_control`, loaded into `IX.tok` at [`build_dashboard.py:198`](file:///workspace/tc-dashboard-fix/src/scripts/build_dashboard.py#L198-L201)) — are never rendered!**
2. **False visual impression of null effect whenever achievable `%` saving is `< 10%`:** Every single-turn set (`multiple`, `live_multiple`, etc.) displays `1.000 | 1.000 | 1.000` (all white), even on `off | multiple` where **`200 / 200` (`100%`) of cases save tokens** ($p_{\text{perm}}(>0\%) = 0.0001$, `@ p=0.05 = +3.8%`), because compact single-turn schemas cap total-token reduction around `3%–4%`. `multi_turn_long_context` hits the exact same cliff from the opposite direction: massive tool-return context payloads inflate the denominator.

---

## 2. Long-Context Dilution Audit & Exact Missing Token Breakdowns

### 2.1 Audit of Prior Special Analysis (`FINDINGS.md`) Against Raw Data

All `28` category-mode rows in [`long_context_and_pvalue_diagnostics.csv`](file:///workspace/tc-special-analysis/data/long_context_and_pvalue_diagnostics.csv) and [`long_context_vs_base_paired.csv`](file:///workspace/tc-special-analysis/data/long_context_vs_base_paired.csv) were independently recomputed from [`per_case_accuracy_tokens.csv`](file:///workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv) and cross-checked read-only against upstream `bills.jsonl`, `attempts.jsonl`, and BFCL v4 scenario definitions ([`tables/multi_turn_long_context_vs_base_audit.csv`](file:///workspace/tc-long-context-carbon/tables/multi_turn_long_context_vs_base_audit.csv)):

- **Verified exact (`0` CSV mismatches):** Every cohort token sum, point saving `%`, `@ p=0.05` lower bound, `10%/15%/20%` bootstrap p-value, sign-flip permutation p-value, median/IQR per-case saving, and sign-test count in `long_context_and_pvalue_diagnostics.csv` matches `per_case_accuracy_tokens.csv` identically.
- **Verified Turn-0 Step-0 tool-compression invariance:** Upstream `attempts.jsonl` confirms `tools_sha256` never changes across turns or steps in either `multi_turn_base` (`0/400` arm-cases) or `multi_turn_long_context` (`0/400` arm-cases). Across all `200` paired scenarios (`idx = 0..199`), the initial pre-payload prompt reduction $\Delta D_{0,i} = P_{U,i}(0,0) - P_{S,i}(0,0)$ is **100% identical scenario-by-scenario between `multi_turn_base` and `multi_turn_long_context`, and identical between `thinking-on` and `thinking-off`**: sum = **`217,274` tool tokens saved** (`mean = 1,086.37` tok/step, `min = 618`, `median = 1,012`, `max = 1,568`), or **`+27.74%` (`on`) / `+27.91%` (`off`)** of Turn-0 Step-0 `U` prompt tokens. As `FINDINGS.md` correctly noted, BFCL v4 `multi_turn_long_context` injects its large context inside **tool-execution return payloads at `step >= 1`**, not in the initial Turn-0 Step-0 user prompt (`783,214` vs. `783,204` tokens in `on`, a 10-token difference across 200 cases).
- **Three refinements / findings uncovered beyond `FINDINGS.md`:**
  1. **Output tokens are not the culprit (`prompt_tokens` alone fails identically):** One might suspect `total_tokens` dilutes input compression with reasoning/output tokens. Direct recomputation on `prompt_tokens` shows `prompt_tokens_U` is already **`98.24%` (`on`)** and **`98.67%` (`off`)** of `total_tokens_U` on `multi_turn_long_context`. Re-running the bootstrap on `prompt_tokens` barely moves saving (`+13.31% → +13.60%` `on`, `+9.43% → +9.52%` `off`) and still fails every threshold (`p_prompt(>10%) = 0.181` `on`, `0.575` `off`; `p_prompt(>15%) = 0.651` `on`, `0.995` `off`). The dilution sits entirely inside `prompt_tokens`.
  2. **Threshold failure is driven by BOTH denominator dilution AND `2.8×` bootstrap variance inflation from multi-step payload divergence:** `FINDINGS.md` highlighted `on | multi_turn_long_context`'s `4.38M` raw token saving (`1,845.8` prompt tok/step) without decomposing why per-step savings exceeded the deterministic `1,086.4`-token tool delta in `on` (`+4.38M`) while falling slightly below it in `off` (`+2.00M`, where cohort saving `+9.43%` sits `5.67 pp` *below* the median per-case saving `+15.09%`). Step-by-step traces show why:
     - **Pure deterministic tool-schema compression** ($\sum_i B_{U,i} \Delta D_{0,i}$) is virtually identical between `multi_turn_base` and `multi_turn_long_context`: **`2.64M` vs. `2.62M` tokens in `on`** and **`2.30M` vs. `2.29M` tokens in `off`**. Dividing that invariant `~2.62M` / `~2.29M` tool saving by `32.89M` / `21.18M` total tokens dilutes pure schema compression from **`20.97% → 7.97%` (`on`)** and **`23.77% → 10.83%` (`off` — matching the `n = 102/200` payload-matched trajectory subset's `10.82%` to within `0.01 pp`)**.
     - **Heavy-tailed payload noise ($\pm 150\text{k}–700\text{k}$ tok/case):** Because individual tool returns in `multi_turn_long_context` carry `20,000–80,000` tokens, a 1-call divergence in *which* tool is called or *at which step* a huge dump enters `messages` shifts cumulative case tokens by hundreds of thousands of tokens even when `bills_U == bills_S` (e.g., `on | case_121`: `12 vs 12` bills, `U` pulled an `80.5k` dump at `(0,2)` that `S` avoided, yielding **`+707,200` tokens** = `82×` the case's `8,628`-token tool compression; `on | case_125`: `16 vs 16` bills, **`-274,190` tokens**; `off | case_122`: `9 vs 9` bills, **`-154,495` tokens**). Consequently, per-case `T_U - T_S` SD jumps **`6.74×` in `on`** (`14.7k → 99.1k`) and **`4.25×` in `off`** (`7.7k → 32.6k`), expanding the bootstrap SD of `%` saving by **`2.84×` (`1.30 pp → 3.70 pp` in `on`)** and **`2.78×` (`0.79 pp → 2.21 pp` in `off`)**. That variance expansion widens the gap between `Save` (`+13.31%`) and `@ p=0.05` (`+7.01%`) to `6.30 pp` in `thinking-on`, causing `p(>10%) = 0.193` to fail even though the point estimate (`+13.31%`) and median (`+13.69%`) both exceed `10%`.
  3. **Minor retry accounting note on `long_context_vs_base_paired.csv`:** On `off | multi_turn_long_context_69`, `S` experienced a timeout retry re-billing all 5 steps `(0,0)..(0,4)` of Turn 0 (`16` bills for `11` unique steps, including two `(0,0)` bills of `3,218` tokens). `extract_special_analysis.py` took unique `(0,0)` prompt tokens (`561,140`, vs. `564,358` summed `(0,0)` bills) and subtracted `561,140` from retry-inclusive `prompt_tokens_S`, placing that `3,218`-token `(0,0)` retry inside `later_steps_prompt_S` (`8.810%` vs. `8.826%` — negligible numerically, recorded in [`tables/multi_turn_long_context_vs_base_audit.csv`](file:///workspace/tc-long-context-carbon/tables/multi_turn_long_context_vs_base_audit.csv)).

### 2.2 Side-by-Side Quantitative Verification: `multi_turn_base` vs. `multi_turn_long_context`

| Diagnostic Quantity (`S vs U`, `n = 200` paired cases each) | `on`: `multi_turn_base` | `on`: `multi_turn_long_context` | `off`: `multi_turn_base` | `off`: `multi_turn_long_context` | Source Tier |
|---|---:|---:|---:|---:|---|
| **Sum `total_tokens_U` / `total_tokens_S`** | `12.61M` / `9.77M` | **`32.89M` / `28.52M` (`2.61×`)** | `9.66M` / `7.42M` | **`21.18M` / `19.18M` (`2.19×`)** | Tier 1 (CSV) |
| **Mean `total_tokens_U` per case** | `63,041` | **`164,471` (`2.61×`)** | `48,301` | **`105,901` (`2.19×`)** | Tier 1 (CSV) |
| **Mean `prompt_tokens_U` per billed step (`ΣP_U / ΣB_U`)** | `5,083.6` | **`13,572.3` (`2.67×`)** | `4,564.5` | **`10,023.4` (`2.20×`)** | Tier 1 (CSV) |
| **Estimated excess long-context share of `U` prompt/step** | `0.0%` *(reference)* | **`62.54%`** (`62.15%` raw sum) | `0.0%` *(reference)* | **`54.46%`** (`54.66%` raw sum) | Tier 1 (CSV proxy) |
| **Prompt share of `total_tokens_U`** | `97.01%` | **`98.24%`** | `98.09%` | **`98.67%`** | Tier 1 (CSV) |
| **Absolute total tokens saved (`ΣT_U − ΣT_S`)** | `+2,838,659` | **`+4,379,251` (`1.54×`)** | `+2,243,737` | **`+1,996,264` (`0.89×`)** | Tier 1 (CSV) |
| **Mean tokens saved per case (`(ΣT_U − ΣT_S) / n`)** | **`+14,193` (`+14.2k`)** | **`+21,896` (`+21.9k`)** | **`+11,219` (`+11.2k`)** | **`+9,981` (`+10.0k`)** | Tier 1 (CSV) |
| **Prompt rate diff per step (`ΣP_U/ΣB_U − ΣP_S/ΣB_S`)** | `+1,130.0` tok/step | **`+1,953.1` tok/step** | `+1,097.7` tok/step | **`+1,044.8` tok/step** | Tier 1 (CSV) |
| **Oaxaca–Blinder rate / step / output effects (tokens)** | `+2.66M / +0.17M / +5k` | `+4.28M / +0.12M / -16k` | `+2.28M / -29k / -4k` | `+2.05M / -64k / +6k` | Tier 1 (CSV) |
| **Turn-0 Step-0 unique prompt `U` / `S`** | `783,204` / `565,930` | `783,214` / `565,940` | `778,404` / `561,130` | `778,414` / `561,140` | Tier 2 (`bills.jsonl`) |
| **Turn-0 Step-0 tool tokens saved (`%`)** | **`+217,274` (`+27.74%`)** | **`+217,274` (`+27.74%`)** | **`+217,274` (`+27.91%`)** | **`+217,274` (`+27.91%`)** | Tier 2 (`bills.jsonl`) |
| **Pure tool-schema saving (`Σ bills_U × ΔD_0`) & `%` of `T_U`** | `2.64M` (**`20.97%`**) | `2.62M` (**`7.97%`**) | `2.30M` (**`23.77%`**) | `2.29M` (**`10.83%`**) | Tier 2 (`bills.jsonl`) |
| **Cohort ratio saving (`1 − ΣT_S / ΣT_U`)** | **`+22.51%`** | **`+13.31%`** | **`+23.23%`** | **`+9.43%`** | Tier 1 (CSV) |
| **Bootstrap SD of `%` saving / Per-case `ΔT` SD** | `1.30 pp` / `14.7k` | **`3.70 pp` (`2.84×`) / `99.1k` (`6.74×`)** | `0.79 pp` / `7.7k` | **`2.21 pp` (`2.78×`) / `32.6k` (`4.25×`)** | Tier 1 (CSV) |
| **Dashboard `@ p=0.05` (95% one-sided lower bound)** | `+20.3%` | **`+7.0%`** | `+21.9%` | **`+5.7%`** | Tier 1 (CSV) |
| **Locked sign-flip permutation `p(save > 0%)`** | **`0.0001` (`<0.0001`)** | **`0.0003`** | **`0.0001` (`<0.0001`)** | **`0.0001` (`<0.0001`)** | Tier 1 (CSV) |
| **Median per-case `%` saving `[IQR]`** | `+21.79%` `[11.5, 31.5]` | **`+13.69%`** `[2.8, 24.8]` | `+25.39%` `[18.2, 28.1]` | **`+15.09%`** `[5.7, 23.8]` | Tier 1 (CSV) |
| **Cases with `T_S < T_U` (`win rate`, exact sign-test $p$)** | `183/200` (`91.5%`, $10^{-36}$) | **`155/200` (`77.5%`, $10^{-15}$)** | `187/200` (`93.5%`, $10^{-40}$) | **`175/200` (`87.5%`, $10^{-29}$)** | Tier 1 (CSV) |
| **Current dashboard `p(>10%) | p(>15%) | p(>20%)`** | `<0.0001 | <0.0001 | 0.029` | **`0.193 | 0.687 | 0.967`** *(all white)* | `<0.0001 | <0.0001 | 0.0002` | **`0.589 | 0.996 | 1.000`** *(all white)* | Tier 1 (CSV) |

### 2.3 Can Context Tokens Be Separated From Other Input Tokens? Exact Missing Data

**No.** Within [`per_case_accuracy_tokens.csv`](file:///workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv), the only token/step columns are case-summed `prompt_tokens_{arm}`, `output_tokens_{arm}`, `total_tokens_{arm}`, and `bills_{arm}` (`arm ∈ {U, S, X, SX}`). Even upstream `bills.jsonl` records only one provider-billed scalar `prompt_tokens` per `(case_id, arm, turn, step)` API request:

- **What can be approximated right now (and why it is not a general separator):**
  - *Cross-category scenario pairing (`multi_turn_long_context_i` vs. `multi_turn_base_i` in the CSV):* Identifies the *excess* long-context prompt inflation (`+8,489` tok/step = `62.5%` in `on`; `+5,459` tok/step = `54.5%` in `off`), but `multi_turn_base` itself still includes `~15%–21%` non-tool dialogue/system/tool-output tokens, trajectories diverge across runs (only `19/200` `on` and `70/200` `off` scenarios have matching 4-way bill counts), and no analogous baseline set exists for the other 13 categories.
  - *Step-0 calibration (`turn == 0, step == 0` in `bills.jsonl`):* Exactly identifies the per-step tool-schema **difference** $\Delta D_{0,i} = D_{U,i} - D_{S,i}$ on constant-catalog sets (`217,274` tokens across 200 cases), **but still cannot identify the uncompressed tool-schema denominator $D_{U,i}$** separately from the Turn-0 system prompt and initial user message, nor separate tool schemas when holdout tools are added mid-case (`multi_turn_miss_func`) or when prerequisite memory summaries vary by arm (`memory_rec_sum`).
- **Exact columns missing to compute context-stripped or tool-only token savings:**
  1. `tool_schema_tokens_{arm}` — provider-tokenized count of the serialized `tools` array summed over all billed requests of the case.
  2. `tool_return_payload_tokens_{arm}` — provider-tokenized count of tool-execution return messages accumulated in `messages` across steps (where long-context payloads reside).
  3. `system_and_memory_tokens_{arm}` — tokens in the system prompt and any injected persistent memory block (also needed to isolate `memory_rec_sum` prerequisite summary bloat).
  4. `user_query_tokens_{arm}` — tokens from outer user-dialogue prompts summed across billed steps.
  5. `assistant_history_tokens_{arm}` — tokens from prior-step assistant tool-call turns (and re-sent reasoning history, if applicable) in `messages`.
  6. `executed_steps_{arm}` (retry-free unique `(turn, step)` count, separate from retry-inclusive `bills_{arm}`) and `t0s0_prompt_tokens_{arm}` (if pre-payload Step-0 saving is desired in the single-CSV pipeline without reading `bills.jsonl`).

---

## 3. Ideation: Presentation Options Keeping the Previous Dashboard Style

All six options below preserve Jacky's chosen [`/workspace/tc-dashboard-fix/src/dashboard.html`](file:///workspace/tc-dashboard-fix/src/dashboard.html) architecture: the `200px` dark left rail (`Overview`, `Results`, `Independence`, `S vs X`, `Data & methods`), top segmented filter bar (`.filters`), single viewport-filling matrix panel (`table.mx` with 3-row sticky headers, sticky left `Set` column, `.sep` group borders, diagonal `.na` masking for non-100%-X sets, and soft green `.sig` strictly for $p < 0.05$). No chapter layout or chart replacement is used.

Full numeric values across all `40` unmasked rows (`Results` and `S vs X`) for the computable options are provided in [`tables/all_sets_candidate_presentations.csv`](file:///workspace/tc-long-context-carbon/tables/all_sets_candidate_presentations.csv).

### Summary Matrix of Ideated Options

| Option | Subcolumns Inside `Token-save · <editor> vs U` (and `S vs X`) | Cols / Editor | What It Measures | Data Needed | Computable Now? |
|---|---|---:|---|---|---|
| **Option 1 *(Recommended)*** | **`Save \| Tok/case \| @ p=0.05 \| p (>0%)`** + toolbar `.seg` toggle **`Token view: Summary \| Thresholds`** | **4** *(unchanged)* | Cohort `%` point saving, mean raw tokens saved/case, 95% 1-sided bootstrap lower bound, and locked sign-flip permutation $p(\text{Save} > 0\%)$; 1-click toggle restores `10% \| 15% \| 20% \| @ p=0.05` | `per_case_accuracy_tokens.csv` *(all 4 primary columns are already in `revision_packet.json`!)* | **Yes — 100% now** |
| **Option 2** | **`Save \| Tok/step \| 10% \| 15% \| 20% \| @ p=0.05`** *(additive beside thresholds)* | **6** *(+2/editor)* | Prepends cohort `%` point saving and tokens saved per `U` billed step directly beside the 3 existing threshold p-values and `@ p=0.05` | `per_case_accuracy_tokens.csv` (`total_tokens_*`, `bills_*`) | **Yes — 100% now** |
| **Option 3** | **`Save \| Median case \| Cases saved \| p (sign)`** *(case-level nonparametric)* | **4** *(unchanged)* | Cohort `%` saving alongside equal-weighted median per-case `%` saving, `%` of cases with $T_S < T_U$, and exact 1-sided binomial sign-test $p$ | `per_case_accuracy_tokens.csv` (`total_tokens_*`, `finished_*`) | **Yes — 100% now** |
| **Option 4** | **`Step-0 save \| Full save \| @ p=0.05 \| p (>0%)`** *(pre-payload vs. full-run split)* | **4** *(unchanged)* | Turn-0 Step-0 prompt saving (before tool returns inject long context) beside full-run cohort `%` saving, `@ p=0.05`, and sign-flip `p(>0%)` | `per_case_accuracy_tokens.csv` **+ upstream `bills.jsonl`** (`turn=0, step=0`) | **Partially now** *(needs `bills.jsonl`, not CSV alone)* |
| **Option 5** | **`Rate/step \| Full save \| @ p=0.05 \| p (>0%)`** *(Oaxaca–Blinder rate decomposition)* | **4** *(unchanged)* | Per-step prompt compression rate $\frac{\sum \frac{1}{2}(B_U+B_S)(\bar{p}_U-\bar{p}_S)}{\sum B_U}$ (stripping step-count differences $B_U - B_S$) beside full cohort metrics | `per_case_accuracy_tokens.csv` (`prompt_tokens_*`, `bills_*`, `total_tokens_*`) | **Yes — 100% now** |
| **Option 6** | **`Adj. save \| 10% \| 15% \| 20% \| @ p=0.05`** *(context-stripped / tool-only denominator)* | **4–5** | Compression `%` and threshold bootstrap re-based on compressible tool-schema tokens $D_U$ or non-payload prompt tokens $P_U - R_U$ | Missing per-component columns (`tool_schema_tokens_*`, `tool_return_payload_tokens_*`, etc.) | **No** *(missing component telemetry)* |

---

### Detailed Evaluation of Each Option

#### Option 1 — Scale-Aware Cohort Summary (`Save | Tok/case | @ p=0.05 | p (>0%)`) + `Summary | Thresholds` Pill Toggle *(Recommended)*
- **What it measures:** Replaces the three redundant binarized threshold slices (`10%`, `15%`, `20%`) in the default view with:
  1. `Save`: actual cohort ratio saving $1 - \sum T_A / \sum T_B$ (`+13.3%` `on`, `+9.4%` `off` on `multi_turn_long_context`).
  2. `Tok/case`: mean raw tokens saved per paired case $(\sum T_B - \sum T_A)/n$ (`+21.9k` `on`, `+10.0k` `off` on `multi_turn_long_context` vs. `+14.2k` `on`, `+11.2k` `off` on `multi_turn_base`).
  3. `@ p=0.05`: existing one-sided 95% lower bootstrap bound (`+7.0%` `on`, `+5.7%` `off`), from which any reader can still read off whether saving clears `10%`, `15%`, or `20%` at $\alpha = 0.05$ (`@ p=0.05 > τ`).
  4. `p (>0%)`: locked paired sign-flip permutation p-value (`p_perm_one_sided_saving_gt_0`) for $H_1: \text{Save} > 0\%$, highlighted green (`.sig`) when $p < 0.05$ (`0.0003` `on`, `<0.0001` `off`).
  Native HTML `title` tooltips on each row's token cells report the denominator scale and case-level robustness (`n = 200 both-finished · U = 164.5k tok/case (13.8k/step) · median case = +13.7%, 155/200 saved`), and a compact segmented pill `Token view: [Summary] [Thresholds]` in `.filters` swaps the 4 subcolumns back to `10% | 15% | 20% | @ p=0.05` in place.
- **Data needed & computability:** **Computable right now** from `per_case_accuracy_tokens.csv`. In fact, `savings_point_pct`, `sum_A`, `sum_B`, `n`, `boot_lower_95_one_sided_pct`, and `p_perm_one_sided_saving_gt_0` are **already present** in `src/data/token_vs_control.csv`, `src/data/s_vs_x_tokens.csv`, and `dashboard.html`'s embedded `#packet` (`bills_*` and `median_case_pct` from `per_case_accuracy_tokens.csv` optionally enrich the hover tooltip).
- **Strengths:** Zero extra columns (`colspan="4"` unchanged in single-mode, side-by-side, `Expand X/SX`, and `S vs X`); immediately shows that `multi_turn_long_context` saves **more tokens per case (`+21.9k`) than any other set in `thinking-on`** and **`+10.0k`/case in `thinking-off`** with $p \le 0.0003$ (green); also cures the false `1.000 | 1.000 | 1.000` wall on single-turn sets while keeping `live_parallel` ($N=2$, exact `p_perm = 0.250`) and outlier-skewed `on | memory_vector` (`Save = +40.2%`, `@ p=0.05 = +1.8%`, `p_perm = 0.055`, unhighlighted) honest.

#### Option 2 — Additive Point & Per-Step Scale Columns Beside Existing Thresholds (`Save | Tok/step | 10% | 15% | 20% | @ p=0.05`)
- **What it measures:** Retains `10% | 15% | 20% | @ p=0.05` unchanged and inserts `Save` ($1 - \sum T_A / \sum T_B$) and `Tok/step` ($(\sum T_B - \sum T_A)/\sum B_B$) immediately to their left (`+13.3% | +1,839 | 0.193 | 0.687 | 0.967 | +7.0%` in `on`; `+9.4% | +957 | 0.589 | 0.996 | 1.000 | +5.7%` in `off`, compared with `+22.5% | +1,180` and `+23.2% | +1,081` on `multi_turn_base`).
- **Data needed & computability:** **Computable right now** from `per_case_accuracy_tokens.csv` (`total_tokens_*`, `bills_*`).
- **Trade-offs:** Adding 2 columns per editor widens `Results` from `8` to `10` numeric columns per mode when collapsed and from `16` to `22` per mode (`44` columns in `Side by side`!) when `X` and `SX` are expanded, cramping Jacky's clean desktop viewport while still leaving `10% / 15% / 20%` visually dominant (all white on `multi_turn_long_context` and all 7 single-turn sets).

#### Option 3 — Case-Level Nonparametric Block (`Save | Median case | Cases saved | p (sign)`)
- **What it measures:** Pairs cohort `Save` with unweighted per-case median `%` saving $\text{median}_i(1 - T_{A,i}/T_{B,i})$, case win rate $\#(T_A < T_B)/n$, and the exact one-sided binomial sign test $p$ for $H_1: P(T_A < T_B) > 0.5$. On `off | multi_turn_long_context`, this highlights `+15.1%` median saving and `87.5%` (`175/200`) cases saved ($p = 3.3 \times 10^{-29}$); on `on | memory_vector`, juxtaposing `+40.2%` cohort `Save` against `+12.5%` `Median case` exposes the single-case outlier immediately.
- **Data needed & computability:** **Computable right now** from `per_case_accuracy_tokens.csv` (`total_tokens_*`, `finished_*`).
- **Why not primary (critical empirical failure mode):** A sign test ignores magnitude on losing cases and **can turn bright green (`<0.0001`) even when an editor increases total billed tokens!** Specifically, in [`tables/all_sets_candidate_presentations.csv`](file:///workspace/tc-long-context-carbon/tables/all_sets_candidate_presentations.csv) row 35 (`off | memory_kv | SX vs U`), `SX` saved small amounts on `105/155` (`67.7%`) cases (`Median case = +7.64%`, `p_sign = 5.9 × 10⁻⁶`, **green**), yet multi-step loops on the remaining cases caused **net cohort token spend to increase by `+7.56%` (`Save = -7.6%`, `@ p=0.05 = -17.3%`)**. Thus median/win-rate metrics belong in hover tooltips or `Data & methods`, never replacing cohort billing bounds as the headline decision gate.

#### Option 4 — Pre-Payload (`Step-0`) vs. Full-Run Prompt Saving Split (`Step-0 save | Full save | @ p=0.05 | p (>0%)`)
- **What it measures:** Compares `Step-0 save` ($1 - \sum P_A(0,0)/\sum P_B(0,0)$ at `turn=0, step=0`, before any tool-execution return enters `messages`) directly against full-run `Full save`, `@ p=0.05`, and `p (>0%)`. On `multi_turn_base` vs. `multi_turn_long_context`, displaying **`+27.7% → +22.5%`** right above **`+27.7% → +13.3%`** (`on`) and **`+27.9% → +23.2%`** right above **`+27.9% → +9.4%`** (`off`) demonstrates at a glance that initial prompt compression is identical (`27.7%` / `27.9%`) and only post-Step-0 context dilutes the full-run ratio.
- **Data needed & computability:** **Not computable from `per_case_accuracy_tokens.csv` alone**; **computable now if `generate_revision_data.py` also ingests upstream `bills.jsonl`** (selecting the first `(turn=0, step=0)` bill per case/arm).
- **Trade-offs:** Breaks the dashboard build's clean single-CSV input boundary; adds little information on the 7 single-turn sets (where `bills = 1` so `Step-0` is just `prompt_tokens` saving, `~3.1%–4.5%` vs. `~2.0%–4.0%`); omits mid-conversation tool injections on `multi_turn_miss_func`; and can mislead on `memory_rec_sum`, where `Step-0` (`-5.6%` `on`, `-13.7%` `off`) is already contaminated by prerequisite recursive-summary carryover rather than measuring pure tool compression (`-130` tok/call).

#### Option 5 — Oaxaca–Blinder Per-Step Compression Rate Block (`Rate/step | Full save | @ p=0.05 | p (>0%)`)
- **What it measures:** Uses `prompt_tokens_*` and `bills_*` to isolate per-step prompt-rate compression $\frac{1}{\sum B_B}\sum_{i} \frac{B_{A,i}+B_{B,i}}{2}\big(\frac{P_{B,i}}{B_{B,i}} - \frac{P_{A,i}}{B_{A,i}}\big)$ from step-count differences $(B_{B,i} - B_{A,i})$, showing `+1,105` vs. `+1,797` tok/step (`on`) and `+1,096` vs. `+985` tok/step (`off`) on `multi_turn_base` vs. `multi_turn_long_context`.
- **Data needed & computability:** **Computable right now** from `per_case_accuracy_tokens.csv`.
- **Trade-offs:** Harder to explain in a 1-line `.pf` table footer than `Tok/case`, and still does not strip within-case payload divergence when $B_{A,i} = B_{B,i}$ (as in `case_121` and `case_122`). Best kept as an analytical diagnostic rather than a main-table column.

#### Option 6 — Context-Stripped / Tool-Schema-Denominator Saving & Threshold p-Value (`1 − ΔT / D_U` or `1 − ΔT / (P_U − R_U)`)
- **What it measures:** Re-computes percentage saving and `10% / 15% / 20%` bootstrap p-values using only compressible tool-schema tokens $\sum D_{U,i,k}$ (or non-payload prompt tokens $\sum (P_{U,i,k} - R_{U,i,k})$) in the denominator, directly answering "what `%` of tool/non-context tokens did `S` save?"
- **Data needed & computability:** **Cannot be computed now** from `per_case_accuracy_tokens.csv` or `bills.jsonl` (requires the missing per-component token columns listed in §2.3). While a cross-set excess-context subtraction (`P_U(LC) − P_U(base)`) can be computed for `multi_turn_long_context` alone, `13/14` dashboard rows have no paired `base` set and trajectory mismatch invalidates case-level bootstrap inference on the cross-set difference.

---

## 4. Concrete Recommendation & What Should Stay Unchanged

### 4.1 Recommended Presentation: Option 1 (`Save | Tok/case | @ p=0.05 | p (>0%)` + `Summary | Thresholds` Toggle)

We recommend **Option 1** for both `Token-save · <editor> vs U` in **`Results`** and `Token-save hypothesis · S vs X` in **`S vs X`**:

1. **Default 4 subcolumns (`Summary` mode — exact same `colspan="4"` footprint as today):**
   - Section header:
     `Token-save · S vs U`
     `<span class="hyp">savings = 1 − ΣT_S / ΣT_U · @ p=0.05 = 95% boot LB · perm H1: save &gt; 0%</span>`
   - Subcolumn headers: **`Save`** | **`Tok/case`** | **`@ p=0.05`** | **`p (>0%)`**
   - Compact monospace formatting:
     - `Save` and `@ p=0.05`: signed 1-decimal percentage (`+13.3%`, `+7.0%`, `-6.9%`), matching existing `fmtSignedPct(v, 1)`.
     - `Tok/case`: signed mean tokens saved per paired case `(sum_B - sum_A) / n`, formatted compactly (`|x| >= 1000` → `±X.Xk`, e.g., `+21.9k`, `+1.5k`; `|x| < 1000` → integer `±N`, e.g., `+30`, `-335`).
     - `p (>0%)`: locked paired sign-flip permutation p-value (`p_perm_one_sided_saving_gt_0`), formatted with existing threshold-safe `fmtP()` and highlighted green (`.sig`) iff `p < 0.05`.
   - Informative hover `title` tooltip on all four cells (computed from `per_case_accuracy_tokens.csv`):
     `n = 200 both-finished · U = 164.5k tok/case (13.8k/step), S = 142.6k tok/case · median case = +13.7% (155/200 saved)`.
   - Transparent estimator labeling across the `0.05` boundary: Explicitly naming `@ p=0.05 = 95% boot LB` and `perm H1: save > 0%` in the `.hyp` subtitle, `.pf` footer, and `Data & methods` view ensures zero confusion on the only two `S vs U` rows where bootstrap `@ p=0.05 > 0` and sign-flip `p_perm < 0.05` differ (`on | memory_vector`: `Save = +40.2%`, `@ p=0.05 = +1.8%`, `p_perm = 0.055` due to 1 outlier; `off | live_parallel`: $n = 2$, `@ p=0.05 = +1.6%`, exact 4-flip `p_perm = 0.250`).
2. **One-click `Thresholds` toggle in `.filters`:**
   - Add `<div class="fl"><span class="k">Token view</span><div class="seg" role="radiogroup"><button class="on">Summary</button><button>Thresholds</button></div></div>` to `.filters` on `Results` and `S vs X`.
   - Selecting **`Thresholds`** switches the 4 subcolumns in place back to **`10% | 15% | 20% | @ p=0.05`**, preserving 100% backward compatibility for protocol cutoff checks without widening the table.

#### Preview: How All 14 `Results` Rows (`S vs U`) Render Under Option 1 (`Summary` Default)

| Set | `on` `n` | `on` `Save` | `on` `Tok/case` | `on` `@ p=0.05` | `on` `p (>0%)` | `off` `n` | `off` `Save` | `off` `Tok/case` | `off` `@ p=0.05` | `off` `p (>0%)` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `multiple` | 200 | `+3.9%` | `+30` | `+3.2%` | **`<0.0001`** *(sig)* | 200 | `+4.0%` | `+29` | `+3.8%` | **`<0.0001`** *(sig)* |
| `parallel_multiple` | 200 | `+2.3%` | `+22` | `+0.8%` | **`0.002`** *(sig)* | 200 | `+2.9%` | `+25` | `+2.7%` | **`<0.0001`** *(sig)* |
| `live_multiple` | 1053 | `+2.8%` | `+39` | `+2.2%` | **`<0.0001`** *(sig)* | 1053 | `+3.0%` | `+38` | `+2.9%` | **`<0.0001`** *(sig)* |
| `live_parallel` | 2 | `+0.1%` | `+1` | `-0.9%` | `0.500` | 2 | `+1.8%` | `+11` | `+1.6%` | `0.250` |
| `live_parallel_multiple` | 24 | `+2.6%` | `+34` | `+1.7%` | **`<0.0001`** *(sig)* | 24 | `+3.0%` | `+38` | `+2.6%` | **`<0.0001`** *(sig)* |
| `live_irrelevance` | 372 | `+2.0%` | `+29` | `+0.6%` | **`0.006`** *(sig)* | 372 | `+3.5%` | `+45` | `+3.2%` | **`<0.0001`** *(sig)* |
| `live_relevance` | 11 | `+1.5%` | `+22` | `-4.2%` | `0.375` | 11 | `+3.0%` | `+39` | `+2.3%` | **`0.0005`** *(sig)* |
| **`multi_turn_base`** | 200 | **`+22.5%`** | **`+14.2k`** | **`+20.3%`** | **`<0.0001`** *(sig)* | 200 | **`+23.2%`** | **`+11.2k`** | **`+21.9%`** | **`<0.0001`** *(sig)* |
| `multi_turn_miss_func` | 200 | `+19.3%` | `+19.4k` | `+14.3%` | **`<0.0001`** *(sig)* | 200 | `+21.8%` | `+13.8k` | `+19.3%` | **`<0.0001`** *(sig)* |
| `multi_turn_miss_param` | 200 | `+18.9%` | `+14.9k` | `+16.1%` | **`<0.0001`** *(sig)* | 200 | `+21.8%` | `+12.6k` | `+20.2%` | **`<0.0001`** *(sig)* |
| **`multi_turn_long_context`** | 200 | **`+13.3%`** | **`+21.9k`** | **`+7.0%`** | **`0.0003`** *(sig)* | 200 | **`+9.4%`** | **`+10.0k`** | **`+5.7%`** | **`<0.0001`** *(sig)* |
| `memory_kv` | 155 | `+12.7%` | `+1.5k` | `+3.5%` | **`0.012`** *(sig)* | 155 | `+16.3%` | `+923` | `+6.7%` | **`0.002`** *(sig)* |
| `memory_vector` | 155 | `+40.2%` | `+5.3k` | `+1.8%` | `0.055` | 155 | `+16.9%` | `+699` | `+10.7%` | **`<0.0001`** *(sig)* |
| `memory_rec_sum` | 155 | `+4.4%` | `+292` | `-12.3%` | `0.334` | 125 | `-6.9%` | `-335` | `-13.3%` | `0.967` |

**Why this resolves Jacky's observation immediately:** Looking down the four `multi_turn_*` rows in `Results`, `multi_turn_long_context` is no longer a mysterious white non-significant drop-off (`0.193 | 0.687 | 0.967`). Instead, the reader immediately sees **`+13.3%` (`on`) / `+9.4%` (`off`)** cohort saving paired with **`+21.9k` (`on`, largest in the table) / `+10.0k` (`off`, right alongside `base`'s `+11.2k`)** tokens saved per case and **significant green `0.0003` / `<0.0001`** p-values, while hovering shows `U = 164.5k tok/case` vs. `63.0k` on `multi_turn_base` (`105.9k` vs. `48.3k` in `off`). Adding a brief 3-bullet note under `Token saving` in `Data & methods` explaining post-Step-0 tool-return denominator dilution completes the story without adding a single chart or chapter tab.

### 4.2 What Must Stay Unchanged

To preserve Jacky's layout decision and all verified fixes in [`/workspace/tc-dashboard-fix/src/dashboard.html`](file:///workspace/tc-dashboard-fix/src/dashboard.html):

1. **Visual shell, navigation, and styling:** Keep the exact CSS palette (`--bg:#f3f2ee`, `--surface:#ffffff`, `--rail:#1f1e1b`, `--sig:#2f5d3a` / `--sig-bg:#e7f0e9`), `IBM Plex Sans` + `IBM Plex Mono` typography, `200px` left rail with the exact 5 views (`Overview`, `Results`, `Independence`, `S vs X`, `Data & methods`), sticky 3-row `thead`, sticky `Set` column, and `100vh` panel scroll container. Do **not** adopt `/workspace/tc-special-analysis/dashboard.html`'s top-tabbed chapter/SVG-chart layout.
2. **Row set, arm structure, and `.na` masking:** Keep all 14 scoring sets in catalog order (`3,127` cases/mode, prerequisites excluded, no pooled summary rows in `Results`), collapsed `Expand X` / `Expand SX` defaults, diagonal `.na` masking of `X` and `SX` on the 12 sets outside `memory_kv` and `memory_vector`, and data-driven partial-X / zero-X `.na` tooltips.
3. **Accuracy & Independence sections and all prior audit fixes:** Keep the leading `n` column, shared-with-`U` `both_finished` pairing in `Raw accuracy` (`off | memory_rec_sum` `n = 125`, `U = 73.6%`, `S = 74.4%`), complete `on | both_finished` rows (`0` `"—"` cells), `"A vs B"` pair labels (`S vs U`, `X vs U`, `SX vs U`, `S vs X`), threshold-consistent `fmtP()` (`0.0498` across `0.05`), canonicalized RNG seeds on 0-skip `Independence` sets, and the entire `Independence` view (`S × X = SX` multiplicative tests on `memory_kv` and `memory_vector`).
4. **Locked statistical engine & settlement status:** Keep `both_finished` pairing on all token tests, `total_tokens` as the billed cohort accounting field, `SEED = 20261204`, `B = 10,000`, and `official_settlement = false` across all JSON packets and CSVs.

---

## 5. Read-Only Integrity Verification (SHA-256)

All source dashboards, prior analysis files, and raw per-case data were verified strictly unchanged before and after generating `/workspace/tc-long-context-carbon/` outputs:

| Protected Source File | Verified SHA-256 Digest | Status |
|---|---|---|
| [`/workspace/tc-dashboard-fix/src/dashboard.html`](file:///workspace/tc-dashboard-fix/src/dashboard.html) | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | **Unchanged (exact match)** |
| [`/workspace/tc-special-analysis/dashboard.html`](file:///workspace/tc-special-analysis/dashboard.html) | `0a03d485780b6c51ae823c53230215d79607af68dca09e63acfd449971c8b99f` | **Unchanged** |
| [`/workspace/tc-dashboard-revision/dashboard.html`](file:///workspace/tc-dashboard-revision/dashboard.html) | `81a8d83c1937a6021a96479711e89daa0ef85de387a8499bb4d42b79f646f476` | **Unchanged** |
| [`/workspace/tc-dashboard-deliver/dashboard.html`](file:///workspace/tc-dashboard-deliver/dashboard.html) | `771021ddf61f8e70ac7ac52f0cdd7fdae17bc795a95a20ac42b236dda974f6cc` | **Unchanged** |
| [`/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv`](file:///workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv) | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` | **Unchanged** |
| [`/workspace/tc-special-analysis/FINDINGS.md`](file:///workspace/tc-special-analysis/FINDINGS.md) | `d05cbcb75105b1e88c44d981bd6ba40241f8a395e5e16013c96206708ceee50c` | **Unchanged** |
| [`/workspace/tc-special-analysis/data/long_context_and_pvalue_diagnostics.csv`](file:///workspace/tc-special-analysis/data/long_context_and_pvalue_diagnostics.csv) | `456ad7a67f9a0f97202301cc00e72a9b6d88001581af1a75042372e468941cb6` | **Unchanged** |
| [`/workspace/tc-special-analysis/data/long_context_vs_base_paired.csv`](file:///workspace/tc-special-analysis/data/long_context_vs_base_paired.csv) | `da99d13aaa0a108f910dd4f9a67258d182942ef2253e02b58154a43af459cc64` | **Unchanged** |
