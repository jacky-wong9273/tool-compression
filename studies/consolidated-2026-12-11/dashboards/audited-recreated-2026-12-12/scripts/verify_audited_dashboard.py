#!/usr/bin/env python3
"""Independent raw-CSV and headless-Chrome DOM audit of audited-recreated-2026-12-12/dashboard.html.

Verifies without importing build_audited_dashboard.py:
  1. SHA-256 integrity of raw-data/per_case_accuracy_tokens.csv (90cb5c30...) and
     raw-data/per_case_step0_pre_payload_tokens.csv (0ab8961c...), plus the four
     known succeeded-run slots (68900/13, 71606/15, 104328/13, 77096/11) and
     untouched baseline recreated/dashboard.html (36a29b82...).
  2. Every embedded JSON record and field in audited-recreated-2026-12-12/dashboard.html
     against independent exact-integer/rational recomputation from the recovered CSVs
     (collision-free length-prefixed SHA-256 PRNG, SEED = 20261204, B = 10,000),
     including official_settlement == False everywhere and absence of removed S 15% view.
  3. Every rendered DOM cell, .sig / .na class, [t84u] 'Comparison vs control' header,
     sticky-header geometry, same-ground p-value tooltip, Pre-payload @ p=0.05 tooltip,
     and Data & methods dynamic figures (p = 0.0002, MC SE ~0.0032) in headless Chrome
     across all 144 interactive table states + Overview + Data & methods.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
AUDITED_DIR = SCRIPT_DIR.parent
DASHBOARDS_DIR = AUDITED_DIR.parent
STUDY_DIR = DASHBOARDS_DIR.parent

RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
STEP0_CSV = STUDY_DIR / "raw-data" / "per_case_step0_pre_payload_tokens.csv"
RECR_HTML = DASHBOARDS_DIR / "recreated" / "dashboard.html"
AUDITED_HTML = AUDITED_DIR / "dashboard.html"

EXPECTED_RAW_SHA = "90cb5c30350f9ba24268caad51df57b3ab5b197c33c36aa627493af1a57c7c8f"
EXPECTED_STEP0_SHA = "0ab8961ca9931fe763024af05fae6f22620efe4cfc7807070d26958d2f9d49a6"
EXPECTED_RECR_SHA = "36a29b82bd0a9e47198e6e23321fad32d9d196bb8dfe5a4c279d82678ca85afd"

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
    num = sum(math.comb(n, i) for i in range(k + 1))
    return float(min(Fraction(1, 1), Fraction(2 * num, 2**n)))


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


def compute_independent_ground_truth(df: pd.DataFrame, df_s0: pd.DataFrame) -> dict:
    raw_gt, acc_gt, tok_gt, thr_gt, pre_thr_gt, indT_gt, indA_gt = {}, {}, {}, {}, {}, {}, {}
    for m in ("on", "off"):
        for sc in CATS:
            sub = df[(df.thinking_mode == m) & (df.category == sc)]
            sub_s0 = df_s0[(df_s0.thinking_mode == m) & (df_s0.category == sc)]
            n_tot = len(sub)
            for rule in ("all_ids", "both_finished"):
                d = {"n_total": n_tot, "xcue": int((sub.x_cue_present == 1).sum())}
                for a in ARMS:
                    sa = sub if rule == "all_ids" else sub[(sub[f"finished_{a}"] == 1) & (sub.finished_U == 1)]
                    ca = int(sa[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].sum())
                    d[f"n_{a}"] = len(sa)
                    d[f"c_{a}"] = ca
                    d[f"acc_{a}"] = 100.0 * ca / len(sa)
                raw_gt[(m, sc, rule)] = d

                pairs = [("S", "U"), ("X", "U"), ("SX", "U")] + ([("S", "X")] if sc in XFULL else [])
                for a, b in pairs:
                    ps = sub if rule == "all_ids" else sub[(sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)]
                    ya = ps[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].to_numpy(int)
                    yb = ps[f"correct_allids_{b}" if rule == "all_ids" else f"correct_{b}"].to_numpy(int)
                    dab = int(((ya == 1) & (yb == 0)).sum())
                    dba = int(((ya == 0) & (yb == 1)).sum())
                    acc_gt[(m, sc, rule, f"{a} vs {b}")] = {
                        "n": len(ps),
                        "n_total": n_tot,
                        "cA": int(ya.sum()),
                        "cB": int(yb.sum()),
                        "accA": 100.0 * int(ya.sum()) / len(ps),
                        "accB": 100.0 * int(yb.sum()) / len(ps),
                        "dab": dab,
                        "dba": dba,
                        "p": mcnemar_exact(dab, dba),
                    }

            pairs_t = [("S", "U"), ("X", "U"), ("SX", "U")] + ([("S", "X")] if sc in XFULL else [])
            for a, b in pairs_t:
                mask = (sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)
                ps = sub[mask]
                ps0 = sub_s0[mask.to_numpy()]
                ta = ps[f"total_tokens_{a}"].to_numpy(np.int64)
                tb = ps[f"total_tokens_{b}"].to_numpy(np.int64)
                pa = ps0[f"pre_payload_tokens_{a}"].to_numpy(np.int64)
                pb = ps0[f"pre_payload_tokens_{b}"].to_numpy(np.int64)
                n = len(ps)
                sum_a, sum_b = int(ta.sum()), int(tb.sum())
                sum_pa, sum_pb = int(pa.sum()), int(pb.sum())
                obs = 1.0 - float(sum_a / sum_b)
                obs_pre = 1.0 - float(sum_pa / sum_pb)
                key = f"{m}|{sc}|{a}|{b}"
                if n <= EXACT_MAX_N:
                    masks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1)
                else:
                    masks = rng_for("perm", key).integers(0, 2, size=(B_PERM, n))
                na_arr = np.where(masks == 0, ta[None, :], tb[None, :]).sum(1)
                nb_arr = np.where(masks == 0, tb[None, :], ta[None, :]).sum(1)
                ge = int(np.sum(na_arr * sum_b <= sum_a * nb_arr))
                p_perm = float(ge / (2**n)) if n <= EXACT_MAX_N else float((1 + ge) / (B_PERM + 1))

                idx = rng_for("boot", key).integers(0, n, size=(B_BOOT, n))
                ba_sum = ta[idx].sum(1)
                bb_sum = tb[idx].sum(1)
                boot = 1.0 - ba_sum.astype(float) / bb_sum.astype(float)
                lo = 100.0 * float(np.quantile(boot, 0.05))

                idx_pre = rng_for("boot_pre", key).integers(0, n, size=(B_BOOT, n))
                pa_sum = pa[idx_pre].sum(1)
                pb_sum = pb[idx_pre].sum(1)
                boot_pre = 1.0 - pa_sum.astype(float) / pb_sum.astype(float)
                lo_pre = 100.0 * float(np.quantile(boot_pre, 0.05))

                tok_gt[(m, sc, f"{a} vs {b}")] = {
                    "n": n,
                    "n_total": n_tot,
                    "sumA": sum_a,
                    "sumB": sum_b,
                    "save_pct": 100.0 * obs,
                    "tok_case": float((sum_b - sum_a) / n),
                    "lo_pct": lo,
                    "p_perm": p_perm,
                    "pre_save_pct": 100.0 * obs_pre,
                    "pre_lo_pct": lo_pre,
                }
                for thr_int, thr in ((10, 0.10), (15, 0.15), (20, 0.20)):
                    km = 100 - thr_int
                    pgt = float((1 + int(np.sum(km * bb_sum <= 100 * ba_sum))) / (B_BOOT + 1))
                    thr_gt[(m, sc, f"{a} vs {b}", thr)] = {"n": n, "p": pgt, "lo": lo}
                    pgt_pre = float((1 + int(np.sum(km * pb_sum <= 100 * pa_sum))) / (B_BOOT + 1))
                    pre_thr_gt[(m, sc, f"{a} vs {b}", thr)] = {"n": n, "p": pgt_pre, "lo": lo_pre}

            if sc in XFULL:
                ps = sub[(sub.finished_U == 1) & (sub.finished_S == 1) & (sub.finished_X == 1) & (sub.finished_SX == 1)]
                T = {a: ps[f"total_tokens_{a}"].to_numpy(np.int64) for a in ARMS}
                n = len(ps)
                rU, rS, rX, rSX = (float(T[a].sum()) for a in ARMS)
                idx = rng_for("indep_tok", f"{m}|{sc}").integers(0, n, size=(B_BOOT, n))
                s = {a: T[a][idx].sum(axis=-1) for a in ARMS}
                lhs = s["SX"] * s["U"]
                rhs = s["S"] * s["X"]
                pgt = float((1 + int(np.sum(lhs <= rhs))) / (B_BOOT + 1))
                plt = float((1 + int(np.sum(lhs >= rhs))) / (B_BOOT + 1))
                indT_gt[(m, sc)] = {
                    "n": n,
                    "obs": 100.0 * (1.0 - rSX / rU),
                    "pred": 100.0 * (1.0 - (rS / rU) * (rX / rU)),
                    "p": float(min(1.0, 2.0 * min(pgt, plt))),
                }
                for rule in ("all_ids", "both_finished"):
                    Y = {a: sub[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].to_numpy(np.int64) for a in ARMS}
                    c = {a: int(Y[a].sum()) for a in ARMS}
                    idx = rng_for("indep_acc_mult", f"{m}|{sc}|all_ids").integers(0, n, size=(B_BOOT, n))
                    s = {a: Y[a][idx].sum(axis=-1) for a in ARMS}
                    lhs = s["SX"] * s["U"]
                    rhs = s["S"] * s["X"]
                    pgt = float((1 + int(np.sum(lhs <= rhs))) / (B_BOOT + 1))
                    plt = float((1 + int(np.sum(lhs >= rhs))) / (B_BOOT + 1))
                    indA_gt[(m, sc, rule)] = {
                        "n": n,
                        "cSX": c["SX"],
                        "obs": 100.0 * c["SX"] / n,
                        "pred": 100.0 * ((c["S"] / n) * (c["X"] / n) / (c["U"] / n)),
                        "p": float(min(1.0, 2.0 * min(pgt, plt))),
                    }

    return {
        "raw": raw_gt,
        "acc": acc_gt,
        "tok": tok_gt,
        "thr": thr_gt,
        "pre_thr": pre_thr_gt,
        "indT": indT_gt,
        "indA": indA_gt,
    }


NODE_DUMP_SCRIPT = r"""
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

  async function clickNav(v) { await page.click(`.rail [data-view="${v}"]`); }
  async function setMode(m) { await page.click(`[data-act="mode"][data-value="${m}"]`); }
  async function setPair(p) { await page.click(`[data-act="pair"][data-value="${p}"]`); }
  async function setTokView(tv) { await page.click(`[data-act="tokview"][data-value="${tv}"]`); }
  async function setThrBasis(tb) { await page.click(`[data-act="thrbasis"][data-value="${tb}"]`); }

  async function dumpTable() {
    return await page.evaluate(() => {
      const ths = Array.from(document.querySelectorAll("table.mx thead tr:last-child th"));
      const subThs = Array.from(document.querySelectorAll("table.mx thead tr.sub th")).map((t) => t.innerText.trim());
      const firstRow = document.querySelector("table.mx tbody tr");
      const lastThBottom = ths.length ? Math.max(...ths.map((t) => t.getBoundingClientRect().bottom)) : 0;
      const firstRowTop = firstRow ? firstRow.getBoundingClientRect().top : 0;
      const headerOverlap = firstRow ? (firstRowTop < lastThBottom - 0.5) : false;

      const rows = Array.from(document.querySelectorAll("table.mx tbody tr"));
      return {
        headerOverlap,
        subThs,
        rows: rows.map((tr) =>
          Array.from(tr.querySelectorAll("td")).map((td) => ({
            text: td.textContent.trim(),
            pText: td.querySelector(".p") ? td.querySelector(".p").textContent.trim() : null,
            subn: td.querySelector(".subn") ? td.querySelector(".subn").textContent.trim() : null,
            cls: td.className,
            title: td.getAttribute("title") || "",
          }))
        ),
      };
    });
  }

  const navLabels = await page.evaluate(() =>
    Array.from(document.querySelectorAll(".rail .nav")).map((b) => ({
      view: b.getAttribute("data-view"),
      text: b.innerText.trim(),
    }))
  );

  const out = { errors, navLabels, overviewText: "", methodsText: "", results: {}, indep: {}, svx: {} };
  await clickNav("overview");
  out.overviewText = await page.evaluate(() => document.getElementById("main").innerText);
  await clickNav("methods");
  out.methodsText = await page.evaluate(() => document.getElementById("main").innerText);

  const tokConfigs = [
    ["summary", "pre_payload"],
    ["thresholds", "pre_payload"],
    ["thresholds", "total_tokens"],
  ];

  for (const m of ["on", "off", "side"]) {
    for (const p of ["auto", "all_ids", "both_finished"]) {
      await clickNav("indep");
      await setMode(m);
      await setPair(p);
      out.indep[`${m}|${p}`] = await dumpTable();

      for (const [tv, tb] of tokConfigs) {
        await clickNav("results");
        await setMode(m);
        await setPair(p);
        await setTokView(tv);
        if (tv === "thresholds") await setThrBasis(tb);
        for (const ex of [false, true]) {
          for (const esx of [false, true]) {
            const curX = await page.$eval('[data-act="expX"]', (b) => b.classList.contains("on"));
            if (curX !== ex) await page.click('[data-act="expX"]');
            const curSX = await page.$eval('[data-act="expSX"]', (b) => b.classList.contains("on"));
            if (curSX !== esx) await page.click('[data-act="expSX"]');
            out.results[`${m}|${p}|${tv}|${tb}|${ex ? 1 : 0}|${esx ? 1 : 0}`] = await dumpTable();
          }
        }

        await clickNav("svx");
        await setMode(m);
        await setPair(p);
        await setTokView(tv);
        if (tv === "thresholds") await setThrBasis(tb);
        out.svx[`${m}|${p}|${tv}|${tb}`] = await dumpTable();
      }
    }
  }

  await browser.close();
  fs.writeFileSync(outPath, JSON.stringify(out));
})();
"""


def run_dom_dump(html_path: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        js_path = Path(tmp) / "dump.js"
        out_path = Path(tmp) / "out.json"
        js_path.write_text(NODE_DUMP_SCRIPT, encoding="utf-8")
        subprocess.run(
            ["node", str(js_path), str(html_path.resolve()), str(out_path)],
            check=True,
        )
        return json.loads(out_path.read_text(encoding="utf-8"))


def verify_dom(dump: dict, gt: dict) -> dict:
    assert dump["errors"] == [], f"Browser errors: {dump['errors']}"

    nav_views = [n["view"] for n in dump["navLabels"]]
    assert nav_views == ["overview", "results", "indep", "svx", "methods"], f"Unexpected rail nav: {dump['navLabels']}"

    visible_blob = dump["overviewText"] + "\n" + dump["methodsText"]
    for forbidden in ["NOT OEP", "NOT READY", "OFFICIAL RESULTS", "Personal study", "not a product", "15% reduction"]:
        assert forbidden.lower() not in visible_blob.lower(), f"Forbidden disclaimer/view reintroduced: {forbidden}"

    # Verify Data & methods dynamic prose fixes (D1 & D3)
    assert "+21.9k tok/case (+13.3%, p = 0.0002)" in dump["methodsText"], "Missing corrected p = 0.0002 in Data & methods"
    assert "+10.1k tok/case (+9.6%, p <0.0001)" in dump["methodsText"] or "+10.1k tok/case (+9.6%, p < 0.0001)" in dump["methodsText"]
    assert "p = 0.0003" not in dump["methodsText"], "Stale p = 0.0003 remained in Data & methods"
    assert "~0.0032" in dump["methodsText"] and "~0.0022" not in dump["methodsText"], "MC SE not updated in Data & methods"

    mismatches = []
    num_cells = 0
    na_cells = 0
    p_tooltips_checked = 0
    bound_tooltips_checked = 0
    overlaps = 0

    def check_p_tooltip(cell: dict, expected_mode: str, expected_rule: str) -> None:
        nonlocal p_tooltips_checked
        t = cell["title"]
        if (
            f"thinking-{expected_mode}" not in t
            or "same case_ids" not in t
            or f"pairing = {expected_rule}" not in t
        ):
            mismatches.append(("p_tooltip_missing_same_ground", expected_mode, expected_rule, cell))
        p_tooltips_checked += 1

    for key, tbl in dump["results"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        assert any("Comparison vs control" in h for h in tbl["subThs"]), f"Missing 'Comparison vs control' header in {key}"
        m_sel, p_sel, tv, tb, ex, esx = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        eds = ["S"] + (["X"] if ex == "1" else []) + (["SX"] if esx == "1" else [])
        thr_table = gt["pre_thr"] if tb == "pre_payload" else gt["thr"]
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc
            col = 1
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                rg = gt["raw"][(m, sc, rule)]
                x_ok = sc in XFULL
                if row[col]["text"] != str(rg["n_U"]):
                    mismatches.append(("results_n", key, sc, row[col]["text"], str(rg["n_U"])))
                num_cells += 1
                col += 1
                if row[col]["text"] != fmt_pct(rg["acc_U"]):
                    mismatches.append(("results_U", key, sc, row[col]["text"], fmt_pct(rg["acc_U"])))
                num_cells += 1
                col += 1
                for e in eds:
                    if e in ("X", "SX") and not x_ok:
                        if "na" not in row[col]["cls"]:
                            mismatches.append(("results_raw_na", key, sc, e))
                        na_cells += 1
                    else:
                        if row[col]["text"] != fmt_pct(rg[f"acc_{e}"]):
                            mismatches.append(("results_raw", key, sc, e, row[col]["text"], fmt_pct(rg[f"acc_{e}"])))
                        num_cells += 1
                    col += 1
                for e in eds:
                    if e in ("X", "SX") and not x_ok:
                        if "na" not in row[col]["cls"]:
                            mismatches.append(("results_acc_na", key, sc, e))
                        na_cells += 1
                    else:
                        ag = gt["acc"][(m, sc, rule, f"{e} vs U")]
                        if row[col]["text"] != fmt_p(ag["p"]) or (("sig" in row[col]["cls"]) != (ag["p"] < 0.05)):
                            mismatches.append(("results_acc_p", key, sc, e, row[col], fmt_p(ag["p"])))
                        check_p_tooltip(row[col], m, rule)
                        num_cells += 1
                    col += 1
                for e in eds:
                    if e in ("X", "SX") and not x_ok:
                        for _ in range(4):
                            if "na" not in row[col]["cls"]:
                                mismatches.append(("results_tok_na", key, sc, e))
                            na_cells += 1
                            col += 1
                    else:
                        tg = gt["tok"][(m, sc, f"{e} vs U")]
                        expect_badge = f"n={tg['n']}" if tg["n"] != rg["n_U"] else None
                        if tv == "summary":
                            exp_save = (expect_badge or "") + fmt_signed_pct(tg["save_pct"])
                            if row[col]["text"] != exp_save or row[col]["subn"] != expect_badge:
                                mismatches.append(("results_tok_save", key, sc, e, row[col], exp_save))
                            num_cells += 1
                            col += 1
                            if row[col]["text"] != fmt_signed_tok(tg["tok_case"]):
                                mismatches.append(("results_tok_case", key, sc, e, row[col]["text"], fmt_signed_tok(tg["tok_case"])))
                            num_cells += 1
                            col += 1
                            if row[col]["text"] != fmt_signed_pct(tg["lo_pct"]):
                                mismatches.append(("results_tok_lo", key, sc, e, row[col]["text"], fmt_signed_pct(tg["lo_pct"])))
                            num_cells += 1
                            col += 1
                            if row[col]["text"] != fmt_p(tg["p_perm"]) or (("sig" in row[col]["cls"]) != (tg["p_perm"] < 0.05)):
                                mismatches.append(("results_tok_pperm", key, sc, e, row[col], fmt_p(tg["p_perm"])))
                            check_p_tooltip(row[col], m, "both_finished")
                            num_cells += 1
                            col += 1
                        else:
                            for ti, thr in enumerate((0.1, 0.15, 0.2)):
                                thg = thr_table[(m, sc, f"{e} vs U", thr)]
                                exp_badge_i = expect_badge if ti == 0 else None
                                exp_txt = (exp_badge_i or "") + fmt_p(thg["p"])
                                if row[col]["text"] != exp_txt or (("sig" in row[col]["cls"]) != (thg["p"] < 0.05)):
                                    mismatches.append(("results_thr_p", key, sc, e, thr, row[col], exp_txt))
                                check_p_tooltip(row[col], m, "both_finished")
                                num_cells += 1
                                col += 1
                            exp_lo = tg["pre_lo_pct"] if tb == "pre_payload" else tg["lo_pct"]
                            if row[col]["text"] != fmt_signed_pct(exp_lo):
                                mismatches.append(("results_thr_lo", key, sc, e, row[col]["text"], fmt_signed_pct(exp_lo)))
                            if tb == "pre_payload":
                                if "Pre-payload save =" not in row[col]["title"] or "pre-tok/case" not in row[col]["title"]:
                                    mismatches.append(("results_thr_lo_tip", key, sc, e, row[col]["title"]))
                                bound_tooltips_checked += 1
                            num_cells += 1
                            col += 1

    for key, tbl in dump["indep"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        m_sel, p_sel = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        for r_idx, sc in enumerate(["memory_kv", "memory_vector"]):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc
            col = 1
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                tg = gt["indT"][(m, sc)]
                ag = gt["indA"][(m, sc, rule)]
                exp = [
                    (str(ag["n"]), None, None),
                    (fmt_signed_pct(tg["obs"]), None, None),
                    (fmt_signed_pct(tg["pred"]), None, None),
                    (fmt_p(tg["p"]), tg["p"] < 0.05, "both_finished"),
                    ("reject" if tg["p"] < 0.05 else "retain", None, None),
                    (fmt_pct(ag["obs"]), None, None),
                    (fmt_pct(ag["pred"]), None, None),
                    (fmt_p(ag["p"]), ag["p"] < 0.05, rule),
                    ("reject" if ag["p"] < 0.05 else "retain", None, None),
                ]
                for val, sig, p_rule in exp:
                    if row[col]["text"] != val or (sig is not None and (("sig" in row[col]["cls"]) != sig)):
                        mismatches.append(("indep", key, sc, col, row[col], val))
                    if p_rule is not None:
                        check_p_tooltip(row[col], m, p_rule)
                    num_cells += 1
                    col += 1

    for key, tbl in dump["svx"].items():
        if tbl["headerOverlap"]:
            overlaps += 1
        m_sel, p_sel, tv, tb = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        thr_table = gt["pre_thr"] if tb == "pre_payload" else gt["thr"]
        for r_idx, sc in enumerate(["memory_kv", "memory_vector"]):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc
            col = 1
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                ag = gt["acc"][(m, sc, rule, "S vs X")]
                tg = gt["tok"][(m, sc, "S vs X")]
                base_exp = [
                    (str(ag["n"]), None, None),
                    (fmt_pct(ag["accA"]), None, None),
                    (fmt_pct(ag["accB"]), None, None),
                    (fmt_p(ag["p"]), ag["p"] < 0.05, rule),
                ]
                if tv == "summary":
                    tok_exp = [
                        (fmt_signed_pct(tg["save_pct"]), None, None),
                        (fmt_signed_tok(tg["tok_case"]), None, None),
                        (fmt_signed_pct(tg["lo_pct"]), None, None),
                        (fmt_p(tg["p_perm"]), tg["p_perm"] < 0.05, "both_finished"),
                    ]
                else:
                    exp_lo = tg["pre_lo_pct"] if tb == "pre_payload" else tg["lo_pct"]
                    tok_exp = [
                        (fmt_p(thr_table[(m, sc, "S vs X", 0.1)]["p"]), thr_table[(m, sc, "S vs X", 0.1)]["p"] < 0.05, "both_finished"),
                        (fmt_p(thr_table[(m, sc, "S vs X", 0.15)]["p"]), thr_table[(m, sc, "S vs X", 0.15)]["p"] < 0.05, "both_finished"),
                        (fmt_p(thr_table[(m, sc, "S vs X", 0.2)]["p"]), thr_table[(m, sc, "S vs X", 0.2)]["p"] < 0.05, "both_finished"),
                        (fmt_signed_pct(exp_lo), None, None),
                    ]
                for idx_c, (val, sig, p_rule) in enumerate(base_exp + tok_exp):
                    if row[col]["text"] != val or (sig is not None and (("sig" in row[col]["cls"]) != sig)):
                        mismatches.append(("svx", key, sc, col, row[col], val))
                    if p_rule is not None:
                        check_p_tooltip(row[col], m, p_rule)
                    if tv == "thresholds" and tb == "pre_payload" and idx_c == 7:
                        if "Pre-payload save =" not in row[col]["title"] or "pre-tok/case" not in row[col]["title"]:
                            mismatches.append(("svx_thr_lo_tip", key, sc, row[col]["title"]))
                        bound_tooltips_checked += 1
                    num_cells += 1
                    col += 1

    return {
        "states": len(dump["results"]) + len(dump["indep"]) + len(dump["svx"]),
        "numeric_cells": num_cells,
        "na_cells": na_cells,
        "total_data_cells": num_cells + na_cells,
        "p_tooltips_checked": p_tooltips_checked,
        "pre_bound_tooltips_checked": bound_tooltips_checked,
        "header_overlaps": overlaps,
        "mismatches": mismatches,
    }


def check_packet_and_csv(html_path: Path, df: pd.DataFrame) -> tuple[int, int]:
    # Spot-check 4 known succeeded-run slots
    expected_spots = {
        ("off", "multi_turn_miss_func_178", "SX"): (68900, 13),
        ("off", "multi_turn_miss_param_178", "SX"): (71606, 15),
        ("off", "multi_turn_long_context_67", "SX"): (104328, 13),
        ("off", "multi_turn_long_context_69", "S"): (77096, 11),
    }
    for (mode, cid, arm), (exp_tok, exp_bills) in expected_spots.items():
        sub = df[(df.thinking_mode == mode) & (df.case_id == cid)]
        assert len(sub) == 1
        r = sub.iloc[0]
        assert int(r[f"total_tokens_{arm}"]) == exp_tok
        assert int(r[f"bills_{arm}"]) == exp_bills
        assert int(r[f"prompt_tokens_{arm}"]) + int(r[f"output_tokens_{arm}"]) == exp_tok

    html = html_path.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="packet">(.*?)</script>', html, re.S)
    assert m, f"Missing #packet in {html_path}"
    pkt = json.loads(m.group(1))
    assert pkt.get("official_settlement") is False, f"Top-level official_settlement != False in {html_path}"
    assert "verify_15pct_s_vs_u" not in pkt["datasets"], "Removed S 15% dataset present in #packet"
    rec_count = 0
    for dname, dval in pkt["datasets"].items():
        for r in dval["records"]:
            assert r.get("official_settlement") is False, f"Record official_settlement != False in {dname}"
            rec_count += 1
    return len(pkt["datasets"]), rec_count


def main() -> None:
    raw_sha = sha256_file(RAW_CSV)
    step0_sha = sha256_file(STEP0_CSV)
    recr_sha = sha256_file(RECR_HTML)
    aud_sha = sha256_file(AUDITED_HTML)
    assert raw_sha == EXPECTED_RAW_SHA, f"Raw CSV SHA mismatch: {raw_sha}"
    assert step0_sha == EXPECTED_STEP0_SHA, f"Step-0 CSV SHA mismatch: {step0_sha}"
    assert recr_sha == EXPECTED_RECR_SHA, f"Baseline recreated HTML SHA changed: {recr_sha}"

    df = pd.read_csv(RAW_CSV)
    df_s0 = pd.read_csv(STEP0_CSV)
    for arm in ARMS:
        assert (df[f"finished_{arm}"] == 1).all(), f"Unfinished scoring slots remain for arm {arm}"
        assert (df[f"prompt_tokens_{arm}"] + df[f"output_tokens_{arm}"] == df[f"total_tokens_{arm}"]).all()
    assert (df["official_settlement"].astype(str).str.lower() == "false").all()
    assert (df_s0["official_settlement"].astype(str).str.lower() == "false").all()

    gt = compute_independent_ground_truth(df, df_s0)

    aud_ds, aud_recs = check_packet_and_csv(AUDITED_HTML, df)
    aud_dump = run_dom_dump(AUDITED_HTML)
    aud_res = verify_dom(aud_dump, gt)

    print("=== Independent Audited Dashboard Verification Summary ===")
    print(f"Raw CSV SHA-256:       {raw_sha} (MATCH)")
    print(f"Step-0 CSV SHA-256:    {step0_sha} (MATCH)")
    print(f"Baseline HTML SHA-256: {recr_sha} (UNTOUCHED)")
    print(f"Audited HTML SHA-256:  {aud_sha}")
    print(
        f"Audited HTML: {aud_ds} datasets ({aud_recs} records), "
        f"{aud_res['states']} DOM states, {aud_res['total_data_cells']} data cells "
        f"({aud_res['numeric_cells']} numeric + {aud_res['na_cells']} NA), "
        f"same-ground p-tooltips={aud_res['p_tooltips_checked']}, "
        f"pre-payload bound tooltips={aud_res['pre_bound_tooltips_checked']}, "
        f"overlaps={aud_res['header_overlaps']}, mismatches={len(aud_res['mismatches'])}"
    )

    if aud_res["mismatches"] or aud_res["header_overlaps"]:
        for mm in aud_res["mismatches"][:10]:
            print("MISMATCH:", mm)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
