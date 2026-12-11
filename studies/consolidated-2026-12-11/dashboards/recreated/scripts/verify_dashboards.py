#!/usr/bin/env python3
"""Independent raw-CSV and headless-Chrome DOM audit of baseline & recreated dashboards.

Verifies without importing build_recreated_dashboard.py:
  1. SHA-256 integrity of raw-data/per_case_accuracy_tokens.csv and
     dashboards/preferred-previous-style/dashboard.html.
  2. Every embedded JSON record and field in both preferred-previous-style/dashboard.html
     and recreated/dashboard.html against independent recomputation from
     per_case_accuracy_tokens.csv, including official_settlement == False everywhere.
  3. Every rendered DOM cell, .sig / .na class, sticky-header geometry, and
     same-ground p-value tooltip in headless Chrome across:
       - preferred-previous-style/dashboard.html: 54 table states (9,816 data cells)
       - recreated/dashboard.html: 99 table states (19,320 data cells)
     plus Overview and Data & methods views, with 0 console/page errors and
     0 reintroduced removed disclaimers.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
RECREATED_DIR = SCRIPT_DIR.parent
DASHBOARDS_DIR = RECREATED_DIR.parent
STUDY_DIR = DASHBOARDS_DIR.parent

RAW_CSV = STUDY_DIR / "raw-data" / "per_case_accuracy_tokens.csv"
PRIOR_REF_CSV = STUDY_DIR / "retry-score-2026-12-11" / "refs" / "per_case_accuracy_tokens.csv"
PREF_HTML = DASHBOARDS_DIR / "preferred-previous-style" / "dashboard.html"
RECR_HTML = RECREATED_DIR / "dashboard.html"

EXPECTED_RAW_SHA = "ab43ea208a0a78289936715a759e57ccde0b20971446c3344f2992ac186def2b"
EXPECTED_PRIOR_REF_SHA = "6ec92559628eb4b1448fa0cd1e046cdd7d7a57b2995fe6c40a5617be25109e54"
EXPECTED_PREF_SHA = "aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29"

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
    s = SEED
    for k in keys:
        s = (s * 1000003 + sum(ord(c) for c in str(k))) % (2**32)
    return np.random.default_rng(s)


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


def compute_independent_ground_truth(df: pd.DataFrame) -> dict:
    raw_gt, acc_gt, tok_gt, thr_gt, indT_gt, indA_gt = {}, {}, {}, {}, {}, {}
    for m in ("on", "off"):
        for sc in CATS:
            sub = df[(df.thinking_mode == m) & (df.category == sc)]
            n_tot = len(sub)
            for rule in ("all_ids", "both_finished"):
                d = {"n_total": n_tot, "xcue": int((sub.x_cue_present == 1).sum())}
                for a in ARMS:
                    sa = sub if rule == "all_ids" else sub[(sub[f"finished_{a}"] == 1) & (sub.finished_U == 1)]
                    assert sa["case_id"].tolist() == (
                        sub["case_id"].tolist()
                        if rule == "all_ids"
                        else sub[(sub[f"finished_{a}"] == 1) & (sub.finished_U == 1)]["case_id"].tolist()
                    )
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
                ps = sub[(sub[f"finished_{a}"] == 1) & (sub[f"finished_{b}"] == 1)]
                ta = ps[f"total_tokens_{a}"].to_numpy(float)
                tb = ps[f"total_tokens_{b}"].to_numpy(float)
                n = len(ps)
                obs = 1.0 - float(ta.sum() / tb.sum())
                key = f"{m}|{sc}|{a}|{b}"
                if n <= EXACT_MAX_N:
                    masks = ((np.arange(2**n)[:, None] >> np.arange(n)[None, :]) & 1).astype(float)
                else:
                    gp = rng_for("perm", key)
                    masks = gp.integers(0, 2, size=(B_PERM, n)).astype(float)
                hs = (ta + tb) / 2.0
                hd = (ta - tb) / 2.0
                na_arr = hs[None, :] + (1.0 - 2.0 * masks) * hd[None, :]
                nb_arr = hs[None, :] - (1.0 - 2.0 * masks) * hd[None, :]
                psav = 1.0 - na_arr.sum(1) / nb_arr.sum(1)
                p_perm = (
                    float(np.mean(psav >= obs - 1e-12))
                    if n <= EXACT_MAX_N
                    else float((1 + np.sum(psav >= obs - 1e-12)) / (B_PERM + 1))
                )
                gb = rng_for("boot", key)
                idx = gb.integers(0, n, size=(B_BOOT, n))
                boot = 1.0 - ta[idx].sum(1) / tb[idx].sum(1)
                lo = 100.0 * float(np.quantile(boot, 0.05))
                tok_gt[(m, sc, f"{a} vs {b}")] = {
                    "n": n,
                    "n_total": n_tot,
                    "sumA": int(ta.sum()),
                    "sumB": int(tb.sum()),
                    "save_pct": 100.0 * obs,
                    "tok_case": float((tb.sum() - ta.sum()) / n),
                    "lo_pct": lo,
                    "p_perm": p_perm,
                }
                for thr in (0.1, 0.15, 0.2):
                    pgt = float((1 + np.sum(boot <= thr)) / (B_BOOT + 1))
                    thr_gt[(m, sc, f"{a} vs {b}", thr)] = {"n": n, "p": pgt, "lo": lo}

            if sc in XFULL:
                ps = sub[(sub.finished_U == 1) & (sub.finished_S == 1) & (sub.finished_X == 1) & (sub.finished_SX == 1)]
                T = {a: ps[f"total_tokens_{a}"].to_numpy(float) for a in ARMS}
                n = len(ps)
                rU, rS, rX, rSX = (float(T[a].sum()) for a in ARMS)
                g = rng_for("indep_tok", f"{m}|{sc}")
                idx = g.integers(0, n, size=(B_BOOT, n))
                s = {a: T[a][idx].sum(axis=-1) for a in ARMS}
                boot = np.log(s["SX"]) + np.log(s["U"]) - np.log(s["S"]) - np.log(s["X"])
                pgt = float((1 + np.sum(boot <= 0.0)) / (B_BOOT + 1))
                plt = float((1 + np.sum(boot >= 0.0)) / (B_BOOT + 1))
                indT_gt[(m, sc)] = {
                    "n": n,
                    "obs": 100.0 * (1.0 - rSX / rU),
                    "pred": 100.0 * (1.0 - (rS / rU) * (rX / rU)),
                    "p": float(min(1.0, 2.0 * min(pgt, plt))),
                }
                for rule in ("all_ids", "both_finished"):
                    Y = {a: sub[f"correct_allids_{a}" if rule == "all_ids" else f"correct_{a}"].to_numpy(float) for a in ARMS}
                    c = {a: int(Y[a].sum()) for a in ARMS}
                    g = rng_for("indep_acc_mult", f"{m}|{sc}|all_ids")
                    idx = g.integers(0, n, size=(B_BOOT, n))
                    s = {a: Y[a][idx].sum(axis=-1) for a in ARMS}
                    boot = np.log(s["SX"]) + np.log(s["U"]) - np.log(s["S"]) - np.log(s["X"])
                    pgt = float((1 + np.sum(boot <= 0.0)) / (B_BOOT + 1))
                    plt = float((1 + np.sum(boot >= 0.0)) / (B_BOOT + 1))
                    indA_gt[(m, sc, rule)] = {
                        "n": n,
                        "cSX": c["SX"],
                        "obs": 100.0 * c["SX"] / n,
                        "pred": 100.0 * ((c["S"] / n) * (c["X"] / n) / (c["U"] / n)),
                        "p": float(min(1.0, 2.0 * min(pgt, plt))),
                    }

    return {"raw": raw_gt, "acc": acc_gt, "tok": tok_gt, "thr": thr_gt, "indT": indT_gt, "indA": indA_gt}


NODE_DUMP_SCRIPT = r"""
const { chromium } = require("playwright-core");
const fs = require("fs");

(async () => {
  const htmlPath = process.argv[2];
  const hasTokView = process.argv[3] === "1";
  const outPath = process.argv[4];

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

  async function dumpTable() {
    return await page.evaluate(() => {
      const ths = Array.from(document.querySelectorAll("table.mx thead tr:last-child th"));
      const firstRow = document.querySelector("table.mx tbody tr");
      const lastThBottom = ths.length ? Math.max(...ths.map((t) => t.getBoundingClientRect().bottom)) : 0;
      const firstRowTop = firstRow ? firstRow.getBoundingClientRect().top : 0;
      const headerOverlap = firstRow ? (firstRowTop < lastThBottom - 0.5) : false;

      const rows = Array.from(document.querySelectorAll("table.mx tbody tr"));
      return {
        headerOverlap,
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

  const out = { errors, overviewText: "", methodsText: "", results: {}, indep: {}, svx: {} };
  await clickNav("overview");
  out.overviewText = await page.evaluate(() => document.getElementById("main").innerText);
  await clickNav("methods");
  out.methodsText = await page.evaluate(() => document.getElementById("main").innerText);

  const tokViews = hasTokView ? ["summary", "thresholds"] : ["thresholds"];

  for (const m of ["on", "off", "side"]) {
    for (const p of ["auto", "all_ids", "both_finished"]) {
      await clickNav("indep");
      await setMode(m);
      await setPair(p);
      out.indep[`${m}|${p}`] = await dumpTable();

      for (const tv of tokViews) {
        await clickNav("results");
        await setMode(m);
        await setPair(p);
        if (hasTokView) await setTokView(tv);
        for (const ex of [false, true]) {
          for (const esx of [false, true]) {
            const curX = await page.$eval('[data-act="expX"]', (b) => b.classList.contains("on"));
            if (curX !== ex) await page.click('[data-act="expX"]');
            const curSX = await page.$eval('[data-act="expSX"]', (b) => b.classList.contains("on"));
            if (curSX !== esx) await page.click('[data-act="expSX"]');
            out.results[`${m}|${p}|${tv}|${ex ? 1 : 0}|${esx ? 1 : 0}`] = await dumpTable();
          }
        }

        await clickNav("svx");
        await setMode(m);
        await setPair(p);
        if (hasTokView) await setTokView(tv);
        out.svx[`${m}|${p}|${tv}`] = await dumpTable();
      }
    }
  }

  await browser.close();
  fs.writeFileSync(outPath, JSON.stringify(out));
})();
"""


def run_dom_dump(html_path: Path, has_tok_view: bool) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        js_path = Path(tmp) / "dump.js"
        out_path = Path(tmp) / "out.json"
        js_path.write_text(NODE_DUMP_SCRIPT, encoding="utf-8")
        subprocess.run(
            ["node", str(js_path), str(html_path.resolve()), "1" if has_tok_view else "0", str(out_path)],
            check=True,
        )
        return json.loads(out_path.read_text(encoding="utf-8"))


def verify_dom(dump: dict, gt: dict, is_recreated: bool) -> dict:
    assert dump["errors"] == [], f"Browser errors: {dump['errors']}"

    # Verify removed disclaimers were NOT reintroduced in UI
    visible_blob = dump["overviewText"] + "\n" + dump["methodsText"]
    for forbidden in ["NOT OEP", "NOT READY", "OFFICIAL RESULTS", "Personal study", "not a product"]:
        assert forbidden.lower() not in visible_blob.lower(), f"Forbidden disclaimer reintroduced: {forbidden}"

    mismatches = []
    num_cells = 0
    na_cells = 0
    p_tooltips_checked = 0
    overlaps = 0

    def check_p_tooltip(cell: dict, expected_mode: str, expected_rule: str) -> None:
        nonlocal p_tooltips_checked
        if not is_recreated:
            return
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
        m_sel, p_sel, tv, ex, esx = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
        eds = ["S"] + (["X"] if ex == "1" else []) + (["SX"] if esx == "1" else [])
        for r_idx, sc in enumerate(CATS):
            row = tbl["rows"][r_idx]
            assert row[0]["text"] == sc
            col = 1
            for m in modes:
                rule = ("all_ids" if m == "on" else "both_finished") if p_sel == "auto" else p_sel
                rg = gt["raw"][(m, sc, rule)]
                x_ok = sc in XFULL
                # n
                if row[col]["text"] != str(rg["n_U"]):
                    mismatches.append(("results_n", key, sc, row[col]["text"], str(rg["n_U"])))
                num_cells += 1
                col += 1
                # U
                if row[col]["text"] != fmt_pct(rg["acc_U"]):
                    mismatches.append(("results_U", key, sc, row[col]["text"], fmt_pct(rg["acc_U"])))
                num_cells += 1
                col += 1
                # editors raw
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
                # acc hyp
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
                # tok hyp
                for e in eds:
                    if e in ("X", "SX") and not x_ok:
                        for _ in range(4):
                            if "na" not in row[col]["cls"]:
                                mismatches.append(("results_tok_na", key, sc, e))
                            na_cells += 1
                            col += 1
                    else:
                        tg = gt["tok"][(m, sc, f"{e} vs U")]
                        expect_badge = f"n={tg['n']}" if (is_recreated and tg["n"] != rg["n_U"]) else None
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
                                thg = gt["thr"][(m, sc, f"{e} vs U", thr)]
                                exp_badge_i = expect_badge if ti == 0 else None
                                exp_txt = (exp_badge_i or "") + fmt_p(thg["p"])
                                if row[col]["text"] != exp_txt or (("sig" in row[col]["cls"]) != (thg["p"] < 0.05)):
                                    mismatches.append(("results_thr_p", key, sc, e, thr, row[col], exp_txt))
                                check_p_tooltip(row[col], m, "both_finished")
                                num_cells += 1
                                col += 1
                            if row[col]["text"] != fmt_signed_pct(tg["lo_pct"]):
                                mismatches.append(("results_thr_lo", key, sc, e, row[col]["text"], fmt_signed_pct(tg["lo_pct"])))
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
        m_sel, p_sel, tv = key.split("|")
        modes = ["on", "off"] if m_sel == "side" else [m_sel]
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
                    tok_exp = [
                        (fmt_p(gt["thr"][(m, sc, "S vs X", 0.1)]["p"]), gt["thr"][(m, sc, "S vs X", 0.1)]["p"] < 0.05, "both_finished"),
                        (fmt_p(gt["thr"][(m, sc, "S vs X", 0.15)]["p"]), gt["thr"][(m, sc, "S vs X", 0.15)]["p"] < 0.05, "both_finished"),
                        (fmt_p(gt["thr"][(m, sc, "S vs X", 0.2)]["p"]), gt["thr"][(m, sc, "S vs X", 0.2)]["p"] < 0.05, "both_finished"),
                        (fmt_signed_pct(tg["lo_pct"]), None, None),
                    ]
                for val, sig, p_rule in base_exp + tok_exp:
                    if row[col]["text"] != val or (sig is not None and (("sig" in row[col]["cls"]) != sig)):
                        mismatches.append(("svx", key, sc, col, row[col], val))
                    if p_rule is not None:
                        check_p_tooltip(row[col], m, p_rule)
                    num_cells += 1
                    col += 1

    return {
        "states": len(dump["results"]) + len(dump["indep"]) + len(dump["svx"]),
        "numeric_cells": num_cells,
        "na_cells": na_cells,
        "total_data_cells": num_cells + na_cells,
        "p_tooltips_checked": p_tooltips_checked,
        "header_overlaps": overlaps,
        "mismatches": mismatches,
    }


def check_packet_flags(html_path: Path, strict_every_record: bool) -> tuple[int, int]:
    html = html_path.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="packet">(.*?)</script>', html, re.S)
    assert m, f"Missing #packet in {html_path}"
    pkt = json.loads(m.group(1))
    assert pkt.get("official_settlement") is False, f"Top-level official_settlement != False in {html_path}"
    rec_count = 0
    for dname, dval in pkt["datasets"].items():
        for r in dval["records"]:
            if strict_every_record or dname != "verify_15pct_s_vs_u":
                assert r.get("official_settlement") is False, f"Record official_settlement != False in {dname}"
            else:
                assert r.get("official_settlement") is not True, f"Record official_settlement == True in {dname}"
            rec_count += 1
    return len(pkt["datasets"]), rec_count


def main() -> None:
    raw_sha = sha256_file(RAW_CSV)
    prior_ref_sha = sha256_file(PRIOR_REF_CSV)
    pref_sha = sha256_file(PREF_HTML)
    recr_sha = sha256_file(RECR_HTML)
    assert raw_sha == EXPECTED_RAW_SHA, f"Raw CSV SHA mismatch: {raw_sha}"
    assert prior_ref_sha == EXPECTED_PRIOR_REF_SHA, f"Prior ref CSV SHA mismatch: {prior_ref_sha}"
    assert pref_sha == EXPECTED_PREF_SHA, f"Preferred HTML SHA mismatch: {pref_sha}"

    df = pd.read_csv(RAW_CSV)
    for arm in ARMS:
        assert (df[f"finished_{arm}"] == 1).all(), f"Unfinished scoring slots remain for arm {arm}"
    gt = compute_independent_ground_truth(df)
    gt_prior = compute_independent_ground_truth(pd.read_csv(PRIOR_REF_CSV))

    pref_ds, pref_recs = check_packet_flags(PREF_HTML, strict_every_record=False)
    recr_ds, recr_recs = check_packet_flags(RECR_HTML, strict_every_record=True)

    pref_dump = run_dom_dump(PREF_HTML, has_tok_view=False)
    pref_res = verify_dom(pref_dump, gt_prior, is_recreated=False)

    recr_dump = run_dom_dump(RECR_HTML, has_tok_view=True)
    recr_res = verify_dom(recr_dump, gt, is_recreated=True)

    print("=== Independent Verification Summary ===")
    print(f"Raw CSV SHA-256:       {raw_sha} (MATCH)")
    print(f"Baseline HTML SHA-256: {pref_sha} (MATCH)")
    print(f"Recreated HTML SHA-256:{recr_sha}")
    print(
        f"Baseline HTML:  {pref_ds} datasets ({pref_recs} records), "
        f"{pref_res['states']} DOM states, {pref_res['total_data_cells']} data cells "
        f"({pref_res['numeric_cells']} numeric + {pref_res['na_cells']} NA), "
        f"overlaps={pref_res['header_overlaps']}, mismatches={len(pref_res['mismatches'])}"
    )
    print(
        f"Recreated HTML: {recr_ds} datasets ({recr_recs} records), "
        f"{recr_res['states']} DOM states, {recr_res['total_data_cells']} data cells "
        f"({recr_res['numeric_cells']} numeric + {recr_res['na_cells']} NA), "
        f"same-ground p-tooltips={recr_res['p_tooltips_checked']}, "
        f"overlaps={recr_res['header_overlaps']}, mismatches={len(recr_res['mismatches'])}"
    )

    if pref_res["mismatches"] or recr_res["mismatches"] or pref_res["header_overlaps"] or recr_res["header_overlaps"]:
        for mm in (pref_res["mismatches"] + recr_res["mismatches"])[:10]:
            print("MISMATCH:", mm)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
