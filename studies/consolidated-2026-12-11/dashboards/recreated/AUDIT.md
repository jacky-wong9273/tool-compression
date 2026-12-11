# Independent Numerical & DOM Audit Report (`AUDIT.md`)

Status: `official_settlement = false` (unofficial consolidation; not READY / not official settlement).

## 1. Artifacts Audited & Integrity Digests

| Role | File Path | SHA-256 | `official_settlement` | Status |
|---|---|---|---|---|
| Raw per-case CSV (ground truth) | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` | `False` (all 6,254 rows) | **MATCH (locked)** |
| Baseline previous-style dashboard | `studies/consolidated-2026-12-11/dashboards/preferred-previous-style/dashboard.html` | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | `false` | **MATCH (untouched)** |
| Recreated previous-style dashboard | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `dd713a84b57bc0da550be198eef44ddf7f15f753caf799d38d0c510c3333ec54` | `false` (top-level & all 596 records) | **VERIFIED** |

## 2. Audit Scope & Summary of Findings

Every figure embedded in or rendered by both `preferred-previous-style/dashboard.html` and `recreated/dashboard.html` was independently recomputed directly from `raw-data/per_case_accuracy_tokens.csv` (`SEED = 20261204`, `B = 10,000`) and verified in real headless Chrome (`playwright-core` + `/usr/bin/google-chrome`) via `scripts/verify_dashboards.py`:

| Audit Layer | Baseline (`preferred-previous-style`) | Recreated (`recreated`) | Numerical Mismatches |
|---|---:|---:|---:|
| Embedded JSON datasets / records | `10` datasets / `624` records (`5,968` numeric fields) | `9` datasets / `596` records | **`0`** |
| Interactive table DOM states swept | `54` (`36` Results + `9` Indep + `9` S vs X) | `99` (`72` Results + `9` Indep + `18` S vs X) | **`0`** |
| Rendered DOM data cells checked | `9,816` (`6,360` numeric + `3,456` diagonal `NA`) | `19,416` (`12,504` numeric + `6,912` diagonal `NA`) | **`0`** |
| Same-ground p-value tooltips verified | Partial (`Results` only, without `thinking_mode` / `pairing_rule`) | `4,800 / 4,800` (`100%` of p-value cells across all views) | **`0`** |
| Browser errors / sticky-header overlaps | `0` errors / `0` overlaps | `0` errors / `0` overlaps | **`0`** |

### Structural & Presentation Findings Addressed in `recreated/dashboard.html`

While **0 arithmetic mismatches** exist between `preferred-previous-style/dashboard.html` and `per_case_accuracy_tokens.csv`, four presentation/same-ground issues in the baseline were identified and resolved:

1. **Finding P1 — Fixed `10% / 15% / 20%` threshold dilution on `multi_turn_long_context` (and single-turn sets):** Baseline rendered only `10% | 15% | 20% | @ p=0.05`, omitting point `Save %`, `Tok/case`, and `p (>0%)` even though `savings_point_pct`, `sum_A`, `sum_B`, and `p_perm_one_sided_saving_gt_0` were already in `#packet`. On `multi_turn_long_context` (`S vs U`), large post-Step-0 tool-return context payloads inflate control `U` tokens by `2.61×` (`on`) and `2.19×` (`off`) and widen bootstrap SD by `~2.8×`, causing `10% / 15% / 20%` p-values to render unhighlighted (`0.193 | 0.687 | 0.967` `on`; `0.589 | 0.996 | 1.000` `off`) despite `+21.9k` tok/case (`+13.3%`, `p_perm = 0.0003`) in `on` and `+10.0k` tok/case (`+9.4%`, `p_perm < 0.0001`) in `off`. **Resolution:** Default `Summary` view displays `Save | Tok/case | @ p=0.05 | p (>0%)`, with a `Token view: Summary | Thresholds` toggle restoring `10% | 15% | 20% | @ p=0.05`.
2. **Finding P2 — Row `n` (`155`) vs token-save `n` (`125`) visual ambiguity under `All ids` on `thinking-off | memory_rec_sum`:** When `Accuracy pairing` is switched to `All ids`, the row's leading `n` cell shows `155` (for `all_ids` accuracy) while token-save on the same row stays `both_finished` (`n = 125`, since `U`'s 30 skipped cases have no token bills). **Resolution:** Mode headers explicitly display `acc: <rule> · tok: both_finished`, and whenever `n_tok != n_acc` (`off | memory_rec_sum` under `All ids`), an inline `n=125` badge renders inside the first token-save cell.
3. **Finding P3 — Missing same-ground metadata on `Independence` and `S vs X` p-value cells:** Baseline `Independence` and `S vs X` p-value cells lacked `title` tooltips stating `thinking_mode`, paired `n` (`same case_ids`), and `pairing_rule`. **Resolution:** Every displayed p-value across `Results`, `Independence`, and `S vs X` (`4,800` rendered p-value cells across all states) now states `thinking-<mode>`, arm pair, `n = <paired>[/<total>] same case_ids`, `pairing = <rule>`, and test details.
4. **Finding P4 — Residual unused `verify_15pct_s_vs_u` table in baseline `#packet`:** After removing the S 15% token-cut UI view in the 10 Dec revision, baseline `#packet` retained an unused 28-row `verify_15pct_s_vs_u` dataset (whose rows also omitted the per-record `official_settlement` key, though top-level `official_settlement` was `false`). **Resolution:** Verified all 28 rows against `per_case_accuracy_tokens.csv` (`0` math mismatches) and removed the unused dataset from `recreated/dashboard.html`, where `official_settlement: false` holds at top level and on all `596` records.

---

## 3. Global CSV, Overview & X-Cue Coverage Audit

Source: `raw-data/per_case_accuracy_tokens.csv` (`6,254` rows × `42` columns).

| Checked Figure / Invariant | Raw CSV Recomputed | Baseline UI / Packet | Recreated UI / Packet | Verdict |
|---|---:|---:|---:|---|
| Total rows (`thinking-on` + `thinking-off`) | `6,254` (`3,127` + `3,127`) | `3,127` cases/mode | `3,127` scoring cases/mode | **MATCH** |
| Scoring sets (catalog order) | `14` (`0` `*_prereq_*` rows) | `14` | `14` | **MATCH** |
| Identical scoring `case_id` set across `on` & `off` | `3,127 / 3,127` identical | `3,127 / 3,127` | `3,127 / 3,127` | **MATCH** |
| `thinking-on` unfinished scoring slots (`U,S,X,SX`) | `0, 0, 0, 0` (`0` total) | `0` | `0` | **MATCH** |
| `thinking-off` unfinished scoring slots (`U,S,X,SX`) | `30, 0, 0, 1` (`31` total) | `30` (`memory_rec_sum` U), `1` (`multi_turn_miss_func` SX) | `30` (`memory_rec_sum` U), `1` (`multi_turn_miss_func` SX) | **MATCH** |
| `prompt_tokens + output_tokens == total_tokens` | `24,985 / 24,985` finished slots | exact | exact | **MATCH** |
| X cue at 100% (`memory_kv`, `memory_vector`) | `155/155` (`100.0%`) each | unmasked numeric | unmasked numeric | **MATCH** |
| Partial-X sets (`multiple`, `parallel_multiple`, `live_multiple`, `live_irrelevance`) | `4/200 (2.0%)`, `3/200 (1.5%)`, `13/1053 (1.2%)`, `8/372 (2.2%)` | `.na` + exact partial-X tooltip | `.na` + exact partial-X tooltip | **MATCH** |
| Zero-X sets (remaining 8 sets) | `0 / n_total` (`0.0%`) | `.na` + exact `0/n` tooltip | `.na` + exact `0/n` tooltip | **MATCH** |

---

## 4. `Results` — Raw Accuracy & Two-Sided Exact McNemar Audit (vs Control `U`)

Source: `per_case_accuracy_tokens.csv` (`correct_*`, `correct_allids_*`, `finished_*`). In `thinking-on`, `all_ids` and `both_finished` are identical (`0` skips). On the 12 sets outside `memory_kv` and `memory_vector`, `X` and `SX` render as diagonal `NA` in both baseline and recreated dashboards (underlying packet figures were also audited and matched 100%).

| Mode | Pairing | Set | `n` | Raw CSV `U` (`c/n`) | Raw CSV `S` (`c/n`) | McNemar `S vs U` (`+b/-c`, `p`) | `X` / `X vs U` (if 100%-X) | `SX` / `SX vs U` (if 100%-X) | Baseline | Recreated | Verdict |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| `on` | `all_ids` (`=both_fin`) | `multiple` | `200` | `92.5%` (`185/200`) | `93.0%` (`186/200`) | `+5/-4`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `92.5%`, `93.0%`, `1.000` | `92.5%`, `93.0%`, `1.000` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `parallel_multiple` | `200` | `81.5%` (`163/200`) | `84.0%` (`168/200`) | `+10/-5`, `p=0.302` | `NA` *(masked)* | `NA` *(masked)* | `81.5%`, `84.0%`, `0.302` | `81.5%`, `84.0%`, `0.302` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_multiple` | `1053` | `75.5%` (`795/1053`) | `76.1%` (`801/1053`) | `+43/-37`, `p=0.576` | `NA` *(masked)* | `NA` *(masked)* | `75.5%`, `76.1%`, `0.576` | `75.5%`, `76.1%`, `0.576` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `100.0%`, `100.0%`, `1.000` | `100.0%`, `100.0%`, `1.000` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `66.7%` (`16/24`) | `+2/-3`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `70.8%`, `66.7%`, `1.000` | `70.8%`, `66.7%`, `1.000` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_irrelevance` | `372` | `76.6%` (`285/372`) | `75.5%` (`281/372`) | `+4/-8`, `p=0.388` | `NA` *(masked)* | `NA` *(masked)* | `76.6%`, `75.5%`, `0.388` | `76.6%`, `75.5%`, `0.388` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `live_relevance` | `11` | `63.6%` (`7/11`) | `72.7%` (`8/11`) | `+1/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `63.6%`, `72.7%`, `1.000` | `63.6%`, `72.7%`, `1.000` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `multi_turn_base` | `200` | `63.0%` (`126/200`) | `59.5%` (`119/200`) | `+18/-25`, `p=0.360` | `NA` *(masked)* | `NA` *(masked)* | `63.0%`, `59.5%`, `0.360` | `63.0%`, `59.5%`, `0.360` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `multi_turn_miss_func` | `200` | `51.5%` (`103/200`) | `48.5%` (`97/200`) | `+20/-26`, `p=0.461` | `NA` *(masked)* | `NA` *(masked)* | `51.5%`, `48.5%`, `0.461` | `51.5%`, `48.5%`, `0.461` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `multi_turn_miss_param` | `200` | `47.5%` (`95/200`) | `47.0%` (`94/200`) | `+24/-25`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `47.5%`, `47.0%`, `1.000` | `47.5%`, `47.0%`, `1.000` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `multi_turn_long_context` | `200` | `57.5%` (`115/200`) | `54.5%` (`109/200`) | `+19/-25`, `p=0.451` | `NA` *(masked)* | `NA` *(masked)* | `57.5%`, `54.5%`, `0.451` | `57.5%`, `54.5%`, `0.451` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `memory_kv` | `155` | `77.4%` (`120/155`) | `74.2%` (`115/155`) | `+13/-18`, `p=0.473` | `79.4%` (`123/155`), `p=0.736` | `78.1%` (`121/155`), `p=1.000` | `77.4%`, `74.2%`, `0.473` | `77.4%`, `74.2%`, `0.473` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `memory_vector` | `155` | `79.4%` (`123/155`) | `78.1%` (`121/155`) | `+14/-16`, `p=0.856` | `83.9%` (`130/155`), `p=0.210` | `84.5%` (`131/155`), `p=0.169` | `79.4%`, `78.1%`, `0.856` | `79.4%`, `78.1%`, `0.856` | **MATCH** |
| `on` | `all_ids` (`=both_fin`) | `memory_rec_sum` | `155` | `80.0%` (`124/155`) | `79.4%` (`123/155`) | `+11/-12`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `80.0%`, `79.4%`, `1.000` | `80.0%`, `79.4%`, `1.000` | **MATCH** |
| `off` | `both_finished` | `multiple` | `200` | `93.5%` (`187/200`) | `93.0%` (`186/200`) | `+0/-1`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `93.5%`, `93.0%`, `1.000` | `93.5%`, `93.0%`, `1.000` | **MATCH** |
| `off` | `both_finished` | `parallel_multiple` | `200` | `87.5%` (`175/200`) | `88.0%` (`176/200`) | `+3/-2`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `87.5%`, `88.0%`, `1.000` | `87.5%`, `88.0%`, `1.000` | **MATCH** |
| `off` | `both_finished` | `live_multiple` | `1053` | `77.6%` (`817/1053`) | `77.0%` (`811/1053`) | `+12/-18`, `p=0.362` | `NA` *(masked)* | `NA` *(masked)* | `77.6%`, `77.0%`, `0.362` | `77.6%`, `77.0%`, `0.362` | **MATCH** |
| `off` | `both_finished` | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `100.0%`, `100.0%`, `1.000` | `100.0%`, `100.0%`, `1.000` | **MATCH** |
| `off` | `both_finished` | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `75.0%` (`18/24`) | `+1/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `70.8%`, `75.0%`, `1.000` | `70.8%`, `75.0%`, `1.000` | **MATCH** |
| `off` | `both_finished` | `live_irrelevance` | `372` | `79.6%` (`296/372`) | `79.3%` (`295/372`) | `+8/-9`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `79.6%`, `79.3%`, `1.000` | `79.6%`, `79.3%`, `1.000` | **MATCH** |
| `off` | `both_finished` | `live_relevance` | `11` | `81.8%` (`9/11`) | `72.7%` (`8/11`) | `+0/-1`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `81.8%`, `72.7%`, `1.000` | `81.8%`, `72.7%`, `1.000` | **MATCH** |
| `off` | `both_finished` | `multi_turn_base` | `200` | `68.5%` (`137/200`) | `67.0%` (`134/200`) | `+12/-15`, `p=0.701` | `NA` *(masked)* | `NA` *(masked)* | `68.5%`, `67.0%`, `0.701` | `68.5%`, `67.0%`, `0.701` | **MATCH** |
| `off` | `both_finished` | `multi_turn_miss_func` | `200` | `50.5%` (`101/200`) | `50.0%` (`100/200`) | `+19/-20`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `50.5%`, `50.0%`, `1.000` | `50.5%`, `50.0%`, `1.000` | **MATCH** |
| `off` | `both_finished` | `multi_turn_miss_param` | `200` | `48.0%` (`96/200`) | `50.5%` (`101/200`) | `+15/-10`, `p=0.424` | `NA` *(masked)* | `NA` *(masked)* | `48.0%`, `50.5%`, `0.424` | `48.0%`, `50.5%`, `0.424` | **MATCH** |
| `off` | `both_finished` | `multi_turn_long_context` | `200` | `61.0%` (`122/200`) | `57.0%` (`114/200`) | `+9/-17`, `p=0.169` | `NA` *(masked)* | `NA` *(masked)* | `61.0%`, `57.0%`, `0.169` | `61.0%`, `57.0%`, `0.169` | **MATCH** |
| `off` | `both_finished` | `memory_kv` | `155` | `45.2%` (`70/155`) | `34.8%` (`54/155`) | `+16/-32`, `p=0.029` | `52.9%` (`82/155`), `p=0.081` | `52.3%` (`81/155`), `p=0.126` | `45.2%`, `34.8%`, `0.029` | `45.2%`, `34.8%`, `0.029` | **MATCH** |
| `off` | `both_finished` | `memory_vector` | `155` | `49.7%` (`77/155`) | `58.1%` (`90/155`) | `+28/-15`, `p=0.066` | `49.7%` (`77/155`), `p=1.000` | `52.9%` (`82/155`), `p=0.542` | `49.7%`, `58.1%`, `0.066` | `49.7%`, `58.1%`, `0.066` | **MATCH** |
| `off` | `both_finished` | `memory_rec_sum` | `125` | `73.6%` (`92/125`) | `74.4%` (`93/125`) | `+14/-13`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `73.6%`, `74.4%`, `1.000` | `73.6%`, `74.4%`, `1.000` | **MATCH** |
| `off` | `all_ids` | `multiple` | `200` | `93.5%` (`187/200`) | `93.0%` (`186/200`) | `+0/-1`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `93.5%`, `93.0%`, `1.000` | `93.5%`, `93.0%`, `1.000` | **MATCH** |
| `off` | `all_ids` | `parallel_multiple` | `200` | `87.5%` (`175/200`) | `88.0%` (`176/200`) | `+3/-2`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `87.5%`, `88.0%`, `1.000` | `87.5%`, `88.0%`, `1.000` | **MATCH** |
| `off` | `all_ids` | `live_multiple` | `1053` | `77.6%` (`817/1053`) | `77.0%` (`811/1053`) | `+12/-18`, `p=0.362` | `NA` *(masked)* | `NA` *(masked)* | `77.6%`, `77.0%`, `0.362` | `77.6%`, `77.0%`, `0.362` | **MATCH** |
| `off` | `all_ids` | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `100.0%`, `100.0%`, `1.000` | `100.0%`, `100.0%`, `1.000` | **MATCH** |
| `off` | `all_ids` | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `75.0%` (`18/24`) | `+1/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `70.8%`, `75.0%`, `1.000` | `70.8%`, `75.0%`, `1.000` | **MATCH** |
| `off` | `all_ids` | `live_irrelevance` | `372` | `79.6%` (`296/372`) | `79.3%` (`295/372`) | `+8/-9`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `79.6%`, `79.3%`, `1.000` | `79.6%`, `79.3%`, `1.000` | **MATCH** |
| `off` | `all_ids` | `live_relevance` | `11` | `81.8%` (`9/11`) | `72.7%` (`8/11`) | `+0/-1`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `81.8%`, `72.7%`, `1.000` | `81.8%`, `72.7%`, `1.000` | **MATCH** |
| `off` | `all_ids` | `multi_turn_base` | `200` | `68.5%` (`137/200`) | `67.0%` (`134/200`) | `+12/-15`, `p=0.701` | `NA` *(masked)* | `NA` *(masked)* | `68.5%`, `67.0%`, `0.701` | `68.5%`, `67.0%`, `0.701` | **MATCH** |
| `off` | `all_ids` | `multi_turn_miss_func` | `200` | `50.5%` (`101/200`) | `50.0%` (`100/200`) | `+19/-20`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | `50.5%`, `50.0%`, `1.000` | `50.5%`, `50.0%`, `1.000` | **MATCH** |
| `off` | `all_ids` | `multi_turn_miss_param` | `200` | `48.0%` (`96/200`) | `50.5%` (`101/200`) | `+15/-10`, `p=0.424` | `NA` *(masked)* | `NA` *(masked)* | `48.0%`, `50.5%`, `0.424` | `48.0%`, `50.5%`, `0.424` | **MATCH** |
| `off` | `all_ids` | `multi_turn_long_context` | `200` | `61.0%` (`122/200`) | `57.0%` (`114/200`) | `+9/-17`, `p=0.169` | `NA` *(masked)* | `NA` *(masked)* | `61.0%`, `57.0%`, `0.169` | `61.0%`, `57.0%`, `0.169` | **MATCH** |
| `off` | `all_ids` | `memory_kv` | `155` | `45.2%` (`70/155`) | `34.8%` (`54/155`) | `+16/-32`, `p=0.029` | `52.9%` (`82/155`), `p=0.081` | `52.3%` (`81/155`), `p=0.126` | `45.2%`, `34.8%`, `0.029` | `45.2%`, `34.8%`, `0.029` | **MATCH** |
| `off` | `all_ids` | `memory_vector` | `155` | `49.7%` (`77/155`) | `58.1%` (`90/155`) | `+28/-15`, `p=0.066` | `49.7%` (`77/155`), `p=1.000` | `52.9%` (`82/155`), `p=0.542` | `49.7%`, `58.1%`, `0.066` | `49.7%`, `58.1%`, `0.066` | **MATCH** |
| `off` | `all_ids` | `memory_rec_sum` | `155` | `59.4%` (`92/155`) | `68.4%` (`106/155`) | `+27/-13`, `p=0.038` | `NA` *(masked)* | `NA` *(masked)* | `59.4%`, `68.4%`, `0.038` | `59.4%`, `68.4%`, `0.038` | **MATCH** |

> **Note on masked `SX` on `off | multi_turn_miss_func`:** `SX` had `1` unfinished case (`multi_turn_miss_func_178`) and is masked `NA` in UI; its underlying packet record (`100/200 = 50.0%` under `all_ids` vs `100/199 = 50.2513%` under `both_finished`) was also verified against `per_case_accuracy_tokens.csv` (`0` discrepancies across all `56` `raw_accuracy` and `168` `accuracy_vs_control` records).

---

## 5. `Results` — Token-Save Figures Audit (`Summary` & `Thresholds`, `both_finished`)

Source: `per_case_accuracy_tokens.csv` (`total_tokens_*`, `bills_*`, `finished_*`; `SEED = 20261204`, `B = 10,000`). All 36 unmasked `(mode, set, editor vs U)` rows (28 `S vs U` + 4 `X vs U` + 4 `SX vs U` on `memory_kv` and `memory_vector`) are listed below; the remaining 48 masked `X vs U` / `SX vs U` packet records were also verified with `0` discrepancies.

| Mode | Set | Pair | `n` | Raw CSV `ΣT_A` / `ΣT_B` | `Save` *(Recreated Summary)* | `Tok/case` *(Recreated Summary)* | `@ p=0.05` *(Both)* | `p (>0%)` *(Recreated Summary)* | `10% \| 15% \| 20%` *(Baseline & Thresholds)* | Verdict |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `on` | `multiple` | `S vs U` | `200` | `147,791` / `153,719` | `+3.9%` | `+30` | `+3.2%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `on` | `parallel_multiple` | `S vs U` | `200` | `188,073` / `192,493` | `+2.3%` | `+22` | `+0.8%` | `0.002` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `on` | `live_multiple` | `S vs U` | `1053` | `1,408,601` / `1,449,148` | `+2.8%` | `+39` | `+2.2%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `on` | `live_parallel` | `S vs U` | `2` | `1,316` / `1,317` | `+0.1%` | `+1` | `-0.9%` | `0.500` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `on` | `live_parallel_multiple` | `S vs U` | `24` | `30,672` / `31,480` | `+2.6%` | `+34` | `+1.7%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `on` | `live_irrelevance` | `S vs U` | `372` | `533,210` / `543,836` | `+2.0%` | `+29` | `+0.6%` | `0.006` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `on` | `live_relevance` | `S vs U` | `11` | `16,324` / `16,566` | `+1.5%` | `+22` | `-4.2%` | `0.375` | `0.995 \| 1.000 \| 1.000` | **MATCH** |
| `on` | `multi_turn_base` | `S vs U` | `200` | `9,769,566` / `12,608,225` | `+22.5%` | `+14.2k` | `+20.3%` | `<0.0001` | `<0.0001 \| <0.0001 \| 0.029` | **MATCH** |
| `on` | `multi_turn_miss_func` | `S vs U` | `200` | `16,227,716` / `20,106,034` | `+19.3%` | `+19.4k` | `+14.3%` | `<0.0001` | `0.002 \| 0.082 \| 0.609` | **MATCH** |
| `on` | `multi_turn_miss_param` | `S vs U` | `200` | `12,798,287` / `15,784,407` | `+18.9%` | `+14.9k` | `+16.1%` | `<0.0001` | `<0.0001 \| 0.013 \| 0.732` | **MATCH** |
| `on` | `multi_turn_long_context` | `S vs U` | `200` | `28,515,037` / `32,894,288` | `+13.3%` | `+21.9k` | `+7.0%` | `0.0003` | `0.193 \| 0.687 \| 0.967` | **MATCH** |
| `on` | `memory_kv` | `S vs U` | `155` | `1,592,555` / `1,823,324` | `+12.7%` | `+1.5k` | `+3.5%` | `0.012` | `0.306 \| 0.675 \| 0.931` | **MATCH** |
| `on` | `memory_kv` | `X vs U` | `155` | `1,872,407` / `1,823,324` | `-2.7%` | `-317` | `-15.5%` | `0.650` | `0.972 \| 0.997 \| 1.000` | **MATCH** |
| `on` | `memory_kv` | `SX vs U` | `155` | `1,707,301` / `1,823,324` | `+6.4%` | `+749` | `-2.0%` | `0.106` | `0.769 \| 0.969 \| 0.999` | **MATCH** |
| `on` | `memory_vector` | `S vs U` | `155` | `1,229,291` / `2,054,075` | `+40.2%` | `+5.3k` | `+1.8%` | `0.055` | `0.138 \| 0.212 \| 0.287` | **MATCH** |
| `on` | `memory_vector` | `X vs U` | `155` | `1,430,741` / `2,054,075` | `+30.3%` | `+4.0k` | `-15.1%` | `0.273` | `0.316 \| 0.356 \| 0.397` | **MATCH** |
| `on` | `memory_vector` | `SX vs U` | `155` | `1,592,128` / `2,054,075` | `+22.5%` | `+3.0k` | `-25.9%` | `0.384` | `0.368 \| 0.423 \| 0.494` | **MATCH** |
| `on` | `memory_rec_sum` | `S vs U` | `155` | `984,005` / `1,029,303` | `+4.4%` | `+292` | `-12.3%` | `0.334` | `0.747 \| 0.894 \| 0.971` | **MATCH** |
| `off` | `multiple` | `S vs U` | `200` | `138,644` / `144,451` | `+4.0%` | `+29` | `+3.8%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `parallel_multiple` | `S vs U` | `200` | `169,737` / `174,835` | `+2.9%` | `+25` | `+2.7%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `live_multiple` | `S vs U` | `1053` | `1,318,528` / `1,359,035` | `+3.0%` | `+38` | `+2.9%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `live_parallel` | `S vs U` | `2` | `1,219` / `1,241` | `+1.8%` | `+11` | `+1.6%` | `0.250` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `live_parallel_multiple` | `S vs U` | `24` | `28,744` / `29,645` | `+3.0%` | `+38` | `+2.6%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `live_irrelevance` | `S vs U` | `372` | `467,121` / `483,915` | `+3.5%` | `+45` | `+3.2%` | `<0.0001` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `live_relevance` | `S vs U` | `11` | `13,843` / `14,276` | `+3.0%` | `+39` | `+2.3%` | `0.0005` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `multi_turn_base` | `S vs U` | `200` | `7,416,482` / `9,660,219` | `+23.2%` | `+11.2k` | `+21.9%` | `<0.0001` | `<0.0001 \| <0.0001 \| 0.0002` | **MATCH** |
| `off` | `multi_turn_miss_func` | `S vs U` | `200` | `9,921,222` / `12,683,043` | `+21.8%` | `+13.8k` | `+19.3%` | `<0.0001` | `<0.0001 \| <0.0001 \| 0.125` | **MATCH** |
| `off` | `multi_turn_miss_param` | `S vs U` | `200` | `9,047,464` / `11,573,123` | `+21.8%` | `+12.6k` | `+20.2%` | `<0.0001` | `<0.0001 \| <0.0001 \| 0.032` | **MATCH** |
| `off` | `multi_turn_long_context` | `S vs U` | `200` | `19,184,022` / `21,180,286` | `+9.4%` | `+10.0k` | `+5.7%` | `<0.0001` | `0.589 \| 0.996 \| 1.000` | **MATCH** |
| `off` | `memory_kv` | `S vs U` | `155` | `735,103` / `878,243` | `+16.3%` | `+923` | `+6.7%` | `0.002` | `0.136 \| 0.401 \| 0.752` | **MATCH** |
| `off` | `memory_kv` | `X vs U` | `155` | `1,251,274` / `878,243` | `-42.5%` | `-2.4k` | `-58.5%` | `1.000` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `memory_kv` | `SX vs U` | `155` | `944,667` / `878,243` | `-7.6%` | `-429` | `-17.3%` | `0.925` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `memory_vector` | `S vs U` | `155` | `531,321` / `639,719` | `+16.9%` | `+699` | `+10.7%` | `<0.0001` | `0.033 \| 0.307 \| 0.810` | **MATCH** |
| `off` | `memory_vector` | `X vs U` | `155` | `715,073` / `639,719` | `-11.8%` | `-486` | `-22.0%` | `0.982` | `1.000 \| 1.000 \| 1.000` | **MATCH** |
| `off` | `memory_vector` | `SX vs U` | `155` | `513,401` / `639,719` | `+19.7%` | `+815` | `+13.7%` | `<0.0001` | `0.006 \| 0.100 \| 0.528` | **MATCH** |
| `off` | `memory_rec_sum` | `S vs U` | `125` | `651,320` / `609,433` | `-6.9%` | `-335` | `-13.3%` | `0.967` | `1.000 \| 1.000 \| 1.000` | **MATCH** |

---

## 6. `Independence` (`S × X = SX`) Figures Audit (`memory_kv` & `memory_vector`)

Source: `per_case_accuracy_tokens.csv` (4-arm paired case bootstrap, `B = 10,000`, `SEED = 20261204`). All 4 arms finished `155 / 155` cases (`0` skips) in both modes, so `all_ids` and `both_finished` yield identical values.

| Mode | Set | `n` | `SX save` | `Predicted save` | Token `p` (`gate`) | `SX acc` | `Predicted acc` | Acc `p` (`gate`) | Baseline | Recreated | Verdict |
|---|---|---:|---:|---:|---|---:|---:|---|---|---|---|
| `on` | `memory_kv` | `155` | `+6.4%` | `+10.3%` | `0.637` (`retain`) | `78.1%` | `76.0%` | `0.693` (`retain`) | exact match | exact match | **MATCH** |
| `on` | `memory_vector` | `155` | `+22.5%` | `+58.3%` | `0.0498` (`reject`) | `84.5%` | `82.5%` | `0.645` (`retain`) | exact match | exact match | **MATCH** |
| `off` | `memory_kv` | `155` | `-7.6%` | `-19.3%` | `0.201` (`retain`) | `52.3%` | `40.8%` | `0.059` (`retain`) | exact match | exact match | **MATCH** |
| `off` | `memory_vector` | `155` | `+19.7%` | `+7.2%` | `0.045` (`reject`) | `52.9%` | `58.1%` | `0.469` (`retain`) | exact match | exact match | **MATCH** |

---

## 7. `S vs X` Special-Analysis Figures Audit (`memory_kv` & `memory_vector`)

Source: `per_case_accuracy_tokens.csv` (`arm_A = S`, `arm_B = X`, `155 / 155` finished on both arms in `on` and `off`).

| Mode | Set | `n` | `S acc` (`c/n`) | `X acc` (`c/n`) | McNemar `p` | `Save` *(Summary)* | `Tok/case` *(Summary)* | `@ p=0.05` *(Both)* | `p (>0%)` *(Summary)* | `10% \| 15% \| 20%` *(Baseline & Thresholds)* | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `on` | `memory_kv` | `155` | `74.2%` (`115/155`) | `79.4%` (`123/155`) | `0.229` | `+14.9%` | `+1.8k` | `+5.8%` | `0.007` | `0.194 \| 0.505 \| 0.834` | **MATCH** |
| `on` | `memory_vector` | `155` | `78.1%` (`121/155`) | `83.9%` (`130/155`) | `0.163` | `+14.1%` | `+1.3k` | `-3.4%` | `0.098` | `0.338 \| 0.545 \| 0.740` | **MATCH** |
| `off` | `memory_kv` | `155` | `34.8%` (`54/155`) | `52.9%` (`82/155`) | `0.0005` | `+41.3%` | `+3.3k` | `+33.6%` | `<0.0001` | `<0.0001 \| <0.0001 \| <0.0001` | **MATCH** |
| `off` | `memory_vector` | `155` | `58.1%` (`90/155`) | `49.7%` (`77/155`) | `0.105` | `+25.7%` | `+1.2k` | `+19.2%` | `<0.0001` | `0.0002 \| 0.004 \| 0.076` | **MATCH** |

---

## 8. Long-Context Cross-Check (`CONSOLIDATED.md` & `long-context-carbon/REVIEW.md`)

All figures quoted in `CONSOLIDATED.md` (§4) and `long-context-carbon/REVIEW.md` (§2.2 & §4.1) were cross-checked directly against `per_case_accuracy_tokens.csv`:

| Quantity (`S vs U`, `n = 200` paired) | `on`: `multi_turn_base` | `on`: `multi_turn_long_context` | `off`: `multi_turn_base` | `off`: `multi_turn_long_context` | Source | Verdict |
|---|---:|---:|---:|---:|---|---|
| `Σ total_tokens_U` / `Σ total_tokens_S` | `12,608,225` / `9,769,566` | `32,894,288` / `28,515,037` | `9,660,219` / `7,416,482` | `21,180,286` / `19,184,022` | `per_case_accuracy_tokens.csv` | **MATCH** |
| Mean `U` tokens/case (dilution ratio) | `63,041.1` (`1.00×`) | `164,471.4` (`2.61×`) | `48,301.1` (`1.00×`) | `105,901.4` (`2.19×`) | `per_case_accuracy_tokens.csv` | **MATCH** |
| Prompt share of `total_tokens_U` | `97.01%` | `98.24%` | `98.09%` | `98.67%` | `per_case_accuracy_tokens.csv` | **MATCH** |
| Total tokens saved (`Tok/case`) | `+2,838,659` (`+14.2k`) | `+4,379,251` (`+21.9k`) | `+2,243,737` (`+11.2k`) | `+1,996,264` (`+10.0k`) | `per_case_accuracy_tokens.csv` | **MATCH** |
| Cohort `Save` (`@ p=0.05` 95% LB) | `+22.51%` (`+20.3%`) | `+13.31%` (`+7.0%`) | `+23.23%` (`+21.9%`) | `+9.43%` (`+5.7%`) | `per_case_accuracy_tokens.csv` | **MATCH** |
| Sign-flip `p (>0%)` (exact float → UI) | `0.000100` (`<0.0001`) | `0.000300` (`0.0003`) | `0.000100` (`<0.0001`) | `0.000100` (`<0.0001`) | `per_case_accuracy_tokens.csv` | **MATCH** |

