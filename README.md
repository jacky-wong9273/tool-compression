# tool-compression

Reporting repository and Evaluation Protocol v1.1 scaffold for description-only compression of native function-calling tool schemas.

Governance pin: `official_settlement` is `false` across all datasets, scripts, reports, and dashboards in this repository.

---

## 1. 14-Set BFCL v4 Thinking-On & Thinking-Off Study — Reporting Hub (`official_settlement = false`)

All reporting results count **succeeded-run tokens only** (exact integer provider tokens, zero cache-hit discounting, zero USD conversion, zero failed/interrupted earlier-session tokens mixed into retried slots) across all **14 scoring sets** (`3,127` scoring cases per thinking mode, `6,254` per-case rows, `25,016` scoring slots, **`0` unfinished scoring slots**).

### Dashboard

- **Reporting dashboard (`Token save`, `Accuracy` & `Independence` perspectives, self-contained HTML):** [`reporting/dashboard.html`](reporting/dashboard.html)
  - SHA-256: `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` (mirrored byte-for-byte at [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html))
  - Open directly in any browser (no local web server or network access needed).

### Documentation (Three Kinds)

1. **Research documentation** (study arms `U / S / X / SX`, the 14 scoring sets, hypotheses, same-ground rule, succeeded-run token counting, and reported results): [`reporting/RESEARCH_DOCUMENTATION.md`](reporting/RESEARCH_DOCUMENTATION.md)
2. **Technical documentation** (scoring, BFCL sequence-bound succeeded-session token binding, token components, pairing rules, statistical estimators, collision-free SHA-256 PRNG seeds, and `NA` rules): [`reporting/TECHNICAL_DOCUMENTATION.md`](reporting/TECHNICAL_DOCUMENTATION.md)
3. **How-to documentation** (100% offline commands and file paths to verify and reproduce the cleaned CSVs, statistical tables, and reporting dashboard with zero paid calls): [`reporting/HOW_TO_REPRODUCE.md`](reporting/HOW_TO_REPRODUCE.md)

Supporting audit & cleanup records:
- Independence dashboard page restoration & independent audit (`0` mismatches across `24` DOM states, `5,880` rendered cells, `16` collapsible sections, `21` hover popovers, `121` heading tooltips, `2,920` unrounded `#packet` checks, `18` fresh-seed `B=100,000` independence MC checks, and `0` drift on `Token save` / `Accuracy` vs. `c3af391`): [`reporting/INDEPENDENCE_PAGE_AUDIT.md`](reporting/INDEPENDENCE_PAGE_AUDIT.md)
- Independent dashboard perspectives & two-sided output test audit (`Token save` & `Accuracy` perspectives, heading tooltips, collapsible sections, and two-sided output sign-flip p-values): [`reporting/DASHBOARD_PERSPECTIVES_AUDIT.md`](reporting/DASHBOARD_PERSPECTIVES_AUDIT.md)
- Set `n` labels & small-`n` graying audit (confirms `set_name (n = N)` labels on all `14` scoring sets, readable graying on sets with `n < 30`, continued absence of the `All cases` summary row, and `0` drift across all `3,584` scored cells vs. `f38082d`): [`reporting/SET_N_LABELS_AUDIT.md`](reporting/SET_N_LABELS_AUDIT.md)
- Summary-row removal audit (confirms removal of the `All cases` summary row from both `Token save` and `Accuracy` and `0` drift across all `14` scoring-set rows vs. `0bfacec`): [`reporting/SUMMARY_ROW_REMOVAL_AUDIT.md`](reporting/SUMMARY_ROW_REMOVAL_AUDIT.md)
- Study limitations (`live_parallel` `n = 2` small-sample sign-flip limitation) & input token-save explanation hypotheses (`memory_rec_sum` and `memory_vector` hypotheses for limitations/future work, not procedural flaws or proven causes): [`reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md) (and [`reporting/RESEARCH_DOCUMENTATION.md`](reporting/RESEARCH_DOCUMENTATION.md) §6)
- Reporting cleanup report: [`REPORTING_CLEANUP.md`](REPORTING_CLEANUP.md)
- Raw token component split & `thinking-off` reasoning `null -> 0` forensic report: [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md`](studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md)

### Run Results (`studies/consolidated-2026-12-11/`)

- **Canonical per-case accuracy & succeeded-run tokens CSV:** [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) (`SHA-256: 90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`)
- **Step-0 pre-payload companion CSV (`bills × P(0,0)`):** [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) (`SHA-256: 0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6`)
- **Per-case token component split CSV (`Input`, `Reasoning`, `Sole output`, `Consolidated output`, `Total`):** [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) (`SHA-256: ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db`)
- **Derived tidy statistical test tables & verification manifest:** [`studies/consolidated-2026-12-11/raw-data/`](studies/consolidated-2026-12-11/raw-data)
- **Selective retry-39 inputs & offline-scored BFCL outputs:** [`studies/consolidated-2026-12-11/retry-score-2026-12-11/`](studies/consolidated-2026-12-11/retry-score-2026-12-11)
- **Index of external read-only full-set run outputs:** [`studies/consolidated-2026-12-11/TRACES_INDEX.md`](studies/consolidated-2026-12-11/TRACES_INDEX.md)

*(Pre-retry, mixed-token, and rejected-additive intermediary files are excluded from this reporting tree and archived solely on local reference branch `agy/reference-mixed-token-intermediaries-2026-12-12`.)*

### Reusable Offline Package Entry Points

- **Unified offline verification & scratch-reproduction runner:** [`reporting/reproduce_and_verify.py`](reporting/reproduce_and_verify.py) (plus independent perspectives-dashboard auditor [`reporting/audit_dashboard_perspectives.py`](reporting/audit_dashboard_perspectives.py))
  ```bash
  python3 reporting/reproduce_and_verify.py
  python3 reporting/reproduce_and_verify.py --reproduce-scratch
  python3 reporting/audit_dashboard_perspectives.py
  ```
- **Succeeded-session-bound table builder & statistical test scripts:** [`studies/unofficial-on-off-stat-tests-2026-12-04/scripts/`](studies/unofficial-on-off-stat-tests-2026-12-04/scripts) (`build_case_table.py`, `stat_tests.py`, `verify_stat_tests.py`, `build_dashboard_data.py`, `make_report.py`)
- **Retry-39 result merger & CSV patcher:** [`studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts/`](studies/consolidated-2026-12-11/retry-score-2026-12-11/scripts) (`build_eval_out.py`, `patch_per_case_csv.py`)
- **Token component extractor, dashboard builder & headless-DOM verifier:** [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts/`](studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/scripts) (`build_token_components_csv.py`, `build_reaudit_split_dashboard.py`, `verify_reaudit_split_dashboard.py`)
- **Negative-injection token-binding regression suite:** [`studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py`](studies/consolidated-2026-12-11/package-fix-2026-12-12/verify_succeeded_token_binding.py)

---

## 2. Unpaid Evaluation Protocol v1.1 & Week 1 Scaffold (`src/tool_compression/`)

The revised proposal, `Controlled_Tool_Description_Compression_Proposal_Revised.tex`, defines the protocol study design. `EVALUATION-PROTOCOL-v1.1.md` specifies the scientific protocol, `OPERATIONAL-NOTE-v1.1.md` covers launch and authorization, `Controlled_Tool_Description_Compression_Agent_Plan.md` records the Week 1 handoff history, and `SPECIFICATION.md` records the `week1.0` reference configuration. `evidence/WEEK1_EVIDENCE_PACKET.md` preserves the historical Week 1 record. Paid inference is not included in the package CLI.

The reference configuration uses `r=0.75`, Jaccard neighbours of at least 1/5, at most two neighbours, and `lambda=1/2` across denominators `multiple` 200, `simple_python` 400, and `irrelevance` 240. Protocol v1.1 settlement accuracy and provider-usage measurement remain unsettled (`official_settlement = false`); the 10% mean provider-input target is unresolved, and local token counts do not establish it.

This repository does not vendor BFCL or TSCG. With the commits named in `evidence/WEEK1_EVIDENCE_PACKET.md` checked out locally, run:

```bash
pip install -e ".[test]"
pytest -q
python -m tool_compression characterize --bfcl-root PATH_TO_GORILLA --out evidence/week1_characterization.json
python -m tool_compression arm-e --bfcl-root PATH_TO_GORILLA --tscg-root PATH_TO_TSCG --out evidence/week1_arm_e.json
python -m tool_compression packet --characterization evidence/week1_characterization.json --arm-e evidence/week1_arm_e.json --out evidence/WEEK1_EVIDENCE_PACKET.md
```

The evaluation scaffold reads the committed Week 1 hashes without external checkouts and never calls a model:

```bash
python -m tool_compression manifest
python -m tool_compression inspect-suffix
python -m tool_compression groups
```
