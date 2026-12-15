# Summary-Row Removal Audit (`SUMMARY_ROW_REMOVAL_AUDIT.md`)

- **Audit Date:** `2026-12-13`
- **Branch:** `agy/neon-remove-summary-rows-2026-12-13`
- **Base Commit:** `0bfacecaeeef15289870b77c58520b148a468cf3` (`0bfacec`)
- **Settlement Status:** `official_settlement: false` everywhere (unofficial study reporting package; **not** official settlement and **not** a READY claim)
- **Rationale for Removal:** Per Jacky's decision at 6:49 PM HKT on `2026-12-13`, the `All cases` summary row has no representative significance and its weighting calculation is flawed because weighting solely by case count `n` disregards turn and task complexity across single-turn, multi-turn, and agentic-memory benchmarks.

---

## 1. Scope of Changes & Preserved Elements

### Removed
- Removed the `All cases` summary row (`tr.sum-row`, `data-row="summary"`) from both result dashboards across all interactive modes and pairing options:
  - **`Token save`** (`Thinking on`, `Thinking off`, `Side by side`)
  - **`Accuracy`** (`Thinking on`, `Thinking off`, `Side by side` × `Auto`, `all_ids`, `both_finished`)
- Removed all summary-row labels (`All cases`, `n-wt avg`, `n-wt · n=310`, `2 sets · n=310`, `pooled · n=3,127`, `14 sets`), summary-only CSS classes (`tr.sum-row`, `.sum-lbl`, `.sum-sub`, `.sum-tag`), summary-only JS rendering helpers, summary-only tooltips, subtitles, panel footnotes, and `Data & methods` summary-row prose from [`build_reaudit_split_dashboard.py`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/build_reaudit_split_dashboard.py) and rebuilt both byte-identical dashboard HTML files.
- Removed the flawed `n`-weighted summary packet generators (`compute_summary_accuracy_row`, `compute_summary_tokens_row`) and their unused packet datasets (`summary_accuracy`, `summary_tokens`), leaving `#packet` cleanly with the `19` core/reference datasets (`2,594` records).
- Updated verifiers and reporting documentation so they no longer require or describe the `All cases` summary row as part of the dashboards, and explicitly assert its absence.

### Preserved Unchanged
- **All `14` scoring-set rows** on both `Token save` and `Accuracy` (exact values, significance highlighting, `NA` masking, and cell hover tooltips unchanged from `0bfacec`).
- **Input-save explanation review:** [`reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md) preserved (subsequently annotated with the small-sample `live_parallel` limitation and hypothesis framing note on `agy/carbon-reporting-ready-2026-12-13`).
- **Perspectives layout & navigation (at `f38082d`):** `Overview` and `Independence` were omitted from navigation and views at `f38082d` (`RESULTS`: `Token save`, `Accuracy`; `REFERENCE`: `Data & methods`; `Independence` was later restored as a single-page `Token use` / `Accuracy` toggle view on `agy/neon-independence-page-2026-12-13`, see [`INDEPENDENCE_PAGE_AUDIT.md`](INDEPENDENCE_PAGE_AUDIT.md), while keeping `All cases` summary rows removed); heading information tooltips (`button.info-btn` + `#tip-pop`), `Input` one-tailed five columns (`0% | 10% | 15% | 20% | @ p=0.05`), `Output` two-tailed sign-flip p-values only (`Reasoning`, `Out excl. reas.`, `Cons. out`), `Accuracy` `H0`/`H1` hypotheses, `X`/`SX` diagonal `NA` masking outside `memory_kv` and `memory_vector`, minimize (`button.sec-min`) and circle-plus (`button.sec-exp`) controls, and `Thinking on` / `Thinking off` / `Side by side` modes were all preserved.
- **Canonical CSVs:** All three canonical per-case CSVs remain untouched with unchanged SHA-256 digests.

---

## 2. Artifact & Canonical Source SHA-256 Verification

| Role | Path | SHA-256 | Status |
|---|---|---|---|
| **Base commit dashboard (with summary rows)** | `reporting/dashboard.html` *(at `0bfacec`)* | `7425d66cf8c6bf13861a2da53396f459a632a66be4882e4f3d8007dc18f0d179` | Superseded (summary rows removed) |
| **Updated reporting dashboard at `f38082d` (14 set rows only)** | `reporting/dashboard.html` *(at `f38082d`; subsequently updated in `f7b5089` to `ed53d4d1…` with set `n` labels & `n < 30` graying and on `agy/neon-independence-page-2026-12-13` to `485d0050…` with the restored `Independence` page, keeping summary rows removed)* | `6b48f7bc66f571273b9d5d2fd41df3277979fade90da3772d0c55547912db991` | **AUDITED AT `f38082d`** *(byte-identical to perspectives baseline `c0af35b`)* |
| **Updated builder copy at `f38082d` (byte-identical)** | `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` *(at `f38082d`; current tip `485d0050…`)* | `6b48f7bc66f571273b9d5d2fd41df3277979fade90da3772d0c55547912db991` | **BYTE-IDENTICAL** |
| **Input-save explanation hypotheses review** | [`reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md) | *(see current tip for added limitation/hypothesis header note)* | **PRESERVED** |
| **Canonical per-case accuracy & tokens CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **UNCHANGED** |
| **Step-0 pre-payload companion CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **UNCHANGED** |
| **Canonical token component split CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | **UNCHANGED** |

---

## 3. Direct Headless-Chrome DOM & `#packet` Diff Audit Against `0bfacec`

Both `git show 0bfacec:reporting/dashboard.html` (`7425d66c…`) and the updated [`reporting/dashboard.html`](dashboard.html) (`6b48f7bc…`) were rendered in headless Chrome (`playwright-core` + `/usr/bin/google-chrome`, `1650×1000` viewport, `0` console/page errors) across all **`12` interactive table states** and `Data & methods`, comparing every cell (`textContent`, CSS `className`, and hover `title` tooltip) of rows `0..13`:

| View | State | Rows at `0bfacec` | Rows After Removal | Summary DOM Selectors (`tr.sum-row`, `[data-row="summary"]`, `.sum-tag`, `.sum-lbl`, `.sum-sub`) | Set-Row Data Cells Compared (`0bfacec` vs. New) | Set-Row Diffs (`text` / `class` / `title`) |
|---|---|---:|---:|---:|---:|---:|
| **`Token save`** | `on` | `15` | **`14`** | **`0`** | `560` | **`0`** |
| **`Token save`** | `off` | `15` | **`14`** | **`0`** | `560` | **`0`** |
| **`Token save`** | `side` | `15` | **`14`** | **`0`** | `1,120` | **`0`** |
| **`Accuracy`** | `on \| auto` | `15` | **`14`** | **`0`** | `112` | **`0`** |
| **`Accuracy`** | `on \| all_ids` | `15` | **`14`** | **`0`** | `112` | **`0`** |
| **`Accuracy`** | `on \| both_finished` | `15` | **`14`** | **`0`** | `112` | **`0`** |
| **`Accuracy`** | `off \| auto` | `15` | **`14`** | **`0`** | `112` | **`0`** |
| **`Accuracy`** | `off \| all_ids` | `15` | **`14`** | **`0`** | `112` | **`0`** |
| **`Accuracy`** | `off \| both_finished` | `15` | **`14`** | **`0`** | `112` | **`0`** |
| **`Accuracy`** | `side \| auto` | `15` | **`14`** | **`0`** | `224` | **`0`** |
| **`Accuracy`** | `side \| all_ids` | `15` | **`14`** | **`0`** | `224` | **`0`** |
| **`Accuracy`** | `side \| both_finished` | `15` | **`14`** | **`0`** | `224` | **`0`** |
| **Total** | **`12` states** | **`180` rows** (`168` set + `12` summary) | **`168` rows** (`14` sets/state) | **`0`** | **`3,584` data cells** (`1,820` numeric + `1,764` `NA`) + `168` set-label cells | **`0`** |

### Key Diff Confirmations
1. **Both summary rows completely gone:** `256` summary-row data cells rendered across the `12` states at `0bfacec` (`160` on `Token save` + `96` on `Accuracy`) are completely removed. Every state renders strictly the `14` catalog sets (`multiple` through `memory_rec_sum`).
2. **Zero summary labels or summary-only tooltip text remaining:** Sweeping all `12` rendered table states (visible text, page headings/subtitles, panel footnotes, column-group heading tooltips, and cell tooltips), `Data & methods`, and the entire raw HTML source of `reporting/dashboard.html` returned **`0` hits** for `All cases`, `All-cases`, `n-wt avg`, `n-wt · n=310`, `2 sets · n=310`, `pooled · n=3,127`, `summary row`, `n-weighted`, `ALL_CASES_SUMMARY`, `tr.sum-row`, and `sum-tag`.
3. **100% set-row invariance vs. `0bfacec`:** Every single one of the `3,584` rendered set-row data cells (`1,820` numeric + `1,764` `NA`) and `168` set-label cells across all `12` states matches `0bfacec` with **`0` differences** in displayed text, CSS classes (`.sig`, `.na`, `.bnd`, `.out-cell`, `.out-first`), and hover tooltips.
4. **100% `#packet` dataset invariance vs. `0bfacec`:** All `19` scoring and retained reference datasets (`2,594` records total) in `#packet` are **bit-for-bit identical** to `0bfacec` (`0` record changes); only `summary_accuracy` (`4` records) and `summary_tokens` (`2` records) were removed.

---

## 4. Offline Verification Suite Results

All repository offline verification and reproduction commands were executed after updating the builder, dashboards, verifiers, and documentation:

| Command | Result | Verified Counts |
|---|---|---|
| `python3 reporting/audit_dashboard_perspectives.py` | **PASS** (`exit 0`) | `0` mismatches across `3,584` rendered DOM cells (`1,820` numeric + `1,764` `NA`), `12` states, `9` collapsible sections (minimize + circle-plus), `12` live hover-popover checks, `65` heading tooltips, `2,884` unrounded `#packet` checks (`19` datasets, `2,594` records), `25,016` bill slots, `80` fresh-seed `B=100,000` MC output checks (`max \|z\| = 2.3143`), `0` header overlaps, `0` summary-row selectors/labels |
| `python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py` | **PASS** (`exit 0`) | `25,016` scored slots verified against raw `bills.jsonl` (`0` errors); `19` datasets (`2,594` records, `862/862` prior audited parity records identical, `46` zero-control-sum `NA` records); `12` states, `3,584` DOM cells, `128` DOM output-additivity checks, `0` overlaps, `0` mismatches |
| `python3 reporting/reproduce_and_verify.py --reproduce-scratch` | **PASS** (`exit 0`) | `6,254` rows, `25,016` scoring slots, `0` unfinished slots; `verify_succeeded_token_binding.py --verify-rerun` passed (7 synthetic negative-injection tests + 4 multi-session slots); scratch rebuild reproduced all `3` canonical CSVs, all `9` derived statistical tables, and `dashboard.html` (`6b48f7bc…`) with `all_exact_byte_matches: true` and `603` `verify_stat_tests` checks |
| `PYTHONPATH=src python3 -m tool_compression {manifest, inspect-suffix, groups}` | **PASS** (`exit 0`) | Unpaid Protocol v1.1 scaffold commands succeed offline with zero model/network calls |

---

## 5. Governance & Git Boundary Confirmation

- **`official_settlement`:** Confirmed `false` across all `6,254` canonical CSV rows, `#packet` top-level metadata, all `2,594` embedded dataset records, and all verification outputs. No official results or READY claims are made.
- **`main` untouched:** `git rev-parse main` remains `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`.
- **Branch & push boundaries:** Committed locally on branch `agy/neon-remove-summary-rows-2026-12-13` (`f38082d`); `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`; nothing merged, nothing pushed, no pull request opened.
