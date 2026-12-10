# Unofficial on/off statistical tests (4 Dec 2026)

**Acceptance, 2026-12-04 ~10:16 HKT.** Jacky accepted these as the official results of the completed thinking-on and thinking-off full-set flies, including the statistical tests in this folder. The study pin `official_settlement` remains false: this study is not Evaluation Protocol v1.1 and does not extend it. This is not READY. The folder name and the earlier unofficial banners are historical. The numbers are unchanged. See `SETTLEMENT.md`.

Unofficial. `official_settlement` is false. Not READY. Not an official settlement.

This folder archives full-set statistical tests Jacky requested on 4 December 2026 for thinking-on and thinking-off together. The tests sit on already delivered unofficial evaluate packets. They do not start, stop, or replace a fly, and they do not change the evaluation scaffold in this repository.

**Dashboard chrome, 2026-12-04 10:30:54 HKT.** Jacky accepted the official-results dashboard design (“Looks good.”). That acceptance is of the chrome and the data binding, not a new settlement.

**One file, 2026-12-05 ~00:14 HKT.** Jacky does not want a live multi-file page that has to be served. `dashboard.html` is the page: CSS, page logic, and the generated tables are in that one file. Open it directly. It does not need a local server, and this repository does not set up hosting. The study pin `official_settlement` stays false. This is not READY and it is not Official Evaluation Protocol v1.1 settlement.

`REPORT.md` is the methods, results, and conclusions write-up. This README does not restate those numbers. Read the report for findings. Read the files below for the raw tables.

`packet_manifest.json` lists sha256 hashes for the archived packet files. This README is not in that manifest.

## Status fields

Every committed JSON object that carries `official_settlement` sets it to boolean `false`. `packet_manifest.json` has `"status": "unofficial; not READY"`. `verify_result.json` also sets `not_official` and `not_ready` to true, and records the packet's own consistency check: 587 checks, 0 failed.

CSV column `official_settlement` is the string `false` in `per_case_accuracy_tokens.csv` and the string `False` in the pandas-written test tables. Both mean false. No row is true.

## How to read the CSVs

Thinking-on and thinking-off stay in separate rows (`thinking_mode` is `on` or `off`). Do not pool them.

Arms are `U`, `S`, `X`, and `SX`. Directed pairs are named `A vs B` (S vs U, X vs U, SX vs U, S vs X, S vs SX, X vs SX).

| File | One row is | How to read it |
|---|---|---|
| `data/per_case_accuracy_tokens.csv` | one scoring case in one thinking mode (6,254 rows) | Join on `thinking_mode` + `case_id`. `category` is the scoring set. Per arm: `finished_*` (a result line exists), `correct_*` (scored on finished cases), `correct_allids_*` (a skip counts as incorrect), `prompt_tokens_*`, `output_tokens_*`, `total_tokens_*` (prompt + output; reasoning sits inside output), `bills_*`. Blank token cells are unfinished slots. `x_cue_present` / `x_fired` / `sx_x_fired` / `s_changed` and the `*_turns_*` counts record whether the presented tools differed, inferred from `tools_sha256` on sent requests. |
| `data/accuracy_pairwise_tests.csv` | one directed pair, scope, thinking mode, and pairing rule | `delta_pp_A_minus_B` is accuracy(A) minus accuracy(B) in percentage points. `p_two_sided` is the paired McNemar exact p-value. `pairing_rule` is `all_ids` (skip = incorrect) or `both_finished`. `p_bh_fdr` is a Benjamini–Hochberg sensitivity, not the primary p-value. `low_power_flag` marks very small scopes. `scope` includes the 14 scoring sets, pooled and grouped scopes, and a few single-case sensitivity scopes. |
| `data/token_pairwise_tests.csv` | one directed pair and scope, total tokens, both arms finished | `savings_point` = 1 − ΣT_A / ΣT_B. Positive means A used fewer tokens than B. `p_perm_one_sided_saving_gt_0` is the sign-flip permutation p-value for savings > 0. `boot_lower_95_one_sided_pct` is the one-sided 95% lower bound on that savings (the report's "p = 0.05" savings bound). `token_field` is `total_tokens`. |
| `data/s_vs_u_15pct_tests.csv` | S vs U total-token savings against 15% | `threshold` is the comparison point. `p_one_sided_gt_threshold` tests savings above that point. `p_two_sided_equal_threshold` tests equality. |
| `data/s_vs_u_prompt_token_tests.csv` | S vs U on input (prompt) tokens | Same savings sign as the total-token tests. The documented 10% provider-input target is a separate question; this table does not settle it. |
| `data/independence_tokens.csv` | four-arm token interaction for one scope | Compares ΣSX/ΣU with (ΣS/ΣU)·(ΣX/ΣU). `log_interaction` is log(SX) + log(U) − log(S) − log(X). `p_two_sided` is the bootstrap p-value. |
| `data/independence_accuracy.csv` | four-arm accuracy interaction for one scope and pairing rule | `interaction_pp` = (SX − U) − [(S − U) + (X − U)], in percentage points. `p_signflip_two_sided` is the permutation p-value. |
| `data/xfire_summary_by_set.csv` | X-cue presence for one scope and thinking mode | `x_cue_present_cases` counts scoring cases whose presented tools contained an X cue. The flag is identical across thinking modes in this packet. |
| `data/xfire_strata_accuracy_tests.csv` | an accuracy pair inside an X-cue stratum | Same accuracy columns as the pairwise file. `stratum` is `X_cue_present`, `X_cue_absent`, `X_cue_present_single_turn_only`, `X_cue_present_memory_kv_plus_vector`, or `X_cue_absent_excluding_memory_rec_sum`. |
| `data/xfire_strata_token_tests.csv` | a token pair, or an independence test, inside an X-cue stratum | Rows with `pair` like `S vs U` use the savings columns. Rows with `pair` = `INDEPENDENCE_TOKENS` use the ratio and `log_interaction` columns. |

`data/dashboard_data.json` repeats these tables as JSON (`datasets.*.records`). It sets top-level `official_settlement` to false and repeats that flag on each record. `dashboard.html` is built from that file. A later calculation fix is a regenerated data file, then a rebuild of the HTML.

## Open the page

Open `dashboard.html` in a browser. That is the whole page: no sidecar JavaScript, stylesheet, or JSON, and no local HTTP server. The same file is the object Jacky can later upload by hand. The layout keeps the accepted 1440px desktop view and reflows on narrower windows. The status banner stays readable. Counts, p-values, bounds, point estimates, and the snapshot time come from the generated files that were copied in when the HTML was built. The snapshot line is the test-table modification time, shown in Asia/Hong_Kong.

## Rebuild the page

From this folder, after `data/dashboard_data.json` (and the manifest, if it changed) has been regenerated:

```bash
cd studies/unofficial-on-off-stat-tests-2026-12-04
python3 build_dashboard_html.py
```

The script reads `data/dashboard_data.json` and `packet_manifest.json`, inlines `dashboard_src/dash.css` and `dashboard_src/app.js`, and writes `dashboard.html`. Do not type statistical results into the HTML. `dashboard_src/` is the page source for that build. It is not a second site.

## Scripts

`scripts/` holds the builders that produced this packet: `build_case_table.py`, `stat_tests.py`, `verify_stat_tests.py`, `make_report.py`, and `build_dashboard_data.py`. They are archived as written. Each one points at absolute paths on the machine that built the packet (`/home/box/cos/...`), including the two read-only evaluate packets named in `packet_manifest.json`. Those packets are not in this repository. These scripts are not launchers for `python -m tool_compression`.

`verify_result.json` is the verifier output already produced for this packet.
