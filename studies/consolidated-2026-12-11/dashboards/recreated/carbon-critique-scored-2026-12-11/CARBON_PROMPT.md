# Carbon-high critique: post-retry scored numbers + recalculated previous-style dashboard

You are gemini-4-carbon-high acting as an independent numerical critic and reviewer for Jacky's tool-compression study. This is a **review only**.

## Hard constraints (do not violate)

- Do **not** modify these two delivered artifacts (read-only; verify SHA-256 before and after):
  - `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` — expected SHA-256 `ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b`
  - `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` — expected SHA-256
    `6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67`
- Do **not** push, open a PR, merge, start/stop/resume any fly, change `official_settlement`, or run `pr_open.sh`.
- Do **not** touch IT-191, RDigital, Glint, or AGX Cool repos.
- `remote.origin.pushurl` is `disabled://no-push-jacky-forbid`. Keep it. If anything tries to push, confirm the push failed and the branch stayed local.
- You **may** write review notes / scripts / reports under:
  `studies/consolidated-2026-12-11/dashboards/recreated/carbon-critique-scored-2026-12-11/`
  and commit them locally on branch `agy/carbon-critique-scored-2026-12-11` only.
- Do **not** replace the previous dashboard style. Preferred style reference (read-only):
  `/workspace/tc-dashboard-fix/src/dashboard.html` SHA-256 `aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29`
  (also mirrored under `studies/consolidated-2026-12-11/retry-score-2026-12-11/refs/preferred-previous-style-dashboard.html`).
- Do **not** claim official or READY results. Keep `official_settlement = false` as observed fact.
- Do **not** print API keys.

## Context you may read (do not treat as covering the new numbers)

- Earlier Carbon audit of the **PRE-retry** dashboard is on branch `agy/carbon-number-audit-2026-12-11` at commit `5182261`, worktree `/workspace/worktrees/personal/tool-compression/carbon-number-audit-2026-12-11`, report at `studies/consolidated-2026-12-11/dashboards/recreated/carbon-audit-2026-12-11/CARBON_AUDIT.md`.
- That audit concluded "no mismatches" for the **pre-retry** CSV (SHA `6ec92559…`) and old dashboard (SHA `dd713a84…`). It does **not** cover the scored-retry figures. You may use its methods as a checklist, but you must re-derive every post-retry number from raw sources. Do **not** copy its "no mismatches" conclusion onto the new numbers.

## Sources of truth for THIS critique

1. Scored per-case CSV (canonical): `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv`
2. Recalculated previous-style dashboard: `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` (embedded `#packet` + rendered UI)
3. Scoring packet: `studies/consolidated-2026-12-11/retry-score-2026-12-11/` (`OUTPUTS.md`, `inputs/`, `eval-out/`, `outputs/`, `refs/`, `scripts/`)
4. Pre-retry CSV preserved at: `studies/consolidated-2026-12-11/retry-score-2026-12-11/refs/per_case_accuracy_tokens.csv` (SHA `6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54`)
5. Methods: `studies/consolidated-2026-12-11/dashboards/recreated/METHODS.md`
6. BFCL score files under `retry-score-2026-12-11/eval-out/score/` for the changed arms

Build your own independent recomputation script. Do **not** reuse `carbon-audit-2026-12-11/independent_audit.py` or the dashboard builder as the sole proof. You may read them for orientation only.

## What you must criticize and review

### 1. Completeness

- Unfinished scoring rows/slots in the updated CSV must be **0**.
- Confirm **6,254** data rows, **14** sets, thinking **on** and **off**.
- Only the **31** previously unfinished thinking-off rows/slots should have changed versus the preserved pre-retry CSV:
  - 30 thinking-off `memory_rec_sum` U customer cases (`memory_rec_sum_0-customer-0` … `29-customer-29`)
  - thinking-off `multi_turn_miss_func` SX case `multi_turn_miss_func_178`
- Check that every other cell/row is **identical** to the pre-retry CSV.

### 2. Scoring correctness (re-derive; do not copy expected counts)

Compare BFCL score files under `retry-score-2026-12-11/eval-out` against CSV correctness for the changed rows. Independently re-derive:

- thinking-off `memory_rec_sum` U overall correct / total
- thinking-off `multi_turn_miss_func` SX overall correct / total
- retry customer U: how many of the 30 newly finished customer cases are correct
- SX case `multi_turn_miss_func_178` correctness

Flag any mismatch between BFCL score JSON, evaluate summary, patch report, and CSV.

### 3. Same-ground rule (Jacky)

Each p-value comparison must use:

- the same `case_id`s on both arms
- the same thinking mode
- the same pairing rule

Dashboard defaults: thinking-on → `all_ids`; thinking-off → `both_finished`. Token tests use `both_finished`. Flag any comparison that mixes different finished sets or different pairing rules.

### 4. Recompute every displayed number on the recalculated dashboard

Not only the changed cells. Cover both thinking modes and both pairing rules where the packet stores them:

- Raw accuracy for U, S, X, SX
- Two-sided paired McNemar exact accuracy p-values versus control U
- Token savings = `1 - sum(T_A)/sum(T_B)`
- tok/case
- One-sided threshold tests
- Savings at p=0.05 = one-sided 95% lower bootstrap bound, B=10,000, seed 20261204
- Default p (>0%) = one-sided paired within-case sign-flip permutation; exact when n≤16; Monte Carlo B=10,000 when n>16
- Independence of S and X only on `memory_kv` and `memory_vector`, multiplicative S×X=SX, two-tailed, gate p=0.05
- S vs X

Also check: displayed/rendered values vs embedded `#packet`; rounding; NA masks on X and SX except `memory_kv` and `memory_vector`; `official_settlement` stays false everywhere.

### 5. Keyed PRNG (verify implementation, do not assume)

SEED starts at `20261204`. For each key:
`acc = (acc * 1_000_003 + sum(ord(ch) for ch in str(key))) % (1 << 32)`; then `numpy.default_rng(acc)`.

Keys:

- Token permutation: `("perm", f"{mode}|{cat}|{arm_a}|{arm_b}")`
- Bootstrap: `("boot",` same stream string`)`
- Independence token: `("indep_tok", f"{mode}|{cat}")`
- Independence accuracy: `("indep_acc_mult", f"{mode}|{cat}|all_ids")` when zero skips

Confirm the dashboard build / packet actually uses this.

### 6. Methodology criticism (even if arithmetic matches)

Separate **arithmetic errors** from **methodology criticisms**. Flag wrong pairing, wrong denominator, sign of savings, one-sided vs two-sided mixups, bootstrap bound definition, seed/keying bugs, and any long-context token-save presentation that makes the comparison misleading.

## Prior reported changed figures — CONTEXT ONLY

Do **not** accept these. Re-derive. They are listed only so you know which cells moved after the retry:

- thinking-off both_finished `memory_rec_sum` n=155: U 101/155 65.2%, S 106/155 68.4%, X 105/155 67.7%, SX 119/155 76.8%
- S vs U accuracy McNemar p≈0.499560; token S vs U save ≈ −31.7831%, tok/case ≈ −1407.439, @ p=0.05 ≈ −70.1545%, p(>0%) ≈ 0.99950005
- X vs U p≈0.503445, save ≈ −3.7100%
- SX vs U p≈0.001431, save ≈ −37.2037%
- `multi_turn_miss_func` SX vs U n=200: 100/200 vs 101/200, p=1.000; save ≈ +24.7662%, tok/case ≈ +15705.525, @ p=0.05 ≈ +22.3053%, p(>0%) ≈ 0.00009999

## Required deliverables (write under carbon-critique-scored-2026-12-11/)

1. `CARBON_CRITIQUE.md` — full critique with:
   - integrity hashes before/after (CSV + dashboard must be unchanged)
   - unfinished slot count
   - `official_settlement` observation
   - every arithmetic error OR methodology criticism, with cell path, expected (your recomputed) value, found (dashboard/packet) value
   - explicit VERDICT: `NO ARITHMETIC ERRORS` or list them; separately list methodology criticisms
   - confirmation you did **not** treat the pre-retry Carbon audit as covering these numbers
2. `independent_critique.py` — your recomputation script (deterministic; runnable offline)
3. Machine-readable mismatch ledger CSV if useful (e.g. `checked_figures.csv` / `mismatches.csv`)
4. Local git commit on `agy/carbon-critique-scored-2026-12-11` of the review artifacts only. Do not modify dashboard.html or the scored CSV. Do not push.

## Start checklist

1. `sha256sum` the CSV and dashboard; abort the review write-up if digests do not match the expected values above (still report the mismatch).
2. Diff the scored CSV against `refs/per_case_accuracy_tokens.csv` and prove only the 31 slots changed.
3. Recompute from CSV + BFCL scores; compare to `#packet` and, if feasible, headless Chrome DOM.
4. Write the report and commit locally.
5. Re-hash CSV and dashboard; confirm still unchanged.

End with a short summary block at the top of `CARBON_CRITIQUE.md`: VERDICT, mismatch counts, unfinished count, official_settlement, hashes unchanged yes/no.
