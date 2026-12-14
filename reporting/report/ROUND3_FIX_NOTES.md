# Round 3 Fix Notes (`ROUND3_FIX_NOTES.md`)

- **Branch:** `agy/carbon-report-round3-2026-12-15`
- **Base Commit:** `60900705186a3ca7580b089c131d33cf83f9c692`
- **Target Manuscript:** `reporting/report/tool-compression-report.tex` and `reporting/report/tool-compression-report.pdf` (`12` pages)
- **Round-2 Audits Verified Against Committed Evidence (Unmodified):**
  - Academia Round-2 audit of `6090070` (`/workspace/tc-report-loop-2026-12-14/round2/ACADEMIA_ROUND2_AUDIT.md`, `FURTHER_COMMENTS: no`)
  - Neon xhigh Round-2 audit of `6090070` (`/workspace/tc-report-loop-2026-12-14/round2/NEON_ROUND2_AUDIT.md`, `FURTHER_COMMENTS: yes`)

All Round-1 and Round-2 corrections verified by both audits were preserved intact. All seven tables (Tables 1–7) and Figure 1 remain unmodified (`0` transcription errors against `reporting/dashboard.html` `#packet`, SHA-256 `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`, and the canonical per-case CSVs in `studies/consolidated-2026-12-11/raw-data/`). Offline integrity verification (`python3 reporting/reproduce_and_verify.py`) passes with zero modifications to dashboard or data files.

---

## 1. Neon Round-2 Audit Points

### Substantive Sign and Numerical Prose Fixes

1. **Within-sentence sign-convention flip on `thinking-on` `X vs U` input shifts (§4.3, line 556; Neon §2.1) — ACCEPTED:**
   - *Evidence checked:* `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`, `reporting/dashboard.html` `#packet` (`component_token_vs_control`, `both_finished`, `n = 155`), Table 3, Table 4, and Table 6:
     - `thinking-on | memory_kv | Input`: `U = 1,747,994 -> X = 1,797,762` (`X - U = +49,768`), corresponding to a **`+2.85%` (`+2.8%`) consumption increase** and a **`-2.85%` (`-2.8%`) point save** (two-sided paired sign-flip `p = 0.6937`, rounded `0.694`; one-tailed `0%` `p = 0.656`).
     - `thinking-on | memory_vector | Input`: `U = 1,992,829 -> X = 1,375,615` (`X - U = -617,214`), corresponding to a **`-30.97%` (`-31.0%`) consumption decrease** and a **`+30.97%` (`+31.0%`) point save** (two-sided paired sign-flip `p = 0.5441`, rounded `0.544`; one-tailed `0%` `p = 0.274`).
     - `thinking-off | memory_kv | Input`: `U = 853,479 -> X = 1,218,547` (`X - U = +365,068`, `+42.77%` [`+42.8%`] consumption increase; `-42.8%` point save; two-sided `p < 0.0001`).
     - `thinking-off | memory_vector | Input`: `U = 617,841 -> X = 691,080` (`X - U = +73,239`, `+11.85%` [`+11.9%`] consumption increase; `-11.9%` point save; two-sided `p = 0.0407` [`0.041`]).
   - *Fix:* Unified the within-sentence sign convention in §4.3 so both clauses state consumption-change signs as the primary figures alongside explicit bracketed/parenthetical `point save` values matching Tables 3 and 4: `"Whereas thinking-on input-token consumption changes are non-significant (+2.8% [-2.8% point save] on memory_kv, two-sided sign-flip p = 0.694; -31.0% [+31.0% point save] on memory_vector, two-sided p = 0.544)..."`.

2. **Double-negative sign inversion on `memory_rec_sum` Turn-0 Step-0 prompt tokens (§4.2, line 477; Neon §2.2) — ACCEPTED:**
   - *Evidence checked:* `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` (`memory_rec_sum`, `n = 155`) and Table 1:
     - `thinking-on`: `sum(P_{0,U}) = 474,217`, `sum(P_{0,S}) = 501,007`, so `mean(P_{0,S} - P_{0,U}) = +26,790 / 155 = +172.8387` (**`+173` tokens higher under `S`**) and `Delta P_0 = mean(P_{0,U} - P_{0,S}) = -172.8387` (`-173` in Table 1). Domain-level `P_{0,S} - P_{0,U}` deltas have exact zero within-domain variance across all queries (`customer -217`, `finance -203`, `healthcare +1,335`, `notetaker +176`, `student +12`).
     - `thinking-off`: `sum(P_{0,U}) = 582,272`, `sum(P_{0,S}) = 676,747`, so `mean(P_{0,S} - P_{0,U}) = +94,475 / 155 = +609.5161` (**`+610` tokens higher under `S`**) and `Delta P_0 = mean(P_{0,U} - P_{0,S}) = -609.5161` (`-610` in Table 1). Domain-level `P_{0,S} - P_{0,U}` deltas likewise have exact zero within-domain variance (`customer +790`, `finance +741`, `healthcare +56`, `notetaker -146`, `student +1,090`).
   - *Fix:* Corrected `-173` and `-610` to `+173` and `+610` tokens higher under `S` than under `U` in §4.2, cross-referencing `Delta P_0 = P_{0,U} - P_{0,S} = -173` and `-610` in Table 1 and specifying exact zero within-domain Step-0 delta variance across queries.

3. **Two integer double-rounding errors on `memory_rec_sum` mean Turn-0 Step-0 prompt sizes (§4.1, line 467; Neon §2.3) — ACCEPTED:**
   - *Evidence checked:* `per_case_step0_pre_payload_tokens.csv` (`memory_rec_sum`, `n = 155` per mode):
     - `thinking-on | U`: `474,217 / 155 = 3,059.464516` -> **`3,059`** (previously `3,060`).
     - `thinking-on | X`: `533,082 / 155 = 3,439.238710` -> `3,439` (unchanged).
     - `thinking-on | S`: `501,007 / 155 = 3,232.303226` -> `3,232` (unchanged; `3,232 - 3,059 = +173`, matching §4.2 and Table 1).
     - `thinking-on | SX`: `472,702 / 155 = 3,049.690323` -> `3,050` (unchanged).
     - `thinking-off | U`: `582,272 / 155 = 3,756.593548` -> `3,757` (unchanged).
     - `thinking-off | X`: `612,172 / 155 = 3,949.496774` -> **`3,949`** (previously `3,950`).
     - `thinking-off | S`: `676,747 / 155 = 4,366.109677` -> `4,366` (unchanged).
     - `thinking-off | SX`: `868,107 / 155 = 5,600.690323` -> `5,601` (unchanged).
   - *Fix:* Updated `thinking-on` `U` from `3,060` to `3,059` and `thinking-off` `X` from `3,950` to `3,949` in §4.1.

4. **Paired 95% Wald CI rounding on `thinking-on | live_irrelevance | S vs U` (§4.1, line 469; Neon §2.4) — ACCEPTED:**
   - *Evidence checked:* `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` across all 28 `S vs U` set-by-mode cells. On `thinking-on | live_irrelevance | S vs U` (`n = 372`), `S` scores `281/372` (`75.5%`) versus `U` `285/372` (`76.6%`), with discordant counts `+4/-8` (`Delta = -4 / 372 = -1.075269 pp`). Under the manuscript's MLE paired Wald formula (`Delta +/- z_{0.975} * sqrt(((b + c) - (b - c)^2 / n) / n^2)`, `SE = 0.929540 pp`), the 95% CI is `[-2.89713, +0.74660] pp` (`[-2.89717, +0.74663] pp` at `z = 1.96`; `[-2.89959, +0.74905] pp` with unbiased `n(n - 1)` denominator), which rounds to **`[-2.9, +0.7] pp`** under all variants. Re-checking all other 11 paired 95% Wald CIs reported in §4.1 confirmed exact 0.1-pp agreement.
   - *Fix:* Updated `[-2.9, +0.8]` pp to `[-2.9, +0.7]` pp for `thinking-on | live_irrelevance` in §4.1.

### Minor Polish and Non-Manuscript Notes

5. **Antecedent polish on `memory_rec_sum` zero-edit swings following `thinking-off | X vs U` (`+2.6 pp`) (§4.1, line 467; Neon §2.5) — ACCEPTED:**
   - *Evidence checked:* `per_case_accuracy_tokens.csv` (`memory_rec_sum`, `n = 155`): the three nominally significant zero-edit contrasts are `thinking-on | X vs U` (`-11.6 pp`, `p = 0.0014`), `thinking-on | SX vs S` (`-8.4 pp`, `p = 0.019`), and `thinking-off | SX vs S` (`+8.4 pp`, `p = 0.029`), whereas the fourth contrast (`thinking-off | X vs U`, `+2.6 pp`, `p = 0.503`) has `2.6 pp` magnitude rather than `8.4–11.6 pp`.
   - *Fix:* Clarified the subject phrase to `"These three nominally significant zero-edit swings (-11.6, -8.4, and +8.4 pp)"` while keeping verbatim the causal wording (`"are consistent with upstream prerequisite-state drift compounded by unshared single-replicate trajectory variance, precluding isolated causal attribution of a -10.3 pp per-case shift on a stateful memory set"`).

6. **Historical `ROUND2_FIX_NOTES.md` Abstract word-count note and `tool_compression.clean_start` repository provenance note (Neon §2.5 & §3) — REJECTED (for manuscript expansion):**
   - *Evidence checked:* As Neon notes, neither observation is a defect in `tool-compression-report.tex` (the manuscript makes no inaccurate claim about `src/tool_compression/` file layout, and `ROUND2_FIX_NOTES.md` is historical round-2 audit documentation). No manuscript expansion was added for either item.

---

## 2. Academia Round-2 Audit Points (`FURTHER_COMMENTS: no`)

1. **Awkward verb `"reaches"` before `"Benjamini–Hochberg q = 0.968"` in the Abstract (line 78) — ACCEPTED (single-word polish):**
   - *Evidence checked:* `reporting/dashboard.html` `#packet` (`accuracy_vs_control`, `both_finished`, 36 unmasked vs-control tests): `thinking-off | memory_kv | S vs U` has unadjusted `p = 0.029305` (rank 1 of 36), and step-up Benjamini–Hochberg adjustment (`q_{(1)} = min_{j >= 1} (36 / j) p_{(j)}`, bound by rank-3 `thinking-off | memory_kv | X vs U` at `(36 / 3) * 0.080690 = 0.968286`) yields `q = 0.968`.
   - *Fix:* Replaced the single verb `"reaches"` with `"yields"` (`"yields Benjamini–Hochberg q = 0.968"`), matching the phrasing already used in §4.1 (line 467) while leaving the claim, numbers, and Abstract layout unchanged.
