# Dashboard Fixes & Independent Verification Log (`CHANGES.md`)

All edits and rebuilds were performed exclusively inside `/workspace/tc-dashboard-fix/src/` (copied from `/workspace/tc-dashboard-revision/`). No files under `/workspace/tc-dashboard-revision/`, `/workspace/unofficial-on-off-stat-tests-2026-12-04/`, `/workspace/tc-dashboard-audit/`, or `/workspace/tc-dashboard-audit-carbon/` were modified, and no git commit, merge, or push was run.

---

## 1. Summary Table of Findings, Disposition, and Verification

| # | Audit Finding (IDs) | Fixed? | Files Changed in `/workspace/tc-dashboard-fix/src/` | How Verified |
|---|---|---|---|---|
| 1 | **`both_finished` raw accuracy used per-arm marginal finished counts instead of cases shared with control `U`** (`M001`–`M004`, `M143`–`M146`; `C001`–`C008`) | **Yes** | `scripts/generate_revision_data.py`, `data/raw_accuracy_by_set.csv`, `data/revision_packet.json`, `dashboard.html` | Recomputed directly from `per_case_accuracy_tokens.csv` and verified in headless-Chrome DOM across all 54 states: `thinking-off` (`Auto` & `Both finished`) `memory_rec_sum` displays `n = 125`, `U = 73.6%` (`92/125`), `S = 74.4%` (`93/125`) — not `68.4%` (`106/155`); CSV also has `X = 94/125 (75.2000%)`, `SX = 109/125 (87.2000%)`, and `multi_turn_miss_func` `SX = 100/199 (50.2513%)`. |
| 2 | **`thinking-on` `"Both finished"` displayed `—` across 64 unique UI metrics (128 rendered cells) and omitted 60 CSV rows** (`M005`–`M132`, `M147`–`M206`; `C009`–`C196`) | **Yes** | `scripts/generate_revision_data.py`, `data/raw_accuracy_by_set.csv` (`56` rows), `data/accuracy_vs_control.csv` (`168` rows), `data/independence_accuracy_multiplicative.csv` (`8` rows), `data/s_vs_x_accuracy.csv` (`8` rows), `data/revision_packet.json`, `dashboard.html` | Verified in headless-Chrome DOM across all 54 states (`9,816` cells checked): **0 `"—"` cells** appear anywhere, and `thinking-on` `"Both finished"` matches `"All ids"` cell-for-cell across `Results`, `Independence`, and `S vs X` (`3,127/3,127` finished on all 4 arms). |
| 3 | **Displayed `p = 0.050` contradicted `reject` / green `.sig` on `thinking-on` `memory_vector` token independence** (`M133`–`M138`; `C197`–`C202`) | **Yes** | `scripts/build_dashboard.py` (`fmtP`), `dashboard.html` | Underlying locked test (`SEED=20261204`, `B=10,000`, `p = 498/10001 = 0.04979502`) kept unchanged; `fmtP()` increases precision across the `0.05` gate so `0.04979502` renders as **`0.0498`** alongside `.sig` and `reject`. Verified across all DOM p-value cells that `float(displayed_p) < 0.05` iff highlighted / `reject`. |
| 4 | **Inconsistent / reversed pair-direction labels (`U vs S` in `Results` UI & CSVs; `X vs S` in `s_vs_x_*.csv`)** (`M207`–`M228`; `C203`–`C227`) | **Yes** | `scripts/build_dashboard.py`, `scripts/generate_revision_data.py`, `data/*.csv`, `data/revision_packet.json`, `dashboard.html` | Checked against `stat_tests.py` and `REPORT.md` (`arm_A = editor, arm_B = U`, `savings = 1 − ΣT_editor / ΣT_U`). Verified in DOM and all CSVs that every pair header and `label_U_vs_editor` uses `A vs B` (`S vs U`, `X vs U`, `SX vs U`, `S vs X`) with zero remaining `U vs S/X/SX` or `X vs S` strings. |
| 5 | **`.na` cell tooltip falsely claimed `"NA — X not applied on this set"` on 4 partial-X single-turn sets** (`C228`–`C231`) | **Yes** | `scripts/generate_revision_data.py` (`x_cue_present_cases`), `scripts/build_dashboard.py` (`naTooltip`, `naCell`), `dashboard.html` | Verified in DOM across all expanded `Results` states: partial-X sets (`multiple` `4/200, 2.0%`, `parallel_multiple` `3/200, 1.5%`, `live_multiple` `13/1053, 1.2%`, `live_irrelevance` `8/372, 2.2%`) state `"NA — X partially applied on this set (...; X/SX shown only at 100%)"`, while zero-X sets state `"NA — X cue present on 0/<n> scoring cases (X/SX shown only at 100%)"`. NA masking placement itself is unchanged. |
| 6 | **Toggling `All ids` vs `Both finished` changed `Independence` accuracy p-values on identical 0-skip data** (`M139`–`M142`, `M229`–`M230`; `C232`–`C237`) | **Yes** | `scripts/generate_revision_data.py`, `data/independence_accuracy_multiplicative.csv`, `data/revision_packet.json`, `dashboard.html` | When all 4 arms finished on every case and `correct_allids == correct` (`memory_kv` and `memory_vector`, `155/155` in both `on` and `off`), `generate_revision_data.py` uses canonical `seed_rule = "all_ids"`. Verified in DOM and CSV that `All ids` and `Both finished` give identical p-values (`on`: `0.693` & `0.645`; `off`: `0.059` & `0.469`). |
| 7 | **Sample size `n` missing from UI tables, hiding denominators (`125` vs `155`, `n = 2`, `n = 11`)** (Carbon §1 & §4) | **Yes** | `scripts/build_dashboard.py`, `dashboard.html` | Added compact per-mode `n` column in `Results` (`Raw accuracy`), `Independence`, and `S vs X`, `3,127 cases per mode` in `Overview`, and `correct / n` tooltips on raw accuracy cells. Verified every `n` cell in all 54 DOM states against `per_case_accuracy_tokens.csv` (`off \| auto \| memory_rec_sum` displays `125`; `off \| all_ids \| memory_rec_sum` displays `155`; `live_parallel` displays `2`; `live_relevance` displays `11`). |
| 8 | **Stale `shots/*.png` occluding row 1 (`rowspan="2"` artifact) and hardcoded paths / `playwright` import in `shots.js`** (`C238`) | **Yes** | `scripts/shots.js`, `shots/*.png` (all 10 PNGs regenerated) | Fixed `shots.js` to resolve paths relative to `__dirname` and require `playwright-core`, regenerated all 10 PNGs, visually inspected rendered PNGs, and verified via DOM `getBoundingClientRect()` across all 54 states that `first_tbody_row.top >= last_thead_row.bottom`. |
| 9 | **Monte Carlo SE note on `on \| memory_vector` token independence** (Neon §2.3 vs Carbon §4) | **No change to test (by design)** | None (`stat_tests.py` untouched) | Verified analytically ($2\sqrt{p_1(1-p_1)/B} \approx 0.00320$) and empirically (`SD = 0.00305` across 200 `B=10k` draws) for `REVIEW.md`. Kept locked `SEED=20261204`, `B=10,000` test per specification. |
| 10 | **NA masking of `memory_rec_sum` `X`/`SX`, `official_settlement = false`, border hierarchy, and toolbar layout** (Carbon §1 notes) | **No change (locked design)** | None | Verified `official_settlement === false` in `revision_packet.json`, embedded HTML `#packet`, and all CSVs; verified `X` and `SX` remain masked as `.na` on all 12 sets outside `memory_kv` and `memory_vector`; preserved existing layout. |

---

## 2. Detailed Description of Code & Data Changes

### 2.1 Data Generation (`src/scripts/generate_revision_data.py`)
1. **Shared-with-control-`U` pairing in `raw_accuracy_row()`:**
   - Changed `both_finished` filtering from marginal `ds[ds[f"finished_{a}"] == 1]` to paired `ds[(ds[f"finished_{a}"] == 1) & (ds["finished_U"] == 1)]`, aligning raw accuracy denominators and numerators with the adjacent `editor vs U` paired McNemar and token-save tests.
   - Added `n_total` and `x_cue_present_cases` fields to `raw_accuracy_by_set.csv` records for denominator and partial-X tooltip reporting.
2. **Complete `both_finished` generation for `thinking-on`:**
   - Changed `rules = ["all_ids"] if mode == "on" else ["all_ids", "both_finished"]` to `rules = ["all_ids", "both_finished"]`, populating all `60` previously omitted `on | both_finished` rows across `raw_accuracy_by_set.csv`, `accuracy_vs_control.csv`, `independence_accuracy_multiplicative.csv`, and `s_vs_x_accuracy.csv`.
3. **Consistent `"A vs B"` pair labels in CSVs:**
   - Updated `label_U_vs_editor` from `f"U vs {a}" if b == "U" else f"{b} vs {a}"` to `f"{a} vs {b}"` (`S vs U`, `X vs U`, `SX vs U`, `S vs X`).
4. **Identical-data RNG seed canonicalization in `multiplicative_accuracy_independence()`:**
   - Verified whether all 4 arms finished on 100% of rows and `correct_allids_{arm} == correct_{arm}` across all 4 arms; when true (`memory_kv` and `memory_vector` in both `on` and `off`), canonicalized `seed_rule = "all_ids"` so toggling `All ids` vs `Both finished` never alters the bootstrap RNG stream on identical input data.
5. **Local script import isolation:**
   - Changed `sys.path.insert(0, ...)` to import `stat_tests.py` from `src/scripts/` rather than `/workspace/unofficial-on-off-stat-tests-2026-12-04/scripts/`.

### 2.2 Dashboard Builder (`src/scripts/build_dashboard.py`)
1. **Threshold-consistent p-value formatting (`fmtP`):**
   - When `n < 0.05`, `fmtP()` checks `d = 3..6` and picks the smallest precision (`>= 3`) whose rounded decimal satisfies `Number(s) < 0.05`, rendering `0.04979502` as `0.0498` instead of `0.050` while keeping 3-decimal formatting elsewhere.
2. **Consistent `"A vs B"` headers in `Results`:**
   - Updated `Results` headers from `Token-save · U vs ${e}` and `U vs ${e}` to `Token-save · ${e} vs U` and `${e} vs U`, matching `Token-save hypothesis · S vs X` and `savings = 1 − ΣT_A / ΣT_B`.
3. **Accurate per-set `.na` tooltips (`naTooltip`, `naCell`):**
   - Replaced static `"NA — X not applied on this set"` across all three `Results` metric groups with data-driven tooltips reporting `x_cue_present_cases / n_total` and `x_cue_present_pct` (`"NA — X partially applied on this set (4/200 cases, 2.0%; X/SX shown only at 100%)"` when `pct > 0`, and `"NA — X cue present on 0/155 scoring cases (X/SX shown only at 100%)"` when `pct == 0`).
4. **Sample size `n` display and `correct / n` tooltips:**
   - Added `n` as the leading column of each mode block in `Results` (`Raw accuracy`), `Independence`, and `S vs X`, added `3,127 cases per mode` to the `Overview` scoring-sets card, and added `correct / n` and paired-`n` `title` tooltips on table cells.

### 2.3 Screenshot Harness (`src/scripts/shots.js`)
- Replaced hardcoded `/workspace/tc-dashboard-revision` paths with `path.resolve(__dirname, '..')`, switched `require('playwright')` to `require('playwright-core')`, and regenerated all 10 PNGs in `/workspace/tc-dashboard-fix/src/shots/`.

---

## 3. End-to-End Verification Summary

1. **Headless Chromium DOM Sweep (`54` interactive table states + `Overview` + `Data & methods`):**
   - Loaded `file:///workspace/tc-dashboard-fix/src/dashboard.html` in headless Chrome (`1600×1000`): **`0` `pageerror` and `0` `console.error` events**.
   - Extracted all `36` `Results` states (`3 modes × 3 pairings × 4 X/SX expand states`), `9` `Independence` states, and `9` `S vs X` states (`9,816` rendered cells total).
2. **Independent Raw-CSV Recomputation (`per_case_accuracy_tokens.csv`):**
   - Recomputed all raw accuracies, exact two-sided McNemar p-values, one-sided bootstrap token-save p-values (`10%`, `15%`, `20%`), `@ p = 0.05` lower 95% bounds, and two-sided multiplicative independence statistics directly from `/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv` without importing code from `src/scripts/`.
   - **Result:** `9,816 / 9,816` rendered DOM cells matched (`0` mismatches, `0` `"—"` cells, `0` header-overlap regressions, `0` p-value vs decision-gate contradictions, `0` identical-data pairing-toggle drifts).
3. **Read-Only Source Integrity Verification:**
   - Verified SHA-256 checksums across all files in `/workspace/tc-dashboard-revision/`, `/workspace/unofficial-on-off-stat-tests-2026-12-04/`, `/workspace/tc-dashboard-audit/`, and `/workspace/tc-dashboard-audit-carbon/` — including `/workspace/tc-dashboard-revision/dashboard.html` — confirming **zero bytes changed** and **zero files added or removed** in any audited source directory.
