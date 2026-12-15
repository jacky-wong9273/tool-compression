# Documentation Cleanliness & Reproducibility Review Notes (`DOCS_REVIEW_NOTES.md`)

- **Review Date:** `2026-12-15`
- **Review Branch:** `agy/carbon-docs-review-2026-12-15`
- **Starting Commit (Accepted Report Revision):** `fc3fd28b708d1917d38808066eb5fa45c70cb31a`
- **Comparison `main` Tip:** `d6be1969a114c460a09f2d8a9d8f9cc6a868b046` (untouched; not checked out, reset, merged into, or committed onto)
- **Governance & Settlement Status:** `official_settlement = false` across all datasets, scripts, reports, dashboards, and documentation (unofficial study reporting line; **not** official settlement under Evaluation Protocol v1.1 and **not** a READY claim)
- **Execution Mode:** `100%` offline (`0` paid or live model calls, `0` evaluation flies started/resumed/stopped, `0` API keys read or printed; local commit only — not pushed, not merged, no PR opened, `pr_open.sh` not run)

---

## 1. Main-Branch Comparison (`d6be196` vs. Reporting Line `fc3fd28`)

Inspection via `git rev-parse main`, `git ls-tree -r d6be196`, `git show d6be196:README.md`, and `git diff d6be196..fc3fd28` confirms:

1. **Current `main` (`d6be1969a114c460a09f2d8a9d8f9cc6a868b046`) does not yet contain this reporting tree.** Specifically, `d6be196` lacks:
   - the entire [`reporting/`](.) directory (including [`reporting/dashboard.html`](dashboard.html), [`reporting/HOW_TO_REPRODUCE.md`](HOW_TO_REPRODUCE.md), [`reporting/RESEARCH_DOCUMENTATION.md`](RESEARCH_DOCUMENTATION.md), [`reporting/TECHNICAL_DOCUMENTATION.md`](TECHNICAL_DOCUMENTATION.md), [`reporting/reproduce_and_verify.py`](reproduce_and_verify.py), [`reporting/audit_dashboard_perspectives.py`](audit_dashboard_perspectives.py), and the accepted LaTeX/PDF report [`reporting/report/tool-compression-report.tex`](report/tool-compression-report.tex) / [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf));
   - [`REPORTING_CLEANUP.md`](../REPORTING_CLEANUP.md); and
   - [`studies/consolidated-2026-12-11/`](../studies/consolidated-2026-12-11) (the post-`retry39-live` offline-scored outputs, recovered succeeded-run canonical per-case CSVs, component-split CSV, perspectives dashboard builder, and negative-injection token-binding regression suite).
2. Instead, `d6be196` still points at the pre-retry 4 December `studies/unofficial-on-off-stat-tests-2026-12-04/` files (`SETTLEMENT.md`, `REPORT.md`, `CONSOLIDATED-OFFICIAL-RESULTS.md`, and mixed pre-retry dashboard `771021dd…`), which were later superseded and cleaned on this reporting line (`29` commits ahead of `d6be196` at `fc3fd28`).
3. **Conclusion:** All documentation, canonical succeeded-run datasets, builders, verifiers, and LaTeX source needed to reproduce the reported study live on this reporting line (`fc3fd28` and this review commit), **not** on the current `main` tip `d6be196`.

---

## 2. Scope of Documentation & Artifacts Checked

Reviewed in full against the committed files at `fc3fd28`:

- **Root entry & cleanup ledger:** [`README.md`](../README.md), [`REPORTING_CLEANUP.md`](../REPORTING_CLEANUP.md), [`pyproject.toml`](../pyproject.toml)
- **Core reporting guides & runners:** [`reporting/HOW_TO_REPRODUCE.md`](HOW_TO_REPRODUCE.md), [`reporting/RESEARCH_DOCUMENTATION.md`](RESEARCH_DOCUMENTATION.md), [`reporting/TECHNICAL_DOCUMENTATION.md`](TECHNICAL_DOCUMENTATION.md), [`reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md), [`reporting/reproduce_and_verify.py`](reproduce_and_verify.py), [`reporting/audit_dashboard_perspectives.py`](audit_dashboard_perspectives.py)
- **Accepted study report & editorial revision notes:** [`reporting/report/tool-compression-report.tex`](report/tool-compression-report.tex), [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf), and process-history notes [`ACADEMIA_REPORT_REVIEW.md`](report/ACADEMIA_REPORT_REVIEW.md), [`REVIEW_FIX_NOTES.md`](report/REVIEW_FIX_NOTES.md), [`SHORTEN_NOTES.md`](report/SHORTEN_NOTES.md), [`ROUND2_FIX_NOTES.md`](report/ROUND2_FIX_NOTES.md)–[`ROUND6_FIX_NOTES.md`](report/ROUND6_FIX_NOTES.md)
- **Dashboard milestone audits:** [`reporting/INDEPENDENCE_PAGE_AUDIT.md`](INDEPENDENCE_PAGE_AUDIT.md), [`reporting/DASHBOARD_PERSPECTIVES_AUDIT.md`](DASHBOARD_PERSPECTIVES_AUDIT.md), [`reporting/SET_N_LABELS_AUDIT.md`](SET_N_LABELS_AUDIT.md), [`reporting/SUMMARY_ROW_REMOVAL_AUDIT.md`](SUMMARY_ROW_REMOVAL_AUDIT.md)
- **Study package READMEs, scripts & milestone reports under `studies/`:** [`studies/unofficial-on-off-stat-tests-2026-12-04/README.md`](../studies/unofficial-on-off-stat-tests-2026-12-04/README.md), [`studies/consolidated-2026-12-11/TRACES_INDEX.md`](../studies/consolidated-2026-12-11/TRACES_INDEX.md), [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md), [`studies/consolidated-2026-12-11/package-fix-2026-12-12/PACKAGE_FIX_REPORT.md`](../studies/consolidated-2026-12-11/package-fix-2026-12-12/PACKAGE_FIX_REPORT.md), [`studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md), plus `verify_stat_tests.py`, `stat_tests.py`, `build_dashboard_data.py`, `build_reaudit_split_dashboard.py`, and `verify_succeeded_token_binding.py`
- **Root Protocol v1.1 & Week 1 specification documents:** [`Controlled_Tool_Description_Compression_Proposal_Revised.tex`](../Controlled_Tool_Description_Compression_Proposal_Revised.tex), [`EVALUATION-PROTOCOL-v1.1.md`](../EVALUATION-PROTOCOL-v1.1.md), [`OPERATIONAL-NOTE-v1.1.md`](../OPERATIONAL-NOTE-v1.1.md), [`Controlled_Tool_Description_Compression_Agent_Plan.md`](../Controlled_Tool_Description_Compression_Agent_Plan.md), [`SPECIFICATION.md`](../SPECIFICATION.md), [`FLOAT_SUFFIX_INSPECTION.md`](../FLOAT_SUFFIX_INSPECTION.md), [`evidence/WEEK1_EVIDENCE_PACKET.md`](../evidence/WEEK1_EVIDENCE_PACKET.md), and [`tests/`](../tests)

---

## 3. Issues Found During Audit

1. **Omission of the accepted study report (`reporting/report/tool-compression-report.{tex,pdf}`):**
   - Confirmed the coordinator's observation: because `README.md`, `REPORTING_CLEANUP.md`, `reporting/HOW_TO_REPRODUCE.md`, `reporting/RESEARCH_DOCUMENTATION.md`, `reporting/TECHNICAL_DOCUMENTATION.md`, `studies/unofficial-on-off-stat-tests-2026-12-04/README.md`, and `studies/consolidated-2026-12-11/TRACES_INDEX.md` were last updated at commit `abc5099` (prior to the LaTeX report commits `c8f42c5..fc3fd28`), **none** of those hub or reproduction documents mentioned `reporting/report/tool-compression-report.tex` (`e25fb9a9…`), `reporting/report/tool-compression-report.pdf` (`80a3ceb8…`), or the offline `pdflatex` commands required to rebuild and verify the 12-page report PDF.
2. **Standalone git-checkout vs. study-host `/home/box/cos/` boundary ambiguity in `reporting/HOW_TO_REPRODUCE.md`:**
   - Section 2.2 (line 52) previously stated that all of Steps 4 and 5 required only in-repository files and ran without `/home/box/cos/` mounted. In fact, while `stat_tests.py`, `build_dashboard_data.py`, `build_reaudit_split_dashboard.py`, and `pdflatex` compilation run purely from the committed repository files, the third command in Step 4 (`verify_stat_tests.py`) and `reproduce_and_verify.py` (via `verify_succeeded_token_binding.py --verify-rerun`) read the host-mounted `/home/box/cos/` full-set `bills.jsonl` and BFCL `result/`/`score/` trees.
3. **Bare `python` / `pytest` CLI invocations in `README.md` Section 2 and `FLOAT_SUFFIX_INSPECTION.md`:**
   - `README.md` (lines 69–82) and `FLOAT_SUFFIX_INSPECTION.md` (line 43) invoked `python -m tool_compression ...` (without `python3` or `PYTHONPATH=src`). On clean Linux hosts where only `/usr/bin/python3` is installed on `PATH` (including this machine), bare `python` fails with `command not found`, whereas `PYTHONPATH=src python3 -m tool_compression ...` succeeds out of the box without requiring a `python` symlink or editable install.
4. **Process-history / editorial revision notes vs. reproduction guides not clearly separated:**
   - `reporting/report/` contains both the accepted report (`tool-compression-report.tex` and `.pdf`) and `8` historical peer-review / round-by-round revision logs (`ACADEMIA_REPORT_REVIEW.md`, `REVIEW_FIX_NOTES.md`, `SHORTEN_NOTES.md`, `ROUND2_FIX_NOTES.md`–`ROUND6_FIX_NOTES.md`, five of which cite external review-loop scratch files under `/workspace/tc-report-loop-2026-12-14/`). Without a clear boundary in `README.md`, a reader browsing `reporting/` and `reporting/report/` could confuse historical audit/fix logs with active reproduction instructions. (No stray `*_PROMPT.md`, untracked scratch, or forbidden mixed-token artifacts were present anywhere in the tree.)
5. **Minor alignment and stale-reference items:**
   - `reporting/RESEARCH_DOCUMENTATION.md` §1 summarized editor `S` as `"Compresses each tool description independently, one tool at a time, with no cross-tool cues"` without noting `S`'s request-order prefix deduplication of verbatim suite preambles, membership sentences, and language hints documented in `tool-compression-report.tex` §3.1; §2 and §5.2 also benefited from explicit cross-references to the pre-experiment `11` primary (`n >= 30`) vs. `3` exploratory (`n < 30`) set partition and the displayed `Input` + two-tailed `Output` tables.
   - `REPORTING_CLEANUP.md` §3.1 (line 52) cited intermediate dashboard hash `ed53d4d1…` at `c3af391` without noting its subsequent supersession by `485d0050…` when `Independence` was restored on `abc5099`.
   - `studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md` §3 (line 49) still referenced `862` embedded dashboard records and removed files `METHODS.md` and `AUDIT.md` instead of the current `2,594` records (`19` datasets) in `reporting/dashboard.html` (`485d0050…`).
   - `studies/consolidated-2026-12-11/TRACES_INDEX.md` line 27 had a minor `Historicalarchive` spacing typo, and `studies/unofficial-on-off-stat-tests-2026-12-04/README.md` mixed a subdirectory-relative `scripts/` heading with repository-relative paths.

---

## 4. Documentation Changes Made (Zero Protected Artifacts Altered)

1. **[`README.md`](../README.md):**
   - Added a **`Study Report (LaTeX & Compiled PDF)`** section at the top of the reporting hub linking [`reporting/report/tool-compression-report.pdf`](report/tool-compression-report.pdf) (`80a3ceb8…`) and [`reporting/report/tool-compression-report.tex`](report/tool-compression-report.tex) (`e25fb9a9…`) with a scratch two-pass `pdflatex` rebuild snippet that never overwrites the committed PDF.
   - Separated the three core guides (`RESEARCH_DOCUMENTATION.md` + companion `INPUT_SAVE_EXPLANATION_HYPOTHESES.md`, `TECHNICAL_DOCUMENTATION.md`, `HOW_TO_REPRODUCE.md`) from a dedicated **`Process-History, Audit & Editorial Records (Provenance Only — Not Reproduction Instructions)`** subsection covering `REPORTING_CLEANUP.md`, `reporting/*_AUDIT.md`, `reporting/DOCS_REVIEW_NOTES.md`, `reporting/report/*.md`, and the `studies/consolidated-2026-12-11/` milestone reports. (Left all historical notes and study evidence intact.)
   - Updated Section 2 scaffold CLI commands from bare `python` / `pip` / `pytest` to `python3 -m pip`, `python3 -m pytest`, and `PYTHONPATH=src python3 -m tool_compression {manifest, inspect-suffix, groups}`.
2. **[`reporting/HOW_TO_REPRODUCE.md`](HOW_TO_REPRODUCE.md):**
   - Added `reporting/report/tool-compression-report.tex` and `reporting/report/tool-compression-report.pdf` (with SHA-256 digests) to §1 and §2.1.
   - Clarified the standalone git-checkout vs. study-host `/home/box/cos/` boundary in §2.2 and §4 Step 4 (`Step 4a` `stat_tests.py` and `Step 4b` `build_dashboard_data.py` are standalone CSV-only; `Step 4c` `verify_stat_tests.py` cross-checks against `/home/box/cos/` raw bill ledgers).
   - Added **Step 6 (`Compile & Verify the Accepted 12-Page Study Report PDF`)** with isolated scratch two-pass `pdflatex` compilation and `pdfinfo`, `pdftotext`, and 150-DPI `pdftoppm` page-by-page verification against the committed PDF (renumbering scratch cleanup to Step 7).
3. **[`reporting/RESEARCH_DOCUMENTATION.md`](RESEARCH_DOCUMENTATION.md) & [`reporting/TECHNICAL_DOCUMENTATION.md`](TECHNICAL_DOCUMENTATION.md):**
   - Linked `reporting/report/tool-compression-report.{pdf,tex}` (with SHA-256 digests) in both headers; aligned `RESEARCH_DOCUMENTATION.md` §1 `Arm S` description (`s-rules-2026-11-27` request-order compression + verbatim prefix suite/hint deduplication without sibling name/schema inspection or contrast cues), §2 (`11` primary `n >= 30` vs. `3` exploratory `n < 30` sets), §5.1 (explicitly noting ledger totals carry no `All cases` arm-comparison summary row), and §5.2 (cross-referencing the displayed `Input` + two-tailed `Output` tables vs. retained `Total` / `Pre-payload` records).
4. **[`REPORTING_CLEANUP.md`](../REPORTING_CLEANUP.md), [`studies/unofficial-on-off-stat-tests-2026-12-04/README.md`](../studies/unofficial-on-off-stat-tests-2026-12-04/README.md), [`studies/consolidated-2026-12-11/TRACES_INDEX.md`](../studies/consolidated-2026-12-11/TRACES_INDEX.md), [`studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md`](../studies/consolidated-2026-12-11/retry-score-2026-12-11/OUTPUTS.md), and [`FLOAT_SUFFIX_INSPECTION.md`](../FLOAT_SUFFIX_INSPECTION.md):**
   - Indexed `reporting/report/tool-compression-report.{pdf,tex}` and `reporting/DOCS_REVIEW_NOTES.md`, clarified `ed53d4d1…` supersession by `485d0050…` in `REPORTING_CLEANUP.md`, updated the stale `862`-record / `METHODS.md` / `AUDIT.md` line in `OUTPUTS.md`, fixed `Historical archive` in `TRACES_INDEX.md`, clarified the repo-relative `scripts/` heading in `studies/unofficial-on-off-stat-tests-2026-12-04/README.md`, and updated `FLOAT_SUFFIX_INSPECTION.md` to `PYTHONPATH=src python3 -m tool_compression inspect-suffix`.

**Protected files verified bit-for-bit untouched (`0` bytes changed):**
- `reporting/report/tool-compression-report.tex`: `e25fb9a9dda36a6425e835e89d30c48c0de059db9ed08e2101d9ceaf87d14a8b`
- `reporting/report/tool-compression-report.pdf`: `80a3ceb89a444b422cd7a82a1393671cd459a8abd65ad23daa9b829809258d14`
- `reporting/dashboard.html` & builder `dashboard.html`: `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`
- `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`: `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`
- `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`: `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6`
- `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`: `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db`

---

## 5. Standing Constraints Audit

All five standing governance and presentation constraints were audited across all markdown files, LaTeX source, HTML dashboards, JSON packets, and CSVs:

1. **Exact succeeded-run tokens, never USD cost or cache-hit discounts:** Respected everywhere (`prompt_tokens`, `reasoning_tokens`, `output_tokens` bound strictly to the single succeeded session matching BFCL `*_result.json`).
2. **Failed trials excluded from results:** Respected everywhere (`0` failed/interrupted earlier-session tokens and `0` non-scoring `*_prereq_*` rows or tokens in scored tables; all 4 multi-session `thinking-off` slots bind strictly to their single succeeded session).
3. **No `All cases` summary row:** Respected across `reporting/dashboard.html` (`Token save`, `Accuracy`, `Independence` — verified in headless Chrome across all `24` DOM states) and `reporting/report/tool-compression-report.pdf` (Tables 1–7 and Figure 1); docs mention `All cases` only to record its intentional absence/removal.
4. **No official settlement or READY claim:** Respected everywhere (`0` claims of official settlement or `READY`).
5. **`official_settlement` stays `false`:** Verified `false` across `6,254 / 6,254` canonical CSV rows, `19 / 19` `#packet` datasets (`2,594` records), `verify_result.json`, `evaluate_summary.json`, and all documentation (`0` occurrences of `official_settlement = true`).

---

## 6. Offline Reproduction Commands Executed & Results

**Overall Reproduction Verdict:** **SUCCEEDED (`100%` pass across all offline reproduction, PDF compilation, DOM audit, and unit-test commands; `0` committed result files overwritten).**

| Command Executed (from Repository Root) | Exit Code | Verified Result |
|---|---:|---|
| `python3 reporting/reproduce_and_verify.py` | `0` | Verified committed SHA-256 digests (`90cb5c30…`, `0ab8961c…`, `ba5d3fc2…`, `485d0050…`), `6,254` rows, `25,016` finished slots (`0` unfinished), all `4` multi-session `thinking-off` succeeded-run slots, token component additivity, `0` forbidden hashes or `*_PROMPT.md` files, `official_settlement: false`, and `7 / 7` negative-injection unit tests + rerun checks. |
| `python3 reporting/reproduce_and_verify.py --reproduce-scratch` | `0` | Rebuilt `per_case_accuracy_tokens.csv` (`90cb5c30…`), `per_case_step0_pre_payload_tokens.csv` (`0ab8961c…`), `per_case_token_components.csv` (`ba5d3fc2…`), all `9` derived statistical test CSVs, `verify_stat_tests.py` (`603 / 603` checks, `0` failed), and `dashboard.html` (`485d0050…`) in an isolated temp directory with `all_exact_byte_matches: true`. |
| Scratch two-pass `pdflatex -interaction=nonstopmode -halt-on-error tool-compression-report.tex` + `pdftotext` & `pdftoppm -png -r 150` comparison vs. committed `reporting/report/tool-compression-report.pdf` | `0` | Produced `12`-page A4 PDF (`224,521` bytes — exact same byte length as committed PDF `80a3ceb8…`), `0` LaTeX warnings, `0` overfull boxes, `100%` exact `pdftotext` match (`70,575` chars), and `12 / 12` bit-for-bit identical 150-DPI rendered PNG pages (only the `72` PDF `/CreationDate`, `/ModDate`, and trailer `/ID` metadata bytes differ). |
| Scratch Step 1: `build_eval_out.py --eval-out <tmp>` + offline `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 ... -m tool_compression.clean_start evaluate --thinking off` | `0` | Byte-for-byte SHA-256 match on all `4` merged result & offline BFCL score JSON files (`154d94a3…`, `1f73de74…`, `2a1f91f7…`, `36b19a98…`). |
| Scratch standalone CSV-only Step 4a & 4b: `stat_tests.py --data-dir <tmp>` + `build_dashboard_data.py --data-dir <tmp> --out-json <tmp>/dashboard_data.json` | `0` | Regenerated all `9` statistical CSVs and `dashboard_data.json` (`73bd192240ff56791f1988faf099cce98a7336d4c24e2d9434f7c574bc4b5d29`) solely from committed canonical CSVs without `/home/box/cos/`. |
| `python3 reporting/audit_dashboard_perspectives.py` | `0` | Swept `24` headless-Chrome DOM states, `5,880` rendered cells (`2,960` numeric + `2,920` `NA`), `16` collapsible sections, `21` hover popovers, `121` heading tooltips, `25,016` bill-bound slots, `80` output + `18` independence fresh-seed `B = 100,000` MC checks; `0` overlaps, `0` summary rows, `0` mismatches. |
| `python3 studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/verify_reaudit_split_dashboard.py` | `0` | Verified `25,016` slots against raw `bills.jsonl` (`0` errors), `19` `#packet` datasets (`2,594` records, `862 / 862` prior parity records), `24` DOM states, `5,880` cells, `256` DOM additivity checks; `0` mismatches. |
| `PYTHONPATH=src python3 -m tool_compression {manifest, inspect-suffix, groups}` & offline `pytest -q` (`36` tests) | `0` | All `3` unpaid Evaluation Protocol v1.1 scaffold CLI commands and all `36 / 36` unit tests in `tests/` passed offline with zero model or network calls. |

---

## 7. Contact Details Added After Review (`2026-12-15`)

After this documentation review finished, the contact block requested by Wong On Bond was added on the same local branch without changing the accepted report PDF/tex hashes:

- **Name:** Wong On Bond
- **UID:** `3035687479`
- **Email:** `obwong.jacky@connect.hku.hk` (HKU Connect; Outlook was not substituted)
- **Files updated for contact only:** [`README.md`](../README.md), [`Controlled_Tool_Description_Compression_Agent_Plan.md`](../Controlled_Tool_Description_Compression_Agent_Plan.md), [`Controlled_Tool_Description_Compression_Proposal_Revised.tex`](../Controlled_Tool_Description_Compression_Proposal_Revised.tex), [`pyproject.toml`](../pyproject.toml)
- **Later name correction:** Jacky asked at 4:39 PM HKT on 15 Dec 2026 to change the name directly. The accepted report author line was then changed from `Jacky Wong` to `Wong On Bond`. UID `3035687479` and `obwong.jacky@connect.hku.hk` were left as they were. Extracted PDF text differs from the `fc3fd28` report only in that author name.
- **Current report hashes after the AI-use acknowledgement was moved to the end of the contents, just before the references, at 11:33 PM HKT on 15 Dec 2026:** tex `5a4125407236b2fcb74bf22fb1ff07d28505d2196507334b37e57ef6322eeade`, PDF `5d0fe404d496741ff056846ebc863665895eb73ec5dd858c09e05c5e24995ec7` (`224,590` bytes, 12 pages, A4). The hashes recorded in sections above are the earlier `fc3fd28` review hashes.

