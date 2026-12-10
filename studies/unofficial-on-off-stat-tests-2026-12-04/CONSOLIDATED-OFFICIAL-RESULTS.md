# Consolidated Official Results — Thinking-On and Thinking-Off Full-Set Flies (4 Dec 2026)

> **OFFICIAL RESULTS OF THESE FLIES · NOT OEP v1.1 SETTLEMENT · NOT READY**
>
> - **Acceptance:** On **2026-12-04 at ~10:16 HKT** (`Asia/Hong_Kong`), Jacky accepted the completed thinking-on and thinking-off full-set results, including the statistical hypothesis tests in this folder, as the **official results of those completed flies**.
> - **Protocol & readiness pin:** `official_settlement` remains boolean **`false`** in every committed manifest, JSON, CSV, and script. This is **NOT Official Evaluation Protocol v1.1 settlement**, does **NOT** extend OEP v1.1, is **NOT READY**, does **NOT** alter live `run.json` or source `OFFICIAL_SETTLEMENT`, and does **NOT** authorize paid inference.
> - **Historical naming:** The folder name (`unofficial-on-off-stat-tests-2026-12-04`) and the banners inside archived [`REPORT.md`](./REPORT.md) retain `"unofficial"` because that is how the original fly and statistical packets were produced. [`REPORT.md`](./REPORT.md) is preserved as archived on PR #35 (not overwritten by this consolidation; its only change from the `120,451`-byte manifest snapshot is the 2-line 4 Dec acceptance banner prepended in commit `08f7c9cd`, to `120,819` bytes, with all numbers unchanged).

---

## 1. Acceptance, Dashboard Chrome, and Scope

1. **Results acceptance (2026-12-04 ~10:16 HKT):** Recorded in [`SETTLEMENT.md`](./SETTLEMENT.md) (and source acceptance note `/home/box/cos/official-results-acceptance-2026-12-04/SETTLEMENT.md`).
2. **Dashboard acceptance & single-file delivery:**
   - Jacky accepted the dashboard chrome and data binding at **2026-12-04 10:30:54 HKT** (*"Looks good."*).
   - On **2026-12-05 ~00:14 HKT**, Jacky requested a single self-contained HTML file ([`dashboard.html`](./dashboard.html)) instead of a served multi-file site so he can place it on Backblaze B2 later.
   - [`dashboard.html`](./dashboard.html) keeps the accepted chrome banner **`OFFICIAL RESULTS OF THESE FLIES · NOT OEP v1.1 SETTLEMENT · NOT READY`** and is strictly generated from [`data/dashboard_data.json`](./data/dashboard_data.json) and [`packet_manifest.json`](./packet_manifest.json) via [`build_dashboard_html.py`](./build_dashboard_html.py) (no hand-typed statistics in the HTML).
3. **Read-only source evaluate packets (never copied into git):**
   - Thinking-on: `/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830`
   - Thinking-off: `/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226`
   - Acceptance note: `/home/box/cos/official-results-acceptance-2026-12-04/SETTLEMENT.md`
4. **Completion denominators (4 arms: `U`, `S`, `X`, `SX`; 14 scoring sets; 3,127 scoring cases/mode):**
   - **Thinking-on:** `12,508 / 12,508` scoring slots finished (`0` skips); four-arm complete-case `N = 3,127`.
   - **Thinking-off:** **`12,913` of `12,952`** unique slots finished across the fly with **`39` skips** (8 prerequisite skips including `memory_rec_sum_prereq_2-customer-2` on arm `U`, plus 31 scoring skips: 30 `memory_rec_sum` customer questions `0`–`29` never run on `U` and 1 `multi_turn_miss_func_178` on `SX`); `12,477 / 12,508` scoring slots finished. Preferred four-arm complete-case token `N = 3,096` (pairwise `S vs U` and `X vs U` token `N = 3,097`).

---

## 2. Locked Statistical Methods

- **14 scoring sets & 6 directed pairs (`A vs B`):** `S vs U`, `X vs U`, `SX vs U`, `S vs X`, `S vs SX`, `X vs SX`. Thinking-on and thinking-off are analyzed separately and never pooled together.
- **Pooled weighting (`POOLED_ALL_SCORING`):** Pools all scoring questions rather than averaging set rows equally. **Pooled accuracy is weighted by set size (question count)**, whereas **pooled token savings (`1 − ΣT_A / ΣT_B`) is a ratio of token sums and therefore weighted by baseline token mass (`ΣT_B`)**, not by question count.
- **Accuracy (two-sided):** Paired McNemar exact test on discordant case pairs; `Δ = accuracy(A) − accuracy(B)` in percentage points (pp). Thinking-off reports two pairing rules side by side: `all_ids` (skip counts as incorrect; pooled `N = 3,127`, the **headline**) and `both_finished` (`N = 3,097` for `S vs U` and `X vs U`; `N = 3,096` for `SX vs U`; `N = 3,126` for `S vs SX` and `X vs SX`; `N = 3,127` for `S vs X`).
- **Tokens (one-sided, `H1: savings > 0`):**
  - Estimand: `savings = 1 − ΣT_A / ΣT_B` (ratio of cohort means on cases where both arms finished; positive means arm `A` used fewer tokens than arm `B`). `total_tokens = prompt_tokens + output_tokens` (reasoning tokens sit inside `output_tokens`).
  - p-value: paired case-level sign-flip permutation, exact enumeration when `n ≤ 16` (`live_parallel` `n=2`, `live_relevance` `n=11`), otherwise Monte Carlo with `10,000` draws and add-one correction `(1 + k) / 10,001`.
  - **"Savings at p = 0.05" (primary result shown first):** One-sided 95% lower confidence bound = 5th percentile of a paired case-level bootstrap (`B = 10,000`, seed derived from `20261204`). The **point estimate** is secondary.
- **Multiplicity:** Raw p-values are primary; Benjamini–Hochberg FDR (`p_bh_fdr`) is a sensitivity only, computed within each `(thinking_mode, pairing_rule)` family for accuracy and within each `thinking_mode` family for tokens across **all scopes in each table × 6 pairs** — not just the 14 scoring sets. Each family also includes `POOLED_ALL_SCORING`, `POOLED_FOUR_ARM_COMPLETE_CASE` (thinking-off), the 3 group scopes (`GROUP_single_turn`, `GROUP_multi_turn`, `GROUP_memory`), and the 2 leave-one-out largest-`U` sensitivity scopes (`SENSITIVITY_memory_vector_*`, `SENSITIVITY_memory_kv_*`), giving **`m = 120`** tests across `20` scopes in thinking-on (`all_ids` accuracy; tokens) and **`m = 126`** tests per family across `21` scopes in thinking-off (`all_ids` accuracy, `both_finished` accuracy, and tokens). Including overlapping aggregate and sensitivity scopes changes both `m` and the p-value ranks, so `p_bh_fdr` can move in either direction relative to adjusting across the 14 scoring sets (`84` rows) alone (disclosure caveat, not a numerical error). On these tables, switching between the wider family and the 14-scoring-set family does not move any set-level row across BH `0.05`. Some set-level rows are `BH < 0.05` under both definitions, including thinking-off `memory_rec_sum` `both_finished` SX vs U (`BH q = 0.0083`).
- **Special tests:**
  1. `S vs U` against `15%` (`total_tokens` and input `prompt_tokens`), percentile bootstrap one-sided (`> 15%`) and two-sided (`= 15%`) p-values.
  2. `X`-cue stratification via `tools_sha256` equality on sent requests (`X vs U`, and `SX vs S` where `U` skipped): records whether an X cue appeared in the presented tools, **not** whether the model acted on it.
  3. Independence (`S × X = SX`): tokens on log-ratio multiplicative scale (`log(SX) + log(U) − log(S) − log(X)`, two-sided bootstrap); accuracy on additive pp scale (`SX − S − X + U`, two-sided sign-flip permutation).

---

## 3. Independent Verification Audit

An independent recomputation was performed directly from [`data/per_case_accuracy_tokens.csv`](./data/per_case_accuracy_tokens.csv) (checked out on PR #35 tip `c28e82ad8454aebfb952f2c8e5690a61ff4c3e32`) without trusting `dashboard.html` or the packet's own `verify_result.json` as proof:

- **Provenance boundary (secondhand raw-packet step):** The read-only source evaluate packets under `/home/box/cos/...` are **not** mounted on this remote verification VM and were never copied into git. Consequently, **upstream aggregation from raw packets (`result/`, `score/`, `bills.jsonl`, `attempts.jsonl`) into `data/per_case_accuracy_tokens.csv` (SHA-256 `6ec92559628e...`) was NOT independently rechecked here**; that step remains secondhand, resting solely on the box run's archived [`verify_result.json`](./verify_result.json) (**587 checks, 0 failed**). Every downstream calculation from [`data/per_case_accuracy_tokens.csv`](./data/per_case_accuracy_tokens.csv) through all 9 test CSVs, [`data/dashboard_data.json`](./data/dashboard_data.json), [`REPORT.md`](./REPORT.md) §6.1–§6.5, and [`dashboard.html`](./dashboard.html) was independently recomputed on this VM.
- **Deterministic & CSV/JSON/HTML consistency (0 numerical mismatches):**
  - `data/per_case_accuracy_tokens.csv`: `6,254` rows verified (`3,127 × 2`); `prompt + output == total` on all `24,985` finished slots; blank tokens on all `31` skipped scoring slots; `0` `x_fired` vs `sx_x_fired` conflicts; `x_cue_present` identical across modes for all `3,127` IDs; `official_settlement` false on every row.
  - `data/accuracy_pairwise_tests.csv` (`372` rows): **0 mismatches** across counts, accuracy %, `Δ pp`, discordant cells, McNemar exact `p`, BH FDR `q`, and `low_power_flag`.
  - `data/token_pairwise_tests.csv` (`246` rows) & all 7 special-test CSVs (`41` 15% rows, `41` prompt-token rows, `41` token-independence rows, `62` accuracy-independence rows, `30` X-fire summary rows, `90` X-fire strata accuracy rows, `70` X-fire strata token rows): **0 deterministic mismatches**, including exact sign-flip enumeration for `n ≤ 16`.
  - Independent Monte Carlo verification (`B = 10,000` independent xoshiro128++ draws across `1,915` stochastic checks covering permutation p-values, bootstrap 5th-percentile bounds, two-sided 95% CIs, 15% tests, and independence p-values): **0 outliers flagged**.
  - CSV vs [`data/dashboard_data.json`](./data/dashboard_data.json) (`datasets.*.records`): **0 mismatches**.
  - [`dashboard.html`](./dashboard.html) vs `dashboard_data.json`, `packet_manifest.json`, `dashboard_src/dash.css`, and `dashboard_src/app.js`: exact match on embedded `#packet`, `#manifest`, CSS, JS, and banner chrome (`OFFICIAL RESULTS OF THESE FLIES`, `NOT OEP v1.1 SETTLEMENT`, `NOT READY`). Running `python3 build_dashboard_html.py` in an isolated copy reproduced `dashboard.html` byte-for-byte identically (up to CSV mtime snapshot timestamp `4 Dec 2026 09:49 HKT`).
  - [`REPORT.md`](./REPORT.md) §6.1–§6.5 (`582` table rows): **0 numerical mismatches** against the CSVs.
  - [`packet_manifest.json`](./packet_manifest.json): 17 of 18 listed files match SHA-256 and byte count identically; [`REPORT.md`](./REPORT.md) is `120,819` bytes (vs `120,451` bytes in `packet_manifest.json`) only because PR #35 commit `08f7c9cd` prepended the 2-line 4 Dec acceptance banner with all numbers unchanged.
- **Non-numerical UI/schema observations in `dashboard.html` (all numbers exact):**
  1. `dashboard_src/app.js` defaults thinking-off accuracy pairing to `both_finished`; select `All-ids` in the `Accuracy pairing` toggle to view the `N = 3,127` headline table (Overview's left-side `correct / n` arm counts always display `all_ids`).
  2. `data/s_vs_u_prompt_token_tests.csv` omits a `threshold` column (its p-values test against `0.15`), so switching `S vs 15% reduction` to `Input (prompt) tokens` displays `—` for the reference threshold label and omits the dashed `15%` line while displaying the exact 0.15-tested p-values.
  3. On `S and X in SX`, selecting `All-ids` in thinking-off pairs `all_ids` accuracy interactions beside four-arm complete-case token `n` (`3,096` pooled).

---

## 4. Verified Pairwise Results

### 4.1 Pooled Accuracy (Two-Sided McNemar Exact; Weighted by Set Size)

**On the headline pooled scope (`POOLED_ALL_SCORING`), no pairwise accuracy difference is statistically significant at `p < 0.05` in either thinking mode** (thinking-on `N = 3,127`; thinking-off `all_ids` `N = 3,127` and pairwise `both_finished` `N = 3,096–3,127`).

| Mode & rule | Pair (A vs B) | n | A correct | B correct | Δ pp (A−B) | Disc. A✓B✗ / A✗B✓ | McNemar p | BH q (sens.) |
|---|---|---|---|---|---|---|---|---|
| Thinking-on (`all_ids`) | S vs U | 3,127 | 2,240/3,127 (71.63%) | 2,260/3,127 (72.27%) | -0.64 | 184/204 | 0.3348 | 1.0000 |
| Thinking-on (`all_ids`) | X vs U | 3,127 | 2,233/3,127 (71.41%) | 2,260/3,127 (72.27%) | -0.86 | 183/210 | 0.1896 | 1.0000 |
| Thinking-on (`all_ids`) | SX vs U | 3,127 | 2,230/3,127 (71.31%) | 2,260/3,127 (72.27%) | -0.96 | 195/225 | 0.1570 | 1.0000 |
| Thinking-on (`all_ids`) | S vs X | 3,127 | 2,240/3,127 (71.63%) | 2,233/3,127 (71.41%) | +0.22 | 213/206 | 0.7695 | 1.0000 |
| Thinking-on (`all_ids`) | S vs SX | 3,127 | 2,240/3,127 (71.63%) | 2,230/3,127 (71.31%) | +0.32 | 199/189 | 0.6478 | 1.0000 |
| Thinking-on (`all_ids`) | X vs SX | 3,127 | 2,233/3,127 (71.41%) | 2,230/3,127 (71.31%) | +0.10 | 203/200 | 0.9207 | 1.0000 |
| Thinking-off (`all_ids`, headline) | S vs U | 3,127 | 2,195/3,127 (70.20%) | 2,198/3,127 (70.29%) | -0.10 | 150/153 | 0.9086 | 1.0000 |
| Thinking-off (`all_ids`, headline) | X vs U | 3,127 | 2,212/3,127 (70.74%) | 2,198/3,127 (70.29%) | +0.45 | 128/114 | 0.4034 | 1.0000 |
| Thinking-off (`all_ids`, headline) | SX vs U | 3,127 | 2,226/3,127 (71.19%) | 2,198/3,127 (70.29%) | +0.90 | 153/125 | 0.1052 | 0.5763 |
| Thinking-off (`all_ids`, headline) | S vs X | 3,127 | 2,195/3,127 (70.20%) | 2,212/3,127 (70.74%) | -0.54 | 148/165 | 0.3658 | 1.0000 |
| Thinking-off (`all_ids`, headline) | S vs SX | 3,127 | 2,195/3,127 (70.20%) | 2,226/3,127 (71.19%) | -0.99 | 112/143 | 0.0601 | 0.4453 |
| Thinking-off (`all_ids`, headline) | X vs SX | 3,127 | 2,212/3,127 (70.74%) | 2,226/3,127 (71.19%) | -0.45 | 151/165 | 0.4646 | 1.0000 |
| Thinking-off (`both_finished`) | S vs U | 3,097 | 2,182/3,097 (70.46%) | 2,198/3,097 (70.97%) | -0.52 | 137/153 | 0.3784 | 1.0000 |
| Thinking-off (`both_finished`) | X vs U | 3,097 | 2,201/3,097 (71.07%) | 2,198/3,097 (70.97%) | +0.10 | 117/114 | 0.8953 | 1.0000 |
| Thinking-off (`both_finished`) | SX vs U | 3,096 | 2,216/3,096 (71.58%) | 2,198/3,096 (70.99%) | +0.58 | 143/125 | 0.2991 | 1.0000 |
| Thinking-off (`both_finished`) | S vs X | 3,127 | 2,195/3,127 (70.20%) | 2,212/3,127 (70.74%) | -0.54 | 148/165 | 0.3658 | 1.0000 |
| Thinking-off (`both_finished`) | S vs SX | 3,126 | 2,195/3,126 (70.22%) | 2,226/3,126 (71.21%) | -0.99 | 112/143 | 0.0601 | 0.5407 |
| Thinking-off (`both_finished`) | X vs SX | 3,126 | 2,212/3,126 (70.76%) | 2,226/3,126 (71.21%) | -0.45 | 151/165 | 0.4646 | 1.0000 |

- **Thinking-off four-arm complete-case sensitivity (`POOLED_FOUR_ARM_COMPLETE_CASE`, `N = 3,096`):** Under this sensitivity scope (which omits any case skipped on *any* of the four arms), `S vs SX` is `-1.10 pp` (`2,182/3,096` vs `2,216/3,096`, discordant `109/143`), raw `p = 0.0374`, which does **not** survive Benjamini–Hochberg adjustment (`BH q = 0.3030` in the `all_ids` family; `0.3627` in the `both_finished` family). That shift comes from dropping the `30` `memory_rec_sum` cases skipped by `U`, where `S` and `SX` both finished and had discordant pairs `3` to `0` in `S`'s favour (`10` both correct, `17` both wrong). The pairwise `S vs SX` test that retains every case both arms finished (`POOLED_ALL_SCORING`, `both_finished`, `n = 3,126`) yields `-0.99 pp` (`112/143`), raw `p = 0.0601` (`BH q = 0.5407`). All other five pairs on `POOLED_FOUR_ARM_COMPLETE_CASE` have `p ≥ 0.2991`.

### 4.2 Set-Level Accuracy Contrasts with Raw `p < 0.05`

Set-level differences concentrate in the memory sets (and one nominal multi-turn `S vs X` contrast in thinking-off that does not survive BH/FDR). On thinking-off `memory_rec_sum`, `all_ids` U comparisons are inflated by the 30 `U` skips; `both_finished` (`N = 125`) is the fair same-ID comparison (`SX vs U` remains significant at `p = 0.0002`, BH `q = 0.0083`).

| Mode | Set | Rule | Pair | n | A | B | Δ pp | Disc. | Raw p | BH q |
|---|---|---|---|---|---|---|---|---|---|---|
| Thinking-on | `memory_rec_sum` | `all_ids` | X vs U | 155 | 106/155 | 124/155 | -11.61 | 6/24 | 0.0014 | 0.1717 |
| Thinking-on | `memory_rec_sum` | `all_ids` | SX vs U | 155 | 110/155 | 124/155 | -9.03 | 11/25 | 0.0288 | 0.8645 |
| Thinking-on | `memory_rec_sum` | `all_ids` | S vs X | 155 | 123/155 | 106/155 | +10.97 | 27/10 | 0.0076 | 0.4579 |
| Thinking-on | `memory_rec_sum` | `all_ids` | S vs SX | 155 | 123/155 | 110/155 | +8.39 | 20/7 | 0.0192 | 0.7663 |
| Thinking-off | `multi_turn_miss_param` | `all_ids` | S vs X | 200 | 101/200 | 89/200 | +6.00 | 20/8 | 0.0357 | 0.3030 |
| Thinking-off | `multi_turn_miss_param` | `both_finished` | S vs X | 200 | 101/200 | 89/200 | +6.00 | 20/8 | 0.0357 | 0.3627 |
| Thinking-off | `memory_kv` | `all_ids` | S vs U | 155 | 54/155 | 70/155 | -10.32 | 16/32 | 0.0293 | 0.2854 |
| Thinking-off | `memory_kv` | `both_finished` | S vs U | 155 | 54/155 | 70/155 | -10.32 | 16/32 | 0.0293 | 0.3373 |
| Thinking-off | `memory_kv` | `all_ids` | S vs X | 155 | 54/155 | 82/155 | -18.06 | 17/45 | 0.0005 | 0.0104 |
| Thinking-off | `memory_kv` | `both_finished` | S vs X | 155 | 54/155 | 82/155 | -18.06 | 17/45 | 0.0005 | 0.0125 |
| Thinking-off | `memory_kv` | `all_ids` | S vs SX | 155 | 54/155 | 81/155 | -17.42 | 10/37 | <0.0001 | 0.0031 |
| Thinking-off | `memory_kv` | `both_finished` | S vs SX | 155 | 54/155 | 81/155 | -17.42 | 10/37 | <0.0001 | 0.0062 |
| Thinking-off | `memory_rec_sum` | `all_ids` | S vs U | 155 | 106/155 | 92/155 | +9.03 | 27/13 | 0.0385 | 0.3030 |
| Thinking-off | `memory_rec_sum` | `all_ids` | X vs U | 155 | 105/155 | 92/155 | +8.39 | 18/5 | 0.0106 | 0.1673 |
| Thinking-off | `memory_rec_sum` | `all_ids` | SX vs U | 155 | 119/155 | 92/155 | +17.42 | 29/2 | <0.0001 | <0.0001 |
| Thinking-off | `memory_rec_sum` | `both_finished` | SX vs U | 125 | 109/125 | 92/125 | +13.60 | 19/2 | 0.0002 | 0.0083 |
| Thinking-off | `memory_rec_sum` | `all_ids` | S vs SX | 155 | 106/155 | 119/155 | -8.39 | 9/22 | 0.0294 | 0.2854 |
| Thinking-off | `memory_rec_sum` | `both_finished` | S vs SX | 155 | 106/155 | 119/155 | -8.39 | 9/22 | 0.0294 | 0.3373 |
| Thinking-off | `memory_rec_sum` | `all_ids` | X vs SX | 155 | 105/155 | 119/155 | -9.03 | 8/22 | 0.0161 | 0.2257 |
| Thinking-off | `memory_rec_sum` | `both_finished` | X vs SX | 155 | 105/155 | 119/155 | -9.03 | 8/22 | 0.0161 | 0.2540 |

### 4.3 Pooled Token Savings (One-Sided `H1: savings > 0`; Weighted by Baseline Token Mass; Bound at `p = 0.05` Shown First)

Positive savings means arm `A` used fewer total tokens (`prompt + output`, reasoning inside `output`) than arm `B`. In both modes, `S` reliably saves tokens relative to `U` (`p < 0.0001`, Monte Carlo `1 / 10,001`), with conservative `p = 0.05` bounds of **+14.47%** (thinking-on) and **+14.87%** (thinking-off pairwise `n=3,097`; **+14.92%** four-arm complete-case `n=3,096`), and point estimates of **+17.19%** and **+16.50%**.

| Mode & scope | Pair (A vs B) | Paired n | Bound at p=0.05 (result) | Point estimate | Two-sided 95% CI | Perm. p | BH q (sens.) |
|---|---|---|---|---|---|---|---|
| Thinking-on (`POOLED_ALL_SCORING`) | S vs U | 3,127 | **+14.47%** | +17.19% | [+13.96%, +20.48%] | <0.0001 | 0.0004 |
| Thinking-on (`POOLED_ALL_SCORING`) | X vs U | 3,127 | **-5.25%** | -0.86% | [-6.11%, +3.62%] | 0.6267 | 0.8745 |
| Thinking-on (`POOLED_ALL_SCORING`) | SX vs U | 3,127 | **+6.25%** | +10.48% | [+5.40%, +15.11%] | <0.0001 | 0.0004 |
| Thinking-on (`POOLED_ALL_SCORING`) | S vs X | 3,127 | **+14.42%** | +17.90% | [+13.85%, +22.38%] | <0.0001 | 0.0004 |
| Thinking-on (`POOLED_ALL_SCORING`) | S vs SX | 3,127 | **+2.46%** | +7.49% | [+1.45%, +13.10%] | 0.0083 | 0.0255 |
| Thinking-on (`POOLED_ALL_SCORING`) | X vs SX | 3,127 | **-18.83%** | -12.68% | [-20.02%, -5.73%] | 1.0000 | 1.0000 |
| Thinking-off (`POOLED_ALL_SCORING`) | S vs U | 3,097 | **+14.87%** | +16.50% | [+14.54%, +18.29%] | <0.0001 | 0.0003 |
| Thinking-off (`POOLED_ALL_SCORING`) | X vs U | 3,097 | **-3.31%** | -1.55% | [-3.67%, +0.45%] | 0.9268 | 1.0000 |
| Thinking-off (`POOLED_ALL_SCORING`) | SX vs U | 3,096 | **+13.58%** | +15.94% | [+13.06%, +18.38%] | <0.0001 | 0.0003 |
| Thinking-off (`POOLED_ALL_SCORING`) | S vs X | 3,127 | **+16.00%** | +17.54% | [+15.65%, +19.27%] | <0.0001 | 0.0003 |
| Thinking-off (`POOLED_ALL_SCORING`) | S vs SX | 3,126 | **-1.10%** | +0.43% | [-1.37%, +2.34%] | 0.3510 | 0.6058 |
| Thinking-off (`POOLED_ALL_SCORING`) | X vs SX | 3,126 | **-23.19%** | -20.74% | [-23.65%, -17.75%] | 1.0000 | 1.0000 |
| Thinking-off (`POOLED_FOUR_ARM_COMPLETE_CASE`) | S vs U | 3,096 | **+14.92%** | +16.50% | [+14.58%, +18.31%] | <0.0001 | 0.0003 |
| Thinking-off (`POOLED_FOUR_ARM_COMPLETE_CASE`) | X vs U | 3,096 | **-3.30%** | -1.53% | [-3.63%, +0.42%] | 0.9235 | 1.0000 |
| Thinking-off (`POOLED_FOUR_ARM_COMPLETE_CASE`) | SX vs U | 3,096 | **+13.54%** | +15.94% | [+13.08%, +18.39%] | <0.0001 | 0.0003 |
| Thinking-off (`POOLED_FOUR_ARM_COMPLETE_CASE`) | S vs X | 3,096 | **+16.19%** | +17.77% | [+15.88%, +19.49%] | <0.0001 | 0.0003 |
| Thinking-off (`POOLED_FOUR_ARM_COMPLETE_CASE`) | S vs SX | 3,096 | **-0.77%** | +0.67% | [-0.98%, +2.56%] | 0.2667 | 0.4733 |
| Thinking-off (`POOLED_FOUR_ARM_COMPLETE_CASE`) | X vs SX | 3,096 | **-23.26%** | -20.79% | [-23.76%, -17.77%] | 1.0000 | 1.0000 |

**Token-mass weighting (vs set-size case weighting):** Because token savings is a ratio of summed tokens (`1 − ΣT_A / ΣT_B`), pooled token savings follow baseline token mass (`ΣT_U`) rather than question count. On thinking-on, single-turn accounts for **59.5%** of cases (`1,862/3,127`) but only **2.7%** of `U` tokens, whereas multi-turn is **25.6%** of cases (`800/3,127`) and **91.8%** of `U` tokens — so the pooled `S vs U` point saving (`+17.19%`) tracks multi-turn (`+17.30%`), not single-turn (`+2.62%`). The same concentration holds in thinking-off (**92.7%** multi-turn vs **3.7%** single-turn of paired `U` tokens; `+16.50%` pooled vs `+17.29%` multi-turn).

| Mode | Group (`S vs U`) | Paired n (% of cases) | U tokens (% of U mass) | Bound at p=0.05 | Point estimate |
|---|---|---|---|---|---|
| Thinking-on | Single-turn (`GROUP_single_turn`) | 1,862 (59.5%) | 2,388,559 (2.7%) | **+2.14%** | +2.62% |
| Thinking-on | Multi-turn (`GROUP_multi_turn`) | 800 (25.6%) | 81,392,954 (91.8%) | **+14.48%** | +17.30% |
| Thinking-on | Memory (`GROUP_memory`) | 465 (14.9%) | 4,906,702 (5.5%) | **+5.72%** | +22.44% |
| Thinking-on | **`POOLED_ALL_SCORING`** | **3,127 (100.0%)** | **88,688,215 (100.0%)** | **+14.47%** | **+17.19%** |
| Thinking-off | Single-turn (`GROUP_single_turn`) | 1,862 (60.1%) | 2,207,398 (3.7%) | **+3.06%** | +3.15% |
| Thinking-off | Multi-turn (`GROUP_multi_turn`) | 800 (25.8%) | 55,096,671 (92.7%) | **+15.57%** | +17.29% |
| Thinking-off | Memory (`GROUP_memory`) | 435 (14.0%) | 2,127,395 (3.6%) | **+5.07%** | +9.85% |
| Thinking-off | **`POOLED_ALL_SCORING`** | **3,097 (100.0%)** | **59,431,464 (100.0%)** | **+14.87%** | **+16.50%** |

### 4.4 `S vs U` Total-Token Savings Across All 14 Scoring Sets

| Scope | On n | On bound (p=0.05) | On point | On perm. p | Off n | Off bound (p=0.05) | Off point | Off perm. p |
|---|---|---|---|---|---|---|---|---|
| `multiple` | 200 | **+3.24%** | +3.86% | <0.0001 | 200 | **+3.81%** | +4.02% | <0.0001 |
| `parallel_multiple` | 200 | **+0.84%** | +2.30% | 0.0021 | 200 | **+2.75%** | +2.92% | <0.0001 |
| `live_multiple` | 1,053 | **+2.24%** | +2.80% | <0.0001 | 1,053 | **+2.89%** | +2.98% | <0.0001 |
| `live_parallel` (low power) | 2 | **-0.94%** | +0.08% | 0.5000 | 2 | **+1.64%** | +1.77% | 0.2500 |
| `live_parallel_multiple` | 24 | **+1.68%** | +2.57% | <0.0001 | 24 | **+2.64%** | +3.04% | <0.0001 |
| `live_irrelevance` | 372 | **+0.56%** | +1.95% | 0.0058 | 372 | **+3.16%** | +3.47% | <0.0001 |
| `live_relevance` (low power) | 11 | **-4.16%** | +1.46% | 0.3755 | 11 | **+2.32%** | +3.03% | 0.0005 |
| `multi_turn_base` | 200 | **+20.34%** | +22.51% | <0.0001 | 200 | **+21.91%** | +23.23% | <0.0001 |
| `multi_turn_miss_func` | 200 | **+14.30%** | +19.29% | <0.0001 | 200 | **+19.27%** | +21.78% | <0.0001 |
| `multi_turn_miss_param` | 200 | **+16.11%** | +18.92% | <0.0001 | 200 | **+20.24%** | +21.82% | <0.0001 |
| `multi_turn_long_context` | 200 | **+7.01%** | +13.31% | 0.0003 | 200 | **+5.74%** | +9.43% | <0.0001 |
| `memory_kv` | 155 | **+3.50%** | +12.66% | 0.0118 | 155 | **+6.67%** | +16.30% | 0.0023 |
| `memory_vector` | 155 | **+1.85%** | +40.15% | 0.0552 | 155 | **+10.70%** | +16.94% | <0.0001 |
| `memory_rec_sum` | 155 | **-12.32%** | +4.40% | 0.3338 | 125 | **-13.33%** | -6.87% | 0.9671 |
| `GROUP_single_turn` | 1,862 | **+2.14%** | +2.62% | <0.0001 | 1,862 | **+3.06%** | +3.15% | <0.0001 |
| `GROUP_multi_turn` | 800 | **+14.48%** | +17.30% | <0.0001 | 800 | **+15.57%** | +17.29% | <0.0001 |
| `GROUP_memory` | 465 | **+5.72%** | +22.44% | 0.0052 | 435 | **+5.07%** | +9.85% | 0.0008 |
| **`POOLED_ALL_SCORING`** | 3,127 | **+14.47%** | +17.19% | <0.0001 | 3,097 | **+14.87%** | +16.50% | <0.0001 |
| `POOLED_FOUR_ARM_COMPLETE_CASE` | — | — | — | — | 3,096 | **+14.92%** | +16.50% | <0.0001 |
| `memory_vector` excl. largest U case (`98-student-18` on / `76-finance-21` off) | 154 | **-3.67%** | +13.20% | 0.1055 | 154 | **+9.91%** | +15.89% | <0.0001 |

---

## 5. Special Tests Summary

### 5.1 `S vs U` Against the 15% Reference (Total and Prompt/Input Tokens)

- **Pooled total tokens:** Point estimates exceed 15% (`+17.19%` on, `+16.50%` off), but `H1: savings > 15%` is **not** statistically significant at `0.05` (`p = 0.0953` on, `p = 0.0635` off `n=3,097`, `p = 0.0589` four-arm `n=3,096`), and equality to `15%` is not rejected. The `p = 0.05` lower bounds sit just under 15% (`+14.47%` on, `+14.87%` / `+14.92%` off).
- **Strong heterogeneity across set types:** Single-turn (`+2.14%` bound / `+2.62%` point on; `+3.06%` / `+3.15%` off; `multiple` `+3.24%` / `+3.86%` on, `+3.81%` / `+4.02%` off) is significantly below 15% (`p = 0.0002`), while `multi_turn_base` exceeds 15% in both modes (`p < 0.0001`).
- **Input (`prompt`) tokens (`data/s_vs_u_prompt_token_tests.csv`):** Pooled prompt-token bounds are `+14.96%` (`+17.75%` point, `p > 15% = 0.0532`) thinking-on and `+15.17%` (`+16.84%` point, `p > 15% = 0.0350`) thinking-off (`+15.19%` bound / `+16.85%` point four-arm). Note: the documented 10% provider-input target on `multiple` is a separate protocol question not settled by this packet (`multiple` prompt-token `S vs U`: `+4.08%` bound / `+4.29%` point on, `+4.23%` / `+4.45%` off).

| Scope | Mode | n | Total bound | Total pt | Total p>15% | Total p=15% | Prompt bound | Prompt pt | Prompt p>15% | Prompt p=15% |
|---|---|---|---|---|---|---|---|---|---|---|
| `POOLED_ALL_SCORING` | on | 3,127 | **+14.47%** | +17.19% | 0.0953 | 0.1906 | **+14.96%** | +17.75% | 0.0532 | 0.1064 |
| `POOLED_ALL_SCORING` | off | 3,097 | **+14.87%** | +16.50% | 0.0635 | 0.1270 | **+15.17%** | +16.84% | 0.0350 | 0.0700 |
| `GROUP_single_turn` | on | 1,862 | **+2.14%** | +2.62% | 1.0000 | 0.0002 | **+3.27%** | +3.33% | 1.0000 | 0.0002 |
| `GROUP_single_turn` | off | 1,862 | **+3.06%** | +3.15% | 1.0000 | 0.0002 | **+3.35%** | +3.41% | 1.0000 | 0.0002 |
| `GROUP_multi_turn` | on | 800 | **+14.48%** | +17.30% | 0.0873 | 0.1746 | **+14.91%** | +17.81% | 0.0562 | 0.1124 |
| `GROUP_multi_turn` | off | 800 | **+15.57%** | +17.29% | 0.0157 | 0.0314 | **+15.78%** | +17.60% | 0.0111 | 0.0222 |
| `GROUP_memory` | on | 465 | **+5.72%** | +22.44% | 0.3246 | 0.6491 | **+6.10%** | +23.16% | 0.3009 | 0.6017 |
| `GROUP_memory` | off | 435 | **+5.07%** | +9.85% | 0.9702 | 0.0598 | **+5.33%** | +10.00% | 0.9667 | 0.0668 |
| `multiple` | on | 200 | **+3.24%** | +3.86% | 1.0000 | 0.0002 | **+4.08%** | +4.29% | 1.0000 | 0.0002 |
| `multiple` | off | 200 | **+3.81%** | +4.02% | 1.0000 | 0.0002 | **+4.23%** | +4.45% | 1.0000 | 0.0002 |
| `multi_turn_base` | on | 200 | **+20.34%** | +22.51% | <0.0001 | 0.0002 | **+21.03%** | +23.17% | <0.0001 | 0.0002 |
| `multi_turn_base` | off | 200 | **+21.91%** | +23.23% | <0.0001 | 0.0002 | **+22.40%** | +23.72% | <0.0001 | 0.0002 |
| `multi_turn_long_context` | on | 200 | **+7.01%** | +13.31% | 0.6870 | 0.6261 | **+7.19%** | +13.60% | 0.6514 | 0.6973 |
| `multi_turn_long_context` | off | 200 | **+5.74%** | +9.43% | 0.9956 | 0.0090 | **+5.85%** | +9.52% | 0.9954 | 0.0094 |
| `memory_vector` | on | 155 | **+1.85%** | +40.15% | 0.2125 | 0.4250 | **+1.47%** | +41.20% | 0.2115 | 0.4230 |
| `memory_vector` | off | 155 | **+10.70%** | +16.94% | 0.3074 | 0.6147 | **+11.39%** | +17.46% | 0.2529 | 0.5057 |

### 5.2 `X`-Cue Presence (`tools_sha256`) and `S vs X` Stratified Results

The `x_cue_present` flag (inferred from `tools_sha256` on sent requests, identical across thinking modes for all `3,127` IDs) records whether an `X` cue was present in presented tools, **not** whether the model acted on it. Overall, `X` cued **`338 / 3,127` (`10.8%`)** of scoring IDs (`155/155` in `memory_kv`, `155/155` in `memory_vector`, `0/155` in `memory_rec_sum`, `0/800` in multi-turn, and `28` across single-turn sets) in both modes. By contrast, `s_changed` (`tools_sha256(S) != tools_sha256(U)`) differs across modes because `U` skipped `30` `memory_rec_sum` cases in thinking-off: `S` changed tools on **`3,127 / 3,127`** scoring cases in thinking-on (`155 / 155` in `memory_rec_sum`), and on **`3,097 / 3,127`** scoring cases (**`3,097 / 3,097` known**) in thinking-off (`125 / 155`, `125 / 125` known in `memory_rec_sum`).

<details>
<summary>Per-set X-cue presence (identical across modes) and S-changed counts by thinking mode (`xfire_summary_by_set.csv`)</summary>

| Set | Scoring n | X cue present (on = off) | S changed (on: changed/known) | S changed (off: changed/known of n) |
|---|---|---|---|---|
| `multiple` | 200 | 4/200 (2.0%) | 200/200 | 200/200 |
| `parallel_multiple` | 200 | 3/200 (1.5%) | 200/200 | 200/200 |
| `live_multiple` | 1,053 | 13/1,053 (1.2%) | 1,053/1,053 | 1,053/1,053 |
| `live_parallel` | 2 | 0/2 (0.0%) | 2/2 | 2/2 |
| `live_parallel_multiple` | 24 | 0/24 (0.0%) | 24/24 | 24/24 |
| `live_irrelevance` | 372 | 8/372 (2.2%) | 372/372 | 372/372 |
| `live_relevance` | 11 | 0/11 (0.0%) | 11/11 | 11/11 |
| `multi_turn_base` | 200 | 0/200 (0.0%) | 200/200 | 200/200 |
| `multi_turn_miss_func` | 200 | 0/200 (0.0%) | 200/200 | 200/200 |
| `multi_turn_miss_param` | 200 | 0/200 (0.0%) | 200/200 | 200/200 |
| `multi_turn_long_context` | 200 | 0/200 (0.0%) | 200/200 | 200/200 |
| `memory_kv` | 155 | 155/155 (100.0%) | 155/155 | 155/155 |
| `memory_vector` | 155 | 155/155 (100.0%) | 155/155 | 155/155 |
| `memory_rec_sum` | 155 | 0/155 (0.0%) | 155/155 | 125/125 of 155 |
| **`POOLED_ALL_SCORING`** | 3,127 | 338/3,127 (10.8%) | 3,127/3,127 | 3,097/3,097 of 3,127 |

</details>

| Stratum | Mode | n | S vs X acc Δ pp | S vs X acc p | S vs X tok bound | S vs X tok pt | S vs X tok p | X vs U tok pt |
|---|---|---|---|---|---|---|---|---|
| `X_cue_present` | on | 338 | -3.85 | 0.1539 | **+5.78%** | +14.45% | 0.0046 | +14.64% |
| `X_cue_present` | off | 338 | -4.14 | 0.2313 | **+29.56%** | +35.03% | <0.0001 | -28.86% |
| `X_cue_present_memory_kv_plus_vector` | on | 310 | -5.48 | 0.0498 | **+5.67%** | +14.57% | 0.0056 | +14.81% |
| `X_cue_present_memory_kv_plus_vector` | off | 310 | -4.84 | 0.1953 | **+30.00%** | +35.60% | <0.0001 | -29.54% |
| `X_cue_present_single_turn_only` | on | 28 | +14.29 | 0.1250 | **+2.73%** | +4.40% | 0.0003 | -1.36% |
| `X_cue_present_single_turn_only` | off | 28 | +3.57 | 1.0000 | **+6.35%** | +6.75% | <0.0001 | -1.99% |
| `X_cue_absent` | on | 2,789 | +0.72 | 0.3084 | **+14.44%** | +18.03% | <0.0001 | -1.58% |
| `X_cue_absent` | off | 2,789 | -0.11 | 0.8862 | **+15.32%** | +16.94% | <0.0001 | -0.81% |
| `X_cue_absent_excluding_memory_rec_sum` | on | 2,634 | +0.11 | 0.9097 | **+14.68%** | +18.29% | <0.0001 | -1.72% |
| `X_cue_absent_excluding_memory_rec_sum` | off | 2,634 | -0.15 | 0.8160 | **+15.89%** | +17.49% | <0.0001 | -0.88% |

Key interpretation: in `memory_rec_sum`, `X` cued **0** cases (`0/155`), yet thinking-on `X vs U` accuracy dropped `-11.61 pp` (`p = 0.0014`) and `S vs X` was `+10.97 pp` (`p = 0.0076`). Thus the `memory_rec_sum` separation is not explained by `X` firing more (first-turn `tools_sha256` matches `U`, while first-turn request bodies differ after prerequisite chains). In `memory_kv + memory_vector` (`n = 310`, 100% X-cued), `X` is directionally ahead of `S` on accuracy (`S vs X` `-5.48 pp`, raw `p = 0.0498` on; `-4.84 pp`, `p = 0.1953` off), while `S` uses substantially fewer tokens than `X` (`+5.67%` bound / `+14.57%` point on; `+30.00%` bound / `+35.60%` point off).

### 5.3 Independence (`S × X = SX`)

At the **pooled** level in both modes, neither tokens (log-ratio multiplicative model) nor accuracy (additive pp model) rejects independence (`p = 0.0832` tokens / `p = 0.5600` accuracy on; `p = 0.3966` tokens / `p = 0.1851` accuracy off four-arm). Individual sets reject multiplicative token independence (`multi_turn_base` on `p = 0.0008`, `memory_rec_sum` off `p = 0.0002`, borderline `memory_vector`).

| Mode | Scope | n (4-arm) | Obs. SX saving | Pred. SX saving | Log inter. | Tok p | Acc. inter. (pp) | Acc. p | Note |
|---|---|---|---|---|---|---|---|---|---|
| on | `POOLED_ALL_SCORING` | 3,127 | +10.48% | +16.48% | +0.0693 | 0.0832 | +0.54 | 0.5600 | Pooled (not rejected) |
| off | `POOLED_FOUR_ARM_COMPLETE_CASE` | 3,096 | +15.94% | +15.22% | -0.0085 | 0.3966 | +1.00 | 0.1851 | Pooled four-arm complete-case (not rejected) |
| on | `multi_turn_base` | 200 | +18.50% | +24.80% | +0.0804 | 0.0008 | +5.00 | 0.3238 | SX saved less than multiplicative prediction |
| on | `memory_vector` | 155 | +22.49% | +58.31% | +0.6203 | 0.0498 | +1.94 | 0.7650 | Driven by `memory_vector_98-student-18` (excl. p=0.1354) |
| off | `memory_vector` | 155 | +19.75% | +7.16% | -0.1457 | 0.0446 | -5.16 | 0.5010 | SX saved more than multiplicative prediction |
| off | `memory_rec_sum` | 125 | -32.48% | -0.31% | +0.2782 | 0.0002 | +11.20 | 0.0626 | SX used more tokens than prediction (N=125 four-arm) |
| on | `live_parallel` | 2 | +1.21% | -0.30% | -0.0153 | 0.0002 | +0.00 | 1.0000 | Tiny-N bootstrap artifact (N=2; ignore) |

---

## 6. Mandatory Caveats Retained in the Official Record

1. **One-case outlier on thinking-on `memory_vector`:** `S vs U` `+40.15%` is driven by a single case, **`memory_vector_98-student-18`** (`U`: 9 billed calls, `644,925` total tokens [`641,375` prompt + `3,550` output] vs `S`: 2 billed calls, `6,181` total tokens [`5,972` prompt + `209` output]). Excluding that case drops `S vs U` saving to **`+13.20%`** (`p = 0.1055`, not significant; `p = 0.05` bound `-3.67%`). **Use the reported `p = 0.05` lower bound (`+1.85%`), not 40%.**
2. **Pooled `S vs U` benchmark & token-mass weighting:** The `p = 0.05` conservative lower bounds are **`+14.47%`** (thinking-on) and **`+14.87%`** (thinking-off pairwise `n=3,097`; **`+14.92%`** four-arm complete-case `n=3,096`); point estimates are **`17.19%`** and **`16.50%`**. Pooled token savings follow baseline token mass (`ΣT_U`) rather than question count: multi-turn supplies **`91.8%`** of `U` tokens on thinking-on (`92.7%` on thinking-off) while single-turn supplies **`2.7%`** (`3.7%` on thinking-off), so pooled savings track multi-turn (`+17.30%` on / `+17.29%` off) rather than single-turn (`+2.62%` on / `+3.15%` off).
3. **Thinking-off skips & denominators:** Thinking-off unique finished is **`12,913` of `12,952`**, with **`39` skips** (including 30 `memory_rec_sum` scoring questions never run on `U` after `memory_rec_sum_prereq_2-customer-2` `U` skipped, and `multi_turn_miss_func_178` `SX`). The preferred complete-case token denominator is **`N = 3,096`**. Under `all_ids` (headline `N = 3,127`), skips count as incorrect.
4. **Headline pooled accuracy:** On `POOLED_ALL_SCORING`, no pairwise accuracy difference is statistically significant at `p < 0.05` in either mode (`S vs SX` pairwise `both_finished` `n = 3,126` has `p = 0.0601`). On the thinking-off four-arm complete-case sensitivity (`POOLED_FOUR_ARM_COMPLETE_CASE`, `N = 3,096`), `S vs SX` is `−1.10 pp`, raw `p = 0.0374` (`BH q = 0.3030` / `0.3627`), caused by omitting the 30 `U`-skipped `memory_rec_sum` cases where `S` vs `SX` is `3` to `0` discordant in `S`'s favour.
5. **Tiny-N low-power sets:** `live_parallel` (`N = 2`) and `live_relevance` (`N = 11`) have almost no statistical power.
6. **Tiny-N bootstrap artifact:** Thinking-on `live_parallel` token independence `p = 0.0002` (`N = 2`) is a tiny-N bootstrap artifact and must not be interpreted as evidence.
7. **Multiplicity:** Raw p-values are primary; BH/FDR (`p_bh_fdr`) is a sensitivity only, computed across all scopes in each pairwise table × 6 pairs — including `POOLED_ALL_SCORING`, `POOLED_FOUR_ARM_COMPLETE_CASE` (thinking-off), the 3 group scopes, and the 2 leave-one-out largest-`U` sensitivity scopes alongside the 14 scoring sets (`m = 120` across `20` scopes in thinking-on; `m = 126` per family across `21` scopes in thinking-off).
8. **X-cue definition:** `tools_sha256` equality indicates whether an X cue appeared in presented tools, not whether the model acted on it.
9. **Settlement status:** `official_settlement` stays **`false`**. This is not OEP v1.1 settlement and is not READY.
10. **Upstream raw-packet verification boundary (secondhand):** Aggregation from `/home/box/cos/...` raw evaluate packets (`result/`, `score/`, `bills.jsonl`, `attempts.jsonl`) into `data/per_case_accuracy_tokens.csv` (`sha256:6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54`) was **not** independently re-run on this remote VM because those raw packets are absent here and not in git; that upstream step rests on the box run's archived [`verify_result.json`](./verify_result.json) (`587` checks, `0` failed).

---

## 7. Packet Files & Dashboard Rebuild

- Consolidated report (this file): [`CONSOLIDATED-OFFICIAL-RESULTS.md`](./CONSOLIDATED-OFFICIAL-RESULTS.md)
- Self-contained dashboard (ready for later B2 upload): [`dashboard.html`](./dashboard.html) (rebuild after any data change: `cd studies/unofficial-on-off-stat-tests-2026-12-04 && python3 build_dashboard_html.py`)
- Dashboard sources: [`build_dashboard_html.py`](./build_dashboard_html.py), [`dashboard_src/app.js`](./dashboard_src/app.js), [`dashboard_src/dash.css`](./dashboard_src/dash.css)
- Acceptance & packet docs: [`SETTLEMENT.md`](./SETTLEMENT.md), [`README.md`](./README.md), [`REPORT.md`](./REPORT.md) (archived on PR #35, not overwritten here; `120,819` bytes vs `120,451` in manifest due to the 2-line 4 Dec acceptance banner in commit `08f7c9cd`), [`packet_manifest.json`](./packet_manifest.json), [`verify_result.json`](./verify_result.json)
- Verified tidy tables under `data/`: [`per_case_accuracy_tokens.csv`](./data/per_case_accuracy_tokens.csv), [`accuracy_pairwise_tests.csv`](./data/accuracy_pairwise_tests.csv), [`token_pairwise_tests.csv`](./data/token_pairwise_tests.csv), [`s_vs_u_15pct_tests.csv`](./data/s_vs_u_15pct_tests.csv), [`s_vs_u_prompt_token_tests.csv`](./data/s_vs_u_prompt_token_tests.csv), [`independence_tokens.csv`](./data/independence_tokens.csv), [`independence_accuracy.csv`](./data/independence_accuracy.csv), [`xfire_summary_by_set.csv`](./data/xfire_summary_by_set.csv), [`xfire_strata_accuracy_tests.csv`](./data/xfire_strata_accuracy_tests.csv), [`xfire_strata_token_tests.csv`](./data/xfire_strata_token_tests.csv), [`dashboard_data.json`](./data/dashboard_data.json)
