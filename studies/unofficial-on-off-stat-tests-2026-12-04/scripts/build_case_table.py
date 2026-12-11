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


def catalog() -> dict[str, list[str]]:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    out = {}
    for cat in plan["categories"]:
        if cat["category"] in SCORING_CATS:
            out[cat["category"]] = [i for i in cat["case_ids"] if "_prereq_" not in i]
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


def build(mode: str, retry_dir: Path | None = None) -> list[dict]:
    root = PACKETS[mode]
    cat_ids = catalog()
    scoring = {i for ids in cat_ids.values() for i in ids}
    use_retry = (
        mode == "off"
        and retry_dir is not None
        and (retry_dir / "eval-out").is_dir()
        and (retry_dir / "inputs" / "retry39-live" / "bills.jsonl").is_file()
    )

    result_objs: dict[tuple[str, str], dict] = {}
    finished: dict[str, set[str]] = {}
    incorrect: dict[str, set[str]] = {}
    headers: dict[tuple[str, str], dict] = {}

    for arm in ARMS:
        model = f"deepseek-flash-thinking-{mode}-{arm}"
        fin: set[str] = set()
        res_files = sorted(glob.glob(str(root / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True))
        if use_retry:
            res_files += sorted(
                glob.glob(str(retry_dir / "eval-out" / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)
            )
        for f in res_files:
            cat = Path(f).name[len("BFCL_v4_"):-len("_result.json")]
            if cat not in SCORING_CATS:
                continue
            for r in load_jsonl(Path(f)):
                cid = r["id"]
                if cid in scoring:
                    fin.add(cid)
                    result_objs[(cid, arm)] = r
        finished[arm] = fin

        per_cat_inc: dict[str, set[str]] = {}
        sc_files = sorted(glob.glob(str(root / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True))
        if use_retry:
            sc_files += sorted(
                glob.glob(str(retry_dir / "eval-out" / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True)
            )
        for f in sc_files:
            cat = Path(f).name[len("BFCL_v4_"):-len("_score.json")]
            if cat not in SCORING_CATS:
                continue
            srows = load_jsonl(Path(f))
            headers[(cat, arm)] = srows[0]
            bad_ids: set[str] = set()
            for r in srows[1:]:
                assert r.get("valid") is False
                bad_ids.add(r["id"])
            per_cat_inc[cat] = bad_ids
        inc_union: set[str] = set()
        for bad_set in per_cat_inc.values():
            inc_union |= bad_set
        incorrect[arm] = inc_union

    # Group scoring bills by (case_id, arm) -> (source_rank, session) -> ordered bill rows
    bill_sources: list[tuple[int, Path]] = [(0, root / "bills.jsonl")]
    attempt_sources: list[tuple[int, Path]] = [(0, root / "attempts.jsonl")]
    if use_retry:
        bill_sources.append((1, retry_dir / "inputs" / "retry39-live" / "bills.jsonl"))
        attempt_sources.append((1, retry_dir / "inputs" / "retry39-live" / "attempts.jsonl"))

    bills_by_session: dict[tuple[str, str], dict[tuple[int, int], list[dict]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for src_rank, b_path in bill_sources:
        for b in load_jsonl(b_path):
            if b.get("thinking") != mode:
                raise SystemExit(f"Thinking mode mismatch in {b_path}: {b.get('thinking')} != {mode}")
            if not b.get("billed", False) or b.get("usage_inconsistent"):
                raise SystemExit(f"Invalid bill entry in {b_path}: {b}")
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
            }

    fire = x_fire_flags(attempt_sources, scoring, succeeded_session)
    rows: list[dict] = []
    for cat in SCORING_CATS:
        for cid in cat_ids[cat]:
            if "_prereq_" in cid:
                raise SystemExit(f"Prerequisite leaked into scoring catalog: {cid}")
            row: dict[str, object] = {"thinking_mode": mode, "category": cat, "case_id": cid}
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
                else:
                    row[f"correct_{arm}"] = ""
                    row[f"correct_allids_{arm}"] = 0
                    row[f"prompt_tokens_{arm}"] = ""
                    row[f"output_tokens_{arm}"] = ""
                    row[f"total_tokens_{arm}"] = ""
                    row[f"bills_{arm}"] = 0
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
            rows.append(row)

    # Header consistency: correct = finished - incorrect
    for cat in SCORING_CATS:
        ids = set(cat_ids[cat])
        for arm in ARMS:
            h = headers[(cat, arm)]
            fin_n = len(ids & finished[arm])
            corr = fin_n - len(ids & incorrect[arm])
            if int(h["total_count"]) != fin_n or int(h["correct_count"]) != corr:
                raise SystemExit(
                    f"header mismatch {mode} {cat} {arm}: header {h} vs finished {fin_n} correct {corr}"
                )
    return rows


def build_all_rows(retry_dir: Path | None = DEFAULT_RETRY_DIR) -> list[dict]:
    all_rows: list[dict] = []
    for mode in ("on", "off"):
        all_rows.extend(build(mode, retry_dir=retry_dir))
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
        "--no-retry39",
        action="store_true",
        help="Disable retry39-live / eval-out overlay on thinking-off.",
    )
    args = ap.parse_args()

    retry_dir = None if args.no_retry39 else DEFAULT_RETRY_DIR
    all_rows = build_all_rows(retry_dir=retry_dir)
    fields = list(all_rows[0].keys())
    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(all_rows)
    print(f"wrote {args.out_csv} ({len(all_rows)} rows, sha256={sha256_file(args.out_csv)})")


if __name__ == "__main__":
    main()
