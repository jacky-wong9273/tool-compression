# Independence Dashboard Page Restoration & Independent Audit (`INDEPENDENCE_PAGE_AUDIT.md`)

- **Audit Date:** `2026-12-13` (final verification & commit completed `2026-12-14`)
- **Branch:** `agy/neon-independence-page-2026-12-13`
- **Base Commit:** `c3af391771ad3d8e9ad63802e503b5826686ee78` (`c3af391`, cleaned reporting tip)
- **Settlement Status:** `official_settlement: false` everywhere (unofficial study reporting package; **not** official settlement and **not** a READY claim)
- **Request:** Per Jacky's request at 11:13 PM HKT on `2026-12-13`, audit and add back one dashboard page examining four-arm multiplicative independence `H0: S × X = SX` on token use (Input and grouped Output, formatted like `Token save`) and on accuracy (formatted like `Accuracy`), with a single-page toggle showing one view at a time (never side by side), preserving all current results presentation rules and without altering any scored figures on `Token save` or `Accuracy`.

---

## 1. Dashboard Layout, Navigation & Toggle Design

1. **Navigation (`Results` & `Reference`):**
   - Left-rail navigation now lists **`Results`** (`Token save`, `Accuracy`, `Independence`) and **`Reference`** (`Data & methods`).
   - Initial landing view remains **`Token save`** (`data-view="tokens"`). **`Overview`** and **`S vs X`** remain omitted from navigation and views (underlying `#packet` datasets preserved untouched).
2. **Mutually Exclusive Single-Page Toggle (`Independence view`):**
   - Clicking **`Independence`** (`data-view="indep"`) displays an **`Independence view`** segmented radiogroup toggle in the filter bar with two mutually exclusive buttons: **`Token use`** (`data-act="indepMetric" data-value="tokens"`, default) and **`Accuracy`** (`data-act="indepMetric" data-value="accuracy"`).
   - **One view at a time (never side by side):** `Token use` renders strictly the token-use independence table (zero accuracy columns; `Accuracy pairing` filter hidden), while `Accuracy` renders strictly the accuracy independence table (zero token columns; `Accuracy pairing: Auto | All ids | Both finished` shown).
   - The `Thinking` mode switcher (`Thinking on | Thinking off | Side by side`) remains available and enforces strictly within-mode testing.
3. **Token-Use Independence View (Formatted Like `Token save`):**
   - Same `4`-row `<thead>` structure, `14` scoring-set rows (`set_name (n = N)`), grayed-out `tr.small-n` styling for sets with `n < 30` (`live_parallel`, `live_parallel_multiple`, `live_relevance`), and zero `All cases` summary row.
   - Left: `4` collapsible raw-token sections (`Raw token use · U`, `Raw token use · S`, `Raw token use · X`, `Raw token use · SX`) showing exact succeeded-run set sums across `Input` and visually grouped `Output` (`Reasoning`, `Out (excl. reas.)`, `Cons. out`) — identical to `Token save` (no `Total` column).
   - Right: `1` collapsible hypothesis section (`Independence · SX = S × X`) structured identically to the results layout — `Input` on the left and visually grouped `Output` (`Reasoning`, `Out (excl. reas.)`, `Cons. out`) on the right — displaying the two-sided four-arm multiplicative independence p-value in each column (`0` displayed Total-token test blocks; `independence_tokens` retained in `#packet`).
   - Diagonal `NA` masking on `X`, `SX`, and `Independence · SX = S × X` across all `12` sets outside `memory_kv` and `memory_vector`, plus diagonal `NA` on `thinking-off` `Reasoning` independence (where all four arm sums are `0` and the multiplicative ratio is undefined).
4. **Accuracy Independence View (Formatted Like `Accuracy`):**
   - Same `3`-row `<thead>` structure, `14` scoring-set rows (`set_name (n = N)`), grayed-out `n < 30` rows, and zero `All cases` summary row.
   - Left: `Raw accuracy` (`n`, `U`, `S`, `X`, `SX` — identical to `Accuracy`).
   - Right: `Independence · SX = S × X` (`Predicted SX` = multiplicative expectation `(acc_S × acc_X) / acc_U`, and `p (2-sided)`), formatted onto two clean subheading lines so `Side by side` thinking mode fits within a `1650px` viewport with zero horizontal overflow.
   - Diagonal `NA` masking on `X`, `SX`, `Predicted SX`, and `p (2-sided)` across all `12` sets outside `memory_kv` and `memory_vector`.
5. **Hypotheses, Tooltips & Controls:**
   - States **`H0: (M_SX / M_U) = (M_S / M_U) × (M_X / M_U)` (equivalently `M_SX · M_U = M_S · M_X`)**, **`H1: (M_SX / M_U) ≠ (M_S / M_U) × (M_X / M_U)` (equivalently `M_SX · M_U ≠ M_S · M_X`)**, **two-sided**, and **decision level `p = 0.05`** in page subtitles, page heading tooltips, table section headings and tooltips, cell tooltips, panel footers, and `Data & methods`.
   - Every major page and table column-group heading includes a circle-`i` information tooltip button (`button.info-btn` + `#tip-pop`) and every table column-group section includes top-right minimize (`button.sec-min`) and circle-plus (`button.sec-exp`) collapse/expand controls (`7` unique sections on `Independence`: `5` on `Token use`, `2` on `Accuracy`).

---

## 2. Audited Independence P-Values (Exact Match to Retained `#packet` & Canonical CSVs)

All values below are audited directly against `#packet` (`100%` byte-for-byte identical to base commit `c3af391`), independent recomputation from the three canonical CSVs (`SEED = 20261204`, `B = 10,000`, exact integer cross-products), `raw-data/independence_tokens.csv` & `raw-data/independence_accuracy.csv`, and independent fresh-seed `B = 100,000` Monte Carlo verification (`18 / 18` defined tests within normal sampling error, `max |z| = 2.1588`).

### 2.1 Token-Use Independence (`Input` & Grouped `Output`, `both_finished`, `n = 155` Same `case_id`s)

| Mode | Set (`n`) | `Input` (`p`, unrounded) | `Reasoning` (`p`, unrounded) | `Out (excl. reas.)` (`p`, unrounded) | `Cons. out` (`p`, unrounded) | Gate (`p = 0.05`) |
|---|---|---:|---:|---:|---:|---|
| `thinking-on` | `memory_kv (n = 155)` | **`0.651`** (`0.651335`) | **`0.516`** (`0.516348`) | **`0.361`** (`0.361364`) | **`0.379`** (`0.379162`) | Retain all `4` |
| `thinking-on` | `memory_vector (n = 155)` | **`0.051`** (`0.050595`) | **`0.071`** (`0.071393`) | **`0.606`** (`0.605739`) | **`0.401`** (`0.401160`) | Retain all `4` |
| `thinking-off` | `memory_kv (n = 155)` | **`0.176`** (`0.175782`) | **`NA`** (`Σ = 0` on all arms) | **`0.937`** (`0.936706`) | **`0.937`** (`0.936706`) | Retain `3` (`1` `NA`) |
| `thinking-off` | `memory_vector (n = 155)` | **`0.053`** (`0.052995`) | **`NA`** (`Σ = 0` on all arms) | **`0.090`** (`0.090191`) | **`0.090`** (`0.090191`) | Retain `3` (`1` `NA`) |
| Both modes | All other `12` sets | `NA` (`X < 100%`) | `NA` (`X < 100%`) | `NA` (`X < 100%`) | `NA` (`X < 100%`) | Masked `NA` |

- *(Retained non-displayed Total-token independence in `#packet.datasets.independence_tokens` & `raw-data/independence_tokens.csv`: `on | memory_kv = 0.629`, `on | memory_vector = 0.057`, `off | memory_kv = 0.192`, `off | memory_vector = 0.046` — exact match `diff <= 2.8e-17`.)*

### 2.2 Accuracy Independence (`all_ids` & `both_finished` Identical, `n = 155` Same `case_id`s)

| Mode | Set (`n`) | `U` | `S` | `X` | `SX` | `Predicted SX` (`S×X/U`) | Displayed `p (2-sided)` (unrounded, exact int) | `raw-data/independence_accuracy.csv` `p` (float log) | Exact Ties (`B=10k`) | Gate (`p = 0.05`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `thinking-on` | `memory_kv (n = 155)` | `77.4%` | `74.2%` | `79.4%` | `78.1%` | **`76.0%`** | **`0.704`** (`0.704330`) | `0.702130` | `51` (`11` dropped in float) | Retain |
| `thinking-on` | `memory_vector (n = 155)` | `79.4%` | `78.1%` | `83.9%` | `84.5%` | **`82.5%`** | **`0.666`** (`0.666133`) | `0.662934` | `64` (`16` dropped in float) | Retain |
| `thinking-off` | `memory_kv (n = 155)` | `45.2%` | `34.8%` | `52.9%` | `52.3%` | **`40.8%`** | **`0.053`** (`0.052995`) | `0.052795` | `2` (`1` dropped in float) | Retain |
| `thinking-off` | `memory_vector (n = 155)` | `49.7%` | `58.1%` | `49.7%` | `52.9%` | **`58.1%`** | **`0.481`** (`0.480752`) | `0.480152` | `13` (`3` dropped in float) | Retain |
| Both modes | All other `12` sets | numeric | numeric | `NA` | `NA` | `NA` | `NA` | — | — | Masked `NA` |

- **Audit reconciliation note vs. `raw-data/independence_accuracy.csv` & prior prose:** Both `stat_tests.py` (`raw-data/independence_accuracy.csv`) and the dashboard `#packet` use the exact same `SEED = 20261204` length-prefixed SHA-256 bootstrap resamples (`B = 10,000`) and produce identical `predicted_acc_SX_if_multiplicative` values (`diff < 10^-14`). The tiny `0.0002–0.0032` p-value difference arises solely because the dashboard `#packet` evaluates exact integer cross-products (`s_SX * s_U <= s_S * s_X` and `>=`) so all exact ties are retained in both tails, whereas `stat_tests.py` evaluated floating-point `np.log(s_SX) + np.log(s_U) - np.log(s_S) - np.log(s_X) <= 0.0`, losing a fraction of exact ties to IEEE-754 rounding. Neither test flips any `p = 0.05` decision. Separately, a stale prose typo in `reporting/RESEARCH_DOCUMENTATION.md` §5.3 (which previously quoted `0.435`, `0.702`, `0.053`, `0.517`) was corrected during this audit to the audited values (`0.704`, `0.666`, `0.053`, `0.481`).

---

## 3. Source & Dashboard SHA-256 Verification

| Role | Path | SHA-256 | Status |
|---|---|---|---|
| **Base commit dashboard (`c3af391`, no Independence page)** | `reporting/dashboard.html` *(at `c3af391`)* | `ed53d4d163abadc8247256c03a517482a3e4ed5bda1a71197af14374bf89b2f7` | Superseded |
| **Updated reporting dashboard (with Independence page)** | [`reporting/dashboard.html`](dashboard.html) | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` | **UPDATED & AUDITED** |
| **Updated builder copy (byte-identical)** | [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html) | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` | **BYTE-IDENTICAL** |
| **Canonical per-case accuracy & tokens CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **UNCHANGED** |
| **Step-0 pre-payload companion CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **UNCHANGED** |
| **Canonical token component split CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | **UNCHANGED** |

---

## 4. Full Offline Audit & Parity Summary

- **Embedded `#packet` JSON:** `100%` byte-for-byte identical to `c3af391` (`2,111,732` bytes; `19` datasets, `2,594` records, `766` unique length-prefixed SHA-256 PRNG seeds, `official_settlement: false` everywhere).
- **Zero drift on `Token save` & `Accuracy`:** Direct headless-Chrome DOM diff of all `12` interactive states (`3` `Token save` + `9` `Accuracy`; `3,584` data cells + `168` set-label cells) against `c3af391:reporting/dashboard.html` confirms **`0` diffs** across every rendered value, class, and tooltip.
- **`python3 reporting/audit_dashboard_perspectives.py`:** **PASS** (`24` interactive DOM states swept, `5,880` rendered data cells verified [`2,960` numeric + `2,920` `NA`], `256` DOM raw-token additivity checks, `16` collapsible sections tested, `21` live hover-popover checks, `121` heading tooltips verified, `72` small-`n` grayed rows + `264` normal-`n` rows verified, `2,920` unrounded `#packet` checks, `25,016` raw-bill slots verified, `80` fresh-seed `B=100,000` output MC checks [`max |z| = 2.3143`], `18` fresh-seed `B=100,000` independence MC checks [`max |z| = 2.1588`], `0` overlaps, `0` mismatches).
- **`python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py`:** **PASS** (`25,016` slots, `19` datasets / `2,594` records / `862/862` prior parity records, `24` DOM states, `5,880` cells, `256` DOM additivity checks, `0` overlaps, `0` mismatches).
- **`python3 reporting/reproduce_and_verify.py --reproduce-scratch`:** **PASS** (full offline scratch rebuild of all `3` canonical CSVs, all `9` derived statistical CSVs, `603` `verify_stat_tests.py` checks, `7` negative-injection unit tests, and byte-identical `dashboard.html` `485d0050…`, with `0` leftover `*_PROMPT.md` files).

---

## 5. Governance & Git Boundary Confirmation

- **`official_settlement`:** Confirmed `false` everywhere; no official results or READY claims.
- **`main` untouched:** `git rev-parse main` remains `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`.
- **Branch & push boundaries:** Local-only branch `agy/neon-independence-page-2026-12-13` (parent `c3af391771ad3d8e9ad63802e503b5826686ee78`); `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`; no merge, no push, no pull request opened, `pr_open.sh` not run.
