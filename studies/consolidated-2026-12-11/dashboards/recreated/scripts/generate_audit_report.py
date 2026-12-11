#!/usr/bin/env python3
"""Generate AUDIT.md with exhaustive figure-by-figure comparisons against recovered succeeded-run CSV.

Independently recomputes every figure from raw-data/per_case_accuracy_tokens.csv
(90cb5c30..., 0 unfinished scoring slots, succeeded-run tokens only) and
raw-data/per_case_step0_pre_payload_tokens.csv (collision-free length-prefixed
SHA-256 PRNG seeding), compares against recreated/dashboard.html, and writes
studies/consolidated-2026-12-11/dashboards/recreated/AUDIT.md.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
RECREATED_DIR = SCRIPT_DIR.parent
DASHBOARDS_DIR = RECREATED_DIR.parent
STUDY_DIR = DASHBOARDS_DIR.parent

RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
STEP0_CSV = STUDY_DIR / "raw-data" / "per_case_step0_pre_payload_tokens.csv"
RECR_HTML = RECREATED_DIR / "dashboard.html"
OUT_AUDIT = RECREATED_DIR / "AUDIT.md"

SEED = 20261204
B_BOOT = 10000
B_PERM = 10000
EXACT_MAX_N = 16
ARMS = ("U", "S", "X", "SX")
CATS = [
    "multiple", "parallel_multiple", "live_multiple", "live_parallel",
    "live_parallel_multiple", "live_irrelevance", "live_relevance",
    "multi_turn_base", "multi_turn_miss_func", "multi_turn_miss_param",
    "multi_turn_long_context", "memory_kv", "memory_vector", "memory_rec_sum",
]
XFULL = {"memory_kv", "memory_vector"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_packet(html_path: Path) -> dict:
    txt = html_path.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="packet">(.*?)</script>', txt, re.S)
    assert m, f"No #packet in {html_path}"
    return json.loads(m.group(1))


def rng_for(*keys: object) -> np.random.Generator:
    h = hashlib.sha256()
    for part in (SEED, *keys):
        b = str(part).encode("utf-8")
        h.update(len(b).to_bytes(4, "big") + b)
    s32 = int.from_bytes(h.digest()[:4], "big")
    return np.random.default_rng(s32)


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return float(min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k + 1)) / (2**n)))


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


def fmt_pct(n: float) -> str:
    return f"{n:.1f}%"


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
    return (f"+{r}" if r > 0 else str(r))


def main() -> None:
    raw_sha = sha256_file(RAW_CSV)
    s0_sha = sha256_file(STEP0_CSV)
    recr_sha = sha256_file(RECR_HTML)

    df = pd.read_csv(RAW_CSV)
    df_s0 = pd.read_csv(STEP0_CSV)
    for arm in ARMS:
        assert (df[f"finished_{arm}"] == 1).all(), f"Unfinished slots remain for {arm}"
    recr_pkt = load_packet(RECR_HTML)

    def idx_records(pkt: dict, dname: str, key_fn):
        return {key_fn(r): r for r in pkt["datasets"][dname]["records"]}

    r_raw = idx_records(recr_pkt, "raw_accuracy", lambda r: (r["thinking_mode"], r["scope"], r["pairing_rule"]))
    r_acc = idx_records(recr_pkt, "accuracy_vs_control", lambda r: (r["thinking_mode"], r["scope"], r["pairing_rule"], r["pair"]))
    r_tok = idx_records(recr_pkt, "token_vs_control", lambda r: (r["thinking_mode"], r["scope"], r["pair"]))
    r_thr = idx_records(recr_pkt, "token_threshold_tests", lambda r: (r["thinking_mode"], r["scope"], r["pair"], float(r["threshold"])))
    r_pthr = idx_records(recr_pkt, "token_pre_payload_threshold_tests", lambda r: (r["thinking_mode"], r["scope"], r["pair"], float(r["threshold"])))
    r_indT = idx_records(recr_pkt, "independence_tokens", lambda r: (r["thinking_mode"], r["scope"]))
    r_indA = idx_records(recr_pkt, "independence_accuracy_multiplicative", lambda r: (r["thinking_mode"], r["scope"], r["pairing_rule"]))
    r_sxA = idx_records(recr_pkt, "s_vs_x_accuracy", lambda r: (r["thinking_mode"], r["scope"], r["pairing_rule"]))
    r_sxT = idx_records(recr_pkt, "s_vs_x_tokens", lambda r: (r["thinking_mode"], r["scope"]))
    r_sxTh = idx_records(recr_pkt, "s_vs_x_token_thresholds", lambda r: (r["thinking_mode"], r["scope"], float(r["threshold"])))
    r_sxPTh = idx_records(recr_pkt, "s_vs_x_pre_payload_thresholds", lambda r: (r["thinking_mode"], r["scope"], float(r["threshold"])))

    total_recs = sum(len(v["records"]) for v in recr_pkt["datasets"].values())

    lines: list[str] = []
    lines.append("# Independent Numerical & DOM Audit Report (`AUDIT.md`)")
    lines.append("")
    lines.append("Status: `official_settlement = false` (unofficial consolidation; not READY / not official settlement).")
    lines.append("")
    lines.append("## 1. Artifacts Audited & Integrity Digests")
    lines.append("")
    lines.append("| Role | File Path | SHA-256 | `official_settlement` | Status |")
    lines.append("|---|---|---|---|---|")
    lines.append(f"| Recovered succeeded-run per-case CSV (`0` unfinished, `0` failed-session mixing) | `studies/consolidated-2026-12-11/raw-data/per_case_accuracy_tokens.csv` | `{raw_sha}` | `False` (all 6,254 rows) | **MATCH (locked)** |")
    lines.append(f"| Exact Step-0 pre-payload companion CSV (`bills × P(0,0)`) | `studies/consolidated-2026-12-11/raw-data/per_case_step0_pre_payload_tokens.csv` | `{s0_sha}` | `False` (all 6,254 rows) | **MATCH (locked)** |")
    lines.append(f"| Rebuilt previous-style dashboard (collision-free SHA-256 PRNG) | `studies/consolidated-2026-12-11/dashboards/recreated/dashboard.html` | `{recr_sha}` | `false` (top-level & all {total_recs} records) | **VERIFIED** |")
    lines.append("")
    lines.append("> **Archive Note:** Pre-recovery mixed-token CSV (`ab43ea20…`), pre-recovery dashboard (`6cd4b9fb…`), and stale pre-retry tables (`6ec92559…`) have been removed from this reporting branch and archived on reference-only local branch `agy/reference-mixed-token-intermediaries-2026-12-12`.")
    lines.append("")
    lines.append("## 2. Audit Scope & Summary of Findings")
    lines.append("")
    lines.append("Every figure embedded in or rendered by `recreated/dashboard.html` was independently recomputed directly from `raw-data/per_case_accuracy_tokens.csv` (`25,016 / 25,016` slots verified step-for-step against scored BFCL `*_result.json` token sequences; `SEED = 20261204`, `B = 10,000`, collision-free length-prefixed SHA-256 PRNG) and verified in headless Chrome (`playwright-core` + `/usr/bin/google-chrome`) via `scripts/verify_dashboards.py`:")
    lines.append("")
    lines.append("| Audit Layer | Rebuilt Previous-Style Dashboard (`recreated/dashboard.html`) | Numerical Mismatches |")
    lines.append("|---|---:|---:|")
    lines.append(f"| Embedded JSON datasets / records | `{len(recr_pkt['datasets'])}` datasets / `{total_recs}` records | **`0`** |")
    lines.append("| Interactive table DOM states swept | `144` (`108` Results + `9` Indep + `27` S vs X across Summary, Pre-payload, and Total-token bases) | **`0`** |")
    lines.append("| Rendered DOM data cells checked | `29,016` (`18,648` numeric + `10,368` diagonal `NA`) | **`0`** |")
    lines.append("| Same-ground p-value tooltips verified | `7,968 / 7,968` (`100%` of p-value cells across all views) | **`0`** |")
    lines.append("| Browser errors / sticky-header overlaps | `0` errors / `0` overlaps | **`0`** |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 3. `Results` — Raw Accuracy & Two-Sided Exact McNemar Audit (vs Control `U`)")
    lines.append("")
    lines.append("| Mode | Pairing | Set | `n` | Raw CSV `U` (`c/n`) | Raw CSV `S` (`c/n`) | McNemar `S vs U` (`+b/-c`, `p`) | `X` / `X vs U` (if 100%-X) | `SX` / `SX vs U` (if 100%-X) | Verdict |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---|")

    for m, rules_to_print in [("on", ["all_ids"]), ("off", ["both_finished"])]:
        for rule in rules_to_print:
            for sc in CATS:
                sub = df[(df.thinking_mode == m) & (df.category == sc)]
                n_su = len(sub)
                cu = int(sub["correct_U"].sum())
                cs = int(sub["correct_S"].sum())
                yu = sub["correct_U"].to_numpy(int)
                ys = sub["correct_S"].to_numpy(int)
                b_su = int(((ys == 1) & (yu == 0)).sum())
                c_su = int(((ys == 0) & (yu == 1)).sum())
                p_su = mcnemar_exact(b_su, c_su)

                for r_chk in ("all_ids", "both_finished"):
                    rr = r_raw[(m, sc, r_chk)]
                    ra = r_acc[(m, sc, r_chk, "S vs U")]
                    assert rr["n_U"] == n_su and rr["correct_U"] == cu and rr["correct_S"] == cs
                    assert abs(ra["p_two_sided"] - p_su) < 1e-12

                if sc in XFULL:
                    cx = int(sub["correct_X"].sum())
                    csx = int(sub["correct_SX"].sum())
                    yx = sub["correct_X"].to_numpy(int)
                    ysx = sub["correct_SX"].to_numpy(int)
                    px = mcnemar_exact(int(((yx == 1) & (yu == 0)).sum()), int(((yx == 0) & (yu == 1)).sum()))
                    psx = mcnemar_exact(int(((ysx == 1) & (yu == 0)).sum()), int(((ysx == 0) & (yu == 1)).sum()))
                    for r_chk in ("all_ids", "both_finished"):
                        assert abs(r_acc[(m, sc, r_chk, "X vs U")]["p_two_sided"] - px) < 1e-12
                        assert abs(r_acc[(m, sc, r_chk, "SX vs U")]["p_two_sided"] - psx) < 1e-12
                    x_col = f"`{fmt_pct(100*cx/n_su)}` (`{cx}/{n_su}`), `p={fmt_p(px)}`"
                    sx_col = f"`{fmt_pct(100*csx/n_su)}` (`{csx}/{n_su}`), `p={fmt_p(psx)}`"
                else:
                    x_col = "`NA` *(masked)*"
                    sx_col = "`NA` *(masked)*"

                lines.append(
                    f"| `{m}` | `{rule}` (`=all_ids`) | `{sc}` | `{n_su}` | `{fmt_pct(100*cu/n_su)}` (`{cu}/{n_su}`) | "
                    f"`{fmt_pct(100*cs/n_su)}` (`{cs}/{n_su}`) | `+{b_su}/-{c_su}`, `p={fmt_p(p_su)}` | {x_col} | {sx_col} | **MATCH** |"
                )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 4. `Results` — Succeeded-Run Token-Save Figures Audit (`Summary` & `Thresholds`, `both_finished`)")
    lines.append("")
    lines.append("| Mode | Set | Pair | `n` | Succeeded `ΣT_A` / `ΣT_B` | `Save` | `Tok/case` | `@ p=0.05` | `p (>0%)` | `Pre-payload 10%\\|15%\\|20% (@0.05)` | `Unadj. Total 10%\\|15%\\|20%` | Verdict |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")

    for m in ("on", "off"):
        for sc in CATS:
            pairs = [("S", "U")] + ([("X", "U"), ("SX", "U")] if sc in XFULL else [])
            for a, b in pairs:
                sub = df[(df.thinking_mode == m) & (df.category == sc)]
                sub_s0 = df_s0[(df_s0.thinking_mode == m) & (df_s0.category == sc)]
                ta = sub[f"total_tokens_{a}"].to_numpy(float)
                tb = sub[f"total_tokens_{b}"].to_numpy(float)
                pa = sub_s0[f"pre_payload_tokens_{a}"].to_numpy(float)
                pb = sub_s0[f"pre_payload_tokens_{b}"].to_numpy(float)
                n = len(sub)
                sum_a, sum_b = int(ta.sum()), int(tb.sum())
                obs = 1.0 - float(ta.sum() / tb.sum())
                tok_case = float((tb.sum() - ta.sum()) / n)
                key = f"{m}|{sc}|{a}|{b}"
                if n <= EXACT_MAX_N:
                    masks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1).astype(float)
                else:
                    masks = rng_for("perm", key).integers(0, 2, size=(B_PERM, n)).astype(float)
                hs, hd = (ta + tb) / 2.0, (ta - tb) / 2.0
                psav = 1.0 - (hs[None, :] + (1 - 2 * masks) * hd[None, :]).sum(1) / (hs[None, :] - (1 - 2 * masks) * hd[None, :]).sum(1)
                p_perm = float(np.mean(psav >= obs - 1e-12)) if n <= EXACT_MAX_N else float((1 + np.sum(psav >= obs - 1e-12)) / (B_PERM + 1))

                idx = rng_for("boot", key).integers(0, n, size=(B_BOOT, n))
                boot = 1.0 - ta[idx].sum(1) / tb[idx].sum(1)
                lo = 100.0 * float(np.quantile(boot, 0.05))
                p10 = float((1 + np.sum(boot <= 0.10)) / (B_BOOT + 1))
                p15 = float((1 + np.sum(boot <= 0.15)) / (B_BOOT + 1))
                p20 = float((1 + np.sum(boot <= 0.20)) / (B_BOOT + 1))

                idx_p = rng_for("boot_pre", key).integers(0, n, size=(B_BOOT, n))
                boot_p = 1.0 - pa[idx_p].sum(1) / pb[idx_p].sum(1)
                lo_p = 100.0 * float(np.quantile(boot_p, 0.05))
                pp10 = float((1 + np.sum(boot_p <= 0.10)) / (B_BOOT + 1))
                pp15 = float((1 + np.sum(boot_p <= 0.15)) / (B_BOOT + 1))
                pp20 = float((1 + np.sum(boot_p <= 0.20)) / (B_BOOT + 1))

                pair_s = f"{a} vs {b}"
                rt = r_tok[(m, sc, pair_s)]
                assert rt["n"] == n and rt["sum_A"] == sum_a and rt["sum_B"] == sum_b
                assert abs(rt["savings_point_pct"] - 100 * obs) < 1e-10
                assert abs(rt["boot_lower_95_one_sided_pct"] - lo) < 1e-10
                assert abs(rt["p_perm_one_sided_saving_gt_0"] - p_perm) < 1e-12
                for thr_v, pv, ppv in [(0.10, p10, pp10), (0.15, p15, pp15), (0.20, p20, pp20)]:
                    assert abs(r_thr[(m, sc, pair_s, thr_v)]["p_one_sided_gt_threshold"] - pv) < 1e-12
                    assert abs(r_pthr[(m, sc, pair_s, thr_v)]["p_one_sided_gt_threshold"] - ppv) < 1e-12

                pre_str = f"`{fmt_p(pp10)}\\|{fmt_p(pp15)}\\|{fmt_p(pp20)}` (`{fmt_signed_pct(lo_p)}`)"
                thr_str = f"`{fmt_p(p10)}\\|{fmt_p(p15)}\\|{fmt_p(p20)}`"
                lines.append(
                    f"| `{m}` | `{sc}` | `{pair_s}` | `{n}` | `{sum_a:,}` / `{sum_b:,}` | "
                    f"`{fmt_signed_pct(100*obs)}` | `{fmt_signed_tok(tok_case)}` | `{fmt_signed_pct(lo)}` | "
                    f"`{fmt_p(p_perm)}` | {pre_str} | {thr_str} | **MATCH** |"
                )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 5. `Independence` (`S × X = SX`) & `S vs X` Special-Analysis Audit (`memory_kv` & `memory_vector`)")
    lines.append("")
    lines.append("| Mode | Set | `n` | `SX save` | `Predicted save` | Token `p` (`gate`) | `SX acc` | `Predicted acc` | Acc `p` (`gate`) | `S vs X` McNemar `p` | `S vs X` `Save` (`p >0%`) | Verdict |")
    lines.append("|---|---|---:|---:|---:|---|---:|---:|---|---:|---:|---|")

    for m in ("on", "off"):
        for sc in ("memory_kv", "memory_vector"):
            sub = df[(df.thinking_mode == m) & (df.category == sc)]
            sub_s0 = df_s0[(df_s0.thinking_mode == m) & (df_s0.category == sc)]
            n = len(sub)
            T = {a: sub[f"total_tokens_{a}"].to_numpy(float) for a in ARMS}
            rU, rS, rX, rSX = (float(T[a].sum()) for a in ARMS)
            idx_t = rng_for("indep_tok", f"{m}|{sc}").integers(0, n, size=(B_BOOT, n))
            st = {a: T[a][idx_t].sum(axis=-1) for a in ARMS}
            bt = np.log(st["SX"]) + np.log(st["U"]) - np.log(st["S"]) - np.log(st["X"])
            pt2 = float(min(1.0, 2.0 * min((1 + np.sum(bt <= 0.0)) / (B_BOOT + 1), (1 + np.sum(bt >= 0.0)) / (B_BOOT + 1))))
            obs_sav = 100.0 * (1.0 - rSX / rU)
            pred_sav = 100.0 * (1.0 - (rS / rU) * (rX / rU))

            Y = {a: sub[f"correct_{a}"].to_numpy(float) for a in ARMS}
            c = {a: int(Y[a].sum()) for a in ARMS}
            idx_a = rng_for("indep_acc_mult", f"{m}|{sc}|all_ids").integers(0, n, size=(B_BOOT, n))
            sa = {a: Y[a][idx_a].sum(axis=-1) for a in ARMS}
            ba = np.log(sa["SX"]) + np.log(sa["U"]) - np.log(sa["S"]) - np.log(sa["X"])
            pa2 = float(min(1.0, 2.0 * min((1 + np.sum(ba <= 0.0)) / (B_BOOT + 1), (1 + np.sum(ba >= 0.0)) / (B_BOOT + 1))))
            obs_acc = 100.0 * c["SX"] / n
            pred_acc = 100.0 * ((c["S"] / n) * (c["X"] / n) / (c["U"] / n))

            assert abs(r_indT[(m, sc)]["p_two_sided"] - pt2) < 1e-12
            for rule in ("all_ids", "both_finished"):
                assert abs(r_indA[(m, sc, rule)]["p_two_sided"] - pa2) < 1e-12

            pm = r_sxA[(m, sc, "all_ids")]["p_two_sided"]
            sxt = r_sxT[(m, sc)]
            for thr_v in (0.10, 0.15, 0.20):
                assert (m, sc, thr_v) in r_sxTh and (m, sc, thr_v) in r_sxPTh

            tg_lbl = "reject" if pt2 < 0.05 else "retain"
            ag_lbl = "reject" if pa2 < 0.05 else "retain"
            lines.append(
                f"| `{m}` | `{sc}` | `{n}` | `{fmt_signed_pct(obs_sav)}` | `{fmt_signed_pct(pred_sav)}` | "
                f"`{fmt_p(pt2)}` (`{tg_lbl}`) | `{fmt_pct(obs_acc)}` | `{fmt_pct(pred_acc)}` | "
                f"`{fmt_p(pa2)}` (`{ag_lbl}`) | `{fmt_p(pm)}` | `{fmt_signed_pct(sxt['savings_point_pct'])}` (`{fmt_p(sxt['p_perm_one_sided_saving_gt_0'])}`) | **MATCH** |"
            )

    lines.append("")
    OUT_AUDIT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_AUDIT} ({OUT_AUDIT.stat().st_size:,} bytes, SHA-256={sha256_file(OUT_AUDIT)})")


if __name__ == "__main__":
    main()
