# Statistical Methods & Presentation Design (`METHODS.md`)

Status: `official_settlement = false` (unofficial consolidation; do not claim official or READY results).  
Canonical source: `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`  
(`6,254` rows = `3,127` scoring cases × `2` thinking modes across `14` sets; SHA-256 `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`; mirrored identically to `studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/per_case_accuracy_tokens.csv`).  
Companion Step-0 pre-payload prompt table: `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` (SHA-256 `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6`).  
Rebuilt previous-style dashboard: `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` (SHA-256 `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd`).  
*(Pre-recovery mixed-token and pre-retry intermediaries are archived exclusively on reference-only local branch `agy/reference-mixed-token-intermediaries-2026-12-12` and are not presented on this reporting branch.)*

---

## 1. Same-Ground & Succeeded-Run Rules (Mandatory Invariants)

Every displayed p-value, point difference, and confidence bound enforces four invariants simultaneously:

1. **Same thinking mode:** Both (or all four) compared arms are evaluated under the same `thinking_mode` (`thinking-on` or `thinking-off`). No test mixes `on` and `off`.
2. **Same scoring `case_id` set:** Compared arms are subsetted to the exact same ordered vector of scoring `case_id`s before computing numerators, denominators, discordant counts, permutations, or bootstrap resamples (`assert ids_A == ids_B`). Marginal totals over unequal finished sets are never compared.
3. **Same pairing rule:** Both arms in any comparison are evaluated under one explicit `pairing_rule` (`both_finished` or `all_ids`).
4. **Succeeded-run tokens only (`Blocker B1` resolved):** Failed or interrupted trials are evaluation procedure, not study results, and never enter scored token columns. For every finished `(thinking_mode, case_id, arm)` scoring slot (`25,016 / 25,016`), `build_case_table.py` binds strictly to the single `(source, session)` in `bills.jsonl` whose step-by-step `(prompt_tokens, output_tokens)` sequence matches the scored `BFCL_v4_<category>_result.json` `(input_token_count, output_token_count)` sequence 100% identically (`total_tokens = prompt_tokens + output_tokens`; zero USD conversion; zero cache-hit discounting).

**Prerequisites excluded:** Non-scoring prerequisite chain steps (`*_prereq_*`, `111` cases/mode = `888` slots total, including multi-session `on | memory_kv_prereq_22-student-0 | X` and `off | memory_rec_sum_prereq_2-customer-2 | U`) are excluded from all 14 scoring sets (`0` rows and `0` tokens in `per_case_accuracy_tokens.csv`).

**Finished-slot accounting (`0` unfinished scoring slots across both modes):**
- `thinking-on`: `3,127 / 3,127` finished on `U`, `S`, `X`, `SX` (`12,508 / 12,508` slots).
- `thinking-off`: `3,127 / 3,127` finished on `U`, `S`, `X`, `SX` (`12,508 / 12,508` slots), incorporating the 31 scored `retry39-live` slots (`30` `U` customer cases on `memory_rec_sum` with `74,493` prompt + `2,455` output = `76,948` total tokens across `33` bills → `101 / 155 = 65.2%`; `1` `SX` case `multi_turn_miss_func_178` with `66,195` prompt + `2,705` output = `68,900` total tokens across `13` bills → `100 / 200 = 50.0%`) and succeeded-session recovery on the 3 baseline multi-session `thinking-off` slots (`multi_turn_miss_param_178` `SX` session 7 = `71,606 / 15`; `multi_turn_long_context_67` `SX` session 8 = `104,328 / 13`; `multi_turn_long_context_69` `S` session 9 = `77,096 / 11`).
- Across all 14 scoring sets in both modes (`25,016 / 25,016` finished slots), `all_ids` and `both_finished` evaluate on the identical `case_id` vectors and yield identical statistics.

---

## 2. Pairing Rules & UI Enforcement

| Metric Family | Allowed Pairing Rules | Default (`Auto`) | Behavior Across All 14 Sets (`0` Unfinished Slots) |
|---|---|---|---|
| **Raw accuracy** (`Results`, `S vs X`) | `all_ids`, `both_finished` | `on → all_ids`; `off → both_finished` | Both `both_finished` and `all_ids` pair on all `n_total` shared scoring `case_id`s per set. |
| **Accuracy hypothesis** (`Results`, `S vs X`) | `all_ids`, `both_finished` | Matches `Raw accuracy` | Two-sided exact paired McNemar on all `n_total` shared scoring `case_id`s (unadjusted per-set $\alpha = 0.05$). |
| **Token-save** (`Results`, `S vs X`) | `both_finished` only | `both_finished` | Pairs on all `n_total` both-finished `case_id`s (`n_tok == n_acc`) using succeeded-run tokens only. |
| **Independence** (`memory_kv`, `memory_vector`) | Tokens: 4-arm `both_finished`; Accuracy: 4-arm `all_ids` or `both_finished` | `on → all_ids`; `off → both_finished` | All 4 arms finished `155 / 155` (`0` skips) in both modes (`n = 155`, canonical RNG key). |

---

## 3. Estimators, Collision-Free PRNG & Hypothesis Tests

All resampling uses collision-free length-prefixed `hashlib.sha256` 32-bit seeding (`SEED = 20261204`, resolving `NB1` so `"perm"` and `"boot"` never share seeds) with $B = 10{,}000$ replicates (`262` distinct active streams, `0` collisions).

### 3.1 Accuracy (`Results` and `S vs X`)
- **Point accuracy:** $\widehat{\text{acc}}_A = \frac{1}{n}\sum_{i \in \mathcal{C}_{AB}} Y_{A,i}$ on shared cases $\mathcal{C}_{AB}$.
- **Two-sided hypothesis ($H_0: \text{acc}_A = \text{acc}_B$):** Exact two-sided paired McNemar binomial test on discordant counts $b = \#\{Y_A = 1, Y_B = 0\}$ and $c = \#\{Y_A = 0, Y_B = 1\}$.

### 3.2 Token Saving (`Results`: `editor vs U`; `S vs X`: `S vs X`)
- **Cohort ratio-of-sums estimand (`Save`):** Using succeeded-run `total_tokens` ($T_{\text{arm},i} = \texttt{prompt\_tokens}_{\text{arm},i} + \texttt{output\_tokens}_{\text{arm},i}$) over shared cases $\mathcal{C}_{AB}$:
  $$\widehat{\text{Save}}_{A \text{ vs } B} = 1 - \frac{\sum_{i \in \mathcal{C}_{AB}} T_{A,i}}{\sum_{i \in \mathcal{C}_{AB}} T_{B,i}}, \qquad \widehat{\text{Tok/case}}_{A \text{ vs } B} = \frac{1}{n}\sum_{i \in \mathcal{C}_{AB}} (T_{B,i} - T_{A,i}).$$
- **One-sided sign-flip permutation test (`p (>0%)`, $H_1: \text{Save} > 0\%$):** Exact enumeration over $2^n$ sign flips for $n \le 16$; Monte Carlo ($B = 10{,}000$, key `("perm", f"{mode}|{scope}|{A}|{B}")`) for $n > 16$.
- **One-sided 95% lower bootstrap bound (`@ p=0.05`):** 5th percentile of $B = 10{,}000$ paired case-level bootstrap resamples (key `("boot", f"{mode}|{scope}|{A}|{B}")`). Per locked presentation design (`P1`), `@ p=0.05` and `p (>0%)` are displayed side by side in `Summary`.
- **Thresholds view (`10% | 15% | 20% | @ p=0.05`):**
  - **Default `Threshold basis: Pre-payload` (`bills × Step-0 prompt`):** Evaluates $1 - \sum (B_{A,i} P_{A,i}(0,0)) / \sum (B_{B,i} P_{B,i}(0,0))$ over $B = 10{,}000$ paired case-level bootstrap draws (`("boot_pre", key)`), using exact provider-billed `(turn=0, step=0)` `prompt_tokens` multiplied by succeeded-run `bills` (`0` invented component tokens; avoids treating payload-inflated `multi_turn_long_context` totals as the threshold base).
  - **Secondary toggle `Threshold basis: Total tokens`:** Evaluates unadjusted `total_tokens` against `10% / 15% / 20%` (`("boot", key)`).

### 3.3 Multiplicative Independence (`memory_kv` and `memory_vector` only)
- **Tokens ($H_0: T_{SX}/T_U = (T_S/T_U)(T_X/T_U)$)** and **Accuracy ($H_0: \text{acc}_{SX}\cdot\text{acc}_U = \text{acc}_S\cdot\text{acc}_X$):** Two-sided 4-arm paired case bootstrap ($B = 10{,}000$, decision gate $\alpha = 0.05$ unchanged). Note (`NB4`): borderline Monte Carlo cells near `0.05` (such as `on | memory_vector` token independence at `p = 0.057`, previously `0.0498` under legacy character-sum seeding, $\text{SE}_{\text{MC}} \approx 0.0022$) sit on the `0.05` boundary within Monte Carlo sampling variability.

---

## 4. Long-Context Dilution & Methodological Notes

| `S vs U` (`n = 200` both-finished, succeeded-run tokens) | `on`: `multi_turn_base` | `on`: `multi_turn_long_context` | `off`: `multi_turn_base` | `off`: `multi_turn_long_context` |
|---|---:|---:|---:|---:|
| Control `U` total tokens (`tok/case`) | `12.61M` (`63.0k`) | **`32.89M` (`164.5k`, `2.61×`)** | `9.66M` (`48.3k`) | **`21.18M` (`105.9k`, `2.19×`)** |
| Total tokens saved (`Tok/case`) | `+2.84M` (`+14.2k`) | **`+4.38M` (`+21.9k`, `1.54×`)** | `+2.24M` (`+11.2k`) | **`+2.03M` (`+10.1k`, `0.90×`)** |
| Cohort `Save` (`1 − ΣT_S / ΣT_U`) | `+22.5%` | **`+13.3%`** | `+23.2%` | **`+9.6%`** *(median case `+15.1%`)* |
| `@ p=0.05` (95% 1-sided boot LB, `Summary`) | `+20.4%` | **`+7.1%`** | `+21.9%` | **`+6.0%`** |
| Sign-flip `p (>0%)` (`Summary`) | **`<0.0001`** | **`0.0002`** | **`<0.0001`** | **`<0.0001`** |
| `Thresholds` — **`Pre-payload` (`bills × P(0,0)`)** | **`<0.0001 \| <0.0001 \| <0.0001`** (`@0.05: +27.7%`) | **`<0.0001 \| <0.0001 \| <0.0001`** (`@0.05: +25.8%`) | **`<0.0001 \| <0.0001 \| <0.0001`** (`@0.05: +27.0%`) | **`<0.0001 \| <0.0001 \| <0.0001`** (`@0.05: +26.2%`) |
| `Thresholds` — Unadjusted `Total tokens` | `<0.0001 \| <0.0001 \| 0.028` | `0.197 \| 0.684 \| 0.969` *(payload-diluted)* | `<0.0001 \| <0.0001 \| 0.0003` | `0.551 \| 0.996 \| 1.000` *(payload-diluted)* |

- **Provider telemetry note (`P2`):** Provider `bills.jsonl` reports exact aggregate `prompt_tokens` and `output_tokens` per step (including exact pre-payload `(turn=0, step=0)` `prompt_tokens` used in `Pre-payload`), but does not expose per-component `tool_schema_tokens` vs `tool_return_payload_tokens` on `step >= 1`.
- **`memory_rec_sum` interpretation note (`NB3`):** All 155 finished scoring cases are retained under same-ground pairing (`0` cases dropped). Total tokens on `memory_rec_sum` reflect authentic BFCL recursive-summary carryover from prerequisite snapshots (`customer_final.json`) and multi-step trajectory loops (such as `memory_rec_sum_14-customer-14`) alongside direct tool-schema edits.
