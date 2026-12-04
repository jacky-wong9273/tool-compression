"""Build tidy per-case accuracy and token table for both thinking modes.

Unofficial. official_settlement = false. Read-only on the source packets.
Accuracy: per-arm per-category *_score.json (header + incorrect-id rows).
Finished: result line present in result/**/BFCL_v4_<category>_result.json.
Tokens: bills.jsonl summed per (case_id, arm); total = prompt + output
(reasoning is inside output, not added again). Prerequisites excluded.
"""
from __future__ import annotations

import csv
import glob
import json
from collections import defaultdict
from pathlib import Path

OUT = Path("/home/box/cos/unofficial-on-off-stat-tests-2026-12-04")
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


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def catalog() -> dict[str, list[str]]:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    out = {}
    for cat in plan["categories"]:
        if cat["category"] in SCORING_CATS:
            out[cat["category"]] = [i for i in cat["case_ids"] if "_prereq_" not in i]
    return out


def x_fire_flags(root: Path, scoring: set[str]) -> dict[tuple[str, str], dict]:
    """Per scoring case: did the X editor change the tools sent?

    Uses tools_sha256 of each sent request in attempts.jsonl (sha256 of the
    request's tools array). For each (case, turn) where both arms of a pair
    sent a request: X fired vs U if tools_sha256(X) != tools_sha256(U);
    SX carried an X cue vs S if tools_sha256(SX) != tools_sha256(S).
    S changed vs U likewise. Editors are deterministic per catalogue, so the
    flag is a property of the presented tools, not of the thinking mode.
    """
    sha: dict[tuple[str, int], dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for r in load_jsonl(root / "attempts.jsonl"):
        if r.get("event") != "sent":
            continue
        cid = r["case_id"]
        if cid not in scoring:
            continue
        sha[(cid, int(r["turn"]))][r["arm"]].add(r["tools_sha256"])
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


def build(mode: str) -> list[dict]:
    root = PACKETS[mode]
    cat_ids = catalog()
    scoring = {i for ids in cat_ids.values() for i in ids}
    rows = []
    finished = {}
    incorrect = {}
    headers = {}
    for arm in ARMS:
        model = f"deepseek-flash-thinking-{mode}-{arm}"
        fin = set()
        for f in glob.glob(str(root / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True):
            cat = Path(f).name[len("BFCL_v4_"):-len("_result.json")]
            if cat in SCORING_CATS:
                fin |= {r.get("id") for r in load_jsonl(Path(f))}
        finished[arm] = fin
        inc = set()
        for f in glob.glob(str(root / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True):
            cat = Path(f).name[len("BFCL_v4_"):-len("_score.json")]
            if cat not in SCORING_CATS:
                continue
            srows = load_jsonl(Path(f))
            headers[(cat, arm)] = srows[0]
            for r in srows[1:]:
                assert r.get("valid") is False
                inc.add(r["id"])
        incorrect[arm] = inc
    tok = defaultdict(lambda: {"prompt_tokens": 0, "output_tokens": 0, "bills": 0})
    for b in load_jsonl(root / "bills.jsonl"):
        if b["case_id"] in scoring:
            t = tok[(b["case_id"], b["arm"])]
            t["prompt_tokens"] += int(b["prompt_tokens"])
            t["output_tokens"] += int(b["output_tokens"])
            t["bills"] += 1
    fire = x_fire_flags(root, scoring)
    for cat in SCORING_CATS:
        for cid in cat_ids[cat]:
            row = {"thinking_mode": mode, "category": cat, "case_id": cid}
            for arm in ARMS:
                fin = cid in finished[arm]
                row[f"finished_{arm}"] = int(fin)
                if fin:
                    row[f"correct_{arm}"] = int(cid not in incorrect[arm])
                    row[f"correct_allids_{arm}"] = row[f"correct_{arm}"]
                else:
                    row[f"correct_{arm}"] = ""  # not scored
                    row[f"correct_allids_{arm}"] = 0  # skip counts as incorrect
                t = tok[(cid, arm)]
                row[f"prompt_tokens_{arm}"] = t["prompt_tokens"] if fin else ""
                row[f"output_tokens_{arm}"] = t["output_tokens"] if fin else ""
                row[f"total_tokens_{arm}"] = (t["prompt_tokens"] + t["output_tokens"]) if fin else ""
                row[f"bills_{arm}"] = t["bills"]
            fr = fire.get(cid, {})
            xv, sxv = fr.get("x_fired"), fr.get("sx_x_fired")
            comb = xv if xv is not None else sxv
            row["x_cue_present"] = "" if comb is None else int(comb)
            for k in ("x_fired", "sx_x_fired", "s_changed"):
                v = fr.get(k)
                row[k] = "" if v is None else int(v)
            for k in ("x_vs_u_turns_compared", "x_vs_u_turns_changed", "sx_vs_s_turns_compared",
                      "sx_vs_s_turns_changed", "s_vs_u_turns_compared", "s_vs_u_turns_changed"):
                row[k] = fr.get(k, 0)
            row["official_settlement"] = "false"
            rows.append(row)
    # header consistency: correct = finished - incorrect
    for cat in SCORING_CATS:
        ids = set(cat_ids[cat])
        for arm in ARMS:
            h = headers[(cat, arm)]
            fin_n = len(ids & finished[arm])
            corr = fin_n - len(ids & incorrect[arm])
            if int(h["total_count"]) != fin_n or int(h["correct_count"]) != corr:
                raise SystemExit(f"header mismatch {mode} {cat} {arm}: header {h} vs finished {fin_n} correct {corr}")
    return rows


def main() -> None:
    all_rows = []
    for mode in ("on", "off"):
        all_rows.extend(build(mode))
    fields = list(all_rows[0].keys())
    path = OUT / "data" / "per_case_accuracy_tokens.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(all_rows)
    print("wrote", path, len(all_rows))


if __name__ == "__main__":
    main()
