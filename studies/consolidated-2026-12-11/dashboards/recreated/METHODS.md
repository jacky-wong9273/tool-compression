# Statistical Methods & Presentation Design (`METHODS.md`)

Status: `official_settlement = false` (unofficial consolidation; do not claim official or READY results).  
Canonical source: `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`  
(`6,254` rows = `3,127` scoring cases × `2` thinking modes across `14` sets; SHA-256 `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54`).

---

## 1. Same-Ground Rule (Mandatory Invariant)

Every displayed p-value, point difference, and confidence bound enforces three invariants simultaneously:

1. **Same thinking mode:** Both (or all four) compared arms are evaluated under the same `thinking_mode` (`thinking-on` or `thinking-off`). No test mixes `on` and `off`.
2. **Same scoring `case_id` set:** Compared arms are subsetted to the exact same ordered vector of scoring `case_id`s before computing numerators, denominators, discordant counts, permutations, or bootstrap resamples (`assert ids_A == ids_B`). Marginal totals over unequal finished sets are never compared.
3. **Same pairing rule:** Both arms in any comparison are evaluated under one explicit `pairing_rule` (`both_finished` or `all_ids`).

**Prerequisites excluded:** Non-scoring prerequisite chain steps (`*_prereq_*`, such as the 8 unfinished `thinking-off` `memory_rec_sum` U customer prerequisites) are not scoring cases and do not appear in the 3,127 scoring case IDs.

**Unfinished-slot accounting (`thinking-off`):**
- `thinking-on` has **0** unfinished scoring slots (`3,127 / 3,127` finished on `U`, `S`, `X`, `SX`), so `all_ids` and `both_finished` share the exact same 3,127 `case_id`s and produce identical statistics.
- `thinking-off` has **31** unfinished scoring slots:
  - `memory_rec_sum`: control `U` finished **125 / 155** (`30` customer scoring cases skipped after `prereq_2` timed out), while `S`, `X`, and `SX` finished `155 / 155`. Under `both_finished`, `memory_rec_sum` vs `U` pairs strictly on the **125** shared U-finished `case_id`s (`U = 92/125 = 73.6%`, `S = 93/125 = 74.4%`), never mixing `155` S-finished cases against `125` U-finished cases.
  - `multi_turn_miss_func`: `SX` finished **199 / 200** (`multi_turn_miss_func_178` unfinished; `SX` is masked diagonal NA on this set), while `U`, `S`, and `X` finished `200 / 200` (`S vs U` paired `n = 200`).

---

## 2. Pairing Rules & UI Enforcement

| Metric Family | Allowed Pairing Rules | Default (`Auto`) | Behavior on `thinking-off` `memory_rec_sum` |
|---|---|---|---|
| **Raw accuracy** (`Results`, `S vs X`) | `all_ids`, `both_finished` | `on → all_ids` (`= both_finished`); `off → both_finished` | `both_finished`: shared `n = 125` (`U` and editor both finished). `all_ids`: `n = 155` (unfinished = incorrect on both arms). |
| **Accuracy hypothesis** (`Results`, `S vs X`) | `all_ids`, `both_finished` | Matches `Raw accuracy` | Exact paired McNemar on the same `n = 125` (`both_finished`) or `n = 155` (`all_ids`) `case_id`s. |
| **Token-save** (`Results`, `S vs X`) | `both_finished` only | `both_finished` | Unfinished slots have no billed token counts; always pairs on the `n = 125` both-finished `case_id`s. When `Accuracy pairing` is toggled to `All ids` (`n = 155`), an inline `n=125` badge appears inside the first token-save cell so the denominator difference is visible without hovering. |
| **Independence** (`memory_kv`, `memory_vector`) | Tokens: 4-arm `both_finished`; Accuracy: 4-arm `all_ids` or `both_finished` | `on → all_ids`; `off → both_finished` | All 4 arms finished `155 / 155` (`0` skips) in both modes, so `all_ids` and `both_finished` are identical (`n = 155`, canonical RNG key). |

Every displayed p-value cell across `Results`, `Independence`, and `S vs X` carries a hover tooltip stating `thinking-<mode>`, arm pair, `n = <paired>[/<total>] same case_ids`, and `pairing = <rule>`, alongside explicit pairing labels in the table headers and panel footers.

---

## 3. Estimators & Hypothesis Tests

All resampling uses deterministic keyed PRNG streams (`SEED = 20261204`, `rng_for(*keys)`) with $B = 10{,}000$ replicates.

### 3.1 Accuracy (`Results` and `S vs X`)
- **Point accuracy:** $\widehat{\text{acc}}_A = \frac{1}{n}\sum_{i \in \mathcal{C}_{AB}} Y_{A,i}$ on the shared case set $\mathcal{C}_{AB}$ ($n = |\mathcal{C}_{AB}|$).
- **Two-sided hypothesis ($H_0: \text{acc}_A = \text{acc}_B$):** Exact two-sided paired McNemar binomial test on discordant counts $b = \#\{Y_A = 1, Y_B = 0\}$ and $c = \#\{Y_A = 0, Y_B = 1\}$:
  $$p_{\text{McNemar}} = \min\!\left(1,\; 2 \sum_{k=0}^{\min(b, c)} \binom{b+c}{k} 2^{-(b+c)}\right), \quad p_{\text{McNemar}} = 1 \text{ when } b + c = 0.$$

### 3.2 Token Saving (`Results`: `editor vs U`; `S vs X`: `S vs X`)
- **Cohort ratio-of-sums estimand (`Save`):** Using provider-billed `total_tokens` ($T_{\text{arm},i} = \texttt{prompt\_tokens}_{\text{arm},i} + \texttt{output\_tokens}_{\text{arm},i}$) over both-finished shared cases $\mathcal{C}_{AB}$:
  $$\widehat{\text{Save}}_{A \text{ vs } B} = 1 - \frac{\sum_{i \in \mathcal{C}_{AB}} T_{A,i}}{\sum_{i \in \mathcal{C}_{AB}} T_{B,i}}, \qquad \widehat{\text{Tok/case}}_{A \text{ vs } B} = \frac{1}{n}\sum_{i \in \mathcal{C}_{AB}} (T_{B,i} - T_{A,i}).$$
  Positive values mean arm $A$ consumed fewer total tokens than reference arm $B$.
- **One-sided sign-flip permutation test (`p (>0%)`, $H_0: \text{Save} \le 0\%$ vs. $H_1: \text{Save} > 0\%$):** Within each paired case $i \in \mathcal{C}_{AB}$, arm labels $(T_{A,i}, T_{B,i})$ are swapped independently with probability $1/2$:
  - Exact enumeration over all $2^n$ sign configurations when $n \le 16$ (`live_parallel` $n=2$, `live_relevance` $n=11$): $p_{\text{perm}} = 2^{-n}\,\#\{\text{flips}: \widetilde{\text{Save}} \ge \widehat{\text{Save}} - 10^{-12}\}$.
  - Locked Monte Carlo ($B = 10{,}000$ draws, key `("perm", f"{mode}|{scope}|{A}|{B}")`) when $n > 16$: $p_{\text{perm}} = \frac{1 + \#\{b: \widetilde{\text{Save}}^{(b)} \ge \widehat{\text{Save}} - 10^{-12}\}}{B + 1}$.
- **One-sided 95% lower bootstrap bound (`@ p=0.05`) and threshold tests (`10%`, `15%`, `20%`):** Drawing $B = 10{,}000$ paired case-level bootstrap resamples $I_b = (i_{b,1},\dots,i_{b,n})$ uniformly with replacement (key `("boot", f"{mode}|{scope}|{A}|{B}")`) and evaluating $\widehat{\text{Save}}^{(b)} = 1 - \sum_j T_{A,i_{b,j}} / \sum_j T_{B,i_{b,j}}$:
  $$@\ p{=}0.05 = 100 \times \text{Quantile}_{0.05}\!\big(\{\widehat{\text{Save}}^{(b)}\}_{b=1}^{B}\big), \qquad p(>\tau) = \frac{1 + \#\{b: \widehat{\text{Save}}^{(b)} \le \tau\}}{B + 1}, \quad \tau \in \{0.10, 0.15, 0.20\}.$$

### 3.3 Multiplicative Independence (`memory_kv` and `memory_vector` only)
- **Tokens ($H_0: T_{SX}/T_U = (T_S/T_U)(T_X/T_U)$):** Case-level 4-arm paired bootstrap ($B = 10{,}000$, key `("indep_tok", f"{mode}|{scope}")`) on $\hat{\theta}_{\text{tok}} = \log(\sum T_{SX}) + \log(\sum T_U) - \log(\sum T_S) - \log(\sum T_X)$, with two-sided $p = \min(1,\, 2\min(p_{\le 0}, p_{\ge 0}))$ where $p_{\le 0} = (1 + \#\{\theta^{(b)} \le 0\})/(B+1)$ and $p_{\ge 0} = (1 + \#\{\theta^{(b)} \ge 0\})/(B+1)$.
- **Accuracy ($H_0: \text{acc}_{SX}\cdot\text{acc}_U = \text{acc}_S\cdot\text{acc}_X$):** Case-level 4-arm paired bootstrap ($B = 10{,}000$, canonical key `("indep_acc_mult", f"{mode}|{scope}|all_ids")` on 0-skip sets) on $\hat{\theta}_{\text{acc}} = \log(\sum Y_{SX}) + \log(\sum Y_U) - \log(\sum Y_S) - \log(\sum Y_X)$, using the same two-sided tail formula over valid draws ($B_{\text{used}} = 10{,}000$ on all rows).

### 3.4 X Applicability & Threshold-Consistent Display Precision
- Contrast cue `X` is present on `100%` of scoring cases only on `memory_kv` (`155/155`) and `memory_vector` (`155/155`). On the remaining 12 sets (`0%` on 8 sets; `1.2%–2.2%` on 4 single-turn sets), `X` and `SX` cells render as gray-and-diagonal `NA` with per-set cue-coverage tooltips.
- Green `.sig` highlighting applies strictly when unrounded $p < 0.05$. When $0.001 \le p < 0.05$, `fmtP()` expands precision beyond 3 decimals if needed so the rounded text remains strictly `< 0.05` (specifically `on | memory_vector` token independence $p = 498/10001 = 0.049795 \to \texttt{0.0498}$, consistent with `reject`).

---

## 4. Why `Summary` (`Save | Tok/case | @ p=0.05 | p (>0%)`) Replaces Fixed `Thresholds` as Default

In the previous baseline (`preferred-previous-style/dashboard.html`), the 4 token-save subcolumns (`10% | 15% | 20% | @ p=0.05`) tested only fixed percentage cutoffs while omitting point saving `%`, absolute token scale, and any test of $>0\%$ saving. Recomputing from `per_case_accuracy_tokens.csv` shows why fixed cutoffs misrepresent `multi_turn_long_context`:

| `S vs U` (`n = 200` both-finished) | `on`: `multi_turn_base` | `on`: `multi_turn_long_context` | `off`: `multi_turn_base` | `off`: `multi_turn_long_context` |
|---|---:|---:|---:|---:|
| Control `U` total tokens (`tok/case`) | `12.61M` (`63.0k`) | **`32.89M` (`164.5k`, `2.61×`)** | `9.66M` (`48.3k`) | **`21.18M` (`105.9k`, `2.19×`)** |
| Total tokens saved (`Tok/case`) | `+2.84M` (`+14.2k`) | **`+4.38M` (`+21.9k`, `1.54×`)** | `+2.24M` (`+11.2k`) | **`+2.00M` (`+10.0k`, `0.89×`)** |
| Cohort `Save` (`1 − ΣT_S / ΣT_U`) | `+22.5%` | **`+13.3%`** | `+23.2%` | **`+9.4%`** *(median case `+15.1%`)* |
| `@ p=0.05` (95% 1-sided boot LB) | `+20.3%` | **`+7.0%`** *(boot SD `2.84×` wider)* | `+21.9%` | **`+5.7%`** *(boot SD `2.78×` wider)* |
| Sign-flip `p (>0%)` (`Summary`) | **`<0.0001`** | **`0.0003`** | **`<0.0001`** | **`<0.0001`** |
| Legacy `10% \| 15% \| 20%` (`Thresholds`) | `<0.0001 \| <0.0001 \| 0.029` | `0.193 \| 0.687 \| 0.967` *(all white)* | `<0.0001 \| <0.0001 \| 0.0002` | `0.589 \| 0.996 \| 1.000` *(all white)* |

1. **Post-Step-0 tool-return denominator dilution:** `S` compresses initial Turn-0 Step-0 tool schemas identically on `multi_turn_base` and `multi_turn_long_context` (`217,274` tokens across 200 scenarios = `+27.7%` `on`, `+27.9%` `off`). However, `multi_turn_long_context` injects large tool-return payloads at `step >= 1` that persist in stateless Chat Completions `messages` across subsequent steps, inflating $\sum T_U$ by `2.61×` (`on`) and `2.19×` (`off`). Switching to `prompt_tokens` does not remove this dilution because `prompt_tokens` is already `98.24%` (`on`) and `98.67%` (`off`) of `total_tokens_U`, and `per_case_accuracy_tokens.csv` lacks component-separated columns (`tool_schema_tokens_*`, `tool_return_payload_tokens_*`) to strip context payloads directly.
2. **Payload-amplified bootstrap variance (`~2.8×` wider SE):** Multi-ten-thousand-token tool outputs entering on slightly different steps expand per-case `T_U − T_S` SD by `6.74×` (`on`) and `4.25×` (`off`), widening the bootstrap SD of `%` saving by `~2.8×` and pulling `@ p=0.05` to `+7.0%` (`on`) and `+5.7%` (`off`).
3. **Why `Summary` + `Thresholds` toggle is optimal:**
   - Keeps the exact 4-column (`colspan="4"`) previous-style geometry with zero extra width.
   - Pairs cohort `%` `Save` directly with `Tok/case` (`+21.9k` `on`, `+10.0k` `off`), `@ p=0.05` (which already encodes whether saving clears any cutoff $\tau$ at $\alpha = 0.05$), and `p (>0%)` (also resolving the false `1.000 | 1.000 | 1.000` wall on compact single-turn sets where `2%–4%` savings are highly significant).
   - Uses cohort-sum sign-flip permutation rather than a case-level binomial sign test, avoiding a sign-test failure mode where an editor saves small amounts on most cases while increasing total billed tokens (e.g., `off | memory_kv | SX vs U`: `105/155` cases saved, sign-test $p = 5.9\times 10^{-6}$, yet net cohort spend is **`Save = -7.6%`**, `p_perm(>0%) = 0.925`).
   - Preserves one-click backward compatibility via **`Token view: Summary | Thresholds`**, restoring `10% | 15% | 20% | @ p=0.05` in place on both `Results` and `S vs X`.
