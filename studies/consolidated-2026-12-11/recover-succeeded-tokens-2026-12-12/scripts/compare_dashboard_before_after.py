#!/usr/bin/env python3
"""Compare pre-recovery dashboard (6cd4b9fb...) vs rebuilt succeeded-run dashboard cell-by-cell.

Separately attributes every displayed & embedded change to:
  1. Succeeded-run token recovery (Blocker B1: 3 contaminated thinking-off slots fixed),
  2. PRNG seed collision separation (NB1: character-sum -> length-prefixed SHA-256),
  3. Long-context pre-payload threshold comparison (Pre-payload bills × Step-0 prompt basis).

Writes dashboard_changes_summary.json under studies/consolidated-2026-12-11/recover-succeeded-tokens-2026-12-12/.
Enforces official_settlement = false everywhere.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
RECOVER_DIR = SCRIPT_DIR.parent
STUDY_DIR = RECOVER_DIR.parent
REPO_ROOT = STUDY_DIR.parent.parent
RECR_HTML = STUDY_DIR / "dashboards" / "recreated" / "dashboard.html"

BASE_COMMIT = "67fb5686ae6b6072e996771f8f311f9a85630a7a"
EXPECTED_OLD_HTML_SHA256 = "6cd4b9fb6da8f4dd2e293ea3515838c6098a1e87283c2bf6fdb9fa47f659ac67"
XFULL = {"memory_kv", "memory_vector"}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def extract_pkt(html_text: str) -> dict:
    m = re.search(r'<script type="application/json" id="packet">(.*?)</script>', html_text, re.S)
    assert m
    return json.loads(m.group(1))


def round_half_away(v: float) -> int:
    return -int(math.floor(-v + 0.5)) if v < 0 else int(math.floor(v + 0.5))


def fmt_p(n: float) -> str:
    if n < 0.0001:
        return "<0.0001"
    if n < 0.001:
        return f"{n:.4f}"
    if n < 0.05:
        for d in range(3, 7):
            s = f"{n:.{d}f}"
            if float(s) < 0.05:
                return s
        return "<0.05"
    return f"{n:.3f}"


def fmt_signed_pct(n: float) -> str:
    mag = f"{abs(n):.1f}%"
    if float(f"{abs(n):.1f}") == 0.0:
        return "0.0%"
    return ("+" if n > 0 else "-") + mag


def fmt_signed_tok(n: float) -> str:
    a = abs(n)
    if a >= 999.5:
        return ("+" if n >= 0 else "-") + f"{a / 1000.0:.1f}k"
    r = round_half_away(n)
    if r == 0:
        return "0"
    return f"+{r}" if r > 0 else str(r)


def main() -> None:
    old_bytes = subprocess.check_output(
        ["git", "-C", str(REPO_ROOT), "show", f"{BASE_COMMIT}:studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html"]
    )
    old_sha = sha256_bytes(old_bytes)
    assert old_sha == EXPECTED_OLD_HTML_SHA256
    new_sha = sha256_file(RECR_HTML)

    old_pkt = extract_pkt(old_bytes.decode("utf-8"))
    new_pkt = extract_pkt(RECR_HTML.read_text(encoding="utf-8"))

    # 1. Verify zero accuracy / McNemar changes anywhere
    assert old_pkt["datasets"]["raw_accuracy"]["records"] == new_pkt["datasets"]["raw_accuracy"]["records"]
    assert old_pkt["datasets"]["accuracy_vs_control"]["records"] == new_pkt["datasets"]["accuracy_vs_control"]["records"]
    assert old_pkt["datasets"]["s_vs_x_accuracy"]["records"] == new_pkt["datasets"]["s_vs_x_accuracy"]["records"]

    # 2. Compare displayed Summary & Total-token Thresholds cells + embedded records
    data_changed_token_pairs = []
    seed_only_displayed_diffs = []
    significance_flips_summary_or_indep = []

    for dname, view_lbl in [("token_vs_control", "Results"), ("s_vs_x_tokens", "S vs X")]:
        old_map = {(r["thinking_mode"], r["scope"], r["pair"]): r for r in old_pkt["datasets"][dname]["records"]}
        new_map = {(r["thinking_mode"], r["scope"], r["pair"]): r for r in new_pkt["datasets"][dname]["records"]}
        for k in sorted(old_map.keys()):
            ro, rn = old_map[k], new_map[k]
            m, sc, pair = k
            unmasked = True if (view_lbl == "S vs X" or pair == "S vs U" or sc in XFULL) else False
            data_diff = (ro["sum_A"], ro["sum_B"], ro["sum_bills_A"], ro["sum_bills_B"]) != (
                rn["sum_A"], rn["sum_B"], rn["sum_bills_A"], rn["sum_bills_B"]
            )
            old_disp = {
                "Save": fmt_signed_pct(ro["savings_point_pct"]),
                "Tok_per_case": fmt_signed_tok(ro["saved_tok_per_case"]),
                "at_p05": fmt_signed_pct(ro["boot_lower_95_one_sided_pct"]),
                "p_gt_0": fmt_p(ro["p_perm_one_sided_saving_gt_0"]),
                "sig_gt_0": ro["p_perm_one_sided_saving_gt_0"] < 0.05,
            }
            new_disp = {
                "Save": fmt_signed_pct(rn["savings_point_pct"]),
                "Tok_per_case": fmt_signed_tok(rn["saved_tok_per_case"]),
                "at_p05": fmt_signed_pct(rn["boot_lower_95_one_sided_pct"]),
                "p_gt_0": fmt_p(rn["p_perm_one_sided_saving_gt_0"]),
                "sig_gt_0": rn["p_perm_one_sided_saving_gt_0"] < 0.05,
            }
            if old_disp["sig_gt_0"] != new_disp["sig_gt_0"]:
                significance_flips_summary_or_indep.append({"view": view_lbl, "key": list(k), "old": old_disp, "new": new_disp})

            if data_diff:
                data_changed_token_pairs.append({
                    "view": view_lbl,
                    "thinking_mode": m,
                    "scope": sc,
                    "pair": pair,
                    "ui_unmasked": unmasked,
                    "before_sum_A": ro["sum_A"],
                    "after_sum_A": rn["sum_A"],
                    "delta_sum_A": rn["sum_A"] - ro["sum_A"],
                    "sum_B": rn["sum_B"],
                    "before_bills_A": ro["sum_bills_A"],
                    "after_bills_A": rn["sum_bills_A"],
                    "before_savings_pct_exact": ro["savings_point_pct"],
                    "after_savings_pct_exact": rn["savings_point_pct"],
                    "before_displayed_summary": old_disp,
                    "after_displayed_summary": new_disp,
                })
            elif unmasked and old_disp != new_disp:
                seed_only_displayed_diffs.append({
                    "view": view_lbl,
                    "thinking_mode": m,
                    "scope": sc,
                    "pair": pair,
                    "changed_fields": {
                        fld: {"before": old_disp[fld], "after": new_disp[fld]}
                        for fld in old_disp if old_disp[fld] != new_disp[fld]
                    },
                })

    # 3. Independence before vs after (seed re-keying check)
    indep_changes = []
    old_it = {(r["thinking_mode"], r["scope"]): r for r in old_pkt["datasets"]["independence_tokens"]["records"]}
    new_it = {(r["thinking_mode"], r["scope"]): r for r in new_pkt["datasets"]["independence_tokens"]["records"]}
    for k in sorted(old_it.keys()):
        ro, rn = old_it[k], new_it[k]
        old_sig = ro["p_two_sided"] < 0.05
        new_sig = rn["p_two_sided"] < 0.05
        if old_sig != new_sig:
            significance_flips_summary_or_indep.append({
                "view": "Independence_tokens",
                "key": list(k),
                "old_p": ro["p_two_sided"],
                "new_p": rn["p_two_sided"],
            })
        if fmt_p(ro["p_two_sided"]) != fmt_p(rn["p_two_sided"]) or old_sig != new_sig:
            indep_changes.append({
                "kind": "independence_tokens",
                "thinking_mode": k[0],
                "scope": k[1],
                "before_p_exact": ro["p_two_sided"],
                "before_p_displayed": fmt_p(ro["p_two_sided"]),
                "before_gate": "reject" if old_sig else "retain",
                "after_p_exact": rn["p_two_sided"],
                "after_p_displayed": fmt_p(rn["p_two_sided"]),
                "after_gate": "reject" if new_sig else "retain",
            })

    old_ia = {(r["thinking_mode"], r["scope"], r["pairing_rule"]): r for r in old_pkt["datasets"]["independence_accuracy_multiplicative"]["records"]}
    new_ia = {(r["thinking_mode"], r["scope"], r["pairing_rule"]): r for r in new_pkt["datasets"]["independence_accuracy_multiplicative"]["records"]}
    for k in sorted(old_ia.keys()):
        if k[2] != "all_ids":
            continue
        ro, rn = old_ia[k], new_ia[k]
        old_sig = ro["p_two_sided"] < 0.05
        new_sig = rn["p_two_sided"] < 0.05
        if old_sig != new_sig:
            significance_flips_summary_or_indep.append({
                "view": "Independence_accuracy",
                "key": list(k),
                "old_p": ro["p_two_sided"],
                "new_p": rn["p_two_sided"],
            })
        if fmt_p(ro["p_two_sided"]) != fmt_p(rn["p_two_sided"]) or old_sig != new_sig:
            indep_changes.append({
                "kind": "independence_accuracy_multiplicative",
                "thinking_mode": k[0],
                "scope": k[1],
                "before_p_exact": ro["p_two_sided"],
                "before_p_displayed": fmt_p(ro["p_two_sided"]),
                "before_gate": "reject" if old_sig else "retain",
                "after_p_exact": rn["p_two_sided"],
                "after_p_displayed": fmt_p(rn["p_two_sided"]),
                "after_gate": "reject" if new_sig else "retain",
            })

    # 4. Long-context threshold summary
    lc_pre = {}
    for r in new_pkt["datasets"]["token_pre_payload_threshold_tests"]["records"]:
        if r["scope"] in ("multi_turn_base", "multi_turn_long_context") and r["pair"] == "S vs U":
            lc_pre.setdefault((r["thinking_mode"], r["scope"]), {})[str(r["threshold"])] = {
                "p": r["p_one_sided_gt_threshold"],
                "p_disp": fmt_p(r["p_one_sided_gt_threshold"]),
                "pre_save_pct": r["savings_point_pct"],
                "pre_at_p05_pct": r["boot_lower_95_one_sided_pct"],
            }

    out = {
        "official_settlement": False,
        "pre_recovery_dashboard_sha256": old_sha,
        "rebuilt_dashboard_sha256": new_sha,
        "accuracy_and_mcnemar_changes_count": 0,
        "data_changed_token_pairs_from_b1_recovery": data_changed_token_pairs,
        "seed_separation_displayed_summary_diffs_on_clean_unmasked_pairs": seed_only_displayed_diffs,
        "independence_tab_seed_rekey_changes": indep_changes,
        "significance_flips_summary_or_independence": significance_flips_summary_or_indep,
        "long_context_pre_payload_thresholds": {f"{k[0]}|{k[1]}": v for k, v in sorted(lc_pre.items())},
        "long_context_vs_matched_base": new_pkt["datasets"]["long_context_vs_matched_base"]["records"],
    }
    out_path = RECOVER_DIR / "dashboard_changes_summary.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
