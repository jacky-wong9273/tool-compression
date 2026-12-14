# Carbon-High Re-Audit & Raw Token Component Split Report (`REAUDIT_REPORT.md`)

- **Audit Date:** `2026-12-12`
- **Auditor:** Gemini 4 Carbon (High)
- **Branch:** `agy/carbon-reaudit-raw-io-tokens-2026-12-12` (base `5ddb375c7d28438f7b0902daa66debfdc9766d50`)
- **Settlement Status:** `official_settlement: false` everywhere (unofficial consolidation; **not** official and **not** READY)
- **Execution & Git Governance:** Strictly offline (`0` live API/provider calls; `0` evaluation flies started, stopped, or resumed; `0` API keys read or printed). Local commit only on `agy/carbon-reaudit-raw-io-tokens-2026-12-12`; **nothing pushed, nothing merged, no PR opened, `pr_open.sh` not run** (`remote.origin.pushurl = disabled://no-push-jacky-forbid`; `main` unchanged at `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`).
- **2026-12-13 Reporting-Tip Note:** While all raw bill counts (`121,809` bills across `25,016` scored slots), forensic `thinking-off` `reasoning_tokens: null -> 0` proofs (§3), and `per_case_token_components.csv` (`ba5d3fc2…`) component tables (§5–§7) below remain unchanged, `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` and `reporting/dashboard.html` have since been updated to the perspectives reporting layout (`SHA-256: 485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`; `Token save`, `Accuracy`, and `Independence` [`Token use` / `Accuracy` toggle] views; `Overview`, `S vs X`, and `All cases` summary rows omitted from UI; set `(n = N)` labels and `n < 30` graying applied; see `reporting/DASHBOARD_PERSPECTIVES_AUDIT.md` and `reporting/INDEPENDENCE_PAGE_AUDIT.md`).

---

## 1. Plain Answer to Jacky's Question on Token-Use & Pre-Payload Bases

1. **What the existing token-save figures use (`Input`, `Output`, or `Both`):**
   - They use **both input and output summed**: exact succeeded-run **`total_tokens = prompt_tokens + output_tokens`** (`= Input + Consolidated output`), with zero USD conversion and zero cache-hit discounting.
   - Provider `reasoning_tokens` are already billed inside `output_tokens` (`completion_tokens`) and are **never added a second time**.
   - Specifically, `Save = 1 − Σ total_tokens_editor / Σ total_tokens_U`, `Tok/case = (Σ total_tokens_U − Σ total_tokens_editor) / n`, `@ p=0.05` (one-sided 95% lower case-bootstrap bound), and `p (>0%)` (one-sided paired within-case sign-flip permutation) in the default **`Summary`** view of `Results` and `S vs X` — as well as `Thresholds` when toggled to **`Total tokens`** and **`Independence`** on tokens — all evaluate `prompt_tokens + output_tokens`.
2. **What the `Pre-payload` threshold basis uses and which view uses it:**
   - `Pre-payload` uses **`bills × Turn-0 Step-0 prompt_tokens`** (`pre_payload_tokens_<arm> = bills_<arm> × t0s0_prompt_tokens_<arm>` from `raw-data/per_case_step0_pre_payload_tokens.csv`), which is strictly an **input-side quantity**: the exact provider-billed `(turn=0, step=0)` input prompt token count (before any `step ≥ 1` tool-return payload enters `messages`) multiplied by the succeeded session's billed request count `bills_<arm>`.
   - It is used **only** when **`Token view`** is switched from `Summary` to **`Thresholds`** (`10% | 15% | 20% | @ p=0.05`) on the main `Token-save` block in `Results` and `S vs X`, where `Threshold basis` defaults to **`Pre-payload`** (with a 1-click toggle to unadjusted **`Total tokens`**). It does not alter `Summary` view or the separated component hypothesis tests.

---

## 2. SHA-256 Integrity Ledger (Before & After)

All protected inputs and baseline dashboards were hashed before any script ran and re-verified after all outputs and DOM sweeps completed (`0` bytes changed on any read-only artifact):

| Role | Path | SHA-256 Before | SHA-256 After | `official_settlement` | Status |
|---|---|---|---|---|---|
| **Canonical recovered per-case CSV** (`6,254` rows × `4` arms) | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `false` (`6,254/6,254`) | **UNCHANGED** |
| **Companion Step-0 pre-payload CSV** (`bills × P(0,0)`) | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | `false` (`6,254/6,254`) | **UNCHANGED** |
| **Previous audited dashboard** *(subsequently removed in 2026-12-13 cleanup; archived on `agy/carbon-dashboard-audit-recovered-2026-12-12`)* | `studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/dashboard.html` | `2690833d1b998ca6aca96224ebbfca510fa90b059be6658f9aa52e7f0161af99` | `2690833d1b998ca6aca96224ebbfca510fa90b059be6658f9aa52e7f0161af99` | `false` (`862/862`) | **UNCHANGED AT AUDIT** |
| **Recovered baseline dashboard** *(subsequently removed in 2026-12-13 cleanup; archived on `agy/carbon-dashboard-audit-recovered-2026-12-12`)* | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd` | `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd` | `false` (`862/862`) | **UNCHANGED AT AUDIT** |
| **Locked previous-style UI reference** | `/workspace/tc-dashboard-fix/src/dashboard.html` | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | `false` | **UNCHANGED** |
| **New companion per-case token component CSV** (`6,254` rows) | `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv` | *(new)* | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | `false` (`6,254/6,254`) | **BUILT & VERIFIED** |
| **New re-audited token-split dashboard** (`18` datasets, `2,342` records) | `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` | *(new)* | `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d` | `false` (`2,342/2,342`) | **BUILT & DOM-VERIFIED (`342` states, `0` mismatches)** |
| **Builder & independent verifier scripts** | `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/{build_token_components_csv.py, build_reaudit_split_dashboard.py, verify_reaudit_split_dashboard.py}` | *(new)* | — | `false` enforced | **VERIFIED** |

---

## 3. Token Component Definitions, Bill Verification, and `thinking-off` Reasoning Null Decision

### 3.1 Four Raw Components (Succeeded Run Only)

For each scored case ($3,127$ cases $\times 2$ thinking modes $= 6,254$ rows across the $14$ catalog sets; all $111$ `*_prereq_*` prerequisite cases per mode excluded) and each arm $A \in \{\text{U}, \text{S}, \text{X}, \text{SX}\}$ ($25,016$ scored slots, $0$ unfinished), tokens are bound strictly to the single succeeded `(source, session)` in `bills.jsonl` whose step-by-step `(prompt_tokens, output_tokens)` sequence matches `flatten(input_token_count)` and `flatten(output_token_count)` in `BFCL_v4_<category>_result.json`:

1. **Input tokens (`input_tokens_<arm>`):** Provider `prompt_tokens` summed over the succeeded session's bills (`== prompt_tokens_<arm>` in `per_case_accuracy_tokens.csv`).
2. **Reasoning tokens (`reasoning_tokens_<arm>`):** Provider `reasoning_tokens` summed over the succeeded session's bills (`0 <= reasoning_tokens <= output_tokens` on every bill; billed inside `output_tokens`, never added again).
3. **Sole output tokens (`sole_output_tokens_<arm>`):** Output tokens excluding reasoning $= \texttt{output\_tokens} - \texttt{reasoning\_tokens}$.
4. **Consolidated output tokens (`consolidated_output_tokens_<arm>`):** Provider `output_tokens` (`completion_tokens`), including both sole output and reasoning ($= \texttt{sole\_output\_tokens} + \texttt{reasoning\_tokens}$).
5. **Total tokens (`total_tokens_<arm>`):** Existing total token use $= \texttt{prompt\_tokens} + \texttt{output\_tokens} = \texttt{input\_tokens} + \texttt{consolidated\_output\_tokens}$.

### 3.2 Independent Verification of Raw Bill Ledgers

All raw facts checked earlier by Tool Compression PA were independently re-verified across all `121,809` billed HTTP-200 requests:

- **Canonical CSV exact additivity:** `total_tokens == prompt_tokens + output_tokens` holds on all `6,254` rows $\times$ `4` arms (`25,016 / 25,016` slots, `0` discrepancies).
- **`thinking-on/bills.jsonl` (`/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on/bills.jsonl`):** `65,054` total bills (`53,973` in succeeded scoring sessions; `11,081` in excluded prerequisite chains). `reasoning_tokens` is **never `null`** (`0` null, `50,164` positive, `14,890` zero), and `0 <= reasoning_tokens <= output_tokens` holds on `65,054 / 65,054` bills. Across the `53,973` succeeded-session scoring bills (`12,508` slots), $\sum \text{Input} = 319,646,570$, $\sum \text{Reasoning} = 5,657,419$, $\sum \text{Sole output} = 5,672,083$, $\sum \text{Consolidated output} = 11,329,502$, and $\sum \text{Total} = 330,976,072$.
- **`thinking-off/bills.jsonl` (`/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off/bills.jsonl`):** `56,548` total bills, of which `56,395` have `reasoning_tokens: null` and `153` have `reasoning_tokens: 0` (`20` in session `1` and `133` in session `3`, all `153` sitting inside succeeded scoring sessions across `live_multiple` [`31`], `live_irrelevance` [`11`], `multi_turn_base` [`44`], and `multi_turn_miss_func` [`67`]). **Zero** positive `reasoning_tokens` values appear anywhere (`0 / 56,548`).
- **`retry39-live/bills.jsonl` (`studies/consolidated-2026-12-11/retry-score-2026-12-11/inputs/retry39-live/bills.jsonl`):** `207` total bills, all `thinking: "off"`, with `reasoning_tokens: null` on all `207 / 207` (`0` positive, `0` explicit zero). Combined with `thinking-off/bills.jsonl`, the `12,508` succeeded-session `thinking-off` scoring slots span `47,190` bills (`153` explicit `0`, `47,037` `null`), with $\sum \text{Input} = 214,986,796$, $\sum \text{Reasoning} = 0$, $\sum \text{Sole output} = \sum \text{Consolidated output} = 4,875,752$, and $\sum \text{Total} = 219,862,548$.

### 3.3 `thinking-off` Reasoning `null` Decision & Forensic Evidence

**Decision:** We did **not** silently coerce `null` to `0`. Instead, we audited the request generator, usage parser, cryptographic request digests in `attempts.jsonl`, run-level ledgers, archived raw response sidecars, and sibling-arm response pairs, and **established conclusively that `reasoning_tokens: null` on `thinking-off` means the provider omitted the `completion_tokens_details.reasoning_tokens` sub-field because thinking mode was disabled (`"thinking": {"type": "disabled"}`), so true reasoning tokens are `0` and sole output equals consolidated output (`output_tokens`)**.

**Six independent lines of evidence:**

1. **Fail-Closed Request Enforcement & Cryptographic Wire-Hash Proof:**
   - In `clean_start/runner.py:296-313`, `request_body(..., thinking="off")` sets `"thinking": {"type": "disabled"}`, and `send()` (`runner.py:1162-1163`) enforces `if body.get("thinking", {}).get("type") != {"off": "disabled", "on": "enabled"}[slot["thinking"]]: raise RunStopped("thinking_field_mismatch")` prior to journalling or opening any socket.
   - `run.json` in both `thinking-off` and `retry39-live` records `thinking_modes_authorized: ["off"]`, and `100%` of `sent` rows in `attempts.jsonl` (`56,748` baseline + `207` retry) record `"thinking": "off"`.
   - Recomputing the canonical JSON request payload for `multiple_0` arm `U` reproduces the logged `attempts.jsonl` byte length and SHA-256 digest **bit-for-bit** in both modes (`off`: `2,174` bytes, `body_sha256 = a1ff53a0cfe3d8aaad05d89d9bb990f86a16f2980272f12b5588dd04aed5165e`, `"thinking": {"type": "disabled"}`; `on`: `2,173` bytes, `body_sha256 = ba575ad95ec57cbe389ede39c140ce24d3f47b6f1d35f4beb2178b3573340946`, `"thinking": {"type": "enabled"}` — differing by the exact 1-byte length difference between `"disabled"` and `"enabled"`).
2. **Exact Usage-Parser Semantics & Run-Level Spend Ledgers:**
   - In `runner.py:629-642`, `parse_usage()` requires a valid HTTP-200 `usage` object containing integer `prompt_tokens` and `completion_tokens` (`billed: true`, `prompt_cache_hit_tokens + prompt_cache_miss_tokens == prompt_tokens` verified on `100%` of bills) and reads `reasoning = usage.get("reasoning_tokens", completion_details.get("reasoning_tokens"))`, storing `None` only when that sub-key is omitted from `usage`.
   - Run-level `spend.json` and `run.json` (`runner.py:912-918`) record `reasoning_tokens: 0` across all `56,548` baseline `thinking-off` bills and all `207` `retry39-live` bills.
3. **Complete Absence of Positive Values Across `56,755` `thinking-off` Bills vs `0` Nulls Across `65,054` `thinking-on` Bills:**
   - When `"thinking": {"type": "enabled"}` is sent (`thinking-on`), DeepSeek populates `reasoning_tokens` on `65,054 / 65,054` (`100%`) responses (`50,164` positive, `14,890` zero, `0` null).
   - When `"thinking": {"type": "disabled"}` is sent (`thinking-off` + `retry39-live`), DeepSeek omits `reasoning_tokens` on `56,602 / 56,755` (`99.73%`) responses and explicitly reports `0` on `153 / 56,755` (`0.27%`), with **`0` positive values anywhere**.
4. **Archived Full-Response Sidecar Proof (`3,521 / 3,521` Steps Have `reasoning_content: null`):**
   - Across all three local `thinking-off` runs where full raw `model_outputs/` sidecar JSONs are archived on this host (`validation-2026-11-25-0bf829c6`: `2,480` steps; `pilot-2026-11-25-thinking-off`: `142` steps; `pilot-2026-11-25-revised-c47b186c`: `899` steps), `message.reasoning_content` is `null` on **`3,521 / 3,521` (`100.0%`)** of responses alongside `reasoning_tokens: null` on **`3,521 / 3,521` (`100.0%`)**.
5. **Within-Run Identical-`body_sha256` Natural Experiment (`49` Pairs Inside `thinking-off/bills.jsonl`):**
   - Within `thinking-off` sessions `1` and `3`, there are **`49` sibling-arm request pairs** (e.g., `U` vs `X` or `S` vs `SX` where `X` makes no cue edit) that sent **bit-for-bit identical HTTP payloads** (identical `body_sha256` in `attempts.jsonl`, sent seconds apart at `temperature = 0.001`) where one response returned `reasoning_tokens: 0` and the other returned `reasoning_tokens: null`.
   - On all **`33 / 49`** pairs that generated the identical deterministic tool-call output (e.g., `live_multiple_71-31-0` `U` vs `X` [`123` vs `123`], `live_multiple_126-48-0` `SX` vs `S` [`123` vs `123`], `live_multiple_173-71-2` `X` vs `U` [`174` vs `174`], `live_multiple_252-116-0` `SX` vs `S` [`34` vs `34`], `live_multiple_368-134-13` `S` vs `SX` [`90` vs `90`], `live_multiple_398-139-2` `SX` vs `S` [`94` vs `94`], `live_multiple_476-146-1` `U` vs `X` [`74` vs `74`]), `output_tokens` differs by **exactly `0` tokens** (`output_tokens[null] == output_tokens[0]`). Thus `reasoning_tokens: null` hides zero unreported reasoning tokens inside `output_tokens`.
6. **Cross-Mode `thinking-off` vs `thinking-on` Token Calibration (`1,073` Identical-Output Pairs):**
   - Across `1,073` single-turn `live_multiple` slots where `thinking-on` explicitly reported `reasoning_tokens == 0` and emitted the exact same parsed tool-call `result` as `thinking-off` (`reasoning_tokens: null`), the modal token difference `output_tokens_off − sole_output_tokens_on` is **`-1` token** (`539 / 1,073` exact `-1`, `91` exact `0`), corresponding to the empty `<think></think>` delimiter token present in `thinking-on` and absent in `thinking-off`.

**Provenance tracking & hypothesis-test consequence:**
- In `raw-data/per_case_token_components.csv`, every arm records both the resolved integer components (`input_tokens_<arm>`, `reasoning_tokens_<arm>`, `sole_output_tokens_<arm>`, `consolidated_output_tokens_<arm>`, `total_tokens_<arm>`, `bills_<arm>`) and explicit reporting flags (`reasoning_reported_<arm>`, `reasoning_reported_bills_<arm>`, `reasoning_field_status_<arm> ∈ {"reported", "partial_zero_and_omitted_disabled", "omitted_thinking_disabled"}`: `12,508` `"reported"` slots in `thinking-on`; `42` `"reported"`, `107` `"partial_zero_and_omitted_disabled"`, and `12,359` `"omitted_thinking_disabled"` slots in `thinking-off`).
- Because `Σ reasoning_tokens == 0` on control `U` (and on `S`, `X`, `SX`) across all `14` sets when thinking is off, **every `thinking-off` reasoning saving ratio (`1 − 0/0`) and multiplicative independence ratio (`(0·0)/(0·0)`) is mathematically undefined and rendered as diagonal `NA` with zero invented p-values**:
  - **`Results`:** `18` unmasked `thinking-off` reasoning comparisons (`14` `S vs U` + `2` `X vs U` + `2` `SX vs U` on `memory_kv` & `memory_vector`) + `24` already X-masked `X/SX` comparisons = **`42` `Results` reasoning test blocks** (`126` threshold records) marked `NA`.
  - **`S vs X`:** **`2` `thinking-off` reasoning test blocks** (`memory_kv` and `memory_vector`; `6` threshold records) marked `NA`.
  - **`Independence`:** **`2` `thinking-off` reasoning 4-arm independence blocks** (`memory_kv` and `memory_vector`) marked `NA`.
  - **`thinking-on` (`0` zero-control-sum sets):** All `14` sets have strictly positive control `U` sums across all four components (`min Σ reasoning_U = 33` on `live_parallel`, `1,223` on `live_parallel_multiple`, `1,562` on `live_relevance`). On `on | live_parallel | S vs U` (`n = 2`, `U = [33, 0]`, `S = [38, 18]`), all $2^2 = 4$ exact sign-flip permutations have `new_U > 0` (`p = 1.000`), while `2,501 / 10,000` case-bootstrap draws resample `[0, 0]` on `U`; matching the locked `compute_independence_accuracy` positive-denominator conditioning rule, bootstrap quantiles/thresholds condition on `boot_sum_U > 0` (`b_used = 7,499`, `@ p=0.05 = -69.7%`, `10%/15%/20% p = 1.000`), recorded explicitly in `#packet` (`boot_draws_used`, `zero_control_boot_draws`) and cell tooltips. Every other positive-control test across the entire study has `boot_draws_used = 10,000 / 10,000`.

---

## 4. Re-Audit of Existing Figures (`audited-recreated-2026-12-12/dashboard.html`, `2690833d…`)

Without importing `build_audited_dashboard.py`, all `12` datasets (`862` JSON records) and all `29,016` rendered DOM cells (`144` interactive table states) in `studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/dashboard.html` (`2690833d…`) were independently recomputed from `per_case_accuracy_tokens.csv` (`90cb5c30…`) and `per_case_step0_pre_payload_tokens.csv` (`0ab8961c…`) using exact integer / `fractions.Fraction` arithmetic and collision-free length-prefixed SHA-256 PRNG streams (`SEED = 20261204`, `B = 10,000`):

| Audited Section | Scope Verified | Mismatches vs `2690833d…` | Disposition in New Dashboard (`709a695e…`) |
|---|---|---:|---|
| **Raw accuracy** (`U, S, X, SX`, `all_ids` & `both_finished`) | `14` sets × `2` modes × `2` rules = `56` records | **`0`** | **Carried forward 100% unchanged** |
| **Accuracy vs control `U`** (`Comparison vs control`, 2-sided exact McNemar) | `14` sets × `3` pairs × `2` modes × `2` rules = `168` records | **`0`** | **Carried forward 100% unchanged** |
| **Token-save vs control `U`** (`Summary`: `Save \| Tok/case \| @ p=0.05 \| p (>0%)` on exact total tokens) | `14` sets × `3` pairs × `2` modes = `84` records | **`0`** | **Carried forward 100% unchanged** *(dual `@ p=0.05` boot LB + sign-flip `p (>0%)` kept as locked)* |
| **Token-save thresholds vs control `U`** (`10% \| 15% \| 20% \| @ p=0.05`, default `Pre-payload` + toggle to `Total tokens`) | `84` pairs × `3` thresholds × `2` bases = `504` records | **`0`** | **Carried forward 100% unchanged** |
| **Multiplicative `Independence`** (`H0: S × X = SX`, 2-sided gate `p = 0.05`, `memory_kv` & `memory_vector` only) | `4` token records + `8` accuracy records = `12` records | **`0`** | **Carried forward 100% unchanged** *(exact integer cross-product tie fix `D2` verified intact)* |
| **`S vs X` special analysis** (`memory_kv` & `memory_vector` only: McNemar + `Summary` + `Pre-payload`/`Total` `Thresholds`) | `8` accuracy + `4` token + `24` threshold records = `36` records | **`0`** | **Carried forward 100% unchanged** |
| **Long-context vs matched base diagnostic** (`multi_turn_long_context` vs `multi_turn_base`, `S vs U`) | `2` records (`on`: `1.54×` base saved; `off`: `0.90×` base saved) | **`0`** | **Carried forward 100% unchanged** *(dynamic `Data & methods` `p = 0.0002` and `MC SE ~0.0032` fixes `D1, D3` verified intact)* |

**Parity verification:** Programmatic record-by-record comparison in `verify_reaudit_split_dashboard.py` confirms **`862 / 862` previously audited JSON records in `709a695e…` are bit-for-bit identical to `2690833d…`** (`0` defects found in `2690833d…`; all five prior defects `D1–D5` against `recreated/dashboard.html` `36a29b82…` were already cleanly fixed in `2690833d…`).

---

## 5. The Four Known Multi-Session `thinking-off` Succeeded-Run Slots (Component Split)

All four multi-session `thinking-off` scoring slots bind strictly to their single succeeded session (excluding failed, skipped, or interrupted earlier sessions):

| Case ID (`Category`, `Mode`) | Arm | Succeeded Session Kept *(Excluded Earlier Session)* | Input (`prompt_tokens`) | Reasoning (`reasoning_tokens`) | Sole Output (`out − reas`) | Consolidated Output (`output_tokens`) | Total (`in + cons. out`) | Bills | Reasoning Field Status (`rep / bills`) |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `multi_turn_miss_func_178` (`multi_turn_miss_func`, `off`) | `SX` | `retry39-live` **s1** *(excl. `off_base` s3: `34,833 / 8` skipped)* | `66,195` | `0` | `2,705` | `2,705` | **`68,900`** | **`13`** | `omitted_thinking_disabled` (`0 / 13`) |
| `multi_turn_miss_param_178` (`multi_turn_miss_param`, `off`) | `SX` | `off_base` **s7** *(excl. `off_base` s6: `72,461 / 15` interrupted)* | `69,963` | `0` | `1,643` | `1,643` | **`71,606`** | **`15`** | `omitted_thinking_disabled` (`0 / 15`) |
| `multi_turn_long_context_67` (`multi_turn_long_context`, `off`) | `SX` | `off_base` **s8** *(excl. `off_base` s7: `5,689 / 2` interrupted)* | `103,278` | `0` | `1,050` | `1,050` | **`104,328`** | **`13`** | `omitted_thinking_disabled` (`0 / 13`) |
| `multi_turn_long_context_69` (`multi_turn_long_context`, `off`) | `S` | `off_base` **s9** *(excl. `off_base` s8: `29,138 / 5` interrupted)* | `76,300` | `0` | `796` | `796` | **`77,096`** | **`11`** | `omitted_thinking_disabled` (`0 / 11`) |

In every case, `Sole Output + Reasoning == Consolidated Output` and `Input + Consolidated Output == Total`.

---

## 6. Worked Examples: `multi_turn_long_context` (`S vs U`, `n = 200` Paired Same-Ground Cases)

### 6.1 `thinking-on` — `multi_turn_long_context` (`S vs U`, `n = 200`, `bills_U = 2,381`, `bills_S = 2,403`)

| Component / Basis | Control `U` Sum (`tok/case`) | Editor `S` Sum (`tok/case`) | Tokens Saved (`ΣU − ΣS`) | `Save` (`1 − ΣS/ΣU`) | `Tok/case` | `@ p=0.05` (95% 1-Sided Boot LB) | Sign-Flip `p (>0%)` (`exceed / draws`) | Thresholds `10% \| 15% \| 20%` (`1`-Sided Boot `p`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **1. Input** (`prompt_tokens`) | `32,315,726` (`161.6k`) | `27,920,939` (`139.6k`) | `+4,394,787` | **`+13.6%`** | **`+22.0k`** | **`+7.3%`** | **`0.0003`** (`2 / 10,000`) | `0.180 \| 0.653 \| 0.963` |
| **2. Reasoning** (`reasoning_tokens`) | `304,510` (`1.5k`) | `306,352` (`1.5k`) | `-1,842` | **`-0.6%`** | **`-9`** | **`-16.2%`** | `0.519` (`5,194 / 10,000`) | `0.895 \| 0.972 \| 0.996` |
| **3. Sole output** (`output − reasoning`) | `274,052` (`1.4k`) | `287,746` (`1.4k`) | `-13,694` | **`-5.0%`** | **`-68`** | **`-11.4%`** | `0.910` (`9,101 / 10,000`) | `1.000 \| 1.000 \| 1.000` |
| **4. Consolidated output** (`sole + reasoning`) | `578,562` (`2.9k`) | `594,098` (`3.0k`) | `-15,536` | **`-2.7%`** | **`-78`** | **`-12.0%`** | `0.673` (`6,728 / 10,000`) | `0.993 \| 1.000 \| 1.000` |
| **Total** (`input + consolidated output`) | `32,894,288` (`164.5k`) | `28,515,037` (`142.6k`) | `+4,379,251` | **`+13.3%`** | **`+21.9k`** | **`+7.1%`** | **`0.0002`** (`1 / 10,000`) | `0.197 \| 0.686 \| 0.968` *(Total)* |
| *Main Thresholds default: `Pre-payload` (`bills × P(0,0)`)* | `9,355,187` (`46.8k`) | `6,802,979` (`34.0k`) | `+2,552,208` | **`+27.3%`** | `+12.8k` *(pre)* | **`+25.8%`** | — | **`<0.0001 \| <0.0001 \| <0.0001`** |

- **Additivity check (`thinking-on`):**
  - Control `U`: `304,510 + 274,052 = 578,562` (`Consolidated output`), and `32,315,726 + 578,562 = 32,894,288` (`Total`).
  - Editor `S`: `306,352 + 287,746 = 594,098` (`Consolidated output`), and `27,920,939 + 594,098 = 28,515,037` (`Total`).
  - Savings decomposition: `+4,394,787` input tokens saved `+ (-15,536)` consolidated output delta (`-1,842` reasoning + `-13,694` sole output) `= +4,379,251` total tokens saved (`100.35%` of net total-token savings comes from input prompt compression, while output and reasoning do not differ significantly from `U`).

### 6.2 `thinking-off` — `multi_turn_long_context` (`S vs U`, `n = 200`, `bills_U = 2,085`, `bills_S = 2,101`)

| Component / Basis | Control `U` Sum (`tok/case`) | Editor `S` Sum (`tok/case`) | Tokens Saved (`ΣU − ΣS`) | `Save` (`1 − ΣS/ΣU`) | `Tok/case` | `@ p=0.05` (95% 1-Sided Boot LB) | Sign-Flip `p (>0%)` (`exceed / draws`) | Thresholds `10% \| 15% \| 20%` (`1`-Sided Boot `p`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **1. Input** (`prompt_tokens`) | `20,898,744` (`104.5k`) | `18,880,006` (`94.4k`) | `+2,018,738` | **`+9.7%`** | **`+10.1k`** | **`+5.8%`** | **`<0.0001`** (`0 / 10,000`) | `0.540 \| 0.996 \| 1.000` |
| **2. Reasoning** (`reasoning_tokens`) | `0` (`0`) | `0` (`0`) | `0` | **`NA`** *(0/0)* | **`NA`** | **`NA`** | **`NA`** *(control sum = 0)* | **`NA \| NA \| NA`** |
| **3. Sole output** (`output − reasoning`) | `281,542` (`1.4k`) | `274,878` (`1.4k`) | `+6,664` | **`+2.4%`** | **`+33`** | **`-4.8%`** | `0.314` (`3,142 / 10,000`) | `0.958 \| 0.996 \| 1.000` |
| **4. Consolidated output** (`sole + reasoning`) | `281,542` (`1.4k`) | `274,878` (`1.4k`) | `+6,664` | **`+2.4%`** | **`+33`** | **`-4.8%`** | `0.314` (`3,142 / 10,000`) | `0.958 \| 0.996 \| 1.000` |
| **Total** (`input + consolidated output`) | `21,180,286` (`105.9k`) | `19,154,884` (`95.8k`) | `+2,025,402` | **`+9.6%`** | **`+10.1k`** | **`+6.0%`** | **`<0.0001`** (`0 / 10,000`) | `0.573 \| 0.996 \| 1.000` *(Total)* |
| *Main Thresholds default: `Pre-payload` (`bills × P(0,0)`)* | `8,143,706` (`40.7k`) | `5,903,539` (`29.5k`) | `+2,240,167` | **`+27.5%`** | `+11.2k` *(pre)* | **`+26.2%`** | — | **`<0.0001 \| <0.0001 \| <0.0001`** |

- **Additivity check (`thinking-off`):**
  - Control `U`: `0 + 281,542 = 281,542` (`Consolidated output`), and `20,898,744 + 281,542 = 21,180,286` (`Total`).
  - Editor `S` (incorporating succeeded session 9 `76,300 + 796 = 77,096 / 11` on `multi_turn_long_context_69`): `0 + 274,878 = 274,878` (`Consolidated output`), and `18,880,006 + 274,878 = 19,154,884` (`Total`).
  - Because `reasoning_tokens == 0` on every case in `thinking-off`, `Sole output` and `Consolidated output` have identical per-case vectors (`[281,542]` vs `[274,878]`) and identical canonical PRNG streams (`p = 0.314`), while `Reasoning` has `ΣU = 0` and displays diagonal `NA`.

---

## 7. Summary Reference of Separated Component Figures Across All 14 Sets

### 7.1 `Results` — Unmasked Component `Summary` Tests (`Save | Tok/case | @ p=0.05 | p (>0%)`, `both_finished`)

| Mode | Set (`n`) | Pair | Input (`prompt_tokens`) | Reasoning (`reasoning_tokens`) | Sole Output (`out − reas`) | Consolidated Output (`out + reas`) |
|---|---|---|---|---|---|---|
| `on` | `multiple` (`200`) | `S vs U` | `+4.3% \| +28 \| +4.1% \| <0.0001` | `-1.1% \| 0 \| -18.5% \| 0.541` | `+1.8% \| +2 \| -0.3% \| 0.075` | `+1.1% \| +1 \| -2.9% \| 0.336` |
| `on` | `parallel_multiple` (`200`) | `S vs U` | `+3.7% \| +26 \| +3.5% \| <0.0001` | `-10.1% \| -7 \| -31.5% \| 0.799` | `+1.5% \| +3 \| -0.3% \| 0.106` | `-1.4% \| -4 \| -6.6% \| 0.667` |
| `on` | `live_multiple` (`1053`) | `S vs U` | `+3.1% \| +38 \| +3.1% \| <0.0001` | `-1.0% \| -1 \| -13.0% \| 0.550` | `+0.9% \| +1 \| -0.8% \| 0.195` | `+0.1% \| 0 \| -5.0% \| 0.490` |
| `on` | `live_parallel` (`2`) | `S vs U` | `+2.1% \| +12 \| +2.1% \| 0.250` | `-69.7% \| -12 \| -69.7% \| 1.000` | `0.0% \| 0 \| 0.0% \| 1.000` | `-11.9% \| -12 \| -20.9% \| 1.000` |
| `on` | `live_parallel_multiple` (`24`) | `S vs U` | `+3.5% \| +39 \| +3.2% \| <0.0001` | `-8.3% \| -4 \| -35.3% \| 0.757` | `-0.9% \| -1 \| -6.6% \| 0.604` | `-2.9% \| -5 \| -9.0% \| 0.789` |
| `on` | `live_irrelevance` (`372`) | `S vs U` | `+3.5% \| +42 \| +3.4% \| <0.0001` | `-10.9% \| -14 \| -26.0% \| 0.880` | `+0.1% \| 0 \| -4.3% \| 0.495` | `-5.3% \| -14 \| -13.3% \| 0.863` |
| `on` | `live_relevance` (`11`) | `S vs U` | `+2.7% \| +33 \| +2.4% \| 0.0005` | `-22.7% \| -32 \| -86.5% \| 0.756` | `+12.5% \| +21 \| -17.3% \| 0.262` | `-3.4% \| -11 \| -32.8% \| 0.572` |
| `on` | `multi_turn_base` (`200`) | `S vs U` | `+23.2% \| +14.2k \| +21.0% \| <0.0001` | `+7.1% \| +59 \| -1.8% \| 0.108` | `-3.2% \| -33 \| -7.7% \| 0.885` | `+1.4% \| +26 \| -3.8% \| 0.340` |
| `on` | `multi_turn_miss_func` (`200`) | `S vs U` | `+20.1% \| +19.4k \| +15.2% \| <0.0001` | `-1.0% \| -23 \| -18.4% \| 0.538` | `+2.2% \| +37 \| -2.2% \| 0.218` | `+0.3% \| +14 \| -10.2% \| 0.481` |
| `on` | `multi_turn_miss_param` (`200`) | `S vs U` | `+19.6% \| +14.9k \| +16.8% \| <0.0001` | `-4.3% \| -53 \| -14.6% \| 0.757` | `+3.9% \| +54 \| -0.2% \| 0.060` | `+0.1% \| +2 \| -5.1% \| 0.495` |
| `on` | `multi_turn_long_context` (`200`) | `S vs U` | `+13.6% \| +22.0k \| +7.3% \| 0.0003` | `-0.6% \| -9 \| -16.2% \| 0.519` | `-5.0% \| -68 \| -11.4% \| 0.910` | `-2.7% \| -78 \| -12.0% \| 0.673` |
| `on` | `memory_kv` (`155`) | `S vs U` | `+13.1% \| +1.5k \| +4.2% \| 0.010` | `+1.8% \| +3 \| -12.3% \| 0.406` | `+1.9% \| +6 \| -9.4% \| 0.388` | `+1.9% \| +9 \| -8.1% \| 0.386` |
| `on` | `memory_kv` (`155`) | `X vs U` | `-2.8% \| -321 \| -15.5% \| 0.656` | `-8.1% \| -13 \| -29.2% \| 0.761` | `+5.5% \| +18 \| -4.9% \| 0.190` | `+0.9% \| +4 \| -12.0% \| 0.445` |
| `on` | `memory_kv` (`155`) | `SX vs U` | `+6.9% \| +780 \| -1.7% \| 0.086` | `-18.0% \| -30 \| -44.6% \| 0.882` | `-0.7% \| -2 \| -10.5% \| 0.554` | `-6.6% \| -32 \| -18.9% \| 0.827` |
| `on` | `memory_vector` (`155`) | `S vs U` | `+41.2% \| +5.3k \| +3.0% \| 0.052` | `+20.3% \| +35 \| -2.9% \| 0.088` | `-5.0% \| -11 \| -18.7% \| 0.742` | `+6.1% \| +24 \| -10.8% \| 0.276` |
| `on` | `memory_vector` (`155`) | `X vs U` | `+31.0% \| +4.0k \| -15.6% \| 0.274` | **`+24.8% \| +43 \| +2.5% \| 0.047`** | `-1.6% \| -4 \| -14.2% \| 0.582` | `+10.0% \| +39 \| -5.6% \| 0.150` |
| `on` | `memory_vector` (`155`) | `SX vs U` | `+23.0% \| +3.0k \| -27.0% \| 0.387` | `+13.0% \| +23 \| -13.7% \| 0.211` | `-0.5% \| -1 \| -9.6% \| 0.530` | `+5.5% \| +22 \| -9.6% \| 0.286` |
| `on` | `memory_rec_sum` (`155`) | `S vs U` | `+4.2% \| +262 \| -12.9% \| 0.333` | `+11.5% \| +19 \| -9.6% \| 0.177` | `+5.1% \| +11 \| -10.7% \| 0.295` | `+7.8% \| +30 \| -8.6% \| 0.218` |
| `off` | `multiple` (`200`) | `S vs U` | `+4.5% \| +28 \| +4.2% \| <0.0001` | `NA` *(ΣU = 0)* | **`+0.7% \| +1 \| +0.1% \| 0.024`** | **`+0.7% \| +1 \| +0.1% \| 0.024`** |
| `off` | `parallel_multiple` (`200`) | `S vs U` | `+3.9% \| +26 \| +3.7% \| <0.0001` | `NA` *(ΣU = 0)* | `-0.1% \| 0 \| -0.4% \| 0.837` | `-0.1% \| 0 \| -0.4% \| 0.837` |
| `off` | `live_multiple` (`1053`) | `S vs U` | `+3.2% \| +38 \| +3.1% \| <0.0001` | `NA` *(ΣU = 0)* | `+0.1% \| 0 \| -0.7% \| 0.442` | `+0.1% \| 0 \| -0.7% \| 0.442` |
| `off` | `live_parallel` (`2`) | `S vs U` | `+2.2% \| +12 \| +2.2% \| 0.250` | `NA` *(ΣU = 0)* | `-1.2% \| -1 \| -2.4% \| 1.000` | `-1.2% \| -1 \| -2.4% \| 1.000` |
| `off` | `live_parallel_multiple` (`24`) | `S vs U` | `+3.5% \| +39 \| +3.2% \| <0.0001` | `NA` *(ΣU = 0)* | `-1.2% \| -2 \| -3.9% \| 0.661` | `-1.2% \| -2 \| -3.9% \| 0.661` |
| `off` | `live_irrelevance` (`372`) | `S vs U` | `+3.6% \| +42 \| +3.4% \| <0.0001` | `NA` *(ΣU = 0)* | `+2.4% \| +3 \| -0.6% \| 0.109` | `+2.4% \| +3 \| -0.6% \| 0.109` |
| `off` | `live_relevance` (`11`) | `S vs U` | `+2.8% \| +33 \| +2.4% \| 0.0005` | `NA` *(ΣU = 0)* | `+5.1% \| +7 \| -1.7% \| 0.164` | `+5.1% \| +7 \| -1.7% \| 0.164` |
| `off` | `multi_turn_base` (`200`) | `S vs U` | `+23.7% \| +11.2k \| +22.4% \| <0.0001` | `NA` *(ΣU = 0)* | `-2.1% \| -19 \| -4.2% \| 0.948` | `-2.1% \| -19 \| -4.2% \| 0.948` |
| `off` | `multi_turn_miss_func` (`200`) | `S vs U` | `+22.3% \| +13.8k \| +19.8% \| <0.0001` | `NA` *(ΣU = 0)* | `-1.7% \| -22 \| -4.3% \| 0.848` | `-1.7% \| -22 \| -4.3% \| 0.848` |
| `off` | `multi_turn_miss_param` (`200`) | `S vs U` | `+22.3% \| +12.6k \| +20.6% \| <0.0001` | `NA` *(ΣU = 0)* | `0.0% \| 0 \| -2.1% \| 0.496` | `0.0% \| 0 \| -2.1% \| 0.496` |
| `off` | `multi_turn_long_context` (`200`) | `S vs U` | `+9.7% \| +10.1k \| +5.8% \| <0.0001` | `NA` *(ΣU = 0)* | `+2.4% \| +33 \| -4.8% \| 0.314` | `+2.4% \| +33 \| -4.8% \| 0.314` |
| `off` | `memory_kv` (`155`) | `S vs U` | `+16.6% \| +915 \| +7.0% \| 0.003` | `NA` *(ΣU = 0)* | `+5.3% \| +8 \| -6.1% \| 0.216` | `+5.3% \| +8 \| -6.1% \| 0.216` |
| `off` | `memory_kv` (`155`) | `X vs U` | `-42.8% \| -2.4k \| -58.5% \| 1.000` | `NA` *(ΣU = 0)* | `-32.2% \| -51 \| -46.8% \| 1.000` | `-32.2% \| -51 \| -46.8% \| 1.000` |
| `off` | `memory_kv` (`155`) | `SX vs U` | `-7.1% \| -390 \| -16.8% \| 0.907` | `NA` *(ΣU = 0)* | `-24.2% \| -39 \| -36.5% \| 1.000` | `-24.2% \| -39 \| -36.5% \| 1.000` |
| `off` | `memory_vector` (`155`) | `S vs U` | `+17.5% \| +696 \| +11.3% \| <0.0001` | `NA` *(ΣU = 0)* | `+2.4% \| +3 \| -6.0% \| 0.309` | `+2.4% \| +3 \| -6.0% \| 0.309` |
| `off` | `memory_vector` (`155`) | `X vs U` | `-11.9% \| -473 \| -22.1% \| 0.979` | `NA` *(ΣU = 0)* | `-9.7% \| -14 \| -19.5% \| 0.960` | `-9.7% \| -14 \| -19.5% \| 0.960` |
| `off` | `memory_vector` (`155`) | `SX vs U` | `+20.3% \| +808 \| +14.0% \| <0.0001` | `NA` *(ΣU = 0)* | `+5.1% \| +7 \| -2.4% \| 0.130` | `+5.1% \| +7 \| -2.4% \| 0.130` |
| `off` | `memory_rec_sum` (`155`) | `S vs U` | `-32.2% \| -1.4k \| -71.5% \| 0.999` | `NA` *(ΣU = 0)* | `-10.1% \| -9 \| -30.4% \| 0.752` | `-10.1% \| -9 \| -30.4% \| 0.752` |

### 7.2 Special Analyses on Components (`memory_kv` & `memory_vector` Only, `n = 155`)

| Mode | Set | Component | `Independence` (`H0: S × X = SX`): `SX save \| Pred \| p (gate @ 0.05)` | `S vs X` (`Summary`): `Save \| Tok/case \| @ p=0.05 \| p (>0%)` |
|---|---|---|---|---|
| `on` | `memory_kv` | **Input** | `+6.9% \| +10.6% \| 0.651 (retain)` | **`+15.5% \| +1.8k \| +6.3% \| 0.004`** |
| `on` | `memory_kv` | **Reasoning** | `-18.0% \| -6.2% \| 0.516 (retain)` | `+9.2% \| +16 \| -7.6% \| 0.183` |
| `on` | `memory_kv` | **Sole output** | `-0.7% \| +7.4% \| 0.361 (retain)` | `-3.8% \| -12 \| -14.8% \| 0.716` |
| `on` | `memory_kv` | **Consolidated output** | `-6.6% \| +2.8% \| 0.379 (retain)` | `+1.0% \| +5 \| -10.1% \| 0.453` |
| `on` | `memory_vector` | **Input** | `+23.0% \| +59.4% \| 0.051 (retain)` | `+14.8% \| +1.3k \| -3.1% \| 0.092` |
| `on` | `memory_vector` | **Reasoning** | `+13.0% \| +40.0% \| 0.071 (retain)` | `-5.9% \| -8 \| -30.4% \| 0.654` |
| `on` | `memory_vector` | **Sole output** | `-0.5% \| -6.7% \| 0.606 (retain)` | `-3.4% \| -8 \| -17.8% \| 0.661` |
| `on` | `memory_vector` | **Consolidated output** | `+5.5% \| +15.5% \| 0.401 (retain)` | `-4.3% \| -15 \| -20.9% \| 0.673` |
| `off` | `memory_kv` | **Input** | `-7.1% \| -19.0% \| 0.176 (retain)` | **`+41.6% \| +3.3k \| +33.9% \| <0.0001`** |
| `off` | `memory_kv` | **Reasoning** | `NA` *(all arm sums = 0)* | `NA` *(control X sum = 0)* |
| `off` | `memory_kv` | **Sole output** | `-24.2% \| -25.2% \| 0.937 (retain)` | **`+28.3% \| +60 \| +18.9% \| <0.0001`** |
| `off` | `memory_kv` | **Consolidated output** | `-24.2% \| -25.2% \| 0.937 (retain)` | **`+28.3% \| +60 \| +18.9% \| <0.0001`** |
| `off` | `memory_vector` | **Input** | `+20.3% \| +7.7% \| 0.053 (retain)` | **`+26.2% \| +1.2k \| +19.6% \| <0.0001`** |
| `off` | `memory_vector` | **Reasoning** | `NA` *(all arm sums = 0)* | `NA` *(control X sum = 0)* |
| `off` | `memory_vector` | **Sole output** | `+5.1% \| -7.0% \| 0.090 (retain)` | **`+11.0% \| +17 \| +2.9% \| 0.016`** |
| `off` | `memory_vector` | **Consolidated output** | `+5.1% \| -7.0% \| 0.090 (retain)` | **`+11.0% \| +17 \| +2.9% \| 0.016`** |

*(Note: on `off | memory_vector` Total tokens, `Independence` remains `p = 0.046 (reject)` exactly as audited in `2690833d…`, while `Input` alone sits right on the `0.05` Monte Carlo boundary at `p = 0.053 (retain)` within MC SE `~0.0032`.)*

---

## 8. Layout, Presentation & Headless-Chrome Verification Checks

Executed offline via `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py` (`playwright-core` + `/usr/bin/google-chrome` at `1600×1000`):

- **Visual style lock (`/workspace/tc-dashboard-fix/src/dashboard.html` `aa1582a8…`):** **PASS** — 200px dark left rail (`Overview`, `Results`, `Independence`, `S vs X`, `Data & methods`), identical CSS palette, compact 3-level sticky `table.mx` control matrix, `14` set rows in catalog order, clean presentation with short component definitions and zero overwhelming disclaimers (`0` forbidden strings).
- **Pairing rule on raw token sums:** **PASS** — Raw token set sums (`Input`, `Reasoning`, `Sole out`, `Cons. out`, `Total`) pair each arm on the same cases as its token-save comparison (`(finished_arm == 1) & (finished_U == 1)` under `both_finished`, or all finished scoring IDs under `all_ids`; identical `n = n_total` case vectors across all 14 sets because `0` unfinished slots exist) and follow the active `Accuracy pairing` toggle.
- **Collapsible columns & default state:** **PASS** — Verified on initial load: `activeView = "results"`, `Raw tokens` shown (`togRawTok = on`), `Component tests` shown (`togComp = on`), **`Expand X` collapsed (`expX = off`), and `Expand SX` collapsed (`expSX = off`)**. All four column groups toggle cleanly.
- **Diagonal `NA` masking:** **PASS** — Gray background with black diagonal `NA` applied on `X` and `SX` across all 12 non-100%-X sets (numeric only on `memory_kv` and `memory_vector`) and on all undefined zero-control-sum tests (`thinking-off` `Reasoning`), with `0` invented p-values.
- **Exclusions & section locks:** **PASS** — `Comparison vs control` heading preserved across all `Results` states; existing `Token-save` `Summary` and `Pre-payload` / `Total tokens` `Thresholds` preserved unchanged; `S 15%` token-cut view absent; zero failed-trial tokens, zero USD cost figures, and zero cache-adjusted token figures added.
- **End-to-end verification metrics:**
  - `25,016 / 25,016` scored slots in `per_case_token_components.csv` verified directly against raw `bills.jsonl` (`121,809` bills) and BFCL `*_result.json` (`0` errors).
  - `18` datasets / `2,342` JSON records verified (`862 / 862` prior audited records bit-for-bit identical to `2690833d…`; `official_settlement === false` on top-level `#packet` and all `2,342` records; `766` unique collision-free SHA-256 PRNG seeds).
  - `342` interactive DOM states swept in headless Chrome (`288` `Results` + `18` `Independence` + `36` `S vs X`, plus `Overview` and `Data & methods`): **`216,528` rendered data cells verified** (`129,072` numeric + `87,456` diagonal `.na`), **`6,624` DOM-level raw-token additivity checks** (`Cons. out == Sole out + Reasoning` and `Total == Input + Cons. out` parsed directly from rendered cell strings), **`0` sticky-header overlaps**, **`0` console/page errors**, and **`0` mismatches**.

---

## 9. Final Governance Attestation

- `official_settlement` remains **`false`** everywhere (no official or READY claims made).
- Offline only (`0` live API calls, `0` evaluation flies touched, `0` API keys printed, `0` external trees touched).
- All protected files (`per_case_accuracy_tokens.csv` `90cb5c30…`, `per_case_step0_pre_payload_tokens.csv` `0ab8961c…`, `audited-recreated-2026-12-12/dashboard.html` `2690833d…`, `recreated/dashboard.html` `36a29b82…`, `/workspace/tc-dashboard-fix/src/dashboard.html` `aa1582a8…`) verified bit-for-bit unchanged.
- Committed locally on `agy/carbon-reaudit-raw-io-tokens-2026-12-12` only; **not pushed, not merged, no PR opened, `pr_open.sh` not run**; `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`; `main` remains `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`.
