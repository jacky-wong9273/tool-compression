#!/usr/bin/env python3
"""Build tidy per-case accuracy and succeeded-run token table for both thinking modes.

Unofficial. official_settlement = false. Read-only on the source packets.
Accuracy: per-arm per-category *_score.json (header + incorrect-id rows).
Finished: result line present in result/**/BFCL_v4_<category>_result.json.
Tokens (Blocker B1 fix): succeeded-run session ONLY — binds each finished
  (thinking_mode, case_id, arm) scoring slot strictly to the single
  (source_rank, session) in bills.jsonl whose step-by-step (prompt_tokens,
  output_tokens) sequence matches the scored BFCL_v4_<category>_result.json
  (input_token_count, output_token_count) sequence 100% identically.
  Failed / interrupted earlier sessions are evaluation procedure, not results,
  and are never summed into scored token columns.
  Exact tokens = prompt_tokens + output_tokens (reasoning is inside output,
  not added again; no USD conversion; no cache-hit adjustment).
  Prerequisites (*_prereq_*) are strictly excluded.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Mapping

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent
CONSOLIDATED_DIR = REPO_ROOT / "studies" / "consolidated-2026-12-11"
DEFAULT_OUT_CSV = CONSOLIDATED_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
DEFAULT_RETRY_DIR = CONSOLIDATED_DIR / "retry-score-2026-12-11"

PLAN = Path("/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json")
PACKETS = {
    "on": Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on"),
    "off": Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off"),
}
ARMS = ("U", "S", "X", "SX")
SCORING_CATS = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel",
    "live_parallel_multiple", "live_irrelevance", "live_relevance",
    "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
    "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def flatten_tokens(val: object) -> list[int]:
    if isinstance(val, int):
        return [val]
    if isinstance(val, list):
        out: list[int] = []
        for item in val:
            out.extend(flatten_tokens(item))
        return out
    raise ValueError(f"Unexpected BFCL token structure: {val!r}")


def catalog(plan_path: Path = PLAN, scoring_cats: list[str] | None = None) -> dict[str, list[str]]:
    cats = SCORING_CATS if scoring_cats is None else scoring_cats
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    out = {}
    for cat in plan["categories"]:
        if cat["category"] in cats:
            out[cat["category"]] = [
                i for i in cat["case_ids"]
                if "_prereq_" not in i and "prereq" not in i.lower()
            ]
    missing_cats = [c for c in cats if c not in out]
    if missing_cats:
        raise SystemExit(f"Missing scoring categories in {plan_path}: {missing_cats}")
    return out


def x_fire_flags(
    attempt_sources: list[tuple[int, Path]],
    scoring: set[str],
    succeeded_session: dict[tuple[str, str], tuple[int, int]],
) -> dict[str, dict]:
    """Per scoring case: did the X editor change the tools sent?

    Restricts sent requests in attempts.jsonl strictly to the succeeded
    (source_rank, session) for each finished (case_id, arm) slot.
    """
    sha: dict[tuple[str, int], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for src_rank, att_path in attempt_sources:
        for r in load_jsonl(att_path):
            if r.get("event") != "sent":
                continue
            cid = r["case_id"]
            if cid not in scoring:
                continue
            arm = r["arm"]
            if succeeded_session.get((cid, arm)) != (src_rank, int(r["session"])):
                continue
            sha[(cid, int(r["turn"]))][arm].add(r["tools_sha256"])

    per_case: dict[str, dict] = defaultdict(lambda: {
        "x_vs_u_turns_compared": 0, "x_vs_u_turns_changed": 0,
        "sx_vs_s_turns_compared": 0, "sx_vs_s_turns_changed": 0,
        "s_vs_u_turns_compared": 0, "s_vs_u_turns_changed": 0,
    })
    for (cid, _turn), d in sha.items():
        rec = per_case[cid]
        for a, b, key in (("X", "U", "x_vs_u"), ("SX", "S", "sx_vs_s"), ("S", "U", "s_vs_u")):
            if a in d and b in d:
                rec[f"{key}_turns_compared"] += 1
                if d[a] != d[b]:
                    rec[f"{key}_turns_changed"] += 1
    for cid, rec in per_case.items():
        rec["x_fired"] = (rec["x_vs_u_turns_changed"] > 0) if rec["x_vs_u_turns_compared"] else None
        rec["sx_x_fired"] = (rec["sx_vs_s_turns_changed"] > 0) if rec["sx_vs_s_turns_compared"] else None
        rec["s_changed"] = (rec["s_vs_u_turns_changed"] > 0) if rec["s_vs_u_turns_compared"] else None
    return per_case


def _load_category_results_dir(result_root: Path, model: str, allowed_cats: set[str]) -> dict[str, dict[str, dict]]:
    by_cat: dict[str, dict[str, dict]] = {}
    for f in sorted(glob.glob(str(result_root / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
        pf = Path(f)
        cat = pf.name[len("BFCL_v4_"):-len("_result.json")]
        if cat not in allowed_cats:
            continue
        if cat in by_cat:
            raise SystemExit(f"Duplicate category result file for {model} {cat}: {pf}")
        cmap: dict[str, dict] = {}
        for r in load_jsonl(pf):
            cid = r["id"]
            if cid in cmap:
                raise SystemExit(f"Duplicate case id {cid!r} inside {pf}")
            cmap[cid] = r
        by_cat[cat] = cmap
    return by_cat


def _load_category_scores_dir(score_root: Path, model: str, allowed_cats: set[str]) -> dict[str, tuple[dict, set[str]]]:
    by_cat: dict[str, tuple[dict, set[str]]] = {}
    for f in sorted(glob.glob(str(score_root / model / "**" / "BFCL_v4_*_score.json"), recursive=True)):
        pf = Path(f)
        cat = pf.name[len("BFCL_v4_"):-len("_score.json")]
        if cat not in allowed_cats:
            continue
        if cat in by_cat:
            raise SystemExit(f"Duplicate category score file for {model} {cat}: {pf}")
        srows = load_jsonl(pf)
        if not srows:
            raise SystemExit(f"Empty score file: {pf}")
        bad_ids: set[str] = set()
        for r in srows[1:]:
            if r.get("valid") is not False:
                raise SystemExit(f"Expected valid=False on non-header score row in {pf}: {r}")
            cid = r["id"]
            if cid in bad_ids:
                raise SystemExit(f"Duplicate incorrect case id {cid!r} inside {pf}")
            bad_ids.add(cid)
        by_cat[cat] = (srows[0], bad_ids)
    return by_cat


def build_with_step0(
    mode: str,
    retry_dir: Path | None = None,
    eval_out_dir: Path | None = None,
    packets: Mapping[str, Path] | None = None,
    plan_path: Path = PLAN,
    scoring_cats: list[str] | None = None,
    allow_unfinished: bool | None = None,
) -> tuple[list[dict], list[dict]]:
    pkt_map = PACKETS if packets is None else packets
    cats = SCORING_CATS if scoring_cats is None else scoring_cats
    allowed_cats = set(cats)
    root = pkt_map[mode]
    cat_ids = catalog(plan_path=plan_path, scoring_cats=cats)
    scoring = {i for ids in cat_ids.values() for i in ids}
    if any("_prereq_" in cid or "prereq" in cid.lower() for cid in scoring):
        raise SystemExit("Prerequisite case_id leaked into scoring catalog")

    use_retry = mode == "off" and retry_dir is not None
    resolved_eval_out: Path | None = None
    retry_bills_path: Path | None = None
    retry_attempts_path: Path | None = None
    if use_retry:
        assert retry_dir is not None
        resolved_eval_out = eval_out_dir if eval_out_dir is not None else (retry_dir / "eval-out")
        retry_bills_path = retry_dir / "inputs" / "retry39-live" / "bills.jsonl"
        retry_attempts_path = retry_dir / "inputs" / "retry39-live" / "attempts.jsonl"
        eval_summary_path = resolved_eval_out / "evaluate_summary.json"
        for req_dir in (resolved_eval_out, resolved_eval_out / "result", resolved_eval_out / "score"):
            if not req_dir.is_dir():
                raise SystemExit(
                    f"Retry overlay enabled for thinking-off, but required directory is missing: {req_dir} "
                    f"(pass --no-retry39 only if intentionally building pre-retry unfinished table)"
                )
        for req_file in (retry_bills_path, retry_attempts_path, eval_summary_path):
            if not req_file.is_file():
                raise SystemExit(
                    f"Retry overlay enabled for thinking-off, but required file is missing: {req_file}"
                )
        eval_summary = json.loads(eval_summary_path.read_text(encoding="utf-8"))
        if eval_summary.get("official_settlement") is not False:
            raise SystemExit(f"evaluate_summary.json official_settlement is not False in {eval_summary_path}")
        if eval_summary.get("ok") is not True:
            raise SystemExit(f"evaluate_summary.json ok is not True in {eval_summary_path}")

    if allow_unfinished is None:
        # Pre-retry thinking-off without retry39 overlay has 31 known unfinished slots;
        # full post-retry builds must have 0 unfinished slots.
        require_all_finished = not (mode == "off" and not use_retry)
    else:
        require_all_finished = not allow_unfinished

    result_objs: dict[tuple[str, str], dict] = {}
    finished: dict[str, set[str]] = {}
    incorrect: dict[str, set[str]] = {}
    headers: dict[tuple[str, str], dict] = {}

    for arm in ARMS:
        model = f"deepseek-flash-thinking-{mode}-{arm}"
        per_cat_res = _load_category_results_dir(root / "result", model, allowed_cats)
        per_cat_sc = _load_category_scores_dir(root / "score", model, allowed_cats)
        if use_retry and resolved_eval_out is not None:
            retry_cat_res = _load_category_results_dir(resolved_eval_out / "result", model, allowed_cats)
            retry_cat_sc = _load_category_scores_dir(resolved_eval_out / "score", model, allowed_cats)
            if set(retry_cat_res.keys()) != set(retry_cat_sc.keys()):
                raise SystemExit(
                    f"Mismatched retry result vs score categories for {model}: "
                    f"result={sorted(retry_cat_res)} score={sorted(retry_cat_sc)}"
                )
            for cat, cmap in retry_cat_res.items():
                per_cat_res[cat] = cmap
                per_cat_sc[cat] = retry_cat_sc[cat]

        fin: set[str] = set()
        inc_union: set[str] = set()
        for cat in cats:
            if cat not in per_cat_res or cat not in per_cat_sc:
                raise SystemExit(f"Missing result or score category {cat!r} for {model}")
            expected_cat_ids = set(cat_ids[cat])
            for cid, robj in per_cat_res[cat].items():
                if cid in expected_cat_ids:
                    fin.add(cid)
                    result_objs[(cid, arm)] = robj
            hdr, bad_ids = per_cat_sc[cat]
            headers[(cat, arm)] = hdr
            inc_union |= (bad_ids & expected_cat_ids)
        finished[arm] = fin
        incorrect[arm] = inc_union

    # Group scoring bills by (case_id, arm) -> (source_rank, session) -> ordered bill rows
    bill_sources: list[tuple[int, Path]] = [(0, root / "bills.jsonl")]
    attempt_sources: list[tuple[int, Path]] = [(0, root / "attempts.jsonl")]
    if use_retry and retry_bills_path is not None and retry_attempts_path is not None:
        bill_sources.append((1, retry_bills_path))
        attempt_sources.append((1, retry_attempts_path))

    bills_by_session: dict[tuple[str, str], dict[tuple[int, int], list[dict]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for src_rank, b_path in bill_sources:
        for b in load_jsonl(b_path):
            if b.get("thinking") != mode:
                raise SystemExit(f"Thinking mode mismatch in {b_path}: {b.get('thinking')} != {mode}")
            if not b.get("billed", False) or b.get("usage_inconsistent"):
                raise SystemExit(f"Invalid bill entry in {b_path}: {b}")
            if "prompt_cache_hit_tokens" in b and "prompt_cache_miss_tokens" in b:
                if int(b["prompt_cache_hit_tokens"]) + int(b["prompt_cache_miss_tokens"]) != int(b["prompt_tokens"]):
                    raise SystemExit(f"Cache hit+miss != prompt_tokens in {b_path}: {b}")
            if b.get("reasoning_tokens") is not None:
                if not (0 <= int(b["reasoning_tokens"]) <= int(b["output_tokens"])):
                    raise SystemExit(f"Invalid reasoning_tokens bounds in {b_path}: {b}")
            cid = b["case_id"]
            if cid in scoring:
                bills_by_session[(cid, b["arm"])][(src_rank, int(b["session"]))].append(b)

    # Bind each finished scoring slot strictly to the single session matching BFCL_v4_*_result.json
    tok: dict[tuple[str, str], dict[str, int]] = {}
    succeeded_session: dict[tuple[str, str], tuple[int, int]] = {}
    for arm in ARMS:
        for cid in finished[arm]:
            r_obj = result_objs[(cid, arm)]
            in_seq = flatten_tokens(r_obj["input_token_count"])
            out_seq = flatten_tokens(r_obj["output_token_count"])
            if len(in_seq) != len(out_seq) or len(in_seq) == 0:
                raise SystemExit(f"Invalid BFCL token sequence lengths for {mode} {cid} {arm}")
            smap = bills_by_session.get((cid, arm))
            if not smap:
                raise SystemExit(f"No bills found for finished slot {mode} {cid} {arm}")
            matched_keys = []
            for sk, blist in sorted(smap.items()):
                b_in = [int(x["prompt_tokens"]) for x in blist]
                b_out = [int(x["output_tokens"]) for x in blist]
                if b_in == in_seq and b_out == out_seq:
                    matched_keys.append(sk)
            if len(matched_keys) != 1:
                raise SystemExit(
                    f"Expected unique succeeded session matching BFCL result sequence for {mode} {cid} {arm}, "
                    f"found {matched_keys} across sessions {sorted(smap.keys())}"
                )
            best_sk = matched_keys[0]
            if best_sk != max(smap.keys()):
                raise SystemExit(
                    f"Matched session {best_sk} is not latest session {max(smap.keys())} for {mode} {cid} {arm}"
                )
            succ_bills = smap[best_sk]
            steps = [(int(x["turn"]), int(x["step"])) for x in succ_bills]
            if len(set(steps)) != len(steps) or steps[0] != (0, 0):
                raise SystemExit(f"Non-unique or non-(0,0)-starting steps in {mode} {cid} {arm}: {steps}")
            succeeded_session[(cid, arm)] = best_sk
            tok[(cid, arm)] = {
                "prompt_tokens": sum(in_seq),
                "output_tokens": sum(out_seq),
                "bills": len(in_seq),
                "t0s0_prompt_tokens": int(succ_bills[0]["prompt_tokens"]),
            }

    fire = x_fire_flags(attempt_sources, scoring, succeeded_session)
    rows: list[dict] = []
    step0_rows: list[dict] = []
    unfinished_count = 0
    for cat in cats:
        for cid in cat_ids[cat]:
            if "_prereq_" in cid or "prereq" in cid.lower():
                raise SystemExit(f"Prerequisite leaked into scoring catalog: {cid}")
            row: dict[str, object] = {"thinking_mode": mode, "category": cat, "case_id": cid}
            s0_row: dict[str, object] = {"thinking_mode": mode, "category": cat, "case_id": cid}
            for arm in ARMS:
                fin = cid in finished[arm]
                row[f"finished_{arm}"] = int(fin)
                if fin:
                    row[f"correct_{arm}"] = int(cid not in incorrect[arm])
                    row[f"correct_allids_{arm}"] = row[f"correct_{arm}"]
                    t = tok[(cid, arm)]
                    row[f"prompt_tokens_{arm}"] = t["prompt_tokens"]
                    row[f"output_tokens_{arm}"] = t["output_tokens"]
                    row[f"total_tokens_{arm}"] = t["prompt_tokens"] + t["output_tokens"]
                    row[f"bills_{arm}"] = t["bills"]
                    p0 = t["t0s0_prompt_tokens"]
                    bl = t["bills"]
                    s0_row[f"t0s0_prompt_tokens_{arm}"] = p0
                    s0_row[f"bills_{arm}"] = bl
                    s0_row[f"pre_payload_tokens_{arm}"] = bl * p0
                else:
                    unfinished_count += 1
                    row[f"correct_{arm}"] = ""
                    row[f"correct_allids_{arm}"] = 0
                    row[f"prompt_tokens_{arm}"] = ""
                    row[f"output_tokens_{arm}"] = ""
                    row[f"total_tokens_{arm}"] = ""
                    row[f"bills_{arm}"] = 0
                    s0_row[f"t0s0_prompt_tokens_{arm}"] = ""
                    s0_row[f"bills_{arm}"] = 0
                    s0_row[f"pre_payload_tokens_{arm}"] = ""
            fr = fire.get(cid, {})
            xv, sxv = fr.get("x_fired"), fr.get("sx_x_fired")
            comb = xv if xv is not None else sxv
            row["x_cue_present"] = "" if comb is None else int(comb)
            for k in ("x_fired", "sx_x_fired", "s_changed"):
                v = fr.get(k)
                row[k] = "" if v is None else int(v)
            for k in (
                "x_vs_u_turns_compared", "x_vs_u_turns_changed",
                "sx_vs_s_turns_compared", "sx_vs_s_turns_changed",
                "s_vs_u_turns_compared", "s_vs_u_turns_changed",
            ):
                row[k] = fr.get(k, 0)
            row["official_settlement"] = "false"
            s0_row["official_settlement"] = "false"
            rows.append(row)
            step0_rows.append(s0_row)

    if require_all_finished and unfinished_count != 0:
        raise SystemExit(f"Expected 0 unfinished scoring slots for mode={mode!r}, got {unfinished_count}")

    # Header consistency: correct = finished - incorrect
    for cat in cats:
        ids = set(cat_ids[cat])
        for arm in ARMS:
            h = headers[(cat, arm)]
            fin_n = len(ids & finished[arm])
            corr = fin_n - len(ids & incorrect[arm])
            if int(h["total_count"]) != fin_n or int(h["correct_count"]) != corr:
                raise SystemExit(
                    f"header mismatch {mode} {cat} {arm}: header {h} vs finished {fin_n} correct {corr}"
                )
    return rows, step0_rows


def build(
    mode: str,
    retry_dir: Path | None = None,
    eval_out_dir: Path | None = None,
    packets: Mapping[str, Path] | None = None,
    plan_path: Path = PLAN,
    scoring_cats: list[str] | None = None,
    allow_unfinished: bool | None = None,
) -> list[dict]:
    rows, _ = build_with_step0(
        mode=mode,
        retry_dir=retry_dir,
        eval_out_dir=eval_out_dir,
        packets=packets,
        plan_path=plan_path,
        scoring_cats=scoring_cats,
        allow_unfinished=allow_unfinished,
    )
    return rows


def build_all_rows_with_step0(
    retry_dir: Path | None = DEFAULT_RETRY_DIR,
    eval_out_dir: Path | None = None,
    packets: Mapping[str, Path] | None = None,
    plan_path: Path = PLAN,
    scoring_cats: list[str] | None = None,
    allow_unfinished: bool | None = None,
) -> tuple[list[dict], list[dict]]:
    all_rows: list[dict] = []
    all_step0: list[dict] = []
    for mode in ("on", "off"):
        r_mode, s0_mode = build_with_step0(
            mode,
            retry_dir=retry_dir,
            eval_out_dir=eval_out_dir,
            packets=packets,
            plan_path=plan_path,
            scoring_cats=scoring_cats,
            allow_unfinished=allow_unfinished,
        )
        all_rows.extend(r_mode)
        all_step0.extend(s0_mode)
    return all_rows, all_step0


def build_all_rows(
    retry_dir: Path | None = DEFAULT_RETRY_DIR,
    eval_out_dir: Path | None = None,
    packets: Mapping[str, Path] | None = None,
    plan_path: Path = PLAN,
    scoring_cats: list[str] | None = None,
    allow_unfinished: bool | None = None,
) -> list[dict]:
    all_rows, _ = build_all_rows_with_step0(
        retry_dir=retry_dir,
        eval_out_dir=eval_out_dir,
        packets=packets,
        plan_path=plan_path,
        scoring_cats=scoring_cats,
        allow_unfinished=allow_unfinished,
    )
    return all_rows


def main() -> None:
    ap = argparse.ArgumentParser(description="Build succeeded-run per-case accuracy and token table.")
    ap.add_argument(
        "--out-csv",
        type=Path,
        default=DEFAULT_OUT_CSV,
        help="Output CSV path (defaults to worktree consolidated raw-data/per_case_accuracy_tokens.csv).",
    )
    ap.add_argument(
        "--out-step0-csv",
        type=Path,
        default=None,
        help="Optional output path for Step-0 pre-payload companion CSV.",
    )
    ap.add_argument(
        "--retry-dir",
        type=Path,
        default=DEFAULT_RETRY_DIR,
        help="Retry-score package directory containing inputs/retry39-live and eval-out.",
    )
    ap.add_argument(
        "--eval-out",
        type=Path,
        default=None,
        help="Optional override for retry-score eval-out directory (defaults to <retry-dir>/eval-out).",
    )
    ap.add_argument(
        "--no-retry39",
        action="store_true",
        help="Disable retry39-live / eval-out overlay on thinking-off.",
    )
    args = ap.parse_args()

    retry_dir = None if args.no_retry39 else args.retry_dir
    all_rows, all_step0 = build_all_rows_with_step0(
        retry_dir=retry_dir,
        eval_out_dir=args.eval_out,
    )
    fields = list(all_rows[0].keys())
    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(all_rows)
    print(f"wrote {args.out_csv} ({len(all_rows)} rows, sha256={sha256_file(args.out_csv)})")

    if args.out_step0_csv is not None:
        s0_fields = list(all_step0[0].keys())
        args.out_step0_csv.parent.mkdir(parents=True, exist_ok=True)
        with args.out_step0_csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=s0_fields, lineterminator="\r\n")
            w.writeheader()
            w.writerows(all_step0)
        print(f"wrote {args.out_step0_csv} ({len(all_step0)} rows, sha256={sha256_file(args.out_step0_csv)})")


if __name__ == "__main__":
    main()
