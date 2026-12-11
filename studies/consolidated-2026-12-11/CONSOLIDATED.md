# Tool-compression recent results — consolidated note

Written: 2026-12-11 15:39:48 HKT Asia/Hong_Kong  
Agent: Tool Compression PA  
`official_settlement`: **false** (unchanged). Do not claim READY / official.  
Scope: consolidate recent results, recheck unfinished scoring cases, organize traces/data into git locally. **Paid retry not started.**

Jacky request [t92u] 11 Dec 2026 3:37 PM HKT (IT-191): consolidate recent results and ensure no unfinished cases; organize traces/data to git; start local agy Carbon high to verify numbers, reengineer dashboard p-value test, recreate previous-style dashboard, audit numbers.

---

## 1. Integrity rechecks (this pass)

| Artifact | Expected SHA-256 | Recheck |
|----------|------------------|---------|
| `/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv` | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` | **MATCH** |
| `/workspace/tc-dashboard-fix/src/dashboard.html` (preferred previous style) | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` | **MATCH** |

Preferred dashboard is the previous-style file above. Do **not** treat `/workspace/tc-special-analysis/dashboard.html` (chapter/chart layout) as the preferred UI.

Earlier revision (reference): `/workspace/tc-dashboard-revision/dashboard.html`.

---

## 2. Unfinished inventory — independent recheck

### 2.1 CSV scoring unfinished (unique `(case_id, arm)` under thinking mode)

Source: `per_case_accuracy_tokens.csv` (6,254 rows). Independent recount this pass: **31** unfinished scoring slots (`finished_*=0`).

| Thinking | Category | Arm | Count | Notes |
|----------|----------|-----|------:|-------|
| off | `memory_rec_sum` | U | 30 | customer scoring cases `memory_rec_sum_0-customer-0` … `29-customer-29`; `bills_U=0` |
| off | `multi_turn_miss_func` | SX | 1 | `multi_turn_miss_func_178`; `bills_SX=8` |
| on | (all) | — | 0 | all four arms finished every scoring case |

`memory_rec_sum` thinking-off finished counts: U **125/155**, S/X/SX **155/155**.

Prerequisites are **not** scoring cases. Related unfinished U customer prereqs (chain only): `memory_rec_sum_prereq_2-customer-2` … `prereq_9-customer-9` (8). Chain broke at prereq_2 (`gaierror` / TotalDeadlineExceeded); prereq_0 and prereq_1 finished.

Exact lists:  
- `/workspace/tc-unfinished-completion/csv_unfinished_slots.json`  
- `/workspace/tc-unfinished-completion/missing_slots.txt`  
- `/workspace/tc-unfinished-completion/INVENTORY.md`

### 2.2 IT-191 finished-run recheck (machineId `307ba2e4-2fcc-4bbd-bd5a-b73ce7a19957`)

| Out | Path | Status | slots_sent / skipped / total |
|-----|------|--------|------------------------------|
| thinking-off | `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2` | complete | 12952 / **39** / 12952 |
| thinking-on | `C:\Users\jackywong\Projects\tool-compression\runs\thinking-on-20261130` | complete | 12952 / **0** / 12952 |

Finished thinking-off integrity (unchanged vs retry-prep):

| File | SHA-256 |
|------|---------|
| `run.json` | `88c30fbeef34d3783c0910c865625beb1457e55d594bdbf232118bfac53e2233` |
| `spend.json` | `cb5cd02f2905e66aa7f5ca08caf660fdce4a96257eae4bb2afffa7da8ac7b4e6` |
| `failures.jsonl` | `ac8d42fbb99b80aafdec0ec15ad439f6e91e35c46f148f7531569bfbb544ca17` |

- `failures.jsonl` lines: **39**  
- `live-53204afc-it191-2-retry39` staging: **exists**  
- `live-53204afc-it191-2-retry39-live`: **does not exist** (paid live not started)  
- No `python.exe` fly running on IT-191 at recheck  

39 skipped unique slots = 8 U prereqs + 30 U `memory_rec_sum` customer scoring + 1 SX `multi_turn_miss_func_178`.

### 2.3 Conclusion on unfinished cases

**Yes — scoring cases remain unfinished:** the same **31** CSV scoring slots (plus 8 non-scoring prereqs). Completing them requires Jacky to ask for the prepared paid selective retry. This consolidation did **not** start, resume, or continue-from any paid live request. Finished run not modified. Dirty IT-191 checkout `C:\Users\jackywong\Projects\tool-compression` left untouched.

---

## 3. Retry preparation (prepared only)

See `/workspace/tc-unfinished-completion/RETRY_PREP.md` and `prepare_report.json`.

- Jacky approved **prepare** only (3:11 PM HKT), not live start.  
- Dry-check: would send exactly **39** slots; `provider_contacted=false` on dry-plan.  
- Staging: `...\live-53204afc-it191-2-retry39`. Live out not created.  
- Built-in `--resume` / `--continue-from` cannot fill mid-run holes on a complete out.

### Same-ground rule (Jacky [t90u] / 3:12 PM HKT)

Every p-value comparison must use:

1. Same thinking mode on both arms  
2. Same case ids on both arms (intersection / locked `all_ids` applied identically)  
3. Same pairing rule  

Do not treat a marginal total that mixes different finished sets as paired. Prerequisites are not scoring. Current thinking-off `memory_rec_sum` vs control U is on the **125** U-finished case ids; do not silently widen only one arm after a future retry.

---

## 4. Carbon long-context review (proposal only; dashboard not yet changed)

Source: `/workspace/tc-long-context-carbon/REVIEW.md` + `tables/`.

Confirmed from raw per-case data for `multi_turn_long_context` S vs U:

| Mode | Point save | Tok/case | `@ p=0.05` (95% boot LB) | `p (>0%)` |
|------|-----------:|---------:|-------------------------:|----------:|
| thinking-on | +13.3% | +21.9k | +7.0% | 0.0003 |
| thinking-off | +9.4% | +10.0k | +5.7% | &lt;0.0001 |

Current 10%/15%/20% threshold cells look non-significant because large tool-return context inflates the control-token denominator (dilution), not because absolute savings are small.

**Candidate presentation (not applied until Carbon recreate):** keep previous dashboard style; default token-save columns `Save | Tok/case | @ p=0.05 | p (>0%)` with `Token view` toggle `Summary | Thresholds` restoring `10% | 15% | 20% | @ p=0.05`.

---

## 5. Preferred dashboard revision requirements (still in force where not conflicting)

From 10 Dec dashboard revision + preferred fix file:

- 14-set table; raw accuracy U, S, X, SX  
- Two-sided accuracy hypothesis vs control; token-save hypothesis vs control  
- Collapsible main columns; default collapse X and SX  
- Independence of S and X only on `memory_kv` and `memory_vector`  
- Gray + black diagonal NA on X and SX except those two sets  
- Remove S 15% token cut  
- Thinking on/off side-by-side; pairwise vs control  
- `official_settlement=false`  
- Minimal factual basis note only if required for statistical validity  

---

## 6. Git organization (local)

Worktree: `/workspace/worktrees/personal/tool-compression/consolidate-results-2026-12-11`  
Branch: `agy/consolidate-results-2026-12-11` (from `main` @ `d6be196`)  
Base clone: `/workspace/repos/personal/tool-compression`  
Packet path in worktree: `studies/consolidated-2026-12-11/`  

Also mirrored: `/workspace/tc-consolidated-2026-12-11/CONSOLIDATED.md` (this note).

**Not pushed** unless a later Jacky ask. No PR opened from this consolidation commit. No secrets/API keys included. Dirty IT-191 source left alone.

See companion `TRACES_INDEX.md` for path index of traces and outs (large IT-191 `model_outputs/` stay on the Windows machine; indexed by path, not copied).

---

## 7. What remains for Jacky

1. Ask to start the paid selective retry if the 31 unfinished scoring slots (and 8 prereqs) should be filled.  
2. After any retry, recompute comparisons only under the same-ground rule.  
3. Review the recreated previous-style dashboard and audit report added below (`official_settlement` remains `false`; not official / not settled).

---

## 8. Recreated previous-style dashboard & independent audit (Carbon-high pass)

`official_settlement`: **false** throughout (unofficial consolidation; not official settlement).

- Recreated dashboard (self-contained previous-style HTML; default `Summary` token-save columns `Save | Tok/case | @ p=0.05 | p (>0%)` with `Token view: Summary | Thresholds` toggle restoring `10% | 15% | 20% | @ p=0.05`; strict same-ground pairing enforced on every comparison):  
  `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html`
- Figure-by-figure raw-CSV & headless-DOM audit report (`0` numerical mismatches across `9,816` baseline DOM cells and `19,416` recreated DOM cells):  
  `studies/consolidated-2026-12-11/dashboards/recreated/AUDIT.md`
- Estimators, same-ground pairing rules, and long-context dilution justification:  
  `studies/consolidated-2026-12-11/dashboards/recreated/METHODS.md`
- Reproducible regeneration & verification scripts:  
  `studies/consolidated-2026-12-11/dashboards/recreated/scripts/`

---

## 9. Succeeded-run token recovery & reporting-branch cleanup (`2026-12-12`, `official_settlement = false`)

Per `studies/consolidated-2026-12-11/process-audit-2026-12-12/PROCESS_AUDIT.md`, failed/interrupted trials are evaluation procedure, not study results:

- **Canonical recovered per-case CSV (`0` unfinished slots, succeeded-run tokens only):**  
  `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` (SHA-256 `90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f`), plus refreshed `raw-data/*` derived tables (`585 / 585` checks passed) and `raw-data/per_case_step0_pre_payload_tokens.csv` (`0ab8961c…`).
- **Rebuilt previous-style dashboard (collision-free SHA-256 PRNG + `Pre-payload` threshold basis):**  
  `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` (SHA-256 `36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd`; `off | multi_turn_long_context | S vs U` recovered to `+9.6% | +10.1k | +6.0% | <0.0001`).
- **Recovery report & independent verification:**  
  `studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/RECOVERY_REPORT.md` and `recovery_verification.json`.
- **Archived pre-recovery / pre-retry / rejected-additive intermediaries:**  
  Removed from this reporting branch and preserved exclusively on reference-only local branch `agy/reference-mixed-token-intermediaries-2026-12-12` (`official_settlement = false`; not pushed).
