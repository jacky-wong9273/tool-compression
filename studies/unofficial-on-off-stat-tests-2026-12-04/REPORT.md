# Unofficial statistical hypothesis tests: thinking-on and thinking-off full sets

**Acceptance, 2026-12-04 ~10:16 HKT.** Jacky accepted these as the official results of the completed full-set flies. The study pin `official_settlement` remains false (this study is not Evaluation Protocol v1.1 and does not extend it). This is not READY. The folder name and the unofficial banner below are historical; the numbers are unchanged. See `SETTLEMENT.md`.

**official_settlement is false. This is unofficial analytics. It is not official settlement and not READY.** Nothing was started, stopped, resumed, continued-from, or merged. Neither live fly out was written, and no worktree `src/` was changed. The delivered thinking-on packet (`/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830`), the delivered thinking-off packet (`/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226`) and the mid-fly 12-set packet were read only and not overwritten. Nothing was pushed to git, no PR was opened, and no dashboard UI was built in this pass.

Thinking-on and thinking-off are reported as two parallel versions. They are never mixed in one unlabeled table.

## 0. Verification against the delivered packets

`scripts/verify_stat_tests.py` rebuilds per-case accuracy and tokens straight from the source packets (score files, result files, bills) and compares them with the delivered `tables/per_category.csv` and with the test outputs here. **587 checks, 0 failed** (`verify_result.json`).

- Thinking-on all-ids accuracy (N=3,127): U 2,260, S 2,240, X 2,233, SX 2,230. Matches.
- Thinking-on complete-case total-token saving vs U (N=3,127): S 17.19%, X −0.86%, SX 10.48%. Matches. `memory_vector` S vs U 40.15%. Matches.
- Thinking-off all-ids accuracy (N=3,127, skip = incorrect): U 2,198, S 2,195, X 2,212, SX 2,226. Matches.
- Thinking-off four-arm complete-case total-token saving vs U (N=3,096): S 16.50%, X −1.53%, SX 15.94%. Matches.
- One accounting note, not a mismatch: the delivered thinking-off `per_category.csv` row for `multi_turn_miss_func` SX includes 34,833 tokens from 8 billed steps on the skipped slot `multi_turn_miss_func_178` SX. The per-case table here leaves unfinished slots blank, so pair-specific same-N tests exclude that slot. The delivered same-N block (SX 9,473,038) matches this table.

## 1. Methods (locked)

**Units and sets.** 14 scoring sets: multiple (200), parallel_multiple (200), live_multiple (1,053), live_parallel (2), live_parallel_multiple (24), live_irrelevance (372), live_relevance (11), multi_turn_base (200), multi_turn_miss_func (200), multi_turn_miss_param (200), multi_turn_long_context (200), memory_kv (155), memory_vector (155), memory_rec_sum (155). Prerequisites are excluded. Extra scopes used only for explanation: GROUP_single_turn (1,862), GROUP_multi_turn (800), GROUP_memory (465), and for thinking-off POOLED_FOUR_ARM_COMPLETE_CASE (3,096 ids finished on all four arms).

**Pairs (directed, "A vs B").** S vs U, X vs U, SX vs U, S vs X, S vs SX, X vs SX. For accuracy, Δ = acc(A) − acc(B) in percentage points. For tokens, savings = 1 − ΣT_A / ΣT_B, so **positive = A used fewer tokens than B** and negative = A used more.

**Accuracy, two-sided.** Paired McNemar exact test: exact binomial on the discordant pairs (A correct & B wrong vs A wrong & B correct), same case_ids.
- Thinking-on: no skips, so all-ids = scored = complete-case, N=3,127.
- Thinking-off: two pairing rules are reported side by side.
  - `all_ids`: every scoring id, a skipped slot counts as incorrect. This matches the delivered headline (N=3,127 pooled).
  - `both_finished`: only ids finished on both arms of the pair. For pairs involving U this drops the 30 `memory_rec_sum` customer questions that U never ran (after `memory_rec_sum_prereq_2-customer-2` U was skipped). For pairs involving SX it drops `multi_turn_miss_func_178` SX.
- **Weighted total** = the pooled set of scoring questions, which weights each set by its size. No equal-weight-per-set total is used.

**Tokens, one-sided.** H0: savings ≤ 0 vs H1: savings > 0 ("does A save tokens relative to B").
- Estimand: ratio of cohort means on the same ids (both arms finished). total = prompt + output; reasoning is inside output.
- p-value: paired case-level sign-flip permutation. Each case's two arm labels are swapped independently. Exact enumeration when n ≤ 16 (so `live_parallel` N=2 and `live_relevance` N=11 are exact); otherwise Monte Carlo with 10,000 draws and the add-one correction, so the smallest reported Monte Carlo p is 0.0001.
- **"Token savings when p = 0.05"** = the 5th percentile of a paired case-level bootstrap of the savings ratio (B = 10,000, seed derived from 20261204 plus the mode/scope/pair key). It is the one-sided 95% lower confidence bound. If it is above 0, the one-sided test rejects at 0.05; if it is negative, no saving can be claimed at 0.05.

**Special test 1 (15%).** S vs U total-token savings against 15%. Two-sided p for equality to 15% and one-sided p for savings > 15%, both percentile bootstrap p-values from the same bootstrap. Input (prompt) tokens are also reported because the documented 10% target is on input tokens for `multiple`.

**Special test 2 (X firing).** No explicit editor log exists in either box packet. The fire flag is derived from `attempts.jsonl`: each sent request records `tools_sha256`, the sha256 of the request's tools array. For each scoring case and each turn where both arms sent a request:
- X cue present vs U: `tools_sha256(X) != tools_sha256(U)`.
- SX carries the X cue vs S: `tools_sha256(SX) != tools_sha256(S)`.

Where U never ran (30 thinking-off `memory_rec_sum` customer ids), the SX-vs-S comparison supplies the flag. The two comparisons never disagreed, and the flag is identical for all 3,127 ids in both thinking modes, as expected for deterministic editors. The flag says whether the presented tools contained an X cue. It does not say whether the model acted on the cue. Strata: `X_cue_present` (338 ids), `X_cue_absent` (2,789 ids), plus splits `memory_kv + memory_vector` (310), the 28 single-turn X-cued ids, and X-absent excluding `memory_rec_sum`.

**Special test 3 (independence).**
- Tokens: H0 is ΣSX/ΣU = (ΣS/ΣU)·(ΣX/ΣU), i.e. the log-interaction log(SX) + log(U) − log(S) − log(X) = 0. The test is a paired case-level bootstrap (B = 10,000) on ids finished on all four arms, two-sided percentile p.
- Accuracy: additive probability scale. Interaction = (SX − U) − [(S − U) + (X − U)] = SX − S − X + U, in percentage points. The test is a case-level sign-flip permutation (two-sided), with a bootstrap CI. A log-odds scale was not used, because per-case outcomes are 0/1.

**Multiplicity.** Raw p-values are primary. BH/FDR q-values are a sensitivity only. They are computed within each (thinking mode × pairing rule) family over the 14 sets + pooled + extra scopes × 6 pairs, which is why some q-values are 1.0. Nothing here is pre-registered.

**Low power.** `live_parallel` (N=2) and `live_relevance` (N=11) are flagged. With N=2 an exact test cannot reach p < 0.25, and percentile-bootstrap p-values on N=2 can be misleading (see §5).


## 2. Headline findings

### 2.1 Accuracy (two-sided McNemar exact)

**Thinking-on.** No pairwise accuracy comparison among the 14 sets or the pooled total is significant at 0.05, except inside `memory_rec_sum`:
- `memory_rec_sum` X vs U: 106 vs 124 of 155, −11.61 pp, discordant 6/24, **p = 0.0014** (BH q 0.17).
- `memory_rec_sum` S vs X: 123 vs 106, +10.97 pp, **p = 0.0076**.
- `memory_rec_sum` SX vs U: 110 vs 124, −9.03 pp, **p = 0.0288**.
- `memory_rec_sum` S vs SX: 123 vs 110, +8.39 pp, **p = 0.0192**.
- Pooled (N=3,127): S vs U −0.64 pp (p = 0.33), X vs U −0.86 pp (p = 0.19), SX vs U −0.96 pp (p = 0.16), S vs X +0.22 pp (p = 0.77). None significant.
- `memory_vector`: X vs U +4.52 pp (p = 0.21), S vs X −5.81 pp (p = 0.16), SX vs U +5.16 pp (p = 0.17). The direction favours X and SX, but none of these differences is significant.

**Thinking-off.**
- Pooled all-ids (N=3,127): S vs U −0.10 pp (p = 0.91), X vs U +0.45 pp (p = 0.40), SX vs U +0.90 pp (p = 0.11), S vs SX −0.99 pp (p = 0.060). Pooled both-finished: S vs U −0.52 pp (N=3,097, p = 0.38), SX vs U +0.58 pp (N=3,096, p = 0.30). None significant.
- `memory_kv` (all four arms finished, 155): S vs U 54 vs 70, −10.32 pp, **p = 0.029**; S vs X 54 vs 82, −18.06 pp, **p = 0.0005** (BH q 0.010); S vs SX 54 vs 81, −17.42 pp, **p = 0.0001** (BH q 0.003).
- `memory_rec_sum`: the all-ids comparison against U is inflated by the 30 U skips.
  - all-ids SX vs U: +17.42 pp, p < 0.0001.
  - **both-finished (U-finished 125)**: SX vs U 109 vs 92, +13.60 pp, discordant 19/2, **p = 0.0002** (BH q 0.008). This is the fair comparison and it is still significant.
  - both-finished S vs U: +0.80 pp, p = 1.00. both-finished X vs U: +1.60 pp, p = 0.77.
  - S vs SX −8.39 pp (p = 0.029) and X vs SX −9.03 pp (p = 0.016) on all 155, since S, X and SX finished all of them.
- `multi_turn_miss_param`: S vs X 101 vs 89, +6.00 pp, p = 0.036 (BH q 0.38).
- `memory_vector`: S vs U +8.39 pp, p = 0.066. Not significant.

### 2.2 Tokens (one-sided), point savings and the p = 0.05 savings bound

S vs U total-token savings, with the p=0.05 bound (one-sided 95% lower bound):

| scope | Thinking-on point | Thinking-on p=0.05 bound | Thinking-on perm. p | Thinking-off point | Thinking-off p=0.05 bound | Thinking-off perm. p |
|---|---|---|---|---|---|---|
| multiple | +3.86% | +3.24% | 0.0001 | +4.02% | +3.81% | 0.0001 |
| parallel_multiple | +2.30% | +0.84% | 0.0021 | +2.92% | +2.75% | 0.0001 |
| live_multiple | +2.80% | +2.24% | 0.0001 | +2.98% | +2.89% | 0.0001 |
| live_parallel (N=2) | +0.08% | −0.94% | 0.50 | +1.77% | +1.64% | 0.25 |
| live_parallel_multiple | +2.57% | +1.68% | 0.0001 | +3.04% | +2.64% | 0.0001 |
| live_irrelevance | +1.95% | +0.56% | 0.0058 | +3.47% | +3.16% | 0.0001 |
| live_relevance (N=11) | +1.46% | −4.16% | 0.38 | +3.03% | +2.32% | 0.0005 |
| multi_turn_base | +22.51% | +20.34% | 0.0001 | +23.23% | +21.91% | 0.0001 |
| multi_turn_miss_func | +19.29% | +14.30% | 0.0001 | +21.78% | +19.27% | 0.0001 |
| multi_turn_miss_param | +18.92% | +16.11% | 0.0001 | +21.82% | +20.24% | 0.0001 |
| multi_turn_long_context | +13.31% | +7.01% | 0.0003 | +9.43% | +5.74% | 0.0001 |
| memory_kv | +12.66% | +3.50% | 0.012 | +16.30% | +6.67% | 0.0023 |
| memory_vector | +40.15% | +1.85% | 0.055 | +16.94% | +10.70% | 0.0001 |
| memory_rec_sum | +4.40% | −12.32% | 0.33 | −6.87% (N=125) | −13.33% | 0.97 |
| **Pooled (weighted by size)** | **+17.19%** (N=3,127) | **+14.47%** | 0.0001 | **+16.50%** (S–U same-N 3,097; four-arm 3,096: +16.50%) | **+14.87%** (four-arm +14.92%) | 0.0001 |

Reading the pooled p=0.05 result: in both modes S saves tokens relative to U (p = 0.0001), and the saving that can be claimed at p = 0.05 is **about 14.5% (on) and 14.9% (off)**. The pooled point estimates of 17.19% and 16.50% are above that bound.

Other pairs, pooled:
- Thinking-on: X vs U −0.86% (p = 0.63, bound −5.25%). SX vs U +10.48% (p = 0.0001, bound +6.25%). S vs X +17.90% (p = 0.0001, bound +14.42%). S vs SX +7.49% (p = 0.0083, bound +2.46%). X vs SX −12.68% (p = 1.0).
- Thinking-off: X vs U −1.55% (p = 0.93, bound −3.31%). SX vs U +15.94% (p = 0.0001, bound +13.58%). S vs X +17.54% (p = 0.0001, bound +16.00%). S vs SX +0.43% (p = 0.35, bound −1.10%). X vs SX −20.74% (p = 1.0).

## 3. Special hypothesis 1: "S usually performs about 15% token reduction"

See the table in §6 (15% tests).

- **Pooled:** the point estimate is above 15% in both modes (on 17.19%, off 16.50%), but the test of equality to 15% is not rejected (two-sided p = 0.19 on, 0.13 off on the S–U same-N 3,097 / 0.12 four-arm). The one-sided test for savings > 15% gives p = 0.095 (on) and 0.064 (off; 0.059 four-arm). **The data are consistent with a pooled S saving of about 15%, but they do not show that the saving exceeds 15%.** The p=0.05 bound sits just below 15% (14.47% on, 14.87% off).
- **The ~15% pooled figure is an average of very different sets.**
  - Single-turn group: on +2.62% (bound +2.14%), off +3.15% (bound +3.06%). Both are significantly below 15% (two-sided p = 0.0002). `multiple` itself: on +3.86%, off +4.02%.
  - Multi-turn group: on +17.30%, off +17.29%. Off is significantly above 15% (one-sided p = 0.016); on is not (p = 0.087).
  - Within multi-turn, `multi_turn_base` is above 15% in both modes (on 22.51%, p < 0.0001; off 23.23%, p < 0.0001). `multi_turn_long_context` is below 15% (on 13.31%, p = 0.63; off 9.43%, two-sided p = 0.009).
- **memory_vector surge to 40% (thinking-on).** The point estimate is +40.15%, but the permutation p for any saving is 0.055 and the p=0.05 bound is only **+1.85%**. The one-sided test for > 15% gives p = 0.21. The surge is **not statistically supported**. Cause: one case, `memory_vector_98-student-18`, where U ran 9 billed steps and used 644,925 tokens (31% of all `memory_vector` U tokens), while S used 6,181. That single case accounts for about 77% of the net S saving in `memory_vector`. Excluding it, S vs U falls to **+13.20%** (p = 0.11). Thinking-off `memory_vector` has no such outlier: +16.94%, p = 0.0001, bound +10.70%, and > 15% p = 0.31.
- **Conclusion on 15%:** in both modes S reliably saves tokens vs U. The size of the saving depends on the set: about 2–4% on single-turn, about 17–23% on most multi-turn sets, and unstable on memory. A blanket "S saves 15%" is a pooled average. The apparent 40% on thinking-on `memory_vector` is a one-case effect.

## 4. Special hypothesis 2: S vs X, and whether X fired

**How often the X editor added a cue (identical in both modes):**

| scope | X cue present |
|---|---|
| memory_kv | 155/155 (100%) |
| memory_vector | 155/155 (100%) |
| memory_rec_sum | 0/155 (0%) |
| all four multi_turn sets | 0/800 (0%) |
| multiple / parallel_multiple / live_multiple / live_irrelevance | 4 / 3 / 13 / 8 |
| live_parallel / live_parallel_multiple / live_relevance | 0 / 0 / 0 |
| **Pooled** | **338/3,127 (10.8%)** |

S changed the tools on every scoring id with known hashes. So "X fired more" means the **memory_kv + memory_vector** stratum (310 ids), where X cued every case. `memory_rec_sum` is an **X-cue-absent** set: X sent the same tools as U.

**S vs X, accuracy:**
- Thinking-on:
  - Pooled S vs X +0.22 pp (p = 0.77). X vs SX +0.10 pp (p = 0.92). No significance.
  - `memory_vector`: S vs X −5.81 pp (p = 0.16), X ahead but not significant.
  - `memory_rec_sum` (X cue absent): S vs X **+10.97 pp (p = 0.0076)**, S ahead of X. X vs U −11.61 pp (p = 0.0014).
  - X-cue-present stratum (338): S vs X −3.85 pp (p = 0.15); memory_kv+vector only: **−5.48 pp (p = 0.0498)**, X ahead, borderline raw and not robust to multiplicity.
  - X-cue-absent stratum (2,789): S vs X +0.72 pp (p = 0.31).
- Thinking-off:
  - Pooled S vs X −0.54 pp (p = 0.37).
  - `memory_kv` (X cue present): S vs X **−18.06 pp (p = 0.0005)**. S vs SX −17.42 pp (p = 0.0001).
  - `memory_vector`: S vs X +8.39 pp (p = 0.10), S ahead.
  - `memory_rec_sum` (X cue absent, 155): S vs X +0.65 pp (p = 1.0). But SX beats both: S vs SX −8.39 pp (p = 0.029), X vs SX −9.03 pp (p = 0.016).
  - X-cue-present stratum: S vs X −4.14 pp (p = 0.23). X-cue-absent: −0.11 pp (p = 0.89).

**S vs X, tokens:**
- Thinking-on pooled: S vs X +17.90% (p = 0.0001, bound +14.42%). X-cue-present: S vs X +14.45% (p = 0.0046). X-cue-absent: +18.03% (p < 0.0001).
- Thinking-off pooled: S vs X +17.54% (p = 0.0001, bound +16.00%). In the X-cue-present memory_kv+vector stratum, S vs X is +35.60% (p < 0.0001), because X used far more tokens than U there (X vs U −29.5% on that stratum).

**Conclusion on S vs X and X firing.**
- Where X added no cue (about 89% of scoring ids), X's tools equal U's. Any X-vs-U difference there comes from sampling variation in the model's trajectory, or, for memory, from a different stored memory built during the prereq chain. On every `memory_rec_sum` scoring id where both ran (thinking-on 155/155, thinking-off 125/125 U-finished), the first request's tools hash is the same for X and U, but the first request body hash differs. This is consistent with a different stored memory carried over from the prereq chain, though the hashes alone do not prove that.
- The two memory exceptions Jacky named behave differently:
  - **memory_vector:** X cued every case. Thinking-on accuracy favours X over S (−5.81 pp for S vs X, p = 0.16). Thinking-off favours S (+8.39 pp, p = 0.10). Neither is significant.
  - **memory_rec_sum:** X cued **no** case, yet thinking-on X accuracy is 11.6 pp below U (p = 0.0014) and 11.0 pp below S (p = 0.0076). **This exception is not explained by X firing more. It happened where X did not fire at all.**
- In the "X fired more" stratum (memory_kv + memory_vector), X and SX are directionally ahead of S on accuracy in both modes: on −5.48 pp (p = 0.050), off −4.84 pp (p = 0.20). Neither survives multiplicity. On tokens, S uses fewer tokens than X in that stratum in both modes (on +14.57%, p = 0.006; off +35.60%, p < 0.0001).
- Overall: the claim "S usually does better than X on accuracy" is not supported by a significant pooled difference in either mode. The claim "X has little significance" holds for pooled accuracy and pooled tokens. The memory sets are where the arms separate, and the separation is not tied to whether X fired.

## 5. Special hypothesis 3: are S and X effects independent (S × X = SX)?

**Tokens** (log-interaction; positive observed/predicted ratio = SX used more tokens than multiplicative independence predicts, i.e. the combination saved less than expected):
- Thinking-on pooled: SX saving observed **+10.48%** vs multiplicative prediction **+16.48%**, p = 0.083. SX saved less than independence predicts, but the difference is not significant at 0.05.
- Thinking-off pooled (four-arm N=3,096): observed **+15.94%** vs predicted **+15.22%**, p = 0.40. Consistent with independence.
- Per set:
  - Thinking-on `multi_turn_base`: observed +18.50% vs predicted +24.80%, **p = 0.0008**.
  - Thinking-on `memory_vector`: observed +22.49% vs predicted +58.31%, p = 0.0498. This is driven by the same outlier: excluding it, observed −10.25% vs predicted +12.37%, p = 0.14.
  - Thinking-off `memory_vector`: observed +19.75% vs predicted +7.16%, p = 0.045. SX saved more than independence predicts.
  - Thinking-off `memory_rec_sum` (N=125): observed −32.48% vs predicted −0.31%, **p = 0.0002**. SX used far more tokens than independence predicts.
  - Thinking-on `live_parallel` p = 0.0002 is a **tiny-N bootstrap artifact** (N=2; all three distinct bootstrap resamples have the same sign). Do not read it as evidence.

**Accuracy** (additive pp interaction):
- Thinking-on pooled: interaction +0.54 pp, p = 0.56.
- Thinking-off pooled: all-ids +0.54 pp (p = 0.48); four-arm +1.00 pp (p = 0.19).
- No per-set accuracy interaction is significant at 0.05. The largest is thinking-off `memory_rec_sum` both-finished (U-finished 125): +11.20 pp, p = 0.063. SX did better than the sum of the S and X effects there.

**Conclusion on independence.** For pooled totals in both modes, neither tokens nor accuracy shows a significant S×X interaction, so independence is not rejected. The token interaction is directionally negative in thinking-on (SX saved 10.5% vs 16.5% predicted). Individual sets reject independence for tokens: thinking-on `multi_turn_base`, thinking-off `memory_rec_sum`, and borderline thinking-off `memory_vector`. Treat "S × X = SX" as a reasonable pooled approximation, not a set-by-set rule.


## 6. Full result tables


### 6.1 Accuracy: Thinking-on (all-ids = scored = complete-case)

| scope | pair (A vs B) | n | A correct | B correct | Δ pp (A−B) | discordant A✓B✗ / A✗B✓ | McNemar exact p (two-sided) | BH q (sensitivity) | note |
|---|---|---|---|---|---|---|---|---|---|
| multiple | S vs U | 200 | 186/200 | 185/200 | +0.50 | 5/4 | 1.0000 | 1.0000 |  |
| multiple | X vs U | 200 | 182/200 | 185/200 | -1.50 | 4/7 | 0.5488 | 1.0000 |  |
| multiple | SX vs U | 200 | 180/200 | 185/200 | -2.50 | 2/7 | 0.1797 | 1.0000 |  |
| multiple | S vs X | 200 | 186/200 | 182/200 | +2.00 | 6/2 | 0.2891 | 1.0000 |  |
| multiple | S vs SX | 200 | 186/200 | 180/200 | +3.00 | 9/3 | 0.1460 | 1.0000 |  |
| multiple | X vs SX | 200 | 182/200 | 180/200 | +1.00 | 6/4 | 0.7539 | 1.0000 |  |
| parallel_multiple | S vs U | 200 | 168/200 | 163/200 | +2.50 | 10/5 | 0.3018 | 1.0000 |  |
| parallel_multiple | X vs U | 200 | 164/200 | 163/200 | +0.50 | 8/7 | 1.0000 | 1.0000 |  |
| parallel_multiple | SX vs U | 200 | 165/200 | 163/200 | +1.00 | 8/6 | 0.7905 | 1.0000 |  |
| parallel_multiple | S vs X | 200 | 168/200 | 164/200 | +2.00 | 11/7 | 0.4807 | 1.0000 |  |
| parallel_multiple | S vs SX | 200 | 168/200 | 165/200 | +1.50 | 8/5 | 0.5811 | 1.0000 |  |
| parallel_multiple | X vs SX | 200 | 164/200 | 165/200 | -0.50 | 7/8 | 1.0000 | 1.0000 |  |
| live_multiple | S vs U | 1053 | 801/1053 | 795/1053 | +0.57 | 43/37 | 0.5764 | 1.0000 |  |
| live_multiple | X vs U | 1053 | 790/1053 | 795/1053 | -0.47 | 35/40 | 0.6445 | 1.0000 |  |
| live_multiple | SX vs U | 1053 | 797/1053 | 795/1053 | +0.19 | 42/40 | 0.9122 | 1.0000 |  |
| live_multiple | S vs X | 1053 | 801/1053 | 790/1053 | +1.04 | 45/34 | 0.2604 | 1.0000 |  |
| live_multiple | S vs SX | 1053 | 801/1053 | 797/1053 | +0.38 | 35/31 | 0.7122 | 1.0000 |  |
| live_multiple | X vs SX | 1053 | 790/1053 | 797/1053 | -0.66 | 29/36 | 0.4570 | 1.0000 |  |
| live_parallel | S vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | X vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | SX vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | S vs X | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | S vs SX | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | X vs SX | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel_multiple | S vs U | 24 | 16/24 | 17/24 | -4.17 | 2/3 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | X vs U | 24 | 16/24 | 17/24 | -4.17 | 1/2 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | SX vs U | 24 | 16/24 | 17/24 | -4.17 | 0/1 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | S vs X | 24 | 16/24 | 16/24 | +0.00 | 1/1 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | S vs SX | 24 | 16/24 | 16/24 | +0.00 | 2/2 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | X vs SX | 24 | 16/24 | 16/24 | +0.00 | 1/1 | 1.0000 | 1.0000 |  |
| live_irrelevance | S vs U | 372 | 281/372 | 285/372 | -1.08 | 4/8 | 0.3877 | 1.0000 |  |
| live_irrelevance | X vs U | 372 | 277/372 | 285/372 | -2.15 | 7/15 | 0.1338 | 1.0000 |  |
| live_irrelevance | SX vs U | 372 | 277/372 | 285/372 | -2.15 | 6/14 | 0.1153 | 1.0000 |  |
| live_irrelevance | S vs X | 372 | 281/372 | 277/372 | +1.08 | 13/9 | 0.5235 | 1.0000 |  |
| live_irrelevance | S vs SX | 372 | 281/372 | 277/372 | +1.08 | 10/6 | 0.4545 | 1.0000 |  |
| live_irrelevance | X vs SX | 372 | 277/372 | 277/372 | +0.00 | 9/9 | 1.0000 | 1.0000 |  |
| live_relevance | S vs U | 11 | 8/11 | 7/11 | +9.09 | 1/0 | 1.0000 | 1.0000 | low power |
| live_relevance | X vs U | 11 | 8/11 | 7/11 | +9.09 | 2/1 | 1.0000 | 1.0000 | low power |
| live_relevance | SX vs U | 11 | 7/11 | 7/11 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_relevance | S vs X | 11 | 8/11 | 8/11 | +0.00 | 1/1 | 1.0000 | 1.0000 | low power |
| live_relevance | S vs SX | 11 | 8/11 | 7/11 | +9.09 | 1/0 | 1.0000 | 1.0000 | low power |
| live_relevance | X vs SX | 11 | 8/11 | 7/11 | +9.09 | 2/1 | 1.0000 | 1.0000 | low power |
| multi_turn_base | S vs U | 200 | 119/200 | 126/200 | -3.50 | 18/25 | 0.3604 | 1.0000 |  |
| multi_turn_base | X vs U | 200 | 121/200 | 126/200 | -2.50 | 18/23 | 0.5327 | 1.0000 |  |
| multi_turn_base | SX vs U | 200 | 124/200 | 126/200 | -1.00 | 18/20 | 0.8714 | 1.0000 |  |
| multi_turn_base | S vs X | 200 | 119/200 | 121/200 | -1.00 | 20/22 | 0.8776 | 1.0000 |  |
| multi_turn_base | S vs SX | 200 | 119/200 | 124/200 | -2.50 | 16/21 | 0.5114 | 1.0000 |  |
| multi_turn_base | X vs SX | 200 | 121/200 | 124/200 | -1.50 | 19/22 | 0.7552 | 1.0000 |  |
| multi_turn_miss_func | S vs U | 200 | 97/200 | 103/200 | -3.00 | 20/26 | 0.4614 | 1.0000 |  |
| multi_turn_miss_func | X vs U | 200 | 106/200 | 103/200 | +1.50 | 28/25 | 0.7838 | 1.0000 |  |
| multi_turn_miss_func | SX vs U | 200 | 106/200 | 103/200 | +1.50 | 28/25 | 0.7838 | 1.0000 |  |
| multi_turn_miss_func | S vs X | 200 | 97/200 | 106/200 | -4.50 | 21/30 | 0.2624 | 1.0000 |  |
| multi_turn_miss_func | S vs SX | 200 | 97/200 | 106/200 | -4.50 | 19/28 | 0.2430 | 1.0000 |  |
| multi_turn_miss_func | X vs SX | 200 | 106/200 | 106/200 | +0.00 | 29/29 | 1.0000 | 1.0000 |  |
| multi_turn_miss_param | S vs U | 200 | 94/200 | 95/200 | -0.50 | 24/25 | 1.0000 | 1.0000 |  |
| multi_turn_miss_param | X vs U | 200 | 96/200 | 95/200 | +0.50 | 23/22 | 1.0000 | 1.0000 |  |
| multi_turn_miss_param | SX vs U | 200 | 87/200 | 95/200 | -4.00 | 25/33 | 0.3581 | 1.0000 |  |
| multi_turn_miss_param | S vs X | 200 | 94/200 | 96/200 | -1.00 | 23/25 | 0.8854 | 1.0000 |  |
| multi_turn_miss_param | S vs SX | 200 | 94/200 | 87/200 | +3.50 | 29/22 | 0.4011 | 1.0000 |  |
| multi_turn_miss_param | X vs SX | 200 | 96/200 | 87/200 | +4.50 | 35/26 | 0.3057 | 1.0000 |  |
| multi_turn_long_context | S vs U | 200 | 109/200 | 115/200 | -3.00 | 19/25 | 0.4514 | 1.0000 |  |
| multi_turn_long_context | X vs U | 200 | 112/200 | 115/200 | -1.50 | 17/20 | 0.7428 | 1.0000 |  |
| multi_turn_long_context | SX vs U | 200 | 107/200 | 115/200 | -4.00 | 18/26 | 0.2912 | 1.0000 |  |
| multi_turn_long_context | S vs X | 200 | 109/200 | 112/200 | -1.50 | 20/23 | 0.7608 | 1.0000 |  |
| multi_turn_long_context | S vs SX | 200 | 109/200 | 107/200 | +1.00 | 24/22 | 0.8830 | 1.0000 |  |
| multi_turn_long_context | X vs SX | 200 | 112/200 | 107/200 | +2.50 | 21/16 | 0.5114 | 1.0000 |  |
| memory_kv | S vs U | 155 | 115/155 | 120/155 | -3.23 | 13/18 | 0.4731 | 1.0000 |  |
| memory_kv | X vs U | 155 | 123/155 | 120/155 | +1.94 | 19/16 | 0.7359 | 1.0000 |  |
| memory_kv | SX vs U | 155 | 121/155 | 120/155 | +0.65 | 20/19 | 1.0000 | 1.0000 |  |
| memory_kv | S vs X | 155 | 115/155 | 123/155 | -5.16 | 13/21 | 0.2295 | 1.0000 |  |
| memory_kv | S vs SX | 155 | 115/155 | 121/155 | -3.87 | 14/20 | 0.3915 | 1.0000 |  |
| memory_kv | X vs SX | 155 | 123/155 | 121/155 | +1.29 | 20/18 | 0.8714 | 1.0000 |  |
| memory_vector | S vs U | 155 | 121/155 | 123/155 | -1.29 | 14/16 | 0.8555 | 1.0000 |  |
| memory_vector | X vs U | 155 | 130/155 | 123/155 | +4.52 | 15/8 | 0.2100 | 1.0000 |  |
| memory_vector | SX vs U | 155 | 131/155 | 123/155 | +5.16 | 17/9 | 0.1686 | 1.0000 |  |
| memory_vector | S vs X | 155 | 121/155 | 130/155 | -5.81 | 12/21 | 0.1628 | 1.0000 |  |
| memory_vector | S vs SX | 155 | 121/155 | 131/155 | -6.45 | 12/22 | 0.1214 | 1.0000 |  |
| memory_vector | X vs SX | 155 | 130/155 | 131/155 | -0.65 | 9/10 | 1.0000 | 1.0000 |  |
| memory_rec_sum | S vs U | 155 | 123/155 | 124/155 | -0.65 | 11/12 | 1.0000 | 1.0000 |  |
| memory_rec_sum | X vs U | 155 | 106/155 | 124/155 | -11.61 | 6/24 | 0.0014 | 0.1717 |  |
| memory_rec_sum | SX vs U | 155 | 110/155 | 124/155 | -9.03 | 11/25 | 0.0288 | 0.8645 |  |
| memory_rec_sum | S vs X | 155 | 123/155 | 106/155 | +10.97 | 27/10 | 0.0076 | 0.4579 |  |
| memory_rec_sum | S vs SX | 155 | 123/155 | 110/155 | +8.39 | 20/7 | 0.0192 | 0.7663 |  |
| memory_rec_sum | X vs SX | 155 | 106/155 | 110/155 | -2.58 | 16/20 | 0.6177 | 1.0000 |  |
| POOLED_ALL_SCORING | S vs U | 3127 | 2240/3127 | 2260/3127 | -0.64 | 184/204 | 0.3348 | 1.0000 |  |
| POOLED_ALL_SCORING | X vs U | 3127 | 2233/3127 | 2260/3127 | -0.86 | 183/210 | 0.1896 | 1.0000 |  |
| POOLED_ALL_SCORING | SX vs U | 3127 | 2230/3127 | 2260/3127 | -0.96 | 195/225 | 0.1570 | 1.0000 |  |
| POOLED_ALL_SCORING | S vs X | 3127 | 2240/3127 | 2233/3127 | +0.22 | 213/206 | 0.7695 | 1.0000 |  |
| POOLED_ALL_SCORING | S vs SX | 3127 | 2240/3127 | 2230/3127 | +0.32 | 199/189 | 0.6478 | 1.0000 |  |
| POOLED_ALL_SCORING | X vs SX | 3127 | 2233/3127 | 2230/3127 | +0.10 | 203/200 | 0.9207 | 1.0000 |  |
| GROUP_single_turn | S vs U | 1862 | 1462/1862 | 1454/1862 | +0.43 | 65/57 | 0.5264 | 1.0000 |  |
| GROUP_single_turn | X vs U | 1862 | 1439/1862 | 1454/1862 | -0.81 | 57/72 | 0.2176 | 1.0000 |  |
| GROUP_single_turn | SX vs U | 1862 | 1444/1862 | 1454/1862 | -0.54 | 58/68 | 0.4228 | 1.0000 |  |
| GROUP_single_turn | S vs X | 1862 | 1462/1862 | 1439/1862 | +1.24 | 77/54 | 0.0542 | 1.0000 |  |
| GROUP_single_turn | S vs SX | 1862 | 1462/1862 | 1444/1862 | +0.97 | 65/47 | 0.1078 | 1.0000 |  |
| GROUP_single_turn | X vs SX | 1862 | 1439/1862 | 1444/1862 | -0.27 | 54/59 | 0.7069 | 1.0000 |  |
| GROUP_multi_turn | S vs U | 800 | 419/800 | 439/800 | -2.50 | 81/101 | 0.1588 | 1.0000 |  |
| GROUP_multi_turn | X vs U | 800 | 435/800 | 439/800 | -0.50 | 86/90 | 0.8212 | 1.0000 |  |
| GROUP_multi_turn | SX vs U | 800 | 424/800 | 439/800 | -1.88 | 89/104 | 0.3136 | 1.0000 |  |
| GROUP_multi_turn | S vs X | 800 | 419/800 | 435/800 | -2.00 | 84/100 | 0.2688 | 1.0000 |  |
| GROUP_multi_turn | S vs SX | 800 | 419/800 | 424/800 | -0.62 | 88/93 | 0.7663 | 1.0000 |  |
| GROUP_multi_turn | X vs SX | 800 | 435/800 | 424/800 | +1.38 | 104/93 | 0.4763 | 1.0000 |  |
| GROUP_memory | S vs U | 465 | 359/465 | 367/465 | -1.72 | 38/46 | 0.4452 | 1.0000 |  |
| GROUP_memory | X vs U | 465 | 359/465 | 367/465 | -1.72 | 40/48 | 0.4557 | 1.0000 |  |
| GROUP_memory | SX vs U | 465 | 362/465 | 367/465 | -1.08 | 48/53 | 0.6908 | 1.0000 |  |
| GROUP_memory | S vs X | 465 | 359/465 | 359/465 | +0.00 | 52/52 | 1.0000 | 1.0000 |  |
| GROUP_memory | S vs SX | 465 | 359/465 | 362/465 | -0.65 | 46/49 | 0.8376 | 1.0000 |  |
| GROUP_memory | X vs SX | 465 | 359/465 | 362/465 | -0.65 | 45/48 | 0.8358 | 1.0000 |  |

### 6.2 Accuracy: Thinking-off, all-ids (skip = incorrect)

| scope | pair (A vs B) | n | A correct | B correct | Δ pp (A−B) | discordant A✓B✗ / A✗B✓ | McNemar exact p (two-sided) | BH q (sensitivity) | note |
|---|---|---|---|---|---|---|---|---|---|
| multiple | S vs U | 200 | 186/200 | 187/200 | -0.50 | 0/1 | 1.0000 | 1.0000 |  |
| multiple | X vs U | 200 | 185/200 | 187/200 | -1.00 | 0/2 | 0.5000 | 1.0000 |  |
| multiple | SX vs U | 200 | 187/200 | 187/200 | +0.00 | 0/0 | 1.0000 | 1.0000 |  |
| multiple | S vs X | 200 | 186/200 | 185/200 | +0.50 | 1/0 | 1.0000 | 1.0000 |  |
| multiple | S vs SX | 200 | 186/200 | 187/200 | -0.50 | 0/1 | 1.0000 | 1.0000 |  |
| multiple | X vs SX | 200 | 185/200 | 187/200 | -1.00 | 0/2 | 0.5000 | 1.0000 |  |
| parallel_multiple | S vs U | 200 | 176/200 | 175/200 | +0.50 | 3/2 | 1.0000 | 1.0000 |  |
| parallel_multiple | X vs U | 200 | 174/200 | 175/200 | -0.50 | 1/2 | 1.0000 | 1.0000 |  |
| parallel_multiple | SX vs U | 200 | 172/200 | 175/200 | -1.50 | 2/5 | 0.4531 | 1.0000 |  |
| parallel_multiple | S vs X | 200 | 176/200 | 174/200 | +1.00 | 3/1 | 0.6250 | 1.0000 |  |
| parallel_multiple | S vs SX | 200 | 176/200 | 172/200 | +2.00 | 5/1 | 0.2188 | 0.8352 |  |
| parallel_multiple | X vs SX | 200 | 174/200 | 172/200 | +1.00 | 4/2 | 0.6875 | 1.0000 |  |
| live_multiple | S vs U | 1053 | 811/1053 | 817/1053 | -0.57 | 12/18 | 0.3616 | 1.0000 |  |
| live_multiple | X vs U | 1053 | 817/1053 | 817/1053 | +0.00 | 7/7 | 1.0000 | 1.0000 |  |
| live_multiple | SX vs U | 1053 | 817/1053 | 817/1053 | +0.00 | 13/13 | 1.0000 | 1.0000 |  |
| live_multiple | S vs X | 1053 | 811/1053 | 817/1053 | -0.57 | 8/14 | 0.2863 | 0.9598 |  |
| live_multiple | S vs SX | 1053 | 811/1053 | 817/1053 | -0.57 | 5/11 | 0.2101 | 0.8273 |  |
| live_multiple | X vs SX | 1053 | 817/1053 | 817/1053 | +0.00 | 12/12 | 1.0000 | 1.0000 |  |
| live_parallel | S vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | X vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | SX vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | S vs X | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | S vs SX | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | X vs SX | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel_multiple | S vs U | 24 | 18/24 | 17/24 | +4.17 | 1/0 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | X vs U | 24 | 17/24 | 17/24 | +0.00 | 0/0 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | SX vs U | 24 | 18/24 | 17/24 | +4.17 | 1/0 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | S vs X | 24 | 18/24 | 17/24 | +4.17 | 1/0 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | S vs SX | 24 | 18/24 | 18/24 | +0.00 | 1/1 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | X vs SX | 24 | 17/24 | 18/24 | -4.17 | 0/1 | 1.0000 | 1.0000 |  |
| live_irrelevance | S vs U | 372 | 295/372 | 296/372 | -0.27 | 8/9 | 1.0000 | 1.0000 |  |
| live_irrelevance | X vs U | 372 | 295/372 | 296/372 | -0.27 | 3/4 | 1.0000 | 1.0000 |  |
| live_irrelevance | SX vs U | 372 | 294/372 | 296/372 | -0.54 | 6/8 | 0.7905 | 1.0000 |  |
| live_irrelevance | S vs X | 372 | 295/372 | 295/372 | +0.00 | 8/8 | 1.0000 | 1.0000 |  |
| live_irrelevance | S vs SX | 372 | 295/372 | 294/372 | +0.27 | 6/5 | 1.0000 | 1.0000 |  |
| live_irrelevance | X vs SX | 372 | 295/372 | 294/372 | +0.27 | 7/6 | 1.0000 | 1.0000 |  |
| live_relevance | S vs U | 11 | 8/11 | 9/11 | -9.09 | 0/1 | 1.0000 | 1.0000 | low power |
| live_relevance | X vs U | 11 | 9/11 | 9/11 | +0.00 | 1/1 | 1.0000 | 1.0000 | low power |
| live_relevance | SX vs U | 11 | 9/11 | 9/11 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_relevance | S vs X | 11 | 8/11 | 9/11 | -9.09 | 1/2 | 1.0000 | 1.0000 | low power |
| live_relevance | S vs SX | 11 | 8/11 | 9/11 | -9.09 | 0/1 | 1.0000 | 1.0000 | low power |
| live_relevance | X vs SX | 11 | 9/11 | 9/11 | +0.00 | 1/1 | 1.0000 | 1.0000 | low power |
| multi_turn_base | S vs U | 200 | 134/200 | 137/200 | -1.50 | 12/15 | 0.7011 | 1.0000 |  |
| multi_turn_base | X vs U | 200 | 138/200 | 137/200 | +0.50 | 8/7 | 1.0000 | 1.0000 |  |
| multi_turn_base | SX vs U | 200 | 132/200 | 137/200 | -2.50 | 11/16 | 0.4421 | 1.0000 |  |
| multi_turn_base | S vs X | 200 | 134/200 | 138/200 | -2.00 | 10/14 | 0.5413 | 1.0000 |  |
| multi_turn_base | S vs SX | 200 | 134/200 | 132/200 | +1.00 | 9/7 | 0.8036 | 1.0000 |  |
| multi_turn_base | X vs SX | 200 | 138/200 | 132/200 | +3.00 | 16/10 | 0.3269 | 0.9808 |  |
| multi_turn_miss_func | S vs U | 200 | 100/200 | 101/200 | -0.50 | 19/20 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | X vs U | 200 | 101/200 | 101/200 | +0.00 | 15/15 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | SX vs U | 200 | 100/200 | 101/200 | -0.50 | 19/20 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | S vs X | 200 | 100/200 | 101/200 | -0.50 | 19/20 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | S vs SX | 200 | 100/200 | 100/200 | +0.00 | 17/17 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | X vs SX | 200 | 101/200 | 100/200 | +0.50 | 22/21 | 1.0000 | 1.0000 |  |
| multi_turn_miss_param | S vs U | 200 | 101/200 | 96/200 | +2.50 | 15/10 | 0.4244 | 1.0000 |  |
| multi_turn_miss_param | X vs U | 200 | 89/200 | 96/200 | -3.50 | 9/16 | 0.2295 | 0.8506 |  |
| multi_turn_miss_param | SX vs U | 200 | 99/200 | 96/200 | +1.50 | 14/11 | 0.6900 | 1.0000 |  |
| multi_turn_miss_param | S vs X | 200 | 101/200 | 89/200 | +6.00 | 20/8 | 0.0357 | 0.3030 |  |
| multi_turn_miss_param | S vs SX | 200 | 101/200 | 99/200 | +1.00 | 13/11 | 0.8388 | 1.0000 |  |
| multi_turn_miss_param | X vs SX | 200 | 89/200 | 99/200 | -5.00 | 12/22 | 0.1214 | 0.6244 |  |
| multi_turn_long_context | S vs U | 200 | 114/200 | 122/200 | -4.00 | 9/17 | 0.1686 | 0.7083 |  |
| multi_turn_long_context | X vs U | 200 | 121/200 | 122/200 | -0.50 | 11/12 | 1.0000 | 1.0000 |  |
| multi_turn_long_context | SX vs U | 200 | 114/200 | 122/200 | -4.00 | 7/15 | 0.1338 | 0.6244 |  |
| multi_turn_long_context | S vs X | 200 | 114/200 | 121/200 | -3.50 | 11/18 | 0.2649 | 0.9538 |  |
| multi_turn_long_context | S vs SX | 200 | 114/200 | 114/200 | +0.00 | 9/9 | 1.0000 | 1.0000 |  |
| multi_turn_long_context | X vs SX | 200 | 121/200 | 114/200 | +3.50 | 14/7 | 0.1892 | 0.7692 |  |
| memory_kv | S vs U | 155 | 54/155 | 70/155 | -10.32 | 16/32 | 0.0293 | 0.2854 |  |
| memory_kv | X vs U | 155 | 82/155 | 70/155 | +7.74 | 26/14 | 0.0807 | 0.5083 |  |
| memory_kv | SX vs U | 155 | 81/155 | 70/155 | +7.10 | 27/16 | 0.1263 | 0.6244 |  |
| memory_kv | S vs X | 155 | 54/155 | 82/155 | -18.06 | 17/45 | 0.0005 | 0.0104 |  |
| memory_kv | S vs SX | 155 | 54/155 | 81/155 | -17.42 | 10/37 | <0.0001 | 0.0031 |  |
| memory_kv | X vs SX | 155 | 82/155 | 81/155 | +0.65 | 28/27 | 1.0000 | 1.0000 |  |
| memory_vector | S vs U | 155 | 90/155 | 77/155 | +8.39 | 28/15 | 0.0660 | 0.4620 |  |
| memory_vector | X vs U | 155 | 77/155 | 77/155 | +0.00 | 29/29 | 1.0000 | 1.0000 |  |
| memory_vector | SX vs U | 155 | 82/155 | 77/155 | +3.23 | 24/19 | 0.5424 | 1.0000 |  |
| memory_vector | S vs X | 155 | 90/155 | 77/155 | +8.39 | 34/21 | 0.1048 | 0.5763 |  |
| memory_vector | S vs SX | 155 | 90/155 | 82/155 | +5.16 | 28/20 | 0.3123 | 0.9598 |  |
| memory_vector | X vs SX | 155 | 77/155 | 82/155 | -3.23 | 27/32 | 0.6029 | 1.0000 |  |
| memory_rec_sum | S vs U | 155 | 106/155 | 92/155 | +9.03 | 27/13 | 0.0385 | 0.3030 |  |
| memory_rec_sum | X vs U | 155 | 105/155 | 92/155 | +8.39 | 18/5 | 0.0106 | 0.1673 |  |
| memory_rec_sum | SX vs U | 155 | 119/155 | 92/155 | +17.42 | 29/2 | <0.0001 | <0.0001 |  |
| memory_rec_sum | S vs X | 155 | 106/155 | 105/155 | +0.65 | 15/14 | 1.0000 | 1.0000 |  |
| memory_rec_sum | S vs SX | 155 | 106/155 | 119/155 | -8.39 | 9/22 | 0.0294 | 0.2854 |  |
| memory_rec_sum | X vs SX | 155 | 105/155 | 119/155 | -9.03 | 8/22 | 0.0161 | 0.2257 |  |
| POOLED_ALL_SCORING | S vs U | 3127 | 2195/3127 | 2198/3127 | -0.10 | 150/153 | 0.9086 | 1.0000 |  |
| POOLED_ALL_SCORING | X vs U | 3127 | 2212/3127 | 2198/3127 | +0.45 | 128/114 | 0.4034 | 1.0000 |  |
| POOLED_ALL_SCORING | SX vs U | 3127 | 2226/3127 | 2198/3127 | +0.90 | 153/125 | 0.1052 | 0.5763 |  |
| POOLED_ALL_SCORING | S vs X | 3127 | 2195/3127 | 2212/3127 | -0.54 | 148/165 | 0.3658 | 1.0000 |  |
| POOLED_ALL_SCORING | S vs SX | 3127 | 2195/3127 | 2226/3127 | -0.99 | 112/143 | 0.0601 | 0.4453 |  |
| POOLED_ALL_SCORING | X vs SX | 3127 | 2212/3127 | 2226/3127 | -0.45 | 151/165 | 0.4646 | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs U | 3096 | 2182/3096 | 2198/3096 | -0.52 | 137/153 | 0.3784 | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | X vs U | 3096 | 2201/3096 | 2198/3096 | +0.10 | 117/114 | 0.8953 | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | SX vs U | 3096 | 2216/3096 | 2198/3096 | +0.58 | 143/125 | 0.2991 | 0.9598 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs X | 3096 | 2182/3096 | 2201/3096 | -0.61 | 143/162 | 0.3027 | 0.9598 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs SX | 3096 | 2182/3096 | 2216/3096 | -1.10 | 109/143 | 0.0374 | 0.3030 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | X vs SX | 3096 | 2201/3096 | 2216/3096 | -0.48 | 148/163 | 0.4273 | 1.0000 |  |
| GROUP_single_turn | S vs U | 1862 | 1496/1862 | 1503/1862 | -0.38 | 24/31 | 0.4188 | 1.0000 |  |
| GROUP_single_turn | X vs U | 1862 | 1499/1862 | 1503/1862 | -0.21 | 12/16 | 0.5716 | 1.0000 |  |
| GROUP_single_turn | SX vs U | 1862 | 1499/1862 | 1503/1862 | -0.21 | 22/26 | 0.6655 | 1.0000 |  |
| GROUP_single_turn | S vs X | 1862 | 1496/1862 | 1499/1862 | -0.16 | 22/25 | 0.7709 | 1.0000 |  |
| GROUP_single_turn | S vs SX | 1862 | 1496/1862 | 1499/1862 | -0.16 | 17/20 | 0.7428 | 1.0000 |  |
| GROUP_single_turn | X vs SX | 1862 | 1499/1862 | 1499/1862 | +0.00 | 24/24 | 1.0000 | 1.0000 |  |
| GROUP_multi_turn | S vs U | 800 | 449/800 | 456/800 | -0.88 | 55/62 | 0.5793 | 1.0000 |  |
| GROUP_multi_turn | X vs U | 800 | 449/800 | 456/800 | -0.88 | 43/50 | 0.5341 | 1.0000 |  |
| GROUP_multi_turn | SX vs U | 800 | 445/800 | 456/800 | -1.38 | 51/62 | 0.3469 | 1.0000 |  |
| GROUP_multi_turn | S vs X | 800 | 449/800 | 449/800 | +0.00 | 60/60 | 1.0000 | 1.0000 |  |
| GROUP_multi_turn | S vs SX | 800 | 449/800 | 445/800 | +0.50 | 48/44 | 0.7547 | 1.0000 |  |
| GROUP_multi_turn | X vs SX | 800 | 449/800 | 445/800 | +0.50 | 64/60 | 0.7877 | 1.0000 |  |
| GROUP_memory | S vs U | 465 | 250/465 | 239/465 | +2.37 | 71/60 | 0.3824 | 1.0000 |  |
| GROUP_memory | X vs U | 465 | 264/465 | 239/465 | +5.38 | 73/48 | 0.0287 | 0.2854 |  |
| GROUP_memory | SX vs U | 465 | 282/465 | 239/465 | +9.25 | 80/37 | <0.0001 | 0.0031 |  |
| GROUP_memory | S vs X | 465 | 250/465 | 264/465 | -3.01 | 66/80 | 0.2819 | 0.9598 |  |
| GROUP_memory | S vs SX | 465 | 250/465 | 282/465 | -6.88 | 47/79 | 0.0055 | 0.0996 |  |
| GROUP_memory | X vs SX | 465 | 264/465 | 282/465 | -3.87 | 63/81 | 0.1563 | 0.7035 |  |

### 6.3 Accuracy: Thinking-off, both arms finished (paired on shared finished ids)

| scope | pair (A vs B) | n | A correct | B correct | Δ pp (A−B) | discordant A✓B✗ / A✗B✓ | McNemar exact p (two-sided) | BH q (sensitivity) | note |
|---|---|---|---|---|---|---|---|---|---|
| multiple | S vs U | 200 | 186/200 | 187/200 | -0.50 | 0/1 | 1.0000 | 1.0000 |  |
| multiple | X vs U | 200 | 185/200 | 187/200 | -1.00 | 0/2 | 0.5000 | 1.0000 |  |
| multiple | SX vs U | 200 | 187/200 | 187/200 | +0.00 | 0/0 | 1.0000 | 1.0000 |  |
| multiple | S vs X | 200 | 186/200 | 185/200 | +0.50 | 1/0 | 1.0000 | 1.0000 |  |
| multiple | S vs SX | 200 | 186/200 | 187/200 | -0.50 | 0/1 | 1.0000 | 1.0000 |  |
| multiple | X vs SX | 200 | 185/200 | 187/200 | -1.00 | 0/2 | 0.5000 | 1.0000 |  |
| parallel_multiple | S vs U | 200 | 176/200 | 175/200 | +0.50 | 3/2 | 1.0000 | 1.0000 |  |
| parallel_multiple | X vs U | 200 | 174/200 | 175/200 | -0.50 | 1/2 | 1.0000 | 1.0000 |  |
| parallel_multiple | SX vs U | 200 | 172/200 | 175/200 | -1.50 | 2/5 | 0.4531 | 1.0000 |  |
| parallel_multiple | S vs X | 200 | 176/200 | 174/200 | +1.00 | 3/1 | 0.6250 | 1.0000 |  |
| parallel_multiple | S vs SX | 200 | 176/200 | 172/200 | +2.00 | 5/1 | 0.2188 | 0.9187 |  |
| parallel_multiple | X vs SX | 200 | 174/200 | 172/200 | +1.00 | 4/2 | 0.6875 | 1.0000 |  |
| live_multiple | S vs U | 1053 | 811/1053 | 817/1053 | -0.57 | 12/18 | 0.3616 | 1.0000 |  |
| live_multiple | X vs U | 1053 | 817/1053 | 817/1053 | +0.00 | 7/7 | 1.0000 | 1.0000 |  |
| live_multiple | SX vs U | 1053 | 817/1053 | 817/1053 | +0.00 | 13/13 | 1.0000 | 1.0000 |  |
| live_multiple | S vs X | 1053 | 811/1053 | 817/1053 | -0.57 | 8/14 | 0.2863 | 1.0000 |  |
| live_multiple | S vs SX | 1053 | 811/1053 | 817/1053 | -0.57 | 5/11 | 0.2101 | 0.9187 |  |
| live_multiple | X vs SX | 1053 | 817/1053 | 817/1053 | +0.00 | 12/12 | 1.0000 | 1.0000 |  |
| live_parallel | S vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | X vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | SX vs U | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | S vs X | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | S vs SX | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel | X vs SX | 2 | 2/2 | 2/2 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_parallel_multiple | S vs U | 24 | 18/24 | 17/24 | +4.17 | 1/0 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | X vs U | 24 | 17/24 | 17/24 | +0.00 | 0/0 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | SX vs U | 24 | 18/24 | 17/24 | +4.17 | 1/0 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | S vs X | 24 | 18/24 | 17/24 | +4.17 | 1/0 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | S vs SX | 24 | 18/24 | 18/24 | +0.00 | 1/1 | 1.0000 | 1.0000 |  |
| live_parallel_multiple | X vs SX | 24 | 17/24 | 18/24 | -4.17 | 0/1 | 1.0000 | 1.0000 |  |
| live_irrelevance | S vs U | 372 | 295/372 | 296/372 | -0.27 | 8/9 | 1.0000 | 1.0000 |  |
| live_irrelevance | X vs U | 372 | 295/372 | 296/372 | -0.27 | 3/4 | 1.0000 | 1.0000 |  |
| live_irrelevance | SX vs U | 372 | 294/372 | 296/372 | -0.54 | 6/8 | 0.7905 | 1.0000 |  |
| live_irrelevance | S vs X | 372 | 295/372 | 295/372 | +0.00 | 8/8 | 1.0000 | 1.0000 |  |
| live_irrelevance | S vs SX | 372 | 295/372 | 294/372 | +0.27 | 6/5 | 1.0000 | 1.0000 |  |
| live_irrelevance | X vs SX | 372 | 295/372 | 294/372 | +0.27 | 7/6 | 1.0000 | 1.0000 |  |
| live_relevance | S vs U | 11 | 8/11 | 9/11 | -9.09 | 0/1 | 1.0000 | 1.0000 | low power |
| live_relevance | X vs U | 11 | 9/11 | 9/11 | +0.00 | 1/1 | 1.0000 | 1.0000 | low power |
| live_relevance | SX vs U | 11 | 9/11 | 9/11 | +0.00 | 0/0 | 1.0000 | 1.0000 | low power |
| live_relevance | S vs X | 11 | 8/11 | 9/11 | -9.09 | 1/2 | 1.0000 | 1.0000 | low power |
| live_relevance | S vs SX | 11 | 8/11 | 9/11 | -9.09 | 0/1 | 1.0000 | 1.0000 | low power |
| live_relevance | X vs SX | 11 | 9/11 | 9/11 | +0.00 | 1/1 | 1.0000 | 1.0000 | low power |
| multi_turn_base | S vs U | 200 | 134/200 | 137/200 | -1.50 | 12/15 | 0.7011 | 1.0000 |  |
| multi_turn_base | X vs U | 200 | 138/200 | 137/200 | +0.50 | 8/7 | 1.0000 | 1.0000 |  |
| multi_turn_base | SX vs U | 200 | 132/200 | 137/200 | -2.50 | 11/16 | 0.4421 | 1.0000 |  |
| multi_turn_base | S vs X | 200 | 134/200 | 138/200 | -2.00 | 10/14 | 0.5413 | 1.0000 |  |
| multi_turn_base | S vs SX | 200 | 134/200 | 132/200 | +1.00 | 9/7 | 0.8036 | 1.0000 |  |
| multi_turn_base | X vs SX | 200 | 138/200 | 132/200 | +3.00 | 16/10 | 0.3269 | 1.0000 |  |
| multi_turn_miss_func | S vs U | 200 | 100/200 | 101/200 | -0.50 | 19/20 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | X vs U | 200 | 101/200 | 101/200 | +0.00 | 15/15 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | SX vs U | 199 | 100/199 | 101/199 | -0.50 | 19/20 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | S vs X | 200 | 100/200 | 101/200 | -0.50 | 19/20 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | S vs SX | 199 | 100/199 | 100/199 | +0.00 | 17/17 | 1.0000 | 1.0000 |  |
| multi_turn_miss_func | X vs SX | 199 | 101/199 | 100/199 | +0.50 | 22/21 | 1.0000 | 1.0000 |  |
| multi_turn_miss_param | S vs U | 200 | 101/200 | 96/200 | +2.50 | 15/10 | 0.4244 | 1.0000 |  |
| multi_turn_miss_param | X vs U | 200 | 89/200 | 96/200 | -3.50 | 9/16 | 0.2295 | 0.9329 |  |
| multi_turn_miss_param | SX vs U | 200 | 99/200 | 96/200 | +1.50 | 14/11 | 0.6900 | 1.0000 |  |
| multi_turn_miss_param | S vs X | 200 | 101/200 | 89/200 | +6.00 | 20/8 | 0.0357 | 0.3627 |  |
| multi_turn_miss_param | S vs SX | 200 | 101/200 | 99/200 | +1.00 | 13/11 | 0.8388 | 1.0000 |  |
| multi_turn_miss_param | X vs SX | 200 | 89/200 | 99/200 | -5.00 | 12/22 | 0.1214 | 0.7330 |  |
| multi_turn_long_context | S vs U | 200 | 114/200 | 122/200 | -4.00 | 9/17 | 0.1686 | 0.8172 |  |
| multi_turn_long_context | X vs U | 200 | 121/200 | 122/200 | -0.50 | 11/12 | 1.0000 | 1.0000 |  |
| multi_turn_long_context | SX vs U | 200 | 114/200 | 122/200 | -4.00 | 7/15 | 0.1338 | 0.7330 |  |
| multi_turn_long_context | S vs X | 200 | 114/200 | 121/200 | -3.50 | 11/18 | 0.2649 | 1.0000 |  |
| multi_turn_long_context | S vs SX | 200 | 114/200 | 114/200 | +0.00 | 9/9 | 1.0000 | 1.0000 |  |
| multi_turn_long_context | X vs SX | 200 | 121/200 | 114/200 | +3.50 | 14/7 | 0.1892 | 0.8832 |  |
| memory_kv | S vs U | 155 | 54/155 | 70/155 | -10.32 | 16/32 | 0.0293 | 0.3373 |  |
| memory_kv | X vs U | 155 | 82/155 | 70/155 | +7.74 | 26/14 | 0.0807 | 0.5981 |  |
| memory_kv | SX vs U | 155 | 81/155 | 70/155 | +7.10 | 27/16 | 0.1263 | 0.7330 |  |
| memory_kv | S vs X | 155 | 54/155 | 82/155 | -18.06 | 17/45 | 0.0005 | 0.0125 |  |
| memory_kv | S vs SX | 155 | 54/155 | 81/155 | -17.42 | 10/37 | <0.0001 | 0.0062 |  |
| memory_kv | X vs SX | 155 | 82/155 | 81/155 | +0.65 | 28/27 | 1.0000 | 1.0000 |  |
| memory_vector | S vs U | 155 | 90/155 | 77/155 | +8.39 | 28/15 | 0.0660 | 0.5543 |  |
| memory_vector | X vs U | 155 | 77/155 | 77/155 | +0.00 | 29/29 | 1.0000 | 1.0000 |  |
| memory_vector | SX vs U | 155 | 82/155 | 77/155 | +3.23 | 24/19 | 0.5424 | 1.0000 |  |
| memory_vector | S vs X | 155 | 90/155 | 77/155 | +8.39 | 34/21 | 0.1048 | 0.6949 |  |
| memory_vector | S vs SX | 155 | 90/155 | 82/155 | +5.16 | 28/20 | 0.3123 | 1.0000 |  |
| memory_vector | X vs SX | 155 | 77/155 | 82/155 | -3.23 | 27/32 | 0.6029 | 1.0000 |  |
| memory_rec_sum | S vs U | 125 | 93/125 | 92/125 | +0.80 | 14/13 | 1.0000 | 1.0000 |  |
| memory_rec_sum | X vs U | 125 | 94/125 | 92/125 | +1.60 | 7/5 | 0.7744 | 1.0000 |  |
| memory_rec_sum | SX vs U | 125 | 109/125 | 92/125 | +13.60 | 19/2 | 0.0002 | 0.0083 |  |
| memory_rec_sum | S vs X | 155 | 106/155 | 105/155 | +0.65 | 15/14 | 1.0000 | 1.0000 |  |
| memory_rec_sum | S vs SX | 155 | 106/155 | 119/155 | -8.39 | 9/22 | 0.0294 | 0.3373 |  |
| memory_rec_sum | X vs SX | 155 | 105/155 | 119/155 | -9.03 | 8/22 | 0.0161 | 0.2540 |  |
| POOLED_ALL_SCORING | S vs U | 3097 | 2182/3097 | 2198/3097 | -0.52 | 137/153 | 0.3784 | 1.0000 |  |
| POOLED_ALL_SCORING | X vs U | 3097 | 2201/3097 | 2198/3097 | +0.10 | 117/114 | 0.8953 | 1.0000 |  |
| POOLED_ALL_SCORING | SX vs U | 3096 | 2216/3096 | 2198/3096 | +0.58 | 143/125 | 0.2991 | 1.0000 |  |
| POOLED_ALL_SCORING | S vs X | 3127 | 2195/3127 | 2212/3127 | -0.54 | 148/165 | 0.3658 | 1.0000 |  |
| POOLED_ALL_SCORING | S vs SX | 3126 | 2195/3126 | 2226/3126 | -0.99 | 112/143 | 0.0601 | 0.5407 |  |
| POOLED_ALL_SCORING | X vs SX | 3126 | 2212/3126 | 2226/3126 | -0.45 | 151/165 | 0.4646 | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs U | 3096 | 2182/3096 | 2198/3096 | -0.52 | 137/153 | 0.3784 | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | X vs U | 3096 | 2201/3096 | 2198/3096 | +0.10 | 117/114 | 0.8953 | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | SX vs U | 3096 | 2216/3096 | 2198/3096 | +0.58 | 143/125 | 0.2991 | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs X | 3096 | 2182/3096 | 2201/3096 | -0.61 | 143/162 | 0.3027 | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs SX | 3096 | 2182/3096 | 2216/3096 | -1.10 | 109/143 | 0.0374 | 0.3627 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | X vs SX | 3096 | 2201/3096 | 2216/3096 | -0.48 | 148/163 | 0.4273 | 1.0000 |  |
| GROUP_single_turn | S vs U | 1862 | 1496/1862 | 1503/1862 | -0.38 | 24/31 | 0.4188 | 1.0000 |  |
| GROUP_single_turn | X vs U | 1862 | 1499/1862 | 1503/1862 | -0.21 | 12/16 | 0.5716 | 1.0000 |  |
| GROUP_single_turn | SX vs U | 1862 | 1499/1862 | 1503/1862 | -0.21 | 22/26 | 0.6655 | 1.0000 |  |
| GROUP_single_turn | S vs X | 1862 | 1496/1862 | 1499/1862 | -0.16 | 22/25 | 0.7709 | 1.0000 |  |
| GROUP_single_turn | S vs SX | 1862 | 1496/1862 | 1499/1862 | -0.16 | 17/20 | 0.7428 | 1.0000 |  |
| GROUP_single_turn | X vs SX | 1862 | 1499/1862 | 1499/1862 | +0.00 | 24/24 | 1.0000 | 1.0000 |  |
| GROUP_multi_turn | S vs U | 800 | 449/800 | 456/800 | -0.88 | 55/62 | 0.5793 | 1.0000 |  |
| GROUP_multi_turn | X vs U | 800 | 449/800 | 456/800 | -0.88 | 43/50 | 0.5341 | 1.0000 |  |
| GROUP_multi_turn | SX vs U | 799 | 445/799 | 456/799 | -1.38 | 51/62 | 0.3469 | 1.0000 |  |
| GROUP_multi_turn | S vs X | 800 | 449/800 | 449/800 | +0.00 | 60/60 | 1.0000 | 1.0000 |  |
| GROUP_multi_turn | S vs SX | 799 | 449/799 | 445/799 | +0.50 | 48/44 | 0.7547 | 1.0000 |  |
| GROUP_multi_turn | X vs SX | 799 | 449/799 | 445/799 | +0.50 | 64/60 | 0.7877 | 1.0000 |  |
| GROUP_memory | S vs U | 435 | 237/435 | 239/435 | -0.46 | 58/60 | 0.9267 | 1.0000 |  |
| GROUP_memory | X vs U | 435 | 253/435 | 239/435 | +3.22 | 62/48 | 0.2150 | 0.9187 |  |
| GROUP_memory | SX vs U | 435 | 272/435 | 239/435 | +7.59 | 70/37 | 0.0018 | 0.0386 |  |
| GROUP_memory | S vs X | 465 | 250/465 | 264/465 | -3.01 | 66/80 | 0.2819 | 1.0000 |  |
| GROUP_memory | S vs SX | 465 | 250/465 | 282/465 | -6.88 | 47/79 | 0.0055 | 0.0996 |  |
| GROUP_memory | X vs SX | 465 | 264/465 | 282/465 | -3.87 | 63/81 | 0.1563 | 0.8172 |  |

### 6.4 Tokens: Thinking-on (total tokens, both arms finished)

| scope | pair (A vs B) | n (both finished) | point savings A vs B | perm. p (one-sided, saving>0) | p=0.05 savings (one-sided 95% lower bound) | bootstrap 95% CI (two-sided) | BH q (sensitivity) | note |
|---|---|---|---|---|---|---|---|---|
| multiple | S vs U | 200 | +3.86% | <0.0001 | +3.24% | [+3.12%, +4.55%] | 0.0004 |  |
| multiple | X vs U | 200 | -0.34% | 0.6794 | -1.26% | [-1.48%, +0.53%] | 0.9109 |  |
| multiple | SX vs U | 200 | +3.48% | <0.0001 | +2.93% | [+2.83%, +4.09%] | 0.0004 |  |
| multiple | S vs X | 200 | +4.18% | <0.0001 | +3.63% | [+3.53%, +4.89%] | 0.0004 |  |
| multiple | S vs SX | 200 | +0.39% | 0.1461 | -0.20% | [-0.31%, +1.07%] | 0.2831 |  |
| multiple | X vs SX | 200 | -3.96% | 1.0000 | -4.87% | [-5.09%, -3.05%] | 1.0000 |  |
| parallel_multiple | S vs U | 200 | +2.30% | 0.0021 | +0.84% | [+0.52%, +3.86%] | 0.0081 |  |
| parallel_multiple | X vs U | 200 | -0.36% | 0.6907 | -1.56% | [-1.81%, +0.95%] | 0.9109 |  |
| parallel_multiple | SX vs U | 200 | +0.55% | 0.3358 | -1.52% | [-1.95%, +2.54%] | 0.5445 |  |
| parallel_multiple | S vs X | 200 | +2.65% | 0.0017 | +1.20% | [+0.89%, +4.40%] | 0.0068 |  |
| parallel_multiple | S vs SX | 200 | +1.76% | 0.1092 | -0.32% | [-0.67%, +4.53%] | 0.2299 |  |
| parallel_multiple | X vs SX | 200 | -0.92% | 0.7372 | -2.93% | [-3.23%, +1.91%] | 0.9149 |  |
| live_multiple | S vs U | 1053 | +2.80% | <0.0001 | +2.24% | [+2.12%, +3.40%] | 0.0004 |  |
| live_multiple | X vs U | 1053 | +0.04% | 0.4600 | -0.41% | [-0.50%, +0.56%] | 0.6987 |  |
| live_multiple | SX vs U | 1053 | +2.56% | <0.0001 | +2.03% | [+1.93%, +3.14%] | 0.0004 |  |
| live_multiple | S vs X | 1053 | +2.76% | <0.0001 | +2.31% | [+2.20%, +3.26%] | 0.0004 |  |
| live_multiple | S vs SX | 1053 | +0.25% | 0.2257 | -0.27% | [-0.37%, +0.85%] | 0.3814 |  |
| live_multiple | X vs SX | 1053 | -2.59% | 1.0000 | -3.03% | [-3.12%, -2.03%] | 1.0000 |  |
| live_parallel | S vs U | 2 | +0.08% | 0.5000 | -0.94% | [-0.94%, +1.03%] | 0.7317 | low power |
| live_parallel | X vs U | 2 | -0.38% | 0.7500 | -1.03% | [-1.03%, +0.31%] | 0.9149 | low power |
| live_parallel | SX vs U | 2 | +1.21% | 0.5000 | +0.00% | [+0.00%, +2.35%] | 0.7317 | low power |
| live_parallel | S vs X | 2 | +0.45% | 0.5000 | -1.26% | [-1.26%, +2.04%] | 0.7317 | low power |
| live_parallel | S vs SX | 2 | -1.15% | 1.0000 | -1.36% | [-1.36%, -0.94%] | 1.0000 | low power |
| live_parallel | X vs SX | 2 | -1.61% | 0.7500 | -3.46% | [-3.46%, +0.31%] | 0.9149 | low power |
| live_parallel_multiple | S vs U | 24 | +2.57% | <0.0001 | +1.68% | [+1.50%, +3.57%] | 0.0004 |  |
| live_parallel_multiple | X vs U | 24 | +0.42% | 0.1989 | -0.32% | [-0.46%, +1.38%] | 0.3459 |  |
| live_parallel_multiple | SX vs U | 24 | +3.48% | <0.0001 | +2.69% | [+2.56%, +4.46%] | 0.0004 |  |
| live_parallel_multiple | S vs X | 24 | +2.15% | 0.0031 | +1.03% | [+0.81%, +3.47%] | 0.0109 |  |
| live_parallel_multiple | S vs SX | 24 | -0.94% | 0.8851 | -2.19% | [-2.46%, +0.44%] | 0.9926 |  |
| live_parallel_multiple | X vs SX | 24 | -3.16% | 1.0000 | -4.31% | [-4.56%, -1.95%] | 1.0000 |  |
| live_irrelevance | S vs U | 372 | +1.95% | 0.0058 | +0.56% | [+0.26%, +3.39%] | 0.0193 |  |
| live_irrelevance | X vs U | 372 | -0.52% | 0.7355 | -1.84% | [-2.14%, +0.82%] | 0.9149 |  |
| live_irrelevance | SX vs U | 372 | +2.63% | <0.0001 | +1.60% | [+1.41%, +3.77%] | 0.0004 |  |
| live_irrelevance | S vs X | 372 | +2.46% | 0.0029 | +0.89% | [+0.57%, +4.12%] | 0.0105 |  |
| live_irrelevance | S vs SX | 372 | -0.70% | 0.7930 | -2.12% | [-2.44%, +0.72%] | 0.9240 |  |
| live_irrelevance | X vs SX | 372 | -3.24% | 1.0000 | -4.41% | [-4.66%, -1.88%] | 1.0000 |  |
| live_relevance | S vs U | 11 | +1.46% | 0.3755 | -4.16% | [-5.13%, +8.08%] | 0.5852 | low power |
| live_relevance | X vs U | 11 | -9.54% | 0.7998 | -26.48% | [-30.64%, +5.47%] | 0.9240 | low power |
| live_relevance | SX vs U | 11 | -20.19% | 0.6865 | -61.04% | [-69.42%, +4.72%] | 0.9109 | low power |
| live_relevance | S vs X | 11 | +10.04% | 0.0698 | +0.84% | [+0.04%, +21.42%] | 0.1676 | low power |
| live_relevance | S vs SX | 11 | +18.02% | 0.0898 | -0.13% | [-0.97%, +39.37%] | 0.2073 | low power |
| live_relevance | X vs SX | 11 | +8.86% | 0.3662 | -5.81% | [-7.11%, +24.97%] | 0.5852 | low power |
| multi_turn_base | S vs U | 200 | +22.51% | <0.0001 | +20.34% | [+19.91%, +25.04%] | 0.0004 |  |
| multi_turn_base | X vs U | 200 | +2.95% | 0.0388 | +0.32% | [-0.12%, +6.04%] | 0.1035 |  |
| multi_turn_base | SX vs U | 200 | +18.50% | <0.0001 | +16.43% | [+16.04%, +20.93%] | 0.0004 |  |
| multi_turn_base | S vs X | 200 | +20.16% | <0.0001 | +17.80% | [+17.38%, +22.83%] | 0.0004 |  |
| multi_turn_base | S vs SX | 200 | +4.92% | 0.0029 | +2.08% | [+1.56%, +8.10%] | 0.0105 |  |
| multi_turn_base | X vs SX | 200 | -19.08% | 1.0000 | -22.51% | [-23.23%, -15.13%] | 1.0000 |  |
| multi_turn_miss_func | S vs U | 200 | +19.29% | <0.0001 | +14.30% | [+13.43%, +25.07%] | 0.0004 |  |
| multi_turn_miss_func | X vs U | 200 | -1.05% | 0.5143 | -14.07% | [-17.04%, +9.94%] | 0.7436 |  |
| multi_turn_miss_func | SX vs U | 200 | +14.40% | 0.0012 | +6.19% | [+4.25%, +22.71%] | 0.0050 |  |
| multi_turn_miss_func | S vs X | 200 | +20.13% | <0.0001 | +9.03% | [+7.36%, +34.04%] | 0.0004 |  |
| multi_turn_miss_func | S vs SX | 200 | +5.71% | 0.1767 | -3.54% | [-5.41%, +16.08%] | 0.3164 |  |
| multi_turn_miss_func | X vs SX | 200 | -18.06% | 0.9915 | -32.92% | [-35.90%, -0.47%] | 1.0000 |  |
| multi_turn_miss_param | S vs U | 200 | +18.92% | <0.0001 | +16.11% | [+15.57%, +22.32%] | 0.0004 |  |
| multi_turn_miss_param | X vs U | 200 | -1.59% | 0.7548 | -5.16% | [-5.79%, +2.58%] | 0.9149 |  |
| multi_turn_miss_param | SX vs U | 200 | +16.85% | <0.0001 | +13.20% | [+12.49%, +20.95%] | 0.0004 |  |
| multi_turn_miss_param | S vs X | 200 | +20.18% | <0.0001 | +16.78% | [+16.02%, +23.98%] | 0.0004 |  |
| multi_turn_miss_param | S vs SX | 200 | +2.49% | 0.1243 | -0.95% | [-1.58%, +6.52%] | 0.2510 |  |
| multi_turn_miss_param | X vs SX | 200 | -22.17% | 1.0000 | -28.40% | [-29.66%, -14.56%] | 1.0000 |  |
| multi_turn_long_context | S vs U | 200 | +13.31% | 0.0003 | +7.01% | [+5.89%, +20.38%] | 0.0013 |  |
| multi_turn_long_context | X vs U | 200 | -4.09% | 0.8085 | -11.51% | [-12.91%, +4.37%] | 0.9240 |  |
| multi_turn_long_context | SX vs U | 200 | +1.94% | 0.3723 | -7.73% | [-9.91%, +12.14%] | 0.5852 |  |
| multi_turn_long_context | S vs X | 200 | +16.72% | <0.0001 | +10.50% | [+9.31%, +23.67%] | 0.0004 |  |
| multi_turn_long_context | S vs SX | 200 | +11.60% | 0.0503 | +0.08% | [-2.26%, +22.76%] | 0.1312 |  |
| multi_turn_long_context | X vs SX | 200 | -6.14% | 0.8072 | -18.27% | [-20.54%, +7.24%] | 0.9240 |  |
| memory_kv | S vs U | 155 | +12.66% | 0.0118 | +3.50% | [+1.69%, +22.30%] | 0.0354 |  |
| memory_kv | X vs U | 155 | -2.69% | 0.6504 | -15.55% | [-18.43%, +10.25%] | 0.8972 |  |
| memory_kv | SX vs U | 155 | +6.36% | 0.1059 | -1.96% | [-3.75%, +15.34%] | 0.2269 |  |
| memory_kv | S vs X | 155 | +14.95% | 0.0075 | +5.79% | [+3.95%, +24.68%] | 0.0237 |  |
| memory_kv | S vs SX | 155 | +6.72% | 0.1255 | -3.16% | [-4.90%, +16.99%] | 0.2510 |  |
| memory_kv | X vs SX | 155 | -9.67% | 0.9454 | -20.24% | [-22.27%, +1.59%] | 1.0000 |  |
| memory_vector | S vs U | 155 | +40.15% | 0.0552 | +1.85% | [-2.31%, +66.37%] | 0.1380 |  |
| memory_vector | X vs U | 155 | +30.35% | 0.2732 | -15.13% | [-20.59%, +61.01%] | 0.4553 |  |
| memory_vector | SX vs U | 155 | +22.49% | 0.3844 | -25.88% | [-31.76%, +55.43%] | 0.5913 |  |
| memory_vector | S vs X | 155 | +14.08% | 0.0976 | -3.45% | [-7.11%, +31.25%] | 0.2210 |  |
| memory_vector | S vs SX | 155 | +22.79% | 0.0385 | +3.07% | [-1.32%, +40.45%] | 0.1035 |  |
| memory_vector | X vs SX | 155 | +10.14% | 0.1463 | -5.27% | [-8.30%, +24.87%] | 0.2831 |  |
| memory_rec_sum | S vs U | 155 | +4.40% | 0.3338 | -12.32% | [-16.01%, +20.35%] | 0.5445 |  |
| memory_rec_sum | X vs U | 155 | +9.58% | 0.1711 | -7.37% | [-11.28%, +25.87%] | 0.3111 |  |
| memory_rec_sum | SX vs U | 155 | +13.32% | 0.0873 | -1.95% | [-4.98%, +27.72%] | 0.2054 |  |
| memory_rec_sum | S vs X | 155 | -5.73% | 0.7180 | -24.40% | [-28.16%, +12.99%] | 0.9149 |  |
| memory_rec_sum | S vs SX | 155 | -10.29% | 0.8630 | -26.67% | [-29.73%, +6.61%] | 0.9770 |  |
| memory_rec_sum | X vs SX | 155 | -4.31% | 0.6736 | -21.11% | [-24.78%, +12.90%] | 0.9109 |  |
| POOLED_ALL_SCORING | S vs U | 3127 | +17.19% | <0.0001 | +14.47% | [+13.96%, +20.48%] | 0.0004 |  |
| POOLED_ALL_SCORING | X vs U | 3127 | -0.86% | 0.6267 | -5.25% | [-6.11%, +3.62%] | 0.8745 |  |
| POOLED_ALL_SCORING | SX vs U | 3127 | +10.48% | <0.0001 | +6.25% | [+5.40%, +15.11%] | 0.0004 |  |
| POOLED_ALL_SCORING | S vs X | 3127 | +17.90% | <0.0001 | +14.42% | [+13.85%, +22.38%] | 0.0004 |  |
| POOLED_ALL_SCORING | S vs SX | 3127 | +7.49% | 0.0083 | +2.46% | [+1.45%, +13.10%] | 0.0255 |  |
| POOLED_ALL_SCORING | X vs SX | 3127 | -12.68% | 1.0000 | -18.83% | [-20.02%, -5.73%] | 1.0000 |  |
| GROUP_single_turn | S vs U | 1862 | +2.62% | <0.0001 | +2.14% | [+2.05%, +3.15%] | 0.0004 |  |
| GROUP_single_turn | X vs U | 1862 | -0.21% | 0.7837 | -0.64% | [-0.74%, +0.28%] | 0.9240 |  |
| GROUP_single_turn | SX vs U | 1862 | +2.32% | <0.0001 | +1.84% | [+1.74%, +2.87%] | 0.0004 |  |
| GROUP_single_turn | S vs X | 1862 | +2.82% | <0.0001 | +2.36% | [+2.27%, +3.35%] | 0.0004 |  |
| GROUP_single_turn | S vs SX | 1862 | +0.30% | 0.1696 | -0.21% | [-0.31%, +0.91%] | 0.3111 |  |
| GROUP_single_turn | X vs SX | 1862 | -2.59% | 1.0000 | -3.05% | [-3.13%, -2.04%] | 1.0000 |  |
| GROUP_multi_turn | S vs U | 800 | +17.30% | <0.0001 | +14.48% | [+13.97%, +20.64%] | 0.0004 |  |
| GROUP_multi_turn | X vs U | 800 | -1.76% | 0.7436 | -6.14% | [-7.02%, +2.96%] | 0.9149 |  |
| GROUP_multi_turn | SX vs U | 800 | +10.48% | <0.0001 | +6.02% | [+5.21%, +15.21%] | 0.0004 |  |
| GROUP_multi_turn | S vs X | 800 | +18.73% | <0.0001 | +14.91% | [+14.29%, +23.54%] | 0.0004 |  |
| GROUP_multi_turn | S vs SX | 800 | +7.62% | 0.0135 | +2.18% | [+1.12%, +13.51%] | 0.0395 |  |
| GROUP_multi_turn | X vs SX | 800 | -13.67% | 1.0000 | -20.36% | [-21.67%, -5.91%] | 1.0000 |  |
| GROUP_memory | S vs U | 465 | +22.44% | 0.0052 | +5.72% | [+3.84%, +41.45%] | 0.0178 |  |
| GROUP_memory | X vs U | 465 | +13.71% | 0.2181 | -5.49% | [-7.70%, +35.22%] | 0.3738 |  |
| GROUP_memory | SX vs U | 465 | +14.57% | 0.1633 | -3.45% | [-6.01%, +34.69%] | 0.3099 |  |
| GROUP_memory | S vs X | 465 | +10.11% | 0.0227 | +2.10% | [+0.55%, +18.84%] | 0.0633 |  |
| GROUP_memory | S vs SX | 465 | +9.20% | 0.0584 | -0.13% | [-1.69%, +19.15%] | 0.1430 |  |
| GROUP_memory | X vs SX | 465 | -1.01% | 0.5793 | -9.28% | [-10.77%, +8.12%] | 0.8179 |  |
| SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | S vs U | 154 | +11.44% | 0.0178 | +2.47% | [+0.90%, +20.65%] | 0.0509 |  |
| SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | X vs U | 154 | -3.82% | 0.7004 | -17.12% | [-19.68%, +9.68%] | 0.9136 |  |
| SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | SX vs U | 154 | +6.06% | 0.1234 | -2.55% | [-4.39%, +15.21%] | 0.2510 |  |
| SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | S vs X | 154 | +14.69% | 0.0075 | +5.27% | [+3.39%, +24.70%] | 0.0237 |  |
| SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | S vs SX | 154 | +5.72% | 0.1653 | -4.10% | [-6.25%, +16.12%] | 0.3099 |  |
| SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | X vs SX | 154 | -10.52% | 0.9561 | -21.10% | [-23.28%, +1.06%] | 1.0000 |  |
| SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | S vs U | 154 | +13.20% | 0.1055 | -3.67% | [-7.36%, +29.89%] | 0.2269 |  |
| SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | X vs U | 154 | -0.95% | 0.5391 | -21.82% | [-26.40%, +18.57%] | 0.7702 |  |
| SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | SX vs U | 154 | -10.25% | 0.7703 | -35.15% | [-40.52%, +14.44%] | 0.9240 |  |
| SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | S vs X | 154 | +14.02% | 0.0997 | -3.69% | [-6.99%, +31.15%] | 0.2215 |  |
| SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | S vs SX | 154 | +21.27% | 0.0542 | +1.30% | [-2.91%, +39.13%] | 0.1380 |  |
| SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | X vs SX | 154 | +8.44% | 0.1910 | -7.19% | [-10.15%, +23.88%] | 0.3370 |  |

### 6.5 Tokens: Thinking-off (total tokens, both arms finished; pair-specific same-N)

| scope | pair (A vs B) | n (both finished) | point savings A vs B | perm. p (one-sided, saving>0) | p=0.05 savings (one-sided 95% lower bound) | bootstrap 95% CI (two-sided) | BH q (sensitivity) | note |
|---|---|---|---|---|---|---|---|---|
| multiple | S vs U | 200 | +4.02% | <0.0001 | +3.81% | [+3.77%, +4.28%] | 0.0003 |  |
| multiple | X vs U | 200 | -0.06% | 0.8295 | -0.16% | [-0.18%, +0.05%] | 1.0000 |  |
| multiple | SX vs U | 200 | +3.89% | <0.0001 | +3.68% | [+3.65%, +4.14%] | 0.0003 |  |
| multiple | S vs X | 200 | +4.08% | <0.0001 | +3.84% | [+3.80%, +4.36%] | 0.0003 |  |
| multiple | S vs SX | 200 | +0.14% | 0.0279 | +0.03% | [+0.01%, +0.29%] | 0.0606 |  |
| multiple | X vs SX | 200 | -4.11% | 1.0000 | -4.34% | [-4.39%, -3.83%] | 1.0000 |  |
| parallel_multiple | S vs U | 200 | +2.92% | <0.0001 | +2.75% | [+2.71%, +3.13%] | 0.0003 |  |
| parallel_multiple | X vs U | 200 | -0.03% | 0.6020 | -0.17% | [-0.19%, +0.17%] | 0.9285 |  |
| parallel_multiple | SX vs U | 200 | +2.98% | <0.0001 | +2.75% | [+2.71%, +3.28%] | 0.0003 |  |
| parallel_multiple | S vs X | 200 | +2.95% | <0.0001 | +2.70% | [+2.64%, +3.24%] | 0.0003 |  |
| parallel_multiple | S vs SX | 200 | -0.07% | 0.7311 | -0.25% | [-0.29%, +0.12%] | 1.0000 |  |
| parallel_multiple | X vs SX | 200 | -3.10% | 1.0000 | -3.40% | [-3.47%, -2.76%] | 1.0000 |  |
| live_multiple | S vs U | 1053 | +2.98% | <0.0001 | +2.89% | [+2.87%, +3.09%] | 0.0003 |  |
| live_multiple | X vs U | 1053 | -0.01% | 0.6042 | -0.05% | [-0.06%, +0.05%] | 0.9285 |  |
| live_multiple | SX vs U | 1053 | +2.95% | <0.0001 | +2.86% | [+2.84%, +3.07%] | 0.0003 |  |
| live_multiple | S vs X | 1053 | +2.99% | <0.0001 | +2.90% | [+2.88%, +3.10%] | 0.0003 |  |
| live_multiple | S vs SX | 1053 | +0.03% | 0.1952 | -0.03% | [-0.04%, +0.10%] | 0.3783 |  |
| live_multiple | X vs SX | 1053 | -3.05% | 1.0000 | -3.14% | [-3.16%, -2.94%] | 1.0000 |  |
| live_parallel | S vs U | 2 | +1.77% | 0.2500 | +1.64% | [+1.64%, +1.90%] | 0.4500 | low power |
| live_parallel | X vs U | 2 | +0.00% | 1.0000 | +0.00% | [+0.00%, +0.00%] | 1.0000 | low power |
| live_parallel | SX vs U | 2 | +1.93% | 0.2500 | +1.90% | [+1.90%, +1.97%] | 0.4500 | low power |
| live_parallel | S vs X | 2 | +1.77% | 0.2500 | +1.64% | [+1.64%, +1.90%] | 0.4500 | low power |
| live_parallel | S vs SX | 2 | -0.16% | 1.0000 | -0.33% | [-0.33%, +0.00%] | 1.0000 | low power |
| live_parallel | X vs SX | 2 | -1.97% | 1.0000 | -2.01% | [-2.01%, -1.94%] | 1.0000 | low power |
| live_parallel_multiple | S vs U | 24 | +3.04% | <0.0001 | +2.64% | [+2.56%, +3.47%] | 0.0003 |  |
| live_parallel_multiple | X vs U | 24 | -0.04% | 0.6953 | -0.18% | [-0.20%, +0.10%] | 1.0000 |  |
| live_parallel_multiple | SX vs U | 24 | +3.20% | <0.0001 | +2.87% | [+2.81%, +3.60%] | 0.0003 |  |
| live_parallel_multiple | S vs X | 24 | +3.08% | <0.0001 | +2.72% | [+2.66%, +3.50%] | 0.0003 |  |
| live_parallel_multiple | S vs SX | 24 | -0.17% | 0.5136 | -0.68% | [-0.76%, +0.19%] | 0.8204 |  |
| live_parallel_multiple | X vs SX | 24 | -3.35% | 1.0000 | -3.78% | [-3.87%, -2.86%] | 1.0000 |  |
| live_irrelevance | S vs U | 372 | +3.47% | <0.0001 | +3.16% | [+3.10%, +3.85%] | 0.0003 |  |
| live_irrelevance | X vs U | 372 | +0.43% | 0.0305 | +0.06% | [+0.01%, +1.01%] | 0.0651 |  |
| live_irrelevance | SX vs U | 372 | +3.41% | <0.0001 | +3.12% | [+3.06%, +3.75%] | 0.0003 |  |
| live_irrelevance | S vs X | 372 | +3.05% | <0.0001 | +2.49% | [+2.38%, +3.56%] | 0.0003 |  |
| live_irrelevance | S vs SX | 372 | +0.06% | 0.3593 | -0.20% | [-0.25%, +0.38%] | 0.6117 |  |
| live_irrelevance | X vs SX | 372 | -3.08% | 1.0000 | -3.54% | [-3.60%, -2.37%] | 1.0000 |  |
| live_relevance | S vs U | 11 | +3.03% | 0.0005 | +2.32% | [+2.21%, +4.08%] | 0.0012 | low power |
| live_relevance | X vs U | 11 | -0.32% | 0.6875 | -1.40% | [-1.60%, +1.07%] | 1.0000 | low power |
| live_relevance | SX vs U | 11 | +2.64% | 0.0005 | +2.22% | [+2.15%, +3.16%] | 0.0012 | low power |
| live_relevance | S vs X | 11 | +3.34% | 0.0005 | +2.28% | [+2.09%, +4.71%] | 0.0012 | low power |
| live_relevance | S vs SX | 11 | +0.40% | 0.2422 | -0.30% | [-0.42%, +1.46%] | 0.4500 | low power |
| live_relevance | X vs SX | 11 | -3.04% | 1.0000 | -4.04% | [-4.19%, -1.75%] | 1.0000 | low power |
| multi_turn_base | S vs U | 200 | +23.23% | <0.0001 | +21.91% | [+21.64%, +24.75%] | 0.0003 |  |
| multi_turn_base | X vs U | 200 | +0.23% | 0.4275 | -1.65% | [-2.03%, +2.52%] | 0.7181 |  |
| multi_turn_base | SX vs U | 200 | +23.34% | <0.0001 | +22.03% | [+21.78%, +24.89%] | 0.0003 |  |
| multi_turn_base | S vs X | 200 | +23.05% | <0.0001 | +21.37% | [+21.01%, +24.89%] | 0.0003 |  |
| multi_turn_base | S vs SX | 200 | -0.15% | 0.5631 | -1.86% | [-2.18%, +1.72%] | 0.8870 |  |
| multi_turn_base | X vs SX | 200 | -30.15% | 1.0000 | -32.82% | [-33.34%, -26.74%] | 1.0000 |  |
| multi_turn_miss_func | S vs U | 200 | +21.78% | <0.0001 | +19.27% | [+18.76%, +24.85%] | 0.0003 |  |
| multi_turn_miss_func | X vs U | 200 | +2.78% | 0.1042 | -0.85% | [-1.59%, +6.85%] | 0.2084 |  |
| multi_turn_miss_func | SX vs U | 199 | +24.83% | <0.0001 | +22.36% | [+21.87%, +27.81%] | 0.0003 |  |
| multi_turn_miss_func | S vs X | 200 | +19.54% | <0.0001 | +16.83% | [+16.37%, +22.82%] | 0.0003 |  |
| multi_turn_miss_func | S vs SX | 199 | -4.00% | 0.9931 | -6.68% | [-7.23%, -0.77%] | 1.0000 |  |
| multi_turn_miss_func | X vs SX | 199 | -29.23% | 1.0000 | -33.56% | [-34.38%, -24.44%] | 1.0000 |  |
| multi_turn_miss_param | S vs U | 200 | +21.82% | <0.0001 | +20.24% | [+19.88%, +23.65%] | 0.0003 |  |
| multi_turn_miss_param | X vs U | 200 | +0.52% | 0.3452 | -1.57% | [-2.02%, +2.81%] | 0.6040 |  |
| multi_turn_miss_param | SX vs U | 200 | +21.71% | <0.0001 | +19.51% | [+19.06%, +24.18%] | 0.0003 |  |
| multi_turn_miss_param | S vs X | 200 | +21.42% | <0.0001 | +19.49% | [+19.08%, +23.71%] | 0.0003 |  |
| multi_turn_miss_param | S vs SX | 200 | +0.15% | 0.4621 | -2.12% | [-2.60%, +2.79%] | 0.7660 |  |
| multi_turn_miss_param | X vs SX | 200 | -27.07% | 1.0000 | -30.68% | [-31.36%, -22.76%] | 1.0000 |  |
| multi_turn_long_context | S vs U | 200 | +9.43% | <0.0001 | +5.74% | [+4.99%, +13.58%] | 0.0003 |  |
| multi_turn_long_context | X vs U | 200 | -4.45% | 0.9646 | -8.26% | [-9.01%, -0.13%] | 1.0000 |  |
| multi_turn_long_context | SX vs U | 200 | +7.71% | 0.0022 | +2.47% | [+1.50%, +13.48%] | 0.0050 |  |
| multi_turn_long_context | S vs X | 200 | +13.29% | <0.0001 | +9.55% | [+8.70%, +17.30%] | 0.0003 |  |
| multi_turn_long_context | S vs SX | 200 | +1.86% | 0.2360 | -1.32% | [-1.76%, +5.62%] | 0.4500 |  |
| multi_turn_long_context | X vs SX | 200 | -13.18% | 1.0000 | -18.27% | [-19.25%, -7.68%] | 1.0000 |  |
| memory_kv | S vs U | 155 | +16.30% | 0.0023 | +6.67% | [+4.82%, +26.09%] | 0.0052 |  |
| memory_kv | X vs U | 155 | -42.47% | 1.0000 | -58.54% | [-61.75%, -26.14%] | 1.0000 |  |
| memory_kv | SX vs U | 155 | -7.56% | 0.9252 | -17.29% | [-19.47%, +2.61%] | 1.0000 |  |
| memory_kv | S vs X | 155 | +41.25% | <0.0001 | +33.63% | [+32.24%, +49.63%] | 0.0003 |  |
| memory_kv | S vs SX | 155 | +22.18% | <0.0001 | +14.37% | [+12.78%, +30.81%] | 0.0003 |  |
| memory_kv | X vs SX | 155 | -32.46% | 1.0000 | -45.44% | [-47.86%, -18.30%] | 1.0000 |  |
| memory_vector | S vs U | 155 | +16.94% | <0.0001 | +10.70% | [+9.45%, +23.63%] | 0.0003 |  |
| memory_vector | X vs U | 155 | -11.78% | 0.9815 | -22.02% | [-24.16%, -1.00%] | 1.0000 |  |
| memory_vector | SX vs U | 155 | +19.75% | <0.0001 | +13.66% | [+12.37%, +26.33%] | 0.0003 |  |
| memory_vector | S vs X | 155 | +25.70% | <0.0001 | +19.18% | [+17.88%, +32.73%] | 0.0003 |  |
| memory_vector | S vs SX | 155 | -3.49% | 0.7636 | -11.89% | [-13.42%, +6.38%] | 1.0000 |  |
| memory_vector | X vs SX | 155 | -39.28% | 1.0000 | -52.91% | [-55.71%, -24.88%] | 1.0000 |  |
| memory_rec_sum | S vs U | 125 | -6.87% | 0.9671 | -13.33% | [-14.30%, +0.78%] | 1.0000 |  |
| memory_rec_sum | X vs U | 125 | +6.14% | 0.0848 | -1.16% | [-2.83%, +13.58%] | 0.1751 |  |
| memory_rec_sum | SX vs U | 125 | -32.48% | 1.0000 | -42.63% | [-44.81%, -21.00%] | 1.0000 |  |
| memory_rec_sum | S vs X | 155 | -27.07% | 0.9792 | -64.12% | [-72.12%, -1.54%] | 1.0000 |  |
| memory_rec_sum | S vs SX | 155 | +3.95% | 0.4844 | -22.11% | [-28.34%, +22.98%] | 0.7926 |  |
| memory_rec_sum | X vs SX | 155 | +24.41% | <0.0001 | +17.22% | [+15.82%, +31.93%] | 0.0003 |  |
| POOLED_ALL_SCORING | S vs U | 3097 | +16.50% | <0.0001 | +14.87% | [+14.54%, +18.29%] | 0.0003 |  |
| POOLED_ALL_SCORING | X vs U | 3097 | -1.55% | 0.9268 | -3.31% | [-3.67%, +0.45%] | 1.0000 |  |
| POOLED_ALL_SCORING | SX vs U | 3096 | +15.94% | <0.0001 | +13.58% | [+13.06%, +18.38%] | 0.0003 |  |
| POOLED_ALL_SCORING | S vs X | 3127 | +17.54% | <0.0001 | +16.00% | [+15.65%, +19.27%] | 0.0003 |  |
| POOLED_ALL_SCORING | S vs SX | 3126 | +0.43% | 0.3510 | -1.10% | [-1.37%, +2.34%] | 0.6058 |  |
| POOLED_ALL_SCORING | X vs SX | 3126 | -20.74% | 1.0000 | -23.19% | [-23.65%, -17.75%] | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs U | 3096 | +16.50% | <0.0001 | +14.92% | [+14.58%, +18.31%] | 0.0003 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | X vs U | 3096 | -1.53% | 0.9235 | -3.30% | [-3.63%, +0.42%] | 1.0000 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | SX vs U | 3096 | +15.94% | <0.0001 | +13.54% | [+13.08%, +18.39%] | 0.0003 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs X | 3096 | +17.77% | <0.0001 | +16.19% | [+15.88%, +19.49%] | 0.0003 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | S vs SX | 3096 | +0.67% | 0.2667 | -0.77% | [-0.98%, +2.56%] | 0.4733 |  |
| POOLED_FOUR_ARM_COMPLETE_CASE | X vs SX | 3096 | -20.79% | 1.0000 | -23.26% | [-23.76%, -17.77%] | 1.0000 |  |
| GROUP_single_turn | S vs U | 1862 | +3.15% | <0.0001 | +3.06% | [+3.04%, +3.26%] | 0.0003 |  |
| GROUP_single_turn | X vs U | 1862 | +0.08% | 0.0986 | -0.01% | [-0.02%, +0.22%] | 0.2004 |  |
| GROUP_single_turn | SX vs U | 1862 | +3.12% | <0.0001 | +3.03% | [+3.01%, +3.22%] | 0.0003 |  |
| GROUP_single_turn | S vs X | 1862 | +3.07% | <0.0001 | +2.94% | [+2.91%, +3.21%] | 0.0003 |  |
| GROUP_single_turn | S vs SX | 1862 | +0.04% | 0.1919 | -0.03% | [-0.04%, +0.12%] | 0.3778 |  |
| GROUP_single_turn | X vs SX | 1862 | -3.13% | 1.0000 | -3.26% | [-3.28%, -2.96%] | 1.0000 |  |
| GROUP_multi_turn | S vs U | 800 | +17.29% | <0.0001 | +15.57% | [+15.20%, +19.24%] | 0.0003 |  |
| GROUP_multi_turn | X vs U | 800 | -0.92% | 0.7772 | -2.84% | [-3.26%, +1.20%] | 1.0000 |  |
| GROUP_multi_turn | SX vs U | 799 | +17.32% | <0.0001 | +14.80% | [+14.27%, +19.96%] | 0.0003 |  |
| GROUP_multi_turn | S vs X | 800 | +18.05% | <0.0001 | +16.43% | [+16.10%, +19.90%] | 0.0003 |  |
| GROUP_multi_turn | S vs SX | 799 | -0.03% | 0.5143 | -1.61% | [-1.88%, +2.08%] | 0.8204 |  |
| GROUP_multi_turn | X vs SX | 799 | -22.05% | 1.0000 | -24.85% | [-25.34%, -18.74%] | 1.0000 |  |
| GROUP_memory | S vs U | 435 | +9.85% | 0.0008 | +5.07% | [+4.07%, +15.19%] | 0.0019 |  |
| GROUP_memory | X vs U | 435 | -19.32% | 1.0000 | -26.51% | [-28.11%, -11.33%] | 1.0000 |  |
| GROUP_memory | SX vs U | 435 | -6.49% | 0.9791 | -11.96% | [-12.98%, -0.44%] | 1.0000 |  |
| GROUP_memory | S vs X | 465 | +18.94% | <0.0001 | +8.52% | [+6.04%, +28.21%] | 0.0003 |  |
| GROUP_memory | S vs SX | 465 | +9.54% | 0.0359 | -1.22% | [-4.10%, +18.71%] | 0.0754 |  |
| GROUP_memory | X vs SX | 465 | -11.60% | 0.9986 | -18.42% | [-19.83%, -3.81%] | 1.0000 |  |
| SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | S vs U | 154 | +15.89% | <0.0001 | +9.91% | [+8.84%, +22.55%] | 0.0003 |  |
| SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | X vs U | 154 | -12.51% | 0.9841 | -22.97% | [-25.17%, -1.57%] | 1.0000 |  |
| SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | SX vs U | 154 | +18.75% | <0.0001 | +12.54% | [+11.23%, +25.39%] | 0.0003 |  |
| SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | S vs X | 154 | +25.24% | <0.0001 | +18.60% | [+17.33%, +32.68%] | 0.0003 |  |
| SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | S vs SX | 154 | -3.52% | 0.7493 | -12.00% | [-13.47%, +6.02%] | 1.0000 |  |
| SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | X vs SX | 154 | -38.47% | 1.0000 | -52.23% | [-55.34%, -23.81%] | 1.0000 |  |
| SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | S vs U | 154 | +15.16% | 0.0056 | +5.63% | [+3.69%, +25.09%] | 0.0124 |  |
| SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | X vs U | 154 | -44.11% | 1.0000 | -60.17% | [-63.57%, -27.52%] | 1.0000 |  |
| SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | SX vs U | 154 | -9.12% | 0.9602 | -18.83% | [-20.84%, +1.00%] | 1.0000 |  |
| SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | S vs X | 154 | +41.13% | <0.0001 | +33.30% | [+31.86%, +49.61%] | 0.0003 |  |
| SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | S vs SX | 154 | +22.25% | <0.0001 | +14.49% | [+13.01%, +30.99%] | 0.0003 |  |
| SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | X vs SX | 154 | -32.06% | 1.0000 | -45.14% | [-47.47%, -17.68%] | 1.0000 |  |

### 6.6 Special test 1: S vs U total-token savings vs 15% (both modes)

| mode | scope | n | S vs U total-token saving | p=0.05 savings bound | two-sided p (saving = 15%) | one-sided p (saving > 15%) |
|---|---|---|---|---|---|---|
| Thinking-on | multiple | 200 | +3.86% | +3.24% | 0.0002 | 1.0000 |
| Thinking-on | parallel_multiple | 200 | +2.30% | +0.84% | 0.0002 | 1.0000 |
| Thinking-on | live_multiple | 1053 | +2.80% | +2.24% | 0.0002 | 1.0000 |
| Thinking-on | live_parallel | 2 | +0.08% | -0.94% | 0.0002 | 1.0000 |
| Thinking-on | live_parallel_multiple | 24 | +2.57% | +1.68% | 0.0002 | 1.0000 |
| Thinking-on | live_irrelevance | 372 | +1.95% | +0.56% | 0.0002 | 1.0000 |
| Thinking-on | live_relevance | 11 | +1.46% | -4.16% | 0.0002 | 1.0000 |
| Thinking-on | multi_turn_base | 200 | +22.51% | +20.34% | 0.0002 | <0.0001 |
| Thinking-on | multi_turn_miss_func | 200 | +19.29% | +14.30% | 0.1634 | 0.0817 |
| Thinking-on | multi_turn_miss_param | 200 | +18.92% | +16.11% | 0.0256 | 0.0128 |
| Thinking-on | multi_turn_long_context | 200 | +13.31% | +7.01% | 0.6261 | 0.6870 |
| Thinking-on | memory_kv | 155 | +12.66% | +3.50% | 0.6501 | 0.6750 |
| Thinking-on | memory_vector | 155 | +40.15% | +1.85% | 0.4250 | 0.2125 |
| Thinking-on | memory_rec_sum | 155 | +4.40% | -12.32% | 0.2132 | 0.8935 |
| Thinking-on | POOLED_ALL_SCORING | 3127 | +17.19% | +14.47% | 0.1906 | 0.0953 |
| Thinking-on | GROUP_single_turn | 1862 | +2.62% | +2.14% | 0.0002 | 1.0000 |
| Thinking-on | GROUP_multi_turn | 800 | +17.30% | +14.48% | 0.1746 | 0.0873 |
| Thinking-on | GROUP_memory | 465 | +22.44% | +5.72% | 0.6491 | 0.3246 |
| Thinking-on | SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | 154 | +11.44% | +2.47% | 0.4740 | 0.7631 |
| Thinking-on | SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | 154 | +13.20% | -3.67% | 0.8379 | 0.5811 |
| Thinking-off | multiple | 200 | +4.02% | +3.81% | 0.0002 | 1.0000 |
| Thinking-off | parallel_multiple | 200 | +2.92% | +2.75% | 0.0002 | 1.0000 |
| Thinking-off | live_multiple | 1053 | +2.98% | +2.89% | 0.0002 | 1.0000 |
| Thinking-off | live_parallel | 2 | +1.77% | +1.64% | 0.0002 | 1.0000 |
| Thinking-off | live_parallel_multiple | 24 | +3.04% | +2.64% | 0.0002 | 1.0000 |
| Thinking-off | live_irrelevance | 372 | +3.47% | +3.16% | 0.0002 | 1.0000 |
| Thinking-off | live_relevance | 11 | +3.03% | +2.32% | 0.0002 | 1.0000 |
| Thinking-off | multi_turn_base | 200 | +23.23% | +21.91% | 0.0002 | <0.0001 |
| Thinking-off | multi_turn_miss_func | 200 | +21.78% | +19.27% | 0.0002 | <0.0001 |
| Thinking-off | multi_turn_miss_param | 200 | +21.82% | +20.24% | 0.0002 | <0.0001 |
| Thinking-off | multi_turn_long_context | 200 | +9.43% | +5.74% | 0.0090 | 0.9956 |
| Thinking-off | memory_kv | 155 | +16.30% | +6.67% | 0.8025 | 0.4013 |
| Thinking-off | memory_vector | 155 | +16.94% | +10.70% | 0.6147 | 0.3074 |
| Thinking-off | memory_rec_sum | 125 | -6.87% | -13.33% | 0.0002 | 1.0000 |
| Thinking-off | POOLED_ALL_SCORING | 3097 | +16.50% | +14.87% | 0.1270 | 0.0635 |
| Thinking-off | POOLED_FOUR_ARM_COMPLETE_CASE | 3096 | +16.50% | +14.92% | 0.1178 | 0.0589 |
| Thinking-off | GROUP_single_turn | 1862 | +3.15% | +3.06% | 0.0002 | 1.0000 |
| Thinking-off | GROUP_multi_turn | 800 | +17.29% | +15.57% | 0.0314 | 0.0157 |
| Thinking-off | GROUP_memory | 435 | +9.85% | +5.07% | 0.0598 | 0.9702 |
| Thinking-off | SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | 154 | +15.89% | +9.91% | 0.8089 | 0.4045 |
| Thinking-off | SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | 154 | +15.16% | +5.63% | 0.9651 | 0.4826 |

### 6.7 Special test 1 (secondary): S vs U input (prompt) token savings (both modes)

| mode | scope | n | S vs U input-token saving | perm. p (one-sided, saving>0) | p=0.05 savings bound | two-sided p (=15%) | one-sided p (>15%) |
|---|---|---|---|---|---|---|---|
| Thinking-on | multiple | 200 | +4.29% | <0.0001 | +4.08% | 0.0002 | 1.0000 |
| Thinking-on | parallel_multiple | 200 | +3.73% | <0.0001 | +3.53% | 0.0002 | 1.0000 |
| Thinking-on | live_multiple | 1053 | +3.13% | <0.0001 | +3.06% | 0.0002 | 1.0000 |
| Thinking-on | live_parallel | 2 | +2.14% | 0.2500 | +2.10% | 0.0002 | 1.0000 |
| Thinking-on | live_parallel_multiple | 24 | +3.47% | <0.0001 | +3.18% | 0.0002 | 1.0000 |
| Thinking-on | live_irrelevance | 372 | +3.51% | <0.0001 | +3.36% | 0.0002 | 1.0000 |
| Thinking-on | live_relevance | 11 | +2.75% | 0.0005 | +2.38% | 0.0002 | 1.0000 |
| Thinking-on | multi_turn_base | 200 | +23.17% | <0.0001 | +21.03% | 0.0002 | <0.0001 |
| Thinking-on | multi_turn_miss_func | 200 | +20.06% | <0.0001 | +15.11% | 0.0922 | 0.0461 |
| Thinking-on | multi_turn_miss_param | 200 | +19.56% | <0.0001 | +16.67% | 0.0092 | 0.0046 |
| Thinking-on | multi_turn_long_context | 200 | +13.60% | 0.0002 | +7.19% | 0.6973 | 0.6514 |
| Thinking-on | memory_kv | 155 | +13.12% | 0.0096 | +4.34% | 0.7141 | 0.6430 |
| Thinking-on | memory_vector | 155 | +41.20% | 0.0490 | +1.47% | 0.4230 | 0.2115 |
| Thinking-on | memory_rec_sum | 155 | +4.19% | 0.3376 | -12.89% | 0.2202 | 0.8900 |
| Thinking-on | POOLED_ALL_SCORING | 3127 | +17.75% | <0.0001 | +14.96% | 0.1064 | 0.0532 |
| Thinking-on | GROUP_single_turn | 1862 | +3.33% | <0.0001 | +3.27% | 0.0002 | 1.0000 |
| Thinking-on | GROUP_multi_turn | 800 | +17.81% | <0.0001 | +14.91% | 0.1124 | 0.0562 |
| Thinking-on | GROUP_memory | 465 | +23.16% | 0.0046 | +6.10% | 0.6017 | 0.3009 |
| Thinking-on | SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | 154 | +11.89% | 0.0163 | +2.86% | 0.5489 | 0.7256 |
| Thinking-on | SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | 154 | +13.74% | 0.1044 | -3.53% | 0.8881 | 0.5560 |
| Thinking-off | multiple | 200 | +4.45% | <0.0001 | +4.23% | 0.0002 | 1.0000 |
| Thinking-off | parallel_multiple | 200 | +3.86% | <0.0001 | +3.66% | 0.0002 | 1.0000 |
| Thinking-off | live_multiple | 1053 | +3.20% | <0.0001 | +3.12% | 0.0002 | 1.0000 |
| Thinking-off | live_parallel | 2 | +2.23% | 0.2500 | +2.19% | 0.0002 | 1.0000 |
| Thinking-off | live_parallel_multiple | 24 | +3.54% | <0.0001 | +3.25% | 0.0002 | 1.0000 |
| Thinking-off | live_irrelevance | 372 | +3.58% | <0.0001 | +3.43% | 0.0002 | 1.0000 |
| Thinking-off | live_relevance | 11 | +2.80% | 0.0005 | +2.44% | 0.0002 | 1.0000 |
| Thinking-off | multi_turn_base | 200 | +23.72% | <0.0001 | +22.40% | 0.0002 | <0.0001 |
| Thinking-off | multi_turn_miss_func | 200 | +22.29% | <0.0001 | +19.75% | 0.0002 | <0.0001 |
| Thinking-off | multi_turn_miss_param | 200 | +22.25% | <0.0001 | +20.63% | 0.0002 | <0.0001 |
| Thinking-off | multi_turn_long_context | 200 | +9.52% | <0.0001 | +5.85% | 0.0094 | 0.9954 |
| Thinking-off | memory_kv | 155 | +16.62% | 0.0024 | +7.07% | 0.7735 | 0.3868 |
| Thinking-off | memory_vector | 155 | +17.46% | <0.0001 | +11.39% | 0.5057 | 0.2529 |
| Thinking-off | memory_rec_sum | 125 | -7.15% | 0.9686 | -13.57% | 0.0002 | 1.0000 |
| Thinking-off | POOLED_ALL_SCORING | 3097 | +16.84% | <0.0001 | +15.17% | 0.0700 | 0.0350 |
| Thinking-off | POOLED_FOUR_ARM_COMPLETE_CASE | 3096 | +16.85% | <0.0001 | +15.19% | 0.0692 | 0.0346 |
| Thinking-off | GROUP_single_turn | 1862 | +3.41% | <0.0001 | +3.35% | 0.0002 | 1.0000 |
| Thinking-off | GROUP_multi_turn | 800 | +17.60% | <0.0001 | +15.78% | 0.0222 | 0.0111 |
| Thinking-off | GROUP_memory | 435 | +10.00% | 0.0005 | +5.33% | 0.0668 | 0.9667 |
| Thinking-off | SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | 154 | +16.39% | <0.0001 | +10.40% | 0.6957 | 0.3479 |
| Thinking-off | SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | 154 | +15.48% | 0.0031 | +6.16% | 0.9025 | 0.4513 |

### 6.8 Special test 2: X cue present by set (both modes)

| scope | scoring ids | X cue present (thinking-on) | X cue present (thinking-off) | S changed tools (on, changed/known) | S changed tools (off, changed/known) |
|---|---|---|---|---|---|
| multiple | 200 | 4 (2.0%) | 4 (2.0%) | 200/200 | 200/200 |
| parallel_multiple | 200 | 3 (1.5%) | 3 (1.5%) | 200/200 | 200/200 |
| live_multiple | 1053 | 13 (1.2%) | 13 (1.2%) | 1053/1053 | 1053/1053 |
| live_parallel | 2 | 0 (0.0%) | 0 (0.0%) | 2/2 | 2/2 |
| live_parallel_multiple | 24 | 0 (0.0%) | 0 (0.0%) | 24/24 | 24/24 |
| live_irrelevance | 372 | 8 (2.2%) | 8 (2.2%) | 372/372 | 372/372 |
| live_relevance | 11 | 0 (0.0%) | 0 (0.0%) | 11/11 | 11/11 |
| multi_turn_base | 200 | 0 (0.0%) | 0 (0.0%) | 200/200 | 200/200 |
| multi_turn_miss_func | 200 | 0 (0.0%) | 0 (0.0%) | 200/200 | 200/200 |
| multi_turn_miss_param | 200 | 0 (0.0%) | 0 (0.0%) | 200/200 | 200/200 |
| multi_turn_long_context | 200 | 0 (0.0%) | 0 (0.0%) | 200/200 | 200/200 |
| memory_kv | 155 | 155 (100.0%) | 155 (100.0%) | 155/155 | 155/155 |
| memory_vector | 155 | 155 (100.0%) | 155 (100.0%) | 155/155 | 155/155 |
| memory_rec_sum | 155 | 0 (0.0%) | 0 (0.0%) | 155/155 | 125/125 |
| POOLED_ALL_SCORING | 3127 | 338 (10.8%) | 338 (10.8%) | 3127/3127 | 3097/3097 |

### 6.9 Special test 2: accuracy by X-cue stratum (both modes)

| mode | stratum | pairing rule | pair (A vs B) | n | A correct | B correct | Δ pp | discordant A✓B✗ / A✗B✓ | McNemar exact p (two-sided) |
|---|---|---|---|---|---|---|---|---|---|
| Thinking-on | X_cue_present | all_ids | S vs U | 338 | 259/338 | 264/338 | -1.48 | 30/35 | 0.6201 |
| Thinking-on | X_cue_present | all_ids | X vs U | 338 | 272/338 | 264/338 | +2.37 | 35/27 | 0.3742 |
| Thinking-on | X_cue_present | all_ids | SX vs U | 338 | 274/338 | 264/338 | +2.96 | 40/30 | 0.2820 |
| Thinking-on | X_cue_present | all_ids | S vs X | 338 | 259/338 | 272/338 | -3.85 | 29/42 | 0.1539 |
| Thinking-on | X_cue_present | all_ids | S vs SX | 338 | 259/338 | 274/338 | -4.44 | 28/43 | 0.0959 |
| Thinking-on | X_cue_present | all_ids | X vs SX | 338 | 272/338 | 274/338 | -0.59 | 29/31 | 0.8974 |
| Thinking-on | X_cue_present_memory_kv_plus_vector | all_ids | S vs U | 310 | 236/310 | 243/310 | -2.26 | 27/34 | 0.4426 |
| Thinking-on | X_cue_present_memory_kv_plus_vector | all_ids | X vs U | 310 | 253/310 | 243/310 | +3.23 | 34/24 | 0.2370 |
| Thinking-on | X_cue_present_memory_kv_plus_vector | all_ids | SX vs U | 310 | 252/310 | 243/310 | +2.90 | 37/28 | 0.3211 |
| Thinking-on | X_cue_present_memory_kv_plus_vector | all_ids | S vs X | 310 | 236/310 | 253/310 | -5.48 | 25/42 | 0.0498 |
| Thinking-on | X_cue_present_memory_kv_plus_vector | all_ids | S vs SX | 310 | 236/310 | 252/310 | -5.16 | 26/42 | 0.0681 |
| Thinking-on | X_cue_present_memory_kv_plus_vector | all_ids | X vs SX | 310 | 253/310 | 252/310 | +0.32 | 29/28 | 1.0000 |
| Thinking-on | X_cue_present_single_turn_only | all_ids | S vs U | 28 | 23/28 | 21/28 | +7.14 | 3/1 | 0.6250 |
| Thinking-on | X_cue_present_single_turn_only | all_ids | X vs U | 28 | 19/28 | 21/28 | -7.14 | 1/3 | 0.6250 |
| Thinking-on | X_cue_present_single_turn_only | all_ids | SX vs U | 28 | 22/28 | 21/28 | +3.57 | 3/2 | 1.0000 |
| Thinking-on | X_cue_present_single_turn_only | all_ids | S vs X | 28 | 23/28 | 19/28 | +14.29 | 4/0 | 0.1250 |
| Thinking-on | X_cue_present_single_turn_only | all_ids | S vs SX | 28 | 23/28 | 22/28 | +3.57 | 2/1 | 1.0000 |
| Thinking-on | X_cue_present_single_turn_only | all_ids | X vs SX | 28 | 19/28 | 22/28 | -10.71 | 0/3 | 0.2500 |
| Thinking-on | X_cue_absent | all_ids | S vs U | 2789 | 1981/2789 | 1996/2789 | -0.54 | 154/169 | 0.4360 |
| Thinking-on | X_cue_absent | all_ids | X vs U | 2789 | 1961/2789 | 1996/2789 | -1.25 | 148/183 | 0.0615 |
| Thinking-on | X_cue_absent | all_ids | SX vs U | 2789 | 1956/2789 | 1996/2789 | -1.43 | 155/195 | 0.0370 |
| Thinking-on | X_cue_absent | all_ids | S vs X | 2789 | 1981/2789 | 1961/2789 | +0.72 | 184/164 | 0.3084 |
| Thinking-on | X_cue_absent | all_ids | S vs SX | 2789 | 1981/2789 | 1956/2789 | +0.90 | 171/146 | 0.1776 |
| Thinking-on | X_cue_absent | all_ids | X vs SX | 2789 | 1961/2789 | 1956/2789 | +0.18 | 174/169 | 0.8290 |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | all_ids | S vs U | 2634 | 1858/2634 | 1872/2634 | -0.53 | 143/157 | 0.4530 |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | all_ids | X vs U | 2634 | 1855/2634 | 1872/2634 | -0.65 | 142/159 | 0.3564 |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | all_ids | SX vs U | 2634 | 1846/2634 | 1872/2634 | -0.99 | 144/170 | 0.1582 |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | all_ids | S vs X | 2634 | 1858/2634 | 1855/2634 | +0.11 | 157/154 | 0.9097 |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | all_ids | S vs SX | 2634 | 1858/2634 | 1846/2634 | +0.46 | 151/139 | 0.5184 |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | all_ids | X vs SX | 2634 | 1855/2634 | 1846/2634 | +0.34 | 158/149 | 0.6480 |
| Thinking-off | X_cue_present | all_ids | S vs U | 338 | 168/338 | 170/338 | -0.59 | 45/47 | 0.9170 |
| Thinking-off | X_cue_present | all_ids | X vs U | 338 | 182/338 | 170/338 | +3.55 | 56/44 | 0.2713 |
| Thinking-off | X_cue_present | all_ids | SX vs U | 338 | 185/338 | 170/338 | +4.44 | 51/36 | 0.1329 |
| Thinking-off | X_cue_present | all_ids | S vs X | 338 | 168/338 | 182/338 | -4.14 | 52/66 | 0.2313 |
| Thinking-off | X_cue_present | all_ids | S vs SX | 338 | 168/338 | 185/338 | -5.03 | 40/57 | 0.1038 |
| Thinking-off | X_cue_present | all_ids | X vs SX | 338 | 182/338 | 185/338 | -0.89 | 56/59 | 0.8522 |
| Thinking-off | X_cue_present | both_finished | S vs U | 338 | 168/338 | 170/338 | -0.59 | 45/47 | 0.9170 |
| Thinking-off | X_cue_present | both_finished | X vs U | 338 | 182/338 | 170/338 | +3.55 | 56/44 | 0.2713 |
| Thinking-off | X_cue_present | both_finished | SX vs U | 338 | 185/338 | 170/338 | +4.44 | 51/36 | 0.1329 |
| Thinking-off | X_cue_present | both_finished | S vs X | 338 | 168/338 | 182/338 | -4.14 | 52/66 | 0.2313 |
| Thinking-off | X_cue_present | both_finished | S vs SX | 338 | 168/338 | 185/338 | -5.03 | 40/57 | 0.1038 |
| Thinking-off | X_cue_present | both_finished | X vs SX | 338 | 182/338 | 185/338 | -0.89 | 56/59 | 0.8522 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | all_ids | S vs U | 310 | 144/310 | 147/310 | -0.97 | 44/47 | 0.8341 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | all_ids | X vs U | 310 | 159/310 | 147/310 | +3.87 | 55/43 | 0.2664 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | all_ids | SX vs U | 310 | 163/310 | 147/310 | +5.16 | 51/35 | 0.1052 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | all_ids | S vs X | 310 | 144/310 | 159/310 | -4.84 | 51/66 | 0.1953 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | all_ids | S vs SX | 310 | 144/310 | 163/310 | -6.13 | 38/57 | 0.0642 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | all_ids | X vs SX | 310 | 159/310 | 163/310 | -1.29 | 55/59 | 0.7789 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | both_finished | S vs U | 310 | 144/310 | 147/310 | -0.97 | 44/47 | 0.8341 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | both_finished | X vs U | 310 | 159/310 | 147/310 | +3.87 | 55/43 | 0.2664 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | both_finished | SX vs U | 310 | 163/310 | 147/310 | +5.16 | 51/35 | 0.1052 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | both_finished | S vs X | 310 | 144/310 | 159/310 | -4.84 | 51/66 | 0.1953 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | both_finished | S vs SX | 310 | 144/310 | 163/310 | -6.13 | 38/57 | 0.0642 |
| Thinking-off | X_cue_present_memory_kv_plus_vector | both_finished | X vs SX | 310 | 159/310 | 163/310 | -1.29 | 55/59 | 0.7789 |
| Thinking-off | X_cue_present_single_turn_only | all_ids | S vs U | 28 | 24/28 | 23/28 | +3.57 | 1/0 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | all_ids | X vs U | 28 | 23/28 | 23/28 | +0.00 | 1/1 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | all_ids | SX vs U | 28 | 22/28 | 23/28 | -3.57 | 0/1 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | all_ids | S vs X | 28 | 24/28 | 23/28 | +3.57 | 1/0 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | all_ids | S vs SX | 28 | 24/28 | 22/28 | +7.14 | 2/0 | 0.5000 |
| Thinking-off | X_cue_present_single_turn_only | all_ids | X vs SX | 28 | 23/28 | 22/28 | +3.57 | 1/0 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | both_finished | S vs U | 28 | 24/28 | 23/28 | +3.57 | 1/0 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | both_finished | X vs U | 28 | 23/28 | 23/28 | +0.00 | 1/1 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | both_finished | SX vs U | 28 | 22/28 | 23/28 | -3.57 | 0/1 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | both_finished | S vs X | 28 | 24/28 | 23/28 | +3.57 | 1/0 | 1.0000 |
| Thinking-off | X_cue_present_single_turn_only | both_finished | S vs SX | 28 | 24/28 | 22/28 | +7.14 | 2/0 | 0.5000 |
| Thinking-off | X_cue_present_single_turn_only | both_finished | X vs SX | 28 | 23/28 | 22/28 | +3.57 | 1/0 | 1.0000 |
| Thinking-off | X_cue_absent | all_ids | S vs U | 2789 | 2027/2789 | 2028/2789 | -0.04 | 105/106 | 1.0000 |
| Thinking-off | X_cue_absent | all_ids | X vs U | 2789 | 2030/2789 | 2028/2789 | +0.07 | 72/70 | 0.9332 |
| Thinking-off | X_cue_absent | all_ids | SX vs U | 2789 | 2041/2789 | 2028/2789 | +0.47 | 102/89 | 0.3853 |
| Thinking-off | X_cue_absent | all_ids | S vs X | 2789 | 2027/2789 | 2030/2789 | -0.11 | 96/99 | 0.8862 |
| Thinking-off | X_cue_absent | all_ids | S vs SX | 2789 | 2027/2789 | 2041/2789 | -0.50 | 72/86 | 0.3010 |
| Thinking-off | X_cue_absent | all_ids | X vs SX | 2789 | 2030/2789 | 2041/2789 | -0.39 | 95/106 | 0.4807 |
| Thinking-off | X_cue_absent | both_finished | S vs U | 2759 | 2014/2759 | 2028/2759 | -0.51 | 92/106 | 0.3556 |
| Thinking-off | X_cue_absent | both_finished | X vs U | 2759 | 2019/2759 | 2028/2759 | -0.33 | 61/70 | 0.4847 |
| Thinking-off | X_cue_absent | both_finished | SX vs U | 2758 | 2031/2758 | 2028/2758 | +0.11 | 92/89 | 0.8819 |
| Thinking-off | X_cue_absent | both_finished | S vs X | 2789 | 2027/2789 | 2030/2789 | -0.11 | 96/99 | 0.8862 |
| Thinking-off | X_cue_absent | both_finished | S vs SX | 2788 | 2027/2788 | 2041/2788 | -0.50 | 72/86 | 0.3010 |
| Thinking-off | X_cue_absent | both_finished | X vs SX | 2788 | 2030/2788 | 2041/2788 | -0.39 | 95/106 | 0.4807 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | all_ids | S vs U | 2634 | 1921/2634 | 1936/2634 | -0.57 | 78/93 | 0.2843 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | all_ids | X vs U | 2634 | 1925/2634 | 1936/2634 | -0.42 | 54/65 | 0.3594 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | all_ids | SX vs U | 2634 | 1922/2634 | 1936/2634 | -0.53 | 73/87 | 0.3041 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | all_ids | S vs X | 2634 | 1921/2634 | 1925/2634 | -0.15 | 81/85 | 0.8160 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | all_ids | S vs SX | 2634 | 1921/2634 | 1922/2634 | -0.04 | 63/64 | 1.0000 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | all_ids | X vs SX | 2634 | 1925/2634 | 1922/2634 | +0.11 | 87/84 | 0.8785 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | both_finished | S vs U | 2634 | 1921/2634 | 1936/2634 | -0.57 | 78/93 | 0.2843 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | both_finished | X vs U | 2634 | 1925/2634 | 1936/2634 | -0.42 | 54/65 | 0.3594 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | both_finished | SX vs U | 2633 | 1922/2633 | 1936/2633 | -0.53 | 73/87 | 0.3041 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | both_finished | S vs X | 2634 | 1921/2634 | 1925/2634 | -0.15 | 81/85 | 0.8160 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | both_finished | S vs SX | 2633 | 1921/2633 | 1922/2633 | -0.04 | 63/64 | 1.0000 |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | both_finished | X vs SX | 2633 | 1925/2633 | 1922/2633 | +0.11 | 87/84 | 0.8785 |

### 6.10 Special test 2: tokens by X-cue stratum (both modes)

| mode | stratum | pair (A vs B) | n | point savings | perm. p (one-sided) | p=0.05 savings bound |
|---|---|---|---|---|---|---|
| Thinking-on | X_cue_present | S vs U | 338 | +26.98% | 0.0048 | +6.98% |
| Thinking-on | X_cue_present | X vs U | 338 | +14.64% | 0.3072 | -9.33% |
| Thinking-on | X_cue_present | SX vs U | 338 | +14.78% | 0.2788 | -8.18% |
| Thinking-on | X_cue_present | S vs X | 338 | +14.45% | 0.0046 | +5.78% |
| Thinking-on | X_cue_present | S vs SX | 338 | +14.31% | 0.0163 | +3.91% |
| Thinking-on | X_cue_present | X vs SX | 338 | -0.16% | 0.5137 | -9.30% |
| Thinking-on | X_cue_present_memory_kv_plus_vector | S vs U | 310 | +27.22% | 0.0049 | +7.03% |
| Thinking-on | X_cue_present_memory_kv_plus_vector | X vs U | 310 | +14.81% | 0.3086 | -9.22% |
| Thinking-on | X_cue_present_memory_kv_plus_vector | SX vs U | 310 | +14.91% | 0.2759 | -8.65% |
| Thinking-on | X_cue_present_memory_kv_plus_vector | S vs X | 310 | +14.57% | 0.0056 | +5.67% |
| Thinking-on | X_cue_present_memory_kv_plus_vector | S vs SX | 310 | +14.47% | 0.0175 | +3.85% |
| Thinking-on | X_cue_present_memory_kv_plus_vector | X vs SX | 310 | -0.11% | 0.5064 | -9.52% |
| Thinking-on | X_cue_present_single_turn_only | S vs U | 28 | +3.10% | 0.0002 | +2.03% |
| Thinking-on | X_cue_present_single_turn_only | X vs U | 28 | -1.36% | 0.9841 | -2.33% |
| Thinking-on | X_cue_present_single_turn_only | SX vs U | 28 | +2.78% | 0.0008 | +1.49% |
| Thinking-on | X_cue_present_single_turn_only | S vs X | 28 | +4.40% | 0.0003 | +2.73% |
| Thinking-on | X_cue_present_single_turn_only | S vs SX | 28 | +0.33% | 0.4082 | -1.48% |
| Thinking-on | X_cue_present_single_turn_only | X vs SX | 28 | -4.26% | 1.0000 | -5.32% |
| Thinking-on | X_cue_absent | S vs U | 2789 | +16.74% | <0.0001 | +14.01% |
| Thinking-on | X_cue_absent | X vs U | 2789 | -1.58% | 0.7286 | -5.89% |
| Thinking-on | X_cue_absent | SX vs U | 2789 | +10.28% | <0.0001 | +6.00% |
| Thinking-on | X_cue_absent | S vs X | 2789 | +18.03% | <0.0001 | +14.44% |
| Thinking-on | X_cue_absent | S vs SX | 2789 | +7.19% | 0.0122 | +1.97% |
| Thinking-on | X_cue_absent | X vs SX | 2789 | -13.22% | 1.0000 | -19.61% |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | S vs U | 2634 | +16.89% | <0.0001 | +14.17% |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | X vs U | 2634 | -1.72% | 0.7325 | -6.07% |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | SX vs U | 2634 | +10.25% | <0.0001 | +5.88% |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | S vs X | 2634 | +18.29% | <0.0001 | +14.68% |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | S vs SX | 2634 | +7.40% | 0.0124 | +2.16% |
| Thinking-on | X_cue_absent_excluding_memory_rec_sum | X vs SX | 2634 | -13.33% | 1.0000 | -19.80% |
| Thinking-off | X_cue_present | S vs U | 338 | +16.28% | <0.0001 | +10.69% |
| Thinking-off | X_cue_present | X vs U | 338 | -28.86% | 1.0000 | -38.40% |
| Thinking-off | X_cue_present | SX vs U | 338 | +3.92% | 0.1301 | -1.84% |
| Thinking-off | X_cue_present | S vs X | 338 | +35.03% | <0.0001 | +29.56% |
| Thinking-off | X_cue_present | S vs SX | 338 | +12.87% | <0.0001 | +7.25% |
| Thinking-off | X_cue_present | X vs SX | 338 | -34.12% | 1.0000 | -43.49% |
| Thinking-off | X_cue_present_memory_kv_plus_vector | S vs U | 310 | +16.57% | <0.0001 | +10.56% |
| Thinking-off | X_cue_present_memory_kv_plus_vector | X vs U | 310 | -29.54% | 1.0000 | -39.26% |
| Thinking-off | X_cue_present_memory_kv_plus_vector | SX vs U | 310 | +3.95% | 0.1372 | -2.12% |
| Thinking-off | X_cue_present_memory_kv_plus_vector | S vs X | 310 | +35.60% | <0.0001 | +30.00% |
| Thinking-off | X_cue_present_memory_kv_plus_vector | S vs SX | 310 | +13.14% | 0.0003 | +7.21% |
| Thinking-off | X_cue_present_memory_kv_plus_vector | X vs SX | 310 | -34.86% | 1.0000 | -44.25% |
| Thinking-off | X_cue_present_single_turn_only | S vs U | 28 | +4.90% | <0.0001 | +4.64% |
| Thinking-off | X_cue_present_single_turn_only | X vs U | 28 | -1.99% | 1.0000 | -2.40% |
| Thinking-off | X_cue_present_single_turn_only | SX vs U | 28 | +2.89% | <0.0001 | +2.57% |
| Thinking-off | X_cue_present_single_turn_only | S vs X | 28 | +6.75% | <0.0001 | +6.35% |
| Thinking-off | X_cue_present_single_turn_only | S vs SX | 28 | +2.07% | <0.0001 | +1.80% |
| Thinking-off | X_cue_present_single_turn_only | X vs SX | 28 | -5.02% | 1.0000 | -5.38% |
| Thinking-off | X_cue_absent | S vs U | 2759 | +16.51% | <0.0001 | +14.87% |
| Thinking-off | X_cue_absent | X vs U | 2759 | -0.81% | 0.7677 | -2.67% |
| Thinking-off | X_cue_absent | SX vs U | 2758 | +16.26% | <0.0001 | +13.86% |
| Thinking-off | X_cue_absent | S vs X | 2789 | +16.94% | <0.0001 | +15.32% |
| Thinking-off | X_cue_absent | S vs SX | 2788 | +0.05% | 0.4757 | -1.47% |
| Thinking-off | X_cue_absent | X vs SX | 2788 | -20.33% | 1.0000 | -22.88% |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | S vs U | 2634 | +16.76% | <0.0001 | +15.07% |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | X vs U | 2634 | -0.88% | 0.7823 | -2.70% |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | SX vs U | 2633 | +16.78% | <0.0001 | +14.38% |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | S vs X | 2634 | +17.49% | <0.0001 | +15.89% |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | S vs SX | 2633 | -0.03% | 0.5066 | -1.54% |
| Thinking-off | X_cue_absent_excluding_memory_rec_sum | X vs SX | 2633 | -21.21% | 1.0000 | -23.86% |

### 6.11 Special test 3: token independence, SX/U vs (S/U)(X/U) (both modes)

| mode | scope | n (4-arm finished) | S/U | X/U | SX/U observed | SX/U predicted = (S/U)(X/U) | SX saving observed | SX saving predicted | observed/predicted ratio | bootstrap 95% CI of log-interaction | bootstrap p (two-sided) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Thinking-on | multiple | 200 | 96.14% | 100.34% | 96.52% | 96.47% | +3.48% | +3.53% | 1.0005 | [-0.0157, +0.0129] | 0.8611 |
| Thinking-on | parallel_multiple | 200 | 97.70% | 100.36% | 99.45% | 98.06% | +0.55% | +1.94% | 1.0142 | [-0.0166, +0.0477] | 0.3694 |
| Thinking-on | live_multiple | 1053 | 97.20% | 99.96% | 97.44% | 97.17% | +2.56% | +2.83% | 1.0029 | [-0.0057, +0.0112] | 0.4856 |
| Thinking-on | live_parallel | 2 | 99.92% | 100.38% | 98.79% | 100.30% | +1.21% | -0.30% | 0.9849 | [-0.0237, -0.0062] | 0.0002 |
| Thinking-on | live_parallel_multiple | 24 | 97.43% | 99.58% | 96.52% | 97.02% | +3.48% | +2.98% | 0.9949 | [-0.0220, +0.0114] | 0.5641 |
| Thinking-on | live_irrelevance | 372 | 98.05% | 100.52% | 97.37% | 98.56% | +2.63% | +1.44% | 0.9879 | [-0.0326, +0.0072] | 0.2208 |
| Thinking-on | live_relevance | 11 | 98.54% | 109.54% | 120.19% | 107.94% | -20.19% | -7.94% | 1.1135 | [-0.0733, +0.2760] | 0.3426 |
| Thinking-on | multi_turn_base | 200 | 77.49% | 97.05% | 81.50% | 75.20% | +18.50% | +24.80% | 1.0838 | [+0.0331, +0.1293] | 0.0008 |
| Thinking-on | multi_turn_miss_func | 200 | 80.71% | 101.05% | 85.60% | 81.56% | +14.40% | +18.44% | 1.0495 | [-0.0769, +0.1896] | 0.4834 |
| Thinking-on | multi_turn_miss_param | 200 | 81.08% | 101.59% | 83.15% | 82.37% | +16.85% | +17.63% | 1.0095 | [-0.0527, +0.0717] | 0.7763 |
| Thinking-on | multi_turn_long_context | 200 | 86.69% | 104.09% | 98.06% | 90.23% | +1.94% | +9.77% | 1.0868 | [-0.0952, +0.2560] | 0.3450 |
| Thinking-on | memory_kv | 155 | 87.34% | 102.69% | 93.64% | 89.69% | +6.36% | +10.31% | 1.0439 | [-0.1361, +0.2189] | 0.6369 |
| Thinking-on | memory_vector | 155 | 59.85% | 69.65% | 77.51% | 41.69% | +22.49% | +58.31% | 1.8594 | [+0.0004, +1.2812] | 0.0498 |
| Thinking-on | memory_rec_sum | 155 | 95.60% | 90.42% | 86.68% | 86.44% | +13.32% | +13.56% | 1.0028 | [-0.2661, +0.2522] | 0.9767 |
| Thinking-on | POOLED_ALL_SCORING | 3127 | 82.81% | 100.86% | 89.52% | 83.52% | +10.48% | +16.48% | 1.0717 | [-0.0077, +0.1477] | 0.0832 |
| Thinking-on | GROUP_single_turn | 1862 | 97.38% | 100.21% | 97.68% | 97.58% | +2.32% | +2.42% | 1.0009 | [-0.0068, +0.0085] | 0.8029 |
| Thinking-on | GROUP_multi_turn | 800 | 82.70% | 101.76% | 89.52% | 84.16% | +10.48% | +15.84% | 1.0638 | [-0.0206, +0.1437] | 0.1414 |
| Thinking-on | GROUP_memory | 465 | 77.56% | 86.29% | 85.43% | 66.93% | +14.57% | +33.07% | 1.2764 | [-0.0167, +0.5527] | 0.0726 |
| Thinking-on | SENSITIVITY: memory_kv_113-student-33 excluded (largest-U case in its memory set) | 154 | 88.56% | 103.82% | 93.94% | 91.94% | +6.06% | +8.06% | 1.0217 | [-0.1568, +0.1978] | 0.8063 |
| Thinking-on | SENSITIVITY: memory_vector_98-student-18 excluded (largest-U case in its memory set) | 154 | 86.80% | 100.95% | 110.25% | 87.63% | -10.25% | +12.37% | 1.2582 | [-0.0659, +0.5391] | 0.1354 |
| Thinking-off | multiple | 200 | 95.98% | 100.06% | 96.11% | 96.04% | +3.89% | +3.96% | 1.0008 | [-0.0005, +0.0023] | 0.2674 |
| Thinking-off | parallel_multiple | 200 | 97.08% | 100.03% | 97.02% | 97.11% | +2.98% | +2.89% | 0.9990 | [-0.0034, +0.0015] | 0.4210 |
| Thinking-off | live_multiple | 1053 | 97.02% | 100.01% | 97.05% | 97.03% | +2.95% | +2.97% | 1.0002 | [-0.0005, +0.0010] | 0.6033 |
| Thinking-off | live_parallel | 2 | 98.23% | 100.00% | 98.07% | 98.23% | +1.93% | +1.77% | 0.9984 | [-0.0033, +0.0000] | 0.5141 |
| Thinking-off | live_parallel_multiple | 24 | 96.96% | 100.04% | 96.80% | 97.00% | +3.20% | +3.00% | 0.9979 | [-0.0095, +0.0020] | 0.7221 |
| Thinking-off | live_irrelevance | 372 | 96.53% | 99.57% | 96.59% | 96.11% | +3.41% | +3.89% | 1.0050 | [-0.0004, +0.0113] | 0.0738 |
| Thinking-off | live_relevance | 11 | 96.97% | 100.32% | 97.36% | 97.28% | +2.64% | +2.72% | 1.0008 | [-0.0149, +0.0195] | 0.9305 |
| Thinking-off | multi_turn_base | 200 | 76.77% | 99.77% | 76.66% | 76.60% | +23.34% | +23.40% | 1.0008 | [-0.0292, +0.0322] | 0.9653 |
| Thinking-off | multi_turn_miss_func | 199 | 78.18% | 97.15% | 75.17% | 75.95% | +24.83% | +24.05% | 0.9898 | [-0.0614, +0.0412] | 0.6811 |
| Thinking-off | multi_turn_miss_param | 200 | 78.18% | 99.48% | 78.29% | 77.77% | +21.71% | +22.23% | 1.0067 | [-0.0268, +0.0405] | 0.6917 |
| Thinking-off | multi_turn_long_context | 200 | 90.57% | 104.45% | 92.29% | 94.61% | +7.71% | +5.39% | 0.9755 | [-0.0678, +0.0120] | 0.1940 |
| Thinking-off | memory_kv | 155 | 83.70% | 142.47% | 107.56% | 119.25% | -7.56% | -19.25% | 0.9020 | [-0.2609, +0.0505] | 0.2006 |
| Thinking-off | memory_vector | 155 | 83.06% | 111.78% | 80.25% | 92.84% | +19.75% | +7.16% | 0.8644 | [-0.2887, -0.0035] | 0.0446 |
| Thinking-off | memory_rec_sum | 125 | 106.87% | 93.86% | 132.48% | 100.31% | -32.48% | -0.31% | 1.3207 | [+0.1648, +0.3864] | 0.0002 |
| Thinking-off | POOLED_ALL_SCORING | 3096 | 83.50% | 101.53% | 84.06% | 84.78% | +15.94% | +15.22% | 0.9916 | [-0.0287, +0.0112] | 0.4112 |
| Thinking-off | POOLED_FOUR_ARM_COMPLETE_CASE | 3096 | 83.50% | 101.53% | 84.06% | 84.78% | +15.94% | +15.22% | 0.9916 | [-0.0290, +0.0112] | 0.3966 |
| Thinking-off | GROUP_single_turn | 1862 | 96.85% | 99.92% | 96.88% | 96.77% | +3.12% | +3.23% | 1.0012 | [-0.0001, +0.0027] | 0.0800 |
| Thinking-off | GROUP_multi_turn | 799 | 82.70% | 100.91% | 82.68% | 83.46% | +17.32% | +16.54% | 0.9907 | [-0.0316, +0.0116] | 0.3912 |
| Thinking-off | GROUP_memory | 435 | 90.15% | 119.32% | 106.49% | 107.56% | -6.49% | -7.56% | 0.9901 | [-0.0963, +0.0744] | 0.8387 |
| Thinking-off | SENSITIVITY: memory_vector_76-finance-21 excluded (largest-U case in its memory set) | 154 | 84.11% | 112.51% | 81.25% | 94.63% | +18.75% | +5.37% | 0.8586 | [-0.3009, -0.0009] | 0.0480 |
| Thinking-off | SENSITIVITY: memory_kv_76-finance-21 excluded (largest-U case in its memory set) | 154 | 84.84% | 144.11% | 109.12% | 122.27% | -9.12% | -22.27% | 0.8925 | [-0.2712, +0.0387] | 0.1534 |

### 6.12 Special test 3: accuracy interaction on the additive pp scale (both modes)

| mode | pairing rule | scope | n | S−U pp | X−U pp | SX−U pp | additive prediction (S−U)+(X−U) | interaction pp | bootstrap 95% CI | sign-flip p (two-sided) |
|---|---|---|---|---|---|---|---|---|---|---|
| Thinking-on | all_ids | multiple | 200 | +0.50 | -1.50 | -2.50 | -1.00 | -1.50 | [-6.50, +3.50] | 0.6932 |
| Thinking-on | all_ids | parallel_multiple | 200 | +2.50 | +0.50 | +1.00 | +3.00 | -2.00 | [-7.00, +3.00] | 0.5592 |
| Thinking-on | all_ids | live_multiple | 1053 | +0.57 | -0.47 | +0.19 | +0.09 | +0.09 | [-1.99, +2.18] | 1.0000 |
| Thinking-on | all_ids | live_parallel | 2 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] | 1.0000 |
| Thinking-on | all_ids | live_parallel_multiple | 24 | -4.17 | -4.17 | -4.17 | -8.33 | +4.17 | [-25.00, +29.17] | 1.0000 |
| Thinking-on | all_ids | live_irrelevance | 372 | -1.08 | -2.15 | -2.15 | -3.23 | +1.08 | [-1.61, +3.76] | 0.5649 |
| Thinking-on | all_ids | live_relevance | 11 | +9.09 | +9.09 | +0.00 | +18.18 | -18.18 | [-63.64, +18.18] | 0.7500 |
| Thinking-on | all_ids | multi_turn_base | 200 | -3.50 | -2.50 | -1.00 | -6.00 | +5.00 | [-3.50, +13.50] | 0.3238 |
| Thinking-on | all_ids | multi_turn_miss_func | 200 | -3.00 | +1.50 | +1.50 | -1.50 | +3.00 | [-6.50, +13.00] | 0.6149 |
| Thinking-on | all_ids | multi_turn_miss_param | 200 | -0.50 | +0.50 | -4.00 | +0.00 | -4.00 | [-14.00, +6.00] | 0.4802 |
| Thinking-on | all_ids | multi_turn_long_context | 200 | -3.00 | -1.50 | -4.00 | -4.50 | +0.50 | [-8.00, +9.00] | 1.0000 |
| Thinking-on | all_ids | memory_kv | 155 | -3.23 | +1.94 | +0.65 | -1.29 | +1.94 | [-8.39, +12.26] | 0.8028 |
| Thinking-on | all_ids | memory_vector | 155 | -1.29 | +4.52 | +5.16 | +3.23 | +1.94 | [-6.45, +10.32] | 0.7650 |
| Thinking-on | all_ids | memory_rec_sum | 155 | -0.65 | -11.61 | -9.03 | -12.26 | +3.23 | [-5.16, +11.61] | 0.5463 |
| Thinking-on | all_ids | POOLED_ALL_SCORING | 3127 | -0.64 | -0.86 | -0.96 | -1.50 | +0.54 | [-1.15, +2.21] | 0.5600 |
| Thinking-on | all_ids | GROUP_single_turn | 1862 | +0.43 | -0.81 | -0.54 | -0.38 | -0.16 | [-1.72, +1.40] | 0.8944 |
| Thinking-on | all_ids | GROUP_multi_turn | 800 | -2.50 | -0.50 | -1.87 | -3.00 | +1.12 | [-3.62, +5.75] | 0.6678 |
| Thinking-on | all_ids | GROUP_memory | 465 | -1.72 | -1.72 | -1.08 | -3.44 | +2.37 | [-2.80, +7.53] | 0.4176 |
| Thinking-off | all_ids | multiple | 200 | -0.50 | -1.00 | +0.00 | -1.50 | +1.50 | [+0.00, +4.00] | 0.5021 |
| Thinking-off | all_ids | parallel_multiple | 200 | +0.50 | -0.50 | -1.50 | +0.00 | -1.50 | [-4.50, +1.50] | 0.4964 |
| Thinking-off | all_ids | live_multiple | 1053 | -0.57 | +0.00 | +0.00 | -0.57 | +0.57 | [-0.57, +1.71] | 0.4151 |
| Thinking-off | all_ids | live_parallel | 2 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] | 1.0000 |
| Thinking-off | all_ids | live_parallel_multiple | 24 | +4.17 | +0.00 | +4.17 | +4.17 | +0.00 | [-12.50, +12.50] | 1.0000 |
| Thinking-off | all_ids | live_irrelevance | 372 | -0.27 | -0.27 | -0.54 | -0.54 | +0.00 | [-2.15, +2.15] | 1.0000 |
| Thinking-off | all_ids | live_relevance | 11 | -9.09 | +0.00 | +0.00 | -9.09 | +9.09 | [-18.18, +36.36] | 1.0000 |
| Thinking-off | all_ids | multi_turn_base | 200 | -1.50 | +0.50 | -2.50 | -1.00 | -1.50 | [-7.00, +4.00] | 0.7269 |
| Thinking-off | all_ids | multi_turn_miss_func | 200 | -0.50 | +0.00 | -0.50 | -0.50 | +0.00 | [-8.00, +8.00] | 1.0000 |
| Thinking-off | all_ids | multi_turn_miss_param | 200 | +2.50 | -3.50 | +1.50 | -1.00 | +2.50 | [-5.00, +9.50] | 0.5879 |
| Thinking-off | all_ids | multi_turn_long_context | 200 | -4.00 | -0.50 | -4.00 | -4.50 | +0.50 | [-5.50, +6.50] | 1.0000 |
| Thinking-off | all_ids | memory_kv | 155 | -10.32 | +7.74 | +7.10 | -2.58 | +9.68 | [-1.94, +21.29] | 0.1323 |
| Thinking-off | all_ids | memory_vector | 155 | +8.39 | +0.00 | +3.23 | +8.39 | -5.16 | [-18.71, +8.39] | 0.4968 |
| Thinking-off | all_ids | memory_rec_sum | 155 | +9.03 | +8.39 | +17.42 | +17.42 | +0.00 | [-10.32, +9.68] | 1.0000 |
| Thinking-off | all_ids | POOLED_ALL_SCORING | 3127 | -0.10 | +0.45 | +0.90 | +0.35 | +0.54 | [-0.86, +1.95] | 0.4840 |
| Thinking-off | all_ids | POOLED_FOUR_ARM_COMPLETE_CASE | 3096 | -0.52 | +0.10 | +0.58 | -0.42 | +1.00 | [-0.42, +2.42] | 0.1881 |
| Thinking-off | all_ids | GROUP_single_turn | 1862 | -0.38 | -0.21 | -0.21 | -0.59 | +0.38 | [-0.48, +1.29] | 0.4820 |
| Thinking-off | all_ids | GROUP_multi_turn | 800 | -0.87 | -0.87 | -1.37 | -1.75 | +0.38 | [-3.12, +3.75] | 0.8888 |
| Thinking-off | all_ids | GROUP_memory | 465 | +2.37 | +5.38 | +9.25 | +7.74 | +1.51 | [-5.38, +8.39] | 0.7067 |
| Thinking-off | both_finished | multiple | 200 | -0.50 | -1.00 | +0.00 | -1.50 | +1.50 | [+0.00, +4.00] | 0.4974 |
| Thinking-off | both_finished | parallel_multiple | 200 | +0.50 | -0.50 | -1.50 | +0.00 | -1.50 | [-4.50, +1.50] | 0.5048 |
| Thinking-off | both_finished | live_multiple | 1053 | -0.57 | +0.00 | +0.00 | -0.57 | +0.57 | [-0.47, +1.71] | 0.4087 |
| Thinking-off | both_finished | live_parallel | 2 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] | 1.0000 |
| Thinking-off | both_finished | live_parallel_multiple | 24 | +4.17 | +0.00 | +4.17 | +4.17 | +0.00 | [-12.50, +12.50] | 1.0000 |
| Thinking-off | both_finished | live_irrelevance | 372 | -0.27 | -0.27 | -0.54 | -0.54 | +0.00 | [-2.15, +2.15] | 1.0000 |
| Thinking-off | both_finished | live_relevance | 11 | -9.09 | +0.00 | +0.00 | -9.09 | +9.09 | [-18.18, +36.36] | 1.0000 |
| Thinking-off | both_finished | multi_turn_base | 200 | -1.50 | +0.50 | -2.50 | -1.00 | -1.50 | [-7.01, +4.00] | 0.7309 |
| Thinking-off | both_finished | multi_turn_miss_func | 199 | -0.50 | +0.00 | -0.50 | -0.50 | +0.00 | [-8.04, +8.04] | 1.0000 |
| Thinking-off | both_finished | multi_turn_miss_param | 200 | +2.50 | -3.50 | +1.50 | -1.00 | +2.50 | [-4.50, +10.00] | 0.5913 |
| Thinking-off | both_finished | multi_turn_long_context | 200 | -4.00 | -0.50 | -4.00 | -4.50 | +0.50 | [-5.50, +6.50] | 1.0000 |
| Thinking-off | both_finished | memory_kv | 155 | -10.32 | +7.74 | +7.10 | -2.58 | +9.68 | [-1.94, +21.29] | 0.1304 |
| Thinking-off | both_finished | memory_vector | 155 | +8.39 | +0.00 | +3.23 | +8.39 | -5.16 | [-18.06, +7.74] | 0.5010 |
| Thinking-off | both_finished | memory_rec_sum | 125 | +0.80 | +1.60 | +13.60 | +2.40 | +11.20 | [+0.00, +22.40] | 0.0626 |
| Thinking-off | both_finished | POOLED_ALL_SCORING | 3096 | -0.52 | +0.10 | +0.58 | -0.42 | +1.00 | [-0.42, +2.45] | 0.1797 |
| Thinking-off | both_finished | POOLED_FOUR_ARM_COMPLETE_CASE | 3096 | -0.52 | +0.10 | +0.58 | -0.42 | +1.00 | [-0.42, +2.42] | 0.1851 |
| Thinking-off | both_finished | GROUP_single_turn | 1862 | -0.38 | -0.21 | -0.21 | -0.59 | +0.38 | [-0.48, +1.29] | 0.4812 |
| Thinking-off | both_finished | GROUP_multi_turn | 799 | -0.88 | -0.88 | -1.38 | -1.75 | +0.38 | [-3.13, +3.75] | 0.8860 |
| Thinking-off | both_finished | GROUP_memory | 435 | -0.46 | +3.22 | +7.59 | +2.76 | +4.83 | [-2.07, +11.72] | 0.1973 |

## 7. Caveats

- **Unofficial.** official_settlement is false. Not official, not READY. These are exploratory hypothesis tests on finished flies, not a settlement.
- **Thinking-off skips.** U never ran 30 `memory_rec_sum` scoring questions (customer chain, after `memory_rec_sum_prereq_2-customer-2` U was skipped). SX skipped `multi_turn_miss_func_178`. All-ids counts these as incorrect, which inflates the apparent U deficit on `memory_rec_sum` (all-ids SX vs U +17.42 pp vs both-finished +13.60 pp). Token tests use ids finished on both arms of the pair. The thinking-off `memory_rec_sum` token rows are same-N 125 for pairs involving U.
- **Tiny N.** `live_parallel` N=2 and `live_relevance` N=11 have very low power. Exact permutation is used for them, but with N=2 the smallest attainable one-sided p is 0.25. The thinking-on `live_parallel` token-independence p = 0.0002 is a percentile-bootstrap artifact of N=2 and should be ignored.
- **Heavy tails.** Token ratios are sensitive to single long trajectories. The thinking-on `memory_vector` 40.15% S saving is mostly one case (`memory_vector_98-student-18`). Bootstrap bounds reflect this (bound +1.85%).
- **Multiplicity.** Many comparisons (6 pairs × 14 sets + pooled, × 2 modes, × pairing rules). Raw p-values are primary as Jacky asked. BH q-values are in the CSVs as a sensitivity. After BH, the accuracy results that remain below 0.05 are thinking-off `memory_kv` S vs X and S vs SX, thinking-off `memory_rec_sum` SX vs U (both rules), and the thinking-off memory-group SX vs U.
- **X-fire flag** is inferred from request `tools_sha256` equality, not from an editor decision log. It records whether an X cue was present in the presented tools, not whether the model used it. It was computed from the box packet copies of `attempts.jsonl`. The IT-191 live out folders were only listed (read-only) to confirm there is no separate editor log; nothing there was read into this packet or written.
- **Bootstrap vs permutation.** For tokens, the p-value comes from the sign-flip permutation and the p=0.05 savings bound from the bootstrap. They can disagree slightly near the boundary because they are different procedures. Both are reported.
- **Dashboard.** Only tidy data (CSV/JSON) is produced for the later dashboard. No UI was built, and nothing was pushed.

## 8. Files

Root: `/home/box/cos/unofficial-on-off-stat-tests-2026-12-04/`

- `REPORT.md`: this report.
- `scripts/build_case_table.py`: builds the per-case tidy table from the two packets (read-only) and the plan catalog.
- `scripts/stat_tests.py`: all tests (McNemar exact, token permutation + bootstrap, 15% tests, independence, X-fire strata, BH).
- `scripts/verify_stat_tests.py`: consistency verifier. Output `verify_result.json`.
- `scripts/make_report.py`: renders the tables embedded below into `report_tables_generated.json`.
- `scripts/build_dashboard_data.py`: bundles all tidy CSVs into `data/dashboard_data.json` for the later dashboard.
- `data/per_case_accuracy_tokens.csv`: one row per (thinking_mode, scoring case_id), 6,254 rows. Columns: finished/correct per arm (scored and all-ids), prompt/output/total tokens and bills per arm, X-cue flags and turn counts.
- `data/accuracy_pairwise_tests.csv`, `data/token_pairwise_tests.csv`: per-set, pooled, group and sensitivity pairwise tests.
- `data/s_vs_u_15pct_tests.csv`, `data/s_vs_u_prompt_token_tests.csv`: 15% tests (total and input tokens).
- `data/independence_tokens.csv`, `data/independence_accuracy.csv`.
- `data/xfire_summary_by_set.csv`, `data/xfire_strata_accuracy_tests.csv`, `data/xfire_strata_token_tests.csv`.

Reproduce: `python3 scripts/build_case_table.py && python3 scripts/stat_tests.py && python3 scripts/verify_stat_tests.py && python3 scripts/make_report.py && python3 scripts/build_dashboard_data.py`.
