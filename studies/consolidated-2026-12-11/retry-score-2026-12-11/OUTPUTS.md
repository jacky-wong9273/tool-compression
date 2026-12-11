# Retry-39 Offline Scoring, Per-Case CSV Consolidation & Previous-Style Dashboard Update (`OUTPUTS.md`)

- **Date:** 2026-12-11
- **Branch:** `agy/retry-score-dashboard-2026-12-11` (local commit only; **no push**, **no PR**, **no merge**)
- **Settlement status:** `official_settlement = false` everywhere (unofficial consolidation; do **not** claim official or READY results)
- **Live / provider calls:** **0** (scored strictly offline via `tool_compression.clean_start evaluate --thinking off` with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`; IT-191 live outs and prior finished thinking-off out untouched)

---

## 1. Deliverable Paths & SHA-256 Digests

| Artifact | Path | SHA-256 | Notes |
|---|---|---|---|
| **Updated per-case CSV (worktree canonical)** | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b` | `6,254` rows, `0` unfinished scoring cells, `official_settlement=false` |
| **Updated per-case CSV (retry-score output copy)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/outputs/per_case_accuracy_tokens.csv` | `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b` | Identical bytes |
| **Updated per-case CSV (shared box mirror)** | `/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv` | `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b` | Identical bytes (writable; refreshed) |
| **Prior pre-retry per-case CSV (untouched ref)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/refs/per_case_accuracy_tokens.csv` | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` | Preserved read-only (`31` unfinished slots) |
| **Updated previous-style dashboard** | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67` | Previous style preserved (`Summary \| Thresholds` token toggle; prior recreated SHA `dd713a84…3ec54`) |
| **Historical baseline dashboard (untouched ref)** | `studies/consolidated-2026-12-11/dashboards/preferred-previous-style/dashboard.html` | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | Preserved read-only |
| **Updated dashboard methods doc** | `studies/consolidated-2026-12-11/dashboards/recreated/METHODS.md` | `2e1355ebf20c7effefa9cc0521d6bde3309bb13855fc7a537487c308a4b5f14f` | Documents `0` unfinished state & new hashes |
| **Updated dashboard audit report** | `studies/consolidated-2026-12-11/dashboards/recreated/AUDIT.md` | `ad6fdd700dd66c6b4258ba7a829349f7f3b35fd6a00365a185f553fdffa6aa4d` | `0` mismatches across `596` packet records & `19,416` headless-Chrome DOM cells |
| **Merged U `memory_rec_sum` result (125 + 30)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/result/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_result.json` | `154d94a3fe85be86f653d368af27de43353614e5adc21fa6ac3491bbe9deed22` | `155` unique scoring IDs in catalog order |
| **Merged SX `multi_turn_miss_func` result (199 + 1)** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/result/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_result.json` | `1f73de74d3e2f0d409260f0547bd487ec6535ccb338a371d64aaa0ca3df7e475` | `200` unique scoring IDs in catalog order |
| **U `memory_rec_sum` BFCL score file** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/score/deepseek-flash-thinking-off-U/agentic/memory/rec_sum/BFCL_v4_memory_rec_sum_score.json` | `2a1f91f7abb04952f73e4102212cded4840629d29e030c8c561e651b38286b49` | `{"accuracy": 0.6516129032258065, "correct_count": 101, "total_count": 155}` |
| **SX `multi_turn_miss_func` BFCL score file** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/score/deepseek-flash-thinking-off-SX/multi_turn/BFCL_v4_multi_turn_miss_func_score.json` | `36b19a98197a6cd6930125b9d36e5f1c653184d4ab5e54a95f6eab0976050c17` | `{"accuracy": 0.5, "correct_count": 100, "total_count": 200}` |
| **Offline `evaluate` summary** | `studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out/evaluate_summary.json` | `2892b92f61d50c311ca6acded624bffd6f7f168e4787f03c83f37b8376cc04f7` | `ok: true`, `official_settlement: false` |

All staged `inputs/retry39-live/*` digests were verified against `refs/EXPECTED_HASHES.txt` before merging (`0` discrepancies).

---

## 2. Scoring & Completion Counts (Before vs. After)

- **Unfinished scoring cells across `per_case_accuracy_tokens.csv` (`6,254` rows × `4` arms = `25,016` scoring slots):**
  - **Before:** **`31`** (`thinking-on`: `0`; `thinking-off`: `30` on `memory_rec_sum` arm `U` + `1` on `multi_turn_miss_func_178` arm `SX`).
  - **After:** **`0`** (`thinking-on`: `0`; `thinking-off`: `0`; all `25,016 / 25,016` scoring slots have `finished_{U,S,X,SX} = 1`, exact `prompt + output == total_tokens`, and `0` blank cells across all `42` columns).
- **`thinking-off` / `memory_rec_sum` / arm `U`:**
  - **Before:** `92 / 125` correct on finished cases (`73.6%`), `30` customer cases (`memory_rec_sum_0-customer-0`..`29-customer-29`) unfinished (`92 / 155 = 59.4%` under `all_ids`).
  - **Retry-39 customer cases (`30` cases):** **`9 / 30` correct** (`30.0%`; correct IDs: `customer-0`, `1`, `2`, `4`, `8`, `9`, `10`, `14`, `26`), `76,948` total billed tokens (`74,565` prompt + `2,383` output across `33` bills in session 2; `0` session-1 partial bills on any scoring customer case).
  - **After (merged & scored):** **`101 / 155` correct (`65.1613%` → `65.2%`)**, `155 / 155` finished (`0` drift on all `125` previously finished cases).
- **`thinking-off` / `multi_turn_miss_func` / arm `SX` (`multi_turn_miss_func_178`):**
  - **Case `multi_turn_miss_func_178` (`SX`):** **`0` (incorrect)** — matching `U`, `S`, and `X`, which also all scored `0` on `multi_turn_miss_func_178` — with `68,900` total billed tokens (`66,195` prompt + `2,705` output across `13` bills in session 1) and `sx_vs_s_turns_compared = 6`, `sx_vs_s_turns_changed = 0` refreshed from `tools_sha256` in `attempts.jsonl`.
  - **After (merged & scored):** **`100 / 200` correct (`50.0%`)**, `200 / 200` finished (was `100 / 199 = 50.2513%`; `0` drift on all `199` previously finished cases).
- **Note on non-scoring prerequisite `forced_quit`:**
  - The 8 `thinking-off` `U` customer prerequisites (`memory_rec_sum_prereq_2-customer-2`..`prereq_9-customer-9`) all finished in `retry39-live` (`39 / 39` slots finished, `0` skipped). `prereq_4` and `prereq_5` reached BFCL's 20-step multi-turn cap (`turn = 1, step = 20`, `forced_quit = true`), which terminates the prerequisite turn cleanly and writes the updated memory chain checkpoint for downstream customer slots. Prerequisites are chain-state steps only, are **not** scoring cases, do not appear in `per_case_accuracy_tokens.csv`, and do **not** create any unfinished scoring cases.

---

## 3. Changed `thinking-off` Same-Ground Paired Comparisons

Every comparison enforces identical `thinking_mode`, identical ordered scoring `case_id`s on both arms, and one explicit `pairing_rule`. Outside `thinking-off` `memory_rec_sum` and `thinking-off` `multi_turn_miss_func` (where `SX` participates), **0** figures changed across all `14` `thinking-on` sets and the other `12` `thinking-off` sets (including `Independence` and `S vs X`).

### 3.1 `thinking-off` `memory_rec_sum` (Editor vs. Control `U`)

With `U` now `155 / 155` finished (matching `S`, `X`, `SX` at `155 / 155`), `both_finished` (default for `thinking-off`) and `all_ids` now share the **exact same `n = 155` scoring `case_id`s**:

| Pair | UI Visibility | Prior `both_finished` (`n = 125`) | Updated `both_finished` (`= all_ids`, **`n = 155`**) |
|---|---|---|---|
| **`S vs U` (Accuracy)** | **Displayed** | `n = 125`: `S` `93/125` (`74.4%`) vs `U` `92/125` (`73.6%`), `+14/-13`, `p = 1.000` *(prior `all_ids` `n=155`: `106/155` vs `92/155`, `p = 0.038`)* | **`n = 155`**: `S` `106/155` (`68.4%`) vs `U` `101/155` (`65.2%`), discordant `+20/-15`, two-sided McNemar **`p = 0.500`** (`0.499560`) |
| **`S vs U` (Tokens)** | **Displayed** | `n = 125`: `ΣT_S = 651,320` / `ΣT_U = 609,433`, `Save = -6.9%`, `Tok/case = -335`, `@ p=0.05 = -13.3%`, `p (>0%) = 0.967` | **`n = 155`**: `ΣT_S = 904,534` / `ΣT_U = 686,381`, `Save = -31.8%`, `Tok/case = -1.4k`, `@ p=0.05 = -70.2%`, `p (>0%) = 1.000` (`0.999500`) |
| **`X vs U` (Accuracy)** | Masked `NA` (`0/155` X cues; in `#packet`) | `n = 125`: `X` `94/125` (`75.2%`) vs `U` `92/125` (`73.6%`), `p = 0.774` | **`n = 155`**: `X` `105/155` (`67.7%`) vs `U` `101/155` (`65.2%`), discordant `+12/-8`, `p = 0.503` (`0.503445`) |
| **`X vs U` (Tokens)** | Masked `NA` (in `#packet`) | `n = 125`: `ΣT_X = 571,996` / `ΣT_U = 609,433`, `Save = +6.1%`, `p (>0%) = 0.085` | **`n = 155`**: `ΣT_X = 711,846` / `ΣT_U = 686,381`, `Save = -3.7%`, `Tok/case = -164`, `@ p=0.05 = -11.4%`, `p (>0%) = 0.804` |
| **`SX vs U` (Accuracy)** | Masked `NA` (`0/155` X cues; in `#packet`) | `n = 125`: `SX` `109/125` (`87.2%`) vs `U` `92/125` (`73.6%`), `p = 0.0002` | **`n = 155`**: `SX` `119/155` (`76.8%`) vs `U` `101/155` (`65.2%`), discordant `+24/-6`, `p = 0.001` (`0.001431`) |
| **`SX vs U` (Tokens)** | Masked `NA` (in `#packet`) | `n = 125`: `ΣT_SX = 807,384` / `ΣT_U = 609,433`, `Save = -32.5%`, `p (>0%) = 1.000` | **`n = 155`**: `ΣT_SX = 941,740` / `ΣT_U = 686,381`, `Save = -37.2%`, `Tok/case = -1.6k`, `@ p=0.05 = -49.7%`, `p (>0%) = 1.000` |

### 3.2 `thinking-off` `multi_turn_miss_func` (Comparisons Where `SX` Participates)

`U`, `S`, and `X` were already `200 / 200` finished (`S vs U` remains `n = 200`, `100/200` vs `101/200`, `p = 1.000`, `Save = +21.8%`, `Tok/case = +13.8k`, `@ p=0.05 = +19.3%`, `p (>0%) < 0.0001`). With `SX` now `200 / 200` finished (`multi_turn_miss_func_178` included), every `both_finished` comparison involving `SX` uses **shared `n = 200`** (was `n = 199`):

- **`SX vs U` (embedded in `#packet`; masked `NA` in UI because X-cue coverage is `0 / 200`):**
  - **Accuracy (`both_finished` = `all_ids`, `n = 200`):** `SX` `100 / 200` (`50.0%`) vs `U` `101 / 200` (`50.5%`), discordant `+19/-20`, two-sided McNemar `p = 1.000` (was `n = 199`, `100/199 = 50.251%` vs `101/199 = 50.754%`, `p = 1.000`).
  - **Tokens (`both_finished`, `n = 200`):** `ΣT_SX = 9,541,938` vs `ΣT_U = 12,683,043`, `Save = +24.8%` (`+24.77%`), `Tok/case = +15.7k`, `@ p=0.05 = +22.3%`, `p (>0%) < 0.0001` (was `n = 199`, `ΣT_SX = 9,473,038` vs `ΣT_U = 12,601,631`, `Save = +24.83%`).
- **Any CSV-level `SX` pair on `off | multi_turn_miss_func` (`SX vs S`, `SX vs X`, 4-arm complete-case):** shared `both_finished` `n` is now **`200`** (was `199`), and global 4-arm complete-case scoring `n` in `thinking-off` is now **`3,127 / 3,127`** (was `3,096 / 3,127`).

---

## 4. Governance & Git Status

- `official_settlement = false` across all CSV rows (`6,254 / 6,254`), `evaluate_summary.json`, `patch_report.json`, top-level `#packet` and all `596` embedded dashboard records, `METHODS.md`, `AUDIT.md`, and this `OUTPUTS.md`.
- **No push, no PR, no merge** (`remote.origin.pushurl = disabled://no-push-jacky-forbid` respected; committed locally on `agy/retry-score-dashboard-2026-12-11` only).
