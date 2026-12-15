# Retry-39 Offline Scoring, Succeeded-Run Per-Case CSV Consolidation & Previous-Style Dashboard Update (`OUTPUTS.md`)

- **Date:** 2026-12-11 (updated 2026-12-12 for succeeded-run token recovery)
- **Reporting Branch:** `agy/carbon-recover-succeeded-tokens-2026-12-12` (local commit only; **no push**, **no PR**, **no merge**)
- **Reference Archive Branch:** `agy/reference-mixed-token-intermediaries-2026-12-12` (retains pre-recovery mixed-token `ab43ea20…`, pre-retry `6ec92559…`, and pre-recovery dashboard `6cd4b9fb…` for reference only)
- **Settlement status:** `official_settlement = false` everywhere (unofficial consolidation; do **not** claim official or READY results)
- **Live / provider calls:** **0** (scored strictly offline via `tool_compression.clean_start evaluate --thinking off` with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`; IT-191 live outs and prior finished thinking-off out untouched)

---

## 1. Deliverable Paths & SHA-256 Digests (Reporting Branch)

| Artifact | Path | SHA-256 | Notes |
|---|---|---|---|
| **Recovered per-case CSV (worktree canonical)** | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `6,254` rows, `0` unfinished cells, **succeeded-run tokens only**, `official_settlement=false` |
| **Recovered per-case CSV (retry-score output copy)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | Identical bytes |
| **Step-0 pre-payload companion CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | Exact succeeded-session `(turn=0, step=0)` prompt × bills |
| **Token component split CSV** | `studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv` | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | Exact succeeded-session `Input`, `Reasoning`, `Sole output`, `Consolidated output`, `Total` |
| **Current reporting dashboard (`Token save`, `Accuracy` & `Independence` perspectives)** | `reporting/dashboard.html` *(and `studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`)* | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` | Previous style preserved + `Token save`, `Accuracy` & `Independence` (`Token use` / `Accuracy` toggle) views (14 scoring-set rows with `(n = N)` labels & `n < 30` graying) + one-tailed Input save, two-tailed Output sign-flip, and two-sided 4-arm independence tests (`SEED = 20261204`, length-prefixed SHA-256 PRNG) |
| **Merged U `memory_rec_sum` result (125 + 30)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json` | `154d94a3fe85be86f653d368af27de43353614e5adc21fa6ac3491bbe9deed22` | `155` unique scoring IDs in catalog order |
| **Merged SX `multi_turn_miss_func` result (199 + 1)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json` | `1f73de74d3e2f0d409260f0547bd487ec6535ccb338a371d64aaa0ca3df7e475` | `200` unique scoring IDs in catalog order |
| **U `memory_rec_sum` BFCL score file** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/score/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_score.json` | `2a1f91f7abb04952f73e4102212cded4840629d29e030c8c561e651b38286b49` | `{"accuracy": 0.6516129032258065, "correct_count": 101, "total_count": 155}` |
| **SX `multi_turn_miss_func` BFCL score file** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/score/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_score.json` | `36b19a98197a6cd6930125b9d36e5f1c653184d4ab5e54a95f6eab0976050c17` | `{"accuracy": 0.5, "correct_count": 100, "total_count": 200}` |
| **Offline `evaluate` summary** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/evaluate_summary.json` | `2892b92f61d50c311ca6acded624bffd6f7f168e4787f03c83f37b8376cc04f7` | `ok: true`, `official_settlement: false` |

All staged `inputs/retry39-live/*` digests match `refs/EXPECTED_HASHES.txt` (`0` discrepancies).

---

## 2. Scoring, Completion & Succeeded-Run Token Accounting

- **Unfinished scoring cells across `per_case_accuracy_tokens.csv` (`6,254` rows × `4` arms = `25,016` scoring slots):** **`0`** (`0` blank cells across all `42` columns; `25,016 / 25,016` slots match scored BFCL `*_result.json` token sequences step-for-step).
- **`thinking-off` / `memory_rec_sum` / arm `U`:**
  - **Retry-39 customer cases (`30` cases):** **`9 / 30` correct** (`30.0%`; correct IDs: `customer-0`, `1`, `2`, `4`, `8`, `9`, `10`, `14`, `26`), **`76,948` total billed tokens (`74,493` prompt + `2,455` output across `33` bills in session 2; `0` session-1 partial bills on any scoring customer case)**.
  - **Merged & scored (`155` cases):** **`101 / 155` correct (`65.1613%` → `65.2%`)**, `155 / 155` finished (`ΣT_U = 686,381`, `ΣT_S = 904,534`).
- **`thinking-off` / `multi_turn_miss_func` / arm `SX` (`multi_turn_miss_func_178`):**
  - **Case `multi_turn_miss_func_178` (`SX`):** **`0` (incorrect)** with **`68,900` total billed tokens (`66,195` prompt + `2,705` output across `13` bills in `retry39-live` session 1; skipped baseline session-3 failed attempt `34,833 / 8` excluded)**.
  - **Merged & scored (`200` cases):** **`100 / 200` correct (`50.0%`)**, `200 / 200` finished (`ΣT_SX = 9,541,938` vs `ΣT_U = 12,683,043`).
- **Succeeded-run recovery on 3 baseline `thinking-off` multi-session slots (`2026-12-12`):**
  - `multi_turn_miss_param_178` `SX`: baseline session `7` → **`71,606` tokens / `15` bills** (`69,963` prompt + `1,643` output; interrupted session `6` `72,461 / 15` excluded).
  - `multi_turn_long_context_67` `SX`: baseline session `8` → **`104,328` tokens / `13` bills** (`103,278` prompt + `1,050` output; interrupted session `7` `5,689 / 2` excluded).
  - `multi_turn_long_context_69` `S`: baseline session `9` → **`77,096` tokens / `11` bills** (`76,300` prompt + `796` output; interrupted session `8` `29,138 / 5` excluded).
- **Non-scoring prerequisites excluded:** All `888` prerequisite slots (including the 8 retried `U` customer prerequisites `prereq_2`..`prereq_9`) remain excluded from `per_case_accuracy_tokens.csv` (`0` rows, `0` tokens in scored columns).

---

## 3. Governance & Git Status

- `official_settlement = false` across all CSV rows (`6,254 / 6,254`), `evaluate_summary.json`, `patch_report.json`, top-level `#packet` and all `2,594` embedded dashboard records (`19` datasets in `reporting/dashboard.html` `485d0050…`), the `reporting/` guides and audits, and this `OUTPUTS.md` *(note: earlier `dashboards/recreated/{METHODS.md,AUDIT.md}` `862`-record files were superseded and archived on `agy/reference-mixed-token-intermediaries-2026-12-12` during the 2026-12-13 reporting cleanup)*.
- **No push, no PR, no merge** (`remote.origin.pushurl = disabled://no-push-jacky-forbid` respected).
