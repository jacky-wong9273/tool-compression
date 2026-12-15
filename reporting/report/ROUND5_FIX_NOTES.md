# Round 5 Fix Notes (`ROUND5_FIX_NOTES.md`)

- **Branch:** `agy/carbon-report-round5-2026-12-15`
- **Base Commit:** `2d6fbdbd23d4cb233348e47d8c03809073fa4d50` (parent `ffbc1b3ea6762b74c4fa3cbee5e2a85680b24f73`)
- **Edited Manuscript:** `reporting/report/tool-compression-report.tex` and `reporting/report/tool-compression-report.pdf` (`12` pages)
- **Inputs Verified Against Committed Evidence (Unmodified):**
  - Jacky Wong's 15 December 2026 comments (`/workspace/tc-report-loop-2026-12-14/shorten/JACKY_NEXT_ROUND_AUDIT_COMMENTS.md`)
  - Academia Round-5 audit of `2d6fbdb` (`/workspace/tc-report-loop-2026-12-14/round5/ACADEMIA_ROUND5_AUDIT.md`, `FURTHER_COMMENTS: yes`)
  - Neon xhigh Round-5 audit of `2d6fbdb` (`/workspace/tc-report-loop-2026-12-14/round5/NEON_ROUND5_AUDIT.md`, `FURTHER_COMMENTS: yes`)
  - Canonical evidence (`reporting/dashboard.html` `#packet`, SHA-256 `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`, and `studies/consolidated-2026-12-11/raw-data/`)

All seven tables (Tables 1–7) and all four plot series in Figure 1 remain 100% byte-identical in their numeric data cells and coordinates to `2d6fbdb` (`0` transcription errors). Offline integrity verification (`python3 reporting/reproduce_and_verify.py`) passes cleanly with zero modifications to dashboard, raw-data, or audit files.

---

## 1. Post-Edit Word Counts and PDF Page / Layout Verification

Word counts were measured using the deterministic LaTeX-stripped alphanumeric prose rule established in `SHORTEN_NOTES.md` (with raw whitespace-delimited LaTeX token counts cross-checked alongside):

| Section | Pre-Shortening (`ffbc1b3`) | Shortened Base (`2d6fbdb`) | Round-5 Revision | Retained vs. `ffbc1b3` |
| :--- | ---: | ---: | ---: | ---: |
| **Abstract** (`\begin{abstract}...\end{abstract}`, stripped words) | 489 | 259 | **255** | **52.1%** (-47.9%) |
| *Abstract (raw whitespace tokens)* | *510* | *267* | *264* | *51.8%* |
| **Introduction and Motivations** (section body, stripped words) | 492 | 247 | **249** | **50.6%** (-49.4%) |
| *Introduction and Motivations (including 3-word heading, stripped)* | *495* | *250* | *252* | *50.9%* |
| *Introduction and Motivations (section body, raw whitespace tokens)* | *495* | *253* | *255* | *51.5%* |

- **PDF Page Count:** **`12` pages** (A4, `595.276 x 841.89 pts`), `0` LaTeX warnings, `0` undefined references, and `0` overfull `\hbox` or `\vbox` boxes.
- **Rendered Page & Table Cutoff Check:** Visual inspection of all 12 rendered pages confirms single-column title/author/abstract on Page 1, two-column body from Section 1 through References, first-line indentation (`1.45em`) on the first paragraph of every section, and zero horizontal or vertical cutoff across all wide floats: Table 1 (Page 4), Figure 1 (Page 5), Tables 2 & 3 (Page 6), Table 4 (Page 7), Table 5 (Page 8), and Tables 6 & 7 (Page 10).

---

## 2. Jacky's Six Comments (with Audit Disagreement Resolution)

1. **Comment 1 — Three $n < 30$ sets (`live_parallel` $n=2$, `live_relevance` $n=11$, `live_parallel_multiple` $n=24$) noted in Methodology before experiments as statistically insignificant / for exploratory purposes only, with subsequent paragraphs revised accordingly (Academia #1 & Neon §2 Item 1: Not met in `2d6fbdb`) — ACCEPTED:**
   - *Evidence checked:* `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`, `xfire_summary_by_set.csv`, `reporting/SET_N_LABELS_AUDIT.md`, and `reporting/RESEARCH_DOCUMENTATION.md` (§2, §6.1). Confirmed exact scoring counts across the 14 multi-tool sets: 11 sets with $n \ge 30$ ($n = 155$ to $1{,}053$) and 3 single-turn live sets with $n < 30$ (`live_parallel` $n = 2$ after $2/16$ multi-tool filtering; `live_relevance` $n = 11$ after $11/16$ filtering; `live_parallel_multiple` $n = 24$ natively in BFCL v4 across `live_parallel_multiple_0-0-0`..`23-20-0`). Confirmed exact pre-experiment permutation/McNemar floors (`live_parallel` $2^2 = 4$ permutations $\implies p \ge 0.250$ one-tailed, $p \ge 0.500$ two-tailed; two-tailed exact McNemar $2 \cdot 2^{-5} = 0.0625 > 0.05$ for $\le 5$ discordant pairs).
   - *Fix:* Added an explicit pre-experiment paragraph in §3.2 (`\label{sec:sets}`) partitioning the 14 sets into 11 primary confirmatory sets ($n \ge 30$) and 3 statistically underpowered $n < 30$ sets designated prior to experimentation for exploratory purposes only; aligned the Abstract, §2, Table 1 note, Figure 1 caption, §4.1 (Input, Output, and Accuracy—also verifying that `6/11` `thinking-on` and `5/11` `thinking-off` primary sets have point input save $> 10\%$ and `thinking-off` non-rejecting primary output $p$-values span `[0.105, 0.993]`), §4.2 (`LP-1` referenced back to §3.2 rather than discovered post hoc), and §5 (`Fourth, ...`, referencing §3.2).

2. **Comment 2 — Note in Methodology that `X` and `SX` apply only to the two memory sets (`memory_kv` and `memory_vector`), and revise subsequent paragraphs contextually (Audit disagreement: Academia #2 judged "Met in substance"; Neon §2 Item 2 judged "Partially met") — ACCEPTED (following Jacky's wording and Neon's contextual check while preserving sparse-firing disclosure):**
   - *Audit disagreement recorded:* Academia judged Comment 2 already met in substance because §3.4 stated that `X` fires on $100\%$ only on `memory_kv` and `memory_vector` and masked the other 12 sets `NA`. Neon agreed §3.4 and §4.3 covered the two sets, but noted that §3.4 did not frame two-set applicability as a deterministic pre-experiment static boundary and that §§2, 3.1, 4.3 (28 sparse single-turn prompts), 4.4, and 5 did not consistently treat that scope as already established.
   - *Evidence checked:* `studies/consolidated-2026-12-11/raw-data/xfire_summary_by_set.csv` and `xfire_strata_accuracy_tests.csv`. Verified `X` fires on `155/155` (`100.0%`) on `memory_kv` and `memory_vector`, `0.0%` on eight sets, and `1.2%–2.2%` (`4/200`, `3/200`, `13/1,053`, `8/372` = `28` cases total) on four single-turn sets, where `X vs U` accuracy moves `-7.1 pp` ($p = 0.625$) in `thinking-on` and `0.0 pp` ($p = 1.000$) in `thinking-off`.
   - *Fix:* Framed §3.4 (`\label{sec:x_scope}`, cross-referenced from §2 and §3.1) explicitly as a pre-experiment deterministic static property of unmodified `U` schemas while retaining in full the `1.2%–2.2%` (`28`-prompt) single-turn firing disclosure; updated the Abstract and §2 to scope set-level `X`, `SX`, and independence evaluation to `memory_kv` and `memory_vector`; labeled the 28 single-turn prompts in §4.3 an ancillary exploratory check outside the two applicable memory sets; opened §4.4 by anchoring independence to `memory_kv` and `memory_vector` and labeling `multi_turn_base` and `live_parallel` in `independence_tokens.csv` as zero-edit negative-control diagnostics; and revised §5 (`Third, ...`) to build on §3.4's established scope rather than re-announcing it.

3. **Comment 3 — Abstract: focus on contribution; skip future works and limitations in the abstract (Academia #3 & Neon §2 Item 3: Not met for limitations in `2d6fbdb`) — ACCEPTED:**
   - *Evidence checked:* Verified every metric retained in the rewritten Abstract against `reporting/dashboard.html` `#packet`, `token_pairwise_tests.csv`, `accuracy_pairwise_tests.csv`, `independence_tokens.csv`, and `independence_accuracy.csv` (`3,127` cases/mode; `25,016` finished slots; 11 primary $n \ge 30$ and 3 exploratory $n < 30$ sets; `memory_kv` and `memory_vector` $n = 155$ each; `S vs U` `0%` input save on `9/11` `thinking-on` and `10/11` `thinking-off`, `+9.7%`–`+23.7%` multi-turn, `10%` test `3/11` and `4/11`; two-tailed `S vs U` output and McNemar accuracy non-rejecting equality on `11/11` and `10/11`, with `thinking-off` `multiple` output `-123` tokens, $p = 0.047$, and `memory_kv` accuracy `-10.3 pp`, $p = 0.029$; `X vs U` accuracy $p \ge 0.081$, `thinking-off` input `+11.9%` and `+42.8%` at two-sided $p \le 0.041$, `memory_kv` output `+32.2%` at $p < 0.0001$; four-arm independence not rejecting $H_0$ across all 4 accuracy cells and 12 distinct token-component tests at $B = 10{,}000$, minimum $p = 0.051$).
   - *Fix:* Rewrote the Abstract (`255` stripped words, `52.1%` of pre-shortening `489` words) to foreground the deterministic description-only editing framework (`S`, `X`, `SX` vs. `U`), the paired factorial evaluation on `DeepSeek-V4.1-Flash-1017`, and core findings, removing all limitation, confounding, and Monte Carlo boundary caveat prose (kept in §§4–5) without turning non-rejections into equivalence or causal overclaims.

4. **Comment 4 — Essay paragraphing and consistent numbering conjunctions (Academia #4 & Neon §2 Item 4: Not met in `2d6fbdb`) — ACCEPTED:**
   - *Evidence checked:* Audited all sections (`§§1–6`) for multi-topic walls of text and asymmetric ordinal conjunctions (`First`, `Second`, `Third`, `Fourth`, `Finally`).
   - *Fix:* Enforced one uniform academic essay convention across the entire report (with zero bullet lists): every ordinal enumeration introduces the sequence in the preceding sentence/paragraph and gives `First,`, `Second,`, `Third,`, and `Fourth,` each its own content-scoped paragraph—applied consistently across §2 (four hypothesis-test families), §3.2 (three set-selection criteria), §4.1 (three accuracy calibrations), §4.4 (two independence diagnostics), and §5 Limitations (opening scope sentence followed by `First`, `Second`, `Third`, and `Fourth` paragraphs). Also split multi-topic paragraphs in §2, §3.1, §3.2, and §3.4 by content.

5. **Comment 5 — Empirical results: check that tables are not cut off midway in the PDF; split into several paragraphs (Academia #5 & Neon §2 Item 5: Tables intact; prose splitting partially/not met) — ACCEPTED:**
   - *Evidence checked:* Re-verified all numerical claims in §4 against Tables 1–7 and canonical CSVs, then visually inspected all 12 rendered PNG pages of the recompiled PDF.
   - *Fix:* Split long §4 blocks by content into clean academic essay paragraphs (6 paragraphs in §4.1 Input Token Savings, 2 in §4.1 Output Token Use, 6 in §4.1 Task Accuracy, 5 in §4.2 Structural Hypotheses, 6 in §4.3 `X vs U` and `SX`, and 3 in §4.4 Multiplicative Independence). Visual inspection of the compiled 12-page PDF confirms every table (Tables 1–7) and Figure 1 renders completely on a single page with zero horizontal or vertical cutoff.

6. **Comment 6 — Git repo link: give full HTTP link (Academia #6 & Neon §2 Item 6: Not met in `2d6fbdb`) — ACCEPTED:**
   - *Evidence checked:* Verified the exact study repository URL (`https://github.com/jacky-wong9273/tool-compression`) and extracted `/URI` link annotations from the compiled PDF.
   - *Fix:* Added `\url{https://github.com/jacky-wong9273/tool-compression}` in the Page 1 author block (`Repository: https://github.com/jacky-wong9273/tool-compression`) and in §3.1 Methodology, producing active clickable HTTPS `/URI` annotations without inventing any other URL.

---

## 3. Additional Audit Points Checked (Accepted vs. Rejected)

1. **Shortening error `"multi-tool ($12$--$28$ functions)"` in §1 (Academia p. 1; Neon §3.2 #1) — ACCEPTED:**
   - *Evidence checked:* Table 1 (`Tools/Case`: `2.00` to `27.75`; single-turn sets `2.00`–`4.19`, `memory_rec_sum` `5.00`, `memory_vector` `12.00`, `memory_kv` `15.00`, `multi_turn_*` `26.64`–`27.75`), `reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md` (line 122), and pre-shortening commit `ffbc1b3` (*"When a catalogue exposes $12$--$28$ candidate functions or a trajectory spans multiple turns..."*). Note that because `27.75` in Table 1 is a per-set mean rather than a verified per-case maximum, Neon's alternate suggestion `"up to 28 functions"` was not used.
   - *Fix:* Restored the conditional meaning from `ffbc1b3`: *"repeatedly counting schema definitions when catalogues expose $12$--$28$ candidate functions or trajectories span multiple turns."*

2. **Dropped acronym expansion of `BFCL v4` (Neon §3.2 #2) — ACCEPTED:**
   - *Evidence checked:* Checked `ffbc1b3` and `2d6fbdb`; `"Berkeley Function Calling Leaderboard"` had been dropped from prose during shortening.
   - *Fix:* Expanded `"Berkeley Function Calling Leaderboard (BFCL~v4)"` at first mention in the Abstract and at first mention in Section 1 while keeping both sections at ~51–52% of pre-shortening length.

3. **Shortening shorthands in Abstract and clipped verb parallelism in §1 (Neon §3.2 #3) — ACCEPTED:**
   - *Evidence checked:* Checked `xfire_summary_by_set.csv` (`memory_kv` $n = 155$, `memory_vector` $n = 155$) and typography in the Abstract and §1.
   - *Fix:* Restored `"$n = 155$ each"`, replaced unanchored `"displayed"` cells with explicit two-set wording, standardized `\texttt{0\%}` and `\texttt{10\%}`, removed the unanchored `"36-test"` parenthetical from the Abstract (retaining full 36-test details in §4.1), and restored parallel verbs (*"selecting a wrong function, passing a malformed argument, or making an improper call versus abstention"*) in §1.

4. **Imprecise attribution of `live_parallel_multiple` ($n = 24$) to question-level filtering in §5 Limitations (Neon §2 Item 1) — ACCEPTED:**
   - *Evidence checked:* `per_case_accuracy_tokens.csv` (`live_parallel_multiple` contains all 24 native cases `0..23`, whereas §3.2 documents question-level filtering only on `live_parallel` `2/16`, `live_irrelevance` `372/884`, and `live_relevance` `11/16`).
   - *Fix:* Updated §5 (`Fourth, ...`) and §3.2 to distinguish native `live_parallel_multiple` ($n = 24$) from question-filtered `live_parallel` ($n = 2/16$) and `live_relevance` ($n = 11/16$).

5. **Underfull `\hbox` (`badness 10000`) stretched lines below Equation 1 in §2 and in §3.2 (Neon §3.1) — ACCEPTED:**
   - *Evidence checked:* Inspected `pdflatex` log and rendered Page 2 and Page 4 PNGs.
   - *Fix:* Replaced the unbreakable `\text{Out (excl. reas.)}` inline box immediately after Equation 1 with breakable prose and added `\allowbreak` points to long monospace identifiers in §2 and §3.2.

6. **Proposed new 30-test primary Benjamini–Hochberg FDR family (`q = 0.807`) in §4.1 (Neon §2 Item 1) — REJECTED:**
   - *Evidence checked:* Searched `reporting/dashboard.html` `#packet`, `studies/consolidated-2026-12-11/raw-data/accuracy_pairwise_tests.csv`, and all committed audit/documentation files (`ROUND3_FIX_NOTES.md`, `REVIEW_FIX_NOTES.md`, `RESEARCH_DOCUMENTATION.md`). Confirmed `q = 0.807` and a 30-test BH family are not present in the committed study results (which commit the 36 displayed unmasked vs-control tests in Table 5 at `q = 0.968`, alongside `q = 0.484` across 18 `thinking-off` rows and `q = 0.410` across 14 `thinking-off` `S vs U` rows).
   - *Reason:* Rejected adding a newly computed test family or `q = 0.807` not in the committed results; instead kept the committed 36-test displayed Table 5 family (`q = 0.968`) while establishing the three $n < 30$ rows as pre-experiment exploratory sets in §3.2 and §4.1.

7. **Non-blocking carryover observation on `"cutting its 5-tool descriptions by -49.1% (1,382 -> 704 chars)"` in §4.2 (Neon §3.3) — REJECTED / LEFT UNCHANGED:**
   - *Evidence checked:* Table 1 (`Desc. Chars U -> S (Delta%)`: `1,382 -> 704 (-49.1%)`) and `ROUND4_FIX_NOTES.md` (#2).
   - *Reason:* Consistent with Round-3 and Round-4 audits, the parenthetical arrow (`1,382 -> 704 chars`) states the direction unambiguously and matches Table 1's `-49.1%` delta column. Left unchanged; `"while \texttt{finance} decreases by $10{,}276$"` in §4.3 was likewise preserved verbatim.
