# Abstract and Introduction Compression Notes (`SHORTEN_NOTES.md`)

- **Branch:** `agy/carbon-report-shorten-2026-12-15`
- **Base Commit:** `ffbc1b3ea6762b74c4fa3cbee5e2a85680b24f73`
- **Edited Manuscript:** `reporting/report/tool-compression-report.tex` and `reporting/report/tool-compression-report.pdf` (`11` pages; previously `12` pages)
- **Scope:** Strictly restricted to (1) the Abstract (`\begin{abstract}...\end{abstract}`) and (2) `\section{Introduction and Motivations}` up to `\section{Objectives and Success Metrics}`. All other sections, tables (Tables 1–7), Figure 1, references (`[1]–[16]`), dashboard files, and canonical CSVs are unmodified (`git diff` outside those two spans is empty, and `python3 reporting/reproduce_and_verify.py` passes cleanly).

---

## 1. Word-Counting Method and Before/After Counts

### Primary Counting Method (LaTeX-Stripped Alphanumeric Prose Words)

Both sections were measured before and after with one consistent deterministic rule applied to the exact LaTeX source spans—(1) inside `\begin{abstract}...\end{abstract}` and (2) the prose body of `\section{Introduction and Motivations}` up to `\section{Objectives and Success Metrics}`:

1. Strip LaTeX line comments (`(?<!\\)%.*`) and citation keys (`\cite{...}`).
2. Normalize formatted thousands separators (`{,}` $\to$ `,`), escaped underscores (`\_` $\to$ `_`), and escaped percent signs (`\%` $\to$ `%`) so multi-digit numbers (`3,127`, `25,016`, `10,000`) and benchmark identifiers (`memory_kv`, `memory_vector`) each count as a single token.
3. Split LaTeX non-breaking ties and dashes (`~`, `---`, `--`) into word boundaries.
4. Strip remaining LaTeX command names (`\\[A-Za-z]+\*?`, `\\.`) and formatting braces/math delimiters (`{`, `}`, `$`).
5. Count whitespace-delimited tokens containing at least one ASCII letter or digit (`[A-Za-z0-9]`).

| Section | Before (words) | After (words) | Retained (%) | Reduction (%) |
| :--- | ---: | ---: | ---: | ---: |
| **Abstract** (`\begin{abstract}...\end{abstract}`) | 489 | 259 | 53.0% | -47.0% |
| **Introduction and Motivations** (section body) | 492 | 247 | 50.2% | -49.8% |
| *Introduction and Motivations (including 3-word heading)* | *495* | *250* | *50.5%* | *-49.5%* |

*(Cross-check via raw whitespace-delimited LaTeX source tokens, `len(text.split())` / `wc -w`: Abstract `510 -> 267` [`52.4%`]; Introduction body `495 -> 253` [`51.1%`], or `498 -> 256` [`51.4%`] including `\section{Introduction and Motivations}`.)*

---

## 2. Summary of What Was Dropped vs. Retained

### Abstract (`489 -> 259` words, `53.0%`)

- **Retained:** Core prompt-token vs. call-accuracy tradeoff; deterministic, query-agnostic, CPU-only allowlisted description edits (`S`, `X`, `SX` vs. `U`); 14 multi-tool BFCL v4 sets (`3,127` cases/mode; `25,016` finished slots) on `DeepSeek-V4.1-Flash-1017` under `thinking-on` and `thinking-off` with paired exact succeeded-run tokens; `S vs U` `n >= 30` (`11`-set) test counts for one-tailed `0%` input savings (`9/11` `on`, `10/11` `off`; `+9.7%–+23.7%` multi-turn), one-tailed `10%` savings (`3/11` and `4/11`), two-tailed output equality (`11/11` `on`, `10/11` `off`; `multiple` `-123` tokens, `p = 0.047`), and two-tailed exact McNemar accuracy (`11/11` `on`, `10/11` `off`; `thinking-off | memory_kv` `-10.3` pp, `p = 0.029`, 36-test Benjamini–Hochberg `q = 0.968`, five-domain cluster `p = 0.250`) alongside the non-equivalence and stateful zero-edit causal caveat; `X vs U` on `memory_kv` and `memory_vector` (`n = 155`, five-domain prerequisite-confounded) showing non-significant accuracy (`p >= 0.081`) and `thinking-off` nominal token expansion (`+11.9%–+42.8%` input, two-sided `p <= 0.041`; `+32.2%` `memory_kv` output, `p < 0.0001`) concentrated (`82%–115%`) in `student` (cluster `p = 0.188–0.688`); and four-arm multiplicative independence (`H_0: M_{SX} M_U = M_S M_X`, gate `p = 0.05`) not rejecting across displayed cells at `B = 10,000` while three cells sit at `p in [0.051, 0.053]` and `thinking-off | memory_vector | Input` reaches `p = 0.0495` under high-precision resampling.
- **Dropped (covered in detail in §§2–5):** Dual 14-set/component denominator enumerations alongside the `n >= 30` counts (`11/14`, `12/14`, `33/33`, `14/14`, `13/14`), point-estimate `>10%` set counts (`6/14`, `5/14`), per-case absolute multi-turn token range (`+10.1k` to `+22.0k`), small-`n` permutation/McNemar floor arithmetic (`live_parallel` `n = 2`, `p >= 0.250`; `<= 5` discordant pairs, `p >= 0.0625`; `2/32 = 0.0625` cluster floor derivation), individual zero-edit `memory_rec_sum` point values (`-11.6`, `-8.4`, `+8.4` pp), per-cell `X vs U` accuracy point range (`+1.9` to `+7.7` pp and `0.0` pp), and the parenthetical non-displayed retained `Total tokens` `p = 0.046` cross-reference.

### Introduction and Motivations (`492 -> 247` words, `50.2%`)

- **Retained:** Multi-category native tool-calling motivation on BFCL v4 `[1]`; strict accuracy requirement and multi-tool (`12–28` functions) / multi-turn prompt-token serialization tradeoff; prior-work positioning across LLMLingua `[9]`, Xu et al. `[6]`, EasyTool `[10]`, TSCG `[7, 8]`, and classical retrieval specificity / MMR `[11, 12]` motivating the preliminary extractive selector before single-sentence description characterization showed zero extractive contrast headroom; and the design overview of cross-request stateless, CPU-only allowlisted description editors `S` (request-order schema-redundancy, filler, and prefix-boilerplate removal with constraint protection), `X` (structural sibling contrast cues on unmodified `U`), and `SX` (sequential composition testing multiplicative independence). All eight existing citations in the section (`[1], [6]–[12]`) remain cited in place.
- **Dropped (covered in detail in §3):** Extended restatements of JSON parameter serialization and systems-tradeoff summaries across formerly separate opening paragraphs, Appendix section callout detail (`Appendix A.2`), expanded MMR definition prose, and verbose phrasing around within-request suite preambles and verb-object rule mechanics already specified in §3.1.

---

## 3. Rendered PDF Verification

- **Page count:** `11` pages (`A4`, `595.276 x 841.89 pts`), `0` LaTeX warnings, `0` undefined references, and `0` overfull `\hbox` boxes.
- **Layout:** Title and Abstract remain single-column, full width on page 1; the main body (`1 Introduction and Motivations` through `References`) renders in two columns with wide tables (Tables 1–7) and Figure 1 spanning both columns.
- **Paragraph indentation:** First line of the first paragraph of every section—including `1 Introduction and Motivations`—is indented (`1.45em` via `indentfirst`).
