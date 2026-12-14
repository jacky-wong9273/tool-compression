# Round 4 Fix Notes (`ROUND4_FIX_NOTES.md`)

- **Branch:** `agy/carbon-report-round4-2026-12-15`
- **Base Commit:** `6d9a3c274fcd9aaf54aadaa34d14f3ec38ed507b`
- **Target Manuscript:** `reporting/report/tool-compression-report.tex` and `reporting/report/tool-compression-report.pdf` (`12` pages)
- **Round-3 Audits Verified Against Committed Evidence (Unmodified):**
  - Academia Round-3 audit of `6d9a3c2` (`/workspace/tc-report-loop-2026-12-14/round3/ACADEMIA_ROUND3_AUDIT.md`, `FURTHER_COMMENTS: yes`)
  - Neon xhigh Round-3 audit of `6d9a3c2` (`/workspace/tc-report-loop-2026-12-14/round3/NEON_ROUND3_AUDIT.md`, `FURTHER_COMMENTS: no`)

All Round-1, Round-2, and Round-3 corrections verified by both audits were preserved intact. All seven tables (Tables 1–7) and Figure 1 remain unmodified (`0` transcription errors against `reporting/dashboard.html` `#packet`, SHA-256 `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`, and the canonical per-case CSVs in `studies/consolidated-2026-12-11/raw-data/`). Offline integrity verification (`python3 reporting/reproduce_and_verify.py`) passes with zero modifications to dashboard or data files.

---

## 1. Academia Round-3 Audit Points (`FURTHER_COMMENTS: yes`)

1. **Double negative on `thinking-off | memory_kv | X vs U` `finance`-domain input-token decrease (§4.3, line 556) — ACCEPTED:**
   - *Evidence checked:* `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv` (`thinking_mode == "off"`, `category == "memory_kv"`, `n = 155` across five prerequisite domains):
     - Cohort total input tokens: `U = 853,479 -> X = 1,218,547` (`X - U = +365,068`, `+42.7741%` -> `+42.8%` consumption increase; `-42.8%` point save).
     - `student` (`n = 50`): `U = 219,704 -> X = 518,885` (`X - U = +299,181`, share `299,181 / 365,068 = 81.9521%` -> `82.0%`; mean bills `U = 78 / 50 = 1.56 -> X = 147 / 50 = 2.94`).
     - `finance` (`n = 25`): `U = 162,345 -> X = 152,069` (`X - U = -10,276`, i.e., `finance` decreases by `10,276` tokens; mean bills `U = 2.12 -> X = 1.92`).
     - Remaining three domains: `customer` (`n = 30`, `139,005 -> 184,418`, `+45,413`), `healthcare` (`n = 25`, `174,310 -> 181,744`, `+7,434`), and `notetaker` (`n = 25`, `158,115 -> 181,431`, `+23,316`).
     - Exact two-sided five-domain cluster sign-flip `p`: `6 / 32 = 0.1875` (`0.188`).
   - *Fix:* Changed `"while \texttt{finance} decreases by $-10{,}276$"` to `"while \texttt{finance} decreases by $10{,}276$"` on line 556 of `reporting/report/tool-compression-report.tex`, removing the double negative while preserving all surrounding numbers and claims unchanged.

2. **Non-required observation on `"cutting its 5-tool descriptions by -49.1% (1,382 -> 704 chars)"` (§4.2, line 477) — REJECTED / NOT CHANGED (per audit & scope):**
   - *Evidence checked:* `reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md` (§2.2, line 97; §4, line 130) and Table 1 (`Desc. Chars U -> S (Delta%)`): `memory_rec_sum` description characters drop from `1,382` (`U`) to `704` (`S`), a delta of `-678 / 1,382 = -49.0593%` (`-49.1%`).
   - *Reason:* As Academia explicitly noted, the parenthetical arrow (`1,382 -> 704 chars`) states the direction unambiguously and does not misstate the sign or direction, so Academia did not treat this as a separate required change. Left untouched to keep the Round-4 edit strictly scoped to the `finance` double negative.

---

## 2. Neon Round-3 Audit (`FURTHER_COMMENTS: no`)

- Neon xhigh verified all Round-3 prose fixes, tables, Figure 1, statistical tests, and rendered PDF pages with `FURTHER_COMMENTS: no` and requested no further revisions. No extra edits were introduced.
