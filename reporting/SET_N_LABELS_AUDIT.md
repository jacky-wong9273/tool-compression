# Set `n` Labels & Small-`n` Graying Audit (`SET_N_LABELS_AUDIT.md`)

- **Audit Date:** `2026-12-13`
- **Branch:** `agy/neon-set-n-labels-2026-12-13`
- **Base Commit:** `f38082dd3c3d5c871eb92bbe7394eba832f0f3fb` (`f38082d`, summary-row removal baseline)
- **Settlement Status:** `official_settlement: false` everywhere (unofficial study reporting package; **not** official settlement and **not** a READY claim)
- **Request:** Per Jacky's request at 7:18 PM HKT on `2026-12-13`, display each scoring set's case count `n` beside the set name on both result dashboards (`Token save` and `Accuracy`), and make sets with `n < 30` look grayed out while keeping all numbers readable.

---

## 1. Per-Set `n` Counts Verified From Canonical CSV & Row Styling

Verified directly from [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) (`6,254` rows = `3,127` scoring cases/mode across `thinking-on` and `thinking-off`, `0` prerequisite rows, `0` unfinished slots; identical `n` across `U`, `S`, `X`, `SX`, `all_ids`, and `both_finished`):

| # | Set Name | Verified Scoring `n` | Rendered Label (`Token save` & `Accuracy`) | Rule (`n < 30`) | Row Style |
|---:|---|---:|---|---|---|
| 1 | `multiple` | `200` | `multiple (n = 200)` | `n >= 30` | Normal |
| 2 | `parallel_multiple` | `200` | `parallel_multiple (n = 200)` | `n >= 30` | Normal |
| 3 | `live_multiple` | `1053` | `live_multiple (n = 1053)` | `n >= 30` | Normal |
| 4 | `live_parallel` | **`2`** | `live_parallel (n = 2)` | **`n < 30`** | **Grayed (`tr.small-n`)** |
| 5 | `live_parallel_multiple` | **`24`** | `live_parallel_multiple (n = 24)` | **`n < 30`** | **Grayed (`tr.small-n`)** |
| 6 | `live_irrelevance` | `372` | `live_irrelevance (n = 372)` | `n >= 30` | Normal |
| 7 | `live_relevance` | **`11`** | `live_relevance (n = 11)` | **`n < 30`** | **Grayed (`tr.small-n`)** |
| 8 | `multi_turn_base` | `200` | `multi_turn_base (n = 200)` | `n >= 30` | Normal |
| 9 | `multi_turn_miss_func` | `200` | `multi_turn_miss_func (n = 200)` | `n >= 30` | Normal |
| 10 | `multi_turn_miss_param` | `200` | `multi_turn_miss_param (n = 200)` | `n >= 30` | Normal |
| 11 | `multi_turn_long_context` | `200` | `multi_turn_long_context (n = 200)` | `n >= 30` | Normal |
| 12 | `memory_kv` | `155` | `memory_kv (n = 155)` | `n >= 30` | Normal |
| 13 | `memory_vector` | `155` | `memory_vector (n = 155)` | `n >= 30` | Normal |
| 14 | `memory_rec_sum` | `155` | `memory_rec_sum (n = 155)` | `n >= 30` | Normal |

- **Grayed sets (`n < 30`, `3` sets):** `live_parallel` (`n = 2`), `live_parallel_multiple` (`n = 24`), and `live_relevance` (`n = 11`).
- **Normal sets (`n >= 30`, `11` sets):** `multiple`, `parallel_multiple`, `live_multiple`, `live_irrelevance`, `multi_turn_base`, `multi_turn_miss_func`, `multi_turn_miss_param`, `multi_turn_long_context`, `memory_kv`, `memory_vector`, `memory_rec_sum`.
- **Readability & sticky-column integrity:** Grayed rows (`tr.small-n`, `data-small-n="true"`) use solid opaque neutral tones (`#eeede9` row background with `#69665f` ink, contrast `4.89:1`; `#eaecf0` output cells; `#eae8e2` bound cells; `#e4e7e4` / `#55695a` muted `.sig` cells, contrast `4.74:1`; softened `#8a867e` diagonal `NA` hatch on `#e4e2dc`) with `opacity: 1` on sticky `td.l` so scrolled cells never bleed through. Sticky `th.l` / `td.l` widened to `min-width: 230px; max-width: 280px; white-space: nowrap` (and `.mode-lbl` sticky `left: 242px`) so all `14` labels fit on a single `32px` line with `0` overflow.

---

## 2. Artifact & Canonical Source SHA-256 Verification

| Role | Path | SHA-256 | Status |
|---|---|---|---|
| **Base commit dashboard (`f38082d`, no set `n` labels)** | `reporting/dashboard.html` *(at `f38082d`)* | `6b48f7bc66f571273b9d5d2fd41df3277979fade90da3772d0c55547912db991` | Superseded |
| **Updated reporting dashboard at `f7b5089` (`n` labels + `n < 30` graying)** | `reporting/dashboard.html` *(at `f7b5089`; subsequently updated on `agy/neon-independence-page-2026-12-13` to `485d0050…` with the restored `Independence` page, keeping all `n` labels & `n < 30` graying)* | `ed53d4d163abadc8247256c03a517482a3e4ed5bda1a71197af14374bf89b2f7` | **AUDITED AT `f7b5089`** |
| **Updated builder copy at `f7b5089` (byte-identical)** | `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` *(at `f7b5089`; current tip `485d0050…`)* | `ed53d4d163abadc8247256c03a517482a3e4ed5bda1a71197af14374bf89b2f7` | **BYTE-IDENTICAL** |
| **Canonical per-case accuracy & tokens CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **UNCHANGED** |
| **Step-0 pre-payload companion CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **UNCHANGED** |
| **Canonical token component split CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | **UNCHANGED** |

---

## 3. Direct Diff & Full Offline Verification Suite Results

- **Embedded `#packet` JSON:** `100%` byte-for-byte identical to `f38082d` (`19` datasets, `2,594` records, `official_settlement: false` everywhere).
- **Direct headless-Chrome DOM diff vs. `f38082d` (`12` states):**
  - `168 / 168` set-label cells match `set_name (n = N)` with `0` overflow and `32px` height.
  - `3,584 / 3,584` scored data cells (`1,820` numeric + `1,764` `NA`) have **`0` diffs** in text, CSS classes (`.sig`, `.na`, `.bnd`, `.out-cell`, `.out-first`), and hover tooltips.
  - `132 / 132` normal-set (`n >= 30`) rows match `f38082d` computed `backgroundColor` and `color` on every cell; `36 / 36` small-set (`n < 30`) rows render in the grayed-out style.
  - `All cases` summary row remains completely absent (`14` rows/state, `0` summary DOM selectors or labels).
- **`python3 reporting/audit_dashboard_perspectives.py`:** **PASS** (`0` mismatches across `3,584` rendered cells, `36` small-`n` + `132` normal-`n` rows verified across `12` states, `9` collapsible sections, `12` hover popovers, `65` heading tooltips, `2,884` unrounded `#packet` checks, `25,016` bill slots, `80` fresh-seed `B=100,000` MC checks `max |z| = 2.3143`, `0` overlaps).
- **`python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py`:** **PASS** (`25,016` slots, `19` datasets / `2,594` records / `862/862` prior parity records, `12` states, `3,584` DOM cells, `128` DOM additivity checks, `0` overlaps, `0` mismatches).
- **`python3 reporting/reproduce_and_verify.py --reproduce-scratch`:** **PASS** (`6,254` rows, `25,016` slots, `0` unfinished, `verify_succeeded_token_binding.py --verify-rerun`, full scratch rebuild of all `3` canonical CSVs, `9` stat tables, and `dashboard.html` [`ed53d4d1…`] with `all_exact_byte_matches: true` and `603` `verify_stat_tests` checks).

---

## 4. Governance & Git Boundary Confirmation

- **`official_settlement`:** Confirmed `false` everywhere; no official results or READY claims.
- **`main` untouched:** `git rev-parse main` remains `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`.
- **Branch & push boundaries:** Committed locally only on branch `agy/neon-set-n-labels-2026-12-13` (`f7b5089`); `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`; no merge, no push, no pull request opened.
