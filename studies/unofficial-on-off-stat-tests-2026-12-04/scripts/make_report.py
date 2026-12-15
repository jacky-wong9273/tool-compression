#!/usr/bin/env python3
"""Generate markdown report tables from tidy succeeded-run test data.

Unofficial; official_settlement = false.
Defaults strictly to worktree studies/consolidated-2026-12-11/raw-data
(never reads or writes /home/box/cos/...).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent
DEFAULT_DATA = REPO_ROOT / "studies" / "consolidated-2026-12-11" / "raw-data"

ORDER = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel", "live_parallel_multiple",
    "live_irrelevance", "live_relevance", "multi_turn_base", "multi_turn_miss_func",
    "multi_turn_miss_param", "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
    "POOLED_ALL_SCORING", "POOLED_FOUR_ARM_COMPLETE_CASE", "GROUP_single_turn", "GROUP_multi_turn", "GROUP_memory",
]
PAIRS = ["S vs U", "X vs U", "SX vs U", "S vs X", "S vs SX", "X vs SX"]
MODES = ("on", "off")
LABEL = {"on": "Thinking-on", "off": "Thinking-off"}


def short(scope: str) -> str:
    if scope.startswith("SENSITIVITY_"):
        return "sensitivity: " + scope.split("excluding_")[1].replace("__", " excl. ")
    return scope


def order_key(s: str) -> int:
    return ORDER.index(s) if s in ORDER else 99


def fmt_p(p) -> str:
    if pd.isna(p):
        return "—"
    if p < 0.0001:
        return "<0.0001"
    return f"{p:.4f}"


def fmt_opt(val, spec: str) -> str:
    if pd.isna(val):
        return "—"
    return format(float(val), spec)


def md(rows, header) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def accuracy_table(acc: pd.DataFrame, mode: str, rule: str) -> str:
    x = acc[(acc.thinking_mode == mode) & (acc.pairing_rule == rule)]
    scopes = sorted(set(x.scope) - {s for s in x.scope if s.startswith("SENS")}, key=order_key)
    rows = []
    for sc in scopes:
        for pr in PAIRS:
            r = x[(x.scope == sc) & (x.pair == pr)].iloc[0]
            rows.append([
                sc, pr, int(r.n), f"{int(r.correct_A)}/{int(r.n)}", f"{int(r.correct_B)}/{int(r.n)}",
                f"{r.delta_pp_A_minus_B:+.2f}",
                f"{int(r.discordant_A_correct_B_wrong)}/{int(r.discordant_A_wrong_B_correct)}",
                fmt_p(r.p_two_sided), fmt_p(r.p_bh_fdr), "low power" if r.low_power_flag else "",
            ])
    return md(rows, [
        "scope", "pair (A vs B)", "n", "A correct", "B correct", "Δ pp (A−B)",
        "discordant A✓B✗ / A✗B✓", "McNemar exact p (two-sided)", "BH q (sensitivity)", "note",
    ])


def token_table(tok: pd.DataFrame, mode: str) -> str:
    x = tok[tok.thinking_mode == mode]
    scopes = sorted(set(x.scope), key=order_key)
    rows = []
    for sc in scopes:
        for pr in PAIRS:
            r = x[(x.scope == sc) & (x.pair == pr)].iloc[0]
            rows.append([
                short(sc), pr, int(r.n), f"{r.savings_point_pct:+.2f}%",
                fmt_p(r.p_perm_one_sided_saving_gt_0), f"{r.boot_lower_95_one_sided_pct:+.2f}%",
                f"[{100*r.boot_ci95_two_sided_low:+.2f}%, {100*r.boot_ci95_two_sided_high:+.2f}%]",
                fmt_p(r.p_bh_fdr), "low power" if r.low_power_flag else "",
            ])
    return md(rows, [
        "scope", "pair (A vs B)", "n (both finished)", "point savings A vs B", "perm. p (one-sided, saving>0)",
        "p=0.05 savings (one-sided 95% lower bound)", "bootstrap 95% CI (two-sided)", "BH q (sensitivity)", "note",
    ])


def thr_table(th: pd.DataFrame) -> str:
    rows = []
    for mode in MODES:
        x = th[th.thinking_mode == mode]
        for sc in sorted(set(x.scope), key=order_key):
            r = x[x.scope == sc].iloc[0]
            rows.append([
                LABEL[mode], short(sc), int(r.n), f"{r.savings_point_pct:+.2f}%",
                f"{r.boot_lower_95_one_sided_pct:+.2f}%", fmt_p(r.p_two_sided_equal_threshold),
                fmt_p(r.p_one_sided_gt_threshold),
            ])
    return md(rows, [
        "mode", "scope", "n", "S vs U total-token saving", "p=0.05 savings bound",
        "two-sided p (saving = 15%)", "one-sided p (saving > 15%)",
    ])


def prompt_table(pt: pd.DataFrame) -> str:
    rows = []
    for mode in MODES:
        x = pt[pt.thinking_mode == mode]
        for sc in sorted(set(x.scope), key=order_key):
            r = x[x.scope == sc].iloc[0]
            rows.append([
                LABEL[mode], short(sc), int(r.n), f"{r.savings_point_pct:+.2f}%",
                fmt_p(r.p_perm_one_sided_saving_gt_0), f"{r.boot_lower_95_one_sided_pct:+.2f}%",
                fmt_p(r.p_two_sided_equal_threshold), fmt_p(r.p_one_sided_gt_threshold),
            ])
    return md(rows, [
        "mode", "scope", "n", "S vs U input-token saving", "perm. p (one-sided, saving>0)",
        "p=0.05 savings bound", "two-sided p (=15%)", "one-sided p (>15%)",
    ])


def indep_tok_table(it: pd.DataFrame) -> str:
    rows = []
    for mode in MODES:
        x = it[it.thinking_mode == mode]
        for sc in sorted(set(x.scope), key=order_key):
            r = x[x.scope == sc].iloc[0]
            rows.append([
                LABEL[mode], short(sc), int(r.n), f"{100*r.ratio_S_over_U:.2f}%", f"{100*r.ratio_X_over_U:.2f}%",
                f"{100*r.ratio_SX_over_U:.2f}%", f"{100*r.predicted_ratio_SX_over_U_if_multiplicative:.2f}%",
                f"{r.observed_SX_savings_pct:+.2f}%", f"{r.predicted_SX_savings_pct_if_multiplicative:+.2f}%",
                f"{r.interaction_ratio_observed_over_predicted:.4f}",
                f"[{r.boot_log_interaction_ci95_low:+.4f}, {r.boot_log_interaction_ci95_high:+.4f}]",
                fmt_p(r.p_two_sided),
            ])
    return md(rows, [
        "mode", "scope", "n (4-arm finished)", "S/U", "X/U", "SX/U observed", "SX/U predicted = (S/U)(X/U)",
        "SX saving observed", "SX saving predicted", "observed/predicted ratio", "bootstrap 95% CI of log-interaction",
        "bootstrap p (two-sided)",
    ])


def indep_acc_table(ia: pd.DataFrame) -> str:
    rows = []
    for mode in MODES:
        x = ia[ia.thinking_mode == mode]
        for rule in sorted(set(x.pairing_rule)):
            y = x[x.pairing_rule == rule]
            for sc in sorted(set(y.scope), key=order_key):
                if sc.startswith("SENS"):
                    continue
                r = y[y.scope == sc].iloc[0]
                pred_pct = "—" if pd.isna(r.predicted_acc_SX_if_multiplicative) else f"{100*r.predicted_acc_SX_if_multiplicative:.2f}%"
                ci_str = (
                    "—" if pd.isna(r.boot_log_interaction_ci95_low)
                    else f"[{r.boot_log_interaction_ci95_low:+.4f}, {r.boot_log_interaction_ci95_high:+.4f}]"
                )
                rows.append([
                    LABEL[mode], rule, sc, int(r.n),
                    f"{100*r.acc_U:.2f}%", f"{100*r.acc_S:.2f}%",
                    f"{100*r.acc_X:.2f}%", f"{100*r.acc_SX:.2f}%",
                    pred_pct,
                    fmt_opt(r.interaction_ratio_observed_over_predicted, ".4f"),
                    ci_str,
                    fmt_p(r.p_two_sided),
                ])
    return md(rows, [
        "mode", "pairing rule", "scope", "n", "acc U", "acc S", "acc X", "acc SX",
        "predicted acc SX = (acc_S * acc_X) / acc_U", "observed/predicted ratio",
        "bootstrap 95% CI of log-interaction", "bootstrap p (two-sided)",
    ])


def fire_table(fs: pd.DataFrame) -> str:
    on = fs[fs.thinking_mode == "on"].set_index("scope")
    off = fs[fs.thinking_mode == "off"].set_index("scope")
    rows = []
    for sc in sorted(set(on.index), key=order_key):
        a, b = on.loc[sc], off.loc[sc]
        rows.append([
            sc, int(a.n_scoring), f"{int(a.x_cue_present_cases)} ({a.x_cue_present_pct:.1f}%)",
            f"{int(b.x_cue_present_cases)} ({b.x_cue_present_pct:.1f}%)",
            f"{int(a.s_changed_cases)}/{int(a.s_changed_cases_known)}",
            f"{int(b.s_changed_cases)}/{int(b.s_changed_cases_known)}",
        ])
    return md(rows, [
        "scope", "scoring ids", "X cue present (thinking-on)", "X cue present (thinking-off)",
        "S changed tools (on, changed/known)", "S changed tools (off, changed/known)",
    ])


def strata_acc_table(sa: pd.DataFrame) -> str:
    rows = []
    for mode in MODES:
        x = sa[sa.thinking_mode == mode]
        for st in [
            "X_cue_present", "X_cue_present_memory_kv_plus_vector", "X_cue_present_single_turn_only",
            "X_cue_absent", "X_cue_absent_excluding_memory_rec_sum",
        ]:
            y = x[x.stratum == st]
            for rule in sorted(set(y.pairing_rule)):
                z = y[y.pairing_rule == rule]
                for pr in PAIRS:
                    r = z[z.pair == pr].iloc[0]
                    rows.append([
                        LABEL[mode], st, rule, pr, int(r.n), f"{int(r.correct_A)}/{int(r.n)}",
                        f"{int(r.correct_B)}/{int(r.n)}", f"{r.delta_pp_A_minus_B:+.2f}",
                        f"{int(r.discordant_A_correct_B_wrong)}/{int(r.discordant_A_wrong_B_correct)}",
                        fmt_p(r.p_two_sided),
                    ])
    return md(rows, [
        "mode", "stratum", "pairing rule", "pair (A vs B)", "n", "A correct", "B correct", "Δ pp",
        "discordant A✓B✗ / A✗B✓", "McNemar exact p (two-sided)",
    ])


def strata_tok_table(st_: pd.DataFrame) -> str:
    rows = []
    x = st_[st_.pair != "INDEPENDENCE_TOKENS"]
    for mode in MODES:
        y = x[x.thinking_mode == mode]
        for st in [
            "X_cue_present", "X_cue_present_memory_kv_plus_vector", "X_cue_present_single_turn_only",
            "X_cue_absent", "X_cue_absent_excluding_memory_rec_sum",
        ]:
            z = y[y.stratum == st]
            for pr in PAIRS:
                r = z[z.pair == pr].iloc[0]
                rows.append([
                    LABEL[mode], st, pr, int(r.n), f"{r.savings_point_pct:+.2f}%",
                    fmt_p(r.p_perm_one_sided_saving_gt_0), f"{r.boot_lower_95_one_sided_pct:+.2f}%",
                ])
    return md(rows, [
        "mode", "stratum", "pair (A vs B)", "n", "point savings", "perm. p (one-sided)", "p=0.05 savings bound",
    ])


def generate_report_tables(data_dir: Path = DEFAULT_DATA, out_json: Path | None = None) -> Path:
    acc = pd.read_csv(data_dir / "accuracy_pairwise_tests.csv")
    tok = pd.read_csv(data_dir / "token_pairwise_tests.csv")
    th = pd.read_csv(data_dir / "s_vs_u_15pct_tests.csv")
    pt = pd.read_csv(data_dir / "s_vs_u_prompt_token_tests.csv")
    it = pd.read_csv(data_dir / "independence_tokens.csv")
    ia = pd.read_csv(data_dir / "independence_accuracy.csv")
    fs = pd.read_csv(data_dir / "xfire_summary_by_set.csv")
    sa = pd.read_csv(data_dir / "xfire_strata_accuracy_tests.csv")
    st_ = pd.read_csv(data_dir / "xfire_strata_token_tests.csv")
    tables = {
        "accuracy_on": accuracy_table(acc, "on", "all_ids"),
        "accuracy_off_all_ids": accuracy_table(acc, "off", "all_ids"),
        "accuracy_off_both_finished": accuracy_table(acc, "off", "both_finished"),
        "token_on": token_table(tok, "on"),
        "token_off": token_table(tok, "off"),
        "thr": thr_table(th),
        "prompt": prompt_table(pt),
        "indep_tok": indep_tok_table(it),
        "indep_acc": indep_acc_table(ia),
        "fire": fire_table(fs),
        "strata_acc": strata_acc_table(sa),
        "strata_tok": strata_tok_table(st_),
    }
    dest = out_json if out_json is not None else (data_dir / "report_tables_generated.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"official_settlement": False, **tables}, indent=1) + "\n", encoding="utf-8")
    print("wrote", dest)
    return dest


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate markdown report tables from tidy test CSVs.")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args()
    generate_report_tables(data_dir=args.data_dir, out_json=args.out_json)


if __name__ == "__main__":
    main()
