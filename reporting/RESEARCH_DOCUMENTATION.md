# Research Documentation — Controlled Tool-Description Compression Study (14-Set BFCL v4 Thinking-On & Thinking-Off)

- **Settlement Status:** `official_settlement: false` (cleaned reporting package; **not** official settlement under Evaluation Protocol v1.1 and **not** a READY claim)
- **Reporting Dashboard:** [`reporting/dashboard.html`](dashboard.html) (`SHA-256: 7425d66cf8c6bf13861a2da53396f459a632a66be4882e4f3d8007dc18f0d179`)
- **Canonical Per-Case Data:**
  - [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) (`SHA-256: 90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`)
  - [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) (`SHA-256: 0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6`)
  - [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) (`SHA-256: ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db`)

---

## 1. Study Objective & Experimental Arms

This study evaluates whether deterministic, description-only compression of native function-calling tool schemas reduces provider-billed token usage without degrading task accuracy across single-turn, multi-turn, and agentic-memory tool-use benchmarks in the Berkeley Function Calling Leaderboard (BFCL v4), under two reasoning regimes of the same model endpoint (`deepseek-flash`):

- **`thinking-on`**: Model reasoning enabled (`"thinking": {"type": "enabled"}`).
- **`thinking-off`**: Model reasoning disabled (`"thinking": {"type": "disabled"}`).

Every scoring case in each thinking mode is evaluated under **four experimental arms**, with **`U` as the control**:

| Arm | Role | Definition | Scope of Reporting Comparisons |
|---|---|---|---|
| **`U`** | **Control** | Unmodified BFCL v4 tool definitions. | All `14` scoring sets (`3,127` cases/mode). |
| **`S`** | **Single-tool editor** | Compresses each tool description independently, one tool at a time, with no cross-tool cues. | All `14` scoring sets (`S vs U` on the `Token save` and `Accuracy` dashboards). |
| **`X`** | **Contrast-cue editor** | Leaves descriptions unedited except for appending at most one short disambiguating contrast cue when a lexical-neighbour trigger fires. | Evaluated across all `14` sets; columns always shown and reported numerically **only** on `memory_kv` and `memory_vector` (where `X` fires on `100%` of cases) and masked `NA` on the remaining `12` sets (`0%–2.2%` firing). |
| **`SX`** | **Combined (`S` then `X`)** | Applies single-tool compression `S` first, then appends the same contrast cue `X`. | Evaluated across all `14` sets; columns always shown and reported numerically **only** on `memory_kv` and `memory_vector` (`SX vs U`) and masked `NA` on the remaining `12` sets. |

---

## 2. The 14 BFCL v4 Scoring Sets & Complete Cohort

The benchmark catalog contains **14 scoring sets** totaling **3,127 scoring cases per thinking mode** (`6,254` per-case rows across both modes; `25,016` arm-case scoring slots). Following selective offline-scored completion of the 31 initially skipped `thinking-off` scoring slots (`retry39-live`), **all `25,016 / 25,016` scoring slots are finished (`0` unfinished slots)**:

| Group | Catalog Order & Set Name | Scoring Cases (`n`) | `S` Edited Tools (`s_changed`) | `X` Contrast Cue Present (`x_cue_present`) | `X` / `SX` UI Display Rule |
|---|---|---:|---:|---:|---|
| **Single-turn (non-live)** | 1. `multiple` | `200` | `200 / 200` (`100%`) | `4 / 200` (`2.0%`) | Masked diagonal `NA` |
| **Single-turn (non-live)** | 2. `parallel_multiple` | `200` | `200 / 200` (`100%`) | `3 / 200` (`1.5%`) | Masked diagonal `NA` |
| **Single-turn (live)** | 3. `live_multiple` | `1,053` | `1,053 / 1,053` (`100%`) | `13 / 1,053` (`1.2%`) | Masked diagonal `NA` |
| **Single-turn (live)** | 4. `live_parallel` *(low-power tiny N)* | `2` | `2 / 2` (`100%`) | `0 / 2` (`0.0%`) | Masked diagonal `NA` |
| **Single-turn (live)** | 5. `live_parallel_multiple` | `24` | `24 / 24` (`100%`) | `0 / 24` (`0.0%`) | Masked diagonal `NA` |
| **Single-turn (live)** | 6. `live_irrelevance` | `372` | `372 / 372` (`100%`) | `8 / 372` (`2.2%`) | Masked diagonal `NA` |
| **Single-turn (live)** | 7. `live_relevance` *(low-power tiny N)* | `11` | `11 / 11` (`100%`) | `0 / 11` (`0.0%`) | Masked diagonal `NA` |
| **Multi-turn** | 8. `multi_turn_base` | `200` | `200 / 200` (`100%`) | `0 / 200` (`0.0%`) | Masked diagonal `NA` |
| **Multi-turn** | 9. `multi_turn_miss_func` | `200` | `200 / 200` (`100%`) | `0 / 200` (`0.0%`) | Masked diagonal `NA` |
| **Multi-turn** | 10. `multi_turn_miss_param` | `200` | `200 / 200` (`100%`) | `0 / 200` (`0.0%`) | Masked diagonal `NA` |
| **Multi-turn** | 11. `multi_turn_long_context` | `200` | `200 / 200` (`100%`) | `0 / 200` (`0.0%`) | Masked diagonal `NA` |
| **Agentic memory** | 12. `memory_kv` | `155` | `155 / 155` (`100%`) | **`155 / 155` (`100%`)** | **Numeric (`Token save`, `Accuracy`)** |
| **Agentic memory** | 13. `memory_vector` | `155` | `155 / 155` (`100%`) | **`155 / 155` (`100%`)** | **Numeric (`Token save`, `Accuracy`)** |
| **Agentic memory** | 14. `memory_rec_sum` | `155` | `155 / 155` (`100%`) | `0 / 155` (`0.0%`) | Masked diagonal `NA` |
| **Total Cohort** | **All 14 scoring sets** | **`3,127` / mode** | **`3,127 / 3,127` (`100%`)** | **`338 / 3,127` (`10.8%`)** | **`2` full-X sets numeric; `12` sets `NA`** |

**Prerequisite exclusion rule:** The agentic memory benchmarks run `111` non-scoring prerequisite trajectories (`*_prereq_*`, `888` arm-mode slots) solely to populate persistent memory snapshots prior to the `155` scored evaluation queries per memory set. Prerequisites are evaluation setup, **not** scoring cases, and are strictly excluded (`0` rows, `0` tokens) from all per-case result tables and statistical tests.

---

## 3. Locked Measurement & Comparison Principles

1. **Exact tokens, never USD cost or cache-discounted tokens:**
   - Every token metric counts exact integer provider-billed tokens (`prompt_tokens`, `reasoning_tokens`, and `output_tokens`).
   - Provider prefix-cache hits (`prompt_cache_hit_tokens`) are **not** discounted, and USD spend is **not** used as an outcome metric. Under DeepSeek's rate card, cache misses cost `50×` cache hits and peak-hour windows cost `2×` off-peak rates; discounting cache hits or comparing USD introduces execution-order prefix-warming artifacts and time-of-day confounding across arms.
2. **Succeeded-run token counting only (failed trials excluded):**
   - Token usage for every scored `(thinking_mode, case_id, arm)` slot counts **only the single succeeded session** whose step-by-step `(prompt_tokens, output_tokens)` sequence produced the scored BFCL result.
   - Earlier interrupted, timed-out, or skipped sessions prior to `--resume` or selective retry are an **evaluation procedure**, not a study result. Their partial bills are never added to scored token columns and are never presented as study results.
3. **Token component decomposition (no double-counting of reasoning):**
   - **Input (`input_tokens`)** $= \texttt{prompt\_tokens}$.
   - **Reasoning (`reasoning_tokens`)** $= \texttt{reasoning\_tokens}$ from the succeeded session (`0` across all `thinking-off` runs because thinking was disabled; omitted `null` fields verified equivalent to `0`).
   - **Sole output (`sole_output_tokens`)** $= \texttt{output\_tokens} - \texttt{reasoning\_tokens}$.
   - **Consolidated output (`consolidated_output_tokens`)** $= \texttt{output\_tokens} = \text{Sole output} + \text{Reasoning}$.
   - **Total (`total_tokens`)** $= \text{Input} + \text{Consolidated output} = \texttt{prompt\_tokens} + \texttt{output\_tokens}$. Because `reasoning_tokens` is already billed inside `output_tokens`, it is never added a second time.
4. **Same-ground rule:**
   - Every hypothesis test and p-value compares the **exact same ordered `case_id` vector** on all compared arms, within the **same `thinking_mode`** (`thinking-on` and `thinking-off` are never mixed in one p-value), under the **same `pairing_rule`**. Because `0` unfinished scoring slots exist on the canonical CSV, `both_finished` and `all_ids` evaluate on the exact same `n = n_total` cases on every set in both modes.

---

## 4. Hypotheses Tested

1. **Accuracy vs. Control `U` (`Results → Accuracy` — `Comparison vs control`):**
   - **Hypotheses:** $H_0$: no difference in accuracy between editor arm $A \in \{\text{S}, \text{X}, \text{SX}\}$ and control `U`; $H_1$: difference in accuracy ($P(Y_A = 1) \ne P(Y_U = 1)$).
   - **Test:** Two-tailed exact binomial McNemar test on discordant pairs, decision level $p = 0.05$ (`U, S, X, SX` raw accuracy and `S vs U, X vs U, SX vs U` comparisons shown side-by-side without hiding `X` or `SX`; statement shown on the `Comparison vs control` heading and in its information tooltip).
2. **Token Save & Output Token Use vs. Control `U` (`Results → Token save`):**
   - **Raw token use (`U, S, X, SX`):** Displays exact succeeded-run set sums per arm across four columns — `Input`, and visually grouped `Output` (`Reasoning`, `Out (excl. reas.)`, and `Cons. out`), omitting `Total` from raw-token columns.
   - **One unified hypothesis section per editor comparison (`S vs U`, `X vs U`, `SX vs U`), formatted like raw token use (`Input` on the left, visually grouped `Output` on the right, paired on `both_finished` identical `case_id`s at decision level $p = 0.05$):**
     - **`Input` tokens (`5` columns on the left — `0% | 10% | 15% | 20% | @ p=0.05`, one-tailed):**
       - Hypotheses: $H_0$: no token save; $H_1$: token save on exact `input_tokens` ($\text{Save}_{A \text{ vs } U} = 1 - \sum_{i=1}^n \text{Input}_{A,i} / \sum_{i=1}^n \text{Input}_{U,i}$).
       - `0%`: One-tailed paired within-case sign-flip permutation p-value for $H_1: \text{Save} > 0\%$.
       - `10%`, `15%`, `20%`: One-tailed paired case-bootstrap p-values for $H_1: \text{Save} > \tau$ ($\tau \in \{10\%, 15\%, 20\%\}$) on exact `input_tokens` (green for $p < 0.05$; zero `Pre-payload` mixing).
       - `@ p=0.05`: One-tailed 95% lower case-bootstrap confidence bound on cohort `%` input saving.
     - **`Output` token components (`3` visually grouped columns on the right — `Reasoning`, `Out (excl. reas.)`, `Cons. out`, two-tailed):**
       - Hypotheses: $H_0$: token use is the same; $H_1$: token use is not the same.
       - One two-tailed paired within-case sign-flip p-value per set for each output component (`|new_U − new_A| ≥ |ΣU − ΣA|` using the same sign-flip machinery and SHA-256 seeds extended to two sides, decision level $p = 0.05$; full table in [`DASHBOARD_PERSPECTIVES_AUDIT.md`](DASHBOARD_PERSPECTIVES_AUDIT.md)).
       - **Zero-control-sum `NA` rule:** On `thinking-off` `Reasoning`, $\sum \text{reasoning}_U = 0$ on every set; all `thinking-off` `Reasoning` test cells are marked `NA` with zero invented p-values.
3. **All-Cases `n`-Weighted Summary Row (`Results → Token save` & `Results → Accuracy`):**
   - Both views include an `All cases` summary row below the 14 sets, weighting by set `n` and excluding `NA` cells (`14` sets / `n = 3,127` for `U` and `S`; `2` defined sets `memory_kv` + `memory_vector` / `n = 310` for `X` and `SX`, labeled visibly inside each cell). Raw accuracy and raw token-use summary cells equal the pooled values across included cases; p-value and `@ p=0.05` summary cells display descriptive `n`-weighted averages of the defined set-level values (labeled as `n`-weighted averages, not new pooled hypothesis tests; diagonal `NA` where `0` sets are defined, as on `thinking-off` `Reasoning`). See [`INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md) for the review of set-level input-save patterns.
4. **Retained Non-Displayed Packet Records (`Total tokens`, `Pre-payload`, `Independence`, and `S vs X`):**
   - `Overview`, `Exploratory analysis → Independence`, `S vs X`, and separate `Total tokens` test blocks are not shown in dashboard navigation or views; their underlying records remain preserved in `#packet` and the derived statistical tables in `raw-data/`.

---

## 5. Reported Results

### 5.1 Cohort-Wide Succeeded-Run Token Component Totals (`12,508` Slots per Mode)

| Thinking Mode | Scored Slots (`Unfinished`) | Billed Requests (`bills`) | Sum Input (`prompt_tokens`) | Sum Reasoning (`reasoning_tokens`) | Sum Sole Output (`out − reas`) | Sum Consolidated Output (`output_tokens`) | Sum Total (`in + cons. out`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`thinking-on`** | `12,508` (`0`) | `53,973` | `319,646,570` | `5,657,419` | `5,672,083` | `11,329,502` | **`330,976,072`** |
| **`thinking-off`** | `12,508` (`0`) | `47,190` | `214,986,796` | `0` | `4,875,752` | `4,875,752` | **`219,862,548`** |

In both modes, `Sum Sole Output + Sum Reasoning == Sum Consolidated Output` and `Sum Input + Sum Consolidated Output == Sum Total`.

### 5.2 `Results` — Primary `S vs U` Comparison Across All 14 Sets (`thinking-on` & `thinking-off`)

| Set (`n`) | `on` Acc `U → S` (McNemar `p`) | `on` Total `Save \| Tok/case \| @p=0.05 \| p(>0%)` | `on` `Pre-payload` `@p=0.05` (`10/15/20% p`) | `off` Acc `U → S` (McNemar `p`) | `off` Total `Save \| Tok/case \| @p=0.05 \| p(>0%)` | `off` `Pre-payload` `@p=0.05` (`10/15/20% p`) |
|---|---:|---:|---:|---:|---:|---:|
| `multiple` (`200`) | `92.5% → 93.0%` (`1.000`) | `+3.9% \| +30 \| +3.2% \| <0.0001` | `+4.1%` (`1.000`) | `93.5% → 93.0%` (`1.000`) | `+4.0% \| +29 \| +3.8% \| <0.0001` | `+4.2%` (`1.000`) |
| `parallel_multiple` (`200`) | `81.5% → 84.0%` (`0.302`) | `+2.3% \| +22 \| +0.8% \| 0.004` | `+3.5%` (`1.000`) | `87.5% → 88.0%` (`1.000`) | `+2.9% \| +25 \| +2.7% \| <0.0001` | `+3.7%` (`1.000`) |
| `live_multiple` (`1053`) | `75.5% → 76.1%` (`0.576`) | `+2.8% \| +39 \| +2.2% \| <0.0001` | `+3.1%` (`1.000`) | `77.6% → 77.0%` (`0.362`) | `+3.0% \| +38 \| +2.9% \| <0.0001` | `+3.1%` (`1.000`) |
| `live_parallel` (`2`) | `100.0% → 100.0%` (`1.000`) | `+0.1% \| +1 \| -0.9% \| 0.500` | `+2.1%` (`1.000`) | `100.0% → 100.0%` (`1.000`) | `+1.8% \| +11 \| +1.6% \| 0.250` | `+2.2%` (`1.000`) |
| `live_parallel_multiple` (`24`) | `70.8% → 66.7%` (`1.000`) | `+2.6% \| +34 \| +1.7% \| <0.0001` | `+3.2%` (`1.000`) | `70.8% → 75.0%` (`1.000`) | `+3.0% \| +38 \| +2.6% \| <0.0001` | `+3.3%` (`1.000`) |
| `live_irrelevance` (`372`) | `76.6% → 75.5%` (`0.388`) | `+2.0% \| +29 \| +0.6% \| 0.004` | `+3.4%` (`1.000`) | `79.6% → 79.3%` (`1.000`) | `+3.5% \| +45 \| +3.2% \| <0.0001` | `+3.4%` (`1.000`) |
| `live_relevance` (`11`) | `63.6% → 72.7%` (`1.000`) | `+1.5% \| +22 \| -4.2% \| 0.375` | `+2.4%` (`1.000`) | `81.8% → 72.7%` (`1.000`) | `+3.0% \| +39 \| +2.3% \| 0.0005` | `+2.4%` (`1.000`) |
| **`multi_turn_base`** (`200`) | `63.0% → 59.5%` (`0.360`) | **`+22.5% \| +14.2k \| +20.3% \| <0.0001`** | **`+27.7%` (`<0.0001` all)** | `68.5% → 67.0%` (`0.701`) | **`+23.2% \| +11.2k \| +21.9% \| <0.0001`** | **`+27.0%` (`<0.0001` all)** |
| **`multi_turn_miss_func`** (`200`) | `51.5% → 48.5%` (`0.461`) | **`+19.3% \| +19.4k \| +14.4% \| <0.0001`** | **`+27.0%` (`<0.0001` all)** | `50.5% → 50.0%` (`1.000`) | **`+21.8% \| +13.8k \| +19.2% \| <0.0001`** | **`+25.9%` (`<0.0001` all)** |
| **`multi_turn_miss_param`** (`200`) | `47.5% → 47.0%` (`1.000`) | **`+18.9% \| +14.9k \| +16.1% \| <0.0001`** | **`+25.9%` (`<0.0001` all)** | `48.0% → 50.5%` (`0.424`) | **`+21.8% \| +12.6k \| +20.2% \| <0.0001`** | **`+25.9%` (`<0.0001` all)** |
| **`multi_turn_long_context`** (`200`) | `57.5% → 54.5%` (`0.451`) | **`+13.3% \| +21.9k \| +7.1% \| 0.0002`** | **`+25.8%` (`<0.0001` all)** | `61.0% → 57.0%` (`0.169`) | **`+9.6% \| +10.1k \| +6.0% \| <0.0001`** | **`+26.2%` (`<0.0001` all)** |
| `memory_kv` (`155`) | `77.4% → 74.2%` (`0.473`) | `+12.7% \| +1.5k \| +3.7% \| 0.012` | `+10.4%` (`0.040\|0.330\|0.836`) | `45.2% → 34.8%` (**`0.029`**) | `+16.3% \| +923 \| +6.8% \| 0.003` | `+12.0%` (`0.021\|0.154\|0.538`) |
| `memory_vector` (`155`) | `79.4% → 78.1%` (`0.856`) | `+40.2% \| +5.3k \| +2.0% \| 0.053` | `+7.4%` (`0.132\|0.485\|0.871`) | `49.7% → 58.1%` (`0.066`) | `+16.9% \| +699 \| +10.8% \| <0.0001` | `+13.6%` (`0.001\|0.133\|0.822`) |
| `memory_rec_sum` (`155`) | `80.0% → 79.4%` (`1.000`) | `+4.4% \| +292 \| -12.5% \| 0.328` | `-14.6%` (`0.936\|0.989\|0.999`) | `65.2% → 68.4%` (`0.500`) | `-31.8% \| -1.4k \| -69.3% \| 0.999` | `-50.3%` (`1.000` all) |

### 5.3 `X`, `SX`, `Independence`, and `S vs X` Results on `memory_kv` and `memory_vector` (`n = 155`)

1. **`X vs U` and `SX vs U` (`Results`):**
   - `thinking-on | memory_kv`: `X` accuracy `79.4%` ($p = 0.736$), total token save `-2.7%` (`-317`/case, $p = 0.650$); `SX` accuracy `78.1%` ($p = 1.000$), total token save `+6.4%` (`+749`/case, $p = 0.110$).
   - `thinking-on | memory_vector`: `X` accuracy `83.9%` ($p = 0.210$), total token save `+30.3%` (`+4.0k`/case, `@ p=0.05 = -14.6%`, $p = 0.269$); `SX` accuracy `84.5%` ($p = 0.169$), total token save `+22.5%` (`+3.0k`/case, `@ p=0.05 = -26.1%`, $p = 0.383$).
   - `thinking-off | memory_kv`: `X` accuracy `52.9%` vs `U` `45.2%` ($p = 0.081$), total token save `-42.5%` (`-2.4k`/case, $p = 1.000$); `SX` accuracy `52.3%` ($p = 0.126$), total token save `-7.6%` (`-429`/case, $p = 0.925$).
   - `thinking-off | memory_vector`: `X` accuracy `49.7%` ($p = 1.000$), total token save `-11.8%` (`-487`/case, $p = 0.980$); `SX` accuracy `52.9%` ($p = 0.542$), total token save **`+19.8%` (`+815`/case, `@ p=0.05 = +13.6%`, $p < 0.0001$)**.
2. **4-Arm Multiplicative `Independence` ($H_0: \text{S} \times \text{X} = \text{SX}$, gate $p = 0.05$):**
   - **Accuracy:** Retained on all 4 cells (`on | memory_kv` $p = 0.435$, `on | memory_vector` $p = 0.702$, `off | memory_kv` $p = 0.053$, `off | memory_vector` $p = 0.517$).
   - **Total tokens:** Retained on `on | memory_kv` ($p = 0.629$), `on | memory_vector` ($p = 0.057$), and `off | memory_kv` ($p = 0.192$); rejected narrowly on `off | memory_vector` ($p = 0.046$, observed `SX` save `+19.8%` vs. multiplicative prediction `+6.6%`; `Input`-only independence is $p = 0.053$, sitting within Monte Carlo SE `~0.0032` of `0.05`).
   - **Token components:** Retained across all defined component cells (`14 / 14` defined cells have $p \ge 0.051$; `2` `thinking-off` `Reasoning` cells are `NA`).
3. **Direct `S vs X` (`S` compared against `X`):**
   - **Accuracy:** No significant difference on `on | memory_kv` (`74.2%` vs `79.4%`, $p = 0.256$), `on | memory_vector` (`78.1%` vs `83.9%`, $p = 0.150$), or `off | memory_vector` (`58.1%` vs `49.7%`, $p = 0.080$); `X` exceeds `S` on `off | memory_kv` (`34.8%` vs `52.9%`, McNemar $p = 0.0005$).
   - **Total tokens:** `S` saves significantly over `X` on `on | memory_kv` (`+14.9%`, `+1.8k`/case, `@ p=0.05 = +5.9%`, $p = 0.004$), `off | memory_kv` (`+41.3%`, `+3.3k`/case, `@ p=0.05 = +33.6%`, $p < 0.0001$), and `off | memory_vector` (`+25.7%`, `+1.2k`/case, `@ p=0.05 = +19.2%`, $p < 0.0001$), while `on | memory_vector` is non-significant (`+14.1%`, `+1.3k`/case, `@ p=0.05 = -3.7%`, $p = 0.100$).

### 5.4 Key Synthesis & Methodological Caveats

1. **Where savings originate (component split):** Across all multi-turn and single-turn sets, `99%–100%+` of net total-token savings originate in **`Input` (`prompt_tokens`)** compression (`+13.6%` to `+23.7%` on multi-turn sets; `+2.1%` to `+4.5%` on single-turn sets), while `Reasoning`, `Sole output`, and `Consolidated output` remain statistically indistinguishable from control `U` on almost every contrast (full component tables in [`REAUDIT_REPORT.md`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md) §7).
2. **Long-context denominator dilution:** On `multi_turn_long_context`, Turn-0 Step-0 tool-schema compression saves the exact same `217,274` initial prompt tokens across the 200 scenarios as `multi_turn_base` (`~27.7%–27.9%` pre-payload saving), and full-run savings reach `+21.9k` tok/case (`on`, $p = 0.0002$) and `+10.1k` tok/case (`off`, $p < 0.0001$). Unadjusted `Total tokens` percentage thresholds (`10% / 15% / 20%`) look non-significant only because multi-tens-of-thousands-of-token tool-return dumps injected at `step >= 1` inflate control `U` total tokens by `2.61×` (`on`) and `2.19×` (`off`) and widen per-case variance.
3. **Outlier & state-carryover notes on agentic memory:**
   - `thinking-on | memory_vector` `S vs U` (`+40.2%` point save vs. `+2.0%` `@ p=0.05`, sign-flip $p = 0.053`) is driven by one heavy-tailed control trajectory (`memory_vector_98-student-18`, `645k` tokens); use the `@ p=0.05` lower bound (`+2.0%`) and permutation p-value (`0.053`) rather than the `40.2%` point ratio.
   - `thinking-off | memory_rec_sum` `S vs U` (`-31.8%`) reflects shared prerequisite recursive-summary length carryover across the `30` customer queries plus one 21-bill runaway loop on `memory_rec_sum_14-customer-14` (`132,391` vs. `2,420` tokens).
   - Tiny-sample sets (`live_parallel` $N=2$, `live_relevance` $N=11$) have minimal statistical power, and unadjusted per-set p-values should be interpreted with multiplicity across the 36 unmasked pairwise contrasts in mind.
