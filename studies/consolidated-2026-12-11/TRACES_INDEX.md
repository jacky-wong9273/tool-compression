# Traces and Run-Output Index — tool-compression (`2026-12-13`)

`official_settlement`: **false**. Paths and SHA-256 digests only; no credentials; not official and not READY.

## 1. Canonical in-repository reporting results, dashboard & study report

| Role | Path | SHA-256 |
|------|------|---------|
| Accepted 12-page two-column study report (compiled PDF) | `reporting/report/tool-compression-report.pdf` | `582509c768da03190efb32e50413cf51b06c033ff1614c523aff6129affac725` |
| Accepted study report LaTeX source (self-contained) | `reporting/report/tool-compression-report.tex` | `3d2a993dc7e0429929e63ad1f0d614b897dc6b1a1c3ebad9a801093648e12195` |
| Reporting dashboard (stable reporting copy, `Token save`, `Accuracy` & `Independence` perspectives) | `reporting/dashboard.html` | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` |
| Reporting dashboard (builder output location, byte-identical) | `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html` | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` |
| Canonical recovered per-case accuracy & tokens CSV (`6,254` rows, `0` unfinished slots) | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` |
| Step-0 pre-payload companion CSV (`bills × P(0,0)`) | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` |
| Per-case token component split CSV (`Input`, `Reasoning`, `Sole output`, `Consolidated output`, `Total`) | `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv` | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` |
| Selective retry-39 raw inputs & offline BFCL scored outputs | `studies/consolidated-2026-12-11/retry-score-2026-12-11/{inputs,eval-out}/` | See `retry-score-2026-12-11/refs/EXPECTED_HASHES.txt` |

## 2. External read-only full-set run outputs on `/home/box/cos/` (indexed by path; not duplicated in git)

`/workspace` is ~89% full, so the large baseline `bills.jsonl`, `attempts.jsonl`, and full 14-set `result/` + `score/` trees remain in their read-only host locations and are read directly by the offline builders and verifiers:

| Role | Read-only Path | Notes |
|------|----------------|-------|
| Thinking-on full-set packet (`65,054` bills) | `/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on/` | `bills.jsonl`, `attempts.jsonl`, `result/**`, `score/**` |
| Thinking-off baseline full-set packet (`56,548` bills) | `/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off/` | `bills.jsonl`, `attempts.jsonl`, `result/**`, `score/**` |
| Canonical 14-set study catalog (`plan.json`) | `/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json` | 14 scoring sets (`3,127` scoring IDs/mode; prerequisites excluded) |
| Offline BFCL evaluator code & Python environment (optional re-score) | `/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/src` + `/home/box/cos/clean-start-usx-validation-2026-11-25/evaluator-env/bin/python` | Used with `--bfcl-root /workspace/tool-compression-flash-2026-11-17/gorilla` and `HF_HUB_OFFLINE=1` |

## 3. Historical archive & external machine boundaries (not for reporting presentation)

- **Pre-retry, mixed-token, and rejected-additive intermediaries:** Removed from this reporting branch and preserved exclusively on local reference-only branch `agy/reference-mixed-token-intermediaries-2026-12-12` (commit `4a656a2bf59988596b14cc02b659f17e303b4b51`; **not** for reporting presentation).
- **Superseded dashboards:** Preserved on local history branches (`agy/carbon-dashboard-audit-recovered-2026-12-12`, `agy/carbon-dashboard-split-token-accuracy-2026-12-13`, `agy/carbon-dashboard-summary-explanations-2026-12-13`, `agy/neon-remove-summary-rows-2026-12-13`, `agy/carbon-reporting-ready-2026-12-13`); removed from this reporting branch so only the audited perspectives reporting dashboard (`485d0050…`) is present.
- **Intentionally never committed:** API keys, `.env`, credentials, and large raw `model_outputs/` response sidecar trees.
