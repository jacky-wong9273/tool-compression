#!/usr/bin/env python3
"""Generate supporting tables for the Carbon long-context token-save review.

Strictly read-only on all input directories:
  - /workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv
  - /workspace/tc-dashboard-fix/src/data/{token_vs_control,token_threshold_tests,s_vs_x_tokens,s_vs_x_token_thresholds}.csv
  - /home/box/cos/unofficial-full-set-thinking-{on,off}-*/thinking-{on,off}/bills.jsonl (read-only Tier-2 calibration check)

Writes outputs ONLY under /workspace/tc-long-context-carbon/tables/.
official_settlement = False on all rows. Not READY, not official results.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

OUT_DIR = Path("/workspace/tc-long-context-carbon/tables")
OUT_DIR.mkdir(parents=True, exist_ok=True)

RAW_CSV = Path("/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv")
FIX_DATA = Path("/workspace/tc-dashboard-fix/src/data")
PACKETS = {
    "on": Path("/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830/thinking-on"),
    "off": Path("/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226/thinking-off"),
}

SEED = 20261204
B_BOOT = 10000
B_PERM = 10000
EXACT_MAX_N = 16

CATS = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel",
    "live_parallel_multiple", "live_irrelevance", "live_relevance",
    "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
    "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
]
MT_CATS = ["multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param", "multi_turn_long_context"]
X_FULL_SETS = {"memory_kv", "memory_vector"}


def rng_for(*keys) -> np.random.Generator:
    s = SEED
    for k in keys:
        s = (s * 1000003 + sum(ord(c) for c in str(k))) % (2**32)
    return np.random.default_rng(s)


def sign_test_one_sided_gt0(diffs_b_minus_a: np.ndarray) -> tuple[int, int, int, float]:
    pos = int(np.sum(diffs_b_minus_a > 0))
    neg = int(np.sum(diffs_b_minus_a < 0))
    ties = int(np.sum(diffs_b_minus_a == 0))
    m = pos + neg
    if m == 0:
        return pos, neg, ties, 1.0
    tail = sum(math.comb(m, k) for k in range(pos, m + 1)) / (2**m)
    return pos, neg, ties, float(min(1.0, tail))


def locked_token_stats(sub: pd.DataFrame, a: str, b: str, key: str, field: str = "total_tokens") -> dict:
    """Exact reproduction of stat_tests.py token_test + vs_threshold."""
    p = sub[(sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)]
    ta = pd.to_numeric(p[f"{field}_{a}"]).to_numpy(float)
    tb = pd.to_numeric(p[f"{field}_{b}"]).to_numpy(float)
    n = len(p)
    obs = 1.0 - ta.sum() / tb.sum()

    if n <= EXACT_MAX_N:
        masks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1).astype(float)
    else:
        g = rng_for("perm", key)
        masks = g.integers(0, 2, size=(B_PERM, n)).astype(float)
    half_sum = (ta + tb) / 2.0
    half_diff = (ta - tb) / 2.0  # matches stat_tests.py bit-for-bit
    new_a = half_sum[None, :] + (1.0 - 2.0 * masks) * half_diff[None, :]
    new_b = half_sum[None, :] - (1.0 - 2.0 * masks) * half_diff[None, :]
    perm_sav = 1.0 - new_a.sum(1) / new_b.sum(1)
    if n <= EXACT_MAX_N:
        p_perm = float(np.mean(perm_sav >= obs - 1e-12))
    else:
        p_perm = float((1 + np.sum(perm_sav >= obs - 1e-12)) / (B_PERM + 1))

    g = rng_for("boot", key)
    idx = g.integers(0, n, size=(B_BOOT, n))
    boot = 1.0 - ta[idx].sum(1) / tb[idx].sum(1)
    return {
        "n": n,
        "sum_A": int(ta.sum()),
        "sum_B": int(tb.sum()),
        "obs_pct": 100.0 * float(obs),
        "boot_sd_pct": 100.0 * float(np.std(boot, ddof=1)),
        "lo95_1s_pct": 100.0 * float(np.quantile(boot, 0.05)),
        "ci95_2s_low_pct": 100.0 * float(np.quantile(boot, 0.025)),
        "ci95_2s_high_pct": 100.0 * float(np.quantile(boot, 0.975)),
        "p_perm_gt0": p_perm,
        "p_boot_gt0": float((1 + np.sum(boot <= 0.0)) / (B_BOOT + 1)),
        "p_boot_gt10": float((1 + np.sum(boot <= 0.10)) / (B_BOOT + 1)),
        "p_boot_gt15": float((1 + np.sum(boot <= 0.15)) / (B_BOOT + 1)),
        "p_boot_gt20": float((1 + np.sum(boot <= 0.20)) / (B_BOOT + 1)),
    }


def load_t0s0_and_traces(scoring_ids: set[str]) -> dict:
    out = {}
    for mode, root in PACKETS.items():
        first_t0s0 = defaultdict(dict)
        sum_t0s0 = defaultdict(lambda: defaultdict(int))
        traces = defaultdict(lambda: defaultdict(list))
        with (root / "bills.jsonl").open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                cid = r["case_id"]
                if cid not in scoring_ids:
                    continue
                arm = r["arm"]
                t, s = int(r["turn"]), int(r["step"])
                pt = int(r["prompt_tokens"])
                traces[cid][arm].append(((t, s), pt))
                if t == 0 and s == 0:
                    sum_t0s0[cid][arm] += pt
                    if arm not in first_t0s0[cid]:
                        first_t0s0[cid][arm] = pt
        out[mode] = {"first_t0s0": first_t0s0, "sum_t0s0": sum_t0s0, "traces": traces}
    return out


def main() -> None:
    df = pd.read_csv(RAW_CSV)
    tok_ctrl = pd.read_csv(FIX_DATA / "token_vs_control.csv")
    thr_ctrl = pd.read_csv(FIX_DATA / "token_threshold_tests.csv")
    svx_tok = pd.read_csv(FIX_DATA / "s_vs_x_tokens.csv")
    svx_thr = pd.read_csv(FIX_DATA / "s_vs_x_token_thresholds.csv")

    scoring_ids = set(df["case_id"].unique())
    up = load_t0s0_and_traces(scoring_ids)

    # ------------------------------------------------------------------
    # Table 1: multi_turn_long_context_vs_base_audit.csv (8 rows)
    # ------------------------------------------------------------------
    mt_rows = []
    for mode in ("on", "off"):
        for cat in MT_CATS:
            sub = df[(df.thinking_mode == mode) & (df.category == cat) & (df.finished_U == 1) & (df.finished_S == 1)]
            n = len(sub)
            tu = sub["total_tokens_U"].to_numpy(float)
            ts = sub["total_tokens_S"].to_numpy(float)
            pu = sub["prompt_tokens_U"].to_numpy(float)
            ps = sub["prompt_tokens_S"].to_numpy(float)
            ou = sub["output_tokens_U"].to_numpy(float)
            os_ = sub["output_tokens_S"].to_numpy(float)
            bu = sub["bills_U"].to_numpy(float)
            bs = sub["bills_S"].to_numpy(float)

            st_tot = locked_token_stats(sub, "S", "U", key=f"{mode}|{cat}|S|U", field="total_tokens")
            st_prm = locked_token_stats(sub, "S", "U", key=f"prompt|{mode}|{cat}|S|U", field="prompt_tokens")

            # Verify exact match with dashboard fix CSVs
            pub_t = tok_ctrl[(tok_ctrl.thinking_mode == mode) & (tok_ctrl.scope == cat) & (tok_ctrl.pair == "S vs U")].iloc[0]
            assert abs(st_tot["p_perm_gt0"] - float(pub_t["p_perm_one_sided_saving_gt_0"])) < 1e-12
            assert abs(st_tot["lo95_1s_pct"] - float(pub_t["boot_lower_95_one_sided_pct"])) < 1e-9

            pbar_u_case = pu / bu
            pbar_s_case = ps / bs
            oaxaca_rate = float(np.sum(0.5 * (bu + bs) * (pbar_u_case - pbar_s_case)))
            oaxaca_step = float(np.sum(0.5 * (pbar_u_case + pbar_s_case) * (bu - bs)))
            oaxaca_out = float(np.sum(ou - os_))

            case_pct = 100.0 * (1.0 - ts / tu)
            wins, losses, ties, p_sign = sign_test_one_sided_gt0(tu - ts)
            max_idx = int(np.argmax(tu))
            keep = np.ones(n, dtype=bool)
            keep[max_idx] = False
            trim1_pct = 100.0 * (1.0 - ts[keep].sum() / tu[keep].sum())

            # Tier-2 upstream bills.jsonl calibration
            t0_u_uniq = sum(up[mode]["first_t0s0"][cid]["U"] for cid in sub["case_id"])
            t0_s_uniq = sum(up[mode]["first_t0s0"][cid]["S"] for cid in sub["case_id"])
            t0_s_summed = sum(up[mode]["sum_t0s0"][cid]["S"] for cid in sub["case_id"])
            pure_tool_est = sum(
                float(r["bills_U"]) * (up[mode]["first_t0s0"][r["case_id"]]["U"] - up[mode]["first_t0s0"][r["case_id"]]["S"])
                for _, r in sub.iterrows()
            )

            mt_rows.append({
                "thinking_mode": mode,
                "category": cat,
                "n_paired": n,
                "sum_total_U": int(tu.sum()),
                "sum_total_S": int(ts.sum()),
                "abs_total_saved": int(tu.sum() - ts.sum()),
                "mean_total_U_per_case": round(float(tu.mean()), 1),
                "mean_total_saved_per_case": round(float((tu - ts).mean()), 1),
                "sum_prompt_U": int(pu.sum()),
                "sum_prompt_S": int(ps.sum()),
                "prompt_share_of_total_U_pct": round(100.0 * float(pu.sum() / tu.sum()), 3),
                "abs_prompt_saved": int(pu.sum() - ps.sum()),
                "sum_output_U": int(ou.sum()),
                "sum_output_S": int(os_.sum()),
                "abs_output_saved": int(ou.sum() - os_.sum()),
                "sum_bills_U": int(bu.sum()),
                "sum_bills_S": int(bs.sum()),
                "mean_bills_U": round(float(bu.mean()), 3),
                "mean_bills_S": round(float(bs.mean()), 3),
                "mean_prompt_U_per_bill": round(float(pu.sum() / bu.sum()), 2),
                "mean_prompt_S_per_bill": round(float(ps.sum() / bs.sum()), 2),
                "prompt_rate_diff_per_bill": round(float(pu.sum() / bu.sum() - ps.sum() / bs.sum()), 2),
                "oaxaca_rate_effect_tokens": round(oaxaca_rate, 1),
                "oaxaca_step_effect_tokens": round(oaxaca_step, 1),
                "oaxaca_output_effect_tokens": round(oaxaca_out, 1),
                "cohort_total_savings_pct": round(st_tot["obs_pct"], 3),
                "cohort_prompt_savings_pct": round(st_prm["obs_pct"], 3),
                "boot_sd_total_savings_pct": round(st_tot["boot_sd_pct"], 3),
                "boot_lower_95_one_sided_pct": round(st_tot["lo95_1s_pct"], 3),
                "boot_ci95_two_sided_low_pct": round(st_tot["ci95_2s_low_pct"], 3),
                "boot_ci95_two_sided_high_pct": round(st_tot["ci95_2s_high_pct"], 3),
                "p_perm_gt_0pct": round(st_tot["p_perm_gt0"], 6),
                "p_boot_gt_0pct": round(st_tot["p_boot_gt0"], 6),
                "p_boot_gt_10pct": round(st_tot["p_boot_gt10"], 6),
                "p_boot_gt_15pct": round(st_tot["p_boot_gt15"], 6),
                "p_boot_gt_20pct": round(st_tot["p_boot_gt20"], 6),
                "p_prompt_boot_gt_10pct": round(st_prm["p_boot_gt10"], 6),
                "p_prompt_boot_gt_15pct": round(st_prm["p_boot_gt15"], 6),
                "median_case_savings_pct": round(float(np.median(case_pct)), 3),
                "iqr25_case_savings_pct": round(float(np.quantile(case_pct, 0.25)), 3),
                "iqr75_case_savings_pct": round(float(np.quantile(case_pct, 0.75)), 3),
                "cases_S_lt_U": wins,
                "cases_S_gt_U": losses,
                "win_rate_pct": round(100.0 * wins / n, 2),
                "p_sign_test_gt_0": float(f"{p_sign:.6e}"),
                "per_case_diff_sd_tokens": round(float(np.std(tu - ts, ddof=1)), 1),
                "top1_U_case_share_pct": round(100.0 * float(tu[max_idx] / tu.sum()), 3),
                "trim_top1_U_savings_pct": round(trim1_pct, 3),
                "upstream_unique_t0s0_prompt_U": t0_u_uniq,
                "upstream_unique_t0s0_prompt_S": t0_s_uniq,
                "upstream_t0s0_tool_saved": t0_u_uniq - t0_s_uniq,
                "upstream_t0s0_savings_pct": round(100.0 * (1.0 - t0_s_uniq / t0_u_uniq), 3),
                "upstream_summed_t0s0_bills_S": t0_s_summed,
                "upstream_pure_tool_compression_est_tokens": round(pure_tool_est, 1),
                "upstream_pure_tool_share_of_total_U_pct": round(100.0 * pure_tool_est / float(tu.sum()), 3),
                "upstream_residual_trajectory_payload_tokens": round(float(tu.sum() - ts.sum()) - pure_tool_est, 1),
                "official_settlement": False,
            })

    mt_df = pd.DataFrame(mt_rows)
    mt_df.to_csv(OUT_DIR / "multi_turn_long_context_vs_base_audit.csv", index=False)

    # ------------------------------------------------------------------
    # Table 2: all_sets_candidate_presentations.csv (40 rows: all numeric dashboard token rows)
    # ------------------------------------------------------------------
    cand_rows = []
    pair_specs = []
    for mode in ("on", "off"):
        for cat in CATS:
            pair_specs.append(("Results", mode, cat, "S", "U"))
            if cat in X_FULL_SETS:
                pair_specs.append(("Results", mode, cat, "X", "U"))
                pair_specs.append(("Results", mode, cat, "SX", "U"))
        for cat in sorted(X_FULL_SETS):
            pair_specs.append(("S vs X", mode, cat, "S", "X"))

    for view_name, mode, cat, a, b in pair_specs:
        sub_all = df[(df.thinking_mode == mode) & (df.category == cat)]
        sub = sub_all[(sub_all[f"finished_{a}"] == 1) & (sub_all[f"finished_{b}"] == 1)]
        n = len(sub)
        ta = sub[f"total_tokens_{a}"].to_numpy(float)
        tb = sub[f"total_tokens_{b}"].to_numpy(float)
        pa = sub[f"prompt_tokens_{a}"].to_numpy(float)
        pb = sub[f"prompt_tokens_{b}"].to_numpy(float)
        ba = sub[f"bills_{a}"].to_numpy(float)
        bb = sub[f"bills_{b}"].to_numpy(float)

        st = locked_token_stats(sub_all, a, b, key=f"{mode}|{cat}|{a}|{b}", field="total_tokens")

        # Cross-check against dashboard fix CSVs
        if view_name == "Results":
            ref_tok = tok_ctrl[(tok_ctrl.thinking_mode == mode) & (tok_ctrl.scope == cat) & (tok_ctrl.pair == f"{a} vs {b}")].iloc[0]
            ref_thr = thr_ctrl[(thr_ctrl.thinking_mode == mode) & (thr_ctrl.scope == cat) & (thr_ctrl.pair == f"{a} vs {b}")]
        else:
            ref_tok = svx_tok[(svx_tok.thinking_mode == mode) & (svx_tok.scope == cat)].iloc[0]
            ref_thr = svx_thr[(svx_thr.thinking_mode == mode) & (svx_thr.scope == cat)]

        assert abs(st["p_perm_gt0"] - float(ref_tok["p_perm_one_sided_saving_gt_0"])) < 1e-12
        assert abs(st["lo95_1s_pct"] - float(ref_tok["boot_lower_95_one_sided_pct"])) < 1e-9
        for thr_val, key_p in [(0.10, "p_boot_gt10"), (0.15, "p_boot_gt15"), (0.20, "p_boot_gt20")]:
            exp_p = float(ref_thr[ref_thr.threshold == thr_val].iloc[0]["p_one_sided_gt_threshold"])
            assert abs(st[key_p] - exp_p) < 1e-12

        case_pct = 100.0 * (1.0 - ta / tb)
        wins, losses, ties, p_sign = sign_test_one_sided_gt0(tb - ta)

        pbar_a = pa / ba
        pbar_b = pb / bb
        oaxaca_rate = float(np.sum(0.5 * (ba + bb) * (pbar_b - pbar_a)))
        oaxaca_rate_per_b_step = oaxaca_rate / float(bb.sum())

        t0_b = sum(up[mode]["first_t0s0"][cid][b] for cid in sub["case_id"])
        t0_a = sum(up[mode]["first_t0s0"][cid][a] for cid in sub["case_id"])
        t0_save_pct = 100.0 * (1.0 - t0_a / t0_b) if t0_b > 0 else float("nan")

        cand_rows.append({
            "dashboard_view": view_name,
            "thinking_mode": mode,
            "set": cat,
            "pair": f"{a} vs {b}",
            "n_paired": n,
            "current_p_gt_10pct": round(st["p_boot_gt10"], 6),
            "current_p_gt_15pct": round(st["p_boot_gt15"], 6),
            "current_p_gt_20pct": round(st["p_boot_gt20"], 6),
            "current_at_p05_pct": round(st["lo95_1s_pct"], 2),
            "opt1_save_point_pct": round(st["obs_pct"], 2),
            "opt1_saved_tok_per_case": round(float((tb.sum() - ta.sum()) / n), 1),
            "opt1_at_p05_pct": round(st["lo95_1s_pct"], 2),
            "opt1_p_perm_gt_0pct": round(st["p_perm_gt0"], 6),
            "tooltip_base_B_tok_per_case": round(float(tb.sum() / n), 1),
            "tooltip_base_B_tok_per_step": round(float(tb.sum() / bb.sum()), 1),
            "opt2_saved_tok_per_B_step": round(float((tb.sum() - ta.sum()) / bb.sum()), 1),
            "opt3_median_case_save_pct": round(float(np.median(case_pct)), 2),
            "opt3_win_rate_pct": round(100.0 * wins / n, 1),
            "opt3_cases_saved_over_n": f"{wins}/{n}",
            "opt3_p_sign_gt_0": float(f"{p_sign:.6e}"),
            "opt4_upstream_step0_prompt_save_pct": round(t0_save_pct, 2),
            "opt5_oaxaca_rate_tok_per_B_step": round(oaxaca_rate_per_b_step, 1),
            "official_settlement": False,
        })

    cand_df = pd.DataFrame(cand_rows)
    cand_df.to_csv(OUT_DIR / "all_sets_candidate_presentations.csv", index=False)

    # ------------------------------------------------------------------
    # Table 3: paired_scenario_dilution_diagnostics.csv
    # ------------------------------------------------------------------
    dil_rows = []
    for mode in ("on", "off"):
        b_df = df[(df.thinking_mode == mode) & (df.category == "multi_turn_base")].copy()
        l_df = df[(df.thinking_mode == mode) & (df.category == "multi_turn_long_context")].copy()
        b_df["idx"] = b_df["case_id"].map(lambda s: int(s.split("_")[-1]))
        l_df["idx"] = l_df["case_id"].map(lambda s: int(s.split("_")[-1]))
        m = b_df.merge(l_df, on="idx", suffixes=("_base", "_lc"))

        # Identify payload-matched trajectory subset inside multi_turn_long_context (from Tier-2 bills.jsonl)
        matched_lc_ids = set()
        for _, r in l_df.iterrows():
            cid = r["case_id"]
            su = up[mode]["traces"][cid]["U"]
            ss = up[mode]["traces"][cid]["S"]
            d0 = up[mode]["first_t0s0"][cid]["U"] - up[mode]["first_t0s0"][cid]["S"]
            if [x[0] for x in su] == [x[0] for x in ss]:
                if max(abs((up_ - sp_) - d0) for (_, up_), (_, sp_) in zip(su, ss)) <= 500:
                    matched_lc_ids.add(cid)

        strata = [
            ("all_200_paired_scenarios", m),
            ("equal_bills_within_long_context", m[m.bills_U_lc == m.bills_S_lc]),
            ("four_way_equal_bills_base_and_lc", m[(m.bills_U_base == m.bills_S_base) & (m.bills_U_lc == m.bills_S_lc) & (m.bills_U_base == m.bills_U_lc)]),
            ("payload_matched_trajectories_within_lc", m[m.case_id_lc.isin(matched_lc_ids)]),
        ]
        for sname, sub in strata:
            n_s = len(sub)
            bu_tot = float(sub["total_tokens_U_base"].sum())
            bs_tot = float(sub["total_tokens_S_base"].sum())
            lu_tot = float(sub["total_tokens_U_lc"].sum())
            ls_tot = float(sub["total_tokens_S_lc"].sum())

            bu_prm = float(sub["prompt_tokens_U_base"].sum())
            lu_prm = float(sub["prompt_tokens_U_lc"].sum())
            bu_bills = float(sub["bills_U_base"].sum())
            lu_bills = float(sub["bills_U_lc"].sum())

            base_sav_pct = 100.0 * (1.0 - bs_tot / bu_tot)
            lc_sav_pct = 100.0 * (1.0 - ls_tot / lu_tot)
            tot_ratio = lu_tot / bu_tot
            per_step_prm_u_base = bu_prm / bu_bills
            per_step_prm_u_lc = lu_prm / lu_bills
            per_step_ratio = per_step_prm_u_lc / per_step_prm_u_base
            excess_share_per_step_pct = 100.0 * (1.0 - 1.0 / per_step_ratio)
            excess_share_raw_prm_pct = 100.0 * (lu_prm - bu_prm) / lu_prm

            dil_rows.append({
                "thinking_mode": mode,
                "stratum": sname,
                "n_scenarios": n_s,
                "base_sum_total_U": int(bu_tot),
                "base_sum_total_S": int(bs_tot),
                "base_abs_total_saved": int(bu_tot - bs_tot),
                "base_cohort_savings_pct": round(base_sav_pct, 3),
                "lc_sum_total_U": int(lu_tot),
                "lc_sum_total_S": int(ls_tot),
                "lc_abs_total_saved": int(lu_tot - ls_tot),
                "lc_cohort_savings_pct": round(lc_sav_pct, 3),
                "lc_over_base_total_U_ratio": round(tot_ratio, 3),
                "base_mean_prompt_U_per_bill": round(per_step_prm_u_base, 1),
                "lc_mean_prompt_U_per_bill": round(per_step_prm_u_lc, 1),
                "lc_over_base_prompt_per_bill_ratio": round(per_step_ratio, 3),
                "est_excess_lc_share_of_prompt_raw_pct": round(excess_share_raw_prm_pct, 2),
                "est_excess_lc_share_of_prompt_per_bill_pct": round(excess_share_per_step_pct, 2),
                "predicted_diluted_lc_pct_if_same_abs_saving": round(base_sav_pct / tot_ratio, 3),
                "base_per_case_diff_sd_tokens": round(float(np.std(sub["total_tokens_U_base"] - sub["total_tokens_S_base"], ddof=1)), 1) if n_s > 1 else None,
                "lc_per_case_diff_sd_tokens": round(float(np.std(sub["total_tokens_U_lc"] - sub["total_tokens_S_lc"], ddof=1)), 1) if n_s > 1 else None,
                "official_settlement": False,
            })

    dil_df = pd.DataFrame(dil_rows)
    dil_df.to_csv(OUT_DIR / "paired_scenario_dilution_diagnostics.csv", index=False)

    print("Successfully generated supporting tables:")
    for p in sorted(OUT_DIR.glob("*.csv")):
        print(f"  {p} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
