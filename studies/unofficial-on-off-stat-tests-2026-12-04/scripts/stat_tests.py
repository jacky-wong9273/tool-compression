#!/usr/bin/env python3
"""Unofficial statistical hypothesis tests, thinking-on and thinking-off.

official_settlement = false. Not official, not READY.
Reads per_case_accuracy_tokens.csv (built by build_case_table.py with succeeded-run
session binding) and writes tidy test outputs under studies/consolidated-2026-12-11/raw-data/
by default (override with --data-dir).

PRNG hygiene (NB1 / M1 fix):
  Uses length-prefixed SHA-256 32-bit seeding so "perm" and "boot" (and "S|X" vs "X|S")
  never collide across resampling streams.
"""
from __future__ import annotations

import argparse
import hashlib
import math
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent
DEFAULT_DATA = REPO_ROOT / "studies" / "consolidated-2026-12-11" / "raw-data"

SEED = 20261204
B_BOOT = 10000
B_PERM = 10000
EXACT_MAX_N = 16
ARMS = ("U", "S", "X", "SX")
PAIRS = [("S", "U"), ("X", "U"), ("SX", "U"), ("S", "X"), ("S", "SX"), ("X", "SX")]
CATS = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel",
    "live_parallel_multiple", "live_irrelevance", "live_relevance",
    "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
    "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
]
MODES = ("on", "off")
LOW_POWER = {"live_parallel", "live_relevance"}
GROUPS = {
    "GROUP_single_turn": [
        "multiple", "parallel_multiple", "live_multiple", "live_parallel",
        "live_parallel_multiple", "live_irrelevance", "live_relevance",
    ],
    "GROUP_multi_turn": [
        "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
        "multi_turn_long_context",
    ],
    "GROUP_memory": ["memory_kv", "memory_vector", "memory_rec_sum"],
}


def seed_for(*keys: object) -> int:
    """Collision-free length-prefixed SHA-256 32-bit seed (resolves NB1 / M1)."""
    h = hashlib.sha256()
    for part in (SEED, *keys):
        b = str(part).encode("utf-8")
        h.update(len(b).to_bytes(4, "big") + b)
    return int.from_bytes(h.digest()[:4], "big")


def rng_for(*keys: object) -> np.random.Generator:
    return np.random.default_rng(seed_for(*keys))


def mcnemar_exact_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return float(min(1.0, 2.0 * tail))


def accuracy_test(df: pd.DataFrame, a: str, b: str, rule: str) -> dict:
    if rule == "all_ids":
        sub = df
        ya = sub[f"correct_allids_{a}"].to_numpy(int)
        yb = sub[f"correct_allids_{b}"].to_numpy(int)
    else:
        sub = df[(df[f"finished_{a}"] == 1) & (df[f"finished_{b}"] == 1)]
        ya = sub[f"correct_{a}"].to_numpy(int)
        yb = sub[f"correct_{b}"].to_numpy(int)
    n = len(sub)
    ca, cb = int(ya.sum()), int(yb.sum())
    disc_ab = int(((ya == 1) & (yb == 0)).sum())
    disc_ba = int(((ya == 0) & (yb == 1)).sum())
    p = mcnemar_exact_two_sided(disc_ab, disc_ba)
    return {
        "n": n, "correct_A": ca, "correct_B": cb,
        "acc_A_pct": 100.0 * ca / n if n else None,
        "acc_B_pct": 100.0 * cb / n if n else None,
        "delta_pp_A_minus_B": 100.0 * (ca - cb) / n if n else None,
        "discordant_A_correct_B_wrong": disc_ab,
        "discordant_A_wrong_B_correct": disc_ba,
        "discordant_total": disc_ab + disc_ba,
        "p_two_sided": p,
    }


def _savings(sa: np.ndarray, sb: np.ndarray) -> np.ndarray:
    return 1.0 - sa / sb


def token_test(df: pd.DataFrame, a: str, b: str, key: str, field: str = "total_tokens") -> dict:
    sub = df[(df[f"finished_{a}"] == 1) & (df[f"finished_{b}"] == 1)]
    ta = pd.to_numeric(sub[f"{field}_{a}"]).to_numpy(float)
    tb = pd.to_numeric(sub[f"{field}_{b}"]).to_numpy(float)
    n = len(sub)
    obs = 1.0 - float(ta.sum() / tb.sum())
    if n <= EXACT_MAX_N:
        masks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1).astype(float)
        perm_kind = f"exact_{2**n}_sign_flips"
    else:
        g = rng_for("perm", key)
        masks = g.integers(0, 2, size=(B_PERM, n)).astype(float)
        perm_kind = f"monte_carlo_{B_PERM}"
    half_sum = (ta + tb) / 2.0
    half_diff = (ta - tb) / 2.0
    new_a = half_sum[None, :] + (1.0 - 2.0 * masks) * half_diff[None, :]
    new_b = half_sum[None, :] - (1.0 - 2.0 * masks) * half_diff[None, :]
    perm_sav = _savings(new_a.sum(1), new_b.sum(1))
    if n <= EXACT_MAX_N:
        p_perm = float(np.mean(perm_sav >= obs - 1e-12))
    else:
        p_perm = float((1 + np.sum(perm_sav >= obs - 1e-12)) / (B_PERM + 1))
    g = rng_for("boot", key)
    idx = g.integers(0, n, size=(B_BOOT, n))
    boot = _savings(ta[idx].sum(1), tb[idx].sum(1))
    lo95_one = float(np.quantile(boot, 0.05))
    lo95_two = float(np.quantile(boot, 0.025))
    hi95_two = float(np.quantile(boot, 0.975))
    p_boot_gt0 = float((1 + np.sum(boot <= 0)) / (B_BOOT + 1))
    return {
        "n": n, "sum_A": int(ta.sum()), "sum_B": int(tb.sum()),
        "savings_point": float(obs), "savings_point_pct": float(100.0 * obs),
        "perm_kind": perm_kind, "p_perm_one_sided_saving_gt_0": p_perm,
        "boot_lower_95_one_sided": lo95_one, "boot_lower_95_one_sided_pct": 100.0 * lo95_one,
        "boot_ci95_two_sided_low": lo95_two, "boot_ci95_two_sided_high": hi95_two,
        "p_boot_one_sided_saving_gt_0": p_boot_gt0,
        "_boot": boot,
    }


def vs_threshold(boot: np.ndarray, obs: float, thr: float = 0.15) -> dict:
    p_gt = float((1 + np.sum(boot <= thr)) / (B_BOOT + 1))
    p_lt = float((1 + np.sum(boot >= thr)) / (B_BOOT + 1))
    return {
        "threshold": thr,
        "p_one_sided_gt_threshold": p_gt,
        "p_two_sided_equal_threshold": float(min(1.0, 2.0 * min(p_gt, p_lt))),
        "boot_lower_95_one_sided_minus_threshold": float(np.quantile(boot, 0.05) - thr),
    }


def token_independence(df: pd.DataFrame, key: str) -> dict:
    sub = df[(df.finished_U == 1) & (df.finished_S == 1) & (df.finished_X == 1) & (df.finished_SX == 1)]
    T = {a: pd.to_numeric(sub[f"total_tokens_{a}"]).to_numpy(float) for a in ARMS}
    n = len(sub)

    def stat(idx=None):
        s = {a: (T[a] if idx is None else T[a][idx]).sum(axis=-1) for a in ARMS}
        return np.log(s["SX"]) + np.log(s["U"]) - np.log(s["S"]) - np.log(s["X"])

    obs = float(stat())
    g = rng_for("indep_tok", key)
    idx = g.integers(0, n, size=(B_BOOT, n))
    boot = stat(idx)
    p_gt = float((1 + np.sum(boot <= 0)) / (B_BOOT + 1))
    p_lt = float((1 + np.sum(boot >= 0)) / (B_BOOT + 1))
    rU, rS, rX, rSX = (float(T[a].sum()) for a in ("U", "S", "X", "SX"))
    pred_ratio = (rS / rU) * (rX / rU)
    return {
        "n": n,
        "ratio_S_over_U": rS / rU, "ratio_X_over_U": rX / rU, "ratio_SX_over_U": rSX / rU,
        "predicted_ratio_SX_over_U_if_multiplicative": pred_ratio,
        "log_interaction": obs,
        "interaction_ratio_observed_over_predicted": math.exp(obs),
        "observed_SX_savings_pct": 100.0 * (1.0 - rSX / rU),
        "predicted_SX_savings_pct_if_multiplicative": 100.0 * (1.0 - pred_ratio),
        "boot_log_interaction_ci95_low": float(np.quantile(boot, 0.025)),
        "boot_log_interaction_ci95_high": float(np.quantile(boot, 0.975)),
        "p_two_sided": float(min(1.0, 2.0 * min(p_gt, p_lt))),
    }


def accuracy_independence_multiplicative(df: pd.DataFrame, mode: str, scope: str, rule: str) -> dict:
    """Multiplicative 4-arm accuracy independence matching METHODS.md and dashboard.html."""
    all_four_finished = bool(
        ((df.finished_U == 1) & (df.finished_S == 1) & (df.finished_X == 1) & (df.finished_SX == 1)).all()
    )
    identical_data = all_four_finished and all(
        (df[f"correct_allids_{a}"] == df[f"correct_{a}"]).all() for a in ARMS
    )
    seed_rule = "all_ids" if identical_data else rule
    if rule == "all_ids":
        sub = df
        y = {a: sub[f"correct_allids_{a}"].to_numpy(float) for a in ARMS}
    else:
        sub = df[(df.finished_U == 1) & (df.finished_S == 1) & (df.finished_X == 1) & (df.finished_SX == 1)]
        y = {a: sub[f"correct_{a}"].to_numpy(float) for a in ARMS}
    n = len(sub)
    c = {a: int(y[a].sum()) for a in ARMS}
    acc = {a: float(c[a] / n) for a in ARMS}
    has_pos = all(c[a] > 0 for a in ARMS)
    pred_acc = (acc["S"] * acc["X"]) / acc["U"] if acc["U"] > 0 else None
    obs_log = (math.log(c["SX"]) + math.log(c["U"]) - math.log(c["S"]) - math.log(c["X"])) if has_pos else None

    g = rng_for("indep_acc_mult", f"{mode}|{scope}|{seed_rule}")
    idx = g.integers(0, n, size=(B_BOOT, n))
    s = {a: y[a][idx].sum(axis=-1) for a in ARMS}
    valid = (s["U"] > 0) & (s["S"] > 0) & (s["X"] > 0) & (s["SX"] > 0)
    b_used = int(valid.sum())
    if b_used > 0 and obs_log is not None:
        boot = np.log(s["SX"][valid]) + np.log(s["U"][valid]) - np.log(s["S"][valid]) - np.log(s["X"][valid])
        p_gt = float((1 + np.sum(boot <= 0.0)) / (b_used + 1))
        p_lt = float((1 + np.sum(boot >= 0.0)) / (b_used + 1))
        ci_lo = float(np.quantile(boot, 0.025))
        ci_hi = float(np.quantile(boot, 0.975))
        p_mult = float(min(1.0, 2.0 * min(p_gt, p_lt)))
        ratio_obs_pred = math.exp(obs_log)
    else:
        ci_lo = ci_hi = p_mult = ratio_obs_pred = None

    return {
        "n": n,
        "correct_U": c["U"], "correct_S": c["S"], "correct_X": c["X"], "correct_SX": c["SX"],
        "acc_U": acc["U"], "acc_S": acc["S"], "acc_X": acc["X"], "acc_SX": acc["SX"],
        "predicted_acc_SX_if_multiplicative": pred_acc,
        "log_interaction": obs_log,
        "interaction_ratio_observed_over_predicted": ratio_obs_pred,
        "boot_log_interaction_ci95_low": ci_lo,
        "boot_log_interaction_ci95_high": ci_hi,
        "boot_draws_used": b_used,
        "p_two_sided": p_mult,
        "hypothesis": "H0: acc_SX * acc_U = acc_S * acc_X (multiplicative on correct counts)",
    }


def bh(pvals: list[float]) -> list[float]:
    p = np.asarray(pvals, float)
    m = len(p)
    order = np.argsort(p)
    ranked = p[order] * m / (np.arange(m) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(m)
    out[order] = np.minimum(ranked, 1.0)
    return out.tolist()


def four_arm_mask(df: pd.DataFrame) -> pd.Series:
    return (df.finished_U == 1) & (df.finished_S == 1) & (df.finished_X == 1) & (df.finished_SX == 1)


def scopes(df: pd.DataFrame, extra: bool = False):
    for c in CATS:
        yield c, df[df.category == c]
    yield "POOLED_ALL_SCORING", df
    if extra:
        cc = df[four_arm_mask(df)]
        if len(cc) != len(df):
            yield "POOLED_FOUR_ARM_COMPLETE_CASE", cc
        for g, cats in GROUPS.items():
            yield g, df[df.category.isin(cats)]
        for c in ("memory_vector", "memory_kv"):
            sub = df[df.category == c]
            top = pd.to_numeric(sub["total_tokens_U"]).idxmax()
            yield f"SENSITIVITY_{c}_excluding_largest_U_case__{sub.loc[top, 'case_id']}", sub.drop(index=top)


def run_stat_tests(data_dir: Path) -> tuple[int, int]:
    df = pd.read_csv(data_dir / "per_case_accuracy_tokens.csv")
    df["x_cue_present"] = df["x_fired"].fillna(df["sx_x_fired"])
    both = df["x_fired"].notna() & df["sx_x_fired"].notna()
    disagree = int((df.loc[both, "x_fired"] != df.loc[both, "sx_x_fired"]).sum())
    if disagree or df["x_cue_present"].isna().any():
        raise SystemExit(f"x cue flag problem: disagree={disagree} unknown={int(df['x_cue_present'].isna().sum())}")

    acc_rows, tok_rows, thr_rows, ind_tok_rows, ind_acc_rows = [], [], [], [], []
    for mode in MODES:
        dm = df[df.thinking_mode == mode]
        for scope, ds in scopes(dm, extra=True):
            for a, b in PAIRS:
                rules = ["all_ids"] if mode == "on" else ["all_ids", "both_finished"]
                for rule in rules:
                    r = accuracy_test(ds, a, b, rule)
                    acc_rows.append({
                        "thinking_mode": mode, "scope": scope, "pairing_rule": rule,
                        "arm_A": a, "arm_B": b, "pair": f"{a} vs {b}",
                        "low_power_flag": scope in LOW_POWER,
                        "official_settlement": False, **r,
                    })
                t = token_test(ds, a, b, key=f"{mode}|{scope}|{a}|{b}")
                boot = t.pop("_boot")
                tok_rows.append({
                    "thinking_mode": mode, "scope": scope, "arm_A": a, "arm_B": b,
                    "pair": f"{a} vs {b}", "token_field": "total_tokens",
                    "pairing_rule": "both_finished",
                    "low_power_flag": scope in LOW_POWER,
                    "official_settlement": False, **t,
                })
                if (a, b) == ("S", "U"):
                    thr_rows.append({
                        "thinking_mode": mode, "scope": scope, "pair": "S vs U",
                        "n": t["n"], "savings_point_pct": t["savings_point_pct"],
                        "boot_lower_95_one_sided_pct": t["boot_lower_95_one_sided_pct"],
                        "official_settlement": False,
                        **{k: v for k, v in vs_threshold(boot, t["savings_point"]).items()},
                    })
            ind_tok_rows.append({
                "thinking_mode": mode, "scope": scope, "official_settlement": False,
                **token_independence(ds, key=f"{mode}|{scope}"),
            })
            for rule in (["all_ids"] if mode == "on" else ["all_ids", "both_finished"]):
                ind_acc_rows.append({
                    "thinking_mode": mode, "scope": scope, "pairing_rule": rule,
                    "official_settlement": False,
                    **accuracy_independence_multiplicative(ds, mode, scope, rule),
                })

    acc = pd.DataFrame(acc_rows)
    tok = pd.DataFrame(tok_rows)
    acc["p_bh_fdr"] = np.nan
    for _, g in acc.groupby(["thinking_mode", "pairing_rule"]):
        acc.loc[g.index, "p_bh_fdr"] = bh(g["p_two_sided"].tolist())
    tok["p_bh_fdr"] = np.nan
    for _, g in tok.groupby(["thinking_mode"]):
        tok.loc[g.index, "p_bh_fdr"] = bh(g["p_perm_one_sided_saving_gt_0"].tolist())

    strata_rows_acc, strata_rows_tok = [], []

    def strata(dm_sub):
        yield "X_cue_present", dm_sub[dm_sub.x_cue_present == 1]
        yield "X_cue_absent", dm_sub[dm_sub.x_cue_present == 0]
        yield "X_cue_present_single_turn_only", dm_sub[(dm_sub.x_cue_present == 1) & (~dm_sub.category.isin(["memory_kv", "memory_vector"]))]
        yield "X_cue_present_memory_kv_plus_vector", dm_sub[dm_sub.category.isin(["memory_kv", "memory_vector"])]
        yield "X_cue_absent_excluding_memory_rec_sum", dm_sub[(dm_sub.x_cue_present == 0) & (dm_sub.category != "memory_rec_sum")]

    for mode in MODES:
        dm = df[df.thinking_mode == mode]
        for sname, ds in strata(dm):
            for a, b in PAIRS:
                for rule in (["all_ids"] if mode == "on" else ["all_ids", "both_finished"]):
                    strata_rows_acc.append({
                        "thinking_mode": mode, "stratum": sname, "pairing_rule": rule,
                        "arm_A": a, "arm_B": b, "pair": f"{a} vs {b}",
                        "official_settlement": False, **accuracy_test(ds, a, b, rule),
                    })
                t = token_test(ds, a, b, key=f"strata|{mode}|{sname}|{a}|{b}")
                t.pop("_boot")
                strata_rows_tok.append({
                    "thinking_mode": mode, "stratum": sname, "arm_A": a, "arm_B": b,
                    "pair": f"{a} vs {b}", "official_settlement": False, **t,
                })
            strata_rows_tok.append({
                "thinking_mode": mode, "stratum": sname, "pair": "INDEPENDENCE_TOKENS",
                "official_settlement": False, **token_independence(ds, key=f"strata_ind|{mode}|{sname}"),
            })

    fire_rows = []
    prompt_rows = []
    for mode in MODES:
        dm = df[df.thinking_mode == mode]
        for scope, ds in scopes(dm, extra=True):
            t = token_test(ds, "S", "U", key=f"prompt|{mode}|{scope}|S|U", field="prompt_tokens")
            boot = t.pop("_boot")
            prompt_rows.append({
                "thinking_mode": mode, "scope": scope, "pair": "S vs U",
                "token_field": "prompt_tokens", "official_settlement": False, **t,
                **{k: v for k, v in vs_threshold(boot, t["savings_point"]).items() if k != "threshold"},
            })
        for scope, ds in scopes(dm):
            fire_rows.append({
                "thinking_mode": mode, "scope": scope, "n_scoring": len(ds),
                "x_cue_present_cases": int((ds.x_cue_present == 1).sum()),
                "x_cue_present_pct": 100.0 * float((ds.x_cue_present == 1).mean()),
                "s_changed_cases_known": int(ds.s_changed.notna().sum()),
                "s_changed_cases": int((ds.s_changed == 1).sum()),
                "official_settlement": False,
            })

    pd.DataFrame(prompt_rows).to_csv(data_dir / "s_vs_u_prompt_token_tests.csv", index=False)
    acc.to_csv(data_dir / "accuracy_pairwise_tests.csv", index=False)
    tok.to_csv(data_dir / "token_pairwise_tests.csv", index=False)
    pd.DataFrame(thr_rows).to_csv(data_dir / "s_vs_u_15pct_tests.csv", index=False)
    pd.DataFrame(ind_tok_rows).to_csv(data_dir / "independence_tokens.csv", index=False)
    pd.DataFrame(ind_acc_rows).to_csv(data_dir / "independence_accuracy.csv", index=False)
    pd.DataFrame(strata_rows_acc).to_csv(data_dir / "xfire_strata_accuracy_tests.csv", index=False)
    pd.DataFrame(strata_rows_tok).to_csv(data_dir / "xfire_strata_token_tests.csv", index=False)
    pd.DataFrame(fire_rows).to_csv(data_dir / "xfire_summary_by_set.csv", index=False)
    return len(acc), len(tok)


def main() -> None:
    ap = argparse.ArgumentParser(description="Compute tidy statistical test tables from per_case_accuracy_tokens.csv.")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    args = ap.parse_args()
    n_acc, n_tok = run_stat_tests(args.data_dir)
    print(f"done acc={n_acc} tok={n_tok} in {args.data_dir}")


if __name__ == "__main__":
    main()
