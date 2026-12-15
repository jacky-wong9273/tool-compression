# Research Documentation — Controlled Tool-Description Compression Study (14-Set BFCL v4 Thinking-On & Thinking-Off)

- **Settlement Status:** `official_settlement: false` (cleaned reporting package; **not** official settlement under Evaluation Protocol v1.1 and **not** a READY claim)
- **Accepted Study Report (12-Page PDF & LaTeX Source):**
  - [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf) (`SHA-256: 80a3ceb89a444b422cd7a82a1393671cd459a8abd65ad23daa9b829809258d14`)
  - [`reporting/report/tool-compression-report.tex`](report/tool-compression-report.tex) (`SHA-256: e25fb9a9dda36a6425e835e89d30c48c0de059db9ed08e2101d9ceaf87d14a8b`; offline scratch compilation in [`reporting/HOW_TO_REPRODUCE.md`](HOW_TO_REPRODUCE.md) §4 Step 6)
- **Reporting Dashboard:** [`reporting/dashboard.html`](dashboard.html) (`SHA-256: 485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`)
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
| **`S`** | **Compression editor (`s-rules-2026-11-27`)** | Traverses each request's tool list sequentially one target tool at a time (removing schema-guaranteed/framing prose and deduplicating verbatim prefix suite preambles, membership sentences, and language hints) without inspecting sibling tool names, schemas, or contrast axes (no cross-tool contrast cues). | All `14` scoring sets (`S vs U` on the `Token save` and `Accuracy` dashboards and report Tables 2–5). |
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
| **Single-turn (live)** | 4. `live_parallel` *(`n < 30`, grayed out)* | `2` | `2 / 2` (`100%`) | `0 / 2` (`0.0%`) | Masked diagonal `NA` |
| **Single-turn (live)** | 5. `live_parallel_multiple` *(`n < 30`, grayed out)* | `24` | `24 / 24` (`100%`) | `0 / 24` (`0.0%`) | Masked diagonal `NA` |
| **Single-turn (live)** | 6. `live_irrelevance` | `372` | `372 / 372` (`100%`) | `8 / 372` (`2.2%`) | Masked diagonal `NA` |
| **Single-turn (live)** | 7. `live_relevance` *(`n < 30`, grayed out)* | `11` | `11 / 11` (`100%`) | `0 / 11` (`0.0%`) | Masked diagonal `NA` |
| **Multi-turn** | 8. `multi_turn_base` | `200` | `200 / 200` (`100%`) | `0 / 200` (`0.0%`) | Masked diagonal `NA` |
| **Multi-turn** | 9. `multi_turn_miss_func` | `200` | `200 / 200` (`100%`) | `0 / 200` (`0.0%`) | Masked diagonal `NA` |
| **Multi-turn** | 10. `multi_turn_miss_param` | `200` | `200 / 200` (`100%`) | `0 / 200` (`0.0%`) | Masked diagonal `NA` |
| **Multi-turn** | 11. `multi_turn_long_context` | `200` | `200 / 200` (`100%`) | `0 / 200` (`0.0%`) | Masked diagonal `NA` |
| **Agentic memory** | 12. `memory_kv` | `155` | `155 / 155` (`100%`) | **`155 / 155` (`100%`)** | **Numeric (`Token save`, `Accuracy`, `Independence`)** |
| **Agentic memory** | 13. `memory_vector` | `155` | `155 / 155` (`100%`) | **`155 / 155` (`100%`)** | **Numeric (`Token save`, `Accuracy`, `Independence`)** |
| **Agentic memory** | 14. `memory_rec_sum` | `155` | `155 / 155` (`100%`) | `0 / 155` (`0.0%`) | Masked diagonal `NA` |
| **Total Cohort** | **All 14 scoring sets** | **`3,127` / mode** | **`3,127 / 3,127` (`100%`)** | **`338 / 3,127` (`10.8%`)** | **`2` full-X sets numeric; `12` sets `NA`** |

**Primary vs. exploratory set partition (`n < 30`) & prerequisite exclusion rule:** Prior to experimentation (see [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf) §3.2), the 14 sets partition into **11 primary confirmatory sets (`n >= 30`, `n = 155–1,053`)** and **3 exploratory small-sample single-turn live sets (`n < 30`: `live_parallel` `n = 2`, `live_relevance` `n = 11`, and `live_parallel_multiple` `n = 24`)**, rendered with `(n = N)` labels and muted gray styling on both the dashboards and report tables. In addition, the agentic memory benchmarks run `111` non-scoring prerequisite trajectories (`*_prereq_*`, `888` arm-mode slots) solely to populate persistent memory snapshots prior to the `155` scored evaluation queries per memory set. Prerequisites are evaluation setup, **not** scoring cases, and are strictly excluded (`0` rows, `0` tokens) from all per-case result tables and statistical tests.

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
     - See [`INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md) for the review of set-level input-save patterns (`memory_rec_sum`, `live_parallel`, and `memory_vector`).
3. **Four-Arm Multiplicative Independence (`Results → Independence`, `SX = S × X`):**
   - **Single-page view toggle:** Shows either **`Token use`** (formatted like `Token save`: raw succeeded-run sums for `U, S, X, SX` and two-sided independence p-values on `Input` and grouped `Output` — `Reasoning`, `Out excl. reas.`, `Cons. out`, without a displayed Total-token test block) or **`Accuracy`** (formatted like `Accuracy`: raw accuracy for `U, S, X, SX` with multiplicative `Predicted SX` and two-sided independence p-value), one view at a time (never side by side).
   - **Hypotheses:** $H_0: (M_{SX}/M_U) = (M_S/M_U) \times (M_X/M_U)$ (equivalently $M_{SX} \cdot M_U = M_S \cdot M_X$); $H_1: (M_{SX}/M_U) \ne (M_S/M_U) \times (M_X/M_U)$ (equivalently $M_{SX} \cdot M_U \ne M_S \cdot M_X$), tested via two-sided paired 4-arm case bootstrap ($B = 10{,}000$, exact integer cross-products, `SEED = 20261204`) at decision level $p = 0.05$ (`NA` outside `memory_kv` and `memory_vector` and on `thinking-off` `Reasoning` where arm sums are `0`).
4. **Retained Non-Displayed Packet Records (`Total tokens`, `Pre-payload`, and `S vs X`):**
   - All three result views (`Token save`, `Accuracy`, `Independence`) display strictly the `14` scoring-set rows (no `All cases` summary row), with each set's scoring-case count shown beside the set name (e.g., `live_parallel (n = 2)`) and sets with `n < 30` (`live_parallel`, `live_parallel_multiple`, `live_relevance`) styled in a readable grayed-out row appearance. `Overview`, `S vs X`, and separate `Total tokens` test blocks are not shown in dashboard navigation or views; their underlying records remain preserved in `#packet` and the derived statistical tables in `raw-data/`.

---

## 5. Reported Results

### 5.1 Cohort-Wide Succeeded-Run Token Component Totals (`12,508` Slots per Mode)

| Thinking Mode | Scored Slots (`Unfinished`) | Billed Requests (`bills`) | Sum Input (`prompt_tokens`) | Sum Reasoning (`reasoning_tokens`) | Sum Sole Output (`out − reas`) | Sum Consolidated Output (`output_tokens`) | Sum Total (`in + cons. out`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`thinking-on`** | `12,508` (`0`) | `53,973` | `319,646,570` | `5,657,419` | `5,672,083` | `11,329,502` | **`330,976,072`** |
| **`thinking-off`** | `12,508` (`0`) | `47,190` | `214,986,796` | `0` | `4,875,752` | `4,875,752` | **`219,862,548`** |

In both modes, `Sum Sole Output + Sum Reasoning == Sum Consolidated Output` and `Sum Input + Sum Consolidated Output == Sum Total` *(ledger accounting totals summed across all `4` arms × `3,127` cases; all arm comparisons and hypothesis tests are evaluated strictly per set with no pooled or `n`-weighted `All cases` summary row)*.

### 5.2 `Results` — Primary `S vs U` Comparison Across All 14 Sets (`thinking-on` & `thinking-off`)

*(Note: For the displayed five-column one-tailed `Input` token-save tests [`0% | 10% | 15% | 20% | @ p=0.05`] and three-column two-tailed `Output` sign-flip tests on `reporting/dashboard.html` [`Results → Token save`] and Tables 3–4 of [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf), see [`INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md) §2.1 and [`DASHBOARD_PERSPECTIVES_AUDIT.md`](DASHBOARD_PERSPECTIVES_AUDIT.md) §5; the compact reference table below pairs exact McNemar accuracy with the retained `Total` and `Pre-payload` packet records in `studies/consolidated-2026-12-11/raw-data/`.)*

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
2. **4-Arm Multiplicative `Independence` ($H_0: (M_{SX}/M_U) = (M_S/M_U)\cdot(M_X/M_U) \iff M_{SX}\cdot M_U = M_S\cdot M_X$, two-sided, gate $p = 0.05$):**
   - **Accuracy (`Results → Independence → Accuracy`):** Retained on all 4 cells (`on | memory_kv` $p = 0.704$ [observed `78.1%` vs predicted `76.0%`], `on | memory_vector` $p = 0.666$ [`84.5%` vs `82.5%`], `off | memory_kv` $p = 0.053$ [`52.3%` vs `40.8%`], `off | memory_vector` $p = 0.481$ [`52.9%` vs `58.1%`]; see [`INDEPENDENCE_PAGE_AUDIT.md`](INDEPENDENCE_PAGE_AUDIT.md) §2.2 for exact-integer tie reconciliation vs `raw-data/independence_accuracy.csv`).
   - **Token components (`Results → Independence → Token use`):** Retained across all `14 / 14` defined component cells (`on | memory_kv`: Input `0.651`, Reasoning `0.516`, Out excl. reas. `0.361`, Cons. out `0.379`; `on | memory_vector`: Input `0.051`, Reasoning `0.071`, Out excl. reas. `0.606`, Cons. out `0.401`; `off | memory_kv`: Input `0.176`, Reasoning `NA`, Out excl. reas. `0.937`, Cons. out `0.937`; `off | memory_vector`: Input `0.053`, Reasoning `NA`, Out excl. reas. `0.090`, Cons. out `0.090`).
   - **Total tokens (retained non-displayed in `#packet` & `raw-data/independence_tokens.csv`):** Retained on `on | memory_kv` ($p = 0.629$), `on | memory_vector` ($p = 0.057$), and `off | memory_kv` ($p = 0.192$); rejected narrowly on `off | memory_vector` ($p = 0.046$, observed `SX` save `+19.8%` vs. multiplicative prediction `+7.2%`; `Input`-only independence is $p = 0.053$, sitting within Monte Carlo SE `~0.0032` of `0.05`).
3. **Direct `S vs X` (`S` compared against `X`):**
   - **Accuracy:** No significant difference on `on | memory_kv` (`74.2%` vs `79.4%`, $p = 0.256$), `on | memory_vector` (`78.1%` vs `83.9%`, $p = 0.150$), or `off | memory_vector` (`58.1%` vs `49.7%`, $p = 0.080$); `X` exceeds `S` on `off | memory_kv` (`34.8%` vs `52.9%`, McNemar $p = 0.0005$).
   - **Total tokens:** `S` saves significantly over `X` on `on | memory_kv` (`+14.9%`, `+1.8k`/case, `@ p=0.05 = +5.9%`, $p = 0.004$), `off | memory_kv` (`+41.3%`, `+3.3k`/case, `@ p=0.05 = +33.6%`, $p < 0.0001$), and `off | memory_vector` (`+25.7%`, `+1.2k`/case, `@ p=0.05 = +19.2%`, $p < 0.0001$), while `on | memory_vector` is non-significant (`+14.1%`, `+1.3k`/case, `@ p=0.05 = -3.7%`, $p = 0.100$).

### 5.4 Key Synthesis & Methodological Caveats

1. **Where savings originate (component split):** Across all multi-turn and single-turn sets, `99%–100%+` of net total-token savings originate in **`Input` (`prompt_tokens`)** compression (`+13.6%` to `+23.7%` on multi-turn sets; `+2.1%` to `+4.5%` on single-turn sets), while `Reasoning`, `Sole output`, and `Consolidated output` remain statistically indistinguishable from control `U` on almost every contrast (full component tables in [`REAUDIT_REPORT.md`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md) §7).
2. **Long-context denominator dilution:** On `multi_turn_long_context`, Turn-0 Step-0 tool-schema compression saves the exact same `217,274` initial prompt tokens across the 200 scenarios as `multi_turn_base` (`~27.7%–27.9%` pre-payload saving), and full-run savings reach `+21.9k` tok/case (`on`, $p = 0.0002$) and `+10.1k` tok/case (`off`, $p < 0.0001$). Unadjusted `Total tokens` percentage thresholds (`10% / 15% / 20%`) look non-significant only because multi-tens-of-thousands-of-token tool-return dumps injected at `step >= 1` inflate control `U` total tokens by `2.61×` (`on`) and `2.19×` (`off`) and widen per-case variance.
3. **Multiplicity across unmasked contrasts:** Unadjusted per-set p-values are reported at decision level $\alpha = 0.05$ and should be interpreted with multiplicity across the 36 unmasked pairwise contrasts in mind (Benjamini–Hochberg adjusted sensitivity q-values remain preserved in `studies/consolidated-2026-12-11/raw-data/accuracy_pairwise_tests.csv` and `token_pairwise_tests.csv`).

---

## 6. Limitations and Future Work (Scored Figures Unchanged)

The following points record known benchmark sample-size limitations and explanatory **hypotheses** for future work. None of these items alters any scored figure, per-case CSV, or dashboard cell.

### 6.1 Small-Sample Test Non-Validity on `live_parallel` (`n = 2`)

- **Limitation:** `live_parallel` contains only **`n = 2` multi-tool scoring cases** (`live_parallel_6-3-0` and `live_parallel_7-3-1`; the remaining `14 / 16` BFCL v4 `live_parallel` prompts expose only a single tool and fall outside multi-tool compression scope). Under an exact one-sided paired within-case sign-flip test at $n = 2$, there are only $2^2 = 4$ sign assignments, so the **smallest attainable p-value is $1 / 4 = 0.250$** and the test **cannot mathematically reach $p < 0.05$** even when $100\%$ of cases save input tokens (`+12` input tokens saved on `2 / 2` cases in both `thinking-on` and `thinking-off`).
- **Interpretation:** This is **not** an active operational or pipeline issue; rather, **the sign-flip hypothesis test is not valid for statistical inference at $\alpha = 0.05$ on `live_parallel` because the sample size (`n = 2`) is too small** (reaching $2^{-n} < 0.05$ requires at least $n \ge 5$). On both the `Token save` and `Accuracy` dashboards, `live_parallel (n = 2)`—along with the other small-sample sets with $n < 30$, `live_relevance (n = 11)` and `live_parallel_multiple (n = 24)`—is labeled with its exact scoring `n` and styled as grayed out so readers do not over-interpret small-sample rows. Expanding multi-tool parallel-call evaluation beyond 2 cases requires external benchmark expansion in future work.

### 6.2 Explanatory Hypotheses for `memory_rec_sum` and `memory_vector` (Hypotheses, Not Procedural Flaws and Not Proven Causes)

The input token-save patterns on `memory_rec_sum` (non-significant in both `thinking-on` and `thinking-off`) and `memory_vector` (significant input token save on `thinking-off` for `S vs U` and `SX vs U`, but not on `thinking-on`) are **not procedural or data-accounting flaws**: all `155 / 155` scoring cases in each set finished cleanly, all comparisons enforce same-ground pairing on identical `case_id` vectors within each thinking mode, and all token counts reflect exact succeeded-run provider tokens with non-scoring `*_prereq_*` setup chains and failed trials excluded.

The mechanisms analyzed in [`reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md) are recorded below as **hypotheses (not proven causes)** representing benchmark-structure limitations and future-work directions:

1. **`memory_rec_sum` input-save hypotheses (*hypotheses, not proven causes*):**
   - **Hypothesis MRS-1 (Arm-specific prerequisite recursive-summary carryover):** In BFCL v4 `memory_rec_sum`, each arm runs its own upstream prerequisite chain to build a persistent text summary injected into the Turn-0 Step-0 prompt of every subsequent scoring query in that domain. Path-dependent differences in upstream summary length (where `S` happened to write longer summaries than `U` in several domains despite `-49.1%` shorter tool descriptions) are hypothesized to offset or reverse the static 5-tool schema reduction across downstream queries.
   - **Hypothesis MRS-2 (Small 5-tool catalog & predominantly 1-bill trajectories):** With only `5` tools (`1,382 → 704` description chars) and `1.08–1.63` mean bills/case, static schema compression provides a relatively small token buffer (`~150–215` tokens/bill) compared with multi-thousand-character injected memory summaries.
   - **Hypothesis MRS-3 (Multi-step trajectory variance & tail episodes):** Occasional multi-step retrieval/append episodes—including one `21`-bill `forced_quit` trajectory on `thinking-off` (`memory_rec_sum_14-customer-14`) and bidirectional multi-step variance in `thinking-on`—are hypothesized to amplify per-case input variance and negative skew.
   - **Future work:** Evaluate `memory_rec_sum` under **shared/frozen prerequisite memory snapshots** (holding Turn-0 Step-0 summary text identical across `U` and `S` during scoring) and across larger domain cohorts to test Hypothesis MRS-1 directly against static schema compression.
2. **`memory_vector` `thinking-off` vs. `thinking-on` input-save hypotheses (*hypotheses, not proven causes*):**
   - **Hypothesis MV-1 (`thinking-on` multi-step retrieval payload dilution):** While Turn-0 Step-0 prompt tokens decrease on `155 / 155` cases for `S vs U` in both modes (`+352` tok/case in `on`, `+379` tok/case in `off`), `thinking-on` is hypothesized to dilute that Step-0 saving at `step >= 1` by triggering roughly twice as many tool calls, `16–27` full `archival_memory_retrieve_all` dumps, and larger prerequisite archival stores—shrinking pre-payload share from `82.8%` (`off`) to `35.8%` (`on`) and inflating per-case `ΔInput` standard deviation ~`26×` (`52,246` vs. `2,009`).
   - **Hypothesis MV-2 (Extreme single-case right skew on sum-based sign-flip power):** On `thinking-on | memory_vector | S vs U`, `107 / 155` cases save input tokens (median `+12.5%`, `@ p=0.05` bootstrap lower bound `+3.0%`), but a single heavy-tailed control trajectory (`memory_vector_98-student-18`, `+635,403` input tokens saved, `77.4%` of cohort net saving) is hypothesized to pin the sum-based one-sided sign-flip permutation p-value near `0.052` ($p \ge 0.05$).
   - **Hypothesis MV-3 (Mode-dependent contrast-cue interaction on `X` / `SX`):** Short contrast cues (`X`) add slight Step-0 text without compressing boilerplate; combined `SX` is hypothesized to curb full-store dumps in short `thinking-off` trajectories (`+20.3%` input save, `0%` $p < 0.0001`, `10%` $p = 0.0047`) while exploratory `thinking-on` reasoning overrides the short cue (`0%` $p = 0.387$). *(An alternative accuracy-tradeoff early-exit hypothesis, MV-4, is weakened by the data because `thinking-off` `memory_vector` accuracy increases `49.7% → 58.1%` under `S` with identical `1.50` mean bills/case and positive savings across all four accuracy strata.)*
   - **Future work:** Test step-decomposed (`step = 0` vs. `step >= 1`), trimmed/rank-based, and shared-archival-snapshot designs in future studies to isolate static schema compression from reasoning-driven retrieval variance.
