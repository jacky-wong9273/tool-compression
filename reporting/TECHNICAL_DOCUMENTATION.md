# Technical Documentation — Scoring, Succeeded-Session Binding, Token Components & Statistical Engine

- **Settlement Status:** `official_settlement: false` (not official settlement and not READY)
- **Companion Deliverables & Reproduction Guide:**
  - Accepted 12-page study report: [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf) (`SHA-256: 5d0fe404d496741ff056846ebc863665895eb73ec5dd858c09e05c5e24995ec7`) and LaTeX source [`reporting/report/tool-compression-report.tex`](report/tool-compression-report.tex) (`SHA-256: 5a4125407236b2fcb74bf22fb1ff07d28505d2196507334b37e57ef6322eeade`)
  - Perspectives reporting dashboard: [`reporting/dashboard.html`](dashboard.html) (`SHA-256: 485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`)
  - Offline verification & scratch reproduction commands: [`reporting/HOW_TO_REPRODUCE.md`](HOW_TO_REPRODUCE.md)
- **Primary Implementation Files:**
  - Table builder & succeeded-session binder: [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py)
  - Retry-39 result merger & CSV patcher: [`studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py), [`patch_per_case_csv.py`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/patch_per_case_csv.py)
  - Token component extractor: [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_token_components_csv.py`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_token_components_csv.py)
  - Statistical test engine & reporting dashboard builder: [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/stat_tests.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/stat_tests.py), [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_reaudit_split_dashboard.py`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_reaudit_split_dashboard.py)
  - Independent verifiers: [`reporting/audit_dashboard_perspectives.py`](audit_dashboard_perspectives.py), [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/verify_stat_tests.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/verify_stat_tests.py), [`studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py`](../studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py), [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py)

---

## 1. Scoring & Succeeded-Session Token Binding

### 1.1 Ledger Separation (`attempts.jsonl`, `bills.jsonl`, `*_result.json`, `*_score.json`)

Each run output produces four distinct structured artifacts:

1. **`attempts.jsonl`**: Every outbound HTTP request (`event: "sent"`, including `tools_sha256`, `body_sha256`, `session`, `turn`, `step`) and transport outcome (`"completed"` vs. `"failed"`). Failed HTTP attempts (`TotalDeadlineExceeded`, `gaierror`, `5xx`/`429`) never enter `bills.jsonl`.
2. **`bills.jsonl`**: Append-only financial spend ledger recording every completed HTTP-200 response (`billed: true`, `prompt_tokens`, `prompt_cache_hit_tokens`, `prompt_cache_miss_tokens`, `output_tokens`, `reasoning_tokens`, `session`, `turn`, `step`). Because `bills.jsonl` is preserved across process restarts for spend-ceiling accounting, if a multi-step trajectory is interrupted mid-case in session $k$ and restarted from `(turn=0, step=0)` in session $k' > k$, `bills.jsonl` retains both sessions.
3. **`result/deepseek-flash-thinking-<mode>-<arm>/<group>/BFCL_v4_<category>_result.json`**: Written only when a slot completes its full trajectory; contains **exclusively the single succeeded session's** parsed model outputs alongside nested per-turn/per-step `input_token_count` and `output_token_count` integer arrays.
4. **`score/deepseek-flash-thinking-<mode>-<arm>/<group>/BFCL_v4_<category>_score.json`**: Produced offline by BFCL AST/state evaluation (`tool_compression.clean_start evaluate`) from `*_result.json` (line 0 summary header `{"accuracy", "correct_count", "total_count"}` followed by incorrect-case entries).

### 1.2 Selective Retry-39 Overlay (`thinking-off`)

The baseline `thinking-on` fly finished `100%` of slots (`0` skips). The baseline `thinking-off` fly had `39` skipped slots (`8` non-scoring `U` `memory_rec_sum` prerequisites + `30` `U` `memory_rec_sum` customer scoring cases + `1` `SX` `multi_turn_miss_func_178` scoring case), which were completed in `retry39-live`:

- [`build_eval_out.py`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/build_eval_out.py) verifies SHA-256 digests of the baseline and `retry39-live` inputs, asserts zero duplicate IDs and zero prerequisite IDs, and merges the two affected `thinking-off` category result files in canonical `plan.json` catalog order (`125 + 30 = 155` for `U | memory_rec_sum`; `199 + 1 = 200` for `SX | multi_turn_miss_func`).
- Offline BFCL evaluation writes the corresponding `*_score.json` files and `evaluate_summary.json` (`ok: true`, `official_settlement: false`) under [`studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out).
- In [`build_case_table.py`](../studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py), post-retry builds **fail fast** (`SystemExit`) if `eval-out` or `retry39-live` ledgers are missing or if `official_settlement is not False` (no silent fallback to 31 unfinished slots).

### 1.3 Fail-Closed Succeeded-Session Binding Algorithm

For every `(thinking_mode, case_id, arm)` in the 14 scoring sets (`3,127` scoring IDs/mode from `plan.json`, filtering out all `111` `*_prereq_*` IDs/mode):

1. Group `bills.jsonl` entries for `(case_id, arm)` by `(source_rank, session)` (`source_rank = 0` for baseline `bills.jsonl`; `source_rank = 1` for `retry39-live/bills.jsonl` in `thinking-off`).
2. Extract the flattened step sequence from the scored `BFCL_v4_<category>_result.json` record:
   $$S_{\text{BFCL}} = \big[\big(\text{in}_1, \text{out}_1\big), \dots, \big(\text{in}_K, \text{out}_K\big)\big] = \text{zip}\big(\text{flatten}(\texttt{input\_token\_count}),\, \text{flatten}(\texttt{output\_token\_count})\big).$$
3. Find all candidate `(source_rank, session)` groups whose ordered bill sequence `[(b["prompt_tokens"], b["output_tokens"]) for b in bills]` equals $S_{\text{BFCL}}$ step-for-step.
4. Enforce **exact uniqueness and finality**:
   - `len(matched_sessions) == 1` (rejects missing, sequence-mismatched, or ambiguous duplicate sessions).
   - `matched_sessions[0] == max(all_sessions_for_slot)` (rejects trailing partial bills appended after a succeeded session).
5. Bind all token sums (`prompt_tokens`, `reasoning_tokens`, `output_tokens`, `total_tokens`, `bills`, Turn-0 Step-0 `t0s0_prompt_tokens`) and `attempts.jsonl` `tools_sha256` fire flags exclusively to that single `succeeded_session`.

Across all `25,016` scoring slots (`121,809` total bills), `25,012` slots have a single session and **4 `thinking-off` slots** have multiple sessions; all 4 bind cleanly to their succeeded session:

| Mode | Case ID | Arm | Excluded Earlier Session (`Total / Bills`) | Succeeded Session Kept | `Input` (`prompt`) | `Reasoning` | `Sole Out` | `Cons. Out` (`output`) | `Total` | `Bills` |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `off` | `multi_turn_miss_func_178` | `SX` | `off_base` s3 (`34,833 / 8`, skipped) | `retry39-live` **s1** | `66,195` | `0` | `2,705` | `2,705` | **`68,900`** | **`13`** |
| `off` | `multi_turn_miss_param_178` | `SX` | `off_base` s6 (`72,461 / 15`, interrupted) | `off_base` **s7** | `69,963` | `0` | `1,643` | `1,643` | **`71,606`** | **`15`** |
| `off` | `multi_turn_long_context_67` | `SX` | `off_base` s7 (`5,689 / 2`, interrupted) | `off_base` **s8** | `103,278` | `0` | `1,050` | `1,050` | **`104,328`** | **`13`** |
| `off` | `multi_turn_long_context_69` | `S` | `off_base` s8 (`29,138 / 5`, interrupted) | `off_base` **s9** | `76,300` | `0` | `796` | `796` | **`77,096`** | **`11`** |

---

## 2. Per-Case CSV Schemas & Token Component Definitions

### 2.1 Three Canonical Per-Case CSVs (`studies/consolidated-2026-12-11/raw-data/`)

1. **`per_case_accuracy_tokens.csv`** (`6,254` rows × `42` columns, SHA-256 `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`):
   - Keys: `thinking_mode`, `category`, `case_id`.
   - Per arm `A ∈ {U, S, X, SX}`: `finished_A` (`1` on all `25,016` slots), `correct_A` (`0/1`), `correct_allids_A` (`== correct_A` on all `25,016` slots), `prompt_tokens_A`, `output_tokens_A`, `total_tokens_A` (`== prompt_tokens_A + output_tokens_A`), `bills_A`.
   - Tool-hash change diagnostics (`attempts.jsonl` `tools_sha256` on succeeded sessions): `x_cue_present`, `x_fired`, `sx_x_fired`, `s_changed`, `x_vs_u_turns_compared`, `x_vs_u_turns_changed`, `sx_vs_s_turns_compared`, `sx_vs_s_turns_changed`, `s_vs_u_turns_compared`, `s_vs_u_turns_changed`.
   - Governance pin: `official_settlement` (`false` on every row).
2. **`per_case_step0_pre_payload_tokens.csv`** (`6,254` rows × `16` columns, SHA-256 `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6`):
   - Per arm `A ∈ {U, S, X, SX}`: `t0s0_prompt_tokens_A` (exact `(turn=0, step=0)` `prompt_tokens` from the succeeded session before any `step >= 1` tool-execution return enters `messages`), `bills_A`, and `pre_payload_tokens_A = bills_A * t0s0_prompt_tokens_A`, plus `official_settlement` (`false`).
3. **`per_case_token_components.csv`** (`6,254` rows × `40` columns, SHA-256 `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db`):
   - Per arm `A ∈ {U, S, X, SX}`:
     - `input_tokens_A` $= \sum \texttt{prompt\_tokens}$ (`== prompt_tokens_A`).
     - `reasoning_tokens_A` $= \sum \texttt{reasoning\_tokens}$ (`0 <= reasoning_tokens <= output_tokens` on every bill).
     - `sole_output_tokens_A` $= \texttt{output\_tokens\_A} - \texttt{reasoning\_tokens\_A}$.
     - `consolidated_output_tokens_A` $= \texttt{output\_tokens\_A} = \texttt{sole\_output\_tokens\_A} + \texttt{reasoning\_tokens\_A}$.
     - `total_tokens_A` $= \texttt{input\_tokens\_A} + \texttt{consolidated\_output\_tokens\_A}$.
     - `bills_A`, `reasoning_reported_A` (`0/1`), `reasoning_reported_bills_A`, `reasoning_field_status_A` (`"reported"`, `"partial_zero_and_omitted_disabled"`, or `"omitted_thinking_disabled"`), plus `official_settlement` (`false`).

### 2.2 Resolution of `thinking-off` `reasoning_tokens: null`

In `thinking-on` (`65,054` bills), DeepSeek populates integer `reasoning_tokens` on `100%` of responses (`0` nulls). In `thinking-off` (`56,548` baseline + `207` retry bills = `56,755` bills), the runner enforces `"thinking": {"type": "disabled"}` prior to opening any socket; DeepSeek omits `completion_tokens_details.reasoning_tokens` (`null`) on `56,602` bills and explicitly reports `0` on `153` bills (`0` positive values anywhere). Across `49` sibling-arm request pairs in `thinking-off` with bit-for-bit identical `body_sha256` where one response returned `0` and the other returned `null`, identical tool-call outputs have identical `output_tokens` (`0` hidden reasoning tokens), and all `3,521` archived `thinking-off` raw response sidecars on this host have `reasoning_content: null`. Resolving `null -> 0` under disabled thinking makes `reasoning_tokens == 0` and `sole_output_tokens == consolidated_output_tokens == output_tokens` exact across all `12,508` `thinking-off` slots while preserving raw field provenance in `reasoning_field_status_<arm>`.

---

## 3. Same-Ground Pairing Rules

Every comparison in `stat_tests.py` and `build_reaudit_split_dashboard.py` enforces three same-ground invariants:

1. **Same `thinking_mode`**: `on` and `off` are never combined into a single test statistic or p-value.
2. **Same ordered `case_id` vector**:
   - Under `both_finished`, a 2-arm test (`A vs B`) selects $\{i \in \text{set} : \texttt{finished}_{A,i} = 1 \land \texttt{finished}_{B,i} = 1\}$, and a 4-arm test selects $\{i \in \text{set} : \min_{a \in \{U,S,X,SX\}} \texttt{finished}_{a,i} = 1\}$. Raw arm summaries on the `Token save` and `Accuracy` tables pair each arm with control `U` (`finished_arm == 1 & finished_U == 1`).
   - Under `all_ids`, all catalog scoring `case_id`s of the set are selected using `correct_allids_<arm>`.
3. **Explicit UI & tooltip labeling + post-retry equivalence**:
   - Accuracy datasets (`raw_accuracy`, `accuracy_vs_control`, `independence_accuracy_multiplicative`, and retained `s_vs_x_accuracy`) and `raw_tokens` store both `all_ids` and `both_finished` (`Accuracy pairing: Auto` on `Accuracy` and `Independence → Accuracy` defaults to `all_ids` for `thinking-on` and `both_finished` for `thinking-off`). All token-save, output-component sign-flip, and token-independence datasets store `both_finished` (and `Token save` plus `Independence → Token use` display `both_finished`).
   - Every table banner and cell `title` tooltip states the active `pairing_rule` and `n = <n> same case_ids`.
   - Because `finished == 1` and `correct == correct_allids` on **`25,016 / 25,016` scoring slots**, `all_ids` and `both_finished` select the exact same ordered `case_id` vectors (`n = n_total`) and identical numerical values on all 14 sets in both modes.

---

## 4. Statistical Tests, Estimators & Exact Arithmetic

### 4.1 Accuracy Hypothesis Tests (Two-Sided Exact McNemar)

For paired binary correctness vectors $(Y_{A,i}, Y_{B,i}) \in \{0,1\}^2$ ($i = 1,\dots,n$), let $b = \sum_{i=1}^n \mathbb{I}(Y_{A,i}=1, Y_{B,i}=0)$ and $c = \sum_{i=1}^n \mathbb{I}(Y_{A,i}=0, Y_{B,i}=1)$, with discordant total $m = b + c$:
$$p_{\text{McNemar}} = \begin{cases} 1.0, & m = 0, \\ \min\!\Big(1.0,\; 2 \sum_{k=0}^{\min(b,c)} \binom{m}{k} 2^{-m}\Big), & m > 0. \end{cases}$$

### 4.2 Token-Save `0%` Tests & `@ p=0.05` Lower Bound (Cohort Ratio, Sign-Flip Permutation, Case Bootstrap)

For paired non-negative integer token vectors $(C_{A,i}, C_{B,i})_{i=1}^n$ (where $B$ is control `U` on the `Token save` dashboard, or `X` in stored `s_vs_x_*` packet records) with $\sum_{i=1}^n C_{B,i} > 0$:

- **Point saving & per-case delta:**
  $$\widehat{\text{Save}} = 1 - \frac{\sum_{i=1}^n C_{A,i}}{\sum_{i=1}^n C_{B,i}}, \qquad \widehat{\text{Tok/case}} = \frac{\sum_{i=1}^n (C_{B,i} - C_{A,i})}{n}.$$
- **One-sided paired within-case sign-flip permutation `p (>0%)` ($H_1: \text{Save} > 0\%$):**
  - Under $H_0$ of within-case arm exchangeability, each case $i$ independently keeps $(C_{A,i}, C_{B,i})$ or swaps to $(C_{B,i}, C_{A,i})$ with probability $1/2$, preserving $C_{A,i} + C_{B,i}$.
  - Let $(\text{new\_A}, \text{new\_B})$ be the permuted arm sums. Inequality $\text{Save}^* \ge \widehat{\text{Save}}$ ($1 - \text{new\_A}/\text{new\_B} \ge 1 - \sum A / \sum B$, for $\text{new\_B} > 0$) is evaluated via **exact integer cross-product** $\text{new\_A} \cdot \sum B \le \sum A \cdot \text{new\_B}$ (zero floating-point tie loss; `max_product < 2^51 << 2^63 - 1`).
  - For $n \le 16$ (`EXACT_MAX_N = 16`: `live_parallel` $n=2$, `live_relevance` $n=11$), all $2^n$ sign assignments are enumerated exactly: $p = \#\{\text{new\_B} > 0 \land \text{new\_A}\cdot\sum B \le \sum A\cdot\text{new\_B}\} / \#\{\text{new\_B} > 0\}$. *(Limitation note: at $n = 2$ on `live_parallel`, $2^2 = 4$ yields a minimum attainable one-sided p-value of $1/4 = 0.250$, so the test cannot reach $p < 0.05$ and is not valid for $\alpha = 0.05$ inference because the sample size is too small; see [`RESEARCH_DOCUMENTATION.md`](RESEARCH_DOCUMENTATION.md) §6 and [`INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md), which also record the `memory_rec_sum` and `memory_vector` input-save explanation hypotheses as limitations/future-work hypotheses rather than procedural flaws or proven causes.)*
  - For $n > 16$, $B_{\text{perm}} = 10{,}000$ independent uniform sign-flip vectors are drawn and scored with the Phipson–Smyth finite-sample correction:
    $$p_{\text{perm}} = \frac{1 + \#\{b \in [1, B_{\text{valid}}] : \text{new\_A}^{(b)} \cdot \sum B \le \sum A \cdot \text{new\_B}^{(b)}\}}{B_{\text{valid}} + 1}.$$
- **One-sided 95% lower case-bootstrap bound (`@ p=0.05`):**
  - Draw $B_{\text{boot}} = 10{,}000$ paired case-index resamples $I_b = (i_{b,1}, \dots, i_{b,n}) \sim \text{Unif}\{0,\dots,n-1\}^n$, computing $\text{boot\_A}^{(b)} = \sum_{j=1}^n C_{A,i_{b,j}}$ and $\text{boot\_B}^{(b)} = \sum_{j=1}^n C_{B,i_{b,j}}$.
  - Condition on positive resampled control denominator $\mathcal{V} = \{b : \text{boot\_B}^{(b)} > 0\}$ ($B_{\text{valid}} = |\mathcal{V}|$; $B_{\text{valid}} = 10{,}000$ on every positive-control test in the study except `on | live_parallel | S vs U | reasoning` where $n=2, U=[33,0]$ yields $B_{\text{valid}} = 7{,}499$ and `zero_control_boot_draws = 2,501`).
  - Compute `@ p=0.05` $= 100 \times \text{Quantile}_{0.05}\big(\{1 - \text{boot\_A}^{(b)} / \text{boot\_B}^{(b)} : b \in \mathcal{V}\}\big)$ (NumPy default Hyndman–Fan Type 7 linear interpolation).

- **Two-tailed paired within-case sign-flip test of no difference on Output components ($H_0$: token use is the same; $H_1$: token use is not the same):**
  - On the `Token save` dashboard, each output component $C \in \{\text{reasoning}, \text{sole\_output}, \text{consolidated\_output}\}$ is tested for equality of token use between editor $A$ and control `U` (without threshold columns or `@ p=0.05` bounds, and without reusing `p_two_sided_equal_threshold`).
  - Because $\text{new\_A}(m) + \text{new\_B}(m) = \sum A + \sum B$ is invariant across every within-case sign flip, the symmetric two-sided difference statistic $|\text{new\_B}(m) - \text{new\_A}(m)| \ge |\sum B - \sum A|$ is evaluated in exact integer arithmetic on the exact same sign-flip arrays and `("perm_comp", seed_comp, key)` PRNG streams (`0` extra seeds consumed):
    $$p_{\text{perm, 2-sided}} = \begin{cases} \#\{m \in \mathcal{V}_{\text{perm}} : |\text{new\_B}(m) - \text{new\_A}(m)| \ge |\sum B - \sum A|\} / |\mathcal{V}_{\text{perm}}|, & n \le 16, \\ \big(1 + \#\{b \in \mathcal{V}_{\text{perm}} : |\text{new\_B}^{(b)} - \text{new\_A}^{(b)}| \ge |\sum B - \sum A|\}\big) / (|\mathcal{V}_{\text{perm}}| + 1), & n > 16. \end{cases}$$
  - Stored on every `component_token_vs_control` record (`perm_two_sided_exceed_count`, `p_perm_two_sided`) and in `#packet.datasets.output_component_two_sided_vs_control` (`252` records; `null` / `NA` when $\sum B = 0$).

### 4.3 Input Token-Save `10% | 15% | 20%` Threshold Tests

On the `Token save` dashboard, each editor-vs-`U` hypothesis section (`S vs U`, `X vs U`, `SX vs U`) displays the five one-tailed `Input` columns `0% | 10% | 15% | 20% | @ p=0.05` on exact `input_tokens` on the left, followed by the three visually grouped two-tailed `Output` p-value columns (`Reasoning`, `Out (excl. reas.)`, `Cons. out`) on the right (`Total tokens` and `Pre-payload` $= \texttt{bills} \times P(0,0)$ test records remain stored in `#packet` and derived tables without being displayed). Using the exact same $B_{\text{boot}} = 10{,}000$ paired case-bootstrap resamples, for each integer threshold $\tau_{\text{pct}} \in \{10, 15, 20\}$ ($\tau = \tau_{\text{pct}} / 100$):
$$p(>\tau) = \frac{1 + \#\{b \in \mathcal{V} : (100 - \tau_{\text{pct}}) \cdot \text{boot\_B}^{(b)} \le 100 \cdot \text{boot\_A}^{(b)}\}}{B_{\text{valid}} + 1},$$
because $\widehat{\text{Save}}^{(b)} \le \tau \iff 1 - \text{boot\_A}^{(b)}/\text{boot\_B}^{(b)} \le \tau_{\text{pct}}/100 \iff (100 - \tau_{\text{pct}})\,\text{boot\_B}^{(b)} \le 100\,\text{boot\_A}^{(b)}$ in exact integer arithmetic.

### 4.4 Four-Arm Multiplicative `Independence` Tests (`memory_kv` & `memory_vector`)

To test $H_0: (M_{SX}/M_U) = (M_S/M_U)\cdot(M_X/M_U) \iff M_{SX}\,M_U = M_S\,M_X$ (where $M_a$ is either the cohort token/component sum or correct-case count on arm $a \in \{\text{U}, \text{S}, \text{X}, \text{SX}\}$):

- Draw $B_{\text{boot}} = 10{,}000$ paired 4-arm case resamples $I_b \sim \text{Unif}\{0,\dots,n-1\}^n$, conditioning on $\mathcal{V}_4 = \{b : \min_{a} M_a^{(b)} > 0\}$ ($B_{\text{valid}} = 10{,}000$ on all defined tests).
- Compare exact integer cross-products $\text{lhs}_b = M_{SX}^{(b)} M_U^{(b)}$ and $\text{rhs}_b = M_S^{(b)} M_X^{(b)}$ (retaining exact ties in both tails):
  $$p_{\le} = \frac{1 + \#\{b \in \mathcal{V}_4 : \text{lhs}_b \le \text{rhs}_b\}}{B_{\text{valid}} + 1}, \quad p_{\ge} = \frac{1 + \#\{b \in \mathcal{V}_4 : \text{lhs}_b \ge \text{rhs}_b\}}{B_{\text{valid}} + 1}, \quad p_{\text{2-sided}} = \min\!\big(1.0,\; 2\min(p_{\le}, p_{\ge})\big).$$
- Decision gate at $\alpha = 0.05$: `"reject"` iff $p_{\text{2-sided}} < 0.05$, else `"retain"`.

---

## 5. Deterministic Collision-Free PRNG Seeding (`SEED = 20261204`)

Every Monte Carlo stream derives an independent 32-bit seed for `numpy.random.default_rng` (PCG64) via length-prefixed SHA-256 over `(20261204, *keys)`:

```python
def seed_for(*keys: object) -> int:
    h = hashlib.sha256()
    for part in (20261204, *keys):
        b = str(part).encode("utf-8")
        h.update(len(b).to_bytes(4, "big") + b)
    return int.from_bytes(h.digest()[:4], "big")
```

Length prefixing eliminates delimiter ambiguity and character-sum anagram collisions (`"perm"` vs `"boot"`, `"S|X"` vs `"X|S"`). Across the entire reporting dashboard build (`build_reaudit_split_dashboard.py`), all **`766` PRNG invocations map to `766` distinct 32-bit seeds (`0` collisions)**:

| Test Family | Exact `*keys` Passed to `seed_for(*keys)` | Notes |
|---|---|---|
| Total-token sign-flip permutation (`n > 16`) | `("perm", f"{mode}\|{scope}\|{arm_A}\|{arm_B}")` | Used in `Results` and `S vs X` `Summary` `p (>0%)`. |
| Total-token case bootstrap | `("boot", f"{mode}\|{scope}\|{arm_A}\|{arm_B}")` | Used for `Summary` `@ p=0.05` and `Total tokens` `Thresholds`. |
| Pre-payload threshold case bootstrap | `("boot_pre_payload", f"{mode}\|{scope}\|{arm_A}\|{arm_B}")` | Used for default `Pre-payload` `Thresholds` (`10/15/20%`, `@ p=0.05`). |
| Component sign-flip permutation (`n > 16`) | `("perm_comp", f"{mode}\|{scope}\|{seed_comp}\|{arm_A}\|{arm_B}")` | `seed_comp = comp_key`, except in `thinking-off` where `sole_output == consolidated_output` shares `"consolidated_output"` so identical data columns render identical MC draws. |
| Component case bootstrap | `("boot_comp", f"{mode}\|{scope}\|{seed_comp}\|{arm_A}\|{arm_B}")` | Same `seed_comp` rule as above (`Summary` `@ p=0.05` + component `Thresholds`). |
| Total-token 4-arm independence | `("indep_tok", f"{mode}\|{scope}")` | `memory_kv` and `memory_vector`. |
| Component 4-arm independence | `("indep_comp_tok", f"{mode}\|{scope}\|{seed_comp}")` | `memory_kv` and `memory_vector` (`thinking-on`, plus `3` positive `thinking-off` components). |
| Accuracy 4-arm independence | `("indep_acc_mult", f"{mode}\|{scope}\|{rule}")` | `rule ∈ {"all_ids", "both_finished"}`. |
| Long-context vs. base diagnostic | `("boot_lc_vs_base", mode)` | `Data & methods` diagnostic (`thinking-on` & `thinking-off`). |

---

## 6. Dashboard Layout, Heading Information Tooltips, Collapsible Sections, `NA` Rules & Significance Highlighting

1. **Navigation, heading tooltips & collapsible main sections:** The left rail groups views into **`Results`** (`Token save`, `Accuracy`, `Independence`) and **`Reference`** (`Data & methods`), with `Overview`, `S vs X`, and separate `Total tokens` test blocks omitted from the UI while their underlying packet datasets (`19` datasets, `2,594` records) remain stored. All three result tables render strictly the `14` scoring-set rows (no `All cases` summary row), showing each set's scoring-case count beside the set name (e.g., `live_parallel (n = 2)`) and graying out rows with `n < 30` (`tr.small-n`: `live_parallel`, `live_parallel_multiple`, `live_relevance`) using opaque muted tones that keep all numbers readable and preserve sticky-column masking. Every major section heading — each page heading (`<h1>`) and each main table column-group heading (`th.sec-th`) — includes a small circle-`i` information icon (`button.info-btn` + `#tip-pop`) stating what the section shows and, for hypothesis tests, `H0`, `H1`, the tail, and the `0.05` decision level. On `Token save`, `Raw token use` displays `U, S, X, SX` (`Input` and grouped `Output`: `Reasoning`, `Out (excl. reas.)`, `Cons. out`, without `Total`), followed by one 8-column hypothesis section per editor comparison (`S vs U`, `X vs U`, `SX vs U`) pairing 5 one-tailed `Input` token-save columns (`0% | 10% | 15% | 20% | @ p=0.05`, `H0: no token save`, `H1: token save`) on the left with 3 visually grouped two-tailed `Output` sign-flip p-value columns (`Reasoning`, `Out (excl. reas.)`, `Cons. out`, `H0: token use is the same`, `H1: token use is not the same`) on the right. On `Accuracy`, `Raw accuracy` (`n, U, S, X, SX`) is followed by `Comparison vs control` (`S vs U, X vs U, SX vs U`, stating `H0: no difference in accuracy`, `H1: difference in accuracy`, two-tailed, decision level `p=0.05` on the heading and tooltip). On `Independence`, a mutually exclusive **`Independence view`** toggle shows either **`Token use`** (formatted like `Token save`: `Raw token use · U/S/X/SX` followed by `Independence · SX = S × X` with `Input` on the left and grouped `Output` [`Reasoning`, `Out (excl. reas.)`, `Cons. out`] on the right, without a displayed Total-token test block) or **`Accuracy`** (formatted like `Accuracy`: `Raw accuracy` followed by `Independence · SX = S × X` with `Predicted SX` and `p (2-sided)`), one view at a time (never side by side), stating `H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U)` (equivalently `M_SX · M_U = M_S · M_X`), `H1: M_SX · M_U ≠ M_S · M_X`, two-sided, decision level `p = 0.05`. Every main column-group section keeps its top-right minimize icon button and circle-plus (`⊕`) expand button (`16` unique collapsible sections across the three result views).
2. **Structural X-applicability `NA`:** Arms `X` and `SX` are always shown (never collapsed by default). On the `12` sets outside `memory_kv` and `memory_vector`, `x_applicable` is `false`, and every `X` and `SX` raw-accuracy, raw-token, accuracy-test, total-token-save, and component-test cell renders with gray background and black diagonal rule (`.na`) with an explanatory hover tooltip (`partial X` vs. `zero X`).
3. **Mathematical zero-denominator `NA`:** Whenever a ratio denominator sum is `0` (`sum_B == 0` in 2-arm token-save tests, or `min(sum_U, sum_S, sum_X, sum_SX) == 0` in 4-arm independence — occurring on all `thinking-off` `Reasoning` tests because $\sum \text{reasoning} = 0$), the JSON packet records `ratio_defined: false`, `zero_control_sum: true`, and `null` for all saving percentages, bounds, and p-values, and the UI renders diagonal `.na` cells with **zero invented p-values**.
4. **P-value formatting & `.sig` highlighting:**
   - Green `.sig` cell highlighting is determined strictly from the unrounded float (`p < 0.05`), never from the rounded string, and is applied only to p-value columns (the `@ p=0.05` lower-bound column is styled distinctly and never highlighted as a p-value).
   - `p < 0.0001` displays `<0.0001`; `p < 0.001` displays 4 decimals; values within `0.0005` of `0.05` expand to 4 decimals so rounding never disguises which side of `0.05` a test falls on.
