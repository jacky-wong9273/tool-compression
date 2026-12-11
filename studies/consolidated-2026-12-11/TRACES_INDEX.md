# Traces and data index — tool-compression (2026-12-11)

`official_settlement`: false. Paths only; no credentials.

## Canonical raw per-case data

| Role | Path | SHA-256 |
|------|------|---------|
| Recovered succeeded-run per-case CSV (reporting branch) | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` |
| Step-0 pre-payload companion CSV | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` |
| Rebuilt previous-style dashboard | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd` |
| Pre-recovery & pre-retry mixed-token archive | Local reference-only branch `agy/reference-mixed-token-intermediaries-2026-12-12` | `ab43ea20…`, `6ec92559…`, `6cd4b9fb…`, `40af98cf…` |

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
