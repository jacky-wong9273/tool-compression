# Unofficial on/off statistical tests — Builder Scripts (`2026-12-04`, updated `2026-12-12`)

`official_settlement = false`. Unofficial; **not** official and **not** READY.

## Recovery & Archive Notice (`2026-12-12`)

Per the process audit (`studies/consolidated-2026-12-11/process-audit-2026-12-12/PROCESS_AUDIT.md`):

1. **Fixed `scripts/build_case_table.py` (Blocker `B1`) and `scripts/stat_tests.py` (`NB1`):**
   - `build_case_table.py` now binds every finished `(thinking_mode, case_id, arm)` scoring slot strictly to the single `(source_rank, session)` in `bills.jsonl` whose step-by-step `(prompt_tokens, output_tokens)` sequence matches the scored `BFCL_v4_<category>_result.json` entry (`0` cross-session summing of failed/interrupted procedure attempts; `0` prerequisite leakage; exact `prompt_tokens + output_tokens`, no USD or cache-hit adjustment).
   - `stat_tests.py` now uses length-prefixed `hashlib.sha256` PRNG seeding (`0` collisions between `"perm"` and `"boot"`).
2. **Pre-retry mixed-token intermediaries moved off the reporting branch:**
   - The 4 December 2026 pre-retry mixed-token data tables (`data/per_case_accuracy_tokens.csv` SHA `6ec92559…` with `31` unfinished slots and `3` mixed-session `thinking-off` slots, plus its derived `data/*.csv`, `data/dashboard_data.json`, `dashboard.html`, `REPORT.md`, `CONSOLIDATED-OFFICIAL-RESULTS.md`, `packet_manifest.json`, and `verify_result.json`) have been removed from this reporting branch and preserved intact on local reference-only branch `agy/reference-mixed-token-intermediaries-2026-12-12`.
3. **Current canonical reporting artifacts (`official_settlement = false`):**
   - Succeeded-run per-case CSV & derived test tables: `studies/consolidated-2026-12-11/raw-data/`
   - Rebuilt previous-style dashboard: `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html`
   - Recovery report & independent verification: `studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/`
