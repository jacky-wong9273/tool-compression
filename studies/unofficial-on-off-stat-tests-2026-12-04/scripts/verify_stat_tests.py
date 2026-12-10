"""Verifier: recompute per-case accuracy/token aggregates independently from the
source packets and check consistency with the delivered packet tables and with
the statistical test outputs. Unofficial; official_settlement = false."""
from __future__ import annotations

import glob
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

HERE = Path("/home/box/cos/unofficial-on-off-stat-tests-2026-12-04")
DATA = HERE / "data"
PLAN = Path("/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json")
PACK = {
    "on": Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830"),
    "off": Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226"),
}
ARMS = ("U", "S", "X", "SX")
SC = ["multiple", "parallel_multiple", "live_multiple", "live_parallel", "live_parallel_multiple",
      "live_irrelevance", "live_relevance", "multi_turn_base", "multi_turn_miss_func",
      "multi_turn_miss_param", "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum"]

checks = []


def check(name, ok, detail=None):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})


def jl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def independent_recompute(mode):
    root = PACK[mode] / f"thinking-{mode}"
    plan = json.loads(PLAN.read_text())
    cat_ids = {c["category"]: [i for i in c["case_ids"] if "_prereq_" not in i] for c in plan["categories"] if c["category"] in SC}
    out = {}
    for arm in ARMS:
        model = f"deepseek-flash-thinking-{mode}-{arm}"
        fin = set()
        for f in glob.glob(str(root / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True):
            cat = Path(f).name[len("BFCL_v4_"):-len("_result.json")]
            if cat in SC:
                fin |= {r["id"] for r in jl(Path(f))}
        inc = {}
        for f in glob.glob(str(root / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True):
            cat = Path(f).name[len("BFCL_v4_"):-len("_score.json")]
            if cat in SC:
                rows = jl(Path(f))
                inc[cat] = (rows[0], {r["id"] for r in rows[1:]})
        tok = defaultdict(int)
        ptok = defaultdict(int)
        for b in jl(root / "bills.jsonl"):
            tok[b["case_id"]] += 0
        bills = defaultdict(lambda: [0, 0])
        for b in jl(root / "bills.jsonl"):
            if b["arm"] == arm:
                bills[b["case_id"]][0] += int(b["prompt_tokens"])
                bills[b["case_id"]][1] += int(b["output_tokens"])
        for cat, ids in cat_ids.items():
            ids_s = set(ids)
            fin_ids = ids_s & fin
            header, bad = inc[cat]
            correct = len(fin_ids - bad)
            out[(cat, arm)] = {
                "catalog": len(ids_s), "finished": len(fin_ids), "correct": correct,
                "header_correct": int(header["correct_count"]), "header_total": int(header["total_count"]),
                "total_tokens_finished": sum(sum(bills[c]) for c in fin_ids),
                "prompt_tokens_finished": sum(bills[c][0] for c in fin_ids),
            }
    return out


def main():
    pc = pd.read_csv(DATA / "per_case_accuracy_tokens.csv")
    for mode in ("on", "off"):
        ind = independent_recompute(mode)
        d = pc[pc.thinking_mode == mode]
        tab = pd.read_csv(PACK[mode] / "tables" / "per_category.csv").set_index(["category", "arm"])
        for cat in SC:
            x = d[d.category == cat]
            for arm in ARMS:
                r = ind[(cat, arm)]
                fin = x[x[f"finished_{arm}"] == 1]
                my_fin = len(fin)
                my_corr = int(fin[f"correct_{arm}"].astype(int).sum())
                my_tok = int(pd.to_numeric(fin[f"total_tokens_{arm}"]).sum())
                check(f"{mode} {cat} {arm}: per-case finished == independent", my_fin == r["finished"])
                check(f"{mode} {cat} {arm}: per-case correct == independent == score header",
                      my_corr == r["correct"] == r["header_correct"], [my_corr, r["correct"], r["header_correct"]])
                check(f"{mode} {cat} {arm}: per-case finished == score header total", my_fin == r["header_total"])
                check(f"{mode} {cat} {arm}: per-case tokens(finished) == independent", my_tok == r["total_tokens_finished"])
                t = tab.loc[(cat, arm)]
                # delivered per_category token sums include bills on skipped slots (miss_func_178 SX prefix)
                skipped_bills_included = int(t["total_tokens"]) - my_tok
                check(f"{mode} {cat} {arm}: delivered per_category correct (all-ids) matches",
                      int(t["correct_count"]) == int(x[f"correct_allids_{arm}"].sum()))
                if skipped_bills_included != 0:
                    check(f"{mode} {cat} {arm}: delivered tokens exceed finished-only tokens only by skipped-slot prefix bills",
                          (cat, arm) == ("multi_turn_miss_func", "SX") and skipped_bills_included == 34833,
                          skipped_bills_included)
    # headline checks
    tok = pd.read_csv(DATA / "token_pairwise_tests.csv")
    acc = pd.read_csv(DATA / "accuracy_pairwise_tests.csv")

    def tokv(mode, scope, pair):
        r = tok[(tok.thinking_mode == mode) & (tok.scope == scope) & (tok.pair == pair)].iloc[0]
        return r

    for pair, exp in (("S vs U", 17.19), ("X vs U", -0.86), ("SX vs U", 10.48)):
        v = tokv("on", "POOLED_ALL_SCORING", pair)["savings_point_pct"]
        check(f"on pooled {pair} total-token saving {exp}", round(v, 2) == exp, round(v, 4))
    for pair, exp in (("S vs U", 16.50), ("X vs U", -1.53), ("SX vs U", 15.94)):
        v = tokv("off", "POOLED_FOUR_ARM_COMPLETE_CASE", pair)["savings_point_pct"]
        check(f"off four-arm complete-case {pair} total-token saving {exp}", round(v, 2) == exp, round(v, 4))
    v = tokv("on", "memory_vector", "S vs U")["savings_point_pct"]
    check("on memory_vector S vs U 40.15", round(v, 2) == 40.15, round(v, 4))

    def accv(mode, scope, rule, arm):
        r = acc[(acc.thinking_mode == mode) & (acc.scope == scope) & (acc.pairing_rule == rule) & (acc.arm_A == arm) & (acc.arm_B == "U")]
        if arm == "U":
            r = acc[(acc.thinking_mode == mode) & (acc.scope == scope) & (acc.pairing_rule == rule) & (acc.arm_B == "U")]
            return int(r.iloc[0]["correct_B"]), int(r.iloc[0]["n"])
        return int(r.iloc[0]["correct_A"]), int(r.iloc[0]["n"])

    for arm, exp in (("U", 2260), ("S", 2240), ("X", 2233), ("SX", 2230)):
        c, n = accv("on", "POOLED_ALL_SCORING", "all_ids", arm)
        check(f"on all-ids {arm} {exp}/3127", (c, n) == (exp, 3127), [c, n])
    for arm, exp in (("U", 2198), ("S", 2195), ("X", 2212), ("SX", 2226)):
        c, n = accv("off", "POOLED_ALL_SCORING", "all_ids", arm)
        check(f"off all-ids {arm} {exp}/3127", (c, n) == (exp, 3127), [c, n])
    # X-cue flag agreement between modes
    piv = pc.pivot_table(index="case_id", columns="thinking_mode", values="x_cue_present", aggfunc="first")
    check("x_cue_present identical in on and off for all 3,127 scoring ids", bool((piv["on"] == piv["off"]).all()))
    # official_settlement false
    for f in DATA.glob("*.csv"):
        d = pd.read_csv(f)
        if "official_settlement" in d.columns:
            vals = set(str(v).lower() for v in d["official_settlement"].unique())
            check(f"{f.name}: official_settlement false", vals == {"false"}, sorted(vals))
    n_fail = sum(1 for c in checks if not c["pass"])
    res = {"official_settlement": False, "not_official": True, "not_ready": True,
           "checks_total": len(checks), "checks_failed": n_fail, "checks": checks}
    (HERE / "verify_result.json").write_text(json.dumps(res, indent=1, default=str))
    print("checks", len(checks), "failed", n_fail)
    for c in checks:
        if not c["pass"]:
            print("FAIL", c)


if __name__ == "__main__":
    main()
