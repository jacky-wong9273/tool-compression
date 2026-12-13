# Reporting Dashboard Split Revision & Independent Number Audit (`DASHBOARD_SPLIT_AUDIT.md`)

- **Audit Date:** `2026-12-13`
- **Branch:** `agy/carbon-dashboard-split-token-accuracy-2026-12-13` (starting commit `f9ea890c707d487960b2cb82a9f5d6b8cf4bee00`)
- **Settlement Status:** `official_settlement: false` everywhere (reporting package; **not** official settlement and **not** READY)
- **Independent Audit Script:** [`reporting/audit_dashboard_split.py`](audit_dashboard_split.py)
- **Revised Dashboard:** [`reporting/dashboard.html`](dashboard.html) (mirrored byte-for-byte at [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html), SHA-256 `e68593ea3d2c17d8288f0bc9d53c2e9e368876b7b949f9eeea9ec55de6210ed2`)

---

## 1. What Changed in the Dashboard Layout

Preserving the previous dashboard visual style, typography, `table.mx` control matrix, thinking tabs (`Thinking on`, `Thinking off`, `Side by side`), cell tooltips (`thinking-<mode>`, paired `n`, and `pairing_rule`), and succeeded-run statistical packet (`SEED = 20261204`, `B = 10,000`), the UI layout was revised as requested:

1. **Left-Rail Navigation Restructured:**
   - Renamed group `Explore` → **`Results`**, containing **`Overview`**, **`Token save`**, and **`Accuracy`** (splitting the prior combined `Results` table into separate token-save and accuracy dashboards while keeping `Overview` as the summary page).
   - Renamed group `Special analyses` → **`Exploratory analysis`**, containing **`Independence`**.
   - Removed the **`S vs X`** navigation item and view (retaining the underlying `s_vs_x_*` records untouched in the embedded `#packet` JSON without presenting `S vs X` in the UI).
   - Kept **`Reference`** → **`Data & methods`** (updated to describe the split layout without presenting `S vs X`).
2. **`X` and `SX` Shown by Default + Per-Section Minimize / Circle-Plus Controls:**
   - Removed the `Expand X` and `Expand SX` toggles; `U`, `S`, `X`, and `SX` columns are always shown by default with existing diagonal `NA` masking preserved.
   - Added a top-right **minimize icon button** on every main column-group section header (`19` sections per mode on `Token save`, `2` sections per mode on `Accuracy`, `5` token sections and `1` accuracy section per mode on `Independence`).
   - Clicking minimize collapses that main section to a minimum-width column (`28px`) containing a **circle-plus (`⊕`) icon button** that expands it back. Collapsed section state persists across filter and view re-renders and leaves all displayed numbers completely unchanged.
3. **`Token save` Dashboard (`Results → Token save`), Left to Right:**
   - **Raw token use** (`4` main sections in order `U`, `S`, `X`, `SX`): each section shows **4 columns** — `Input` (`prompt_tokens`), followed by visually grouped **`Output`** (`Reasoning`, `Out (excl. reas.)` = `output_tokens − reasoning_tokens`, and `Cons. out` = provider `output_tokens`). Removed `Total` from raw token columns.
   - **Token save test** (`15` main sections per mode: `S vs U`, `X vs U`, `SX vs U` × `Total tokens`, `Input`, `Reasoning`, `Out (excl. reas.)`, `Cons. out`): removed the `Summary / Thresholds` and `Threshold basis` toggles; each block directly displays **5 columns** on exact tokens (`threshold_basis = total_tokens` for `Total tokens`, and exact component tokens for each component; zero `Pre-payload` mixing):
     1. `0%` (`p_perm_one_sided_saving_gt_0`, one-sided sign-flip permutation `H1: save > 0%`)
     2. `10%` (`p_one_sided_gt_threshold` at `10%`, one-sided case bootstrap)
     3. `15%` (`p_one_sided_gt_threshold` at `15%`, one-sided case bootstrap)
     4. `20%` (`p_one_sided_gt_threshold` at `20%`, one-sided case bootstrap)
     5. `@ p=0.05` (`boot_lower_95_one_sided_pct`, one-sided 95% lower case-bootstrap saving bound, visually distinct and not colored as a p-value)
   - Removed `Save` and `Tok/case` columns from the test table (retained in hover tooltips) and highlighted p-values `< 0.05` in green (`.sig`).
4. **`Accuracy` Dashboard (`Results → Accuracy`), Left to Right:**
   - **Raw accuracy** (`n`, `U`, `S`, `X`, `SX`, all shown by default).
   - **Comparison vs control** (`S vs U`, `X vs U`, `SX vs U`): two-sided exact paired McNemar p-values with explicit header hypothesis `H0: no difference in accuracy (two-sided)` and green `.sig` highlight for `p < 0.05`.
   - Zero token-save columns appear on `Accuracy`, and zero accuracy columns appear on `Token save`.
5. **`Independence` Dashboard (`Exploratory analysis → Independence`):**
   - Added a **`View`** toggle with **`Tokens`** (showing `Total tokens` and the 4 separated token components) and **`Accuracy`** (showing 4-arm accuracy independence), limited to `memory_kv` and `memory_vector` under two-sided `H0: S × X = SX` (decision gate `p = 0.05`), with the same main-section minimize / circle-plus collapse controls.

---

## 2. Source & Artifact SHA-256 Hashes

All canonical source CSVs were verified before and after building and auditing (`0` bytes modified on any canonical CSV):

| Role | Path | SHA-256 | Status |
|---|---|---|---|
| **Prior baseline dashboard** | `reporting/dashboard.html` *(at starting commit `f9ea890`)* | `709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d` | Replaced by revised split layout |
| **Canonical per-case accuracy & tokens CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **UNCHANGED** |
| **Companion Step-0 pre-payload CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **UNCHANGED** |
| **Canonical token component split CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | **UNCHANGED** |
| **Revised reporting dashboard** | [`reporting/dashboard.html`](dashboard.html) | `e68593ea3d2c17d8288f0bc9d53c2e9e368876b7b949f9eeea9ec55de6210ed2` | **UPDATED & AUDITED** |
| **Revised builder copy (byte-identical)** | [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html) | `e68593ea3d2c17d8288f0bc9d53c2e9e368876b7b949f9eeea9ec55de6210ed2` | **BYTE-IDENTICAL** |

Direct verification against the three read-only raw `bills.jsonl` ledgers (`65,054` `thinking-on` + `56,548` `thinking-off` + `207` `retry39-live` = `121,809` billed HTTP-200 requests) and BFCL `*_result.json` step sequences confirmed `25,016 / 25,016` scored slots (`0` unfinished, `4` multi-session `thinking-off` slots strictly bound to their succeeded session, `sole_output + reasoning == consolidated_output`, and `input + consolidated_output == total`).

---

## 3. Counts of Displayed Values Checked & Mismatches

Using [`reporting/audit_dashboard_split.py`](audit_dashboard_split.py), every figure was independently recomputed from the canonical CSVs (without importing the builder or trusting `#packet` alone) and compared against both the unrounded `#packet` floats (`<= 10^-14`) and every rendered DOM cell across headless Chrome (`playwright-core` + `/usr/bin/google-chrome`):

### 3.1 Unique Displayed Table Cells (`thinking-on` + `thinking-off`) & Multi-State Headless-DOM Sweep

| Dashboard View & Metric Family | Unique Displayed Cells (`on` + `off`: Numeric / `NA`) | Rendered Cells Swept Across All `24` Filter States (Numeric / `NA`) | Source `Total` / Unrounded `#packet` Checks | Mismatches |
|---|---:|---:|---:|---:|
| **`Token save` — Raw component token sums** (`U, S, X, SX` × `Input, Reasoning, Out excl. reas., Cons. out`; `Total` omitted from display) | **`448`** (`256` numeric + `192` X-masked `NA`) | **`896`** (`512` numeric + `384` `NA`; `128` DOM output-additivity checks) | `112` source `Total` sums verified (`Total == Input + Cons. out`); `560` `#packet` sums | **`0`** |
| **`Token save` — `0%`, `10%`, `15%`, `20%` p-values** (`S vs U, X vs U, SX vs U` × `Total tokens` [`threshold_basis = total_tokens`] + `4` components) | **`1,680`** (`648` numeric p-values + `72` zero-control `NA` + `960` X-masked `NA`) | **`3,360`** (`1,296` numeric p-values + `144` zero-control `NA` + `1,920` X-masked `NA`) | `1,680` unrounded `#packet` p-values (`420` `0%` + `1,260` `10/15/20%`) | **`0`** |
| **`Token save` — `@ p=0.05` 95% lower bounds** (`boot_lower_95_one_sided_pct` across `Total tokens` + `4` components) | **`420`** (`162` numeric bounds + `18` zero-control `NA` + `240` X-masked `NA`) | **`840`** (`324` numeric bounds + `36` zero-control `NA` + `480` X-masked `NA`) | `420` unrounded `#packet` lower bounds | **`0`** |
| **`Accuracy` — Raw accuracy (`n, U, S, X, SX`)** (`all_ids` & `both_finished` pairing rules) | **`140`** (`92` numeric + `48` X-masked `NA` per pairing rule) | **`840`** (`168` `n` + `384` arm `%` + `288` X-masked `NA` across `9` states) | `224` unrounded `#packet` arm accuracy records | **`0`** |
| **`Accuracy` — Two-sided McNemar p-values vs `U`** (`S vs U, X vs U, SX vs U`, `H0: no difference in accuracy`) | **`84`** (`36` numeric + `48` X-masked `NA` per pairing rule) | **`504`** (`216` numeric p-values + `288` X-masked `NA` across `9` states) | `168` unrounded `#packet` McNemar p-values | **`0`** |
| **`Independence` — `Tokens` toggle** (`memory_kv, memory_vector`: `n` + `Total tokens` & `4` components × `SX save, Predicted, p two-sided, at 0.05`) | **`84`** (`76` numeric + `8` `thinking-off` `Reasoning` `NA`) | **`168`** (`8` `n` + `144` numeric + `16` `NA` across `3` states) | `20` unrounded `#packet` 4-arm token independence records | **`0`** |
| **`Independence` — `Accuracy` toggle** (`memory_kv, memory_vector`: `n` + `SX acc, Predicted, p two-sided, at 0.05`) | **`20`** (`20` numeric, `0` `NA` per pairing rule) | **`120`** (`120` numeric, `0` `NA` across `9` states) | `8` unrounded `#packet` 4-arm accuracy independence records | **`0`** |
| **Total Audited Across Views** | **`2,876` unique cells** (`1,290` numeric + `1,586` `NA`) | **`6,728` rendered DOM cells** (`3,172` numeric + `3,556` `NA` across `24` states) | **`2,744` unrounded `#packet` checks** + **`25,016` bill-bound slots** | **`0`** |

- **Mismatches found & corrections needed:** **`0` mismatches** were found between the canonical succeeded-run CSVs, raw `bills.jsonl` ledgers, unrounded `#packet` records, and rendered DOM cells; no statistical figure required correction.
- **Collapsible section verification:** All **`27` main sections** (`19` on `Token save`, `2` on `Accuracy`, `5` on `Independence → Tokens`, `1` on `Independence → Accuracy`) were individually minimized in headless Chrome, verified to shrink to minimum column width (`28px`, `<= 34px` bounding rect) with a working circle-plus expand button, verified to survive filter re-renders, and verified to restore identical table cell strings upon expansion (`0` sticky-header overlaps, `0` console/page errors).

---

## 4. Governance & Masking Confirmations

1. **`X` and `SX` `NA` masking unchanged:** Confirmed. Although `X` and `SX` columns are now shown by default on `Token save` and `Accuracy` (with `Expand X` / `Expand SX` toggles removed), every `X` and `SX` cell outside `memory_kv` and `memory_vector` (`12` of `14` sets) remains masked with the exact gray background and black diagonal `NA` rule (`.na`) with zero numbers filled into masked cells. All zero-control-sum `thinking-off` `Reasoning` test cells (`18` unmasked blocks on `Token save` and `2` blocks on `Independence → Tokens`) likewise remain diagonal `NA` with zero invented p-values.
2. **`official_settlement` is `false`:** Confirmed across all `6,254` rows of each of the three canonical CSVs, top-level `#packet.official_settlement === false`, all `2,342` embedded `#packet` dataset records, and all verification outputs. No official settlement or READY claim is made.
3. **`main` was not modified & nothing pushed:** Confirmed. `main` remains untouched at commit `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`; all work is confined strictly to branch `agy/carbon-dashboard-split-token-accuracy-2026-12-13` in this worktree; `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`; no merge, push, or PR script was executed.
