# Succeeded-Run Token Recovery & Reporting-Branch Cleanup (`RECOVERY_REPORT.md`)

- **Date:** `2026-12-12`
- **Reporting Branch:** `agy/carbon-recover-succeeded-tokens-2026-12-12` (base commit `67fb5686ae6b6072e996771f8f311f9a85630a7a`)
- **Reference-Only Archive Branch:** `agy/reference-mixed-token-intermediaries-2026-12-12` (commit `4a656a2bf59988596b14cc02b659f17e303b4b51`)
- **Settlement Status:** `official_settlement: false` everywhere (unofficial consolidation; **not** official and **not** READY)
- **Git / Network Governance:** Local commits only. **Nothing pushed, nothing merged, no PR opened, `pr_open.sh` not run.** `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`. Zero live provider calls or fly operations performed.

---

## 1. Executive Summary

Following `studies/consolidated-2026-12-11/process-audit-2026-12-12/PROCESS_AUDIT.md`, all scored token figures across the consolidated 14-set BFCL v4 study (`6,254` rows = `3,127` scoring cases × `2` thinking modes × `4` arms = `25,016` scoring slots; `0` unfinished slots) have been recovered to **succeeded-run tokens only** (`exact prompt_tokens + output_tokens`, zero USD conversion, zero cache-hit discounting), and all mixed-token, pre-retry, and rejected-additive intermediary documents have been separated onto local reference-only branch `agy/reference-mixed-token-intermediaries-2026-12-12`:

1. **Four known multi-session scoring slots re-verified from raw `bills.jsonl` + scored BFCL `*_result.json`:**
   - `off | multi_turn_miss_func_178 | SX`: stayed **`68,900` tokens / `13` bills** (`66,195` prompt + `2,705` output from `retry39-live` session `1`; skipped `off_base` session `3` `34,833 / 8` excluded).
   - `off | multi_turn_miss_param_178 | SX`: `144,067 / 30` → **`71,606` tokens / `15` bills** (`69,963` prompt + `1,643` output from `off_base` session `7`; interrupted session `6` `72,461 / 15` excluded).
   - `off | multi_turn_long_context_67 | SX`: `110,017 / 15` → **`104,328` tokens / `13` bills** (`103,278` prompt + `1,050` output from `off_base` session `8`; interrupted session `7` `5,689 / 2` excluded).
   - `off | multi_turn_long_context_69 | S`: `106,234 / 16` → **`77,096` tokens / `11` bills** (`76,300` prompt + `796` output from `off_base` session `9`; interrupted session `8` `29,138 / 5` excluded).
2. **Whole-table 25,904-slot scan (`25,016` scoring + `888` prerequisite slots across `121,809` billed requests):**
   - **Zero additional multi-session mixing** exists anywhere in the remaining `25,012` scoring slots (`6,251 / 6,254` CSV rows are bit-for-bit identical to `ab43ea20…`; `25,016 / 25,016` scoring slots match scored `BFCL_v4_<category>_result.json` token sequences step-for-step; `25,016 / 25,016` accuracy labels match `BFCL_v4_<category>_score.json`).
   - **Zero prerequisite leakage:** All `888` prerequisite slots (`111` prereq cases/mode × `4` arms, including multi-session `on | memory_kv_prereq_22-student-0 | X` and `off | memory_rec_sum_prereq_2-customer-2 | U`) remain excluded from scored CSV columns (`0` rows, `0` tokens).
3. **Pipeline builders fixed so the defect cannot recur:**
   - `studies/unofficial-on-off-stat-tests-2026-12-04/scripts/build_case_table.py` (and `retry-score-2026-12-11/scripts/patch_per_case_csv.py`) now binds every finished scoring slot strictly to the unique `(source, session)` in `bills.jsonl` whose step-by-step `(prompt_tokens, output_tokens)` sequence equals `flatten(input_token_count)` and `flatten(output_token_count)` in `BFCL_v4_<category>_result.json`.

---

## 2. Independent Verification of Known Multi-Session Slots & Whole-Table Scan

Machine-readable verification artifacts:
- `studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/recovery_verification.json`
- `studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/recovered_slots_ledger.csv`

### 2.1 Four Named Scoring Slots (Before vs. After)

| Mode | Case ID (`CSV Line`) | Arm | Pre-Recovery Delivered (`prompt + output = total / bills`) | Excluded Failed / Interrupted Session (`bills.jsonl` Lines) | Kept Succeeded Session (`bills.jsonl` Lines) | Recovered Succeeded Run (`prompt + output = total / bills`) | Delta (`total / bills`) | Exact BFCL `*_result.json` Seq Match? |
|---|---|---|---|---|---|---|---:|---|
| `off` | `multi_turn_miss_func_178` (`5369`, UI-masked `NA`) | `SX` | `66,195 + 2,705 =` **`68,900 / 13`** *(already clean)* | `off_base` s3 (`L25089..L25096`): `33,374 + 1,459 = 34,833 / 8` *(never added)* | `retry39` **s1** (`L1..L13`, `13` steps) | `66,195 + 2,705 =` **`68,900 / 13`** | **`0 / 0`** | **YES (`13/13` steps)** |
| `off` | `multi_turn_miss_param_178` (`5569`, UI-masked `NA`) | `SX` | `140,649 + 3,418 =` **`144,067 / 30`** *(mixed s6+s7)* | `off_base` s6 (`L34861..L34875`): `70,686 + 1,775 = 72,461 / 15` | `off_base` **s7** (`L34876..L34890`, `15` steps) | `69,963 + 1,643 =` **`71,606 / 15`** | **`-72,461 / -15`** | **YES (`15/15` steps)** |
| `off` | `multi_turn_long_context_67` (`5658`, UI-masked `NA`) | `SX` | `108,805 + 1,212 =` **`110,017 / 15`** *(mixed s7+s8)* | `off_base` s7 (`L38931..L38932`): `5,527 + 162 = 5,689 / 2` | `off_base` **s8** (`L38933..L38945`, `13` steps) | `103,278 + 1,050 =` **`104,328 / 13`** | **`-5,689 / -2`** | **YES (`13/13` steps)** |
| `off` | `multi_turn_long_context_69` (`5660`, **Displayed**) | `S` | `105,090 + 1,144 =` **`106,234 / 16`** *(mixed s8+s9)* | `off_base` s8 (`L39034..L39038`): `28,790 + 348 = 29,138 / 5` | `off_base` **s9** (`L39039..L39049`, `11` steps) | `76,300 + 796 =` **`77,096 / 11`** | **`-29,138 / -5`** | **YES (`11/11` steps)** |

### 2.2 Whole-Table Scan & Prerequisite Exclusion Confirmation

- **Additional multi-session mixing in scored columns:** **None (`0`).** Scanning all `65,054` `thinking-on` baseline bills, `56,548` `thinking-off` baseline bills, and `207` `retry39-live` bills confirms that no other scoring `(thinking_mode, case_id, arm)` slot has bills in more than one `(source, session)` group.
- **Prerequisite multi-session bills excluded:** Both multi-session prerequisite slots (`on | memory_kv_prereq_22-student-0 | X` across `on_base` sessions `1..3` and `off | memory_rec_sum_prereq_2-customer-2 | U` across `off_base` session `10` + `retry39` sessions `1..2`) and all `886` single-session prerequisite slots remain completely excluded from `per_case_accuracy_tokens.csv` (`0` rows, `0` tokens).
- **Local evidence boundary note:** As indexed in `TRACES_INDEX.md`, full IT-191 `model_outputs/` sidecars and `retry39-live`'s non-scoring `BFCL_v4_memory_rec_sum_prereq_result.json` are not stored on this box; all `25,016 / 25,016` scoring slots have complete local `bills.jsonl` + scored `BFCL_v4_<category>_result.json` + `BFCL_v4_<category>_score.json` files (`0` missing scoring evidence, `0` invented tokens).

---

## 3. Updated Artifacts on Reporting Branch vs. Archived on Reference Branch

### 3.1 Reporting Branch (`agy/carbon-recover-succeeded-tokens-2026-12-12`)

| Artifact | Path | SHA-256 | Status |
|---|---|---|---|
| **Recovered per-case CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` *(mirrored at `retry-score-2026-12-11/outputs/per_case_accuracy_tokens.csv`)* | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **Updated** (`25,016/25,016` succeeded-run slots) |
| **Step-0 pre-payload companion CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **Added** (`25,016/25,016` exact `(0,0)` prompt × bills) |
| **Refreshed `raw-data/` derived tables (`12` files)** | `studies/consolidated-2026-12-11/raw-data/{accuracy_pairwise_tests.csv, token_pairwise_tests.csv, s_vs_u_15pct_tests.csv, s_vs_u_prompt_token_tests.csv, independence_tokens.csv, independence_accuracy.csv, xfire_*.csv, dashboard_data.json, verify_result.json, packet_manifest.json}` | See `raw-data/packet_manifest.json` (`verify_result.json`: `585` checks, `0` failed) | **Replaced** stale pre-retry `6ec92559…` tables |
| **Rebuilt previous-style dashboard** | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd` | **Rebuilt & DOM-verified** (`144` states, `29,016` cells, `0` mismatches) |
| **Updated dashboard methods & audit** | `studies/consolidated-2026-12-11/dashboards/recreated/{METHODS.md, AUDIT.md}` | `AUDIT.md`: `4a8d2bb06e9715db2f2ac5da7d613e1023fdb80a1850e7441a748464491ba0f1` | **Updated** to match recovered data & SHA-256 PRNG |
| **Refreshed long-context tables** | `studies/consolidated-2026-12-11/long-context-carbon/tables/*.csv` | Rebuilt from `90cb5c30…` | **Updated** |
| **Fixed case-table & test builders** | `studies/unofficial-on-off-stat-tests-2026-12-04/scripts/{build_case_table.py, stat_tests.py}` & `retry-score-2026-12-11/scripts/{build_eval_out.py, patch_per_case_csv.py}` | — | **Fixed** (`Blocker B1`, `NB1`, `P3`) |

### 3.2 Reference-Only Local Branch (`agy/reference-mixed-token-intermediaries-2026-12-12`, Commit `4a656a2`)

Checked out in sibling worktree `/workspace/worktrees/personal/tool-compression/reference-mixed-token-intermediaries-2026-12-12` (not pushed). Retains all 53 cataloged incorrect intermediary documents (`studies/consolidated-2026-12-11/reference-mixed-token-intermediaries-2026-12-12/REFERENCE_README.md` and `reference_manifest.json`) that were replaced or removed (`git rm`) from the reporting branch:
1. **Delivered post-retry mixed-token CSV** (`per_case_accuracy_tokens.csv`, SHA-256 `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b`) and **pre-recovery dashboard** (`dashboard.html`, SHA-256 `6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67`), plus pre-recovery `carbon-critique-scored-2026-12-11/`.
2. **All 12 stale pre-retry (`6ec92559…`) sibling files** from `studies/consolidated-2026-12-11/raw-data/` (`dashboard_data.json` SHA `771e6ca6…`, `token_pairwise_tests.csv` SHA `f97d16c6…`, etc.).
3. **Pre-retry mixed-token CSVs, dashboards, and reports removed from the reporting branch:** `retry-score-2026-12-11/refs/{per_case_accuracy_tokens.csv [6ec92559…], preferred-previous-style-dashboard.html [aa1582a8…]}`, `dashboards/{preferred-previous-style, earlier-revision, special-analysis-reference}`, `dashboards/recreated/carbon-audit-2026-12-11/`, pre-retry `long-context-carbon/tables/*.csv`, and `studies/unofficial-on-off-stat-tests-2026-12-04/{data/*, dashboard.html, REPORT.md, CONSOLIDATED-OFFICIAL-RESULTS.md, packet_manifest.json, verify_result.json}`.
4. **Rejected additive retry cleanup artifacts (`40af98cf…`):** exact reconstructed CSV (`SHA-256: 40af98cf233a9955b3b267ce24b89a5e90b214f263a625198151afd8199f7e04`), `rejected_additive_token_correction_ledger.csv`, and its 13 derived files where `off | multi_turn_miss_func_178 | SX` was wrongly set to `103,733 / 21` (`68,900 + 34,833`).

---

## 4. Dashboard Regeneration, Seed Separation & Process-Audit Items

Full cell-by-cell diff between pre-recovery `dashboard.html` (`6cd4b9fb…`) and rebuilt `dashboard.html` (`36a29b82…`): `dashboard_changes_summary.json`.

### 4.1 Token-Data Changes from Succeeded-Run Recovery (`Blocker B1`)

- **Raw Accuracy & Exact McNemar (`Results` and `S vs X`):** **`0` changes** across all `14` sets in both modes.
- **Unmasked Displayed `Results` Row (`off | multi_turn_long_context | S vs U`, $n = 200$):**
  - $\sum T_S$: `19,184,022` (`2,106` bills) → **`19,154,884` (`2,101` bills)** (`-29,138` failed-procedure tokens removed; $\sum T_U = 21,180,286$ unchanged).
  - Displayed `Summary` (`Save | Tok/case | @ p=0.05 | p (>0%)`):  
    `+9.4% | +10.0k | +5.7% | <0.0001` → **`+9.6% | +10.1k | +6.0% | <0.0001`**.
- **Embedded `#packet` / CSV Rows (`UI-masked NA` outside 100%-X sets):**
  - `off | multi_turn_long_context | SX vs U` ($n = 200$): $\sum T_{SX}$ `19,547,108` → **`19,541,419`** (`-5,689` tokens; `Save` `+7.71% → +7.74%`, `Tok/case` `+8.2k`, `@ p=0.05` `+2.5%`, `p (>0%)` `0.002 → 0.003`).
  - `off | multi_turn_miss_param | SX vs U` ($n = 200$): $\sum T_{SX}$ `9,060,984` → **`8,988,523`** (`-72,461` tokens; `Save` `+21.7% → +22.3%`, `Tok/case` `+12.6k → +12.9k`, `@ p=0.05` `+19.5% → +20.5%`, `p (>0%)` `<0.0001`).

### 4.2 PRNG Seed Collision Separation (`NB1`: Character-Sum → Length-Prefixed SHA-256)

- Replaced `sum(ord(c) for c in str(k))` in `rng_for(*keys)` with length-prefixed `hashlib.sha256` 32-bit seeding (`262` active streams → `262` unique 32-bit seeds, **`0` collisions**).
- **Pairwise Token-Save Tests (`Results` and `S vs X`):** **`0` significance flips** (`p < 0.05` unchanged on every set and pair). Minor Monte Carlo rounding shifts on clean unmasked `Summary` cells (`22` pairs with `±0.1–0.9 pp` change in `@ p=0.05` or `±0.0001–0.002` in `p (>0%)`, e.g., `on | multi_turn_long_context | S vs U`: `@ p=0.05` `+7.0% → +7.1%`, `p (>0%)` `0.0003 → 0.0002`; `on | memory_vector | S vs U`: `@ p=0.05` `+1.8% → +2.0%`, `p (>0%)` `0.055 → 0.053`; `off | memory_rec_sum | S vs U`: `@ p=0.05` `-70.2% → -69.3%`, `p (>0%)` `1.000 → 0.999`; full list in `dashboard_changes_summary.json`).
- **4-Arm Multiplicative `Independence` (`memory_kv`, `memory_vector`; `0.05` gate unchanged per `NB4`):**
  - `7 / 8` cells retain their exact gate decision (`off | memory_vector` token independence `0.045 → 0.046` [`reject`]; `off | memory_kv` token `0.201 → 0.192` [`retain`]; `on | memory_kv` token `0.637 → 0.629` [`retain`]; all 4 accuracy independence cells `retain` at `0.053–0.702`).
  - On the known boundary Monte Carlo cell **`on | memory_vector` token independence** (`NB4`, true bootstrap tail $\approx 0.055$, $\text{SE}_{\text{MC}} \approx 0.0022$ at $B = 10{,}000$), legacy seeding drew `498 / 10,001 = 0.0498` (`reject`), whereas uniform length-prefixed SHA-256 seeding draws **`566 / 10,001 = 0.0566` (`0.057`, `retain`)** under the unchanged `0.05` gate.

### 4.3 Long-Context Threshold Status & Other Audit Items

- **Long-context threshold comparison (`M5` / `P2`):**
  - Existing local `bills.jsonl` records exact provider-billed `(turn=0, step=0)` pre-payload `prompt_tokens` $P_{a,i}(0,0)$ for **`25,016 / 25,016` scoring slots** (`0` invented component tokens).
  - Rebuilt `dashboard.html` keeps previous visual style and default `Token view: Summary` (`Save | Tok/case | @ p=0.05 | p (>0%)` on exact `total_tokens`). When `Token view: Thresholds` (`10% | 15% | 20% | @ p=0.05`) is selected, **`Threshold basis` defaults to `Pre-payload` (`bills × P(0,0)`)** so payload-inflated totals are **never** treated as the long-context threshold base:
    - `on | multi_turn_long_context | S vs U`: Pre-payload save **`+27.3%`**, `10% / 15% / 20%` p-values **`<0.0001 | <0.0001 | <0.0001`**, `@ p=0.05 = +25.8%` (corroborated by scenario-paired `multi_turn_base` comparison: `1.54×` `base` absolute savings = `+34.7%` of `base` control `U`, `p(>10%) = 0.007`, `p(>15%) = 0.027`).
    - `off | multi_turn_long_context | S vs U`: Pre-payload save **`+27.5%`**, `10% / 15% / 20%` p-values **`<0.0001 | <0.0001 | <0.0001`**, `@ p=0.05 = +26.2%` (scenario-paired `multi_turn_base`: `0.90×` `base` absolute savings = `+21.0%` of `base` control `U`, `p(>10%) = 0.015`).
  - A 1-click `[Pre-payload] [Total tokens]` pill allows inspecting unadjusted `total_tokens` thresholds. Exact post-Step-0 (`step >= 1`) component-level separation of tool schemas vs. tool-return payloads remains unobservable from provider `usage` and is documented as an open provider-telemetry limitation.
- **Locked presentation & caveat items respected:**
  - `memory_rec_sum` (`NB3`): all `155` cases kept under same-ground pairing (`0` dropped); recursive-summary carryover and `customer-14` heavy-tail loop documented as interpretation notes only.
  - `@ p=0.05` vs `p (>0%)` (`P1`): dual presentation left unchanged.
  - Independence `0.05` gate & multiplicity (`NB4`): `0.05` gate unchanged; boundary MC uncertainty and 36-test McNemar multiplicity noted in documentation.
  - `retry-score-2026-12-11/OUTPUTS.md:39` (`P3`): prose split corrected to `74,493 prompt + 2,455 output = 76,948`.

---

## 5. Governance & Final Checks

- `official_settlement` is **`false`** across every CSV row, JSON record, manifest, embedded `#packet`, and Markdown report written on both branches.
- Both branches (`agy/carbon-recover-succeeded-tokens-2026-12-12` and `agy/reference-mixed-token-intermediaries-2026-12-12`) are committed locally only; `remote.origin.pushurl` is `disabled://no-push-jacky-forbid`; nothing was pushed, merged, or PR'd.
