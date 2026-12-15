# Review Fix Notes (`REVIEW_FIX_NOTES.md`)

- **Branch:** `agy/carbon-report-review-fixes-2026-12-14`
- **Base Commit:** `9a779b07b5fcbe6b21f99e6942d9a7363d9d4ce3`
- **Target Manuscript:** `reporting/report/tool-compression-report.tex` and `reporting/report/tool-compression-report.pdf` (`11` pages)
- **Reviews Audited Against Committed Evidence (Unmodified):**
  - Academia critique of `df823a6` (`ACADEMIA_CRITIQUE_DF823A6.md`, Points `1–10`)
  - Neon critical review of `df823a6` (`NEON_CRITICAL_REPORT_REVIEW.md`, Sections `2–8`)
  - First-draft Academia review (`reporting/report/ACADEMIA_REPORT_REVIEW.md`, verified preserved fixes)

All seven tables and Figure 1 were verified to have zero transcription errors against `reporting/dashboard.html` (`#packet`, SHA-256 `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`) and the three canonical per-case CSVs in `studies/consolidated-2026-12-11/raw-data/`. No dashboard files, canonical CSVs, or table data cells were changed.

---

## 1. Accepted & Calibrated Review Points

1. **Zero-edit negative-control divergences on `memory_rec_sum` (Academia #1; Neon §4) — ACCEPTED (with BH family correction):**
   - *Evidence checked:* `per_case_accuracy_tokens.csv` and `per_case_step0_pre_payload_tokens.csv`. On `memory_rec_sum` (`n = 155`), `x_fired == 0`, `x_vs_u_turns_changed == 0`, and `sx_vs_s_turns_changed == 0`. Mean Turn-0 Step-0 prompt tokens differ (`thinking-on`: `U` `3,059.5`, `X` `3,439.2`, `S` `3,232.3`, `SX` `3,049.7`), and `3/4` zero-edit accuracy contrasts reject nominal per-case McNemar at `alpha = 0.05` (`thinking-on | X vs U`: `68.4%` vs. `80.0%`, `-11.6 pp`, `+6/-24`, `p = 0.0014`, with `SX vs U` `-9.0 pp`, `p = 0.029`; `thinking-on | SX vs S`: `71.0%` vs. `79.4%`, `-8.4 pp`, `+7/-20`, `p = 0.019`; `thinking-off | SX vs S`: `76.8%` vs. `68.4%`, `+8.4 pp`, `+22/-9`, `p = 0.029`, with `SX vs U` `+11.6 pp`, `p = 0.0014`), versus `0/32` zero-edit rejections across non-memory sets with `n_0 >= 30`. *(Note: Academia #1's quoted `BH q = 0.172` and `0.034` come from the 120-row mixed pool in `accuracy_pairwise_tests.csv` and were not repeated.)*
   - *Fix:* Disclosed in Abstract, §3.4, §4.1, §4.3, and §5 while keeping locked `NA` masking in Table 5.

2. **Single-replicate zero-edit disagreement on multi-turn sets (Academia #2; Neon §4) — ACCEPTED:**
   - *Evidence checked:* `per_case_accuracy_tokens.csv` and `per_case_token_components.csv`. Across the four `multi_turn_*` sets (`0/200` `X` edits), `U` and `X` disagree on binary correctness on `18.5%–26.5%` of `thinking-on` cases (`41, 53, 45, 37 / 200`) and `7.5%–15.0%` of `thinking-off` cases (`15, 30, 25, 23 / 200`), with `replicate_u: false` and occasional nominal two-sided sign-flip token differences (`p < 0.05`) on unedited non-memory pairs.
   - *Fix:* Reported in §3.1, §4.1, and §5.

3. **Selective `retry39-live` pass breaking same-pass arm-order counterbalancing (Academia #3; Neon §4) — ACCEPTED:**
   - *Evidence checked:* `studies/consolidated-2026-12-11/retry-score-2026-12-11/inputs/retry39-live/run.json`, `eval-out/merge_manifest.json`, and `raw-data/packet_manifest.json`. Of the `39` retried `thinking-off` slots (`11 December 2026` vs. `3 December 2026` baseline), `38` belonged to `U` on `memory_rec_sum` (`8` prerequisites + all `30` `customer` scoring cases) and `1` to `SX` (`multi_turn_miss_func_178`).
   - *Fix:* Disclosed in §3.1 and §5.

4. **Direct `S vs X` and `S vs SX` on `thinking-off | memory_kv` as composition discussion, plus `SX vs U` not repairing `S` (Academia #4, #10; Neon §2.2) — ACCEPTED:**
   - *Evidence checked:* `per_case_accuracy_tokens.csv`, `#packet.datasets.s_vs_x_accuracy`, and `accuracy_pairwise_tests.csv`. On `thinking-off | memory_kv`, `S vs X` is `34.8%` vs. `52.9%` (`-18.1 pp`, `+17/-45`, `p = 0.0005`) and `S vs SX` is `34.8%` vs. `52.3%` (`-17.4 pp`, `+10/-37`, `p = 0.0001`), surviving family-matched BH adjustment across all `48` unmasked pairwise contrasts (`q = 0.012` and `q = 0.0047`; `q = 0.0060` and `q = 0.0024` across the `24` `thinking-off` contrasts), though five-domain cluster sign-flip gives `p = 0.188` for `S vs SX` and `SX` forfeits input savings (`-7.1%`) while inflating output (`+24.2%`, `p = 0.0004`). Conversely, on `thinking-off | memory_vector`, `SX` (`52.9%`) sits `5.2 pp` below `S` (`58.1%`, `S vs SX` `p = 0.312`).
   - *Fix:* Discussed in §4.3 without adding pairwise columns to the locked vs-control tables.

5. **Total-token four-arm independence rejections on zero-edit sets (Academia #5) — ACCEPTED:**
   - *Evidence checked:* `raw-data/independence_tokens.csv`. Four-arm total-token bootstrap rejects `H_0` on `thinking-on | multi_turn_base` (`n = 200`, `0/200` `X` edits, `p = 0.0010`) and `thinking-on | live_parallel` (`n = 2`, `0/2` `X` edits, `p = 0.0002`).
   - *Fix:* Reported in §4.4 as a calibration diagnostic showing sensitivity to unshared trajectory variance and `n = 2` bootstrap discreteness.

6. **Five-domain clustering and prerequisite snapshot divergence on `memory_*` sets (Academia #6; Neon §2.2, §4) — ACCEPTED:**
   - *Evidence checked:* `per_case_step0_pre_payload_tokens.csv`, `per_case_accuracy_tokens.csv`, and `xfire_strata_accuracy_tests.csv`. Turn-0 Step-0 `P0_U - P0_A` deltas have exact zero within-domain variance while varying across the five domains on all three `memory_*` sets; `100%` of `X vs U`'s `+7.7 pp` (`+12` cases) on `thinking-off | memory_kv` arises in `student` (`+24.0 pp`, `+12/50`), while the `28` unconfounded single-turn `X`-fire prompts move `-7.1 pp` (`p = 0.625`, `on`) and `0.0 pp` (`p = 1.000`, `off`). Exact `2^5 = 32` five-domain cluster sign-flip tests leave `thinking-off | memory_vector | S vs U` input save significant (`p = 0.031`), while `memory_kv` input save (`p = 0.094` `on`, `0.188` `off`) and `thinking-off | memory_kv` accuracy (`p = 0.250`) do not reach `p < 0.05`.
   - *Fix:* Integrated across Abstract, §2, §3.2, §4.1, §4.3, and §5.

7. **Misattributed Benjamini–Hochberg `q = 0.321` and overclaimed *"demonstrably harms"* on `thinking-off | memory_kv` (Academia #7; Neon §2.1, §2.2, §3) — ACCEPTED:**
   - *Evidence checked:* `raw-data/accuracy_pairwise_tests.csv`. `p_bh_fdr = 0.321` in the CSV was computed across a `120`-row mixed pool (all `6` arm pairs × `14` sets including masked zero-X sets, plus `4` grouped/pooled rows and `2` sensitivity rows). Across the `36` unmasked Table 5 vs-control accuracy contrasts, BH `q = 0.968` (`0.484` on `18` `thinking-off` contrasts; `0.410` on `14` `thinking-off` `S vs U` contrasts). Also verified single-turn paired 95% Wald CIs (`live_multiple` `off` `[-1.6, +0.4] pp`; `multiple` `on` `[-2.4, +3.4] pp`; `live_irrelevance` `[-2.9, +0.8]` and `[-2.4, +1.9] pp`) and non-significant `~+10%` output component shifts under `S`.
   - *Fix:* Replaced `q = 0.321` with the family-matched `q = 0.968` (`0.484` / `0.410`), withdrew *"demonstrably harms"*, and calibrated single-turn CI and output-shift prose in §4.1.

8. **`"X vs U saves no input tokens"` concealing significant `thinking-off` input expansion (Academia #8; Neon §2.2) — ACCEPTED:**
   - *Evidence checked:* `#packet.datasets.component_token_vs_control`. `X vs U` changes input tokens by `-2.8%` (`on | memory_kv`, two-sided sign-flip `p = 0.694`), `+31.0%` (`on | memory_vector`, two-sided `p = 0.544`), `-42.8%` (`off | memory_kv`, `+42.8%` input increase, two-sided `p = 0.0001`), and `-11.9%` (`off | memory_vector`, `+11.9%` input increase, two-sided `p = 0.041`).
   - *Fix:* Reported exact point shifts and two-sided input-increase `p`-values in Abstract and §4.3.

9. **Abstract ambiguity between `10%` point-saving counts and `10%` hypothesis-test counts, plus small-`n` headline ratios (Academia #9; Neon §3) — ACCEPTED:**
   - *Evidence checked:* `#packet.datasets.component_token_vs_control` and `component_token_threshold_tests`. Point input savings exceed `10%` on `6/14` (`on`) and `5/14` (`off`) sets, whereas `H_1: Save > 10%` passes at `p < 0.05` on `3/11` sets with `n >= 30` (`3/14` overall) in `on` and `4/11` (`4/14` overall) in `off`. All three `n < 30` sets have `m <= 5` discordant accuracy pairs (`min p >= 0.0625`).
   - *Fix:* Separated `n >= 30` (`11`-set) ratios consistently across input, output, and accuracy summaries and distinguished point savings `>10%` from the one-tailed `10%` hypothesis test in Abstract and §4.1.

10. **Monte Carlo boundary fragility on four-arm multiplicative independence near `p = 0.05` (Neon §5) — ACCEPTED:**
    - *Evidence checked:* Independent `B = 2,000,000` exact-integer paired four-arm bootstrap recomputation from `per_case_token_components.csv` and `per_case_accuracy_tokens.csv`. `thinking-off | memory_vector | Input` (`p = 0.053` at locked `B = 10,000`) converges to `p = 0.0495 +/- 0.0002` (matching `#packet` retained `Total tokens` `p = 0.046`, `p_2M = 0.0489`), `thinking-on | memory_vector | Input` converges to `p = 0.0508 +/- 0.0002`, and `thinking-off | memory_kv | Accuracy` to `p = 0.0585 +/- 0.0002`.
    - *Fix:* Preserved locked `B = 10,000` values in Tables 6 and 7 while reporting the `12` distinct component tests (`14` displayed cells), the `B = 2,000,000` crossing to `p = 0.0495`, and the descriptive nature of multiplicative accuracy ratios in Abstract, §2, and §4.4.

11. **Construct clarity, Week-1 Arm `E` provenance, citation scope, and typography (Neon §2.3, §7, §8) — ACCEPTED:**
    - *Evidence checked:* `evidence/WEEK1_EVIDENCE_PACKET.md`, `src/tool_compression/evaluation.py`, and compiled PDF logs/PNGs. Clarified cross-request statelessness vs. within-request prefix order dependence for `S` (§1, §3.1); noted sign-flip vs. case-bootstrap divergence near `0%` (§2); documented Week-1 boundary verification and `0.47%` `o200k_base` characterization of TSCG `compressDescriptions` (`@tscg/core` `1.4.3`, commit `dfcba63d`) explaining why the 14-set cohort pivoted to internal `U/S/X/SX` ablations (§3.1, §5); linked Spärck Jones `[11]` and Carbonell & Goldstein `[12]` to the superseded Week-1 extractive selector (§1); removed inference adapter `[3]` from the evaluator citation in §2 (`[4, 5]`); added authors `S. Yuan et al.` to `[10]`, pinned BFCL commit `6ea57973` to `[1–5]`, and added peer-reviewed citations `[13–16]` for McNemar (1947), Phipson & Smyth (2010), Efron & Tibshirani (1993), and Benjamini & Hochberg (1995); consolidated Figure 1's duplicated legend; fixed Table 1's split `(live)` group label and `11pt` overfull `\hbox`; and balanced the 11-page layout.

---

## 2. Rejected Review Recommendations & Reasons

1. **Adding a `Conclusion` section (Neon §8, §9) — REJECTED:**
   - Conflicts directly with Jacky's explicit structural instruction: keep the exact section order (`Abstract`; `Introduction and Motivations`; `Objectives and Success Metrics`; `Methodology`; `Empirical Results Analysis`; `Limitations`; `Future Works`; `References`) and do not add a Conclusion section.

2. **Adding `official_settlement: false` governance disclaimers in manuscript prose (Neon §2.3, §9) — REJECTED:**
   - Conflicts with Jacky's instruction against excessive disclaimers while making zero official or `READY` claims. The manuscript makes no official Protocol v1.1 settlement or `READY` claim, and substantively explains the post-Week-1 pivot from the proposal's `U/P/I/C/E` setup and the `p = 1.000` non-attainment of the `10%` threshold on `multiple`.

3. **Expanding into prefix-cache dollar-billing calculations (`95.2%` cache hits), adding `Total tokens` columns to Tables 3–4, or reporting excluded interrupted-session partial bills (`142,121` tokens) as outcomes (Neon §6, §9) — REJECTED:**
   - Conflicts with locked study measurement governance (`RESEARCH_DOCUMENTATION.md` §3.1–§3.2) and Jacky's instruction that token use is exact succeeded-run tokens rather than cost (retaining only the concise §2 caveat that exact token reductions measure intrinsic prompt volume rather than proportional cached dollar spend, and leaving table schemas unmodified).

4. **Disclosing `B_valid = 7,499` zero-denominator bootstrap conditioning on `thinking-on | live_parallel | S vs U | Reasoning` in Table 3 (Neon §3) — REJECTED (inapplicable to displayed table):**
   - Verified in `#packet.datasets.component_token_vs_control`: `boot_draws_used = 7,499` applies only to a non-displayed reasoning case-bootstrap record. Table 3 displays only the exact `2^2 = 4` two-tailed sign-flip permutation `p = 0.500` on `Reasoning`, where all `4` permutations have invariant positive total `33 + 56 = 89 > 0`.

5. **Adding error bars directly onto Figure 1's bars (Neon §8, §9) — REJECTED:**
   - Locked input-token inference uses one-sided `95%` lower bootstrap bounds (`@ p=0.05`, down to `-71.5%` on `thinking-off | memory_rec_sum`) alongside one-sided sign-flip `0%` permutation `p`-values rather than symmetric two-sided intervals; plotting `-71.5%` whiskers would compress the `+2.1%–+4.5%` single-turn bars to illegibility, whereas Figure 1's caption and Tables 3–5 report exact `p`-values and bounds without visual distortion.
