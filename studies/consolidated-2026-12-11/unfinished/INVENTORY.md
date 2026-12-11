# Tool-compression unfinished completion inventory

Written: 2026-12-11 15:07:28 HKT Asia/Hong_Kong
Agent: Tool Compression PA
Scope: inventory + attempt to complete missing slots on IT-191 only.
official_settlement: false (unchanged; do not claim READY)

## Integrity checks (unchanged)

| File | SHA-256 |
|------|--------|
| `/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv` | `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54` |
| `/workspace/tc-dashboard-fix/src/dashboard.html` (preferred previous style) | `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29` |

Expected hashes from brief: CSV `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54`, dashboard `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29`.
Match: CSV=YES; dashboard=YES.

No push / merge / commit performed. Local dirty files in `tool-compression` (`scoring.py`, `runs/`) were left untouched.

## Run outs checked

| Mode | Out | Status | slots_sent / skipped / total | Evidence |
|------|-----|--------|------------------------------|----------|
| thinking-off | `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2` | complete / finished | 12952 / 39 / 12952 | `spend.json`, `run.json`, session-11 stdout |
| thinking-on | `C:\Users\jackywong\Projects\tool-compression\runs\thinking-on-20261130` | complete / finished | 12952 / 0 / 12952 | `spend.json` |

No python fly was running when checked (no `python.exe` processes).

## CSV scoring unfinished (unique case_id, arm)

Source: `/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv` (6254 rows). Count of unfinished finished_*=0 slots: **31**.

### 1) thinking-off / memory_rec_sum / arm U — 30 customer scoring cases

Finished in CSV: U 125/155; S,X,SX 155/155.
All 30 unfinished have `bills_U=0` and blank token/correct fields.

Case ids:
- `memory_rec_sum_0-customer-0`
- `memory_rec_sum_1-customer-1`
- `memory_rec_sum_2-customer-2`
- `memory_rec_sum_3-customer-3`
- `memory_rec_sum_4-customer-4`
- `memory_rec_sum_5-customer-5`
- `memory_rec_sum_6-customer-6`
- `memory_rec_sum_7-customer-7`
- `memory_rec_sum_8-customer-8`
- `memory_rec_sum_9-customer-9`
- `memory_rec_sum_10-customer-10`
- `memory_rec_sum_11-customer-11`
- `memory_rec_sum_12-customer-12`
- `memory_rec_sum_13-customer-13`
- `memory_rec_sum_14-customer-14`
- `memory_rec_sum_15-customer-15`
- `memory_rec_sum_16-customer-16`
- `memory_rec_sum_17-customer-17`
- `memory_rec_sum_18-customer-18`
- `memory_rec_sum_19-customer-19`
- `memory_rec_sum_20-customer-20`
- `memory_rec_sum_21-customer-21`
- `memory_rec_sum_22-customer-22`
- `memory_rec_sum_23-customer-23`
- `memory_rec_sum_24-customer-24`
- `memory_rec_sum_25-customer-25`
- `memory_rec_sum_26-customer-26`
- `memory_rec_sum_27-customer-27`
- `memory_rec_sum_28-customer-28`
- `memory_rec_sum_29-customer-29`

**Why unfinished (IT-191 evidence):** upstream prerequisite skip on `memory_rec_sum_prereq_2-customer-2` (arm U, thinking off).
- Direct skip: `failures.jsonl` kind=`skipped`, error=`gaierror` (attempts also recorded TotalDeadlineExceeded then gaierror path), `billed_steps_before_skip=5`, session 10.
- Then `dependency_skipped` for prereq_3..prereq_9 and all 30 `memory_rec_sum_*-customer-*` scoring slots for U, each `depends_on=memory_rec_sum_prereq_2-customer-2`.
- Sidecars under `model_outputs/deepseek-flash-thinking-off/U/` exist with `status=skipped` for those 38 U slots.
- Verified FINDINGS.md claim: same prereq-skip story.

Prereq slots also unfinished (not in CSV scoring table, but required for the chain):
- `memory_rec_sum_prereq_2-customer-2` (U, thinking-off)
- `memory_rec_sum_prereq_3-customer-3` (U, thinking-off)
- `memory_rec_sum_prereq_4-customer-4` (U, thinking-off)
- `memory_rec_sum_prereq_5-customer-5` (U, thinking-off)
- `memory_rec_sum_prereq_6-customer-6` (U, thinking-off)
- `memory_rec_sum_prereq_7-customer-7` (U, thinking-off)
- `memory_rec_sum_prereq_8-customer-8` (U, thinking-off)
- `memory_rec_sum_prereq_9-customer-9` (U, thinking-off)

Note: `memory_rec_sum_prereq_0-customer-0` and `memory_rec_sum_prereq_1-customer-1` for U finished; chain broke at prereq_2.

### 2) thinking-off / multi_turn_miss_func / arm SX — 1 case

- `multi_turn_miss_func_178` — CSV `finished_SX=0`, `bills_SX=8`, blank tokens/correct.
- IT-191: `failures.jsonl` kind=`skipped`, error=`TotalDeadlineExceeded`, turn 3 step 1, `billed_steps_before_skip=8`, session 3, policy `deadline-20s-retry-60s-skip`.
- Sidecar `model_outputs/deepseek-flash-thinking-off/SX/multi_turn_miss_func_178.json` status=`skipped`.
- U/S/X finished for this case.

### 3) thinking-on

CSV: all four arms finished every scoring case.
IT-191 thinking-on out: `slots_skipped=0`, complete. No unfinished scoring slots found in CSV; spend reports zero skips.

Sidecar census: U/S/X/SX each **3238 finished / 0 skipped** under `model_outputs/deepseek-flash-thinking-on/`. No `failures.jsonl` present.

## IT-191 thinking-off sidecar census (unique slots)

| Arm | finished | skipped |
|-----|----------|---------|
| U | 3200 | 38 |
| S | 3238 | 0 |
| X | 3238 | 0 |
| SX | 3237 | 1 |
| **Total** | **12913** | **39** |

39 skipped sidecars == 39 `failures.jsonl` records (2 `skipped` + 37 `dependency_skipped`). No additional unfinished sidecars beyond the failure ledger.

## Extracted lists beside this note

- `csv_unfinished_slots.json` — the 31 CSV unfinished scoring slots
- `thinking-off-session-11.stdout.log` — copy of final complete marker (`slots_skipped: 39`)

## Can completion be done for missing slots only?

**No — blocked by the existing runner contract. Completion was NOT started.**

Evidence from `tool-compression-53204afc` `src/tool_compression/clean_start/`:

1. `resume.py` docstring: a skipped slot in `failures.jsonl` "is not sent again"; finished+skipped form a prefix.
2. `_check_identity`: if `prior.complete` → `resume_already_complete` (this out is complete).
3. CLI help for `--resume` and `--continue-from`: "Finished and skipped slots are not sent again".
4. No CLI flag for subset / case-id / retry-skipped-only.
5. `--full` is thinking-off only; thinking-on already complete with 0 skips.

Allowed completion would require one of: changing code, deleting/rewriting `failures.jsonl` / skipped sidecars / complete flags, or rerunning a broader arm — all forbidden by the brief.

Therefore: **stopped before any writer**. No second writer, no overwrite of finished cases, no new out directory started.

## Actions attempted / refused

- Listed Projects, live out, failures, sidecars, spend/run: succeeded (with intermittent local-exec refusals; some CopyToBox/Shell calls refused and were retried or skipped).
- Confirmed no python fly running before considering a start.
- Dry `--resume` inspect without live: at least one attempt was refused by local-exec approval; code inspection already proves it would refuse `resume_already_complete` and would not resend skips.
- Did not print API keys. Did not push/merge/commit. Did not modify CSV, dashboards, or study source.

## Missing pieces if Jacky authorizes a special path later

Exact missing unique slots to fill (39):

1. thinking-off U prereq: `memory_rec_sum_prereq_2-customer-2` … `prereq_9-customer-9` (8)
2. thinking-off U scoring: `memory_rec_sum_0-customer-0` … `29-customer-29` (30)
3. thinking-off SX scoring: `multi_turn_miss_func_178` (1)

Any future completion path must preserve finished outputs, keep `official_settlement=false`, and avoid two writers on the same out.
