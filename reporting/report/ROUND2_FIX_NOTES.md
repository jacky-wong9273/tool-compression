# Round 2 Fix Notes (`ROUND2_FIX_NOTES.md`)

- **Branch:** `agy/carbon-report-round2-2026-12-15`
- **Base Commit:** `88e0d168207e1ffadde28242a3d13b2991cad2cc`
- **Target Manuscript:** `reporting/report/tool-compression-report.tex` and `reporting/report/tool-compression-report.pdf` (`12` pages)
- **Round-1 Audits Verified Against Committed Evidence (Unmodified):**
  - Academia Round-1 audit of `88e0d16` (`/workspace/tc-report-loop-2026-12-14/round1/ACADEMIA_ROUND1_AUDIT.md`)
  - Neon xhigh Round-1 audit of `88e0d16` (`/workspace/tc-report-loop-2026-12-14/round1/NEON_ROUND1_AUDIT.md`)

All earlier Round-1 corrections verified by both audits were preserved intact. All seven tables and Figure 1 remain unmodified (`0` transcription errors against `reporting/dashboard.html` `#packet`, SHA-256 `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`, and the canonical per-case CSVs in `studies/consolidated-2026-12-11/raw-data/`). Offline integrity verification (`python3 reporting/reproduce_and_verify.py`) passes with zero changes to dashboard or data files.

---

## 1. Academia Round-1 Audit Points

1. **Over-attribution of `memory_rec_sum` zero-edit accuracy swings to prerequisite drift "alone" (§4.1) — ACCEPTED:**
   - *Evidence checked:* `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`, `per_case_step0_pre_payload_tokens.csv`, and `studies/consolidated-2026-12-11/retry-score-2026-12-11/inputs/retry39-live/run.json`. All four arms queried the live endpoint independently without identical-request response sharing or a control `U` null replicate (`replicate_u: false`), producing `18.5%–26.5%` (`thinking-on`) and `7.5%–15.0%` (`thinking-off`) binary correctness discordance on unedited `multi_turn_*` `U vs X` pairs, and `38` of the `39` `retry39-live` `thinking-off` slots (`11 December 2026` vs. `3 December 2026` baseline) belonged to `U | memory_rec_sum | customer` (`8` prerequisites + `30` scoring queries). Those unshared trajectory and retry-timing factors are not experimentally separated from Turn-0 Step-0 prerequisite-snapshot drift (`thinking-on` mean `P0`: `U 3,060`, `X 3,439`, `S 3,232`, `SX 3,050`; `thinking-off` mean `P0`: `U 3,757`, `X 3,950`, `S 4,366`, `SX 5,601`).
   - *Fix:* Removed `"caused"` and `"alone"` in §4.1 (`Task Accuracy Comparison Against Control`) and matched the Abstract's causal limit, stating that the zero-edit swings (`-11.6` to `+8.4` pp; `8.4–11.6` pp in magnitude) are consistent with upstream prerequisite-state drift compounded by unshared single-replicate trajectory variance (and noting the eight-day `retry39-live` pass on `thinking-off` `U`'s `customer` domain).

2. **Rounding of paired 95% Wald CI on `thinking-on | memory_kv | S vs U` (`[-10.3, +3.8]` vs. `[-10.2, +3.8]` pp, §4.1) — ACCEPTED:**
   - *Evidence checked:* `per_case_accuracy_tokens.csv`. On `thinking-on | memory_kv | S vs U` (`n = 155`), discordant counts are `+13/-18` (`115` vs. `120` correct, `Delta = -5/155 = -3.2258 pp`). Cross-checking all other paired 95% CIs in §4.1 (`[-18.9, -1.7]` on `thinking-off | memory_kv`, `-22.4` on `thinking-on | live_parallel_multiple`, `-26.1` on `thinking-off | live_relevance`) confirms the manuscript uses the standard MLE paired Wald interval `Delta +/- z_{0.975} * sqrt(((b + c) - (b - c)^2 / n) / n^2)`. For `+13/-18` at `n = 155`, `SE = 3.5828 pp`, giving `[-10.2479, +3.7963] pp` (`[-10.2480, +3.7964] pp` under literal `z = 1.96`), which rounds to `[-10.2, +3.8] pp`.
   - *Fix:* Updated `[-10.3, +3.8]` pp to `[-10.2, +3.8]` pp in §4.1.

---

## 2. Neon Round-1 Audit Points

### Substantive Points

1. **Misclassification of `SX vs U` on `memory_rec_sum` as a zero-edit negative-control contrast (`+/-8.4 to +/-11.6 pp`) in Abstract, §4.1, and §4.3 (Neon §2.1) — ACCEPTED:**
   - *Evidence checked:* `per_case_accuracy_tokens.csv`. On `memory_rec_sum` (`n = 155` in each thinking mode), `x_cue_present == 0`, `x_fired == 0`, `sx_x_fired == 0`, `x_vs_u_turns_changed == 0`, and `sx_vs_s_turns_changed == 0` across all `155` cases, whereas `s_changed == 1` and `s_vs_u_turns_changed == 1` on `155/155` cases (`S` cuts description characters by `-49.1%`, `1,382 -> 704` chars). Therefore, only `X vs U` and `SX vs S` are zero-edit contrasts; `SX vs U` compares `S`-compressed descriptions against unmodified `U` (`thinking-on`: `110` vs. `124/155`, `-9.0 pp`, `p = 0.029`; `thinking-off`: `119` vs. `101/155`, `+11.6 pp`, `p = 0.0014`). Across the four true zero-edit contrasts on `memory_rec_sum`, `3/4` reject nominal per-case McNemar at `alpha = 0.05`:
     - `thinking-on  | X vs U`: `106` vs. `124/155` (`68.4%` vs. `80.0%`), **`-11.6 pp`** (`+6/-24`, `p = 0.0014`)
     - `thinking-on  | SX vs S`: `110` vs. `123/155` (`71.0%` vs. `79.4%`), **`-8.4 pp`** (`+7/-20`, `p = 0.019`)
     - `thinking-off | SX vs S`: `119` vs. `106/155` (`76.8%` vs. `68.4%`), **`+8.4 pp`** (`+22/-9`, `p = 0.029`)
     - `thinking-off | X vs U`: `105` vs. `101/155` (`67.7%` vs. `65.2%`), **`+2.6 pp`** (`+12/-8`, `p = 0.503`, non-significant)
   - *Fix:* Removed `SX vs U` from the zero-edit contrast list, reported the exact zero-edit divergences (`-11.6`, `-8.4`, and `+8.4` pp; `-11.6` to `+8.4` pp, `8.4–11.6` pp magnitude) across the Abstract, §4.1, and §4.3, and specified `X vs U` and `SX vs S` in §5.

2. **Symmetric five-domain cluster calibration and `student`-domain concentration on `thinking-off` `X vs U` (and `SX vs U`) token shifts in Abstract, §4.1, and §4.3 (Neon §2.2) — ACCEPTED:**
   - *Evidence checked:* `per_case_token_components.csv`, `per_case_step0_pre_payload_tokens.csv`, `per_case_accuracy_tokens.csv`, and `reporting/dashboard.html` `#packet`. Domain-level sums (`customer`, `finance`, `healthcare`, `notetaker`, `student`) and exact `2^5 = 32` cluster sign-flip `p`-values recompute as follows:
     - `thinking-off | memory_kv | X vs U | Input`: net `+365,068` (`+42.8%`, per-case two-sided `p < 0.0001`); domain deltas `[+45,413, -10,276, +7,434, +23,316, +299,181]`; `student` accounts for **`82.0%`** (`299,181 / 365,068`, mean bills `1.56 -> 2.94`), `finance` reverses sign (`-10,276`), exact two-sided cluster `p = 6/32 = 0.188`.
     - `thinking-off | memory_kv | X vs U | Cons. Out`: net `+7,963` (`+32.2%`, per-case two-sided `p < 0.0001`); domain deltas `[+1,008, +140, -438, -208, +7,461]`; `student` accounts for **`93.7%`** (`7,461 / 7,963`), `healthcare` and `notetaker` reverse sign, exact two-sided cluster `p = 14/32 = 0.438`.
     - `thinking-off | memory_vector | X vs U | Input`: net `+73,239` (`+11.9%`, per-case two-sided `p = 0.041`); domain deltas `[+11,826, -20,832, -8,498, +6,533, +84,210]`; `student` accounts for **`115.0%`** (`84,210 / 73,239`, despite `P0_X - P0_U = -18.0` tokens at Turn 0 Step 0 in `student`), while the other four domains (`105` cases) net-save `10,971` tokens (`finance` `-20,832`, `healthcare` `-8,498`), exact two-sided cluster `p = 22/32 = 0.688`.
     - `thinking-off | memory_vector | SX vs U | Input`: net `-125,195` (`+20.3%` save, per-case one-sided `0% p < 0.0001`, `10% p = 0.005`); domain deltas `[+1,208, -40,692, -18,772, -8,782, -58,157]` (`4/5` domains save, `customer` increases by `+1,208`), exact one-sided cluster `p = 2/32 = 0.0625` (contrasting with `S vs U`'s `5/5` domains saving at one-sided cluster `p = 1/32 = 0.031`).
     - `thinking-off | memory_kv | SX vs U | Cons. Out`: net `+5,983` (`+24.2%`, per-case two-sided `p = 0.0004`); domain deltas `[+413, +2,520, +1,297, +243, +1,510]` (`5/5` domains positive), reaching the exact two-sided cluster floor `p = 2/32 = 0.0625`.
   - *Fix:* Added concise five-domain cluster and `student`-share calibration to the Abstract, §4.1 (`memory_vector` `SX vs U` one-tailed cluster `p = 2/32 = 0.0625`), and §4.3 (`X vs U` and `SX vs U` token analysis) without adding columns or altering locked tables.

3. **Arithmetic minimum floor (`2 / 2^5 = 0.0625 > 0.05`) on exact two-sided five-domain cluster sign-flip tests in Abstract, §2, §4.1, §4.3, and §5 (Neon §2.3) — ACCEPTED:**
   - *Evidence checked:* Exact `2^5 = 32` sign-flip enumeration on `N = 5` clusters. For any non-zero five-cluster sum, both `(+1,+1,+1,+1,+1)` and `(-1,-1,-1,-1,-1)` attain `|sum s_g d_g| = |sum d_g|`, so exact two-sided `p >= 2/32 = 0.0625 > 0.05` identically (whereas one-tailed cluster testing has minimum `1/32 = 0.03125 < 0.05`). Also verified `thinking-off | memory_kv` domain accuracy differences for `S vs X` (`[-4, -1, +6, -11, -18]`, `+24.0 pp` in `healthcare`, two-sided cluster `p = 10/32 = 0.3125`, rounded `0.313`) alongside `S vs SX` (`[+3, -10, -1, -8, -11]`, `+10.0 pp` in `customer`, two-sided cluster `p = 6/32 = 0.1875`, rounded `0.188`) and `S vs U` (`[-3, -2, +4, -9, -6]`, `+16.0 pp` in `healthcare`, `p = 8/32 = 0.250`).
   - *Fix:* Disclosed the `1/32 = 0.03125` one-tailed and `2/32 = 0.0625 > 0.05` two-tailed cluster floors in §2 and replaced `"does not survive ... five-domain cluster sign-flip testing"` phrasing in the Abstract, §4.1, §4.3, and §5 with precise statements noting that observed `p`-values (`0.250`, `0.313`, `0.188`, `0.188–0.688`) sit above the `0.0625` two-sided floor due to cross-domain sign reversals.

### Moderate Points

4. **Narrowing Week-1 TSCG `compressDescriptions` scope in §3.1 (and §5) (Neon §2.4.1) — ACCEPTED:**
   - *Evidence checked:* `evidence/WEEK1_EVIDENCE_PACKET.md` (lines `53–58`, `182–201`) and `evidence/week1_arm_e.json`. Week 1 evaluated TSCG (`@tscg/core` `1.4.3`, commit `dfcba63d`, `SDM stripFiller`) only across `840` single-turn records in three categories: `multiple` (`n = 200`, `0.4713%` `o200k_base` / `0.3408%` `cl100k_base`), `simple_python` (`n = 400`, `0.4730%` / `0.4010%`), and `irrelevance` (`n = 240`, `0.5602%` / `0.4346%`). Multi-turn and memory suites were not evaluated locally or live with TSCG.
   - *Fix:* Updated §3.1 to report all three Week-1 single-turn categories (`0.47%` on `multiple` and `simple_python`, `0.56%` on `irrelevance` `o200k_base`; `0.34%–0.43%` `cl100k_base`) and note that local or live TSCG evaluation was not extended to the expanded multi-turn and memory cohorts; narrowed §5 correspondingly to `"characterized only locally on three Week-1 single-turn categories"`.

5. **Calibrating non-memory zero-edit two-sided sign-flip token differences (`p` down to `0.0004`, not merely "borderline hits near `p = 0.05`") in §3.1 and §4.1 (Neon §2.4.2) — ACCEPTED:**
   - *Evidence checked:* `per_case_token_components.csv` and `per_case_accuracy_tokens.csv` strictly on `x_cue_present == 0` non-memory prompts. Under two-sided paired sign-flip testing, unedited arm pairs reach `p = 0.00035` (`~0.0004` at `B = 10^6`; `0.0007–0.0009` under `SEED = 20261204` at `B = 10,000`, and `p = 0.00019` across the `199` non-retried cases) on `thinking-off | multi_turn_miss_func | SX vs S` output (`-13,279` tokens, `-4.81%`), `p = 0.0041` (`0.0031–0.0054` at `B = 10,000`) on `thinking-on | multi_turn_base | SX vs S` input (`+485,193` tokens, `+5.16%`), `p = 0.016` on `thinking-off | multi_turn_miss_func | SX vs S` input (`-3.79%`), `p = 0.024` across the `364` unedited single-turn `thinking-off | live_irrelevance | X vs U` prompts on output (`-2,330` tokens, `-5.26%`), and `p = 0.034` on `thinking-on | multi_turn_miss_param | SX vs S` output (`+7.05%`).
   - *Fix:* Replaced `"occasional nominal ... (p < 0.05)"` in §3.1 and `"borderline hits near p = 0.05"` in §4.1 with the exact verified range (`p = 0.024` on unedited single-turn `live_irrelevance` and down to `p < 0.001` [`p = 0.0004`] on multi-turn `SX vs S`).

### Minor Points

6. **Inconsistent `p = 0.0001` vs. `p < 0.0001` formatting where `p` is strictly `< 0.0001` in §4.3 (Neon §2.5.1) — ACCEPTED:**
   - *Evidence checked:* `reporting/TECHNICAL_DOCUMENTATION.md` §6.4 (`p < 0.0001` displays `<0.0001`), `reporting/dashboard.html` `#packet`, and `per_case_accuracy_tokens.csv`. On `thinking-off | memory_kv | S vs SX` (`+10/-37`, `m = 47`), exact two-tailed binomial McNemar is `0.0000984888 < 0.0001`. On `thinking-off | memory_kv | X vs U | Input`, `#packet` records `perm_two_sided_exceed_count = 0` out of `10,000` draws (`p_perm_two_sided = 1 / 10,001 = 0.00009999 < 0.0001`), identical to `Output` (`0 / 10,000`, `p < 0.0001`). Checked all other `0.0001` occurrences in `tool-compression-report.tex` and confirmed no other mismatches exist.
   - *Fix:* Updated both values in §4.3 from `p = 0.0001` to `p < 0.0001`.

7. **Repository provenance note regarding `tool_compression.clean_start` absence from `src/tool_compression/` (Neon §2.5.2) — REJECTED (for manuscript expansion; documented here as repository provenance):**
   - *Evidence checked:* Inspected `src/tool_compression/` (contains the Week-1 characterization and evaluation package modules, without `clean_start`), `studies/consolidated-2026-12-11/retry-score-2026-12-11/inputs/retry39-live/run.json` (records `"study": "clean-start-usx"` and `"editor_rules": {"S": "s-rules-2026-11-27", "X": "x-rules-2026-11-27"}`), `reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md` §2.2, and all lines of `reporting/report/tool-compression-report.tex`.
   - *Reason:* As Neon notes, `tool-compression-report.tex` makes no false claim that `tool_compression.clean_start` source files reside in `src/tool_compression/`. Expanding the academic paper into a repository file-tree provenance discussion is outside report scope when no manuscript sentence is inaccurate.

8. **Tightening Abstract length while retaining one-column layout and all substantive caveats (Neon §2.5.3) — ACCEPTED:**
   - *Evidence checked:* Inspected rendered `page-01.png` and word count of the Abstract (`~500` words vs. `~569` words in `88e0d16`, even after adding the five-domain cluster `0.0625` floor and `82%–115%` `student`-domain `X vs U` token calibration).
   - *Fix:* Tightened redundant phrasing in the Abstract while preserving the full-width one-column layout and retaining every required caveat and statistical calibration.
