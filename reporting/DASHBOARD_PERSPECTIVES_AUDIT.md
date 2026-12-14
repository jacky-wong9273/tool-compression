# Reporting Dashboard Perspectives Revision & Independent Audit (`DASHBOARD_PERSPECTIVES_AUDIT.md`)

- **Audit Date:** `2026-12-13`
- **Branch:** `agy/neon-independence-page-2026-12-13` (perspectives layout originally established on `c0af35b74aa35b5f3fcabc489ccaec74318d4afa`; temporary `All cases` summary row from `0bfacec` removed in `f38082d` — see [`reporting/SUMMARY_ROW_REMOVAL_AUDIT.md`](SUMMARY_ROW_REMOVAL_AUDIT.md); set `n` labels and `n < 30` row graying added in `f7b5089` — see [`reporting/SET_N_LABELS_AUDIT.md`](SET_N_LABELS_AUDIT.md); single-page `Independence` view with `Token use` / `Accuracy` toggle restored on `agy/neon-independence-page-2026-12-13` — see [`reporting/INDEPENDENCE_PAGE_AUDIT.md`](INDEPENDENCE_PAGE_AUDIT.md))
- **Settlement Status:** `official_settlement: false` everywhere (study reporting package; **not** official settlement and **not** READY)
- **Prior Split Baseline Dashboard:** `reporting/dashboard.html` at commit `f36ec364` (`SHA-256: e68593ea3d2c17d8288f0bc9d53c2e9e368876b7b949f9eeea9ec55de6210ed2`)
- **Active Perspectives Dashboard (`Token save`, `Accuracy` & `Independence`, 14 Scoring-Set Rows Only, With `n` Labels & `n < 30` Graying):** [`reporting/dashboard.html`](dashboard.html) (mirrored byte-for-byte at [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html), `SHA-256: 485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38`)
- **Independent Audit Script:** [`reporting/audit_dashboard_perspectives.py`](audit_dashboard_perspectives.py)
- **Companion Reviews & Audits:** [`reporting/INPUT_SAVE_EXPLANATION_HYPOTHESES.md`](INPUT_SAVE_EXPLANATION_HYPOTHESES.md), [`reporting/SUMMARY_ROW_REMOVAL_AUDIT.md`](SUMMARY_ROW_REMOVAL_AUDIT.md), [`reporting/SET_N_LABELS_AUDIT.md`](SET_N_LABELS_AUDIT.md), [`reporting/INDEPENDENCE_PAGE_AUDIT.md`](INDEPENDENCE_PAGE_AUDIT.md)

---

## 1. What Changed in the Dashboard Layout

Starting from `reporting/dashboard.html` (`e68593ea…`) and preserving the previous dashboard visual style, `table.mx` layout, thinking tabs (`Thinking on`, `Thinking off`, `Side by side`), visible `X` and `SX` columns with diagonal `NA` masking outside `memory_kv` and `memory_vector`, section minimize and circle-plus (`⊕`) expand controls, and succeeded-run statistical packet (`SEED = 20261204`, `B = 10,000`):

1. **Navigation Streamlined (`Overview` & `Exploratory analysis` Removed; `Independence` Subsequently Restored Under `Results`):**
   - Removed the **`Overview`** view and navigation entry under **`Results`**, and removed the **`Exploratory analysis`** group (originally removing `Independence` on `c0af35b` while retaining all underlying `independence_*` packet datasets untouched in `#packet`).
   - On `agy/neon-independence-page-2026-12-13` (see [`reporting/INDEPENDENCE_PAGE_AUDIT.md`](INDEPENDENCE_PAGE_AUDIT.md)), **`Independence`** was restored as a single-page view under **`Results`** with a mutually exclusive **`Token use` / `Accuracy`** toggle formatted like `Token save` and `Accuracy`, leaving left-rail navigation with **`Results`** (`Token save`, `Accuracy`, `Independence`) and **`Reference`** (`Data & methods`). **`Overview`** and **`S vs X`** remain omitted from navigation and views.
2. **Information Tooltips Added to Every Major Section Heading:**
   - Added a small inline circle-`i` information icon (`button.info-btn`, wired to both native `title` / `aria-label` attributes and an anchored viewport-clamped hover/focus popover `#tip-pop`) on:
     - Every dashboard page heading (`Token save`, `Accuracy`, and `Data & methods`).
     - Every main table column-group heading on `Token save` (`Raw token use · U`, `Raw token use · S`, `Raw token use · X`, `Raw token use · SX`, `S vs U`, `X vs U`, `SX vs U` — `7` sections per mode, `14` in `Side by side`) and `Accuracy` (`Raw accuracy`, `Comparison vs control` — `2` sections per mode, `4` in `Side by side`).
   - Each tooltip concisely states what the section shows and, for every hypothesis-test section, explicitly specifies `H0`, `H1`, the tail (`one-tailed` or `two-tailed`), and the `0.05` decision level (`decision level p = 0.05`), with no wall of disclaimer text and with minimize / circle-plus expand behavior preserved.
3. **`Token save` Dashboard — Raw Token Use Preserved + Unified Per-Editor Hypothesis Sections (`S vs U`, `X vs U`, `SX vs U`):**
   - **Raw token use (`U`, `S`, `X`, `SX`):** Unchanged `4` columns per arm — `Input` (`prompt_tokens`) on the left, followed by visually grouped **`Output`** (`Reasoning`, `Out (excl. reas.)` = `output_tokens − reasoning_tokens`, and `Cons. out` = provider `output_tokens`). No `Total` column in raw token use.
   - **Removed displayed `Total tokens` test block:** Removed the separate `Total tokens` test blocks from the `Token save` table while keeping `token_vs_control` (`84` records), `token_threshold_tests` (`252` records), and `token_pre_payload_threshold_tests` (`252` records) intact in `#packet`. Zero pre-payload figures are mixed into any displayed test.
   - **Replaced separate component test blocks with one `8`-column hypothesis section per editor comparison (`S vs U`, `X vs U`, `SX vs U`), formatted like raw token use (`Input` on the left, visually grouped `Output` on the right):**
     - **`Input` (`5` columns on the left — `0%`, `10%`, `15%`, `20%`, `@ p=0.05`):**
       - Hypotheses: **`H0: no token save`**, **`H1: token save`**; **one-tailed**, decision level **`p = 0.05`**.
       - `0%`: existing one-sided paired within-case sign-flip test on exact `input_tokens` (`p_perm_one_sided_saving_gt_0`).
       - `10%`, `15%`, `20%`: existing one-sided paired case-bootstrap threshold tests on exact `input_tokens` (`p_one_sided_gt_threshold`, `threshold_basis = input_tokens`).
       - `@ p=0.05`: existing one-sided 95% lower case-bootstrap saving bound (`boot_lower_95_one_sided_pct`).
       - Preserved green `.sig` highlight on p-values `< 0.05` and distinct `.bnd` styling on `@ p=0.05`.
     - **`Output` (`3` visually grouped columns on the right — `Reasoning`, `Out (excl. reas.)`, `Cons. out`):**
       - Hypotheses: **`H0: token use is the same`**, **`H1: token use is not the same`**; **two-tailed**, decision level **`p = 0.05`** (green `.sig` highlight for `p < 0.05`).
       - One two-sided paired within-case sign-flip p-value per set for each of the three output components (no threshold columns, no `@ p=0.05` bound, and **never** reusing `p_two_sided_equal_threshold`).
       - Zero-control-sum components (`thinking-off` `Reasoning`, where `ΣU = 0`) remain masked as diagonal `NA`.
4. **`Accuracy` Dashboard — Explicit `H0` / `H1`, Tail, and `0.05` Decision Level:**
   - Kept `Raw accuracy` (`n`, `U`, `S`, `X`, `SX`) followed by `Comparison vs control` (`S vs U`, `X vs U`, `SX vs U`).
   - Placed **`H0: no difference in accuracy · H1: difference in accuracy · two-tailed, decision level p=0.05`** directly on the `Comparison vs control` heading as well as in its information tooltip.
   - Both `Token save` and `Accuracy` display only the `14` scoring-set rows (no `All cases` summary row; see [`SUMMARY_ROW_REMOVAL_AUDIT.md`](SUMMARY_ROW_REMOVAL_AUDIT.md)).

---

## 2. How the Two-Sided Paired Within-Case Sign-Flip Output Test Was Computed

For each `thinking_mode ∈ {on, off}`, scoring set (`14` catalog sets), editor comparison `A vs U` (`A ∈ {S, X, SX}`), and output component `C ∈ {reasoning, sole_output, consolidated_output}`:

1. **Same-Ground Pairing:** Select the exact ordered `both_finished` paired scoring `case_id` vector (`finished_A == 1` and `finished_U == 1`, identical to the matching `Input` test on that row; `n = n_total` across all `14` sets because `0` unfinished scoring slots exist), with paired non-negative integer component counts $(C_{A,i}, C_{U,i})_{i=1}^n$ from `per_case_token_components.csv`.
2. **Zero-Control `NA` Rule:** If $\sum_{i=1}^n C_{U,i} = 0$ (all `thinking-off` `Reasoning` rows, where $\sum C_U = \sum C_A = 0$), `component_defined = false` and `p_perm_two_sided = null` (rendered as diagonal `.na`).
3. **Existing Sign-Flip Machinery & Locked Seeds Extended to Two Sides:**
   - Under $H_0$ of within-case exchangeability (no difference in output component token use between $A$ and $U$), each case $i$ independently keeps $(C_{A,i}, C_{U,i})$ (`mask = 0`) or swaps to $(C_{U,i}, C_{A,i})$ (`mask = 1`) with probability $1/2$.
   - Notice that $\text{new\_A}(m) + \text{new\_U}(m) = \sum_{i=1}^n (C_{A,i} + C_{U,i}) = S_{\text{tot}}$ is invariant across every sign flip $m \in \{0,1\}^n$. Thus the symmetric two-sided absolute token-use difference statistic
     $$|D(m)| = \big|\text{new\_U}(m) - \text{new\_A}(m)\big| = \left|\sum_{i=1}^n (1 - 2 m_i)(C_{U,i} - C_{A,i})\right| \ge |D_{\text{obs}}| = \big|\textstyle\sum C_U - \sum C_A\big|$$
     is evaluated in exact integer arithmetic (and is simultaneously monotone-equivalent to $|\bar{C}_A^* - \bar{C}_U^*| \ge |\bar{C}_A - \bar{C}_U|$ and $|\log(\text{new\_A}/\text{new\_U})| \ge |\log(\sum C_A / \sum C_U)|$).
   - Uses the **exact same sign-flip arrays and length-prefixed SHA-256 PRNG seeds** (`SEED = 20261204`, `rng_for("perm_comp", seed_comp, f"{mode}|{scope}|{A}|U")`, including `seed_comp = "consolidated_output"` in `thinking-off` where `sole_output == consolidated_output` case-for-case; `766` unique seeds, `0` collisions) and valid-denominator mask $\mathcal{V} = \{m : \text{new\_U}(m) > 0\}$ ($B_{\text{valid}} = |\mathcal{V}| = 2^n$ or $10{,}000$ on `100%` of positive-control tests):
     - **Exact enumeration ($n \le 16$: `live_parallel` $n=2$, `live_relevance` $n=11$):**
       $$p_{\text{perm, 2-sided}} = \frac{\#\{m \in \mathcal{V} : |\text{new\_U}(m) - \text{new\_A}(m)| \ge |\sum C_U - \sum C_A|\}}{B_{\text{valid}}}.$$
     - **Monte Carlo ($n > 16$, $B_{\text{perm}} = 10{,}000$, Phipson–Smyth finite-sample correction):**
       $$p_{\text{perm, 2-sided}} = \frac{1 + \#\{b \in \mathcal{V} : |\text{new\_U}^{(b)} - \text{new\_A}^{(b)}| \ge |\sum C_U - \sum C_A|\}}{B_{\text{valid}} + 1}.$$
4. **Packet Storage:** Recorded on every component record in `#packet.datasets.component_token_vs_control` (`perm_two_sided_exceed_count`, `p_perm_two_sided`) and in dedicated `#packet.datasets.output_component_two_sided_vs_control` (`252` records).

---

## 3. Source & Dashboard SHA-256 Hash Verification

All canonical source CSVs were verified before and after building, scratch reproduction, and headless-DOM auditing (`0` bytes altered):

| Role | Path | SHA-256 | Status |
|---|---|---|---|
| **Split dashboard baseline** | `reporting/dashboard.html` *(at commit `f36ec364`)* | `e68593ea3d2c17d8288f0bc9d53c2e9e368876b7b949f9eeea9ec55de6210ed2` | Superseded by perspectives layout |
| **Temporary summary-row revision** | `reporting/dashboard.html` *(at commit `0bfacec`)* | `7425d66cf8c6bf13861a2da53396f459a632a66be4882e4f3d8007dc18f0d179` | Superseded (summary row removed) |
| **Canonical per-case accuracy & tokens CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv) | `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f` | **UNCHANGED** |
| **Step-0 pre-payload companion CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv) | `0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6` | **UNCHANGED** |
| **Canonical token component split CSV** (`6,254` rows) | [`studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv`](../studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv) | `ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db` | **UNCHANGED** |
| **Prior perspectives / summary-removed baseline** | `reporting/dashboard.html` *(at commits `c0af35b` & `f38082d`)* | `6b48f7bc66f571273b9d5d2fd41df3277979fade90da3772d0c55547912db991` | Superseded (set `n` labels & `n < 30` graying added) |
| **Prior pre-independence perspectives dashboard** | `reporting/dashboard.html` *(at commits `f7b5089` & `c3af391`)* | `ed53d4d163abadc8247256c03a517482a3e4ed5bda1a71197af14374bf89b2f7` | Superseded (Independence page restored; see [`INDEPENDENCE_PAGE_AUDIT.md`](INDEPENDENCE_PAGE_AUDIT.md)) |
| **Active reporting dashboard (`Token save`, `Accuracy` & `Independence`)** | [`reporting/dashboard.html`](dashboard.html) | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` | **AUDITED** |
| **Builder copy (byte-identical)** | [`studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html`](../studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html) | `485d00505f795e20a25b580408d1c3b6b6a54a39c442746d4efb25bc640c2c38` | **BYTE-IDENTICAL** |

---

## 4. Audit Counts & Mismatches

Audited independently via [`reporting/audit_dashboard_perspectives.py`](audit_dashboard_perspectives.py) against the canonical CSVs, raw `bills.jsonl` ledgers (`121,809` bills across `25,016` scored slots), existing `#packet` / `raw-data/` records, and headless Chrome (`playwright-core` + `/usr/bin/google-chrome`):

| Audited Surface | Unique Displayed Cells (`on` + `off`: Numeric / `NA`) | Rendered DOM Cells Swept Across All `12` Table States (Numeric / `NA`) | Source / Unrounded `#packet` Cross-Checks | Mismatches |
|---|---:|---:|---:|---:|
| **`Token save` — Raw token cells** (`14` sets × `U, S, X, SX` × `4` components; no `Total`) | **`448`** (`256` numeric + `192` X-masked `NA`) | **`896`** (`512` numeric + `384` `NA`; `128` DOM output-additivity checks) | `280` `raw_tokens` sums + `25,016` raw-bill slot bindings | **`0`** |
| **`Token save` — Input `5`-column one-tailed tests** (`0%, 10%, 15%, 20%, @ p=0.05`) | **`420`** (`144` p-values + `36` `@ p=0.05` bounds + `240` X-masked `NA`) | **`840`** (`288` p-values + `72` `@ p=0.05` bounds + `480` X-masked `NA`) | `420` existing `input` component records + `28` `s_vs_u_prompt_token_tests.csv` rows | **`0`** |
| **`Token save` — Output `3`-column two-tailed sign-flip p-values** (`Reasoning, Out excl. reas., Cons. out`) | **`252`** (`90` numeric p-values + `18` zero-control `NA` + `144` X-masked `NA`) | **`504`** (`180` numeric p-values + `36` zero-control `NA` + `288` X-masked `NA`) | `252` `output_component_two_sided_vs_control` records + `80` fresh-seed `B=100,000` MC checks (`max |z| = 2.31`) | **`0`** |
| **`Accuracy` — Raw accuracy** (`14` sets × `n, U, S, X, SX` across `all_ids` & `both_finished`) | **`140`** / rule (`92` numeric + `48` X-masked `NA`) | **`840`** (`168` `n` + `384` arm `%` + `288` X-masked `NA` across `9` states) | `224` `raw_accuracy` records | **`0`** |
| **`Accuracy` — Two-tailed exact McNemar p-values vs `U`** (`S vs U, X vs U, SX vs U`, `p = 0.05`) | **`84`** / rule (`36` numeric + `48` X-masked `NA`) | **`504`** (`216` numeric p-values + `288` X-masked `NA` across `9` states) | `168` `accuracy_vs_control` records + `accuracy_pairwise_tests.csv` | **`0`** |
| **Total Audited Across Views (`14` Scoring-Set Rows Only)** | **`1,344` unique cells** (`618` numeric + `726` `NA`) | **`3,584` rendered DOM cells** (`1,820` numeric + `1,764` `NA`) | **`2,884` unrounded `#packet` checks** (`19` datasets, `2,594` records) | **`0`** |

- **Total mismatches:** **`0`** (raw token cells: `0`; input five-column tests: `0`; output two-sided p-values: `0`; raw accuracy & accuracy p-values: `0`; unrounded `#packet` floats: `0`; header overlaps: `0`; browser console/page errors: `0`; summary-row DOM elements or summary-only text: `0`).

---

## 5. Recorded Two-Sided Output Sign-Flip P-Values (Unmasked Comparisons vs Control `U`)

Each cell below records **`displayed p`** (`unrounded p_perm_two_sided`, `exceed/draws`, `ΣEditor` vs `ΣU`) from `#packet.datasets.output_component_two_sided_vs_control` (matching independent recomputation with `0` mismatches; the remaining `144` records on `X vs U` and `SX vs U` outside `memory_kv` and `memory_vector` have `x_applicable: false` and render as diagonal `NA`):

| Mode | Set | `n` | Comparison | `Reasoning` (`p_perm_two_sided`) | `Out (excl. reas.)` (`p_perm_two_sided`) | `Cons. out` (`p_perm_two_sided`) |
|---|---|---:|---|---|---|---|
| `on` | `multiple` | `200` | `S vs U` | **`0.916`** (`0.916108`, `9161/10000`, `5,032` vs `4,976`) | **`0.152`** (`0.152385`, `1523/10000`, `16,000` vs `16,300`) | **`0.668`** (`0.667533`, `6675/10000`, `21,032` vs `21,276`) |
| `on` | `parallel_multiple` | `200` | `S vs U` | **`0.408`** (`0.407659`, `4076/10000`, `14,529` vs `13,191`) | **`0.203`** (`0.202680`, `2026/10000`, `40,410` vs `41,009`) | **`0.660`** (`0.659634`, `6596/10000`, `54,939` vs `54,200`) |
| `on` | `live_multiple` | `1053` | `S vs U` | **`0.890`** (`0.890211`, `8902/10000`, `68,494` vs `67,814`) | **`0.393`** (`0.392761`, `3927/10000`, `90,794` vs `91,598`) | **`0.978`** (`0.978402`, `9784/10000`, `159,288` vs `159,412`) |
| `on` | `live_parallel` | `2` | `S vs U` | **`0.500`** (`0.500000`, `2/4`, `56` vs `33`) | **`1.000`** (`1.000000`, `4/4`, `161` vs `161`) | **`0.500`** (`0.500000`, `2/4`, `217` vs `194`) |
| `on` | `live_parallel_multiple` | `24` | `S vs U` | **`0.496`** (`0.496150`, `4961/10000`, `1,325` vs `1,223`) | **`0.795`** (`0.795120`, `7951/10000`, `3,233` vs `3,205`) | **`0.425`** (`0.425057`, `4250/10000`, `4,558` vs `4,428`) |
| `on` | `live_irrelevance` | `372` | `S vs U` | **`0.236`** (`0.235576`, `2355/10000`, `52,097` vs `46,975`) | **`0.980`** (`0.980202`, `9802/10000`, `48,697` vs `48,733`) | **`0.273`** (`0.272973`, `2729/10000`, `100,794` vs `95,708`) |
| `on` | `live_relevance` | `11` | `S vs U` | **`0.492`** (`0.492188`, `1008/2048`, `1,916` vs `1,562`) | **`0.523`** (`0.523438`, `1072/2048`, `1,657` vs `1,893`) | **`0.859`** (`0.859375`, `1760/2048`, `3,573` vs `3,455`) |
| `on` | `multi_turn_base` | `200` | `S vs U` | **`0.211`** (`0.211479`, `2114/10000`, `155,737` vs `167,632`) | **`0.237`** (`0.237276`, `2372/10000`, `216,022` vs `209,390`) | **`0.665`** (`0.665333`, `6653/10000`, `371,759` vs `377,022`) |
| `on` | `multi_turn_miss_func` | `200` | `S vs U` | **`0.922`** (`0.921508`, `9215/10000`, `458,132` vs `453,464`) | **`0.430`** (`0.430357`, `4303/10000`, `327,449` vs `334,840`) | **`0.953`** (`0.952505`, `9525/10000`, `785,581` vs `788,304`) |
| `on` | `multi_turn_miss_param` | `200` | `S vs U` | **`0.479`** (`0.479052`, `4790/10000`, `253,447` vs `242,933`) | **`0.120`** (`0.119588`, `1195/10000`, `263,671` vs `274,500`) | **`0.984`** (`0.983602`, `9836/10000`, `517,118` vs `517,433`) |
| `on` | `multi_turn_long_context` | `200` | `S vs U` | **`0.950`** (`0.949505`, `9495/10000`, `306,352` vs `304,510`) | **`0.186`** (`0.185581`, `1855/10000`, `287,746` vs `274,052`) | **`0.644`** (`0.644136`, `6441/10000`, `594,098` vs `578,562`) |
| `on` | `memory_kv` | `155` | `S vs U` | **`0.818`** (`0.817518`, `8175/10000`, `25,056` vs `25,517`) | **`0.774`** (`0.773623`, `7736/10000`, `48,849` vs `49,813`) | **`0.768`** (`0.768223`, `7682/10000`, `73,905` vs `75,330`) |
| `on` | `memory_kv` | `155` | `X vs U` | **`0.499`** (`0.499150`, `4991/10000`, `27,595` vs `25,517`) | **`0.378`** (`0.378362`, `3783/10000`, `47,050` vs `49,813`) | **`0.900`** (`0.899610`, `8996/10000`, `74,645` vs `75,330`) |
| `on` | `memory_kv` | `155` | `SX vs U` | **`0.235`** (`0.235076`, `2350/10000`, `30,106` vs `25,517`) | **`0.900`** (`0.899710`, `8997/10000`, `50,178` vs `49,813`) | **`0.348`** (`0.348065`, `3480/10000`, `80,284` vs `75,330`) |
| `on` | `memory_vector` | `155` | `S vs U` | **`0.178`** (`0.178082`, `1780/10000`, `21,450` vs `26,915`) | **`0.517`** (`0.517148`, `5171/10000`, `36,064` vs `34,331`) | **`0.555`** (`0.555044`, `5550/10000`, `57,514` vs `61,246`) |
| `on` | `memory_vector` | `155` | `X vs U` | **`0.092`** (`0.092191`, `921/10000`, `20,251` vs `26,915`) | **`0.838`** (`0.837516`, `8375/10000`, `34,875` vs `34,331`) | **`0.303`** (`0.303170`, `3031/10000`, `55,126` vs `61,246`) |
| `on` | `memory_vector` | `155` | `SX vs U` | **`0.422`** (`0.421558`, `4215/10000`, `23,416` vs `26,915`) | **`0.931`** (`0.930907`, `9309/10000`, `34,492` vs `34,331`) | **`0.564`** (`0.563644`, `5636/10000`, `57,908` vs `61,246`) |
| `on` | `memory_rec_sum` | `155` | `S vs U` | **`0.354`** (`0.354265`, `3542/10000`, `22,482` vs `25,412`) | **`0.590`** (`0.590241`, `5902/10000`, `32,881` vs `34,637`) | **`0.430`** (`0.429757`, `4297/10000`, `55,363` vs `60,049`) |
| `off` | `multiple` | `200` | `S vs U` | `NA` (`ΣU=0`) | **`0.047`** (`0.046795`, `467/10000`, `16,685` vs `16,808`) | **`0.047`** (`0.046795`, `467/10000`, `16,685` vs `16,808`) |
| `off` | `parallel_multiple` | `200` | `S vs U` | `NA` (`ΣU=0`) | **`0.337`** (`0.336966`, `3369/10000`, `41,403` vs `41,342`) | **`0.337`** (`0.336966`, `3369/10000`, `41,403` vs `41,342`) |
| `off` | `live_multiple` | `1053` | `S vs U` | `NA` (`ΣU=0`) | **`0.874`** (`0.873713`, `8737/10000`, `94,519` vs `94,603`) | **`0.874`** (`0.873713`, `8737/10000`, `94,519` vs `94,603`) |
| `off` | `live_parallel` | `2` | `S vs U` | `NA` (`ΣU=0`) | **`1.000`** (`1.000000`, `4/4`, `168` vs `166`) | **`1.000`** (`1.000000`, `4/4`, `168` vs `166`) |
| `off` | `live_parallel_multiple` | `24` | `S vs U` | `NA` (`ΣU=0`) | **`0.814`** (`0.813819`, `8138/10000`, `3,206` vs `3,169`) | **`0.814`** (`0.813819`, `8138/10000`, `3,206` vs `3,169`) |
| `off` | `live_irrelevance` | `372` | `S vs U` | `NA` (`ΣU=0`) | **`0.224`** (`0.223978`, `2239/10000`, `43,663` vs `44,745`) | **`0.224`** (`0.223978`, `2239/10000`, `43,663` vs `44,745`) |
| `off` | `live_relevance` | `11` | `S vs U` | `NA` (`ΣU=0`) | **`0.328`** (`0.328125`, `672/2048`, `1,357` vs `1,430`) | **`0.328`** (`0.328125`, `672/2048`, `1,357` vs `1,430`) |
| `off` | `multi_turn_base` | `200` | `S vs U` | `NA` (`ΣU=0`) | **`0.105`** (`0.104790`, `1047/10000`, `188,227` vs `184,395`) | **`0.105`** (`0.104790`, `1047/10000`, `188,227` vs `184,395`) |
| `off` | `multi_turn_miss_func` | `200` | `S vs U` | `NA` (`ΣU=0`) | **`0.309`** (`0.309069`, `3090/10000`, `275,933` vs `271,447`) | **`0.309`** (`0.309069`, `3090/10000`, `275,933` vs `271,447`) |
| `off` | `multi_turn_miss_param` | `200` | `S vs U` | `NA` (`ΣU=0`) | **`0.993`** (`0.993401`, `9934/10000`, `224,414` vs `224,444`) | **`0.993`** (`0.993401`, `9934/10000`, `224,414` vs `224,444`) |
| `off` | `multi_turn_long_context` | `200` | `S vs U` | `NA` (`ΣU=0`) | **`0.620`** (`0.620338`, `6203/10000`, `274,878` vs `281,542`) | **`0.620`** (`0.620338`, `6203/10000`, `274,878` vs `281,542`) |
| `off` | `memory_kv` | `155` | `S vs U` | `NA` (`ΣU=0`) | **`0.431`** (`0.430557`, `4305/10000`, `23,460` vs `24,764`) | **`0.431`** (`0.430557`, `4305/10000`, `23,460` vs `24,764`) |
| `off` | `memory_kv` | `155` | `X vs U` | `NA` (`ΣU=0`) | **`<0.0001`** (`0.000100`, `0/10000`, `32,727` vs `24,764`) | **`<0.0001`** (`0.000100`, `0/10000`, `32,727` vs `24,764`) |
| `off` | `memory_kv` | `155` | `SX vs U` | `NA` (`ΣU=0`) | **`0.0004`** (`0.000400`, `3/10000`, `30,747` vs `24,764`) | **`0.0004`** (`0.000400`, `3/10000`, `30,747` vs `24,764`) |
| `off` | `memory_vector` | `155` | `S vs U` | `NA` (`ΣU=0`) | **`0.627`** (`0.627237`, `6272/10000`, `21,354` vs `21,878`) | **`0.627`** (`0.627237`, `6272/10000`, `21,354` vs `21,878`) |
| `off` | `memory_vector` | `155` | `X vs U` | `NA` (`ΣU=0`) | **`0.079`** (`0.078592`, `785/10000`, `23,993` vs `21,878`) | **`0.079`** (`0.078592`, `785/10000`, `23,993` vs `21,878`) |
| `off` | `memory_vector` | `155` | `SX vs U` | `NA` (`ΣU=0`) | **`0.272`** (`0.272273`, `2722/10000`, `20,755` vs `21,878`) | **`0.272`** (`0.272273`, `2722/10000`, `20,755` vs `21,878`) |
| `off` | `memory_rec_sum` | `155` | `S vs U` | `NA` (`ΣU=0`) | **`0.491`** (`0.490551`, `4905/10000`, `15,483` vs `14,067`) | **`0.491`** (`0.490551`, `4905/10000`, `15,483` vs `14,067`) |

---

## 6. Structural, Tooltip, Masking & Governance Confirmations

1. **Navigation, `Independence` restoration, and absence of `Overview`, `S vs X`, and `All cases` summary rows:** Confirmed in headless Chrome. Left-rail navigation contains `RESULTS` (`Token save`, `Accuracy`, `Independence` — restored with its single-page mutually exclusive `Token use` / `Accuracy` toggle on `agy/neon-independence-page-2026-12-13`, see [`INDEPENDENCE_PAGE_AUDIT.md`](INDEPENDENCE_PAGE_AUDIT.md)) and `REFERENCE` (`Data & methods`); zero `[data-view="overview"]`, `[data-view="svx"]`, `Exploratory analysis`, `tr.sum-row`, or `[data-row="summary"]` DOM nodes exist; all three result views render strictly the `14` scoring-set rows (`Token save` and `Accuracy` figures 100% identical to `c3af391`); all `28` `independence_*` packet records remain byte-identical in `#packet`.
2. **Every major section heading has an information tooltip:** Confirmed across `65` rendered major headings (`3` page headings across views/states + `62` table column-group headings across `12` interactive states) and `12` live hover-popover checks (`#tip-pop` visible within viewport, matching `title`). Every hypothesis-test heading tooltip specifies `H0`, `H1`, the tail, and the `0.05` decision level. Minimize (`button.sec-min`) and circle-plus (`button.sec-exp`) expand controls pass across all `9` unique section IDs (`<= 34px` collapsed width, state preserved across filter changes, exact cell restoration on expand across all `14` set rows).
3. **`X` and `SX` `NA` masking & zero-control `NA` masking:** Confirmed. Outside `memory_kv` and `memory_vector`, all `X` and `SX` raw-token, input-test, output-test, raw-accuracy, and accuracy-comparison cells (`12` of `14` sets) render as gray diagonal `.na` with zero numeric fill. All `18` unmasked `thinking-off` `Reasoning` output-test cells (`ΣU = 0`) likewise render as diagonal `.na`.
4. **Canonical CSV hashes & `official_settlement == false`:** Confirmed before and after all steps (`90cb5c30…`, `0ab8961c…`, `ba5d3fc2…`), with `official_settlement: false` across all `6,254` CSV rows, top-level `#packet`, and all `2,594` embedded dataset records (`19` datasets).
5. **`main` unchanged & nothing pushed:** Confirmed. `main` remains untouched at commit `d6be1969a114c460a09f2d8a9d8f9cc6a868b046`; all edits are strictly on the task branch in this worktree; `remote.origin.pushurl` remains `disabled://no-push-jacky-forbid`.
