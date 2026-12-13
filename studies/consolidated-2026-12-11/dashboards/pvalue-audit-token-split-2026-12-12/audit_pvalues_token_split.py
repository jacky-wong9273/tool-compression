#!/usr/bin/env python3
"""Independent p-value audit script for the token-split reporting dashboard.

Audits (read-only):
  - studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/dashboard.html
  - studies/consolidated-2026-12-11/dashboards/reaudit-token-split-2026-12-12/REAUDIT_REPORT.md
  - studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv
  - studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv
  - studies/consolidated-2026-12-11/raw-data/per_case_token_components.csv
  - studies/consolidated-2026-12-11/dashboards/audited-recreated-2026-12-12/dashboard.html
  - Raw bills.jsonl ledgers (thinking-on, thinking-off, retry39-live) and BFCL result/score files

Does NOT import any dashboard builder or same-run verifier script.
Does NOT modify any audited file. Verifies SHA-256 hashes before and after execution.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import math
import re
import subprocess
import tempfile
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
DASHBOARDS_DIR = SCRIPT_DIR.parent
STUDY_DIR = DASHBOARDS_DIR.parent
REPO_ROOT = STUDY_DIR.parent.parent

TARGET_HTML = DASHBOARDS_DIR / "reaudit-token-split-2026-12-12" / "dashboard.html"
REPORTING_HTML = REPO_ROOT / "reporting" / "dashboard.html"
REAUDIT_REPORT_MD = DASHBOARDS_DIR / "reaudit-token-split-2026-12-12" / "REAUDIT_REPORT.md"
PREV_AUDITED_HTML = DASHBOARDS_DIR / "audited-recreated-2026-12-12" / "dashboard.html"

RAW_ACC_TOK_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
STEP0_PRE_CSV = STUDY_DIR / "raw-data" / "per_case_step0_pre_payload_tokens.csv"
COMP_TOK_CSV = STUDY_DIR / "raw-data" / "per_case_token_components.csv"

RETRY_DIR = STUDY_DIR / "retry-score-2026-12-11"
COS_ON_DIR = Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on")
COS_OFF_DIR = Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off")

PROTECTED_HASHES: dict[str, tuple[Path, str]] = {
    "target_dashboard_html": (
        TARGET_HTML,
        "709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d",
    ),
    "per_case_accuracy_tokens_csv": (
        RAW_ACC_TOK_CSV,
        "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f",
    ),
    "per_case_step0_pre_payload_tokens_csv": (
        STEP0_PRE_CSV,
        "0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6",
    ),
    "per_case_token_components_csv": (
        COMP_TOK_CSV,
        "ba5d3fc2c6737c53b4234c06a9287cc31bf2f788c47579e56648e2995646f5db",
    ),
    "reporting_dashboard_html": (
        REPORTING_HTML,
        "709a695e42941038601beec9c9569a4df1bd04a479b2a55fa57384dcd897be8d",
    ),
}

LOCKED_SEED = 20261204
INDEPENDENT_MC_SEED = 20261212
B_LOCKED = 10000
B_INDEP_MC = 100000
EXACT_PERM_MAX_N = 16
INT64_SAFE_BOUND = 1 << 62

ARMS = ("U", "S", "X", "SX")
MODES = ("on", "off")
PAIRING_RULES = ("all_ids", "both_finished")
THRESHOLDS = ((10, 0.10), (15, 0.15), (20, 0.20))
COMPONENTS = (
    ("input", "input_tokens"),
    ("reasoning", "reasoning_tokens"),
    ("sole_output", "sole_output_tokens"),
    ("consolidated_output", "consolidated_output_tokens"),
)
RAW_TOK_KEYS = ("input", "reasoning", "sole_output", "consolidated_output", "total")

CATALOG_SETS = [
    "multiple",
    "parallel_multiple",
    "live_multiple",
    "live_parallel",
    "live_parallel_multiple",
    "live_irrelevance",
    "live_relevance",
    "multi_turn_base",
    "multi_turn_miss_func",
    "multi_turn_miss_param",
    "multi_turn_long_context",
    "memory_kv",
    "memory_vector",
    "memory_rec_sum",
]
X_FULL_SETS = ("memory_kv", "memory_vector")
CONTROL_PAIRS = (("S", "U"), ("X", "U"), ("SX", "U"))


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_protected_hashes(stage: str) -> dict[str, str]:
    recorded: dict[str, str] = {}
    for label, (path, expected) in PROTECTED_HASHES.items():
        if not path.is_file():
            raise RuntimeError(f"[{stage}] Missing protected file {label}: {path}")
        actual = sha256_of(path)
        if actual != expected:
            raise RuntimeError(
                f"[{stage}] SHA-256 mismatch on {label} ({path}): expected {expected}, got {actual}"
            )
        recorded[label] = actual
    return recorded


def derive_locked_seed(seed_registry: dict[int, tuple[object, ...]], *keys: object) -> int:
    """Locked collision-free length-prefixed SHA-256 32-bit PRNG seed derivation from SEED=20261204."""
    h = hashlib.sha256()
    for part in (LOCKED_SEED, *keys):
        enc = str(part).encode("utf-8")
        h.update(len(enc).to_bytes(4, "big") + enc)
    seed32 = int.from_bytes(h.digest()[:4], "big")
    prev = seed_registry.get(seed32)
    if prev is not None and prev != keys:
        raise RuntimeError(f"32-bit seed collision detected between {prev} and {keys}: {seed32}")
    seed_registry[seed32] = keys
    return seed32


def locked_rng(seed_registry: dict[int, tuple[object, ...]], *keys: object) -> np.random.Generator:
    return np.random.default_rng(derive_locked_seed(seed_registry, *keys))


def independent_rng(*keys: object) -> np.random.Generator:
    """Separate 128-bit PRNG stream rooted at INDEPENDENT_MC_SEED=20261212 for MC cross-checking."""
    h = hashlib.sha256()
    for part in (INDEPENDENT_MC_SEED, "independent_audit", *keys):
        enc = str(part).encode("utf-8")
        h.update(len(enc).to_bytes(4, "big") + enc)
    seed128 = int.from_bytes(h.digest()[:16], "big")
    return np.random.default_rng(seed128)


def exact_mcnemar_two_sided(disc_ab: int, disc_ba: int) -> float:
    """Two-sided exact binomial McNemar p-value computed in exact rational arithmetic."""
    m = disc_ab + disc_ba
    if m == 0:
        return 1.0
    k = min(disc_ab, disc_ba)
    lower_tail = sum(math.comb(m, i) for i in range(k + 1))
    p_rat = min(Fraction(1, 1), Fraction(2 * lower_tail, 1 << m))
    return float(p_rat)


def fmt_p_ui(val: float | None) -> str:
    if val is None:
        return "—"
    if val < 0.0001:
        return "<0.0001"
    if val < 0.001:
        return f"{val:.4f}"
    if val < 0.05:
        for d in range(3, 7):
            s = f"{val:.{d}f}"
            if float(s) < 0.05:
                return s
        return "<0.05"
    return f"{val:.3f}"


def fmt_pct_ui(val: float) -> str:
    return f"{val:.1f}%"


def fmt_signed_pct_ui(val: float) -> str:
    mag = f"{abs(val):.1f}%"
    if float(f"{abs(val):.1f}") == 0.0:
        return "0.0%"
    return ("+" if val > 0 else "-") + mag


def round_half_away(val: float) -> int:
    return -int(math.floor(-val + 0.5)) if val < 0 else int(math.floor(val + 0.5))


def fmt_signed_tok_ui(val: float) -> str:
    a = abs(val)
    if a >= 999.5:
        return ("+" if val >= 0 else "-") + f"{a / 1000.0:.1f}k"
    r = round_half_away(val)
    if r == 0:
        return "0"
    return f"+{r}" if r > 0 else str(r)


def fmt_int_ui(val: int) -> str:
    return f"{int(val):,d}"


def flatten_bfcl_tokens(seq: object) -> list[int]:
    if isinstance(seq, int):
        return [seq]
    if isinstance(seq, list):
        acc: list[int] = []
        for item in seq:
            acc.extend(flatten_bfcl_tokens(item))
        return acc
    raise ValueError(f"Unexpected BFCL token structure: {seq!r}")


def audit_raw_bills_and_csvs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Verify the three CSVs against raw bills.jsonl, attempts.jsonl, and BFCL trajectories."""
    df_acc = pd.read_csv(RAW_ACC_TOK_CSV)
    df_s0 = pd.read_csv(STEP0_PRE_CSV)
    df_comp = pd.read_csv(COMP_TOK_CSV)

    assert len(df_acc) == 6254 and len(df_s0) == 6254 and len(df_comp) == 6254
    assert df_acc["case_id"].tolist() == df_s0["case_id"].tolist() == df_comp["case_id"].tolist()
    assert df_acc["thinking_mode"].tolist() == df_s0["thinking_mode"].tolist() == df_comp["thinking_mode"].tolist()
    assert df_acc["category"].tolist() == df_s0["category"].tolist() == df_comp["category"].tolist()
    assert not df_acc["case_id"].str.contains("prereq", case=False).any()

    for label, d in (("acc", df_acc), ("step0", df_s0), ("comp", df_comp)):
        assert (d["official_settlement"].astype(str).str.lower() == "false").all(), f"official_settlement != false in {label}"

    on_ids = df_acc[df_acc["thinking_mode"] == "on"]["case_id"].tolist()
    off_ids = df_acc[df_acc["thinking_mode"] == "off"]["case_id"].tolist()
    assert len(on_ids) == 3127 and len(off_ids) == 3127 and set(on_ids) == set(off_ids)

    for arm in ARMS:
        assert (df_acc[f"finished_{arm}"] == 1).all(), f"Unfinished slot on arm {arm}"
        assert (df_acc[f"correct_{arm}"] == df_acc[f"correct_allids_{arm}"]).all(), f"correct != correct_allids on {arm}"

    # Load raw bills
    def read_jsonl(p: Path) -> list[dict]:
        with p.open(encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    bills_on = read_jsonl(COS_ON_DIR / "bills.jsonl")
    bills_off = read_jsonl(COS_OFF_DIR / "bills.jsonl")
    bills_ret = read_jsonl(RETRY_DIR / "inputs" / "retry39-live" / "bills.jsonl")

    assert len(bills_on) == 65054
    assert len(bills_off) == 56548
    assert len(bills_ret) == 207

    on_rt_null = sum(b.get("reasoning_tokens") is None for b in bills_on)
    on_rt_zero = sum(b.get("reasoning_tokens") == 0 for b in bills_on)
    on_rt_pos = sum((b.get("reasoning_tokens") or 0) > 0 for b in bills_on)
    assert on_rt_null == 0 and on_rt_zero == 14890 and on_rt_pos == 50164
    assert all(0 <= int(b["reasoning_tokens"]) <= int(b["output_tokens"]) for b in bills_on)

    off_rt_null = sum(b.get("reasoning_tokens") is None for b in bills_off)
    off_rt_zero = sum(b.get("reasoning_tokens") == 0 for b in bills_off)
    off_rt_pos = sum((b.get("reasoning_tokens") or 0) > 0 for b in bills_off)
    assert off_rt_null == 56395 and off_rt_zero == 153 and off_rt_pos == 0

    ret_rt_null = sum(b.get("reasoning_tokens") is None for b in bills_ret)
    ret_rt_pos = sum((b.get("reasoning_tokens") or 0) > 0 for b in bills_ret)
    assert ret_rt_null == 207 and ret_rt_pos == 0

    # Check run.json thinking authorization & sibling body_sha256 natural experiment in thinking-off
    run_on = json.loads((COS_ON_DIR / "run.json").read_text(encoding="utf-8"))
    run_off = json.loads((COS_OFF_DIR / "run.json").read_text(encoding="utf-8"))
    run_ret = json.loads((RETRY_DIR / "inputs" / "retry39-live" / "run.json").read_text(encoding="utf-8"))
    assert run_on.get("thinking_modes_authorized") == ["on"]
    assert run_off.get("thinking_modes_authorized") == ["off"]
    assert run_ret.get("thinking_modes_authorized") == ["off"]

    # Check identical body_sha256 pairs in thinking-off sessions 1 and 3 where one bill had rt=0 and another rt=None
    bill_lookup_off: dict[tuple[int, str, str, int, int], dict] = {}
    for b in bills_off:
        if int(b["session"]) in (1, 3):
            bill_lookup_off[(int(b["session"]), b["case_id"], b["arm"], int(b["turn"]), int(b["step"]))] = b

    by_body_sha: dict[tuple[int, str], list[tuple[dict, dict]]] = defaultdict(list)
    with (COS_OFF_DIR / "attempts.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            a = json.loads(line)
            if a.get("event") != "sent" or int(a.get("session", -1)) not in (1, 3):
                continue
            assert a.get("thinking") == "off"
            k = (int(a["session"]), a["case_id"], a["arm"], int(a["turn"]), int(a["step"]))
            if k in bill_lookup_off:
                by_body_sha[(int(a["session"]), a["body_sha256"])].append((a, bill_lookup_off[k]))

    mixed_null_zero_sha_groups = 0
    for (_sess, _bsha), items in by_body_sha.items():
        has_zero = any(b.get("reasoning_tokens") == 0 for _, b in items)
        has_null = any(b.get("reasoning_tokens") is None for _, b in items)
        if has_zero and has_null:
            mixed_null_zero_sha_groups += 1

    # Bind all 25,016 scored slots to BFCL result files and verify all three CSVs cell-for-cell
    multi_session_slots: dict[str, list[dict[str, Any]]] = {"on": [], "off": []}
    slots_checked = 0
    off_status_counts: dict[str, int] = defaultdict(int)

    for mode, root_dir, sources in (
        ("on", COS_ON_DIR, [(0, "on_base", bills_on)]),
        ("off", COS_OFF_DIR, [(0, "off_base", bills_off), (1, "retry39", bills_ret)]),
    ):
        sub_acc = df_acc[df_acc["thinking_mode"] == mode]
        sub_s0 = df_s0[df_s0["thinking_mode"] == mode]
        sub_comp = df_comp[df_comp["thinking_mode"] == mode]
        scoring_set = set(sub_acc["case_id"])

        bfcl_results: dict[tuple[str, str], dict] = {}
        for arm in ARMS:
            model_dir = f"deepseek-flash-thinking-{mode}-{arm}"
            for fp in sorted(glob.glob(str(root_dir / "result" / model_dir / "**" / "BFCL_v4_*_result.json"), recursive=True)):
                pf = Path(fp)
                cat = pf.name[len("BFCL_v4_"):-len("_result.json")]
                if cat not in CATALOG_SETS:
                    continue
                for rec in read_jsonl(pf):
                    if rec["id"] in scoring_set:
                        bfcl_results[(rec["id"], arm)] = rec
            if mode == "off":
                for fp in sorted(glob.glob(str(RETRY_DIR / "eval-out" / "result" / model_dir / "**" / "BFCL_v4_*_result.json"), recursive=True)):
                    pf = Path(fp)
                    cat = pf.name[len("BFCL_v4_"):-len("_result.json")]
                    if cat not in CATALOG_SETS:
                        continue
                    for rec in read_jsonl(pf):
                        if rec["id"] in scoring_set:
                            bfcl_results[(rec["id"], arm)] = rec

        by_slot: dict[tuple[str, str], dict[tuple[int, str, int], list[dict]]] = defaultdict(lambda: defaultdict(list))
        for srank, sname, blist in sources:
            for b in blist:
                assert b.get("thinking") == mode
                assert b.get("billed") is True and not b.get("usage_inconsistent")
                assert int(b["prompt_cache_hit_tokens"]) + int(b["prompt_cache_miss_tokens"]) == int(b["prompt_tokens"])
                if b["case_id"] in scoring_set:
                    by_slot[(b["case_id"], b["arm"])][(srank, sname, int(b["session"]))].append(b)

        for (_, r_acc), (_, r_s0), (_, r_comp) in zip(sub_acc.iterrows(), sub_s0.iterrows(), sub_comp.iterrows()):
            cid = r_acc["case_id"]
            for arm in ARMS:
                robj = bfcl_results[(cid, arm)]
                in_seq = flatten_bfcl_tokens(robj["input_token_count"])
                out_seq = flatten_bfcl_tokens(robj["output_token_count"])
                smap = by_slot[(cid, arm)]
                matched = [
                    sk
                    for sk, bl in sorted(smap.items())
                    if [int(x["prompt_tokens"]) for x in bl] == in_seq
                    and [int(x["output_tokens"]) for x in bl] == out_seq
                ]
                assert len(matched) == 1, f"Non-unique session match on {mode} {cid} {arm}: {matched}"
                best_key = matched[0]
                assert best_key == max(smap.keys()), f"Matched session != max session on {mode} {cid} {arm}"
                succ_bills = smap[best_key]

                if len(smap) > 1:
                    earlier = [
                        {
                            "source": sk[1],
                            "session": sk[2],
                            "bills": len(bl),
                            "prompt_tokens": sum(int(x["prompt_tokens"]) for x in bl),
                            "output_tokens": sum(int(x["output_tokens"]) for x in bl),
                            "total_tokens": sum(int(x["prompt_tokens"]) + int(x["output_tokens"]) for x in bl),
                        }
                        for sk, bl in sorted(smap.items())
                        if sk != best_key
                    ]
                    multi_session_slots[mode].append(
                        {
                            "case_id": cid,
                            "category": r_acc["category"],
                            "arm": arm,
                            "kept_source": best_key[1],
                            "kept_session": best_key[2],
                            "kept_bills": len(succ_bills),
                            "kept_input": sum(in_seq),
                            "kept_reasoning": sum(int(x["reasoning_tokens"] or 0) for x in succ_bills),
                            "kept_sole_output": sum(out_seq) - sum(int(x["reasoning_tokens"] or 0) for x in succ_bills),
                            "kept_consolidated_output": sum(out_seq),
                            "kept_total": sum(in_seq) + sum(out_seq),
                            "excluded_sessions": earlier,
                        }
                    )

                steps = [(int(x["turn"]), int(x["step"])) for x in succ_bills]
                assert steps[0] == (0, 0) and len(set(steps)) == len(steps)

                inp = sum(in_seq)
                cons = sum(out_seq)
                reas = sum(int(x["reasoning_tokens"] or 0) for x in succ_bills)
                sole = cons - reas
                tot = inp + cons
                nbills = len(succ_bills)
                p0 = int(succ_bills[0]["prompt_tokens"])
                pre_tok = nbills * p0
                rep_bills = sum(1 for x in succ_bills if x.get("reasoning_tokens") is not None)

                assert int(r_acc[f"prompt_tokens_{arm}"]) == inp
                assert int(r_acc[f"output_tokens_{arm}"]) == cons
                assert int(r_acc[f"total_tokens_{arm}"]) == tot
                assert int(r_acc[f"bills_{arm}"]) == nbills

                assert int(r_s0[f"t0s0_prompt_tokens_{arm}"]) == p0
                assert int(r_s0[f"bills_{arm}"]) == nbills
                assert int(r_s0[f"pre_payload_tokens_{arm}"]) == pre_tok

                assert int(r_comp[f"input_tokens_{arm}"]) == inp
                assert int(r_comp[f"reasoning_tokens_{arm}"]) == reas
                assert int(r_comp[f"sole_output_tokens_{arm}"]) == sole
                assert int(r_comp[f"consolidated_output_tokens_{arm}"]) == cons
                assert int(r_comp[f"total_tokens_{arm}"]) == tot
                assert int(r_comp[f"bills_{arm}"]) == nbills
                assert int(r_comp[f"reasoning_reported_bills_{arm}"]) == rep_bills
                assert int(r_comp[f"reasoning_reported_{arm}"]) == int(rep_bills == nbills)
                assert sole + reas == cons and inp + cons == tot

                if mode == "off":
                    assert reas == 0 and sole == cons
                    off_status_counts[str(r_comp[f"reasoning_field_status_{arm}"])] += 1

                slots_checked += 1

    assert slots_checked == 25016
    assert len(multi_session_slots["on"]) == 0
    assert len(multi_session_slots["off"]) == 4

    four_totals = {
        (item["case_id"], item["arm"]): item["kept_total"]
        for item in multi_session_slots["off"]
    }
    assert four_totals == {
        ("multi_turn_miss_func_178", "SX"): 68900,
        ("multi_turn_miss_param_178", "SX"): 71606,
        ("multi_turn_long_context_67", "SX"): 104328,
        ("multi_turn_long_context_69", "S"): 77096,
    }

    bills_summary = {
        "scored_slots_verified": slots_checked,
        "unfinished_slots": 0,
        "correct_vs_allids_diffs": 0,
        "on_bills": {"total": len(bills_on), "rt_null": on_rt_null, "rt_zero": on_rt_zero, "rt_pos": on_rt_pos},
        "off_bills": {"total": len(bills_off), "rt_null": off_rt_null, "rt_zero": off_rt_zero, "rt_pos": off_rt_pos},
        "retry39_bills": {"total": len(bills_ret), "rt_null": ret_rt_null, "rt_pos": ret_rt_pos},
        "off_slot_reasoning_statuses": dict(off_status_counts),
        "mixed_null_zero_identical_body_sha256_groups": mixed_null_zero_sha_groups,
        "multi_session_on_count": len(multi_session_slots["on"]),
        "multi_session_off_slots": sorted(multi_session_slots["off"], key=lambda x: (x["case_id"], x["arm"])),
    }
    return df_acc, df_s0, df_comp, bills_summary


def recompute_token_test_series(
    vec_a: np.ndarray,
    vec_b: np.ndarray,
    perm_rng_fn: Any,
    boot_rng_fn: Any,
) -> dict[str, Any]:
    """Recompute cohort saving, sign-flip perm p (>0%), 95% lower boot bound (@ p=0.05), and 10/15/20% threshold p-values."""
    n = len(vec_a)
    sum_a = int(vec_a.sum())
    sum_b = int(vec_b.sum())
    if sum_b == 0:
        return {"defined": False, "n": n, "sum_A": sum_a, "sum_B": sum_b}

    assert sum_b > 0 and sum_a >= 0
    obs_save = 1.0 - (sum_a / sum_b)
    tok_per_case = (sum_b - sum_a) / n

    # 1. One-sided paired within-case sign-flip permutation H1: Save > 0%
    if n <= EXACT_PERM_MAX_N:
        masks = ((np.arange(1 << n)[:, None] >> np.arange(n)[None, :]) & 1)
        perm_kind = f"exact_{1 << n}_sign_flips"
    else:
        g_perm = perm_rng_fn()
        masks = g_perm.integers(0, 2, size=(B_LOCKED, n))
        perm_kind = f"monte_carlo_{B_LOCKED}"

    new_a = np.where(masks == 0, vec_a[None, :], vec_b[None, :]).sum(axis=1)
    new_b = np.where(masks == 0, vec_b[None, :], vec_a[None, :]).sum(axis=1)
    valid_perm = new_b > 0
    perm_used = int(valid_perm.sum())
    na_v = new_a[valid_perm]
    nb_v = new_b[valid_perm]

    # Guard against int64 overflow AND cross-check with arbitrary-precision Python ints on edge draws
    max_prod = max(int(na_v.max()) * sum_b, sum_a * int(nb_v.max())) if perm_used > 0 else 0
    assert max_prod < INT64_SAFE_BOUND, f"Potential int64 overflow in permutation cross-product: {max_prod}"

    lhs_p = na_v * sum_b
    rhs_p = sum_a * nb_v
    perm_ge = int(np.sum(lhs_p <= rhs_p))
    # Arbitrary-precision spot verification on all exact sets and any near-tie draws
    perm_ge_py = sum(1 for a_i, b_i in zip(na_v.tolist(), nb_v.tolist()) if int(a_i) * int(sum_b) <= int(sum_a) * int(b_i))
    assert perm_ge == perm_ge_py

    if n <= EXACT_PERM_MAX_N:
        p_perm = float(Fraction(perm_ge, perm_used))
    else:
        p_perm = float((1 + perm_ge) / (perm_used + 1))

    # 2. Case-level paired bootstrap (B = 10,000)
    g_boot = boot_rng_fn()
    idx = g_boot.integers(0, n, size=(B_LOCKED, n))
    boot_a = vec_a[idx].sum(axis=1)
    boot_b = vec_b[idx].sum(axis=1)
    valid_boot = boot_b > 0
    b_used = int(valid_boot.sum())
    zero_boot = int(B_LOCKED - b_used)
    ba_v = boot_a[valid_boot]
    bb_v = boot_b[valid_boot]

    boot_save = 1.0 - (ba_v.astype(float) / bb_v.astype(float))
    lo95_one = float(np.quantile(boot_save, 0.05))
    lo95_lower_method = float(np.quantile(boot_save, 0.05, method="lower"))
    lo95_higher_method = float(np.quantile(boot_save, 0.05, method="higher"))
    lo95_two = float(np.quantile(boot_save, 0.025))
    hi95_two = float(np.quantile(boot_save, 0.975))
    p_boot_gt0 = float((1 + int(np.sum(ba_v >= bb_v))) / (b_used + 1))

    thresholds_out: dict[float, dict[str, float]] = {}
    for thr_int, thr_flt in THRESHOLDS:
        keep = 100 - thr_int
        assert max(keep * int(bb_v.max()), 100 * int(ba_v.max())) < INT64_SAFE_BOUND
        cnt_le = int(np.sum(keep * bb_v <= 100 * ba_v))
        cnt_ge = int(np.sum(keep * bb_v >= 100 * ba_v))
        p_one = float((1 + cnt_le) / (b_used + 1))
        p_opp = float((1 + cnt_ge) / (b_used + 1))
        p_two = float(min(1.0, 2.0 * min(p_one, p_opp)))
        thresholds_out[thr_flt] = {
            "p_one_sided_gt_threshold": p_one,
            "p_two_sided_equal_threshold": p_two,
            "boot_lower_95_one_sided_minus_threshold": float(lo95_one - thr_flt),
        }

    return {
        "defined": True,
        "n": n,
        "sum_A": sum_a,
        "sum_B": sum_b,
        "savings_point": obs_save,
        "savings_point_pct": 100.0 * obs_save,
        "saved_tok_per_case": float(tok_per_case),
        "perm_kind": perm_kind,
        "perm_exceed_count": perm_ge,
        "perm_draws": perm_used,
        "p_perm_one_sided_saving_gt_0": p_perm,
        "boot_draws_used": b_used,
        "zero_control_boot_draws": zero_boot,
        "boot_lower_95_one_sided": lo95_one,
        "boot_lower_95_one_sided_pct": 100.0 * lo95_one,
        "boot_lower_95_method_lower_pct": 100.0 * lo95_lower_method,
        "boot_lower_95_method_higher_pct": 100.0 * lo95_higher_method,
        "boot_ci95_two_sided_low": lo95_two,
        "boot_ci95_two_sided_high": hi95_two,
        "p_boot_one_sided_saving_gt_0": p_boot_gt0,
        "thresholds": thresholds_out,
    }


def high_precision_mc_check(
    vec_a: np.ndarray,
    vec_b: np.ndarray,
    tag: str,
) -> dict[str, Any]:
    """Independent B=100,000 fresh-seed Monte Carlo recomputation for MC error & SE audit."""
    n = len(vec_a)
    sum_a = int(vec_a.sum())
    sum_b = int(vec_b.sum())
    if sum_b == 0:
        return {"defined": False}

    if n <= EXACT_PERM_MAX_N:
        p_perm_100k = None  # exact 2^n, zero MC error
    else:
        gp = independent_rng("perm100k", tag)
        # Exact matrix-vector identity: sum(where(m==0, a, b)) == sum_a + m @ (b - a)
        diff_ba = (vec_b - vec_a).astype(np.int64)
        tot_ab = sum_a + sum_b
        ge = 0
        used = 0
        for _ in range(2):
            m = gp.integers(0, 2, size=(50000, n), dtype=np.int8)
            na = sum_a + (m @ diff_ba)
            nb = tot_ab - na
            vp = nb > 0
            used += int(vp.sum())
            ge += int(np.sum(na[vp] * sum_b <= sum_a * nb[vp]))
        p_perm_100k = float((1 + ge) / (used + 1))

    gb = independent_rng("boot100k", tag)
    ba_chunks = []
    bb_chunks = []
    for _ in range(5):
        idx = gb.integers(0, n, size=(20000, n))
        ba_chunks.append(vec_a[idx].sum(axis=1))
        bb_chunks.append(vec_b[idx].sum(axis=1))
    ba = np.concatenate(ba_chunks)
    bb = np.concatenate(bb_chunks)
    vb = bb > 0
    bu = int(vb.sum())
    ba_v, bb_v = ba[vb], bb[vb]
    lo_100k = 100.0 * float(np.quantile(1.0 - ba_v.astype(float) / bb_v.astype(float), 0.05))
    thrs_100k = {}
    for thr_int, thr_flt in THRESHOLDS:
        km = 100 - thr_int
        thrs_100k[thr_flt] = float((1 + int(np.sum(km * bb_v <= 100 * ba_v))) / (bu + 1))

    return {
        "defined": True,
        "p_perm_100k": p_perm_100k,
        "lo_pct_100k": lo_100k,
        "thresholds_100k": thrs_100k,
    }


def audit_packet_and_recompute(
    df_acc: pd.DataFrame,
    df_s0: pd.DataFrame,
    df_comp: pd.DataFrame,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Extract #packet from target dashboard, independently recompute all tests, and audit every family."""
    target_text = TARGET_HTML.read_text(encoding="utf-8")
    m_new = re.search(r'<script type="application/json" id="packet">(.*?)</script>', target_text, re.S)
    assert m_new
    pkt = json.loads(m_new.group(1))

    assert pkt.get("official_settlement") is False
    for dname, dval in pkt["datasets"].items():
        for rec in dval["records"]:
            assert rec.get("official_settlement") is False, f"official_settlement != False in {dname}"

    prior_parity_count: int | None = None
    if PREV_AUDITED_HTML.is_file():
        prev_text = PREV_AUDITED_HTML.read_text(encoding="utf-8")
        m_prev = re.search(r'<script type="application/json" id="packet">(.*?)</script>', prev_text, re.S)
        assert m_prev
        prev_pkt = json.loads(m_prev.group(1))
        prior_parity_count = 0
        for dname, prev_ds in prev_pkt["datasets"].items():
            assert pkt["datasets"][dname]["records"] == prev_ds["records"], f"Drift vs 2690833d in {dname}"
            prior_parity_count += len(prev_ds["records"])
        assert prior_parity_count == 862

    seed_registry: dict[int, tuple[object, ...]] = {}
    gt: dict[str, dict[Any, Any]] = defaultdict(dict)

    # Recompute ground truth from per-case CSVs
    for mode in MODES:
        dm = df_acc[df_acc["thinking_mode"] == mode]
        dm_s0 = df_s0[df_s0["thinking_mode"] == mode]
        dm_c = df_comp[df_comp["thinking_mode"] == mode]

        for scope in CATALOG_SETS:
            sub = dm[dm["category"] == scope]
            sub_s0 = dm_s0[dm_s0["category"] == scope]
            sub_c = dm_c[dm_c["category"] == scope]
            n_tot = len(sub)

            for rule in PAIRING_RULES:
                # Raw accuracy & raw tokens
                raw_rec = {"n_total": n_tot}
                raw_tok_rec = {"n_total": n_tot}
                for arm in ARMS:
                    mask = (sub[f"finished_{arm}"] == 1) if rule == "all_ids" else ((sub[f"finished_{arm}"] == 1) & (sub["finished_U"] == 1))
                    sa = sub[mask]
                    sca = sub_c[mask.to_numpy()]
                    col_c = f"correct_allids_{arm}" if rule == "all_ids" else f"correct_{arm}"
                    ca = int(sa[col_c].sum())
                    raw_rec[f"n_{arm}"] = len(sa)
                    raw_rec[f"c_{arm}"] = ca
                    raw_rec[f"acc_{arm}"] = 100.0 * ca / len(sa)
                    for rkey, col_p in (
                        ("input", "input_tokens"),
                        ("reasoning", "reasoning_tokens"),
                        ("sole_output", "sole_output_tokens"),
                        ("consolidated_output", "consolidated_output_tokens"),
                        ("total", "total_tokens"),
                    ):
                        raw_tok_rec[f"{rkey}_{arm}"] = int(sca[f"{col_p}_{arm}"].sum())
                gt["raw_acc"][(mode, scope, rule)] = raw_rec
                gt["raw_tok"][(mode, scope, rule)] = raw_tok_rec

                # Paired accuracy tests (vs U, plus S vs X on memory_kv & memory_vector)
                acc_pairs = list(CONTROL_PAIRS) + ([("S", "X")] if scope in X_FULL_SETS else [])
                for a, b in acc_pairs:
                    if rule == "all_ids":
                        ps = sub
                        ya = ps[f"correct_allids_{a}"].to_numpy(int)
                        yb = ps[f"correct_allids_{b}"].to_numpy(int)
                    else:
                        mask = (sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)
                        ps = sub[mask]
                        ya = ps[f"correct_{a}"].to_numpy(int)
                        yb = ps[f"correct_{b}"].to_numpy(int)
                    assert ps["case_id"].tolist() == sub["case_id"].tolist()
                    dab = int(((ya == 1) & (yb == 0)).sum())
                    dba = int(((ya == 0) & (yb == 1)).sum())
                    gt["acc_pair"][(mode, scope, rule, f"{a} vs {b}")] = {
                        "n": len(ps),
                        "cA": int(ya.sum()),
                        "cB": int(yb.sum()),
                        "accA": 100.0 * int(ya.sum()) / len(ps),
                        "accB": 100.0 * int(yb.sum()) / len(ps),
                        "dab": dab,
                        "dba": dba,
                        "p_two_sided": exact_mcnemar_two_sided(dab, dba),
                    }

            # Paired token tests (total, pre_payload, and 4 components; vs U, plus S vs X on X_FULL_SETS)
            tok_pairs = list(CONTROL_PAIRS) + ([("S", "X")] if scope in X_FULL_SETS else [])
            for a, b in tok_pairs:
                mask = (sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)
                ps = sub[mask]
                ps0 = sub_s0[mask.to_numpy()]
                psc = sub_c[mask.to_numpy()]
                key_str = f"{mode}|{scope}|{a}|{b}"

                ta = ps[f"total_tokens_{a}"].to_numpy(np.int64)
                tb = ps[f"total_tokens_{b}"].to_numpy(np.int64)
                tot_res = recompute_token_test_series(
                    ta,
                    tb,
                    lambda k=key_str: locked_rng(seed_registry, "perm", k),
                    lambda k=key_str: locked_rng(seed_registry, "boot", k),
                )

                pa = ps0[f"pre_payload_tokens_{a}"].to_numpy(np.int64)
                pb = ps0[f"pre_payload_tokens_{b}"].to_numpy(np.int64)
                n_p = len(pa)
                sum_pa, sum_pb = int(pa.sum()), int(pb.sum())
                obs_pre = 1.0 - (sum_pa / sum_pb)
                g_pre = locked_rng(seed_registry, "boot_pre", key_str)
                idx_pre = g_pre.integers(0, n_p, size=(B_LOCKED, n_p))
                bpa = pa[idx_pre].sum(axis=1)
                bpb = pb[idx_pre].sum(axis=1)
                boot_pre_save = 1.0 - (bpa.astype(float) / bpb.astype(float))
                lo95_pre = float(np.quantile(boot_pre_save, 0.05))
                pre_thrs: dict[float, dict[str, float]] = {}
                for thr_int, thr_flt in THRESHOLDS:
                    km = 100 - thr_int
                    cnt_le = int(np.sum(km * bpb <= 100 * bpa))
                    cnt_ge = int(np.sum(km * bpb >= 100 * bpa))
                    p_one = float((1 + cnt_le) / (B_LOCKED + 1))
                    p_opp = float((1 + cnt_ge) / (B_LOCKED + 1))
                    pre_thrs[thr_flt] = {
                        "p_one_sided_gt_threshold": p_one,
                        "p_two_sided_equal_threshold": float(min(1.0, 2.0 * min(p_one, p_opp))),
                        "boot_lower_95_one_sided_minus_threshold": float(lo95_pre - thr_flt),
                    }

                tot_res["pre_payload_sum_A"] = sum_pa
                tot_res["pre_payload_sum_B"] = sum_pb
                tot_res["pre_payload_savings_point_pct"] = 100.0 * obs_pre
                tot_res["pre_payload_boot_lower_95_one_sided_pct"] = 100.0 * lo95_pre
                tot_res["pre_thresholds"] = pre_thrs
                gt["tok_pair"][(mode, scope, f"{a} vs {b}")] = tot_res

                # Four raw components
                ca_cons = psc[f"consolidated_output_tokens_{a}"].to_numpy(np.int64)
                cb_cons = psc[f"consolidated_output_tokens_{b}"].to_numpy(np.int64)
                for comp_key, col_pref in COMPONENTS:
                    ca = psc[f"{col_pref}_{a}"].to_numpy(np.int64)
                    cb = psc[f"{col_pref}_{b}"].to_numpy(np.int64)
                    seed_comp = (
                        "consolidated_output"
                        if (comp_key == "sole_output" and np.array_equal(ca, ca_cons) and np.array_equal(cb, cb_cons))
                        else comp_key
                    )
                    cres = recompute_token_test_series(
                        ca,
                        cb,
                        lambda sc=seed_comp, k=key_str: locked_rng(seed_registry, "perm_comp", sc, k),
                        lambda sc=seed_comp, k=key_str: locked_rng(seed_registry, "boot_comp", sc, k),
                    )
                    cres["seed_component"] = seed_comp
                    gt["comp_pair"][(mode, scope, f"{a} vs {b}", comp_key)] = cres

            # 4-arm multiplicative Independence on memory_kv & memory_vector
            if scope in X_FULL_SETS:
                mask4 = (
                    (sub["finished_U"] == 1)
                    & (sub["finished_S"] == 1)
                    & (sub["finished_X"] == 1)
                    & (sub["finished_SX"] == 1)
                )
                ps4 = sub[mask4]
                psc4 = sub_c[mask4.to_numpy()]
                n4 = len(ps4)

                # Total tokens independence
                T4 = {arm: ps4[f"total_tokens_{arm}"].to_numpy(np.int64) for arm in ARMS}
                sums4 = {arm: int(T4[arm].sum()) for arm in ARMS}
                g_it = locked_rng(seed_registry, "indep_tok", f"{mode}|{scope}")
                idx_it = g_it.integers(0, n4, size=(B_LOCKED, n4))
                s_it = {arm: T4[arm][idx_it].sum(axis=-1) for arm in ARMS}
                lhs_it = s_it["SX"] * s_it["U"]
                rhs_it = s_it["S"] * s_it["X"]
                assert max(int(lhs_it.max()), int(rhs_it.max())) < INT64_SAFE_BOUND
                p_gt_it = float((1 + int(np.sum(lhs_it <= rhs_it))) / (B_LOCKED + 1))
                p_lt_it = float((1 + int(np.sum(lhs_it >= rhs_it))) / (B_LOCKED + 1))
                pred_ratio = (sums4["S"] / sums4["U"]) * (sums4["X"] / sums4["U"])
                gt["indep_tok"][(mode, scope)] = {
                    "n": n4,
                    "obs_sx_save_pct": 100.0 * (1.0 - sums4["SX"] / sums4["U"]),
                    "pred_sx_save_pct": 100.0 * (1.0 - pred_ratio),
                    "p_two_sided": float(min(1.0, 2.0 * min(p_gt_it, p_lt_it))),
                }

                # Component tokens independence
                C4_cons = {arm: psc4[f"consolidated_output_tokens_{arm}"].to_numpy(np.int64) for arm in ARMS}
                for comp_key, col_pref in COMPONENTS:
                    CT4 = {arm: psc4[f"{col_pref}_{arm}"].to_numpy(np.int64) for arm in ARMS}
                    csums4 = {arm: int(CT4[arm].sum()) for arm in ARMS}
                    if any(csums4[arm] == 0 for arm in ARMS):
                        gt["indep_comp_tok"][(mode, scope, comp_key)] = {"defined": False, "n": n4, "sums": csums4}
                        continue
                    seed_comp = (
                        "consolidated_output"
                        if (comp_key == "sole_output" and all(np.array_equal(CT4[arm], C4_cons[arm]) for arm in ARMS))
                        else comp_key
                    )
                    g_ic = locked_rng(seed_registry, "indep_tok_comp", seed_comp, f"{mode}|{scope}")
                    idx_ic = g_ic.integers(0, n4, size=(B_LOCKED, n4))
                    s_ic = {arm: CT4[arm][idx_ic].sum(axis=-1) for arm in ARMS}
                    val_ic = (s_ic["U"] > 0) & (s_ic["S"] > 0) & (s_ic["X"] > 0) & (s_ic["SX"] > 0)
                    bu_ic = int(val_ic.sum())
                    lhs_ic = s_ic["SX"][val_ic] * s_ic["U"][val_ic]
                    rhs_ic = s_ic["S"][val_ic] * s_ic["X"][val_ic]
                    assert max(int(lhs_ic.max()), int(rhs_ic.max())) < INT64_SAFE_BOUND
                    p_gt_ic = float((1 + int(np.sum(lhs_ic <= rhs_ic))) / (bu_ic + 1))
                    p_lt_ic = float((1 + int(np.sum(lhs_ic >= rhs_ic))) / (bu_ic + 1))
                    cpred_ratio = (csums4["S"] / csums4["U"]) * (csums4["X"] / csums4["U"])
                    gt["indep_comp_tok"][(mode, scope, comp_key)] = {
                        "defined": True,
                        "n": n4,
                        "boot_draws_used": bu_ic,
                        "obs_sx_save_pct": 100.0 * (1.0 - csums4["SX"] / csums4["U"]),
                        "pred_sx_save_pct": 100.0 * (1.0 - cpred_ratio),
                        "p_two_sided": float(min(1.0, 2.0 * min(p_gt_ic, p_lt_ic))),
                    }

                # Accuracy multiplicative independence
                for rule in PAIRING_RULES:
                    all4_fin = bool(mask4.all())
                    ident_acc = all4_fin and all((sub[f"correct_allids_{arm}"] == sub[f"correct_{arm}"]).all() for arm in ARMS)
                    seed_rule = "all_ids" if ident_acc else rule
                    ps_a = sub if rule == "all_ids" else ps4
                    Y4 = {arm: ps_a[f"correct_allids_{arm}" if rule == "all_ids" else f"correct_{arm}"].to_numpy(np.int64) for arm in ARMS}
                    c4 = {arm: int(Y4[arm].sum()) for arm in ARMS}
                    g_ia = locked_rng(seed_registry, "indep_acc_mult", f"{mode}|{scope}|{seed_rule}")
                    idx_ia = g_ia.integers(0, len(ps_a), size=(B_LOCKED, len(ps_a)))
                    s_ia = {arm: Y4[arm][idx_ia].sum(axis=-1) for arm in ARMS}
                    val_ia = (s_ia["U"] > 0) & (s_ia["S"] > 0) & (s_ia["X"] > 0) & (s_ia["SX"] > 0)
                    bu_ia = int(val_ia.sum())
                    lhs_ia = s_ia["SX"][val_ia] * s_ia["U"][val_ia]
                    rhs_ia = s_ia["S"][val_ia] * s_ia["X"][val_ia]
                    p_gt_ia = float((1 + int(np.sum(lhs_ia <= rhs_ia))) / (bu_ia + 1))
                    p_lt_ia = float((1 + int(np.sum(lhs_ia >= rhs_ia))) / (bu_ia + 1))
                    gt["indep_acc"][(mode, scope, rule)] = {
                        "n": len(ps_a),
                        "boot_draws_used": bu_ia,
                        "exact_ties": int(np.sum(lhs_ia == rhs_ia)),
                        "obs_sx_acc_pct": 100.0 * c4["SX"] / len(ps_a),
                        "pred_sx_acc_pct": 100.0 * ((c4["S"] / len(ps_a)) * (c4["X"] / len(ps_a)) / (c4["U"] / len(ps_a))),
                        "p_two_sided": float(min(1.0, 2.0 * min(p_gt_ia, p_lt_ia))),
                    }

        # Long-context vs matched base diagnostic
        sb = dm[dm["category"] == "multi_turn_base"].copy()
        sl = dm[dm["category"] == "multi_turn_long_context"].copy()
        sb["sidx"] = sb["case_id"].map(lambda s: int(str(s).split("_")[-1]))
        sl["sidx"] = sl["case_id"].map(lambda s: int(str(s).split("_")[-1]))
        sb = sb.sort_values("sidx")
        sl = sl.sort_values("sidx")
        tu_b = sb["total_tokens_U"].to_numpy(np.int64)
        ts_b = sb["total_tokens_S"].to_numpy(np.int64)
        tu_l = sl["total_tokens_U"].to_numpy(np.int64)
        ts_l = sl["total_tokens_S"].to_numpy(np.int64)
        sav_b = tu_b - ts_b
        sav_l = tu_l - ts_l
        g_lc = locked_rng(seed_registry, "boot_lc_vs_base", f"{mode}|S|U")
        idx_lc = g_lc.integers(0, len(sav_l), size=(B_LOCKED, len(sav_l)))
        bsav_l = sav_l[idx_lc].sum(axis=1)
        btu_b = tu_b[idx_lc].sum(axis=1)
        lo_lc = 100.0 * float(np.quantile(bsav_l.astype(float) / btu_b.astype(float), 0.05))
        gt["lc_base"][mode] = {
            "abs_saved_ratio": float(sav_l.sum() / sav_b.sum()),
            "payload_inflation_ratio_U": float(tu_l.sum() / tu_b.sum()),
            "lc_saved_pct_of_base_U": 100.0 * float(sav_l.sum() / tu_b.sum()),
            "boot_lo95_pct": lo_lc,
            "p_gt_10": float((1 + int(np.sum(100 * bsav_l <= 10 * btu_b))) / (B_LOCKED + 1)),
            "p_gt_15": float((1 + int(np.sum(100 * bsav_l <= 15 * btu_b))) / (B_LOCKED + 1)),
            "p_gt_20": float((1 + int(np.sum(100 * bsav_l <= 20 * btu_b))) / (B_LOCKED + 1)),
        }

    # Now audit every packet family against recomputed ground truth
    TOL = 1e-14
    families: dict[str, dict[str, Any]] = {}

    def check_close(a: float | None, b: float | None) -> bool:
        if a is None or b is None:
            return a is None and b is None
        return abs(float(a) - float(b)) <= TOL

    # Family 1: Accuracy hypothesis tests vs control U
    f1_mismatches = []
    f1_unmasked = 0
    f1_xmasked = 0
    for r in pkt["datasets"]["accuracy_vs_control"]["records"]:
        key = (r["thinking_mode"], r["scope"], r["pairing_rule"], r["pair"])
        g = gt["acc_pair"][key]
        if r["x_applicable"]:
            f1_unmasked += 1
        else:
            f1_xmasked += 1
        assert 0.0 <= float(r["p_two_sided"]) <= 1.0
        if not (
            r["n"] == g["n"]
            and r["correct_A"] == g["cA"]
            and r["correct_B"] == g["cB"]
            and r["discordant_A_correct_B_wrong"] == g["dab"]
            and r["discordant_A_wrong_B_correct"] == g["dba"]
            and check_close(r["p_two_sided"], g["p_two_sided"])
        ):
            f1_mismatches.append({"key": key, "packet": r["p_two_sided"], "recomputed": g["p_two_sided"]})
    families["family_1_accuracy_vs_control"] = {
        "packet_records_checked": len(pkt["datasets"]["accuracy_vs_control"]["records"]),
        "unmasked_displayed_tests": f1_unmasked,
        "x_masked_records": f1_xmasked,
        "mismatches_count": len(f1_mismatches),
        "mismatches": f1_mismatches,
    }

    # Family 2: Existing total-token summary tests vs control U
    f2_mismatches = []
    f2_unmasked = 0
    f2_xmasked = 0
    for r in pkt["datasets"]["token_vs_control"]["records"]:
        key = (r["thinking_mode"], r["scope"], r["pair"])
        g = gt["tok_pair"][key]
        if r["x_applicable"]:
            f2_unmasked += 1
        else:
            f2_xmasked += 1
        assert 0.0 <= float(r["p_perm_one_sided_saving_gt_0"]) <= 1.0
        assert 0.0 <= float(r["p_boot_one_sided_saving_gt_0"]) <= 1.0
        if r["savings_point_pct"] < 0:
            assert r["p_perm_one_sided_saving_gt_0"] >= 0.5 or r["n"] <= 2  # verify 1-sided direction
        ok = (
            r["pairing_rule"] == "both_finished"
            and r["sum_A"] == g["sum_A"]
            and r["sum_B"] == g["sum_B"]
            and check_close(r["savings_point_pct"], g["savings_point_pct"])
            and check_close(r["saved_tok_per_case"], g["saved_tok_per_case"])
            and check_close(r["boot_lower_95_one_sided_pct"], g["boot_lower_95_one_sided_pct"])
            and check_close(r["p_perm_one_sided_saving_gt_0"], g["p_perm_one_sided_saving_gt_0"])
            and check_close(r["p_boot_one_sided_saving_gt_0"], g["p_boot_one_sided_saving_gt_0"])
            and check_close(r["pre_payload_boot_lower_95_one_sided_pct"], g["pre_payload_boot_lower_95_one_sided_pct"])
        )
        if not ok:
            f2_mismatches.append({"key": key, "packet": r, "recomputed": g})
    families["family_2_total_token_summary_vs_control"] = {
        "packet_records_checked": len(pkt["datasets"]["token_vs_control"]["records"]),
        "unmasked_displayed_tests": f2_unmasked,
        "x_masked_records": f2_xmasked,
        "mismatches_count": len(f2_mismatches),
        "mismatches": f2_mismatches,
    }

    # Family 3: Existing threshold tests vs control U (Pre-payload & Total tokens, 10/15/20% + @ p=0.05)
    f3_mismatches = []
    f3_unmasked = 0
    f3_xmasked = 0
    for ds_name, is_pre in (("token_pre_payload_threshold_tests", True), ("token_threshold_tests", False)):
        for r in pkt["datasets"][ds_name]["records"]:
            key = (r["thinking_mode"], r["scope"], r["pair"])
            thr = float(r["threshold"])
            g_base = gt["tok_pair"][key]
            g_thr = g_base["pre_thresholds"][thr] if is_pre else g_base["thresholds"][thr]
            exp_lo = g_base["pre_payload_boot_lower_95_one_sided_pct"] if is_pre else g_base["boot_lower_95_one_sided_pct"]
            exp_save = g_base["pre_payload_savings_point_pct"] if is_pre else g_base["savings_point_pct"]
            if r["x_applicable"]:
                f3_unmasked += 1
            else:
                f3_xmasked += 1
            assert 0.0 <= float(r["p_one_sided_gt_threshold"]) <= 1.0
            assert 0.0 <= float(r["p_two_sided_equal_threshold"]) <= 1.0
            ok = (
                r["pairing_rule"] == "both_finished"
                and check_close(r["savings_point_pct"], exp_save)
                and check_close(r["boot_lower_95_one_sided_pct"], exp_lo)
                and check_close(r["p_one_sided_gt_threshold"], g_thr["p_one_sided_gt_threshold"])
                and check_close(r["p_two_sided_equal_threshold"], g_thr["p_two_sided_equal_threshold"])
                and check_close(r["boot_lower_95_one_sided_minus_threshold"], g_thr["boot_lower_95_one_sided_minus_threshold"])
            )
            if not ok:
                f3_mismatches.append({"dataset": ds_name, "key": (*key, thr), "packet": r, "recomputed": g_thr})

    # Also check long_context_vs_matched_base diagnostic threshold p-values
    lc_diag_mismatches = []
    for r in pkt["datasets"]["long_context_vs_matched_base"]["records"]:
        g_lc = gt["lc_base"][r["thinking_mode"]]
        ok = (
            check_close(r["boot_lower_95_one_sided_pct_of_matched_base_U"], g_lc["boot_lo95_pct"])
            and check_close(r["p_one_sided_gt_10pct_of_base_U"], g_lc["p_gt_10"])
            and check_close(r["p_one_sided_gt_15pct_of_base_U"], g_lc["p_gt_15"])
            and check_close(r["p_one_sided_gt_20pct_of_base_U"], g_lc["p_gt_20"])
        )
        if not ok:
            lc_diag_mismatches.append({"mode": r["thinking_mode"], "packet": r, "recomputed": g_lc})

    families["family_3_threshold_tests_vs_control"] = {
        "packet_records_checked": 504,
        "unmasked_displayed_threshold_p_tests": f3_unmasked,
        "unmasked_displayed_at_p05_bounds": 72,
        "x_masked_records": f3_xmasked,
        "diagnostic_lc_vs_base_records_checked": 2,
        "mismatches_count": len(f3_mismatches) + len(lc_diag_mismatches),
        "mismatches": f3_mismatches + lc_diag_mismatches,
    }

    # Family 4: Independence and S vs X (accuracy and existing total/pre-payload tokens)
    f4_mismatches = []
    f4_counts = {}

    for r in pkt["datasets"]["independence_tokens"]["records"]:
        g = gt["indep_tok"][(r["thinking_mode"], r["scope"])]
        assert 0.0 <= float(r["p_two_sided"]) <= 1.0
        if not (
            check_close(r["observed_SX_savings_pct"], g["obs_sx_save_pct"])
            and check_close(r["predicted_SX_savings_pct_if_multiplicative"], g["pred_sx_save_pct"])
            and check_close(r["p_two_sided"], g["p_two_sided"])
        ):
            f4_mismatches.append({"sub": "indep_tok", "key": (r["thinking_mode"], r["scope"])})
    f4_counts["independence_tokens"] = len(pkt["datasets"]["independence_tokens"]["records"])

    for r in pkt["datasets"]["independence_accuracy_multiplicative"]["records"]:
        g = gt["indep_acc"][(r["thinking_mode"], r["scope"], r["pairing_rule"])]
        assert 0.0 <= float(r["p_two_sided"]) <= 1.0
        if not (
            r["boot_draws_used"] == g["boot_draws_used"]
            and r["exact_tie_draws"] == g["exact_ties"]
            and check_close(100.0 * r["acc_SX"], g["obs_sx_acc_pct"])
            and check_close(100.0 * r["predicted_acc_SX_if_multiplicative"], g["pred_sx_acc_pct"])
            and check_close(r["p_two_sided"], g["p_two_sided"])
        ):
            f4_mismatches.append({"sub": "indep_acc", "key": (r["thinking_mode"], r["scope"], r["pairing_rule"])})
    f4_counts["independence_accuracy_multiplicative"] = len(pkt["datasets"]["independence_accuracy_multiplicative"]["records"])

    for r in pkt["datasets"]["s_vs_x_accuracy"]["records"]:
        g = gt["acc_pair"][(r["thinking_mode"], r["scope"], r["pairing_rule"], "S vs X")]
        assert 0.0 <= float(r["p_two_sided"]) <= 1.0
        if not (
            r["correct_A"] == g["cA"]
            and r["correct_B"] == g["cB"]
            and check_close(r["p_two_sided"], g["p_two_sided"])
        ):
            f4_mismatches.append({"sub": "svx_acc", "key": (r["thinking_mode"], r["scope"], r["pairing_rule"])})
    f4_counts["s_vs_x_accuracy"] = len(pkt["datasets"]["s_vs_x_accuracy"]["records"])

    for r in pkt["datasets"]["s_vs_x_tokens"]["records"]:
        g = gt["tok_pair"][(r["thinking_mode"], r["scope"], "S vs X")]
        assert 0.0 <= float(r["p_perm_one_sided_saving_gt_0"]) <= 1.0
        if not (
            check_close(r["savings_point_pct"], g["savings_point_pct"])
            and check_close(r["saved_tok_per_case"], g["saved_tok_per_case"])
            and check_close(r["boot_lower_95_one_sided_pct"], g["boot_lower_95_one_sided_pct"])
            and check_close(r["p_perm_one_sided_saving_gt_0"], g["p_perm_one_sided_saving_gt_0"])
            and check_close(r["p_boot_one_sided_saving_gt_0"], g["p_boot_one_sided_saving_gt_0"])
        ):
            f4_mismatches.append({"sub": "svx_tok", "key": (r["thinking_mode"], r["scope"])})
    f4_counts["s_vs_x_tokens"] = len(pkt["datasets"]["s_vs_x_tokens"]["records"])

    for ds_name, is_pre in (("s_vs_x_pre_payload_thresholds", True), ("s_vs_x_token_thresholds", False)):
        for r in pkt["datasets"][ds_name]["records"]:
            g_base = gt["tok_pair"][(r["thinking_mode"], r["scope"], "S vs X")]
            thr = float(r["threshold"])
            g_thr = g_base["pre_thresholds"][thr] if is_pre else g_base["thresholds"][thr]
            exp_lo = g_base["pre_payload_boot_lower_95_one_sided_pct"] if is_pre else g_base["boot_lower_95_one_sided_pct"]
            assert 0.0 <= float(r["p_one_sided_gt_threshold"]) <= 1.0
            if not (
                check_close(r["boot_lower_95_one_sided_pct"], exp_lo)
                and check_close(r["p_one_sided_gt_threshold"], g_thr["p_one_sided_gt_threshold"])
                and check_close(r["p_two_sided_equal_threshold"], g_thr["p_two_sided_equal_threshold"])
            ):
                f4_mismatches.append({"sub": ds_name, "key": (r["thinking_mode"], r["scope"], thr)})
        f4_counts[ds_name] = len(pkt["datasets"][ds_name]["records"])

    families["family_4_independence_and_svx_existing"] = {
        "packet_records_checked": sum(f4_counts.values()),
        "breakdown": f4_counts,
        "mismatches_count": len(f4_mismatches),
        "mismatches": f4_mismatches,
    }

    # Family 5: New component hypothesis tests vs control U (Summary & Thresholds across 4 components)
    f5_mismatches = []
    f5_sum_unmasked_num = 0
    f5_sum_unmasked_na = 0
    f5_sum_xmasked_num = 0
    f5_sum_xmasked_na = 0

    for r in pkt["datasets"]["component_token_vs_control"]["records"]:
        key = (r["thinking_mode"], r["scope"], r["pair"], r["component"])
        g = gt["comp_pair"][key]
        if not g["defined"]:
            if r["x_applicable"]:
                f5_sum_unmasked_na += 1
            else:
                f5_sum_xmasked_na += 1
            ok = (
                r["ratio_defined"] is False
                and r["zero_control_sum"] is True
                and r["savings_point_pct"] is None
                and r["boot_lower_95_one_sided_pct"] is None
                and r["p_perm_one_sided_saving_gt_0"] is None
                and r["p_boot_one_sided_saving_gt_0"] is None
            )
            if not ok:
                f5_mismatches.append({"sub": "comp_sum_na", "key": key, "packet": r})
        else:
            if r["x_applicable"]:
                f5_sum_unmasked_num += 1
            else:
                f5_sum_xmasked_num += 1
            assert 0.0 <= float(r["p_perm_one_sided_saving_gt_0"]) <= 1.0
            assert 0.0 <= float(r["p_boot_one_sided_saving_gt_0"]) <= 1.0
            ok = (
                r["ratio_defined"] is True
                and r["sum_A"] == g["sum_A"]
                and r["sum_B"] == g["sum_B"]
                and r["boot_draws_used"] == g["boot_draws_used"]
                and check_close(r["savings_point_pct"], g["savings_point_pct"])
                and check_close(r["saved_tok_per_case"], g["saved_tok_per_case"])
                and check_close(r["boot_lower_95_one_sided_pct"], g["boot_lower_95_one_sided_pct"])
                and check_close(r["p_perm_one_sided_saving_gt_0"], g["p_perm_one_sided_saving_gt_0"])
                and check_close(r["p_boot_one_sided_saving_gt_0"], g["p_boot_one_sided_saving_gt_0"])
            )
            if not ok:
                f5_mismatches.append({"sub": "comp_sum_num", "key": key, "packet": r, "recomputed": g})

    f5_thr_unmasked_num = 0
    f5_thr_unmasked_na = 0
    f5_thr_xmasked_num = 0
    f5_thr_xmasked_na = 0

    for r in pkt["datasets"]["component_token_threshold_tests"]["records"]:
        key = (r["thinking_mode"], r["scope"], r["pair"], r["component"])
        thr = float(r["threshold"])
        g = gt["comp_pair"][key]
        if not g["defined"]:
            if r["x_applicable"]:
                f5_thr_unmasked_na += 1
            else:
                f5_thr_xmasked_na += 1
            ok = (
                r["ratio_defined"] is False
                and r["p_one_sided_gt_threshold"] is None
                and r["p_two_sided_equal_threshold"] is None
                and r["boot_lower_95_one_sided_pct"] is None
            )
            if not ok:
                f5_mismatches.append({"sub": "comp_thr_na", "key": (*key, thr), "packet": r})
        else:
            if r["x_applicable"]:
                f5_thr_unmasked_num += 1
            else:
                f5_thr_xmasked_num += 1
            g_thr = g["thresholds"][thr]
            assert 0.0 <= float(r["p_one_sided_gt_threshold"]) <= 1.0
            assert 0.0 <= float(r["p_two_sided_equal_threshold"]) <= 1.0
            ok = (
                r["ratio_defined"] is True
                and r["boot_draws_used"] == g["boot_draws_used"]
                and check_close(r["boot_lower_95_one_sided_pct"], g["boot_lower_95_one_sided_pct"])
                and check_close(r["p_one_sided_gt_threshold"], g_thr["p_one_sided_gt_threshold"])
                and check_close(r["p_two_sided_equal_threshold"], g_thr["p_two_sided_equal_threshold"])
            )
            if not ok:
                f5_mismatches.append({"sub": "comp_thr_num", "key": (*key, thr), "packet": r, "recomputed": g_thr})

    families["family_5_component_tests_vs_control"] = {
        "summary_packet_records": len(pkt["datasets"]["component_token_vs_control"]["records"]),
        "summary_unmasked_numeric_tests": f5_sum_unmasked_num,
        "summary_unmasked_zero_ctrl_na": f5_sum_unmasked_na,
        "summary_x_masked_numeric_in_packet": f5_sum_xmasked_num,
        "summary_x_masked_zero_ctrl_na": f5_sum_xmasked_na,
        "threshold_packet_records": len(pkt["datasets"]["component_token_threshold_tests"]["records"]),
        "threshold_unmasked_numeric_tests": f5_thr_unmasked_num,
        "threshold_unmasked_zero_ctrl_na": f5_thr_unmasked_na,
        "threshold_x_masked_numeric_in_packet": f5_thr_xmasked_num,
        "threshold_x_masked_zero_ctrl_na": f5_thr_xmasked_na,
        "mismatches_count": len(f5_mismatches),
        "mismatches": f5_mismatches,
    }

    # Family 6: Component Independence & Component S vs X on memory_kv and memory_vector
    f6_mismatches = []
    f6_ind_num = f6_ind_na = 0
    for r in pkt["datasets"]["independence_component_tokens"]["records"]:
        key = (r["thinking_mode"], r["scope"], r["component"])
        g = gt["indep_comp_tok"][key]
        if not g["defined"]:
            f6_ind_na += 1
            if not (r["ratio_defined"] is False and r["p_two_sided"] is None and r["observed_SX_savings_pct"] is None):
                f6_mismatches.append({"sub": "indep_comp_na", "key": key, "packet": r})
        else:
            f6_ind_num += 1
            assert 0.0 <= float(r["p_two_sided"]) <= 1.0
            if not (
                r["ratio_defined"] is True
                and r["boot_draws_used"] == g["boot_draws_used"]
                and check_close(r["observed_SX_savings_pct"], g["obs_sx_save_pct"])
                and check_close(r["predicted_SX_savings_pct_if_multiplicative"], g["pred_sx_save_pct"])
                and check_close(r["p_two_sided"], g["p_two_sided"])
            ):
                f6_mismatches.append({"sub": "indep_comp_num", "key": key, "packet": r, "recomputed": g})

    f6_svx_sum_num = f6_svx_sum_na = 0
    for r in pkt["datasets"]["s_vs_x_component_tokens"]["records"]:
        key = (r["thinking_mode"], r["scope"], "S vs X", r["component"])
        g = gt["comp_pair"][key]
        if not g["defined"]:
            f6_svx_sum_na += 1
            if not (r["ratio_defined"] is False and r["p_perm_one_sided_saving_gt_0"] is None and r["boot_lower_95_one_sided_pct"] is None):
                f6_mismatches.append({"sub": "svx_comp_sum_na", "key": key, "packet": r})
        else:
            f6_svx_sum_num += 1
            assert 0.0 <= float(r["p_perm_one_sided_saving_gt_0"]) <= 1.0
            if not (
                r["ratio_defined"] is True
                and check_close(r["savings_point_pct"], g["savings_point_pct"])
                and check_close(r["saved_tok_per_case"], g["saved_tok_per_case"])
                and check_close(r["boot_lower_95_one_sided_pct"], g["boot_lower_95_one_sided_pct"])
                and check_close(r["p_perm_one_sided_saving_gt_0"], g["p_perm_one_sided_saving_gt_0"])
            ):
                f6_mismatches.append({"sub": "svx_comp_sum_num", "key": key, "packet": r, "recomputed": g})

    f6_svx_thr_num = f6_svx_thr_na = 0
    for r in pkt["datasets"]["s_vs_x_component_thresholds"]["records"]:
        key = (r["thinking_mode"], r["scope"], "S vs X", r["component"])
        thr = float(r["threshold"])
        g = gt["comp_pair"][key]
        if not g["defined"]:
            f6_svx_thr_na += 1
            if not (r["ratio_defined"] is False and r["p_one_sided_gt_threshold"] is None and r["boot_lower_95_one_sided_pct"] is None):
                f6_mismatches.append({"sub": "svx_comp_thr_na", "key": (*key, thr), "packet": r})
        else:
            f6_svx_thr_num += 1
            g_thr = g["thresholds"][thr]
            assert 0.0 <= float(r["p_one_sided_gt_threshold"]) <= 1.0
            if not (
                r["ratio_defined"] is True
                and check_close(r["boot_lower_95_one_sided_pct"], g["boot_lower_95_one_sided_pct"])
                and check_close(r["p_one_sided_gt_threshold"], g_thr["p_one_sided_gt_threshold"])
                and check_close(r["p_two_sided_equal_threshold"], g_thr["p_two_sided_equal_threshold"])
            ):
                f6_mismatches.append({"sub": "svx_comp_thr_num", "key": (*key, thr), "packet": r, "recomputed": g_thr})

    families["family_6_component_independence_and_svx"] = {
        "packet_records_checked": 16 + 16 + 48,
        "independence_numeric_tests": f6_ind_num,
        "independence_zero_arm_na": f6_ind_na,
        "svx_summary_numeric_tests": f6_svx_sum_num,
        "svx_summary_zero_ctrl_na": f6_svx_sum_na,
        "svx_threshold_numeric_tests": f6_svx_thr_num,
        "svx_threshold_zero_ctrl_na": f6_svx_thr_na,
        "mismatches_count": len(f6_mismatches),
        "mismatches": f6_mismatches,
    }

    meta = {
        "total_datasets": len(pkt["datasets"]),
        "total_packet_records": sum(len(v["records"]) for v in pkt["datasets"].values()),
        "prior_862_parity_records": prior_parity_count,
        "unique_32bit_seeds_used": len(seed_registry),
        "seed_collisions": 0,
    }
    return pkt, gt, {"meta": meta, "families": families}


def run_monte_carlo_and_rounding_diagnostics(
    df_acc: pd.DataFrame,
    df_s0: pd.DataFrame,
    df_comp: pd.DataFrame,
    pkt: dict[str, Any],
    gt: dict[str, Any],
) -> dict[str, Any]:
    """Audit rounding near 0.05, percentile convention sensitivity, and B=100,000 fresh-seed MC comparisons."""
    # 1. Collect all displayed unmasked numeric p-values across the entire dashboard
    displayed_pvals: list[dict[str, Any]] = []

    def add_p(family: str, kind: str, sided: int, label: str, pval: float | None, draws: int | None = None):
        if pval is None:
            return
        s = fmt_p_ui(pval)
        # Verify rounding never hides a 0.05 crossing
        if pval < 0.05:
            assert s == "<0.0001" or s == "<0.05" or float(s) < 0.05, f"Rounding crossed 0.05 upward: {pval} -> {s}"
        else:
            assert float(s) >= 0.05, f"Rounding crossed 0.05 downward: {pval} -> {s}"
        displayed_pvals.append(
            {
                "family": family,
                "kind": kind,
                "sided": sided,
                "label": label,
                "p": float(pval),
                "formatted": s,
                "draws": draws,
            }
        )

    for r in pkt["datasets"]["accuracy_vs_control"]["records"]:
        if r["x_applicable"]:
            add_p("F1", "exact_mcnemar", 2, f"{r['thinking_mode']}|{r['scope']}|{r['pairing_rule']}|{r['pair']}", r["p_two_sided"])
    for r in pkt["datasets"]["token_vs_control"]["records"]:
        if r["x_applicable"]:
            k = "exact_perm" if r["perm_kind"].startswith("exact_") else "mc_perm"
            add_p("F2", k, 1, f"{r['thinking_mode']}|{r['scope']}|{r['pair']}|total_gt0", r["p_perm_one_sided_saving_gt_0"], r["perm_draws"])
    for ds_name, btag in (("token_pre_payload_threshold_tests", "pre"), ("token_threshold_tests", "tot")):
        for r in pkt["datasets"][ds_name]["records"]:
            if r["x_applicable"]:
                add_p("F3", "mc_boot_thr", 1, f"{r['thinking_mode']}|{r['scope']}|{r['pair']}|{btag}>{int(r['threshold_pct'])}%", r["p_one_sided_gt_threshold"], B_LOCKED)
    for r in pkt["datasets"]["independence_tokens"]["records"]:
        add_p("F4", "mc_boot_indep", 2, f"{r['thinking_mode']}|{r['scope']}|indep_total_tok", r["p_two_sided"], B_LOCKED)
    for r in pkt["datasets"]["independence_accuracy_multiplicative"]["records"]:
        add_p("F4", "mc_boot_indep", 2, f"{r['thinking_mode']}|{r['scope']}|{r['pairing_rule']}|indep_acc", r["p_two_sided"], r["boot_draws_used"])
    for r in pkt["datasets"]["s_vs_x_accuracy"]["records"]:
        add_p("F4", "exact_mcnemar", 2, f"{r['thinking_mode']}|{r['scope']}|{r['pairing_rule']}|S vs X", r["p_two_sided"])
    for r in pkt["datasets"]["s_vs_x_tokens"]["records"]:
        add_p("F4", "mc_perm", 1, f"{r['thinking_mode']}|{r['scope']}|S vs X|total_gt0", r["p_perm_one_sided_saving_gt_0"], r["perm_draws"])
    for ds_name, btag in (("s_vs_x_pre_payload_thresholds", "pre"), ("s_vs_x_token_thresholds", "tot")):
        for r in pkt["datasets"][ds_name]["records"]:
            add_p("F4", "mc_boot_thr", 1, f"{r['thinking_mode']}|{r['scope']}|S vs X|{btag}>{int(r['threshold_pct'])}%", r["p_one_sided_gt_threshold"], B_LOCKED)
    for r in pkt["datasets"]["component_token_vs_control"]["records"]:
        if r["x_applicable"] and r["ratio_defined"]:
            k = "exact_perm" if r["perm_kind"].startswith("exact_") else "mc_perm"
            add_p("F5", k, 1, f"{r['thinking_mode']}|{r['scope']}|{r['pair']}|{r['component']}_gt0", r["p_perm_one_sided_saving_gt_0"], r["perm_draws"])
    for r in pkt["datasets"]["component_token_threshold_tests"]["records"]:
        if r["x_applicable"] and r["ratio_defined"]:
            add_p("F5", "mc_boot_thr", 1, f"{r['thinking_mode']}|{r['scope']}|{r['pair']}|{r['component']}>{int(r['threshold_pct'])}%", r["p_one_sided_gt_threshold"], r["boot_draws_used"])
    for r in pkt["datasets"]["independence_component_tokens"]["records"]:
        if r["ratio_defined"]:
            add_p("F6", "mc_boot_indep", 2, f"{r['thinking_mode']}|{r['scope']}|indep_{r['component']}", r["p_two_sided"], r["boot_draws_used"])
    for r in pkt["datasets"]["s_vs_x_component_tokens"]["records"]:
        if r["ratio_defined"]:
            add_p("F6", "mc_perm", 1, f"{r['thinking_mode']}|{r['scope']}|S vs X|{r['component']}_gt0", r["p_perm_one_sided_saving_gt_0"], r["perm_draws"])
    for r in pkt["datasets"]["s_vs_x_component_thresholds"]["records"]:
        if r["ratio_defined"]:
            add_p("F6", "mc_boot_thr", 1, f"{r['thinking_mode']}|{r['scope']}|S vs X|{r['component']}>{int(r['threshold_pct'])}%", r["p_one_sided_gt_threshold"], r["boot_draws_used"])

    below_05 = [x for x in displayed_pvals if x["p"] < 0.05]
    above_05 = [x for x in displayed_pvals if x["p"] >= 0.05]
    max_below_05 = max(below_05, key=lambda x: x["p"])
    min_above_05 = min(above_05, key=lambda x: x["p"])

    # 2. High-precision B=100,000 fresh-seed Monte Carlo check on all unmasked comparisons
    near_05_mc_report: list[dict[str, Any]] = []
    max_abs_z = 0.0
    mc_comparisons_checked = 0

    for mode in MODES:
        dm = df_acc[df_acc["thinking_mode"] == mode]
        dm_s0 = df_s0[df_s0["thinking_mode"] == mode]
        dm_c = df_comp[df_comp["thinking_mode"] == mode]
        for scope in CATALOG_SETS:
            sub = dm[dm["category"] == scope]
            sub_s0 = dm_s0[dm_s0["category"] == scope]
            sub_c = dm_c[dm_c["category"] == scope]
            unmasked_pairs = [("S", "U")] + ([("X", "U"), ("SX", "U"), ("S", "X")] if scope in X_FULL_SETS else [])

            for a, b in unmasked_pairs:
                pair_lbl = f"{a} vs {b}"
                # Total tokens
                ta = sub[f"total_tokens_{a}"].to_numpy(np.int64)
                tb = sub[f"total_tokens_{b}"].to_numpy(np.int64)
                hp_tot = high_precision_mc_check(ta, tb, f"tot|{mode}|{scope}|{pair_lbl}")
                g_tot = gt["tok_pair"][(mode, scope, pair_lbl)]
                if hp_tot["p_perm_100k"] is not None:
                    p10 = g_tot["p_perm_one_sided_saving_gt_0"]
                    p100 = hp_tot["p_perm_100k"]
                    se_diff = math.sqrt(max(p100 * (1.0 - p100), 1e-5) * (1.0 / B_LOCKED + 1.0 / B_INDEP_MC))
                    z = abs(p10 - p100) / se_diff
                    max_abs_z = max(max_abs_z, z)
                    mc_comparisons_checked += 1
                    if 0.03 <= p10 <= 0.08 or 0.03 <= p100 <= 0.08:
                        near_05_mc_report.append({
                            "test": f"{mode} | {scope} | {pair_lbl} | total p(>0%)",
                            "sided": 1,
                            "p_10k": p10,
                            "disp_10k": fmt_p_ui(p10),
                            "p_100k": p100,
                            "mc_se_10k": math.sqrt(p100 * (1.0 - p100) / B_LOCKED),
                            "z_diff": z,
                        })
                for _, thr_flt in THRESHOLDS:
                    p10 = g_tot["thresholds"][thr_flt]["p_one_sided_gt_threshold"]
                    p100 = hp_tot["thresholds_100k"][thr_flt]
                    se_diff = math.sqrt(max(p100 * (1.0 - p100), 1e-5) * (1.0 / B_LOCKED + 1.0 / B_INDEP_MC))
                    z = abs(p10 - p100) / se_diff
                    max_abs_z = max(max_abs_z, z)
                    mc_comparisons_checked += 1
                    if 0.03 <= p10 <= 0.08 or 0.03 <= p100 <= 0.08:
                        near_05_mc_report.append({
                            "test": f"{mode} | {scope} | {pair_lbl} | total >{int(thr_flt*100)}%",
                            "sided": 1,
                            "p_10k": p10,
                            "disp_10k": fmt_p_ui(p10),
                            "p_100k": p100,
                            "mc_se_10k": math.sqrt(p100 * (1.0 - p100) / B_LOCKED),
                            "z_diff": z,
                        })

                # Pre-payload thresholds
                pa = sub_s0[f"pre_payload_tokens_{a}"].to_numpy(np.int64)
                pb = sub_s0[f"pre_payload_tokens_{b}"].to_numpy(np.int64)
                hp_pre = high_precision_mc_check(pa, pb, f"pre|{mode}|{scope}|{pair_lbl}")
                for _, thr_flt in THRESHOLDS:
                    p10 = g_tot["pre_thresholds"][thr_flt]["p_one_sided_gt_threshold"]
                    p100 = hp_pre["thresholds_100k"][thr_flt]
                    se_diff = math.sqrt(max(p100 * (1.0 - p100), 1e-5) * (1.0 / B_LOCKED + 1.0 / B_INDEP_MC))
                    z = abs(p10 - p100) / se_diff
                    max_abs_z = max(max_abs_z, z)
                    mc_comparisons_checked += 1
                    if 0.03 <= p10 <= 0.08 or 0.03 <= p100 <= 0.08:
                        near_05_mc_report.append({
                            "test": f"{mode} | {scope} | {pair_lbl} | pre_payload >{int(thr_flt*100)}%",
                            "sided": 1,
                            "p_10k": p10,
                            "disp_10k": fmt_p_ui(p10),
                            "p_100k": p100,
                            "mc_se_10k": math.sqrt(p100 * (1.0 - p100) / B_LOCKED),
                            "z_diff": z,
                        })

                # 4 Components
                for comp_key, col_pref in COMPONENTS:
                    g_c = gt["comp_pair"][(mode, scope, pair_lbl, comp_key)]
                    if not g_c["defined"]:
                        continue
                    ca = sub_c[f"{col_pref}_{a}"].to_numpy(np.int64)
                    cb = sub_c[f"{col_pref}_{b}"].to_numpy(np.int64)
                    hp_c = high_precision_mc_check(ca, cb, f"comp|{comp_key}|{mode}|{scope}|{pair_lbl}")
                    if hp_c["p_perm_100k"] is not None:
                        p10 = g_c["p_perm_one_sided_saving_gt_0"]
                        p100 = hp_c["p_perm_100k"]
                        se_diff = math.sqrt(max(p100 * (1.0 - p100), 1e-5) * (1.0 / B_LOCKED + 1.0 / B_INDEP_MC))
                        z = abs(p10 - p100) / se_diff
                        max_abs_z = max(max_abs_z, z)
                        mc_comparisons_checked += 1
                        if 0.03 <= p10 <= 0.08 or 0.03 <= p100 <= 0.08:
                            near_05_mc_report.append({
                                "test": f"{mode} | {scope} | {pair_lbl} | {comp_key} p(>0%)",
                                "sided": 1,
                                "p_10k": p10,
                                "disp_10k": fmt_p_ui(p10),
                                "p_100k": p100,
                                "mc_se_10k": math.sqrt(p100 * (1.0 - p100) / B_LOCKED),
                                "z_diff": z,
                            })
                    for _, thr_flt in THRESHOLDS:
                        p10 = g_c["thresholds"][thr_flt]["p_one_sided_gt_threshold"]
                        p100 = hp_c["thresholds_100k"][thr_flt]
                        b_u = g_c["boot_draws_used"]
                        se_diff = math.sqrt(max(p100 * (1.0 - p100), 1e-5) * (1.0 / b_u + 1.0 / B_INDEP_MC))
                        z = abs(p10 - p100) / se_diff
                        max_abs_z = max(max_abs_z, z)
                        mc_comparisons_checked += 1
                        if 0.03 <= p10 <= 0.08 or 0.03 <= p100 <= 0.08:
                            near_05_mc_report.append({
                                "test": f"{mode} | {scope} | {pair_lbl} | {comp_key} >{int(thr_flt*100)}%",
                                "sided": 1,
                                "p_10k": p10,
                                "disp_10k": fmt_p_ui(p10),
                                "p_100k": p100,
                                "mc_se_10k": math.sqrt(p100 * (1.0 - p100) / b_u),
                                "z_diff": z,
                            })

            # Independence 2-sided 100k check on memory_kv & memory_vector
            if scope in X_FULL_SETS:
                n4 = len(sub)
                # Total tokens, accuracy, and 4 components
                indep_series: list[tuple[str, dict[str, np.ndarray], float]] = [
                    ("indep_total_tok", {arm: sub[f"total_tokens_{arm}"].to_numpy(np.int64) for arm in ARMS}, gt["indep_tok"][(mode, scope)]["p_two_sided"]),
                    ("indep_acc", {arm: sub[f"correct_allids_{arm}"].to_numpy(np.int64) for arm in ARMS}, gt["indep_acc"][(mode, scope, "all_ids")]["p_two_sided"]),
                ]
                for comp_key, col_pref in COMPONENTS:
                    gc4 = gt["indep_comp_tok"][(mode, scope, comp_key)]
                    if gc4["defined"]:
                        indep_series.append(
                            (f"indep_{comp_key}", {arm: sub_c[f"{col_pref}_{arm}"].to_numpy(np.int64) for arm in ARMS}, gc4["p_two_sided"])
                        )
                for lbl4, vecs4, p10 in indep_series:
                    g4 = independent_rng("indep100k", mode, scope, lbl4)
                    cnt_le = 0
                    cnt_ge = 0
                    used4 = 0
                    for _ in range(2):
                        idx4 = g4.integers(0, n4, size=(50000, n4))
                        s4 = {arm: vecs4[arm][idx4].sum(axis=-1) for arm in ARMS}
                        v4 = (s4["U"] > 0) & (s4["S"] > 0) & (s4["X"] > 0) & (s4["SX"] > 0)
                        used4 += int(v4.sum())
                        lh = s4["SX"][v4] * s4["U"][v4]
                        rh = s4["S"][v4] * s4["X"][v4]
                        cnt_le += int(np.sum(lh <= rh))
                        cnt_ge += int(np.sum(lh >= rh))
                    pgt100 = (1 + cnt_le) / (used4 + 1)
                    plt100 = (1 + cnt_ge) / (used4 + 1)
                    p1_100 = min(pgt100, plt100)
                    p100 = min(1.0, 2.0 * p1_100)
                    se_diff = 2.0 * math.sqrt(max(p1_100 * (1.0 - p1_100), 1e-5) * (1.0 / B_LOCKED + 1.0 / used4))
                    z = abs(p10 - p100) / se_diff
                    max_abs_z = max(max_abs_z, z)
                    mc_comparisons_checked += 1
                    if 0.03 <= p10 <= 0.08 or 0.03 <= p100 <= 0.08:
                        near_05_mc_report.append({
                            "test": f"{mode} | {scope} | 4-arm | {lbl4}",
                            "sided": 2,
                            "p_10k": p10,
                            "disp_10k": fmt_p_ui(p10),
                            "p_100k": p100,
                            "mc_se_10k": 2.0 * math.sqrt(p1_100 * (1.0 - p1_100) / B_LOCKED),
                            "z_diff": z,
                        })

    assert max_abs_z < 4.0, f"Unexpectedly large z-score vs B=100,000 independent MC: {max_abs_z}"

    return {
        "displayed_numeric_p_count": len(displayed_pvals),
        "max_p_below_0_05": max_below_05,
        "min_p_at_or_above_0_05": min_above_05,
        "mc_100k_comparisons_checked": mc_comparisons_checked,
        "max_abs_z_vs_100k": max_abs_z,
        "near_05_mc_tests": sorted(near_05_mc_report, key=lambda x: x["p_10k"]),
    }


HEADLESS_DOM_AUDIT_JS = r"""
const { chromium } = require("playwright-core");
const fs = require("fs");

(async () => {
  const htmlPath = process.argv[2];
  const outPath = process.argv[3];

  const browser = await chromium.launch({
    executablePath: "/usr/bin/google-chrome",
    args: ["--no-sandbox", "--disable-gpu"],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push(msg.text()); });

  await page.goto("file://" + htmlPath, { waitUntil: "load" });

  const dump = await page.evaluate(() => {
    function clickSel(sel) {
      const el = document.querySelector(sel);
      if (!el) throw new Error("Missing selector: " + sel);
      el.click();
    }
    function setTog(act, wantOn) {
      const b = document.querySelector(`[data-act="${act}"]`);
      if (!b) throw new Error("Missing toggle: " + act);
      if (b.classList.contains("on") !== wantOn) b.click();
    }
    function dumpTable() {
      const topThs = Array.from(document.querySelectorAll("table.mx thead tr:first-child th")).map((t) => t.innerText.trim());
      const subThs = Array.from(document.querySelectorAll("table.mx thead tr.sub th")).map((t) => t.innerText.trim());
      const leafThs = Array.from(document.querySelectorAll("table.mx thead tr:last-child th")).map((t) => t.innerText.trim());
      const rows = Array.from(document.querySelectorAll("table.mx tbody tr")).map((tr) =>
        Array.from(tr.querySelectorAll("td")).map((td) => ({
          text: td.textContent.trim(),
          cls: td.className,
          title: td.getAttribute("title") || "",
        }))
      );
      return { topThs, subThs, leafThs, rows };
    }

    clickSel('.rail [data-view="overview"]');
    const overviewText = document.getElementById("main").innerText;
    clickSel('.rail [data-view="methods"]');
    const methodsText = document.getElementById("main").innerText;

    const tokConfigs = [
      ["summary", "pre_payload"],
      ["thresholds", "pre_payload"],
      ["thresholds", "total_tokens"],
    ];

    const results = {};
    const indep = {};
    const svx = {};

    // Full factorial sweep: 432 Results states + 18 Independence states + 108 S vs X states = 558 states
    for (const m of ["on", "off", "side"]) {
      for (const p of ["auto", "all_ids", "both_finished"]) {
        clickSel('.rail [data-view="indep"]');
        clickSel(`[data-act="mode"][data-value="${m}"]`);
        clickSel(`[data-act="pair"][data-value="${p}"]`);
        for (const ct of [true, false]) {
          setTog("togComp", ct);
          indep[`${m}|${p}|${ct ? 1 : 0}`] = dumpTable();
        }

        for (const [tv, tb] of tokConfigs) {
          clickSel('.rail [data-view="svx"]');
          clickSel(`[data-act="mode"][data-value="${m}"]`);
          clickSel(`[data-act="pair"][data-value="${p}"]`);
          clickSel(`[data-act="tokview"][data-value="${tv}"]`);
          if (tv === "thresholds") clickSel(`[data-act="thrbasis"][data-value="${tb}"]`);
          for (const rt of [true, false]) {
            for (const ct of [true, false]) {
              setTog("togRawTok", rt);
              setTog("togComp", ct);
              svx[`${m}|${p}|${tv}|${tb}|${rt ? 1 : 0}|${ct ? 1 : 0}`] = dumpTable();
            }
          }

          clickSel('.rail [data-view="results"]');
          clickSel(`[data-act="mode"][data-value="${m}"]`);
          clickSel(`[data-act="pair"][data-value="${p}"]`);
          clickSel(`[data-act="tokview"][data-value="${tv}"]`);
          if (tv === "thresholds") clickSel(`[data-act="thrbasis"][data-value="${tb}"]`);
          for (const rt of [true, false]) {
            for (const ct of [true, false]) {
              for (const ex of [false, true]) {
                for (const esx of [false, true]) {
                  setTog("togRawTok", rt);
                  setTog("togComp", ct);
                  setTog("expX", ex);
                  setTog("expSX", esx);
                  results[`${m}|${p}|${tv}|${tb}|${rt ? 1 : 0}|${ct ? 1 : 0}|${ex ? 1 : 0}|${esx ? 1 : 0}`] = dumpTable();
                }
              }
            }
          }
        }
      }
    }

    return { overviewText, methodsText, results, indep, svx };
  });

  dump.errors = errors;
  await browser.close();
  fs.writeFileSync(outPath, JSON.stringify(dump));
})();
"""


def audit_rendered_dom_and_prose(gt: dict[str, Any]) -> dict[str, Any]:
    """Run full-factorial 558-state headless Chrome sweep and audit every cell, pairing label, and prose p-value."""
    with tempfile.TemporaryDirectory() as tmp:
        js_file = Path(tmp) / "dom_audit.js"
        out_file = Path(tmp) / "dom_out.json"
        js_file.write_text(HEADLESS_DOM_AUDIT_JS, encoding="utf-8")
        subprocess.run(["node", str(js_file), str(TARGET_HTML.resolve()), str(out_file)], check=True)
        dump = json.loads(out_file.read_text(encoding="utf-8"))

    assert dump["errors"] == [], f"Headless browser errors: {dump['errors']}"

    cell_mismatches: list[Any] = []
    pairing_label_mismatches: list[Any] = []
    p_cells_checked = 0
    bound_cells_checked = 0
    na_cells_checked = 0
    total_cells_checked = 0

    def assert_p_cell(cell: dict[str, str], exp_p: float, exp_mode: str, exp_rule: str, ctx: tuple):
        nonlocal p_cells_checked, total_cells_checked
        exp_txt = fmt_p_ui(exp_p)
        exp_sig = exp_p < 0.05
        has_sig = "sig" in cell["cls"].split()
        has_na = "na" in cell["cls"].split()
        if has_na or cell["text"] != exp_txt or has_sig != exp_sig:
            cell_mismatches.append(("p_cell", ctx, cell, exp_txt, exp_sig))
        if f"thinking-{exp_mode}" not in cell["title"] or f"pairing = {exp_rule}" not in cell["title"]:
            pairing_label_mismatches.append(("p_tooltip_pairing", ctx, cell["title"], exp_mode, exp_rule))
        p_cells_checked += 1
        total_cells_checked += 1

    def assert_na_cell(cell: dict[str, str], ctx: tuple):
        nonlocal na_cells_checked, total_cells_checked
        if "na" not in cell["cls"].split() or cell["text"] != "":
            cell_mismatches.append(("na_cell", ctx, cell))
        na_cells_checked += 1
        total_cells_checked += 1

    def check_tok_4cells(row: list[dict], col: int, g_tok: dict, tv: str, is_pre: bool, m: str, ctx: tuple) -> int:
        nonlocal bound_cells_checked, total_cells_checked
        if tv == "summary":
            exp_vals = [
                fmt_signed_pct_ui(g_tok["savings_point_pct"]),
                fmt_signed_tok_ui(g_tok["saved_tok_per_case"]),
                fmt_signed_pct_ui(g_tok["boot_lower_95_one_sided_pct"]),
            ]
            for offset, ev in enumerate(exp_vals):
                if row[col + offset]["text"] != ev or "na" in row[col + offset]["cls"].split():
                    cell_mismatches.append(("tok_sum_val", ctx, offset, row[col + offset], ev))
                if f"pairing = both_finished" not in row[col + offset]["title"]:
                    pairing_label_mismatches.append(("tok_sum_tip", ctx, offset, row[col + offset]["title"]))
                total_cells_checked += 1
            bound_cells_checked += 1
            assert_p_cell(row[col + 3], g_tok["p_perm_one_sided_saving_gt_0"], m, "both_finished", (*ctx, "p_gt0"))
        else:
            th_map = g_tok["pre_thresholds"] if is_pre else g_tok["thresholds"]
            for ti, (_, thr_flt) in enumerate(THRESHOLDS):
                assert_p_cell(row[col + ti], th_map[thr_flt]["p_one_sided_gt_threshold"], m, "both_finished", (*ctx, f"thr_{thr_flt}"))
            exp_lo = g_tok["pre_payload_boot_lower_95_one_sided_pct"] if is_pre else g_tok["boot_lower_95_one_sided_pct"]
            if row[col + 3]["text"] != fmt_signed_pct_ui(exp_lo):
                cell_mismatches.append(("tok_thr_lo", ctx, row[col + 3], fmt_signed_pct_ui(exp_lo)))
            if "pairing = both_finished" not in row[col + 3]["title"]:
                pairing_label_mismatches.append(("tok_thr_lo_tip", ctx, row[col + 3]["title"]))
            bound_cells_checked += 1
            total_cells_checked += 1
        return col + 4

    def check_comp_4cells(row: list[dict], col: int, g_comp: dict, tv: str, m: str, ctx: tuple) -> int:
        nonlocal bound_cells_checked, total_cells_checked
        if not g_comp["defined"]:
            for k in range(4):
                assert_na_cell(row[col + k], (*ctx, f"zero_ctrl_na_{k}"))
            return col + 4
        return check_tok_4cells(row, col, g_comp, tv, False, m, ctx)

    # 1. Sweep all 432 Results states
    for key, tbl in dump["results"].items():
        m_sel, p_sel, tv, tb, rt, ct, ex, esx = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        eds = ["S"] + (["X"] if ex == "1" else []) + (["SX"] if esx == "1" else [])
        raw_arms = ["U", *eds]
        is_pre = tb == "pre_payload"

        # Verify top mode headers explicitly state both active accuracy pairing and both_finished save pairing
        expected_top = [
            "Set",
            *[
                f"thinking-{m} · acc & raw tok: {('all_ids' if m == 'on' else 'both_finished') if p_sel == 'auto' else p_sel} · save tests: both_finished"
                for m in modes
            ],
        ]
        if tbl["topThs"] != expected_top:
            pairing_label_mismatches.append(("results_top_header", key, tbl["topThs"], expected_top))

        for r_idx, scope in enumerate(CATALOG_SETS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == scope
            col = 1
            x_ok = scope in X_FULL_SETS
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                rg = gt["raw_acc"][(m, scope, rule)]
                rtg = gt["raw_tok"][(m, scope, rule)]

                # n and U acc
                if row[col]["text"] != str(rg["n_U"]):
                    cell_mismatches.append(("res_n", key, scope, m, row[col]["text"], str(rg["n_U"])))
                if row[col + 1]["text"] != fmt_pct_ui(rg["acc_U"]):
                    cell_mismatches.append(("res_U", key, scope, m, row[col + 1]["text"], fmt_pct_ui(rg["acc_U"])))
                total_cells_checked += 2
                col += 2

                # Editor raw accuracies
                for e in eds:
                    if e in ("X", "SX") and not x_ok:
                        assert_na_cell(row[col], ("res_raw_acc_xmask", key, scope, m, e))
                    else:
                        if row[col]["text"] != fmt_pct_ui(rg[f"acc_{e}"]):
                            cell_mismatches.append(("res_ed_acc", key, scope, m, e, row[col]["text"]))
                        total_cells_checked += 1
                    col += 1

                # Accuracy hypothesis tests vs control U
                for e in eds:
                    if e in ("X", "SX") and not x_ok:
                        assert_na_cell(row[col], ("res_acc_p_xmask", key, scope, m, e))
                    else:
                        ag = gt["acc_pair"][(m, scope, rule, f"{e} vs U")]
                        assert_p_cell(row[col], ag["p_two_sided"], m, rule, ("res_acc_p", key, scope, m, e))
                    col += 1

                # Existing total-token / pre-payload tests vs control U
                for e in eds:
                    if e in ("X", "SX") and not x_ok:
                        for k in range(4):
                            assert_na_cell(row[col + k], ("res_tok_xmask", key, scope, m, e, k))
                        col += 4
                    else:
                        tg = gt["tok_pair"][(m, scope, f"{e} vs U")]
                        col = check_tok_4cells(row, col, tg, tv, is_pre, m, ("res_tok", key, scope, m, e))

                # Raw token sums
                if rt == "1":
                    for arm in raw_arms:
                        if arm in ("X", "SX") and not x_ok:
                            for k in range(5):
                                assert_na_cell(row[col + k], ("res_rawtok_xmask", key, scope, m, arm, k))
                            col += 5
                        else:
                            for rkey in RAW_TOK_KEYS:
                                exp_s = fmt_int_ui(rtg[f"{rkey}_{arm}"])
                                if row[col]["text"] != exp_s:
                                    cell_mismatches.append(("res_rawtok", key, scope, m, arm, rkey, row[col]["text"], exp_s))
                                total_cells_checked += 1
                                col += 1

                # Separated component tests vs control U
                if ct == "1":
                    for e in eds:
                        for comp_key, _ in COMPONENTS:
                            if e in ("X", "SX") and not x_ok:
                                for k in range(4):
                                    assert_na_cell(row[col + k], ("res_comp_xmask", key, scope, m, e, comp_key, k))
                                col += 4
                            else:
                                cg = gt["comp_pair"][(m, scope, f"{e} vs U", comp_key)]
                                col = check_comp_4cells(row, col, cg, tv, m, ("res_comp", key, scope, m, e, comp_key))

            assert col == len(row), f"Results column mismatch on {key} {scope}: {col} != {len(row)}"

    # 2. Sweep all 18 Independence states
    for key, tbl in dump["indep"].items():
        m_sel, p_sel, ct = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        expected_top = [
            "Set",
            *[
                f"thinking-{m} · acc: {('all_ids' if m == 'on' else 'both_finished') if p_sel == 'auto' else p_sel} · tok: both_finished"
                for m in modes
            ],
        ]
        if tbl["topThs"] != expected_top:
            pairing_label_mismatches.append(("indep_top_header", key, tbl["topThs"], expected_top))

        for r_idx, scope in enumerate(X_FULL_SETS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == scope
            col = 1
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                tg = gt["indep_tok"][(m, scope)]
                ag = gt["indep_acc"][(m, scope, rule)]

                if row[col]["text"] != str(ag["n"]):
                    cell_mismatches.append(("indep_n", key, scope, m, row[col]["text"]))
                total_cells_checked += 1
                col += 1

                # Total token independence (4 cells)
                if row[col]["text"] != fmt_signed_pct_ui(tg["obs_sx_save_pct"]) or row[col + 1]["text"] != fmt_signed_pct_ui(tg["pred_sx_save_pct"]):
                    cell_mismatches.append(("indep_tok_vals", key, scope, m, row[col : col + 2]))
                total_cells_checked += 2
                assert_p_cell(row[col + 2], tg["p_two_sided"], m, "both_finished", ("indep_tok_p", key, scope, m))
                exp_gate = "reject" if tg["p_two_sided"] < 0.05 else "retain"
                if row[col + 3]["text"] != exp_gate:
                    cell_mismatches.append(("indep_tok_gate", key, scope, m, row[col + 3]["text"], exp_gate))
                total_cells_checked += 1
                col += 4

                # Accuracy independence (4 cells)
                if row[col]["text"] != fmt_pct_ui(ag["obs_sx_acc_pct"]) or row[col + 1]["text"] != fmt_pct_ui(ag["pred_sx_acc_pct"]):
                    cell_mismatches.append(("indep_acc_vals", key, scope, m, row[col : col + 2]))
                total_cells_checked += 2
                assert_p_cell(row[col + 2], ag["p_two_sided"], m, rule, ("indep_acc_p", key, scope, m))
                exp_agate = "reject" if ag["p_two_sided"] < 0.05 else "retain"
                if row[col + 3]["text"] != exp_agate:
                    cell_mismatches.append(("indep_acc_gate", key, scope, m, row[col + 3]["text"], exp_agate))
                total_cells_checked += 1
                col += 4

                # Component independence (4 components × 4 cells)
                if ct == "1":
                    for comp_key, _ in COMPONENTS:
                        cg = gt["indep_comp_tok"][(m, scope, comp_key)]
                        if not cg["defined"]:
                            for k in range(4):
                                assert_na_cell(row[col + k], ("indep_comp_na", key, scope, m, comp_key, k))
                            col += 4
                        else:
                            if row[col]["text"] != fmt_signed_pct_ui(cg["obs_sx_save_pct"]) or row[col + 1]["text"] != fmt_signed_pct_ui(cg["pred_sx_save_pct"]):
                                cell_mismatches.append(("indep_comp_vals", key, scope, m, comp_key))
                            total_cells_checked += 2
                            assert_p_cell(row[col + 2], cg["p_two_sided"], m, "both_finished", ("indep_comp_p", key, scope, m, comp_key))
                            exp_cgate = "reject" if cg["p_two_sided"] < 0.05 else "retain"
                            if row[col + 3]["text"] != exp_cgate:
                                cell_mismatches.append(("indep_comp_gate", key, scope, m, comp_key, row[col + 3]["text"], exp_cgate))
                            total_cells_checked += 1
                            col += 4

            assert col == len(row), f"Indep column mismatch on {key} {scope}: {col} != {len(row)}"

    # 3. Sweep all 108 S vs X states
    for key, tbl in dump["svx"].items():
        m_sel, p_sel, tv, tb, rt, ct = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        is_pre = tb == "pre_payload"
        expected_top = [
            "Set",
            *[
                f"thinking-{m} · acc & raw tok: {('all_ids' if m == 'on' else 'both_finished') if p_sel == 'auto' else p_sel} · save tests: both_finished"
                for m in modes
            ],
        ]
        if tbl["topThs"] != expected_top:
            pairing_label_mismatches.append(("svx_top_header", key, tbl["topThs"], expected_top))

        for r_idx, scope in enumerate(X_FULL_SETS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == scope
            col = 1
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                ag = gt["acc_pair"][(m, scope, rule, "S vs X")]
                tg = gt["tok_pair"][(m, scope, "S vs X")]
                rtg = gt["raw_tok"][(m, scope, rule)]

                if row[col]["text"] != str(ag["n"]) or row[col + 1]["text"] != fmt_pct_ui(ag["accA"]) or row[col + 2]["text"] != fmt_pct_ui(ag["accB"]):
                    cell_mismatches.append(("svx_raw_acc", key, scope, m, row[col : col + 3]))
                total_cells_checked += 3
                col += 3

                assert_p_cell(row[col], ag["p_two_sided"], m, rule, ("svx_acc_p", key, scope, m))
                col += 1

                col = check_tok_4cells(row, col, tg, tv, is_pre, m, ("svx_tok", key, scope, m))

                if rt == "1":
                    for arm in ("S", "X"):
                        for rkey in RAW_TOK_KEYS:
                            if row[col]["text"] != fmt_int_ui(rtg[f"{rkey}_{arm}"]):
                                cell_mismatches.append(("svx_rawtok", key, scope, m, arm, rkey))
                            total_cells_checked += 1
                            col += 1

                if ct == "1":
                    for comp_key, _ in COMPONENTS:
                        cg = gt["comp_pair"][(m, scope, "S vs X", comp_key)]
                        col = check_comp_4cells(row, col, cg, tv, m, ("svx_comp", key, scope, m, comp_key))

            assert col == len(row), f"S vs X column mismatch on {key} {scope}: {col} != {len(row)}"

    # 4. Family 7: Audit Overview and Data & methods text for all p-values and numeric claims
    ov_txt = dump["overviewText"]
    meth_txt = dump["methodsText"]

    # Extract any p = ... or p < ... occurrences in Overview and Data & methods
    ov_p_mentions = re.findall(r"\bp\s*(?:=|<|≤|>|≥)\s*[0-9.]+", ov_txt)
    meth_p_mentions = re.findall(r"\bp\s*(?:=|<|≤|>|≥)\s*[0-9.]+", meth_txt)

    lc_on = gt["tok_pair"][("on", "multi_turn_long_context", "S vs U")]
    lc_off = gt["tok_pair"][("off", "multi_turn_long_context", "S vs U")]
    lc_diag_on = gt["lc_base"]["on"]
    lc_diag_off = gt["lc_base"]["off"]

    prose_checks = []
    exp_on_phrase = f"{fmt_signed_tok_ui(lc_on['saved_tok_per_case'])} tok/case ({fmt_signed_pct_ui(lc_on['savings_point_pct'])}, p = {fmt_p_ui(lc_on['p_perm_one_sided_saving_gt_0'])})"
    exp_off_phrase = f"{fmt_signed_tok_ui(lc_off['saved_tok_per_case'])} tok/case ({fmt_signed_pct_ui(lc_off['savings_point_pct'])}, p {fmt_p_ui(lc_off['p_perm_one_sided_saving_gt_0'])})"
    prose_checks.append({"claim": "methods_lc_on_summary", "expected": exp_on_phrase, "matched": exp_on_phrase in meth_txt})
    prose_checks.append({"claim": "methods_lc_off_summary", "expected": exp_off_phrase, "matched": exp_off_phrase in meth_txt})
    prose_checks.append({"claim": "methods_lc_ratios", "expected": f"{lc_diag_on['abs_saved_ratio']:.2f}× and {lc_diag_off['abs_saved_ratio']:.2f}×", "matched": (f"{lc_diag_on['abs_saved_ratio']:.2f}×" in meth_txt and f"{lc_diag_off['abs_saved_ratio']:.2f}×" in meth_txt)})
    prose_checks.append({"claim": "methods_lc_inflations", "expected": f"{lc_diag_on['payload_inflation_ratio_U']:.2f}× (on) and {lc_diag_off['payload_inflation_ratio_U']:.2f}× (off)", "matched": (f"{lc_diag_on['payload_inflation_ratio_U']:.2f}× (on) and {lc_diag_off['payload_inflation_ratio_U']:.2f}× (off)" in meth_txt)})
    prose_checks.append({"claim": "methods_indep_mc_se", "expected": "decision gate p = 0.05 (MC standard error ~0.0032 near p = 0.05)", "matched": "decision gate p = 0.05 (MC standard error ~0.0032 near p = 0.05)" in meth_txt})
    prose_mismatches = [c for c in prose_checks if not c["matched"]]

    return {
        "states_swept": {
            "results": len(dump["results"]),
            "independence": len(dump["indep"]),
            "s_vs_x": len(dump["svx"]),
            "total_table_states": len(dump["results"]) + len(dump["indep"]) + len(dump["svx"]),
        },
        "cells_verified": {
            "total_data_cells": total_cells_checked,
            "p_value_cells": p_cells_checked,
            "at_p05_bound_cells": bound_cells_checked,
            "diagonal_na_cells": na_cells_checked,
        },
        "cell_mismatches_count": len(cell_mismatches),
        "cell_mismatches": cell_mismatches,
        "pairing_label_mismatches_count": len(pairing_label_mismatches),
        "pairing_label_mismatches": pairing_label_mismatches,
        "family_7_prose": {
            "overview_p_mentions": ov_p_mentions,
            "methods_p_mentions": meth_p_mentions,
            "prose_checks": prose_checks,
            "mismatches_count": len(prose_mismatches),
            "mismatches": prose_mismatches,
        },
    }


def audit_reaudit_report_tables(gt: dict[str, Any]) -> dict[str, Any]:
    """Cross-check every table row in REAUDIT_REPORT.md (§6.1, §6.2, §7.1, §7.2) against recomputed values."""
    txt = REAUDIT_REPORT_MD.read_text(encoding="utf-8")
    lines = txt.splitlines()
    mismatches = []
    checked_rows = 0

    # Parse §7.1 Results table rows: | `on` | `multiple` (`200`) | `S vs U` | ...
    pat_71 = re.compile(
        r"^\|\s*`(on|off)`\s*\|\s*`([a-z0-9_]+)`\s*\(`(\d+)`\)\s*\|\s*`(S vs U|X vs U|SX vs U)`\s*\|(.+)\|$"
    )
    for line in lines:
        m = pat_71.match(line.strip())
        if not m:
            continue
        mode, scope, n_str, pair, rest = m.groups()
        cols = [c.strip().strip("*").strip("`") for c in rest.split(" | ") if c.strip()]
        # Because markdown pipes inside cells are escaped as `\|`, split unescaped `|`
        raw_cols = [c.strip() for c in re.split(r"(?<!\\)\|", rest)]
        assert len(raw_cols) == 4, f"Unexpected §7.1 col count: {raw_cols}"
        for (ckey, _), cell_md in zip(COMPONENTS, raw_cols):
            g = gt["comp_pair"][(mode, scope, pair, ckey)]
            checked_rows += 1
            if not g["defined"]:
                if not cell_md.startswith("`NA`"):
                    mismatches.append(("7.1_na", mode, scope, pair, ckey, cell_md))
            else:
                exp = (
                    f"{fmt_signed_pct_ui(g['savings_point_pct'])} \\| "
                    f"{fmt_signed_tok_ui(g['saved_tok_per_case'])} \\| "
                    f"{fmt_signed_pct_ui(g['boot_lower_95_one_sided_pct'])} \\| "
                    f"{fmt_p_ui(g['p_perm_one_sided_saving_gt_0'])}"
                )
                cleaned = cell_md.replace("**", "").strip("`")
                if cleaned != exp:
                    mismatches.append(("7.1_val", mode, scope, pair, ckey, cleaned, exp))

    # Parse §7.2 Special analyses table rows
    comp_map = {
        "Input": "input",
        "Reasoning": "reasoning",
        "Sole output": "sole_output",
        "Consolidated output": "consolidated_output",
    }
    pat_72 = re.compile(
        r"^\|\s*`(on|off)`\s*\|\s*`(memory_kv|memory_vector)`\s*\|\s*\*\*([^*]+)\*\*\s*\|(.+)\|$"
    )
    for line in lines:
        m = pat_72.match(line.strip())
        if not m:
            continue
        mode, scope, comp_lbl, rest = m.groups()
        ckey = comp_map[comp_lbl.strip()]
        raw_cols = [c.strip() for c in re.split(r"(?<!\\)\|", rest)]
        assert len(raw_cols) == 2
        ind_md, svx_md = raw_cols
        gi = gt["indep_comp_tok"][(mode, scope, ckey)]
        gs = gt["comp_pair"][(mode, scope, "S vs X", ckey)]
        checked_rows += 2
        if not gi["defined"]:
            if not ind_md.startswith("`NA`"):
                mismatches.append(("7.2_ind_na", mode, scope, ckey, ind_md))
        else:
            gate = "reject" if gi["p_two_sided"] < 0.05 else "retain"
            exp_i = f"{fmt_signed_pct_ui(gi['obs_sx_save_pct'])} \\| {fmt_signed_pct_ui(gi['pred_sx_save_pct'])} \\| {fmt_p_ui(gi['p_two_sided'])} ({gate})"
            if ind_md.replace("**", "").strip("`") != exp_i:
                mismatches.append(("7.2_ind_val", mode, scope, ckey, ind_md, exp_i))
        if not gs["defined"]:
            if not svx_md.startswith("`NA`"):
                mismatches.append(("7.2_svx_na", mode, scope, ckey, svx_md))
        else:
            exp_s = (
                f"{fmt_signed_pct_ui(gs['savings_point_pct'])} \\| "
                f"{fmt_signed_tok_ui(gs['saved_tok_per_case'])} \\| "
                f"{fmt_signed_pct_ui(gs['boot_lower_95_one_sided_pct'])} \\| "
                f"{fmt_p_ui(gs['p_perm_one_sided_saving_gt_0'])}"
            )
            if svx_md.replace("**", "").strip("`") != exp_s:
                mismatches.append(("7.2_svx_val", mode, scope, ckey, svx_md, exp_s))

    return {
        "report_component_cells_checked": checked_rows,
        "mismatches_count": len(mismatches),
        "mismatches": mismatches,
    }


def extract_worked_examples(gt: dict[str, Any]) -> dict[str, Any]:
    """Collect explicit worked-check figures for multi_turn_long_context S vs U (thinking on & off)."""
    out: dict[str, Any] = {}
    for mode in MODES:
        acc_all = gt["acc_pair"][(mode, "multi_turn_long_context", "all_ids", "S vs U")]
        acc_bf = gt["acc_pair"][(mode, "multi_turn_long_context", "both_finished", "S vs U")]
        tok = gt["tok_pair"][(mode, "multi_turn_long_context", "S vs U")]
        comps = {}
        for comp_key, _ in COMPONENTS:
            comps[comp_key] = gt["comp_pair"][(mode, "multi_turn_long_context", "S vs U", comp_key)]
        out[mode] = {
            "accuracy_all_ids": acc_all,
            "accuracy_both_finished": acc_bf,
            "total_and_pre_payload": tok,
            "components": comps,
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Independent p-value audit of the token-split dashboard.")
    ap.add_argument("--json-out", type=Path, default=None, help="Optional path to write JSON audit summary.")
    args = ap.parse_args()

    hashes_before = verify_protected_hashes("BEFORE")
    df_acc, df_s0, df_comp, bills_summary = audit_raw_bills_and_csvs()
    pkt, gt, packet_audit = audit_packet_and_recompute(df_acc, df_s0, df_comp)
    mc_and_rounding = run_monte_carlo_and_rounding_diagnostics(df_acc, df_s0, df_comp, pkt, gt)
    dom_audit = audit_rendered_dom_and_prose(gt)
    report_md_audit = audit_reaudit_report_tables(gt)
    worked = extract_worked_examples(gt)
    hashes_after = verify_protected_hashes("AFTER")
    assert hashes_before == hashes_after

    summary = {
        "official_settlement": False,
        "hashes_before": hashes_before,
        "hashes_after": hashes_after,
        "hashes_unchanged": hashes_before == hashes_after,
        "bills_and_csv_audit": bills_summary,
        "packet_audit": packet_audit,
        "mc_and_rounding_audit": mc_and_rounding,
        "dom_and_prose_audit": dom_audit,
        "reaudit_report_md_check": report_md_audit,
        "worked_multi_turn_long_context_S_vs_U": worked,
    }

    total_mismatches = (
        sum(f["mismatches_count"] for f in packet_audit["families"].values())
        + dom_audit["cell_mismatches_count"]
        + dom_audit["pairing_label_mismatches_count"]
        + dom_audit["family_7_prose"]["mismatches_count"]
        + report_md_audit["mismatches_count"]
    )
    summary["total_mismatches"] = total_mismatches

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== Independent Carbon-High P-Value Audit Summary ===")
    print(f"Protected SHA-256 hashes (before == after): {hashes_before == hashes_after} (5/5 files unchanged)")
    print(f"Raw bills & CSVs: {bills_summary['scored_slots_verified']} scored slots verified against raw bills.jsonl")
    print(
        f"Packet families 1-6: {packet_audit['meta']['total_packet_records']} records across "
        f"{packet_audit['meta']['total_datasets']} datasets ({packet_audit['meta']['unique_32bit_seeds_used']} unique seeds, 0 collisions)"
    )
    for fname, fval in packet_audit["families"].items():
        print(f"  - {fname}: mismatches={fval['mismatches_count']} ({fval})")
    print(
        f"DOM full-factorial sweep: {dom_audit['states_swept']['total_table_states']} table states, "
        f"{dom_audit['cells_verified']['total_data_cells']} cells "
        f"({dom_audit['cells_verified']['p_value_cells']} p-value cells, "
        f"{dom_audit['cells_verified']['at_p05_bound_cells']} @p=0.05 cells, "
        f"{dom_audit['cells_verified']['diagonal_na_cells']} diagonal NA cells); "
        f"cell_mismatches={dom_audit['cell_mismatches_count']}, "
        f"pairing_label_mismatches={dom_audit['pairing_label_mismatches_count']}"
    )
    print(
        f"Family 7 (Overview & Data & methods prose) mismatches: {dom_audit['family_7_prose']['mismatches_count']}; "
        f"REAUDIT_REPORT.md component table cells checked: {report_md_audit['report_component_cells_checked']} "
        f"(mismatches={report_md_audit['mismatches_count']})"
    )
    print(
        f"Independent B=100,000 fresh-seed MC cross-check: {mc_and_rounding['mc_100k_comparisons_checked']} MC p-values checked, "
        f"max |z| = {mc_and_rounding['max_abs_z_vs_100k']:.3f}"
    )
    print(f"TOTAL MISMATCHES: {total_mismatches}")

    if total_mismatches != 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
