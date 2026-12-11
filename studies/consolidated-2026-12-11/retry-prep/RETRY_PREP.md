# Retry-39 preparation note

Written: 2026-12-11 15:19:28 HKT Asia/Hong_Kong  
Agent: Tool Compression PA  
Scope: prepare + dry-check only. **No paid live API requests started.**  
`official_settlement`: false (unchanged). Do not claim READY.  
Nothing pushed, merged, or committed.

Jacky approved prepare at 3:11 PM HKT (11 Dec 2026): retry only the 39 skipped slots in a new output; leave the finished run untouched.  
Jacky added at 3:12 PM HKT: p-value comparisons must be on the same ground (same case ids, same thinking mode, same pairing rule).

## Paths

| Role | Path |
|------|------|
| Finished thinking-off out (**do not modify**) | `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2` |
| Prepared copy / staging out | `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39` |
| Live writer out (not created yet; created only on live start) | `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39-live` |
| Scripts (outside git checkouts) | `C:\Users\jackywong\Projects\tool-compression-runs\retry-skipped-39\` |
| Runner source (read-only for this prep) | `C:\Users\jackywong\Projects\tool-compression-53204afc` |
| Preferred dashboard style (unchanged) | `/workspace/tc-dashboard-fix/src/dashboard.html` |

## Method

Built-in `--resume` / `--continue-from` **cannot** fill these 39 holes:

- The finished run is `complete=true` → `resume_already_complete`.
- Skipped slots are mid-run holes; many slots after the first hole (`multi_turn_miss_func_178` SX, full-plan index 8963) already finished.
- `inspect_resume` requires finished+skipped to be a **prefix**; finished slots beyond the first unfinished hole raise `resume_finished_slots_not_a_prefix`.
- A plain continue-from copies skips and still will not resend them.

Therefore preparation used an **outside-checkout** path:

1. Hash finished run integrity (before).
2. Confirm no python fly writing the finished out.
3. `copytree` finished → `live-53204afc-it191-2-retry39` (new directory; prior untouched).
4. **In the new out only:** quarantine the 39 skipped sidecars under `retry39_prep/quarantined_sidecars/`, clear `failures.jsonl` (backup kept), confirm U `customer_final.json` equals `prereq_1` checkpoint (already equal; no restore needed).
5. Dry-check: exactly those 39 are eligible to send; 12,913 finished sidecars remain finished in the copy.
6. Hash finished run integrity (after) — matches before.
7. Selective live runner `run_retry39.py` builds the same 39 slots from the full plan and, on live start only, runs stock `execute()` into a **fresh** `...-retry39-live` out seeded with U customer memory from prior `prereq_1`. Same thinking-off, same `FULL_FLY_POLICY`, arms U and SX only for the missing slots.

Tracked source was not edited. Dirty files in `tool-compression` (`scoring.py`, `runs/`) were left untouched.

## Dry-check result

| Check | Result |
|-------|--------|
| Would send | **39** |
| Only the 39 skipped slots | **YES** (`only_39_would_be_sent=true`) |
| Finished sidecars kept in prepared copy | **12,913** |
| Prereq slots among the 39 | 8 (U customer `prereq_2`…`prereq_9`) |
| Scoring slots among the 39 | 31 (30 U `memory_rec_sum_*-customer-*` + 1 SX `multi_turn_miss_func_178`) |
| New `failures.jsonl` rows after staging | 0 |
| Full-plan indices | 8963, then 12234…12448 (39 indices) |
| Selective `--dry-plan` | 39 slots, `provider_contacted=false` |
| Live out exists | **no** (not started) |

Evidence files:

- `C:\Users\jackywong\Projects\tool-compression-runs\retry-skipped-39\prepare_report.json`
- `C:\Users\jackywong\Projects\tool-compression-runs\retry-skipped-39\dry_plan.json`
- `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39\retry39_prep\manifest.json`
- `C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39\retry39_prep\dry_check.json`

## Finished run unchanged (integrity)

Before/after SHA-256 (identical):

| File | SHA-256 |
|------|---------|
| `run.json` | `88c30fbeef34d3783c0910c865625beb1457e55d594bdbf232118bfac53e2233` |
| `spend.json` | `cb5cd02f2905e66aa7f5ca08caf660fdce4a96257eae4bb2afffa7da8ac7b4e6` |
| `failures.jsonl` | `ac8d42fbb99b80aafdec0ec15ad439f6e91e35c46f148f7531569bfbb544ca17` |

Sample sidecars also unchanged (including finished `prereq_0` / `prereq_1` and skipped `prereq_2` / `multi_turn_miss_func_178`).  
`prior_unchanged=true` in prepare report. Prior still has 39 failure lines.

## Same-ground comparison basis (required for later p-values)

Jacky’s rule: every p-value comparison must use the **same basis** on both arms. Do **not** treat a marginal total that mixes different finished sets as a paired comparison. Do **not** recompute or rewrite the dashboard in this prep.

### Locked rules for any later analysis that uses retried slots

1. **Same thinking mode** — thinking-off vs thinking-off only. Never mix thinking-on and thinking-off in one p-value.
2. **Same case ids on both arms** — a paired (or all_ids) comparison is valid only on the intersection of case ids finished on **both** arms under that thinking mode, unless a locked `all_ids` rule is applied **identically** to every arm in that contrast.
3. **Same pairing rule** — if today’s unofficial cut used “cases U finished” (125 for thinking-off `memory_rec_sum`), say so; after U gains the 30 customer cases, either (a) recompute editors on that same expanded id set, or (b) keep reporting the 125-id basis separately. Do not silently widen only one arm.
4. **Prerequisites are not scoring** — the 8 U customer prereq slots are chain state only. They must not enter accuracy or token-save scoring p-values.

### Specific risks

| Area | Current state | Valid later basis |
|------|---------------|-------------------|
| thinking-off `memory_rec_sum` U vs S/X/SX | U finished 125/155; S/X/SX 155/155. Current paired vs U is on the **125** U finished ids. | After U finishes the 30 customer scoring cases, compare editor vs U only on **shared finished case ids** (125, or 155 if all arms have all 155). Do not compare U@155 to editor metrics that were only averaged over a different id set without restating. |
| thinking-off `multi_turn_miss_func_178` SX vs U | SX unfinished for that one case; U/S/X finished. | SX vs U (or vs others) on this category must use cases **both** arms finished, or the locked `all_ids` rule applied the same way to both arms. |
| Customer prereqs | 8 unfinished U prereqs | Not scoring comparisons. |
| Retry conditions | Selective live uses thinking-off, `FULL_FLY_POLICY`, arms U and SX for missing slots only, same model/worktree family as the finished fly | **Not inherently incomparable** — same mode/policy/arms as the unfinished slots’ original design. Flag would be if an editor arm were rerun under different thinking, ceiling policy, or model than control; this prep does not do that. |

### Prepared retry vs comparability

- Retrying **control U** customer slots under thinking-off / full-fly policy matches the original control conditions → OK for later same-id pairing with editors that already finished those cases under the same mode.
- Retrying **SX** `multi_turn_miss_func_178` under the same thinking-off / full-fly policy matches the original SX conditions → OK once both arms have that case (or under locked all_ids).
- No editor arm is being rerun under different conditions than control in this prep.

## Live start readiness

**Prepared and dry-checked: YES. Paid live not started.**

Live is ready to start when Jacky asks, using a distinct live out (not the finished prior, not a second writer on the same out).

Exact command (does **not** run until invoked with both flags; this prep did not invoke it):

```text
C:\Users\jackywong\Projects\tool-compression\.venv\Scripts\python.exe C:\Users\jackywong\Projects\tool-compression-runs\retry-skipped-39\run_retry39.py --live --authorize-live --live-out C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39-live --prepared C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2-retry39 --prior C:\Users\jackywong\Projects\tool-compression-runs\live-53204afc-it191-2 --ceiling-usd 68.54 --bfcl-root C:\Users\jackywong\gorilla
```

Dry-plan only (already run successfully):

```text
C:\Users\jackywong\Projects\tool-compression\.venv\Scripts\python.exe C:\Users\jackywong\Projects\tool-compression-runs\retry-skipped-39\run_retry39.py --dry-plan
```

### Blockers / cautions before live

- None for starting the selective live path itself after Jacky asks.
- Must confirm no python fly is already writing `retry39-live` / prepared / prior (prep confirmed none).
- Never run two writers on the same out.
- Live seeds U customer memory from prior `prereq_1`; if that seed were unequal to `customer_final`, live refuses (currently equal).
- After live completes, consolidation into CSV/dashboard is a **separate** step; keep same-ground rules above; do not claim official/READY.

## Fly / git / settlement

- No python fly on the finished out during prep (spot checks via psutil/tasklist; only transient prep/list scripts).
- No push, merge, or commit.
- `official_settlement` remains false.
- Dashboards not changed.
