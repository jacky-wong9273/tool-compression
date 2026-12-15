# Round 6 Fix Notes (`ROUND6_FIX_NOTES.md`)

- **Branch:** `agy/carbon-report-round6-2026-12-15`
- **Base Commit:** `23b90ab3a2ec2292e8666b997a32120f55d8d8e1` (parent `2d6fbdbd23d4cb233348e47d8c03809073fa4d50`)
- **Edited Manuscript:** `reporting/report/tool-compression-report.tex` and `reporting/report/tool-compression-report.pdf` (`12` pages)
- **Inputs Verified Against Committed Evidence (Unmodified):**
  - Jacky Wong's 15 December 2026 comments (`/workspace/tc-report-loop-2026-12-14/round6/JACKY_NEXT_ROUND_AUDIT_COMMENTS.md`)
  - Academia Round-6 audit of `23b90ab` (`/workspace/tc-report-loop-2026-12-14/round6/ACADEMIA_ROUND6_AUDIT.md`, `FURTHER_COMMENTS: yes`)
  - Neon xhigh Round-6 audit of `23b90ab` (`/workspace/tc-report-loop-2026-12-14/round6/NEON_ROUND6_AUDIT.md`, `FURTHER_COMMENTS: yes`)
  - Canonical evidence (`reporting/dashboard.html` `#packet`, SHA-256 `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`, and `studies/consolidated-2026-12-11/raw-data/`)

All seven tables (Tables 1–7) and all four plot series in Figure 1 remain 100% byte-identical in their numeric data cells and coordinates to `23b90ab` and `2d6fbdb` (`0` transcription errors, `0` table cell modifications). Offline integrity verification (`python3 reporting/reproduce_and_verify.py`) passes cleanly (`6,254` rows, `25,016` finished scoring slots, `0` unfinished slots, unchanged SHA-256 hashes), and no audit files, dashboard files, canonical CSVs, or other worktrees were modified.

---

## 1. Post-Edit Word Counts and PDF Page / Layout Verification

Word counts were measured using the deterministic LaTeX-stripped alphanumeric prose rules from `SHORTEN_NOTES.md` and `ROUND5_FIX_NOTES.md` (reporting both empty-command-strip and space-command-strip variants alongside raw whitespace-delimited LaTeX token counts):

| Section | Pre-Shortening (`ffbc1b3`) | Shortened Base (`2d6fbdb`) | Round-5 (`23b90ab`) | Round-6 Revision | Retained vs. `ffbc1b3` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Abstract** (`\begin{abstract}...\end{abstract}`, stripped words, `ROUND5` rule) | 489 | 259 | 255 | **255** | **52.1%** (-47.9%) |
| *Abstract (stripped words, space-delimited math operators)* | *490* | *261* | *256* | ***256*** | ***52.2%*** |
| *Abstract (raw whitespace tokens)* | *510* | *267* | *264* | ***264*** | ***51.8%*** |
| **Introduction and Motivations** (section body, stripped words) | 492 | 247 | 249 | **249** | **50.6%** (-49.4%) |
| *Introduction and Motivations (including 3-word heading, stripped)* | *495* | *250* | *252* | ***252*** | ***50.9%*** |
| *Introduction and Motivations (section body, raw whitespace tokens)* | *495* | *253* | *255* | ***255*** | ***51.5%*** |

- **PDF Page Count:** **`12` pages** (A4, `595.276 x 841.89 pts`), `0` LaTeX warnings, `0` undefined references, `0` overfull `\hbox` or `\vbox` boxes, and `0` `Underfull \hbox (badness 10000)` lines across the entire manuscript.
- **Rendered Page & Table Cutoff Check:** Visual inspection of all 12 rendered PNG pages (`150` DPI) confirms single-column title/author/abstract on Page 1, two-column main body from Section 1 through References, `1.45em` first-line indentation on the opening paragraph of every section, intact standing-constraint wordings (`"when catalogues expose $12$--$28$ candidate functions or trajectories span multiple turns"` in §1; `"while \texttt{finance} decreases by $10{,}276$"` in §4.3; no Conclusion section; no `All cases` row; no newly computed Benjamini–Hochberg family), and zero horizontal or vertical cutoff across all wide floats: Table 1 (Page 4), Figure 1 (Page 5), Tables 2 & 3 (Page 6), Table 4 (Page 7), Table 5 (Page 8), and Tables 6 & 7 (Page 10).

---

## 2. Jacky's Six Comments (Verified and Preserved)

Both Round-6 audits confirmed that all six of Jacky's 15 December 2026 comments were substantively met on `23b90ab` (subject to fixing the two newly introduced prose errors in §3 below). Each item was re-verified and kept intact:

1. **Comment 1 — Three $n < 30$ sets (`live_parallel` $n=2$, `live_relevance` $n=11$, `live_parallel_multiple` $n=24$) noted in Methodology before experiments as statistically insignificant / for exploratory purposes only, with subsequent paragraphs revised accordingly (Academia #1: Met; Neon §2 Item 1: Substantively met except for line 492 output count) — ACCEPTED & KEPT:**
   - *Evidence checked:* `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`, `reporting/dashboard.html` `#packet`, Table 1 (`\label{tab:sets}`), and §3.2 (`\label{sec:sets}`). Confirmed pre-experiment partitioning into 11 primary confirmatory sets ($n \ge 30$, $n = 155$–$1{,}053$) and 3 exploratory $n < 30$ sets (`live_parallel` $n=2$, `live_relevance` $n=11$, `live_parallel_multiple` $n=24$), muted table/figure styling, and consistent cross-references across the Abstract, §2, Table 1, Figure 1, §§4.1–4.4, and §5, with the line 492 output non-rejection count corrected in §3 #1 below.

2. **Comment 2 — Note in Methodology that `X` and `SX` apply only to the two memory sets (`memory_kv` and `memory_vector`), and revise subsequent paragraphs contextually (Academia #2 & Neon §2 Item 2: Met) — ACCEPTED & KEPT:**
   - *Evidence checked:* `xfire_summary_by_set.csv`, `xfire_strata_accuracy_tests.csv`, §3.1, and §3.4 (`\label{sec:x_scope}`). Preserved the pre-experiment deterministic static boundary scoping full-set `X`, `SX`, and four-arm multiplicative independence exclusively to `memory_kv` and `memory_vector` ($155/155$, $100\%$) alongside full disclosure of the sparse `1.2%–2.2%` (`28`-prompt) single-turn firing and zero-edit negative-control calibration across §§2, 3.1, 3.4, 4.1, 4.3, 4.4, and 5.

3. **Comment 3 — Abstract: focus on contribution; skip future works and limitations in the abstract (Academia #3: Met; Neon §2 Item 3: Met in structure/scope except for reversed `+11.9%` / `+42.8%` order) — ACCEPTED & KEPT:**
   - *Evidence checked:* Re-verified every number in the Abstract against `reporting/dashboard.html` `#packet` and canonical CSVs. Kept the contribution-focused framing (deterministic description-only editing framework + controlled $2 \times 2$ factorial evaluation), half-length compression (`255` / `256` stripped words, `52.1%–52.2%` of `ffbc1b3`), absence of future works and limitation caveats, and calibrated non-overclaiming language, while fixing the `memory_kv` / `memory_vector` input-increase ordering in §3 #2 below.

4. **Comment 4 — Consistent essay paragraphing and numbering conjunctions (Academia #4 & Neon §2 Item 4: Met) — ACCEPTED & KEPT:**
   - *Evidence checked:* Verified all five ordinal sequences (§2 `First`–`Fourth`, §3.2 `First`–`Third`, §4.1 Accuracy `First`–`Third`, §4.4 `First`–`Second`, and §5 Limitations `First`–`Fourth`) and content-scoped paragraph breaks across §§1–6 with zero bullet lists.

5. **Comment 5 — Empirical results: check that tables are not cut off midway in the PDF; split into several paragraphs (Academia #5 & Neon §2 Item 5: Met) — ACCEPTED & KEPT:**
   - *Evidence checked:* Visually inspected all 12 rendered PNG pages of the recompiled PDF. Confirmed all 28 content-scoped §4 analysis paragraphs and verified that Tables 1–7 and Figure 1 each sit wholly intact on a single page without horizontal or vertical clipping.

6. **Comment 6 — Git repo link: give full HTTP link (Academia #6 & Neon §2 Item 6: Met) — ACCEPTED & KEPT:**
   - *Evidence checked:* Confirmed `\url{https://github.com/jacky-wong9273/tool-compression}` renders on Page 1 (author block, line 66) and Page 3 (§3.1 Methodology, line 173).

---

## 3. Round-6 Audit Points Checked (Accepted vs. Rejected, with Disagreement Resolution)

1. **Polarity inversion in §4.1 Output Token Use, line 492: `"0 / 14 and 13 / 14 non-rejecting across all displayed rows"` (Flagged by both Academia p. 1 and Neon §1 #1, §4.1) — ACCEPTED:**
   - *Evidence checked:* `reporting/dashboard.html` `#packet` (`output_component_two_sided_vs_control`), `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`, Table 3 (`\label{tab:tests_on}`), and Table 4 (`\label{tab:tests_off}`). In `thinking-on` (Table 3), `0 / 11` primary sets (`0 / 33` component tests, $p \in [0.120, 0.984]$) and `0 / 3` exploratory sets (`0 / 9` component tests, $p \in [0.425, 1.000]$) reject equality—so `0 / 14` sets reject and **`14 / 14` sets are non-rejecting** (`42 / 42` component tests non-rejecting). In `thinking-off` (Table 4), `10 / 11` primary sets ($p \in [0.105, 0.993]$) and `3 / 3` exploratory sets ($p \in [0.328, 1.000]$) do not reject equality while `1 / 11` (`multiple`, $16{,}808 \to 16{,}685$, $-123$ tokens, $p = 0.047$) rejects equality—so **`13 / 14` sets are non-rejecting**. Attaching `non-rejecting` to `0 / 14` in `23b90ab` inverted the `thinking-on` count.
   - *Fix:* Changed `$0 / 14$ and $13 / 14$ non-rejecting across all displayed rows` to `$14 / 14$ and $13 / 14$ non-rejecting across all displayed rows` (matching Table 3, Table 4, the Abstract, and the parallel phrasing in §4.1 Task Accuracy on line 498).

2. **Reversed set-to-value pairing order in Abstract, line 79: `"On memory_kv and memory_vector, X vs U yields ... (+11.9% and +42.8% input ...)"` (Audit difference: Flagged by Neon §1 #2 & §4.2; not flagged by Academia p. 1) — ACCEPTED:**
   - *Audit disagreement / difference recorded:* Academia checked that the retained magnitudes `+11.9%` and `+42.8%` appear in the committed results (`ACADEMIA_ROUND6_AUDIT.md`, line 13) and did not flag their order relative to `"On memory_kv and memory_vector"`. Neon noted that replacing `2d6fbdb`'s ascending range (`$+11.9\%$--$+42.8\%$ input`) with `and` directly after `"On \texttt{memory\_kv} and \texttt{memory\_vector}"` pairs `+11.9%` with `memory_kv` and `+42.8%` with `memory_vector`—the reverse of the committed data.
   - *Evidence checked:* `reporting/dashboard.html` `#packet` (`component_token_vs_control`), `per_case_token_components.csv` (re-verified with the locked `SEED = 20261204` length-prefixed SHA-256 two-sided paired sign-flip test at $B = 10{,}000$), Table 4 (lines 420 and 424), Table 6 (lines 547 and 553), and §4.3 (line 601). Confirmed that in `thinking-off`, `X vs U` increases `memory_kv` input tokens by **`+42.8%`** ($853{,}479 \to 1{,}218{,}547$, $+365{,}068$ tokens, Table 4 point save $-42.8\%$, two-sided $p < 0.0001$) and increases `memory_vector` input tokens by **`+11.9%`** ($617{,}841 \to 691{,}080$, $+73{,}239$ tokens, Table 4 point save $-11.9\%$, two-sided $p = 0.0407 \approx 0.041$).
   - *Fix:* Reordered `$+11.9\%$ and $+42.8\%$ input` to `$+42.8\%$ and $+11.9\%$ input` in line 79 so the values match the exact order of `On \texttt{memory\_kv} and \texttt{memory\_vector}` and §4.3 without adding a single word to the Abstract.

3. **Optional polish — Denominator clarity on `"2 / 28 displayed cells"` in §4.1 Output Token Use, line 492 (Neon §4.3 #1) — ACCEPTED:**
   - *Evidence checked:* Table 4 (`\label{tab:tests_off}`) displays 14 `S vs U` set rows (`11` primary + `3` exploratory) $\times$ 2 defined non-`NA` output columns (`Out_excl p` and `Cons. p`, with `Reas. p` masked `NA` because control `Reasoning` $= 0$), yielding $14 \times 2 = 28$ displayed `S vs U` output cells (distinct from $11 \times 2 = 22$ primary cells and $18 \times 2 = 36$ total Table 4 output cells including `X vs U` and `SX vs U`), of which the `2` cells on `multiple` reject at $p = 0.047$.
   - *Fix:* Clarified `$2 / 28$ displayed cells` to `$2 / 28$ displayed \texttt{S vs U} output cells`, preserving the verified `2 / 28` ratio while making its denominator self-explanatory.

4. **Optional polish — Two `Underfull \hbox (badness 10000)` lines at lines 107–109 and 445–446 (Neon §4.3 #2) — ACCEPTED:**
   - *Evidence checked:* Inspected the `pdflatex` `.log` on `23b90ab` and visually checked Page 2 (col. 1, below Equation 1) and Page 6 (col. 2, bottom paragraph). Confirmed `Underfull \hbox (badness 10000)` at lines 107–109 (because unhyphenated `\texttt{thinking-off}` pushed to the next line after `In`) and lines 445–446 (because TeX suppressed automatic hyphenation of `comprising` immediately after the em-dash in `cohort---comprising`).
   - *Fix:* Replaced `"In \texttt{thinking-off},"` with `"Under the \texttt{thinking-off} regime,"` on line 108 and added a discretionary hyphen `cohort---com\-prising` on line 445. Recompilation confirms `0` `badness 10000` boxes, `0` overfull boxes, and `0` warnings across all 12 pages without changing any number or shifting any table.

5. **Carryover observation on `"cutting its 5-tool descriptions by -49.1% (1,382 -> 704 chars)"` in §4.2, line 516 (Neon §4.3 #3) — REJECTED / LEFT UNCHANGED:**
   - *Evidence checked:* Table 1 (`Desc. Chars U -> S (Delta%)`: `1,382 -> 704 (-49.1%)`).
   - *Reason:* As noted in `ROUND4_FIX_NOTES.md`, `ROUND5_FIX_NOTES.md`, and Neon §4.3 #3, the parenthetical arrow (`1,382 -> 704 chars`) makes the direction unambiguous and matches Table 1's `-49.1%` delta column. Left unchanged per instructions.

6. **Non-blocking observation on narrative transitions (`"beginning with"` / `"A second direction"`) in §6 Future Works (Academia p. 2, #4) — REJECTED / LEFT UNCHANGED:**
   - *Evidence checked:* §6 (`Future Works`, lines 625–629).
   - *Reason:* Both Academia and Neon marked Jacky's Comment 4 (`Consistent essay paragraphing and numbering conjunctions`) as Met; unlike the ordinal `First`–`Fourth` sequences in §§2, 3.2, 4.1, 4.4, and 5, §6 uses natural prose transitions across two content-scoped paragraphs. Left unchanged to preserve the verified 12-page layout without unnecessary edits.
