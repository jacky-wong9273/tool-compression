# Traces and data index — tool-compression (2026-12-11)

`official_settlement`: false. Paths only; no credentials.

## Canonical raw per-case data

| Role | Path | SHA-256 |
|------|------|---------|
| Per-case accuracy/tokens CSV | `/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv` | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` |
| Unofficial packet (repo) | `studies/unofficial-on-off-stat-tests-2026-12-04/` on `main` | (see packet README) |
| Consolidated mirror | `studies/consolidated-2026-12-11/raw-data/` | same CSV hash |

## Dashboards

| Role | Path | Notes |
|------|------|-------|
| Preferred previous style | `/workspace/tc-dashboard-fix/src/dashboard.html` | SHA `aa1582a8…178d29` |
| Earlier revision | `/workspace/tc-dashboard-revision/dashboard.html` | reference |
| Special-analysis chapter layout | `/workspace/tc-special-analysis/dashboard.html` | **not** preferred |

## Unfinished / retry prep

| Role | Path |
|------|------|
| Inventory | `/workspace/tc-unfinished-completion/INVENTORY.md` |
| CSV unfinished JSON | `/workspace/tc-unfinished-completion/csv_unfinished_slots.json` |
| Missing slots list | `/workspace/tc-unfinished-completion/missing_slots.txt` |
| Retry prep note | `/workspace/tc-unfinished-completion/RETRY_PREP.md` |
| Prepare report | `/workspace/tc-unfinished-completion/prepare_report.json` |

## IT-191 live outs (Windows; large sidecars not copied to box)

| Role | Path |
|------|------|
| Thinking-off finished | `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2` |
| Retry-39 staging | `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39` |
| Retry-39 live | `...\live-53204afc-it191-2-retry39-live` (**absent**) |
| Retry scripts | `C:\Users\jackywong\Projects\tool-compression-runs\retry-skipped-39\` |
| Thinking-on finished | `C:\Users\jackywong\Projects\tool-compression\runs\thinking-on-20261130` |
| Runner source (read-only for prep) | `C:\Users\jackywong\Projects\tool-compression-53204afc` |
| Dirty checkout (do not reset/commit) | `C:\Users\jackywong\Projects\tool-compression` (`cursor/thinking-on-full-fly-d769`) |

Sidecar census thinking-off: U 3200 finished / 38 skipped; S/X 3238/0; SX 3237/1; total 12913 finished + 39 skipped.

## Carbon long-context

| Role | Path |
|------|------|
| Review | `/workspace/tc-long-context-carbon/REVIEW.md` |
| Tables | `/workspace/tc-long-context-carbon/tables/` |

## Box fly-status snapshots (small; copied into consolidated packet)

- `/workspace/it191-fly-status-2155/`
- `/workspace/full-fly-status-20261201/` (scripts/json only; zip not required for git)
- `/workspace/fly-resume-1814/`, `/workspace/fly-watch-1833/`, `/workspace/full-set-fly-2026-11-27/` (status notes)

## Intentionally not committed

- API keys, `.env`, credentials  
- Full IT-191 `model_outputs/` trees (remain on IT-191; indexed above)  
- RDigital / Glint / gogojudy / learningib trees (hard wall)
