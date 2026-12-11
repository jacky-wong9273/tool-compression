# Independent Numerical & DOM Audit Report (`AUDIT.md`)

Status: `official_settlement = false` (unofficial consolidation; not READY / not official settlement).

## 1. Artifacts Audited & Integrity Digests

| Role | File Path | SHA-256 | `official_settlement` | Status |
|---|---|---|---|---|
| Recovered succeeded-run per-case CSV (`0` unfinished, `0` failed-session mixing) | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | `False` (all 6,254 rows) | **MATCH (locked)** |
| Exact Step-0 pre-payload companion CSV (`bills × P(0,0)`) | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | `False` (all 6,254 rows) | **MATCH (locked)** |
| Rebuilt previous-style dashboard (collision-free SHA-256 PRNG) | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd` | `false` (top-level & all 862 records) | **VERIFIED** |

> **Archive Note:** Pre-recovery mixed-token CSV (`ab43ea20…`), pre-recovery dashboard (`6cd4b9fb…`), and stale pre-retry tables (`6ec92559…`) have been removed from this reporting branch and archived on reference-only local branch `agy/reference-mixed-token-intermediaries-2026-12-12`.

## 2. Audit Scope & Summary of Findings

Every figure embedded in or rendered by `recreated/dashboard.html` was independently recomputed directly from `raw-data/per_case_accuracy_tokens.csv` (`25,016 / 25,016` slots verified step-for-step against scored BFCL `*_result.json` token sequences; `SEED = 20261204`, `B = 10,000`, collision-free length-prefixed SHA-256 PRNG) and verified in headless Chrome (`playwright-core` + `/usr/bin/google-chrome`) via `scripts/verify_dashboards.py`:

| Audit Layer | Rebuilt Previous-Style Dashboard (`recreated/dashboard.html`) | Numerical Mismatches |
|---|---:|---:|
| Embedded JSON datasets / records | `12` datasets / `862` records | **`0`** |
| Interactive table DOM states swept | `144` (`108` Results + `9` Indep + `27` S vs X across Summary, Pre-payload, and Total-token bases) | **`0`** |
| Rendered DOM data cells checked | `29,016` (`18,648` numeric + `10,368` diagonal `NA`) | **`0`** |
| Same-ground p-value tooltips verified | `7,968 / 7,968` (`100%` of p-value cells across all views) | **`0`** |
| Browser errors / sticky-header overlaps | `0` errors / `0` overlaps | **`0`** |

---

## 3. `Results` — Raw Accuracy & Two-Sided Exact McNemar Audit (vs Control `U`)

| Mode | Pairing | Set | `n` | Raw CSV `U` (`c/n`) | Raw CSV `S` (`c/n`) | McNemar `S vs U` (`+b/-c`, `p`) | `X` / `X vs U` (if 100%-X) | `SX` / `SX vs U` (if 100%-X) | Verdict |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `on` | `all_ids` (`=all_ids`) | `multiple` | `200` | `92.5%` (`185/200`) | `93.0%` (`186/200`) | `+5/-4`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `parallel_multiple` | `200` | `81.5%` (`163/200`) | `84.0%` (`168/200`) | `+10/-5`, `p=0.302` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `live_multiple` | `1053` | `75.5%` (`795/1053`) | `76.1%` (`801/1053`) | `+43/-37`, `p=0.576` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `66.7%` (`16/24`) | `+2/-3`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `live_irrelevance` | `372` | `76.6%` (`285/372`) | `75.5%` (`281/372`) | `+4/-8`, `p=0.388` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `live_relevance` | `11` | `63.6%` (`7/11`) | `72.7%` (`8/11`) | `+1/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `multi_turn_base` | `200` | `63.0%` (`126/200`) | `59.5%` (`119/200`) | `+18/-25`, `p=0.360` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `multi_turn_miss_func` | `200` | `51.5%` (`103/200`) | `48.5%` (`97/200`) | `+20/-26`, `p=0.461` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `multi_turn_miss_param` | `200` | `47.5%` (`95/200`) | `47.0%` (`94/200`) | `+24/-25`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `multi_turn_long_context` | `200` | `57.5%` (`115/200`) | `54.5%` (`109/200`) | `+19/-25`, `p=0.451` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `memory_kv` | `155` | `77.4%` (`120/155`) | `74.2%` (`115/155`) | `+13/-18`, `p=0.473` | `79.4%` (`123/155`), `p=0.736` | `78.1%` (`121/155`), `p=1.000` | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `memory_vector` | `155` | `79.4%` (`123/155`) | `78.1%` (`121/155`) | `+14/-16`, `p=0.856` | `83.9%` (`130/155`), `p=0.210` | `84.5%` (`131/155`), `p=0.169` | **MATCH** |
| `on` | `all_ids` (`=all_ids`) | `memory_rec_sum` | `155` | `80.0%` (`124/155`) | `79.4%` (`123/155`) | `+11/-12`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `multiple` | `200` | `93.5%` (`187/200`) | `93.0%` (`186/200`) | `+0/-1`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `parallel_multiple` | `200` | `87.5%` (`175/200`) | `88.0%` (`176/200`) | `+3/-2`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `live_multiple` | `1053` | `77.6%` (`817/1053`) | `77.0%` (`811/1053`) | `+12/-18`, `p=0.362` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `live_parallel` | `2` | `100.0%` (`2/2`) | `100.0%` (`2/2`) | `+0/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `live_parallel_multiple` | `24` | `70.8%` (`17/24`) | `75.0%` (`18/24`) | `+1/-0`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `live_irrelevance` | `372` | `79.6%` (`296/372`) | `79.3%` (`295/372`) | `+8/-9`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `live_relevance` | `11` | `81.8%` (`9/11`) | `72.7%` (`8/11`) | `+0/-1`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `multi_turn_base` | `200` | `68.5%` (`137/200`) | `67.0%` (`134/200`) | `+12/-15`, `p=0.701` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `multi_turn_miss_func` | `200` | `50.5%` (`101/200`) | `50.0%` (`100/200`) | `+19/-20`, `p=1.000` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `multi_turn_miss_param` | `200` | `48.0%` (`96/200`) | `50.5%` (`101/200`) | `+15/-10`, `p=0.424` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `multi_turn_long_context` | `200` | `61.0%` (`122/200`) | `57.0%` (`114/200`) | `+9/-17`, `p=0.169` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `memory_kv` | `155` | `45.2%` (`70/155`) | `34.8%` (`54/155`) | `+16/-32`, `p=0.029` | `52.9%` (`82/155`), `p=0.081` | `52.3%` (`81/155`), `p=0.126` | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `memory_vector` | `155` | `49.7%` (`77/155`) | `58.1%` (`90/155`) | `+28/-15`, `p=0.066` | `49.7%` (`77/155`), `p=1.000` | `52.9%` (`82/155`), `p=0.542` | **MATCH** |
| `off` | `both_finished` (`=all_ids`) | `memory_rec_sum` | `155` | `65.2%` (`101/155`) | `68.4%` (`106/155`) | `+20/-15`, `p=0.500` | `NA` *(masked)* | `NA` *(masked)* | **MATCH** |

---

## 4. `Results` — Succeeded-Run Token-Save Figures Audit (`Summary` & `Thresholds`, `both_finished`)

| Mode | Set | Pair | `n` | Succeeded `ΣT_A` / `ΣT_B` | `Save` | `Tok/case` | `@ p=0.05` | `p (>0%)` | `Pre-payload 10%\|15%\|20% (@0.05)` | `Unadj. Total 10%\|15%\|20%` | Verdict |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `on` | `multiple` | `S vs U` | `200` | `147,791` / `153,719` | `+3.9%` | `+30` | `+3.2%` | `<0.0001` | `1.000\|1.000\|1.000` (`+4.1%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `on` | `parallel_multiple` | `S vs U` | `200` | `188,073` / `192,493` | `+2.3%` | `+22` | `+0.8%` | `0.004` | `1.000\|1.000\|1.000` (`+3.5%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `on` | `live_multiple` | `S vs U` | `1053` | `1,408,601` / `1,449,148` | `+2.8%` | `+39` | `+2.2%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.1%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `on` | `live_parallel` | `S vs U` | `2` | `1,316` / `1,317` | `+0.1%` | `+1` | `-0.9%` | `0.500` | `1.000\|1.000\|1.000` (`+2.1%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `on` | `live_parallel_multiple` | `S vs U` | `24` | `30,672` / `31,480` | `+2.6%` | `+34` | `+1.7%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.2%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `on` | `live_irrelevance` | `S vs U` | `372` | `533,210` / `543,836` | `+2.0%` | `+29` | `+0.6%` | `0.004` | `1.000\|1.000\|1.000` (`+3.4%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `on` | `live_relevance` | `S vs U` | `11` | `16,324` / `16,566` | `+1.5%` | `+22` | `-4.2%` | `0.375` | `1.000\|1.000\|1.000` (`+2.4%`) | `0.994\|1.000\|1.000` | **MATCH** |
| `on` | `multi_turn_base` | `S vs U` | `200` | `9,769,566` / `12,608,225` | `+22.5%` | `+14.2k` | `+20.3%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+27.7%`) | `<0.0001\|<0.0001\|0.027` | **MATCH** |
| `on` | `multi_turn_miss_func` | `S vs U` | `200` | `16,227,716` / `20,106,034` | `+19.3%` | `+19.4k` | `+14.4%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+27.0%`) | `0.002\|0.077\|0.593` | **MATCH** |
| `on` | `multi_turn_miss_param` | `S vs U` | `200` | `12,798,287` / `15,784,407` | `+18.9%` | `+14.9k` | `+16.1%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+25.9%`) | `<0.0001\|0.011\|0.732` | **MATCH** |
| `on` | `multi_turn_long_context` | `S vs U` | `200` | `28,515,037` / `32,894,288` | `+13.3%` | `+21.9k` | `+7.1%` | `0.0002` | `<0.0001\|<0.0001\|<0.0001` (`+25.8%`) | `0.197\|0.686\|0.968` | **MATCH** |
| `on` | `memory_kv` | `S vs U` | `155` | `1,592,555` / `1,823,324` | `+12.7%` | `+1.5k` | `+3.7%` | `0.012` | `0.040\|0.330\|0.836` (`+10.4%`) | `0.304\|0.673\|0.929` | **MATCH** |
| `on` | `memory_kv` | `X vs U` | `155` | `1,872,407` / `1,823,324` | `-2.7%` | `-317` | `-15.6%` | `0.650` | `0.999\|1.000\|1.000` (`-13.6%`) | `0.974\|0.997\|1.000` | **MATCH** |
| `on` | `memory_kv` | `SX vs U` | `155` | `1,707,301` / `1,823,324` | `+6.4%` | `+749` | `-2.0%` | `0.110` | `0.541\|0.929\|0.999` (`+2.9%`) | `0.779\|0.967\|0.999` | **MATCH** |
| `on` | `memory_vector` | `S vs U` | `155` | `1,229,291` / `2,054,075` | `+40.2%` | `+5.3k` | `+2.0%` | `0.053` | `0.132\|0.485\|0.871` (`+7.4%`) | `0.141\|0.212\|0.283` | **MATCH** |
| `on` | `memory_vector` | `X vs U` | `155` | `1,430,741` / `2,054,075` | `+30.3%` | `+4.0k` | `-14.6%` | `0.269` | `0.994\|1.000\|1.000` (`-11.6%`) | `0.317\|0.357\|0.392` | **MATCH** |
| `on` | `memory_vector` | `SX vs U` | `155` | `1,592,128` / `2,054,075` | `+22.5%` | `+3.0k` | `-26.1%` | `0.383` | `0.095\|0.560\|0.952` (`+8.9%`) | `0.382\|0.433\|0.500` | **MATCH** |
| `on` | `memory_rec_sum` | `S vs U` | `155` | `984,005` / `1,029,303` | `+4.4%` | `+292` | `-12.5%` | `0.328` | `0.936\|0.989\|0.999` (`-14.6%`) | `0.738\|0.894\|0.974` | **MATCH** |
| `off` | `multiple` | `S vs U` | `200` | `138,644` / `144,451` | `+4.0%` | `+29` | `+3.8%` | `<0.0001` | `1.000\|1.000\|1.000` (`+4.2%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `parallel_multiple` | `S vs U` | `200` | `169,737` / `174,835` | `+2.9%` | `+25` | `+2.7%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.7%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `live_multiple` | `S vs U` | `1053` | `1,318,528` / `1,359,035` | `+3.0%` | `+38` | `+2.9%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.1%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `live_parallel` | `S vs U` | `2` | `1,219` / `1,241` | `+1.8%` | `+11` | `+1.6%` | `0.250` | `1.000\|1.000\|1.000` (`+2.2%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `live_parallel_multiple` | `S vs U` | `24` | `28,744` / `29,645` | `+3.0%` | `+38` | `+2.6%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.3%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `live_irrelevance` | `S vs U` | `372` | `467,121` / `483,915` | `+3.5%` | `+45` | `+3.2%` | `<0.0001` | `1.000\|1.000\|1.000` (`+3.4%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `live_relevance` | `S vs U` | `11` | `13,843` / `14,276` | `+3.0%` | `+39` | `+2.3%` | `0.0005` | `1.000\|1.000\|1.000` (`+2.4%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `multi_turn_base` | `S vs U` | `200` | `7,416,482` / `9,660,219` | `+23.2%` | `+11.2k` | `+21.9%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+27.0%`) | `<0.0001\|<0.0001\|<0.0001` | **MATCH** |
| `off` | `multi_turn_miss_func` | `S vs U` | `200` | `9,921,222` / `12,683,043` | `+21.8%` | `+13.8k` | `+19.2%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+25.9%`) | `<0.0001\|<0.0001\|0.125` | **MATCH** |
| `off` | `multi_turn_miss_param` | `S vs U` | `200` | `9,047,464` / `11,573,123` | `+21.8%` | `+12.6k` | `+20.2%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+25.9%`) | `<0.0001\|<0.0001\|0.036` | **MATCH** |
| `off` | `multi_turn_long_context` | `S vs U` | `200` | `19,154,884` / `21,180,286` | `+9.6%` | `+10.1k` | `+6.0%` | `<0.0001` | `<0.0001\|<0.0001\|<0.0001` (`+26.2%`) | `0.573\|0.996\|1.000` | **MATCH** |
| `off` | `memory_kv` | `S vs U` | `155` | `735,103` / `878,243` | `+16.3%` | `+923` | `+6.8%` | `0.003` | `0.021\|0.154\|0.538` (`+12.0%`) | `0.133\|0.401\|0.748` | **MATCH** |
| `off` | `memory_kv` | `X vs U` | `155` | `1,251,274` / `878,243` | `-42.5%` | `-2.4k` | `-58.6%` | `1.000` | `1.000\|1.000\|1.000` (`-48.7%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `memory_kv` | `SX vs U` | `155` | `944,667` / `878,243` | `-7.6%` | `-429` | `-17.0%` | `0.925` | `0.999\|1.000\|1.000` (`-11.3%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `memory_vector` | `S vs U` | `155` | `531,321` / `639,719` | `+16.9%` | `+699` | `+10.8%` | `<0.0001` | `0.001\|0.133\|0.822` (`+13.6%`) | `0.031\|0.301\|0.809` | **MATCH** |
| `off` | `memory_vector` | `X vs U` | `155` | `715,073` / `639,719` | `-11.8%` | `-486` | `-21.9%` | `0.981` | `1.000\|1.000\|1.000` (`-13.6%`) | `1.000\|1.000\|1.000` | **MATCH** |
| `off` | `memory_vector` | `SX vs U` | `155` | `513,401` / `639,719` | `+19.7%` | `+815` | `+13.5%` | `<0.0001` | `<0.0001\|0.009\|0.445` (`+16.7%`) | `0.006\|0.101\|0.528` | **MATCH** |
| `off` | `memory_rec_sum` | `S vs U` | `155` | `904,534` / `686,381` | `-31.8%` | `-1.4k` | `-69.3%` | `0.999` | `1.000\|1.000\|1.000` (`-42.4%`) | `1.000\|1.000\|1.000` | **MATCH** |

---

## 5. `Independence` (`S × X = SX`) & `S vs X` Special-Analysis Audit (`memory_kv` & `memory_vector`)

| Mode | Set | `n` | `SX save` | `Predicted save` | Token `p` (`gate`) | `SX acc` | `Predicted acc` | Acc `p` (`gate`) | `S vs X` McNemar `p` | `S vs X` `Save` (`p >0%`) | Verdict |
|---|---|---:|---:|---:|---|---:|---:|---|---:|---:|---|
| `on` | `memory_kv` | `155` | `+6.4%` | `+10.3%` | `0.629` (`retain`) | `78.1%` | `76.0%` | `0.702` (`retain`) | `0.229` | `+14.9%` (`0.006`) | **MATCH** |
| `on` | `memory_vector` | `155` | `+22.5%` | `+58.3%` | `0.057` (`retain`) | `84.5%` | `82.5%` | `0.663` (`retain`) | `0.163` | `+14.1%` (`0.097`) | **MATCH** |
| `off` | `memory_kv` | `155` | `-7.6%` | `-19.3%` | `0.192` (`retain`) | `52.3%` | `40.8%` | `0.053` (`retain`) | `0.0005` | `+41.3%` (`<0.0001`) | **MATCH** |
| `off` | `memory_vector` | `155` | `+19.7%` | `+7.2%` | `0.046` (`reject`) | `52.9%` | `58.1%` | `0.480` (`retain`) | `0.105` | `+25.7%` (`<0.0001`) | **MATCH** |

