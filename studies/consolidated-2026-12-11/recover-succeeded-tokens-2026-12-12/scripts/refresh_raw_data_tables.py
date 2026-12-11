#!/usr/bin/env python3
"""Regenerate all 12 derived test & manifest files in raw-data/ from recovered per-case CSV.

Replaces the 12 stale pre-retry (6ec92559...) mixed-token sibling files in
studies/consolidated-2026-12-11/raw-data/ (archived on reference branch
agy/reference-mixed-token-intermediaries-2026-12-12) with consistent post-retry
succeeded-run tables computed using collision-free length-prefixed SHA-256 PRNG seeds.

Also refreshes studies/consolidated-2026-12-11/long-context-carbon/tables/*.csv.
Enforces official_settlement = false everywhere.
"""
from __future__ import annotations

import glob
import hashlib
import importlib.util
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
RECOVER_DIR = SCRIPT_DIR.parent
STUDY_DIR = RECOVER_DIR.parent
REPO_ROOT = STUDY_DIR.parent.parent

RAW_DATA_DIR = STUDY_DIR / "raw-data"
RECOVERED_CSV = RAW_DATA_DIR / "per_case_accuracy_tokens.csv"
STEP0_CSV = RAW_DATA_DIR / "per_case_step0_pre_payload_tokens.csv"
RETRY_DIR = STUDY_DIR / "retry-score-2026-12-11"
STAT_TESTS_PY = REPO_ROOT / "studies" / "unofficial-on-off-stat-tests-2026-12-04" / "scripts" / "stat_tests.py"

PLAN = Path("/home/box/cos/thinking-on-evaluate-tree-885daded-2026-12-04/studies/clean-start-usx/full/plan.json")
PACK = {
    "on": Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830"),
    "off": Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226"),
}
EXPECTED_RECOVERED_CSV_SHA256 = "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f"

ARMS = ("U", "S", "X", "SX")
CATS = [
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


def jl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_stat_tests():
    spec = importlib.util.spec_from_file_location("stat_tests", STAT_TESTS_PY)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def clean_json_val(v):
    if isinstance(v, float) and pd.isna(v):
        return None
    if isinstance(v, str) and v.lower() == "false":
        return False
    return v


def flatten_tokens(val: object) -> list[int]:
    if isinstance(val, int):
        return [val]
    if isinstance(val, list):
        out: list[int] = []
        for item in val:
            out.extend(flatten_tokens(item))
        return out
    raise ValueError(f"Unexpected BFCL token structure: {val!r}")


def independent_recompute_succeeded_post_retry(mode: str, eval_out: Path | None = None) -> dict:
    root = PACK[mode] / f"thinking-{mode}"
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    cat_ids = {
        c["category"]: [i for i in c["case_ids"] if "_prereq_" not in i]
        for c in plan["categories"]
        if c["category"] in CATS
    }
    scoring = {cid for ids in cat_ids.values() for cid in ids}
    resolved_eval_out = eval_out if eval_out is not None else (RETRY_DIR / "eval-out")
    retry_bills = RETRY_DIR / "inputs" / "retry39-live" / "bills.jsonl"

    out = {}
    for arm in ARMS:
        model = f"deepseek-flash-thinking-{mode}-{arm}"
        res_by_cat: dict[str, dict[str, dict]] = {}
        for f in sorted(glob.glob(str(root / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
            cat = Path(f).name[len("BFCL_v4_"):-len("_result.json")]
            if cat in CATS:
                res_by_cat[cat] = {r["id"]: r for r in jl(Path(f))}
        if mode == "off":
            for f in sorted(glob.glob(str(resolved_eval_out / "result" / model / "**" / "BFCL_v4_*_result.json"), recursive=True)):
                cat = Path(f).name[len("BFCL_v4_"):-len("_result.json")]
                if cat in CATS:
                    res_by_cat[cat] = {r["id"]: r for r in jl(Path(f))}

        inc = {}
        for f in sorted(glob.glob(str(root / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True)):
            cat = Path(f).name[len("BFCL_v4_"):-len("_score.json")]
            if cat in CATS:
                rows = jl(Path(f))
                inc[cat] = (rows[0], {r["id"] for r in rows[1:]})
        if mode == "off":
            for f in sorted(glob.glob(str(resolved_eval_out / "score" / model / "**" / "BFCL_v4_*_score.json"), recursive=True)):
                cat = Path(f).name[len("BFCL_v4_"):-len("_score.json")]
                if cat in CATS:
                    rows = jl(Path(f))
                    inc[cat] = (rows[0], {r["id"] for r in rows[1:]})

        by_case_sess: dict[str, dict[tuple[int, int], list[dict]]] = defaultdict(lambda: defaultdict(list))
        bill_files = [(0, root / "bills.jsonl")] + ([(1, retry_bills)] if mode == "off" else [])
        for src_rank, bf in bill_files:
            for b in jl(bf):
                if b["arm"] == arm and b["case_id"] in scoring:
                    by_case_sess[b["case_id"]][(src_rank, int(b["session"]))].append(b)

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
                smap = by_case_sess[cid]
                matched = [
                    sk for sk, blist in sorted(smap.items())
                    if [int(x["prompt_tokens"]) for x in blist] == in_seq
                    and [int(x["output_tokens"]) for x in blist] == out_seq
                ]
                if len(matched) != 1 or matched[0] != max(smap.keys()):
                    raise SystemExit(
                        f"BFCL sequence-binding failure for {mode} {cid} {arm}: matched={matched}, sessions={sorted(smap.keys())}"
                    )
                prm_tok_fin += sum(in_seq)
                tot_tok_fin += sum(in_seq) + sum(out_seq)
            out[(cat, arm)] = {
                "catalog": len(ids_s),
                "finished": len(fin_ids),
                "correct": correct,
                "header_correct": int(header["correct_count"]),
                "header_total": int(header["total_count"]),
                "total_tokens_finished": tot_tok_fin,
                "prompt_tokens_finished": prm_tok_fin,
            }
    return out


def main() -> None:
    csv_sha = sha256_file(RECOVERED_CSV)
    if csv_sha != EXPECTED_RECOVERED_CSV_SHA256:
        raise SystemExit(f"Expected recovered CSV SHA {EXPECTED_RECOVERED_CSV_SHA256}, got {csv_sha}")

    st_mod = load_stat_tests()
    n_acc, n_tok = st_mod.run_stat_tests(RAW_DATA_DIR)

    # Bundle tidy CSVs into raw-data/dashboard_data.json
    bundle_files = {
        "per_case": "per_case_accuracy_tokens.csv",
        "accuracy_pairwise_tests": "accuracy_pairwise_tests.csv",
        "token_pairwise_tests": "token_pairwise_tests.csv",
        "s_vs_u_15pct_tests": "s_vs_u_15pct_tests.csv",
        "s_vs_u_prompt_token_tests": "s_vs_u_prompt_token_tests.csv",
        "independence_tokens": "independence_tokens.csv",
        "independence_accuracy": "independence_accuracy.csv",
        "xfire_summary_by_set": "xfire_summary_by_set.csv",
        "xfire_strata_accuracy_tests": "xfire_strata_accuracy_tests.csv",
        "xfire_strata_token_tests": "xfire_strata_token_tests.csv",
    }
    dash_data = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "billing_rule": "succeeded_run_only_exact_prompt_plus_output_no_cost_no_cache_adjustment",
        "prng_seeding": "length_prefixed_sha256_seed_20261204",
        "description": (
            "Recovered unofficial post-retry on/off statistical tests for Jacky's tool-compression study "
            "(succeeded-run tokens only; collision-free SHA-256 PRNG seed). "
            "thinking_mode separates thinking-on and thinking-off; never mix them."
        ),
        "sign_convention": (
            "Token savings > 0 means arm A used fewer tokens than arm B (ratio of cohort means, 1 - sum(T_A)/sum(T_B)). "
            "Accuracy delta_pp = A minus B in percentage points."
        ),
        "datasets": {},
    }
    for key, fn in bundle_files.items():
        d_sub = pd.read_csv(RAW_DATA_DIR / fn)
        recs = [{k: clean_json_val(v) for k, v in r.items()} for r in d_sub.to_dict(orient="records")]
        dash_data["datasets"][key] = {
            "source_csv": f"raw-data/{fn}",
            "rows": len(recs),
            "columns": list(d_sub.columns),
            "records": recs,
        }
    (RAW_DATA_DIR / "dashboard_data.json").write_text(
        json.dumps(dash_data, indent=None, default=str), encoding="utf-8"
    )

    # Independent verification -> raw-data/verify_result.json
    df = pd.read_csv(RECOVERED_CSV)
    acc = pd.read_csv(RAW_DATA_DIR / "accuracy_pairwise_tests.csv")
    checks = []

    def check(name: str, ok: bool, detail=None) -> None:
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    for mode in ("on", "off"):
        ind = independent_recompute_succeeded_post_retry(mode)
        d = df[df.thinking_mode == mode]
        for cat in CATS:
            x = d[d.category == cat]
            for arm in ARMS:
                r = ind[(cat, arm)]
                fin = x[x[f"finished_{arm}"] == 1]
                my_fin = len(fin)
                my_corr = int(fin[f"correct_{arm}"].astype(int).sum())
                my_tok = int(pd.to_numeric(fin[f"total_tokens_{arm}"]).sum())
                my_ptok = int(pd.to_numeric(fin[f"prompt_tokens_{arm}"]).sum())
                check(f"{mode} {cat} {arm}: finished == independent == catalog", my_fin == r["finished"] == r["catalog"], [my_fin, r["finished"], r["catalog"]])
                check(f"{mode} {cat} {arm}: correct == independent == score header", my_corr == r["correct"] == r["header_correct"], [my_corr, r["correct"], r["header_correct"]])
                check(f"{mode} {cat} {arm}: finished == score header total", my_fin == r["header_total"], [my_fin, r["header_total"]])
                check(f"{mode} {cat} {arm}: succeeded-run total_tokens == independent", my_tok == r["total_tokens_finished"], [my_tok, r["total_tokens_finished"]])
                check(f"{mode} {cat} {arm}: succeeded-run prompt_tokens == independent", my_ptok == r["prompt_tokens_finished"], [my_ptok, r["prompt_tokens_finished"]])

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

    piv = df.pivot_table(index="case_id", columns="thinking_mode", values="x_cue_present", aggfunc="first")
    check("x_cue_present identical in on and off for all 3,127 scoring ids", bool((piv["on"] == piv["off"]).all()))
    check("zero prerequisite rows in per_case_accuracy_tokens.csv", not bool(df["case_id"].str.contains("prereq", case=False).any()))

    for csv_p in sorted(RAW_DATA_DIR.glob("*.csv")):
        d_c = pd.read_csv(csv_p)
        if "official_settlement" in d_c.columns:
            vals = set(str(v).lower() for v in d_c["official_settlement"].unique())
            check(f"{csv_p.name}: official_settlement false", vals == {"false"}, sorted(vals))

    n_fail = sum(1 for c in checks if not c["pass"])
    if n_fail != 0:
        bad = [c for c in checks if not c["pass"]]
        raise SystemExit(f"Verification failed ({n_fail} failures): {bad[:5]}")

    verify_res = {
        "official_settlement": False,
        "not_official": True,
        "not_ready": True,
        "checks_total": len(checks),
        "checks_failed": n_fail,
        "checks": checks,
    }
    (RAW_DATA_DIR / "verify_result.json").write_text(
        json.dumps(verify_res, indent=1, default=str) + "\n", encoding="utf-8"
    )

    # raw-data/packet_manifest.json
    manifest_files = []
    tracked_names = sorted(p.name for p in RAW_DATA_DIR.glob("*.csv")) + ["dashboard_data.json", "verify_result.json"]
    for fn in tracked_names:
        p = RAW_DATA_DIR / fn
        manifest_files.append({
            "path": f"raw-data/{fn}",
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
        })
    manifest = {
        "packet": "consolidated-2026-12-11-recovered-succeeded-tokens-2026-12-12",
        "official_settlement": False,
        "status": "unofficial; not READY (post-retry 0 unfinished + succeeded-run tokens only + length-prefixed SHA-256 PRNG)",
        "thinking_modes": ["on", "off"],
        "canonical_per_case_csv": "raw-data/per_case_accuracy_tokens.csv",
        "canonical_per_case_csv_sha256": csv_sha,
        "archived_intermediaries_reference_branch": "agy/reference-mixed-token-intermediaries-2026-12-12",
        "sources_read_only": [
            "/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830",
            "/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226",
            "studies/consolidated-2026-12-11/retry-score-2026-12-11/inputs/retry39-live",
            "studies/consolidated-2026-12-11/retry-score-2026-12-11/eval-out",
        ],
        "verifier": f"raw-data/verify_result.json ({len(checks)} checks, {n_fail} failed)",
        "git_pushed": False,
        "files": manifest_files,
    }
    (RAW_DATA_DIR / "packet_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Refreshed raw-data/ derived tables (acc={n_acc}, tok={n_tok}, checks={len(checks)}, failed={n_fail})")


if __name__ == "__main__":
    main()
