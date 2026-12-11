#!/usr/bin/env python3
"""Verifier: recompute per-case accuracy and succeeded-run token aggregates
independently from raw bills + scored BFCL result/score files, and check full
consistency with per_case_accuracy_tokens.csv and statistical test outputs.

Unofficial; official_settlement = false everywhere.
Never writes outside the active worktree and never sums failed/interrupted
sessions across bills.jsonl (enforces BFCL_v4_*_result.json sequence binding).
"""
from __future__ import annotations

import argparse
import glob
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent
CONSOLIDATED_DIR = REPO_ROOT / "studies" / "consolidated-2026-12-11"
DEFAULT_DATA = CONSOLIDATED_DIR / "raw-data"
DEFAULT_RETRY_DIR = CONSOLIDATED_DIR / "retry-score-2026-12-11"

PLAN = Path("/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json")
PACK = {
    "on": Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830"),
    "off": Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226"),
}
ARMS = ("U", "S", "X", "SX")
SC = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel",
    "live_parallel_multiple", "live_irrelevance", "live_relevance",
    "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
    "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
]

KNOWN_FOUR_SLOTS = {
    ("off", "multi_turn_miss_func_178", "SX"): (66195, 2705, 68900, 13),
    ("off", "multi_turn_miss_param_178", "SX"): (69963, 1643, 71606, 15),
    ("off", "multi_turn_long_context_67", "SX"): (103278, 1050, 104328, 13),
    ("off", "multi_turn_long_context_69", "S"): (76300, 796, 77096, 11),
}
FORBIDDEN_CONTAMINATED_SLOT_TOTALS = {
    ("off", "multi_turn_miss_func_178", "SX"): (103733, 21),
    ("off", "multi_turn_miss_param_178", "SX"): (144067, 30),
    ("off", "multi_turn_long_context_67", "SX"): (110017, 15),
    ("off", "multi_turn_long_context_69", "S"): (106234, 16),
}


def jl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def flatten_tokens(val: object) -> list[int]:
    if isinstance(val, int):
        return [val]
    if isinstance(val, list):
        out: list[int] = []
        for item in val:
            out.extend(flatten_tokens(item))
        return out
    raise ValueError(f"Unexpected BFCL token structure: {val!r}")


def independent_recompute(
    mode: str,
    retry_dir: Path = DEFAULT_RETRY_DIR,
    eval_out_dir: Path | None = None,
) -> tuple[dict, dict]:
    root = PACK[mode] / f"thinking-{mode}"
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    cat_ids = {
        c["category"]: [i for i in c["case_ids"] if "_prereq_" not in i and "prereq" not in i.lower()]
        for c in plan["categories"]
        if c["category"] in SC
    }
    scoring = {cid for ids in cat_ids.values() for cid in ids}
    resolved_eval_out = eval_out_dir if eval_out_dir is not None else (retry_dir / "eval-out")
    retry_bills = retry_dir / "inputs" / "retry39-live" / "bills.jsonl"

    by_case_arm_sess: dict[tuple[str, str], dict[tuple[int, int], list[dict]]] = defaultdict(
        lambda: defaultdict(list)
    )
    bill_sources = [(0, root / "bills.jsonl")] + ([(1, retry_bills)] if mode == "off" else [])
    for src_rank, bf in bill_sources:
        for b in jl(bf):
            if b["thinking"] != mode or not b.get("billed", False) or b.get("usage_inconsistent"):
                raise SystemExit(f"Invalid bill in {bf}: {b}")
            cid = b["case_id"]
            if cid in scoring:
                by_case_arm_sess[(cid, b["arm"])][(src_rank, int(b["session"]))].append(b)

    cat_summary: dict[tuple[str, str], dict] = {}
    slot_truth: dict[tuple[str, str], dict] = {}
    for arm in ARMS:
        model = f"deepseek-flash-thinking-{mode}-{arm}"
        res_by_cat: dict[str, dict[str, dict]] = {}
        for f in sorted(glob.glob(str(root / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
            cat = Path(f).name[len("BFCL_v4_"):-len("_result.json")]
            if cat in SC:
                res_by_cat[cat] = {r["id"]: r for r in jl(Path(f))}
        if mode == "off":
            for f in sorted(glob.glob(str(resolved_eval_out / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
                cat = Path(f).name[len("BFCL_v4_"):-len("_result.json")]
                if cat in SC:
                    res_by_cat[cat] = {r["id"]: r for r in jl(Path(f))}

        inc: dict[str, tuple[dict, set[str]]] = {}
        for f in sorted(glob.glob(str(root / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True)):
            cat = Path(f).name[len("BFCL_v4_"):-len("_score.json")]
            if cat in SC:
                rows = jl(Path(f))
                inc[cat] = (rows[0], {r["id"] for r in rows[1:]})
        if mode == "off":
            for f in sorted(glob.glob(str(resolved_eval_out / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True)):
                cat = Path(f).name[len("BFCL_v4_"):-len("_score.json")]
                if cat in SC:
                    rows = jl(Path(f))
                    inc[cat] = (rows[0], {r["id"] for r in rows[1:]})

        for cat, ids in cat_ids.items():
            ids_s = set(ids)
            rmap = res_by_cat[cat]
            fin_ids = ids_s & set(rmap.keys())
            header, bad = inc[cat]
            correct = len(fin_ids - bad)

            tot_tok_fin = 0
            prm_tok_fin = 0
            for cid in fin_ids:
                robj = rmap[cid]
                in_seq = flatten_tokens(robj["input_token_count"])
                out_seq = flatten_tokens(robj["output_token_count"])
                smap = by_case_arm_sess[(cid, arm)]
                matched = [
                    sk for sk, blist in sorted(smap.items())
                    if [int(x["prompt_tokens"]) for x in blist] == in_seq
                    and [int(x["output_tokens"]) for x in blist] == out_seq
                ]
                if len(matched) != 1 or matched[0] != max(smap.keys()):
                    raise SystemExit(
                        f"BFCL sequence-binding failure for {mode} {cid} {arm}: "
                        f"matched={matched}, sessions={sorted(smap.keys())}"
                    )
                succ_blist = smap[matched[0]]
                steps = [(int(x["turn"]), int(x["step"])) for x in succ_blist]
                if len(set(steps)) != len(steps) or steps[0] != (0, 0):
                    raise SystemExit(f"Invalid step sequence for {mode} {cid} {arm}: {steps}")
                pt = sum(in_seq)
                ot = sum(out_seq)
                slot_truth[(cid, arm)] = {
                    "prompt_tokens": pt,
                    "output_tokens": ot,
                    "total_tokens": pt + ot,
                    "bills": len(in_seq),
                    "t0s0_prompt_tokens": int(succ_blist[0]["prompt_tokens"]),
                    "correct": int(cid not in bad),
                }
                prm_tok_fin += pt
                tot_tok_fin += pt + ot

            cat_summary[(cat, arm)] = {
                "catalog": len(ids_s),
                "finished": len(fin_ids),
                "correct": correct,
                "header_correct": int(header["correct_count"]),
                "header_total": int(header["total_count"]),
                "total_tokens_finished": tot_tok_fin,
                "prompt_tokens_finished": prm_tok_fin,
            }
    return cat_summary, slot_truth


def verify_directory(
    data_dir: Path = DEFAULT_DATA,
    retry_dir: Path = DEFAULT_RETRY_DIR,
    eval_out_dir: Path | None = None,
    out_json: Path | None = None,
) -> dict:
    checks: list[dict] = []

    def check(name: str, ok: bool, detail=None) -> None:
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    pc = pd.read_csv(data_dir / "per_case_accuracy_tokens.csv")
    check("per_case_accuracy_tokens.csv has 6,254 rows", len(pc) == 6254, len(pc))
    check(
        "zero prerequisite rows in per_case_accuracy_tokens.csv",
        not bool(pc["case_id"].astype(str).str.contains("prereq", case=False).any()),
    )

    step0_path = data_dir / "per_case_step0_pre_payload_tokens.csv"
    s0_df = pd.read_csv(step0_path) if step0_path.is_file() else None

    for mode in ("on", "off"):
        ind, slot_truth = independent_recompute(mode, retry_dir=retry_dir, eval_out_dir=eval_out_dir)
        d = pc[pc.thinking_mode == mode]
        slot_mismatch_count = 0
        for _, row in d.iterrows():
            cid = str(row["case_id"])
            for arm in ARMS:
                truth = slot_truth.get((cid, arm))
                if truth is None or int(row[f"finished_{arm}"]) != 1:
                    slot_mismatch_count += 1
                    continue
                got = (
                    int(row[f"prompt_tokens_{arm}"]),
                    int(row[f"output_tokens_{arm}"]),
                    int(row[f"total_tokens_{arm}"]),
                    int(row[f"bills_{arm}"]),
                    int(row[f"correct_{arm}"]),
                    int(row[f"correct_allids_{arm}"]),
                )
                exp = (
                    truth["prompt_tokens"],
                    truth["output_tokens"],
                    truth["total_tokens"],
                    truth["bills"],
                    truth["correct"],
                    truth["correct"],
                )
                if got != exp:
                    slot_mismatch_count += 1
        check(
            f"{mode}: all 12,508 scoring slots match BFCL result sequence & score JSON 1-to-1",
            slot_mismatch_count == 0,
            slot_mismatch_count,
        )

        if s0_df is not None:
            ds0 = s0_df[s0_df.thinking_mode == mode]
            s0_mismatches = 0
            for _, row in ds0.iterrows():
                cid = str(row["case_id"])
                for arm in ARMS:
                    truth = slot_truth[(cid, arm)]
                    p0 = truth["t0s0_prompt_tokens"]
                    bl = truth["bills"]
                    if (
                        int(row[f"t0s0_prompt_tokens_{arm}"]) != p0
                        or int(row[f"bills_{arm}"]) != bl
                        or int(row[f"pre_payload_tokens_{arm}"]) != p0 * bl
                    ):
                        s0_mismatches += 1
            check(f"{mode}: step0 pre-payload CSV matches succeeded-session (0,0) bills", s0_mismatches == 0, s0_mismatches)

        for cat in SC:
            x = d[d.category == cat]
            for arm in ARMS:
                r = ind[(cat, arm)]
                fin = x[x[f"finished_{arm}"] == 1]
                my_fin = len(fin)
                my_corr = int(fin[f"correct_{arm}"].astype(int).sum())
                my_tok = int(pd.to_numeric(fin[f"total_tokens_{arm}"]).sum())
                my_ptok = int(pd.to_numeric(fin[f"prompt_tokens_{arm}"]).sum())
                check(
                    f"{mode} {cat} {arm}: finished == independent == catalog",
                    my_fin == r["finished"] == r["catalog"],
                    [my_fin, r["finished"], r["catalog"]],
                )
                check(
                    f"{mode} {cat} {arm}: correct == independent == score header",
                    my_corr == r["correct"] == r["header_correct"],
                    [my_corr, r["correct"], r["header_correct"]],
                )
                check(
                    f"{mode} {cat} {arm}: finished == score header total",
                    my_fin == r["header_total"],
                    [my_fin, r["header_total"]],
                )
                check(
                    f"{mode} {cat} {arm}: succeeded-run total_tokens == independent",
                    my_tok == r["total_tokens_finished"],
                    [my_tok, r["total_tokens_finished"]],
                )
                check(
                    f"{mode} {cat} {arm}: succeeded-run prompt_tokens == independent",
                    my_ptok == r["prompt_tokens_finished"],
                    [my_ptok, r["prompt_tokens_finished"]],
                )

    # Explicit checks on the 4 known multi-session scoring slots
    pc_idx = pc.set_index(["thinking_mode", "case_id"])
    for (mode, cid, arm), exp_tuple in KNOWN_FOUR_SLOTS.items():
        r = pc_idx.loc[(mode, cid)]
        got_tuple = (
            int(r[f"prompt_tokens_{arm}"]),
            int(r[f"output_tokens_{arm}"]),
            int(r[f"total_tokens_{arm}"]),
            int(r[f"bills_{arm}"]),
        )
        bad_tot, bad_bills = FORBIDDEN_CONTAMINATED_SLOT_TOTALS[(mode, cid, arm)]
        check(
            f"known multi-session slot {mode} {cid} {arm} == succeeded-run {exp_tuple[2]}/{exp_tuple[3]} (not mixed {bad_tot}/{bad_bills})",
            got_tuple == exp_tuple and (got_tuple[2], got_tuple[3]) != (bad_tot, bad_bills),
            {"got": got_tuple, "expected": exp_tuple},
        )

    tok_path = data_dir / "token_pairwise_tests.csv"
    acc_path = data_dir / "accuracy_pairwise_tests.csv"
    if tok_path.is_file() and acc_path.is_file():
        tok = pd.read_csv(tok_path)
        acc = pd.read_csv(acc_path)

        def tokv(mode: str, scope: str, pair: str):
            return tok[(tok.thinking_mode == mode) & (tok.scope == scope) & (tok.pair == pair)].iloc[0]

        for pair, exp in (("S vs U", 17.19), ("X vs U", -0.86), ("SX vs U", 10.48)):
            v = float(tokv("on", "POOLED_ALL_SCORING", pair)["savings_point_pct"])
            check(f"on pooled {pair} total-token saving {exp}", round(v, 2) == exp, round(v, 4))
        for pair, exp in (("S vs U", 16.23), ("X vs U", -1.65), ("SX vs U", 15.95)):
            v = float(tokv("off", "POOLED_ALL_SCORING", pair)["savings_point_pct"])
            check(f"off post-retry succeeded-run pooled {pair} total-token saving {exp}", round(v, 2) == exp, round(v, 4))
        v_lc = float(tokv("off", "multi_turn_long_context", "S vs U")["savings_point_pct"])
        check("off multi_turn_long_context S vs U succeeded-run saving 9.56", round(v_lc, 2) == 9.56, round(v_lc, 4))
        v_mv = float(tokv("on", "memory_vector", "S vs U")["savings_point_pct"])
        check("on memory_vector S vs U 40.15", round(v_mv, 2) == 40.15, round(v_mv, 4))

        def accv(mode: str, scope: str, rule: str, arm: str) -> tuple[int, int]:
            if arm == "U":
                r = acc[(acc.thinking_mode == mode) & (acc.scope == scope) & (acc.pairing_rule == rule) & (acc.arm_B == "U")]
                return int(r.iloc[0]["correct_B"]), int(r.iloc[0]["n"])
            r = acc[(acc.thinking_mode == mode) & (acc.scope == scope) & (acc.pairing_rule == rule) & (acc.arm_A == arm) & (acc.arm_B == "U")]
            return int(r.iloc[0]["correct_A"]), int(r.iloc[0]["n"])

        for arm, exp in (("U", 2260), ("S", 2240), ("X", 2233), ("SX", 2230)):
            c, n = accv("on", "POOLED_ALL_SCORING", "all_ids", arm)
            check(f"on all-ids {arm} {exp}/3127", (c, n) == (exp, 3127), [c, n])
        for arm, exp in (("U", 2207), ("S", 2195), ("X", 2212), ("SX", 2226)):
            for rule in ("all_ids", "both_finished"):
                c, n = accv("off", "POOLED_ALL_SCORING", rule, arm)
                check(f"off post-retry {rule} {arm} {exp}/3127", (c, n) == (exp, 3127), [c, n])

    # X-cue flag agreement between modes
    piv = pc.pivot_table(index="case_id", columns="thinking_mode", values="x_cue_present", aggfunc="first")
    check("x_cue_present identical in on and off for all 3,127 scoring ids", bool((piv["on"] == piv["off"]).all()))

    # official_settlement false across all CSVs
    for f in sorted(data_dir.glob("*.csv")):
        d = pd.read_csv(f)
        if "official_settlement" in d.columns:
            vals = set(str(v).lower() for v in d["official_settlement"].unique())
            check(f"{f.name}: official_settlement false", vals == {"false"}, sorted(vals))

    n_fail = sum(1 for c in checks if not c["pass"])
    res = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "checks_total": len(checks),
        "checks_failed": n_fail,
        "checks": checks,
    }
    dest = out_json if out_json is not None else (data_dir / "verify_result.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    print("checks", len(checks), "failed", n_fail)
    for c in checks:
        if not c["pass"]:
            print("FAIL", c)
    if n_fail != 0:
        raise SystemExit(1)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify succeeded-run per-case and statistical test tables.")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    ap.add_argument("--retry-dir", type=Path, default=DEFAULT_RETRY_DIR)
    ap.add_argument("--eval-out", type=Path, default=None)
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args()
    verify_directory(
        data_dir=args.data_dir,
        retry_dir=args.retry_dir,
        eval_out_dir=args.eval_out,
        out_json=args.out_json,
    )


if __name__ == "__main__":
    main()
