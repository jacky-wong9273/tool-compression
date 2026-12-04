/* Results dashboard. Every statistical value is read from
   ../data/dashboard_data.json (and file timestamps / packet_manifest.json).
   Do not put result literals in this file. */
(function () {
  "use strict";

  const DATA_URL = new URL("../data/dashboard_data.json", window.location.href);
  const MANIFEST_URL = new URL("../packet_manifest.json", window.location.href);
  // Chart windows from the accepted frames. Marks outside them clip; the text cell keeps the full value.
  const SCALE_15 = { min: -20, max: 45 };
  const SCALE_IND = { min: -40, max: 65 };
  // Filled square when raw p is below this display rule. The printed p still comes from the file.
  const MARK = 0.05;

  const state = {
    view: "overview",
    thinking: "on",
    setFilter: "all",
    pairFilter: "all",
    pairingMode: "default",
    pairing: null,
    sort: "catalog",
    measure: "total",
    scale: "tokens",
    scopeShow: "with-extra",
    sel: null,
    popOpen: false,
  };

  let packet = null;
  let manifest = null;
  let D = null;

  const main = document.getElementById("main");
  const pop = document.getElementById("pop");

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }
  function fnum(v) {
    if (v == null || v === "") return null;
    const n = Number(v);
    return Number.isFinite(n) ? n : null;
  }
  function flag(v) {
    return v === true || v === "True" || v === "true" || v === 1 || v === "1";
  }
  function fmtInt(v) {
    const n = fnum(v);
    if (n == null) return "—";
    return Math.round(n).toLocaleString("en-US");
  }
  function fmtSigned(v, d) {
    const n = fnum(v);
    if (n == null) return null;
    const body = Math.abs(n).toFixed(d);
    return (n < 0 ? "−" : "+") + body;
  }
  function fmtP(v) {
    const n = fnum(v);
    if (n == null) return null;
    if (n > 0 && n < 0.0001) return "<0.0001";
    return n.toFixed(4);
  }
  function fmtShare(frac) {
    const n = fnum(frac);
    if (n == null) return "—";
    const p = n * 100;
    return (Math.abs(p) < 1 ? p.toFixed(2) : p.toFixed(1)) + "%";
  }
  function fmtPctNum(v) {
    const n = fnum(v);
    if (n == null) return "—";
    const d = Math.abs(n - Math.round(n)) < 0.05 ? 0 : 1;
    return n.toFixed(d) + "%";
  }
  function fmtPerm(kind) {
    if (kind == null || kind === "") return "not computed";
    const s = String(kind);
    if (s.startsWith("exact")) return "exact sign-flip";
    const m = s.match(/(\d+)/);
    if (s.startsWith("monte_carlo") && m) return "sign-flip, " + Number(m[1]).toLocaleString("en-US");
    return s.replaceAll("_", " ");
  }
  function modeLabel(m) { return "thinking-" + m; }
  function ruleLabel(r) {
    if (r === "all_ids") return "All-ids";
    if (r === "both_finished") return "Both finished";
    return String(r || "").replaceAll("_", " ");
  }
  function scopeKind(scope) {
    const s = String(scope || "");
    if (s.startsWith("POOLED_")) return "pooled";
    if (s.startsWith("GROUP_")) return "group";
    if (s.startsWith("SENSITIVITY_")) return "sensitivity";
    return "set";
  }
  function scopeLabel(scope) {
    const k = scopeKind(scope);
    if (k === "pooled" && scope === D.primaryPooled) return "Pooled total";
    if (k === "pooled") return String(scope).slice(7).replaceAll("_", " ").toLowerCase();
    if (k === "group") return String(scope).slice(6).replaceAll("_", " ");
    if (k === "sensitivity") {
      const [head, detail] = String(scope).slice(12).split("__");
      const cut = head.match(/^(.*)_excluding_largest/);
      const caseBit = detail ? detail.slice(detail.lastIndexOf("_") + 1) : "";
      const base = cut ? `${cut[1]} excl.` : head.replaceAll("_", " ");
      return caseBit ? `${base} · ${caseBit}` : base;
    }
    return String(scope);
  }
  function scopeTitle(scope) {
    if (scopeKind(scope) !== "sensitivity") return String(scope);
    return String(scope).slice(12).replaceAll("__", " · ");
  }
  function groupKey(scope) {
    if (scopeKind(scope) !== "set" && scopeKind(scope) !== "sensitivity") return null;
    const groups = D.groupKeys;
    let best = null;
    for (const g of groups) {
      if (g === "single_turn") continue;
      if (String(scope).includes(g) && (!best || g.length > best.length)) best = g;
    }
    if (best) return best;
    return groups.includes("single_turn") ? "single_turn" : (groups[0] || "sets");
  }
  function groupLabel(key) {
    return String(key || "").replaceAll("_", "-");
  }

  function keyAcc(mode, scope, rule, pair) {
    return [mode, scope, rule, pair].join("|");
  }
  function keyTok(mode, scope, pair) {
    return [mode, scope, pair].join("|");
  }

  function build(raw) {
    const ds = raw.datasets;
    const acc = ds.accuracy_pairwise_tests.records;
    const tok = ds.token_pairwise_tests.records;
    const s15 = ds.s_vs_u_15pct_tests.records;
    const prompt = ds.s_vs_u_prompt_token_tests.records;
    const indT = ds.independence_tokens.records;
    const indA = ds.independence_accuracy.records;
    const xsum = ds.xfire_summary_by_set.records;
    const xacc = ds.xfire_strata_accuracy_tests.records;
    const xtok = ds.xfire_strata_token_tests.records;
    const per = ds.per_case.records;

    const modes = [];
    const addMode = (m) => { if (m && !modes.includes(m)) modes.push(m); };
    acc.forEach((r) => addMode(r.thinking_mode));
    tok.forEach((r) => addMode(r.thinking_mode));
    per.forEach((r) => addMode(r.thinking_mode));

    const rules = [];
    const addRule = (r) => { if (r && !rules.includes(r)) rules.push(r); };
    acc.forEach((r) => addRule(r.pairing_rule));
    indA.forEach((r) => addRule(r.pairing_rule));
    xacc.forEach((r) => addRule(r.pairing_rule));

    const pairs = [];
    const pairByName = new Map();
    acc.forEach((r) => {
      if (!pairByName.has(r.pair)) {
        pairByName.set(r.pair, { pair: r.pair, arm_A: r.arm_A, arm_B: r.arm_B });
        pairs.push(pairByName.get(r.pair));
      }
    });
    tok.forEach((r) => {
      if (!pairByName.has(r.pair)) {
        pairByName.set(r.pair, { pair: r.pair, arm_A: r.arm_A, arm_B: r.arm_B });
        pairs.push(pairByName.get(r.pair));
      }
    });

    const arms = [];
    const addArm = (a) => { if (a && !arms.includes(a)) arms.push(a); };
    pairs.forEach((p) => { addArm(p.arm_B); addArm(p.arm_A); });

    const scopes = [];
    const addScope = (s) => { if (s && !scopes.includes(s)) scopes.push(s); };
    [acc, tok, s15, prompt, indT, indA, xsum].forEach((rows) => rows.forEach((r) => addScope(r.scope)));
    const cats = [];
    per.forEach((r) => { if (!cats.includes(r.category)) cats.push(r.category); });
    cats.forEach((c) => {
      if (scopes.includes(c)) return;
      const idx = scopes.findIndex((s) => scopeKind(s) !== "set");
      scopes.splice(idx < 0 ? scopes.length : idx, 0, c);
    });

    const accMap = new Map();
    acc.forEach((r) => accMap.set(keyAcc(r.thinking_mode, r.scope, r.pairing_rule, r.pair), r));
    const tokMap = new Map();
    tok.forEach((r) => tokMap.set(keyTok(r.thinking_mode, r.scope, r.pair), r));
    const s15Map = new Map();
    s15.forEach((r) => s15Map.set(r.thinking_mode + "|" + r.scope, r));
    const promptMap = new Map();
    prompt.forEach((r) => promptMap.set(r.thinking_mode + "|" + r.scope, r));
    const indTMap = new Map();
    indT.forEach((r) => indTMap.set(r.thinking_mode + "|" + r.scope, r));
    const indAMap = new Map();
    indA.forEach((r) => indAMap.set(r.thinking_mode + "|" + r.scope + "|" + r.pairing_rule, r));
    const xsumMap = new Map();
    xsum.forEach((r) => xsumMap.set(r.thinking_mode + "|" + r.scope, r));
    const xaccMap = new Map();
    xacc.forEach((r) => xaccMap.set([r.thinking_mode, r.stratum, r.pairing_rule, r.pair].join("|"), r));
    const xtokMap = new Map();
    xtok.forEach((r) => {
      if (r.pair === "INDEPENDENCE_TOKENS") return;
      xtokMap.set([r.thinking_mode, r.stratum, r.pair].join("|"), r);
    });

    const strata = [];
    xacc.forEach((r) => { if (!strata.includes(r.stratum)) strata.push(r.stratum); });

    const agg = {};
    modes.forEach((m) => { agg[m] = {}; });
    per.forEach((r) => {
      const m = r.thinking_mode;
      if (!agg[m]) agg[m] = {};
      let a = agg[m][r.category];
      if (!a) a = agg[m][r.category] = { n: 0, fin: {}, cor: {} };
      a.n += 1;
      arms.forEach((arm) => {
        const fin = r["finished_" + arm];
        const cor = r["correct_allids_" + arm];
        a.fin[arm] = (a.fin[arm] || 0) + (flag(fin) ? 1 : 0);
        a.cor[arm] = (a.cor[arm] || 0) + (flag(cor) ? 1 : 0);
      });
    });

    const groupKeys = scopes.filter((s) => scopeKind(s) === "group").map((s) => s.slice(6));
    const primaryPooled = scopes.find((s) => scopeKind(s) === "pooled") || null;
    const low = new Set();
    acc.forEach((r) => { if (flag(r.low_power_flag)) low.add(r.thinking_mode + "|" + r.scope); });
    tok.forEach((r) => { if (flag(r.low_power_flag)) low.add(r.thinking_mode + "|" + r.scope); });

    const values = new Set();
    if ("official_settlement" in raw) values.add(String(raw.official_settlement));
    Object.values(ds).forEach((d) => d.records.forEach((r) => {
      if ("official_settlement" in r) values.add(String(r.official_settlement));
    }));

    D = {
      raw, acc, tok, s15, prompt, indT, indA, xsum, xacc, xtok, per,
      modes, rules, pairs, arms, scopes, strata, agg, groupKeys, primaryPooled, low,
      accMap, tokMap, s15Map, promptMap, indTMap, indAMap, xsumMap, xaccMap, xtokMap,
      settlementValues: [...values],
      sign: raw.sign_convention || "",
    };
    if (!D.modes.includes(state.thinking)) state.thinking = D.modes[0] || "on";
  }

  function scoringSets() {
    return D.scopes.filter((s) => scopeKind(s) === "set");
  }
  function isLow(mode, scope) {
    return D.low.has(mode + "|" + scope);
  }
  function questionN(mode, scope) {
    const x = D.xsumMap.get(mode + "|" + scope);
    const n = x ? fnum(x.n_scoring) : null;
    if (n != null) return n;
    const rule = D.rules.includes("all_ids") ? "all_ids" : D.rules[0];
    const pair = (D.pairs[0] || {}).pair;
    const a = pair ? D.accMap.get(keyAcc(mode, scope, rule, pair)) : null;
    if (a && fnum(a.n) != null && rule === "all_ids") return fnum(a.n);
    const ag = D.agg[mode] && D.agg[mode][scope];
    return ag ? ag.n : null;
  }
  function countsFor(mode, scope) {
    const rule = D.rules.includes("all_ids") ? "all_ids" : null;
    const out = {};
    if (rule) {
      D.pairs.forEach((p) => {
        if (p.arm_B !== D.arms[0] && !String(p.pair).endsWith(" vs " + D.arms[0])) return;
        const row = D.accMap.get(keyAcc(mode, scope, rule, p.pair));
        if (!row) return;
        if (out[p.arm_B] == null) out[p.arm_B] = { correct: fnum(row.correct_B), n: fnum(row.n) };
        if (out[p.arm_A] == null) out[p.arm_A] = { correct: fnum(row.correct_A), n: fnum(row.n) };
      });
    }
    const ag = D.agg[mode] && D.agg[mode][scope];
    D.arms.forEach((arm) => {
      if (out[arm] && out[arm].correct != null) return;
      if (ag) out[arm] = { correct: ag.cor[arm], n: ag.n };
    });
    return out;
  }
  function defaultPairing(mode) {
    if (mode === "off" && D.rules.includes("both_finished")) return "both_finished";
    if (D.rules.includes("all_ids")) return "all_ids";
    return D.rules[0] || null;
  }
  function pairingFor(mode) {
    if (state.pairingMode === "explicit" && D.rules.includes(state.pairing)) return state.pairing;
    return defaultPairing(mode);
  }
  function viewModes() {
    if (state.thinking === "both") return D.modes.slice();
    return [state.thinking];
  }
  function vsUPairs() {
    const base = D.arms[0];
    return D.pairs.filter((p) => p.arm_B === base);
  }
  function activePairs() {
    if (state.view === "overview") {
      const all = vsUPairs();
      if (state.pairFilter === "all") return all;
      return all.filter((p) => p.pair === state.pairFilter);
    }
    if (state.view === "xfire") {
      const found = D.pairs.filter((p) => D.xacc.some((r) => r.pair === p.pair));
      const list = found.length ? found : D.pairs;
      if (state.pairFilter === "all") {
        const sx = list.find((p) => p.arm_A === "S" && p.arm_B === "X") || list[0];
        return sx ? [sx] : [];
      }
      return list.filter((p) => p.pair === state.pairFilter);
    }
    if (state.pairFilter === "all") return D.pairs.slice();
    return D.pairs.filter((p) => p.pair === state.pairFilter);
  }
  function sortKeyPair() {
    const ps = activePairs();
    return ps[0] || D.pairs[0] || null;
  }

  function visibleSetList() {
    let sets = scoringSets();
    if (state.setFilter.startsWith("group:")) {
      const g = state.setFilter.slice(6);
      sets = sets.filter((s) => groupKey(s) === g);
    } else if (state.setFilter.startsWith("set:")) {
      sets = sets.filter((s) => s === state.setFilter.slice(4));
    }
    const extras = state.scopeShow === "with-extra" || state.setFilter === "extra"
      ? D.scopes.filter((s) => scopeKind(s) === "group" || scopeKind(s) === "sensitivity" || (scopeKind(s) === "pooled" && s !== D.primaryPooled))
      : [];
    return { sets, extras };
  }

  function orderedBlocks(mode, pairName, valueOf) {
    const { sets, extras } = visibleSetList();
    const decorated = sets.map((s) => ({ scope: s, group: groupKey(s), value: valueOf(mode, s, pairName) }));
    let body;
    if (state.sort === "catalog") {
      body = [];
      const seenG = [];
      decorated.forEach((row) => { if (!seenG.includes(row.group)) seenG.push(row.group); });
      seenG.forEach((g) => {
        body.push({ type: "group", group: g });
        decorated.filter((r) => r.group === g).forEach((r) => body.push({ type: "set", ...r }));
      });
    } else {
      const rows = decorated.slice();
      rows.sort((a, b) => {
        const av = a.value, bv = b.value;
        if (av == null && bv == null) return 0;
        if (av == null) return 1;
        if (bv == null) return -1;
        if (state.sort === "p" || state.sort === "n") return state.sort === "p" ? av - bv : bv - av;
        return bv - av;
      });
      body = rows.map((r) => ({ type: "set", ...r }));
    }
    return { body, extras };
  }

  function marker(p) {
    const n = fnum(p);
    if (n == null) return "";
    return `<i class="mk${n < MARK ? " fill" : ""}"></i>`;
  }
  function pHtml(p) {
    const t = fmtP(p);
    if (t == null) return `<span class="pending">not computed</span>`;
    return `${marker(p)}<span class="num">${esc(t)}</span>`;
  }
  function accCell(row) {
    if (!row) return `<span class="pending">not computed</span>`;
    const d = fmtSigned(row.delta_pp_A_minus_B, 2);
    const p = fmtP(row.p_two_sided);
    if (d == null && p == null) return `<span class="pending">not computed</span>`;
    return `<div class="res"><span class="b">${d == null ? "—" : esc(d)}</span><span class="p">${p == null ? `<span class="pending">not computed</span>` : `${marker(row.p_two_sided)}p ${esc(p)}`}</span></div>`;
  }
  function tokCell(row, withP, questionN) {
    if (!row) return `<span class="pending">not computed</span>`;
    const b = fmtSigned(row.boot_lower_95_one_sided_pct, 2);
    const pt = fmtSigned(row.savings_point_pct, 2);
    if (b == null && pt == null) return `<span class="pending">not computed</span>`;
    const n = fnum(row.n);
    const q = fnum(questionN);
    const showN = n != null && (q == null || n !== q);
    const p = fmtP(row.p_perm_one_sided_saving_gt_0);
    const pBit = withP ? (p == null ? "" : `${marker(row.p_perm_one_sided_saving_gt_0)}p ${esc(p)}`) : "";
    const nBit = showN ? `<span class="p num">n ${esc(fmtInt(n))}</span>` : "";
    return `<div class="res"><span class="b num">${b == null ? "—" : esc(b + "%")}</span><span class="p num">pt ${pt == null ? "—" : esc(pt + "%")}${pBit ? " " + pBit : ""}</span>${nBit}</div>`;
  }
  function smallBadge() {
    return `<span class="badge small">small n</span>`;
  }
  function skipBadges(mode, scope) {
    const ag = D.agg[mode] && D.agg[mode][scope];
    if (!ag) return "";
    const bits = [];
    D.arms.forEach((arm) => {
      const f = ag.fin[arm];
      if (f == null || f >= ag.n) return;
      bits.push(`${arm} ${fmtInt(f)}/${fmtInt(ag.n)}`);
    });
    if (!bits.length) return "";
    return `<span class="badge miss">${esc(bits.join(" · "))}</span>`;
  }
  function rowClass(mode, scope) {
    return isLow(mode, scope) ? "small" : "";
  }

  function skipSummary(mode) {
    const ag = D.agg[mode] || {};
    let slots = 0, finished = 0;
    const notes = [];
    scoringSets().forEach((scope) => {
      const a = ag[scope];
      if (!a) return;
      D.arms.forEach((arm) => {
        const f = a.fin[arm] || 0;
        slots += a.n;
        finished += f;
        if (f < a.n) notes.push({ scope, arm, f, n: a.n, miss: a.n - f });
      });
    });
    return { slots, finished, notes };
  }
  function subtitleFor(mode) {
    const s = skipSummary(mode);
    const label = modeLabel(mode);
    if (!s.slots) {
      return `${label}. Accuracy: two-sided paired McNemar exact. Token saving: one-sided; the conservative p = 0.05 bound is the result.`;
    }
    if (!s.notes.length) {
      return `<b>${esc(label)} is complete:</b> ${esc(fmtInt(s.finished))} of ${esc(fmtInt(s.slots))} scoring slots finished, 0 skipped. Accuracy: two-sided paired McNemar exact. Token saving: one-sided; the conservative p = 0.05 bound is the result.`;
    }
    const bits = s.notes.map((n) => `${esc(n.arm)} finished ${esc(fmtInt(n.f))} of ${esc(fmtInt(n.n))} on <span class="mono">${esc(n.scope)}</span>`);
    const rule = ruleLabel(pairingFor(mode));
    return `<b class="warn">${esc(label)} has skipped slots:</b> ${bits.join("; ")}. Accuracy Δ and p use <b>${esc(rule)}</b>.`;
  }

  function testsMissing(mode) {
    const sets = scoringSets();
    const pair = (sortKeyPair() || {}).pair;
    const rule = pairingFor(mode);
    let accMiss = 0, tokMiss = 0;
    sets.forEach((s) => {
      if (pair && !D.accMap.get(keyAcc(mode, s, rule, pair))) accMiss += 1;
      if (pair && !D.tokMap.get(keyTok(mode, s, pair))) tokMiss += 1;
    });
    return { accMiss, tokMiss, allAcc: sets.length > 0 && accMiss === sets.length, allTok: sets.length > 0 && tokMiss === sets.length };
  }

  function weightHtml(mode) {
    const sets = scoringSets();
    const totalQ = sets.reduce((s, scope) => s + (questionN(mode, scope) || 0), 0);
    const lows = sets.filter((s) => isLow(mode, s));
    let largest = null;
    sets.forEach((s) => {
      const n = questionN(mode, s) || 0;
      if (!largest || n > largest.n) largest = { scope: s, n };
    });
    const qBits = [];
    const mentioned = new Set();
    if (largest && totalQ) {
      mentioned.add(largest.scope);
      qBits.push(`${esc(largest.scope)} <b class="num">${esc(fmtShare(largest.n / totalQ))}</b>`);
    }
    lows.forEach((s) => {
      if (mentioned.has(s) || !totalQ) return;
      const n = questionN(mode, s) || 0;
      qBits.push(`${esc(s)} <b class="num">${esc(fmtShare(n / totalQ))}</b>`);
    });
    const pair = (vsUPairs()[0] || {}).pair;
    const byG = {};
    let tokSum = 0;
    sets.forEach((s) => {
      const row = pair ? D.tokMap.get(keyTok(mode, s, pair)) : null;
      const u = row ? fnum(row.sum_B) : null;
      if (u == null) return;
      const g = groupKey(s);
      byG[g] = (byG[g] || 0) + u;
      tokSum += u;
    });
    const gBits = Object.keys(byG).map((g) => `${esc(groupLabel(g))} sets <b class="num">${esc(fmtShare(byG[g] / tokSum))}</b>`);
    return `<div class="pw">
      <div class="pwt">What the pooled total weights</div>
      <div class="pwr"><span class="k">By questions</span><span>${qBits.join(" · ") || "—"}</span></div>
      <div class="pwr"><span class="k">By U total tokens</span><span>${gBits.join(" · ") || "—"}</span></div>
      <div class="pwn">Accuracy pools questions; token saving is a ratio of summed tokens. Shares are computed from the loaded rows.</div>
    </div>`;
  }

  function legendHtml(mode) {
    const lows = scoringSets().filter((s) => isLow(mode, s)).map((s) => `${s} ${fmtInt(questionN(mode, s))}`);
    const small = lows.length ? lows.join(", ") : "none in this load";
    return `<div class="legend">
      <span class="i"><i class="mk fill"></i>raw p &lt; 0.05</span>
      <span class="i"><i class="mk"></i>raw p ≥ 0.05</span>
      <span class="i"><span class="sw small"></span>small n: ${esc(small)}</span>
      <span class="i"><span class="sw pooled"></span>pooled total = all scoring questions, not an average of set rows</span>
      <span class="i">Token: + fewer than the baseline, − more · bold = bound (result), grey pt = point estimate</span>
    </div>`;
  }

  function filtersHtml() {
    if (state.view === "methods") return "";
    const modes = D.modes;
    const think = ["on", "off", "both"].filter((m) => m === "both" ? modes.length > 1 : modes.includes(m));
    const thinkBtns = think.map((m) => {
      const on = state.thinking === m;
      const label = m === "both" ? "Side by side" : (m === "on" ? "On" : m === "off" ? "Off" : modeLabel(m));
      return `<button type="button" class="${on ? "on" : ""}" data-act="thinking" data-value="${esc(m)}" role="radio" aria-checked="${on}">${esc(label)}</button>`;
    }).join("");
    const setOpts = [`<option value="all"${state.setFilter === "all" ? " selected" : ""}>All ${scoringSets().length} scoring sets + pooled total</option>`];
    setOpts.push(`<option value="extra"${state.setFilter === "extra" ? " selected" : ""}>Scoring sets, groups, sensitivities</option>`);
    D.groupKeys.forEach((g) => {
      const v = "group:" + g;
      setOpts.push(`<option value="${esc(v)}"${state.setFilter === v ? " selected" : ""}>${esc(groupLabel(g))} group</option>`);
    });
    scoringSets().forEach((s) => {
      const v = "set:" + s;
      setOpts.push(`<option value="${esc(v)}"${state.setFilter === v ? " selected" : ""}>${esc(s)}</option>`);
    });
    const pairChoices = state.view === "overview" || state.view === "xfire" ? (state.view === "overview" ? vsUPairs() : D.pairs.filter((p) => D.xacc.some((r) => r.pair === p.pair))) : D.pairs;
    const pairOpts = [];
    if (state.view !== "xfire") {
      const allLabel = state.view === "overview"
        ? `Arm vs ${esc(D.arms[0] || "U")} (${vsUPairs().map((p) => p.arm_A).join(", ")})`
        : "All six pairs".replace("six", String(D.pairs.length));
      pairOpts.push(`<option value="all"${state.pairFilter === "all" ? " selected" : ""}>${allLabel}</option>`);
    }
    pairChoices.forEach((p) => {
      pairOpts.push(`<option value="${esc(p.pair)}"${state.pairFilter === p.pair ? " selected" : ""}>${esc(p.pair)}</option>`);
    });
    const rules = D.rules.map((r) => {
      const on = state.pairingMode === "explicit" && state.pairing === r;
      const auto = state.pairingMode !== "explicit" && viewModes().every((m) => defaultPairing(m) === r);
      return `<button type="button" class="${on || (auto && state.thinking !== "both") ? "on" : ""}" data-act="pairing" data-value="${esc(r)}" role="radio" aria-checked="${on}">${esc(ruleLabel(r))}</button>`;
    }).join("");
    const pairingNote = state.thinking === "both" && state.pairingMode !== "explicit"
      ? `<span class="k">${D.modes.map((m) => esc(m) + ": " + esc(ruleLabel(defaultPairing(m)))).join(" · ")}</span>`
      : "";
    const sorts = [["catalog", "Catalog order"], ["delta", "By Δ"], ["p", "By p"], ["n", "By n"]];
    const sortOpts = sorts.map(([v, lab]) => `<option value="${v}"${state.sort === v ? " selected" : ""}>${lab}</option>`).join("");
    const showSet = state.view !== "detail";
    const showPair = ["overview", "accuracy", "tokens", "xfire"].includes(state.view);
    const showSort = state.view !== "detail";
    let extra = "";
    if (state.view === "s15") {
      extra = `<div class="fl"><span class="k">Token measure</span><div class="seg" role="radiogroup" aria-label="Token measure">${["total", "prompt"].map((m) => `<button type="button" class="${state.measure === m ? "on" : ""}" data-act="measure" data-value="${m}" role="radio" aria-checked="${state.measure === m}">${m === "total" ? "Total" : "Input (prompt)"}</button>`).join("")}</div></div>`;
    }
    if (state.view === "indep") {
      extra = `<div class="fl"><span class="k">Scale</span><div class="seg" role="radiogroup" aria-label="Scale">${["tokens", "accuracy"].map((m) => `<button type="button" class="${state.scale === m ? "on" : ""}" data-act="scale" data-value="${m}" role="radio" aria-checked="${state.scale === m}">${m === "tokens" ? "Tokens (multiplicative)" : "Accuracy (additive)"}</button>`).join("")}</div></div>`;
    }
    return `<div class="filters">
      <div class="fl"><span class="k">Thinking</span><div class="seg" role="radiogroup" aria-label="Thinking">${thinkBtns}</div></div>
      ${showSet ? `<div class="fl"><span class="k">Sets</span><select class="sel" data-act="set" aria-label="Sets">${setOpts.join("")}</select></div>` : `<div class="fl"><span class="k">Set</span><select class="sel" data-act="detail-set" aria-label="Set">${scoringSets().map((s) => `<option value="${esc(s)}"${state.sel && state.sel.scope === s ? " selected" : ""}>${esc(s)} · n = ${esc(fmtInt(questionN(state.thinking === "both" ? D.modes[0] : state.thinking, s)))}</option>`).join("")}</select></div>`}
      ${showPair ? `<div class="fl"><span class="k">Comparisons</span><select class="sel" data-act="pair" aria-label="Comparisons">${pairOpts.join("")}</select></div>` : ""}
      <div class="fl"><span class="k">Accuracy pairing</span><div class="seg" role="radiogroup" aria-label="Accuracy pairing">${rules}</div>${pairingNote}</div>
      ${showSort ? `<div class="fl"><span class="k">Sort</span><select class="sel" data-act="sort" aria-label="Sort">${sortOpts}</select></div>` : ""}
      ${extra}
    </div>`;
  }

  function headHtml(title, sub) {
    return `<div class="head"><div class="tt"><h1>${title}</h1><div class="sub">${sub}</div></div></div>`;
  }

  function designedStrip(mode) {
    const miss = testsMissing(mode);
    if (!miss.allAcc && !miss.allTok) return "";
    return `<div class="statebar"><span class="badge design">designed state</span><div class="stxt">Designed fallback for a load where tests are missing. Counts below are from this load. “not computed” never means 0 or “not significant”. When test rows are present, the other views show them.</div>
      <div class="schips"><span class="chip ok">Counts loaded</span><span class="chip ${miss.allAcc ? "wait" : "ok"}">Accuracy tests ${miss.allAcc ? "not computed" : "loaded"}</span><span class="chip ${miss.allTok ? "wait" : "ok"}">Token tests ${miss.allTok ? "not computed" : "loaded"}</span></div></div>`;
  }

  function renderOverview() {
    const modes = viewModes();
    const pairs = activePairs();
    const one = modes.length === 1;
    const mode = modes[0];
    const rule = pairingFor(mode);
    const title = one
      ? `Overview · ${esc(modeLabel(mode))}`
      : `Overview · side by side`;
    const sub = one ? subtitleFor(mode) : D.modes.map((m) => subtitleFor(m)).join("<br>");
    const miss = one ? testsMissing(mode) : { allAcc: false, allTok: false };
    const showP = false;
    const pairForSort = (sortKeyPair() || {}).pair;
    const sortMode = modes[0];
    const blocks = orderedBlocks(sortMode, pairForSort, (m, scope, pair) => {
      if (state.sort === "n") return questionN(m, scope);
      if (state.sort === "p") {
        const row = D.accMap.get(keyAcc(m, scope, pairingFor(m), pair));
        return row ? fnum(row.p_two_sided) : null;
      }
      const row = D.accMap.get(keyAcc(m, scope, pairingFor(m), pair));
      return row ? fnum(row.delta_pp_A_minus_B) : null;
    });
    const countHeads = one ? D.arms.map((a, i) => `<th class="${i === 0 ? "sep" : ""}">${esc(a)}</th>`).join("") : "";
    const accHeads = [];
    const tokHeads = [];
    if (one) {
      pairs.forEach((p, i) => {
        accHeads.push(`<th class="${i === 0 ? "sep" : ""}">${esc(p.arm_A)}</th>`);
        tokHeads.push(`<th class="${i === 0 ? "sep lead" : ""}">${esc(p.arm_A)}</th>`);
      });
    } else {
      pairs.forEach((p) => {
        modes.forEach((m, i) => {
          accHeads.push(`<th class="${i === 0 ? "sep" : ""}">${esc(p.arm_A)}<div class="sidehead">${esc(modeLabel(m))}</div></th>`);
          tokHeads.push(`<th class="${i === 0 ? "sep lead" : "lead"}">${esc(p.arm_A)}<div class="sidehead">${esc(modeLabel(m))}</div></th>`);
        });
      });
    }
    const accSpan = one ? pairs.length : pairs.length * modes.length;
    const tokSpan = accSpan;
    const countSpan = one ? D.arms.length : 0;
    const cols = 2 + countSpan + accSpan + tokSpan;
    function setRow(scope, modeForClass) {
      const cls = rowClass(modeForClass, scope);
      const n = questionN(modeForClass, scope);
      const low = isLow(modeForClass, scope);
      let nCell = `<span class="num">${esc(fmtInt(n))}</span>`;
      if (!one) {
        const ns = modes.map((m) => `${m} ${fmtInt(questionN(m, scope))}`);
        nCell = `<span class="num">${esc(ns.join(" · "))}</span>`;
      }
      nCell += low ? smallBadge() : "";
      nCell += one ? skipBadges(modeForClass, scope) : modes.map((m) => skipBadges(m, scope)).join("");
      const counts = one ? countsFor(modeForClass, scope) : null;
      const countTds = one ? D.arms.map((arm, i) => {
        const c = counts[arm];
        const text = c && c.correct != null ? `${fmtInt(c.correct).replaceAll(",", "")}/${fmtInt(c.n).replaceAll(",", "")}` : "—";
        return `<td class="num${i === 0 ? " sep" : ""}">${esc(text)}</td>`;
      }).join("") : "";
      const accTds = [];
      const tokTds = [];
      const useModes = one ? [modeForClass] : modes;
      let tall = false;
      pairs.forEach((p) => {
        useModes.forEach((m, mi) => {
          const ruleM = pairingFor(m);
          const a = D.accMap.get(keyAcc(m, scope, ruleM, p.pair));
          const t = D.tokMap.get(keyTok(m, scope, p.pair));
          const qn = questionN(m, scope);
          if (t && fnum(t.n) != null && fnum(t.n) !== fnum(qn)) tall = true;
          accTds.push(`<td class="num${mi === 0 ? " sep" : ""}">${accCell(a)}</td>`);
          tokTds.push(`<td class="${mi === 0 ? "sep lead" : ""}">${tokCell(t, showP, qn)}</td>`);
        });
      });
      const label = state.sort === "catalog"
        ? `<button type="button" class="rowbtn" data-act="open-set" data-scope="${esc(scope)}"><span class="nm">${esc(scope)}</span></button>`
        : `<button type="button" class="rowbtn" data-act="open-set" data-scope="${esc(scope)}"><span class="nm">${esc(scope)}</span></button> <span class="muted">${esc(groupLabel(groupKey(scope)))}</span>`;
      return `<tr class="${cls}${tall ? " tall" : ""}"><td class="l set">${label}</td><td class="num ncell">${nCell}</td>${countTds}${accTds.join("")}${tokTds.join("")}</tr>`;
    }
    const body = [];
    blocks.body.forEach((row) => {
      if (row.type === "group") body.push(`<tr class="g"><td class="l" colspan="${cols}">${esc(groupLabel(row.group))}</td></tr>`);
      else body.push(setRow(row.scope, sortMode));
    });
    if (state.setFilter === "extra") {
      blocks.extras.forEach((s) => body.push(setRow(s, sortMode)));
    }
    if (D.primaryPooled && (state.setFilter === "all" || state.setFilter === "extra")) {
      body.push(`<tr class="gap"><td colspan="${cols}"></td></tr>`);
      const scope = D.primaryPooled;
      const n = questionN(sortMode, scope);
      const countTds = one ? D.arms.map((arm, i) => {
        const c = countsFor(sortMode, scope)[arm];
        const text = c && c.correct != null ? `${Math.round(c.correct)}/${Math.round(c.n)}` : "—";
        return `<td class="num${i === 0 ? " sep" : ""}">${esc(text)}</td>`;
      }).join("") : "";
      const accTds = [], tokTds = [];
      const useModes = one ? [sortMode] : modes;
      let tall = false;
      pairs.forEach((p) => {
        useModes.forEach((m, mi) => {
          const a = D.accMap.get(keyAcc(m, scope, pairingFor(m), p.pair));
          const t = D.tokMap.get(keyTok(m, scope, p.pair));
          const qn = questionN(m, scope);
          if (t && fnum(t.n) != null && fnum(t.n) !== fnum(qn)) tall = true;
          accTds.push(`<td class="num${mi === 0 ? " sep" : ""}">${accCell(a)}</td>`);
          tokTds.push(`<td class="${mi === 0 ? "sep lead" : ""}">${tokCell(t, showP, qn)}</td>`);
        });
      });
      body.push(`<tr class="pooled${tall ? " tall" : ""}"><td class="l set">Pooled total<span class="badge pool">${scoringSets().length} sets</span></td><td class="num ncell">${esc(fmtInt(n))}</td>${countTds}${accTds.join("")}${tokTds.join("")}</tr>`);
    }
    const ruleNote = one ? ruleLabel(rule) : "each mode’s default, unless the pairing control is set";
    const meta = miss.allAcc
      ? `Accuracy tests not computed · counts are all-ids where the case table has them`
      : `Accuracy pairing: ${esc(ruleNote)} · counts are all-ids · Token: total tokens, ids finished on both arms`;
    const srcNote = one && (miss.allAcc || miss.allTok)
      ? `<span class="src" style="margin-left:12px">Designed state · snapshot counts, tests blanked · current flies are complete when test rows exist</span>`
      : "";
    return `${headHtml(title, sub)}
      ${filtersHtml()}
      <div class="content" style="flex-direction:column">
        ${one ? designedStrip(mode) : ""}
        <div class="panel" style="flex:1 1 auto">
          <div class="ph"><h2>Sets × arms</h2><span class="meta">${meta}${srcNote}</span></div>
          <div class="pb"><table class="ov${one ? "" : " wide"}">
            <colgroup><col class="c-set"><col class="c-n">${one ? D.arms.map(() => `<col class="c-count">`).join("") : ""}${"<col class=\"c-acc\">".repeat(accSpan)}${"<col class=\"c-tok\">".repeat(tokSpan)}</colgroup>
            <thead>
              <tr class="grp"><th class="l" rowspan="2">Set</th><th rowspan="2">n questions</th>
                ${one ? `<th colspan="${countSpan}" class="sep">Accuracy, correct / n (all-ids counts)</th>` : ""}
                <th colspan="${accSpan}" class="sep">Accuracy Δ vs ${esc(D.arms[0] || "baseline")} (pp) · two-sided p</th>
                <th colspan="${tokSpan}" class="sep lead">Token saving vs ${esc(D.arms[0] || "baseline")} · result = bound at p = 0.05</th></tr>
              <tr>${countHeads}${accHeads.join("")}${tokHeads.join("")}</tr>
            </thead>
            <tbody>${body.join("")}</tbody>
          </table></div>
          <div class="pf ovfoot">${legendHtml(sortMode)}${weightHtml(sortMode)}</div>
        </div>
      </div>`;
  }

  function detailCallout(mode, scope) {
    const n = questionN(mode, scope);
    const poolN = D.primaryPooled ? questionN(mode, D.primaryPooled) : null;
    const share = n != null && poolN ? fmtShare(n / poolN) : "—";
    const lows = scoringSets().filter((s) => isLow(mode, s)).map((s) => `${s} n = ${fmtInt(questionN(mode, s))}`);
    const low = isLow(mode, scope);
    if (low) {
      const step = n ? fmtSigned(100 / n, 0).replace("+", "") : "—";
      const tok = D.tok.find((r) => r.thinking_mode === mode && r.scope === scope);
      const kind = tok ? String(tok.perm_kind || "") : "";
      const exactNote = kind.startsWith("exact") && n != null && n <= 16
        ? ` The exact sign-flip has ${fmtInt(Math.pow(2, n))} assignments, so the smallest attainable one-sided p is ${fmtP(1 / Math.pow(2, n))}.`
        : "";
      return `<div class="callout small"><div class="ct"><span class="badge small">small n</span> <b>${esc(scope)}</b> has ${esc(fmtInt(n))} scoring questions. One question moves accuracy by ${esc(step)} percentage points.</div>
        <div class="cs">It is ${esc(share)} of the ${esc(fmtInt(poolN))} pooled questions. Read its rows as a check on the data, not with the weight of a large set.${esc(exactNote)}</div></div>`;
    }
    return `<div class="callout"><div class="ct"><b>${esc(scope)}</b> · ${esc(fmtInt(n))} scoring questions · ${esc(share)} of the ${esc(fmtInt(poolN))} pooled questions · ${esc(groupLabel(groupKey(scope)))}</div>
      <div class="cs">Large-n set. Compare with the tiny sets (${esc(lows.join(", ") || "none loaded")}) before reading set-level differences as general.</div></div>`;
  }

  function renderDetail() {
    const modes = viewModes();
    const scope = (state.sel && state.sel.scope) || scoringSets()[0];
    if (state.sel) state.sel.scope = scope;
    else state.sel = { scope, pair: null };
    const one = modes.length === 1;
    const title = one
      ? `Set detail · <span class="mono">${esc(scope)}</span> · ${esc(modeLabel(modes[0]))}`
      : `Set detail · <span class="mono">${esc(scope)}</span> · side by side`;
    const sub = "All six pairwise comparisons for one set, accuracy and token saving. Each mode stays in its own columns.";
    const pairs = D.pairs.slice();
    if (state.sort !== "catalog") {
      const m = modes[0];
      pairs.sort((a, b) => {
        const ra = D.accMap.get(keyAcc(m, scope, pairingFor(m), a.pair));
        const rb = D.accMap.get(keyAcc(m, scope, pairingFor(m), b.pair));
        const va = !ra ? null : state.sort === "p" ? fnum(ra.p_two_sided) : state.sort === "n" ? fnum(ra.n) : fnum(ra.delta_pp_A_minus_B);
        const vb = !rb ? null : state.sort === "p" ? fnum(rb.p_two_sided) : state.sort === "n" ? fnum(rb.n) : fnum(rb.delta_pp_A_minus_B);
        if (va == null && vb == null) return 0;
        if (va == null) return 1;
        if (vb == null) return -1;
        return state.sort === "p" ? va - vb : vb - va;
      });
    }
    function accRows(listModes) {
      return pairs.map((p) => {
        const tds = [`<td class="l"><span class="pl"><b>${esc(p.arm_A)}</b><span class="vs">vs</span><b>${esc(p.arm_B)}</b></span></td>`];
        listModes.forEach((m) => {
          const row = D.accMap.get(keyAcc(m, scope, pairingFor(m), p.pair));
          if (!row) {
            tds.push(`<td class="num pending" colspan="8">not computed</td>`);
            return;
          }
          const d = fmtSigned(row.delta_pp_A_minus_B, 2);
          tds.push(`<td class="num">${esc(fmtInt(row.n))}</td>`);
          tds.push(`<td class="num">${esc(fmtInt(row.correct_A))}/${esc(fmtInt(row.n))}</td>`);
          tds.push(`<td class="num">${esc(fmtInt(row.correct_B))}/${esc(fmtInt(row.n))}</td>`);
          tds.push(`<td class="num b1">${d == null ? "—" : esc(d)}</td>`);
          tds.push(`<td class="num">${esc(fmtInt(row.discordant_A_correct_B_wrong))}</td>`);
          tds.push(`<td class="num">${esc(fmtInt(row.discordant_A_wrong_B_correct))}</td>`);
          tds.push(`<td class="num">${pHtml(row.p_two_sided)}</td>`);
          tds.push(`<td class="num muted">${fmtP(row.p_bh_fdr) == null ? "—" : esc(fmtP(row.p_bh_fdr))}</td>`);
        });
        return `<tr class="${isLow(listModes[0], scope) ? "small" : ""}">${tds.join("")}</tr>`;
      }).join("");
    }
    function tokRows(listModes) {
      return pairs.map((p) => {
        const tds = [`<td class="l"><span class="pl"><b>${esc(p.arm_A)}</b><span class="vs">vs</span><b>${esc(p.arm_B)}</b></span></td>`];
        listModes.forEach((m) => {
          const row = D.tokMap.get(keyTok(m, scope, p.pair));
          if (!row) {
            tds.push(`<td class="pending" colspan="5">not computed</td>`);
            return;
          }
          const b = fmtSigned(row.boot_lower_95_one_sided_pct, 2);
          const pt = fmtSigned(row.savings_point_pct, 2);
          tds.push(`<td class="num">${esc(fmtInt(row.n))}</td>`);
          tds.push(`<td class="num b1">${b == null ? "—" : esc(b + "%")}</td>`);
          tds.push(`<td class="num muted">${pt == null ? "—" : esc(pt + "%")}</td>`);
          tds.push(`<td class="num">${pHtml(row.p_perm_one_sided_saving_gt_0)}</td>`);
          tds.push(`<td class="kind">${esc(fmtPerm(row.perm_kind))}</td>`);
        });
        return `<tr>${tds.join("")}</tr>`;
      }).join("");
    }
    const modeHeads = (labels) => modes.map((m) => `<th colspan="${labels}" class="sep">${esc(modeLabel(m))}<div class="thin">${esc(ruleLabel(pairingFor(m)))}</div></th>`).join("");
    const accSub = modes.map(() => `<th class="sep">Paired n</th><th>A</th><th>B</th><th>Δ pp</th><th>A✓ B✗</th><th>A✗ B✓</th><th>p</th><th>BH p</th>`).join("");
    const tokSub = modes.map(() => `<th class="sep">Paired n</th><th>Bound at p = 0.05</th><th>Point</th><th>p one-sided</th><th>Test</th>`).join("");
    const callouts = modes.map((m) => detailCallout(m, scope)).join("");
    return `${headHtml(title, sub)}
      ${filtersHtml()}
      <div class="content"><div class="stack">
        ${callouts}
        <div class="stacktbl">
          <div class="panel"><div class="ph"><h2>Accuracy · pairwise comparisons</h2><span class="meta">Two-sided paired McNemar exact · Δ = A − B</span></div>
            <div class="pb"><table class="sd"><colgroup><col style="width:150px"><col style="width:90px"><col span="2" style="width:120px"><col style="width:100px"><col span="2" style="width:110px"><col style="width:120px"><col style="width:110px"></colgroup><thead>
              ${one ? "" : `<tr class="grp"><th class="l"></th>${modeHeads(8)}</tr>`}
              <tr><th class="l">Comparison</th>${one ? `<th>Paired n</th><th class="sep">A</th><th>B</th><th class="sep">Δ pp</th><th class="sep">A✓ B✗</th><th>A✗ B✓</th><th class="sep">p</th><th>BH p</th>` : accSub}</tr>
            </thead><tbody>${accRows(modes)}</tbody></table></div></div>
          <div class="panel"><div class="ph"><h2>Token saving · pairwise comparisons</h2><span class="meta">One-sided, saving of A relative to B &gt; 0 · total tokens · bound is the result</span></div>
            <div class="pb"><table class="sd"><colgroup><col style="width:170px"><col style="width:110px"><col style="width:190px"><col style="width:160px"><col></colgroup><thead>
              ${one ? "" : `<tr class="grp"><th class="l"></th>${modeHeads(5)}</tr>`}
              <tr><th class="l">Comparison</th>${one ? `<th>Paired n</th><th class="sep">Result · bound at p = 0.05</th><th>Point estimate</th><th class="sep">p</th><th>Test</th>` : tokSub}</tr>
            </thead><tbody>${tokRows(modes)}</tbody></table></div>
            <div class="pf">Result = one-sided 95% lower bootstrap bound on the saving (the saving where p = 0.05). + = A used fewer tokens than B, − = A used more. Each paired n is the n that test used.</div></div>
        </div>
      </div></div>`;
  }

  function detailBody(mode, scope, pair) {
    const rule = pairingFor(mode);
    const a = D.accMap.get(keyAcc(mode, scope, rule, pair));
    const t = D.tokMap.get(keyTok(mode, scope, pair));
    const meta = D.pairs.find((p) => p.pair === pair);
    const nQ = questionN(mode, scope);
    const poolN = D.primaryPooled ? questionN(mode, D.primaryPooled) : null;
    const x = D.xsumMap.get(mode + "|" + scope);
    const lines = [];
    lines.push(`<div class="dtitle">${esc(scopeLabel(scope))} · ${esc(pair)}</div>`);
    lines.push(`<div class="dsub">${esc(modeLabel(mode))} · ${esc(ruleLabel(rule))} · Esc closes</div>`);
    lines.push(`<div class="kv">`);
    lines.push(`<div class="h">Accuracy · two-sided</div>`);
    if (!a) {
      lines.push(`<div>Test</div><div class="v pending">not computed</div>`);
    } else {
      const d = fmtSigned(a.delta_pp_A_minus_B, 2);
      lines.push(`<div>Correct, ${esc(meta ? meta.arm_A : "A")}</div><div class="v">${esc(fmtInt(a.correct_A))}/${esc(fmtInt(a.n))}</div>`);
      lines.push(`<div>Correct, ${esc(meta ? meta.arm_B : "B")}</div><div class="v">${esc(fmtInt(a.correct_B))}/${esc(fmtInt(a.n))}</div>`);
      lines.push(`<div>Δ pp</div><div class="v">${d == null ? "—" : esc(d)}</div>`);
      lines.push(`<div>Discordant A✓ B✗</div><div class="v">${esc(fmtInt(a.discordant_A_correct_B_wrong))}</div>`);
      lines.push(`<div>Discordant A✗ B✓</div><div class="v">${esc(fmtInt(a.discordant_A_wrong_B_correct))}</div>`);
      lines.push(`<div>p two-sided</div><div class="v">${pHtml(a.p_two_sided)}</div>`);
      lines.push(`<div>BH-adjusted p</div><div class="v">${fmtP(a.p_bh_fdr) == null ? "—" : esc(fmtP(a.p_bh_fdr))}</div>`);
    }
    lines.push(`<div class="h">Same cell · token saving</div>`);
    if (!t) {
      lines.push(`<div>Test</div><div class="v pending">not computed</div>`);
    } else {
      const b = fmtSigned(t.boot_lower_95_one_sided_pct, 2);
      const pt = fmtSigned(t.savings_point_pct, 2);
      lines.push(`<div>Result, bound at p = 0.05</div><div class="v">${b == null ? "—" : esc(b + "%")}</div>`);
      lines.push(`<div>Point estimate</div><div class="v">${pt == null ? "—" : esc(pt + "%")}</div>`);
      lines.push(`<div>p one-sided</div><div class="v">${pHtml(t.p_perm_one_sided_saving_gt_0)}</div>`);
      lines.push(`<div>Paired n</div><div class="v">${esc(fmtInt(t.n))}</div>`);
      lines.push(`<div>Test</div><div class="v">${esc(fmtPerm(t.perm_kind))}</div>`);
    }
    lines.push(`<div class="h">Scope</div>`);
    lines.push(`<div>Scoring n</div><div class="v">${esc(fmtInt(nQ))}</div>`);
    lines.push(`<div>Share of pooled questions</div><div class="v">${nQ != null && poolN ? esc(fmtShare(nQ / poolN)) : "—"}</div>`);
    if (x) lines.push(`<div>X cue present</div><div class="v">${esc(fmtInt(x.x_cue_present_cases))}/${esc(fmtInt(x.n_scoring))}</div>`);
    lines.push(`</div>`);
    return lines.join("");
  }

  function renderMatrix(kind) {
    const modes = viewModes();
    const one = modes.length === 1;
    const mode = modes[0];
    const pairs = activePairs();
    const title = `${kind === "acc" ? "Accuracy · pairwise" : "Token saving · pairwise"} · ${one ? esc(modeLabel(mode)) : "side by side"}`;
    const sub = kind === "acc"
      ? `Rows follow the loaded scopes. Columns are directed comparisons A vs B. Each cell is Δ pp (A − B) and the two-sided p.`
      : `Each cell: bold = conservative bound at p = 0.05 (the result), grey = point estimate and one-sided p. Saving of A relative to B. The n in the cell is the n that test used.`;
    const sortMode = mode;
    const pairForSort = (sortKeyPair() || {}).pair;
    const blocks = orderedBlocks(sortMode, pairForSort, (m, scope, pair) => {
      if (state.sort === "n") return questionN(m, scope);
      if (kind === "acc") {
        const row = D.accMap.get(keyAcc(m, scope, pairingFor(m), pair));
        if (!row) return null;
        return state.sort === "p" ? fnum(row.p_two_sided) : fnum(row.delta_pp_A_minus_B);
      }
      const row = D.tokMap.get(keyTok(m, scope, pair));
      if (!row) return null;
      return state.sort === "p" ? fnum(row.p_perm_one_sided_saving_gt_0) : fnum(row.boot_lower_95_one_sided_pct);
    });
    const heads = [];
    pairs.forEach((p) => {
      if (one) heads.push(`<th>${esc(p.pair)}</th>`);
      else modes.forEach((m, i) => heads.push(`<th class="${i === 0 ? "sep" : ""}">${esc(p.pair)}<div class="sidehead">${esc(modeLabel(m))}</div></th>`));
    });
    const colCount = 2 + heads.length;
    if (!state.sel || !pairs.some((p) => p.pair === state.sel.pair) || !scoringSets().includes(state.sel.scope) && state.sel.scope !== D.primaryPooled) {
      const first = scoringSets()[0];
      state.sel = first && pairs[0] ? { scope: first, pair: pairs[0].pair, mode: modes[0] } : null;
    }
    function cells(scope, mClass) {
      const tds = [];
      pairs.forEach((p) => {
        const use = one ? [mClass] : modes;
        use.forEach((m, mi) => {
          const selected = state.sel && state.sel.scope === scope && state.sel.pair === p.pair && state.sel.mode === m;
          const cls = `mc${mi === 0 ? " sep" : ""}${selected ? " cellsel" : ""}`;
          let inner;
          if (kind === "acc") {
            const row = D.accMap.get(keyAcc(m, scope, pairingFor(m), p.pair));
            inner = accCell(row);
          } else {
            const row = D.tokMap.get(keyTok(m, scope, p.pair));
            inner = tokCell(row, true, questionN(m, scope));
          }
          tds.push(`<td class="${cls}"><button type="button" class="cellbtn" data-cell="1" data-scope="${esc(scope)}" data-pair="${esc(p.pair)}" data-mode="${esc(m)}" aria-label="${esc(scope + " " + p.pair + " " + modeLabel(m))}">${inner}</button></td>`);
        });
      });
      return tds.join("");
    }
    const body = [];
    blocks.body.forEach((row) => {
      if (row.type === "group") {
        body.push(`<tr class="g"><td class="l" colspan="${colCount}">${esc(groupLabel(row.group))}</td></tr>`);
        return;
      }
      const low = isLow(sortMode, row.scope);
      body.push(`<tr class="${low ? "small" : ""}"><td class="l set"><span class="nm">${esc(row.scope)}</span>${low ? smallBadge() : ""}</td><td class="num">${esc(fmtInt(questionN(sortMode, row.scope)))}</td>${cells(row.scope, sortMode)}</tr>`);
    });
    if (state.setFilter === "extra") {
      blocks.extras.forEach((s) => {
        body.push(`<tr class="${isLow(sortMode, s) ? "small" : ""}"><td class="l set"><span class="nm" title="${esc(scopeTitle(s))}">${esc(scopeLabel(s))}</span></td><td class="num">${esc(fmtInt(questionN(sortMode, s)))}</td>${cells(s, sortMode)}</tr>`);
      });
    }
    if (D.primaryPooled && state.setFilter !== "set-hidden") {
      body.push(`<tr class="gap"><td colspan="${colCount}"></td></tr>`);
      body.push(`<tr class="pooled"><td class="l set">Pooled total<span class="badge pool">${scoringSets().length} sets</span></td><td class="num">${esc(fmtInt(questionN(sortMode, D.primaryPooled)))}</td>${cells(D.primaryPooled, sortMode)}</tr>`);
    }
    const panel = kind === "acc" && one && state.sel
      ? `<aside class="panel detail"><div class="ph"><h2>Cell detail</h2><span class="meta">Selected cell outlined</span></div><div class="pb">${detailBody(state.sel.mode, state.sel.scope, state.sel.pair)}</div></aside>`
      : "";
    const tableClass = kind === "acc" ? "mx" : "mx tok";
    return `${headHtml(title, sub)}
      ${filtersHtml()}
      <div class="content">
        <div class="panel" style="flex:1 1 auto">
          <div class="ph"><h2>${kind === "acc" ? "Accuracy (Δ pp) and two-sided p" : "Token saving · result = conservative bound at p = 0.05"}</h2><span class="meta">${kind === "tok" ? "Click a cell for the same detail. The popover stays off the selected row." : "Arrow keys move the selected cell."}</span></div>
          <div class="pb" id="matrix-scroll"><table class="${tableClass}"><colgroup><col style="width:${kind === "acc" ? 210 : 190}px"><col style="width:${kind === "acc" ? 70 : 60}px">${"<col>".repeat(heads.length)}</colgroup><thead><tr><th class="l">Set</th><th>n</th>${heads.join("")}</tr></thead><tbody>${body.join("")}</tbody></table></div>
          <div class="pf">${legendHtml(sortMode)}</div>
        </div>
        ${panel}
      </div>`;
  }

  function chart15(bound, point, thresholdPct, small) {
    const { min, max } = SCALE_15;
    const w = 300, h = 18;
    const x = (v) => {
      const c = Math.max(min, Math.min(max, v));
      return ((c - min) / (max - min)) * w;
    };
    const caret = (v) => (v < min ? "◀" : v > max ? "▶" : "");
    const xb = bound == null ? null : x(bound);
    const xp = point == null ? null : x(point);
    const x0 = x(0);
    const xt = thresholdPct == null ? null : x(thresholdPct);
    const parts = [`<svg class="dot" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true">`];
    parts.push(`<line x1="${x0}" y1="0" x2="${x0}" y2="${h}" stroke="#9d998f" stroke-width="1"/>`);
    if (xt != null) parts.push(`<line x1="${xt}" y1="0" x2="${xt}" y2="${h}" stroke="#2d4a66" stroke-width="1" stroke-dasharray="2 2"/>`);
    if (xb != null && xp != null) parts.push(`<line x1="${xb}" y1="${h / 2}" x2="${xp}" y2="${h / 2}" stroke="#1d1c1a" stroke-width="1"/>`);
    if (xb != null) parts.push(`<path d="M${xb - 4} ${h / 2 - 5} L${xb + 4} ${h / 2} L${xb - 4} ${h / 2 + 5} Z" fill="#1d1c1a"/>`);
    if (xp != null) {
      const dash = small ? `stroke-dasharray="2 1.5" stroke="#8a867e" fill="none"` : `stroke="#1d1c1a" fill="#fff"`;
      parts.push(`<circle cx="${xp}" cy="${h / 2}" r="3.2" ${dash} stroke-width="1.2"/>`);
    }
    parts.push(`</svg>`);
    const edge = [bound, point].filter((v) => v != null && (v < min || v > max)).map((v) => caret(v) + fmtSigned(v, 2) + "%").join(" ");
    return parts.join("") + (edge ? `<span class="num" style="font-size:10px">${esc(edge)}</span>` : "");
  }

  function render15() {
    const modes = viewModes();
    const one = modes.length === 1;
    const measure = state.measure;
    const map = measure === "prompt" ? D.promptMap : D.s15Map;
    const rows = measure === "prompt" ? D.prompt : D.s15;
    const pairName = rows[0] ? rows[0].pair : "S vs U";
    const sample = rows.find((r) => r.thinking_mode === modes[0]) || rows[0];
    const threshold = sample ? fnum(sample.threshold) : null;
    const thrPct = threshold == null ? null : threshold * 100;
    const title = `Special analysis · S vs ${thrPct == null ? "reference" : esc(fmtPctNum(thrPct))} token reduction · ${one ? esc(modeLabel(modes[0])) : "side by side"}`;
    const q = sample
      ? `Question: does ${esc(pairName)} save more than ${esc(fmtPctNum(thrPct))} of ${esc(D.arms[0] || "baseline")}’s ${measure === "prompt" ? "input (prompt)" : "total"} tokens? Bootstrap p, one-sided for saving above the reference and two-sided for saving equal to it.`
      : `No rows in the ${measure === "prompt" ? "prompt" : "total"} token reference file.`;
    const sortMode = modes[0];
    const blocks = orderedBlocks(sortMode, pairName, (m, scope) => {
      const row = map.get(m + "|" + scope);
      if (!row) return null;
      if (state.sort === "n") return fnum(row.n);
      if (state.sort === "p") return fnum(row.p_one_sided_gt_threshold);
      return fnum(row.boot_lower_95_one_sided_pct);
    });
    const colCount = 2 + modes.length * 6;
    function cells(scope) {
      return modes.map((m, mi) => {
        const row = map.get(m + "|" + scope);
        if (!row) return `<td class="pending sep" colspan="6">not computed</td>`;
        const b = fmtSigned(row.boot_lower_95_one_sided_pct, 2);
        const pt = fmtSigned(row.savings_point_pct, 2);
        const small = isLow(m, scope);
        return `<td class="num res-b sep">${b == null ? "—" : esc(b + "%")}</td>
          <td class="num sec">${pt == null ? "—" : esc(pt + "%")}</td>
          <td class="chart">${chart15(fnum(row.boot_lower_95_one_sided_pct), fnum(row.savings_point_pct), thrPct, small)}</td>
          <td class="num pval">${pHtml(row.p_one_sided_gt_threshold)}</td>
          <td class="num pval">${pHtml(row.p_two_sided_equal_threshold)}</td>
          <td class="num">${esc(fmtInt(row.n))}</td>`;
      }).join("");
    }
    function tr(scope, cls) {
      const low = isLow(sortMode, scope);
      return `<tr class="${cls || ""} ${low ? "small" : ""}"><td class="l set"><span class="nm" title="${esc(scopeTitle(scope))}">${esc(scopeLabel(scope))}</span>${low ? smallBadge() : ""}</td><td class="num">${esc(fmtInt(questionN(sortMode, scope)))}</td>${cells(scope)}</tr>`;
    }
    const body = [];
    blocks.body.forEach((row) => {
      if (row.type === "group") body.push(`<tr class="g"><td class="l" colspan="${colCount}">${esc(groupLabel(row.group))}</td></tr>`);
      else body.push(tr(row.scope));
    });
    const extras = D.scopes.filter((s) => scopeKind(s) === "group" || scopeKind(s) === "sensitivity" || (scopeKind(s) === "pooled" && s !== D.primaryPooled));
    if (D.primaryPooled) {
      body.push(`<tr class="gap"><td colspan="${colCount}"></td></tr>`);
      body.push(tr(D.primaryPooled, "pooled"));
    }
    if (extras.length && state.scopeShow !== "sets-only") {
      body.push(`<tr class="g"><td class="l" colspan="${colCount}">Group totals and sensitivity (extra scopes in the test file)</td></tr>`);
      extras.forEach((s) => body.push(tr(s, scopeKind(s) === "sensitivity" ? "agg" : "agg")));
    }
    const modeHead = modes.map((m) => `<th colspan="6" class="sep">${esc(modeLabel(m))}</th>`).join("");
    const subHead = modes.map(() => `<th class="sep">Bound</th><th>Point</th><th class="chart">Plot</th><th>p &gt; ref</th><th>p = ref</th><th>n</th>`).join("");
    const axis = `Axis ${SCALE_15.min}% to +${SCALE_15.max}%. ▶ bound (result), ○ point. Dashed line is the reference from the threshold column (${thrPct == null ? "—" : esc(fmtPctNum(thrPct))}). Solid line is 0.`;
    return `${headHtml(title, "Reference line and p-values are read from the loaded test rows.")}
      ${filtersHtml()}
      <div class="content" style="flex-direction:column">
        <div class="qbar"><span class="qk">Question</span><span class="qt">${q}</span></div>
        <div class="panel s15panel" style="flex:1 1 auto">
          <div class="ph"><h2>${esc(pairName)} ${measure === "prompt" ? "input-token" : "total-token"} saving against the reference</h2>
            <span class="meta legend"><span class="i">▶ bound (result)</span><span class="i">○ point estimate</span><span class="i">dashed small n</span></span></div>
          <div class="pb"><table class="sp s15"><colgroup><col style="width:296px"><col style="width:60px">${one ? `<col style="width:104px"><col style="width:96px"><col style="width:324px"><col style="width:120px"><col>` : "<col>".repeat(modes.length * 6)}</colgroup><thead>
            ${one ? "" : `<tr class="grp"><th class="l" colspan="2"></th>${modeHead}</tr>`}
            <tr><th class="l">Scope</th><th>n</th>${one ? `<th class="sep">Result: bound</th><th>Point</th><th class="chart">Plot</th><th>p one-sided &gt; ref</th><th>p two-sided = ref</th><th>paired n</th>` : subHead}</tr>
          </thead><tbody>${body.join("")}</tbody></table></div>
          <div class="pf">${esc(axis)} Values outside the window are clipped on the plot and still printed beside it.</div>
        </div>
      </div>`;
  }

  function strataOrder() {
    const all = D.strata.slice();
    const parents = all.filter((s) => s === "X_cue_present" || s === "X_cue_absent");
    const rest = all.filter((s) => !parents.includes(s));
    const out = [];
    ["X_cue_present", "X_cue_absent"].forEach((p) => {
      if (!all.includes(p)) return;
      out.push({ stratum: p, child: false });
      rest.filter((s) => s.startsWith(p + "_")).forEach((s) => out.push({ stratum: s, child: true }));
    });
    rest.filter((s) => !out.some((o) => o.stratum === s)).forEach((s) => out.push({ stratum: s, child: false }));
    return out;
  }
  function namedSets() {
    const text = D.strata.join(" ").toLowerCase();
    return scoringSets().filter((s) => text.includes(String(s).toLowerCase()));
  }
  function xfireIdentical() {
    if (D.modes.length < 2) return false;
    const a = D.modes[0], b = D.modes[1];
    const sa = D.xsum.filter((r) => r.thinking_mode === a);
    const sb = D.xsum.filter((r) => r.thinking_mode === b);
    if (sa.length !== sb.length) return false;
    return sa.every((r) => {
      const o = D.xsumMap.get(b + "|" + r.scope);
      return o && String(o.x_cue_present_cases) === String(r.x_cue_present_cases) && String(o.n_scoring) === String(r.n_scoring);
    });
  }

  function renderXfire() {
    const modes = viewModes();
    const one = modes.length === 1;
    const pair = (activePairs()[0] || D.pairs.find((p) => p.arm_A === "S" && p.arm_B === "X") || D.pairs[0]);
    const title = `Special analysis · ${pair ? esc(pair.pair) : "comparison"} when X fired · ${one ? esc(modeLabel(modes[0])) : "side by side"}`;
    const sub = "The flag is tools sent by one arm differing from the other on a compared turn. It does not say the model acted on the cue.";
    const showMode = modes[0];
    const identical = xfireIdentical();
    const order = strataOrder();
    const named = namedSets();
    const leftBody = [];
    let lastG = null;
    scoringSets().forEach((s) => {
      const g = groupKey(s);
      if (g !== lastG) {
        leftBody.push(`<tr class="g"><td class="l" colspan="3">${esc(groupLabel(g))}</td></tr>`);
        lastG = g;
      }
      const row = D.xsumMap.get(showMode + "|" + s);
      const low = isLow(showMode, s);
      const namedBadge = named.includes(s) ? `<span class="badge named">named</span>` : "";
      if (!row) {
        leftBody.push(`<tr class="${low ? "small" : ""}"><td class="l set">${esc(s)}${low ? smallBadge() : ""}${namedBadge}</td><td class="pending" colspan="2">not computed</td></tr>`);
        return;
      }
      leftBody.push(`<tr class="${low ? "small" : ""}"><td class="l set"><span class="nm">${esc(s)}</span>${low ? smallBadge() : ""}${namedBadge}</td><td class="num">${esc(fmtInt(row.x_cue_present_cases))}/${esc(fmtInt(row.n_scoring))}</td><td class="num">${esc(fmtPctNum(row.x_cue_present_pct))}</td></tr>`);
    });
    if (D.primaryPooled) {
      const row = D.xsumMap.get(showMode + "|" + D.primaryPooled);
      if (row) leftBody.push(`<tr class="pooled"><td class="l set">Pooled total</td><td class="num">${esc(fmtInt(row.x_cue_present_cases))}/${esc(fmtInt(row.n_scoring))}</td><td class="num">${esc(fmtPctNum(row.x_cue_present_pct))}</td></tr>`);
    }
    function stratumLabel(item) {
      if (!item.child) return item.stratum.replaceAll("_", " ");
      const parent = item.stratum.startsWith("X_cue_absent") ? "X_cue_absent_" : "X_cue_present_";
      const rest = item.stratum.slice(parent.length).replace(/^excluding_/, "excluding ").replaceAll("_plus_", " + ");
      return "↳ " + rest;
    }
    function cueCount(stratum, n) {
      if (n == null) return "—";
      if (String(stratum).includes("absent")) return `0/${fmtInt(n)}`;
      if (String(stratum).includes("present")) return `${fmtInt(n)}/${fmtInt(n)}`;
      return fmtInt(n);
    }
    function rightCells(getterAcc, getterTok) {
      return modes.map((m, mi) => {
        const a = getterAcc(m);
        const t = getterTok(m);
        const d = a ? fmtSigned(a.delta_pp_A_minus_B, 2) : null;
        const b = t ? fmtSigned(t.boot_lower_95_one_sided_pct, 2) : null;
        const pt = t ? fmtSigned(t.savings_point_pct, 2) : null;
        return `<td class="num${mi === 0 ? " sep" : ""}">${d == null ? `<span class="pending">not computed</span>` : esc(d)}</td>
          <td class="num">${a ? pHtml(a.p_two_sided) : ""}</td>
          <td class="num res-b">${b == null ? `<span class="pending">not computed</span>` : esc(b + "%")}</td>
          <td class="num sec">${pt == null ? "—" : esc(pt + "%")}</td>
          <td class="num">${t ? pHtml(t.p_perm_one_sided_saving_gt_0) : ""}${t && a && fnum(t.n) !== fnum(a.n) ? `<div class="num" style="font-size:10px;color:var(--muted)">n ${esc(fmtInt(t.n))}</div>` : ""}</td>`;
      }).join("");
    }
    const right = [];
    const colSpan = 2 + modes.length * 5;
    const pooledCue = D.primaryPooled ? D.xsumMap.get(showMode + "|" + D.primaryPooled) : null;
    if (D.primaryPooled && pair) {
      const cue = pooledCue ? `${fmtInt(pooledCue.x_cue_present_cases)}/${fmtInt(pooledCue.n_scoring)}` : "—";
      right.push(`<tr class="g"><td class="l" colspan="${colSpan}">All scoring questions</td></tr>`);
      right.push(`<tr class="pooled"><td class="l set">Pooled total<span class="badge pool">${scoringSets().length} sets</span></td><td class="num cue">${esc(cue)}</td>${rightCells(
        (m) => D.accMap.get(keyAcc(m, D.primaryPooled, pairingFor(m), pair.pair)),
        (m) => D.tokMap.get(keyTok(m, D.primaryPooled, pair.pair))
      )}</tr>`);
    }
    right.push(`<tr class="g"><td class="l" colspan="${colSpan}">Strata by X cue (from the strata tables)</td></tr>`);
    order.forEach((item) => {
      const any = modes.some((m) => D.xaccMap.get([m, item.stratum, pairingFor(m), pair ? pair.pair : ""].join("|")));
      if (!any && !modes.some((m) => D.xtokMap.get([m, item.stratum, pair ? pair.pair : ""].join("|")))) {
        right.push(`<tr class="${item.child ? "sub" : ""}"><td class="l set">${esc(stratumLabel(item))}</td><td class="pending" colspan="${1 + modes.length * 5}">not computed</td></tr>`);
        return;
      }
      const nRow = D.xaccMap.get([showMode, item.stratum, pairingFor(showMode), pair ? pair.pair : ""].join("|"));
      const cue = cueCount(item.stratum, nRow ? fnum(nRow.n) : null);
      right.push(`<tr class="${item.child ? "sub" : ""}"><td class="l set">${esc(stratumLabel(item))}</td><td class="num cue">${esc(cue)}</td>${rightCells(
        (m) => D.xaccMap.get([m, item.stratum, pairingFor(m), pair ? pair.pair : ""].join("|")),
        (m) => D.xtokMap.get([m, item.stratum, pair ? pair.pair : ""].join("|"))
      )}</tr>`);
    });
    if (named.length && pair) {
      right.push(`<tr class="g"><td class="l" colspan="${colSpan}">Scoring sets named inside a stratum</td></tr>`);
      named.forEach((s) => {
        const sum = D.xsumMap.get(showMode + "|" + s);
        const cue = sum ? `${fmtInt(sum.x_cue_present_cases)}/${fmtInt(sum.n_scoring)}` : "—";
        right.push(`<tr><td class="l set">${esc(s)}<span class="badge named">named</span></td><td class="num cue">${esc(cue)}</td>${rightCells(
          (m) => D.accMap.get(keyAcc(m, s, pairingFor(m), pair.pair)),
          (m) => D.tokMap.get(keyTok(m, s, pair.pair))
        )}</tr>`);
      });
    }
    const headModes = modes.map((m) => `<th colspan="5" class="sep">${esc(modeLabel(m))}</th>`).join("");
    const subHeads = modes.map(() => `<th class="sep">Δ pp</th><th>p</th><th>Bound</th><th>Point</th><th>p · n</th>`).join("");
    return `${headHtml(title, sub)}
      ${filtersHtml()}
      <div class="content"><div class="xfwrap" style="flex:1">
        <div class="panel xfleft"><div class="ph"><h2>X cue present, by set</h2><span class="meta">${identical ? "Counts match across loaded thinking modes" : esc(modeLabel(showMode))}</span></div>
          <div class="pb"><table class="sp xf-cue"><colgroup><col style="width:188px"><col style="width:92px"><col></colgroup><thead><tr><th class="l">Set</th><th>X cue present</th><th>share</th></tr></thead><tbody>${leftBody.join("")}</tbody></table></div>
          <div class="pf note-pf">Flag = tools sent by one arm differ from the other on a compared turn. It does not say the model acted on the cue.</div></div>
        <div class="panel xfright"><div class="ph"><h2>${pair ? esc(pair.pair) : "Comparison"} by X-cue stratum</h2><span class="meta">Accuracy Δ is two-sided McNemar. Bold token column is the bound at p = 0.05.</span></div>
          <div class="pb"><table class="sp xf-res"><colgroup><col style="width:250px"><col style="width:104px">${one ? `<col style="width:74px"><col style="width:84px"><col style="width:90px"><col style="width:80px"><col>` : "<col>".repeat(modes.length * 5)}</colgroup><thead>
            ${one ? `<tr><th class="l">Scope</th><th>X cue present</th><th class="sep">Δ pp</th><th>p</th><th class="sep">Bound</th><th>Point</th><th>token p</th></tr>` : `<tr class="grp"><th class="l" colspan="2">Scope</th>${headModes}</tr><tr><th class="l"></th><th>X cue</th>${subHeads}</tr>`}
          </thead><tbody>${right.join("")}</tbody></table></div>
          <div class="pf">Accuracy Δ &gt; 0: ${pair ? esc(pair.arm_A) : "A"} is more accurate than ${pair ? esc(pair.arm_B) : "B"}. Token saving &gt; 0: fewer tokens than ${pair ? esc(pair.arm_B) : "B"}. The n under the token p is the n that cell used.</div></div>
      </div></div>`;
  }

  function chartInd(obs, pred, small) {
    const { min, max } = SCALE_IND;
    const w = 250, h = 18;
    const x = (v) => ((Math.max(min, Math.min(max, v)) - min) / (max - min)) * w;
    const parts = [`<svg class="dot" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true">`];
    const x0 = x(0);
    parts.push(`<line x1="${x0}" y1="0" x2="${x0}" y2="${h}" stroke="#9d998f" stroke-width="1"/>`);
    if (obs != null && pred != null) parts.push(`<line x1="${x(obs)}" y1="${h / 2}" x2="${x(pred)}" y2="${h / 2}" stroke="#1d1c1a" stroke-width="1"/>`);
    if (obs != null) parts.push(`<circle cx="${x(obs)}" cy="${h / 2}" r="3.2" fill="#1d1c1a"/>`);
    if (pred != null) {
      const d = small ? `stroke="#8a867e" stroke-dasharray="2 1.4" fill="none"` : `stroke="#1d1c1a" fill="#fff"`;
      const px = x(pred);
      parts.push(`<path d="M${px} ${h / 2 - 4} L${px + 4} ${h / 2} L${px} ${h / 2 + 4} L${px - 4} ${h / 2} Z" ${d} stroke-width="1.1"/>`);
    }
    parts.push(`</svg>`);
    return parts.join("");
  }
  function artifactCase(mode, scope, n) {
    return isLow(mode, scope) && n != null && n >= 0 && n <= 30 && (1 / Math.pow(2, n)) > MARK;
  }

  function renderIndep() {
    const modes = viewModes();
    const one = modes.length === 1;
    const title = `Special analysis · S and X in SX · ${one ? esc(modeLabel(modes[0])) : "side by side"}`;
    const sub = state.scale === "tokens"
      ? "Tokens on the multiplicative scale: observed SX saving versus (S/U)×(X/U). Accuracy interaction, in percentage points, stays in the right columns. Ids finished on all four arms."
      : "Accuracy on the additive scale: interaction = SX − S − X + U, in percentage points. The token columns stay beside it.";
    const sortMode = modes[0];
    const blocks = orderedBlocks(sortMode, null, (m, scope) => {
      const row = state.scale === "accuracy"
        ? D.indAMap.get(m + "|" + scope + "|" + pairingFor(m))
        : D.indTMap.get(m + "|" + scope);
      if (!row) return null;
      if (state.sort === "n") return fnum(row.n);
      if (state.sort === "p") return fnum(state.scale === "accuracy" ? row.p_signflip_two_sided : row.p_two_sided);
      return fnum(state.scale === "accuracy" ? row.interaction_pp : row.observed_SX_savings_pct);
    });
    const artifacts = [];
    function cells(scope) {
      return modes.map((m) => {
        const t = D.indTMap.get(m + "|" + scope);
        const rule = pairingFor(m);
        const a = D.indAMap.get(m + "|" + scope + "|" + rule);
        const obs = t ? fnum(t.observed_SX_savings_pct) : null;
        const pred = t ? fnum(t.predicted_SX_savings_pct_if_multiplicative) : null;
        const n = t ? fnum(t.n) : (a ? fnum(a.n) : null);
        const art = t && artifactCase(m, scope, n);
        if (art) artifacts.push({ mode: m, scope, n, p: t.p_two_sided });
        const diff = obs != null && pred != null ? obs - pred : null;
        const inter = a ? fmtSigned(a.interaction_pp, 2) : null;
        if (!t && !a) return `<td class="pending sep" colspan="8">not computed</td>`;
        return `<td class="num sep">${esc(fmtInt(n))}</td>
          <td class="num res-b">${obs == null ? "—" : esc(fmtSigned(obs, 2) + "%")}</td>
          <td class="num sec">${pred == null ? "—" : esc(fmtSigned(pred, 2) + "%")}</td>
          <td class="num">${diff == null ? "—" : esc(fmtSigned(diff, 2))}</td>
          <td class="chart">${t ? chartInd(obs, pred, isLow(m, scope)) : ""}</td>
          <td class="num">${t ? pHtml(t.p_two_sided) : `<span class="pending">not computed</span>`}</td>
          <td class="num sep">${inter == null ? `<span class="pending">not computed</span>` : esc(inter)}</td>
          <td class="num">${a ? pHtml(a.p_signflip_two_sided) : ""}</td>`;
      }).join("");
    }
    const colCount = 1 + modes.length * 8;
    const body = [];
    function tr(scope, cls) {
      const low = isLow(sortMode, scope);
      const arts = modes.filter((m) => {
        const t = D.indTMap.get(m + "|" + scope);
        return t && artifactCase(m, scope, fnum(t.n));
      });
      const badge = `${low ? smallBadge() : ""}${arts.length ? `<span class="badge art">tiny-N artifact</span>` : ""}`;
      return `<tr class="${cls || ""} ${low ? "small" : ""}"><td class="l set"><span class="nm" title="${esc(scopeTitle(scope))}">${esc(scopeLabel(scope))}</span>${badge}</td>${cells(scope)}</tr>`;
    }
    blocks.body.forEach((row) => {
      if (row.type === "group") body.push(`<tr class="g"><td class="l" colspan="${colCount}">${esc(groupLabel(row.group))}</td></tr>`);
      else body.push(tr(row.scope));
    });
    const extras = D.scopes.filter((s) => ["group", "sensitivity"].includes(scopeKind(s)) || (scopeKind(s) === "pooled" && s !== D.primaryPooled));
    if (D.primaryPooled) {
      body.push(`<tr class="gap"><td colspan="${colCount}"></td></tr>`);
      body.push(tr(D.primaryPooled, "pooled"));
    }
    if (extras.length) {
      body.push(`<tr class="g"><td class="l" colspan="${colCount}">Group totals and sensitivity</td></tr>`);
      extras.forEach((s) => body.push(tr(s, "agg")));
    }
    const seenArt = [];
    const artNotes = [];
    artifacts.forEach((a) => {
      const id = a.mode + "|" + a.scope;
      if (seenArt.includes(id)) return;
      seenArt.push(id);
      artNotes.push(`${a.scope} (${modeLabel(a.mode)}) n=${fmtInt(a.n)}, two-sided p=${fmtP(a.p)}`);
    });
    const foot = artNotes.length
      ? `Tiny-N artifact: a two-sided bootstrap p where an exact sign-flip cannot reach p &lt; 0.05 (here, n with 1/2ⁿ &gt; 0.05) is not a precise result. Loaded rows: ${esc(artNotes.join("; "))}. The p and n above are the file values.`
      : `● observed SX saving vs baseline. ◇ predicted if the token effects multiply. Axis ${SCALE_IND.min}% to +${SCALE_IND.max}%. Marks outside the window are clipped; the text keeps the value.`;
    const modeHead = modes.map((m) => `<th colspan="8" class="sep">${esc(modeLabel(m))}</th>`).join("");
    const subHead = modes.map(() => `<th class="sep">n</th><th>Observed</th><th>Predicted</th><th>Obs − pred</th><th>Plot</th><th>token p</th><th class="sep">Acc. interaction pp</th><th>acc. p</th>`).join("");
    return `${headHtml(title, sub)}
      ${filtersHtml()}
      <div class="content" style="flex-direction:column">
        <div class="qbar"><span class="qk">Question</span><span class="qt">Do the S and X effects combine independently in SX? Token test: log(SX)+log(U)−log(S)−log(X). Accuracy test: SX − S − X + U.</span></div>
        <div class="panel" style="flex:1 1 auto">
          <div class="ph"><h2>Independence · ${state.scale === "tokens" ? "tokens multiplicative, accuracy beside it" : "accuracy additive, tokens beside it"}</h2>
            <span class="meta">● observed · ◇ predicted if independent</span></div>
          <div class="pb"><table class="sp ind"><colgroup><col style="width:300px"><col style="width:58px"><col style="width:92px"><col style="width:92px"><col style="width:84px"><col style="width:274px"><col style="width:92px"><col style="width:92px"><col></colgroup><thead>
            ${one ? `<tr><th class="l">Scope</th><th class="sep">n</th><th>Observed SX saving</th><th>Predicted</th><th>Obs − pred</th><th>Plot</th><th>token p</th><th class="sep">Accuracy interaction pp</th><th>acc. p</th></tr>` : `<tr class="grp"><th class="l">Scope</th>${modeHead}</tr><tr><th></th>${subHead}</tr>`}
          </thead><tbody>${body.join("")}</tbody></table></div>
          <div class="pf">${foot}</div>
        </div>
      </div>`;
  }

  function renderMethods() {
    const pin = packet && "official_settlement" in packet ? String(packet.official_settlement) : "—";
    const manifestPin = manifest && "official_settlement" in manifest ? String(manifest.official_settlement) : "—";
    const hashes = {};
    if (manifest && Array.isArray(manifest.files)) {
      manifest.files.forEach((f) => { hashes[f.path] = f; });
    }
    const fileRows = Object.entries(packet.datasets).map(([name, ds]) => {
      const meta = hashes[ds.source_csv];
      return `<tr><td class="l">${esc(name)}</td><td class="l mono">${esc(ds.source_csv)}</td><td class="num">${esc(fmtInt(ds.rows))}</td><td class="l mono">${meta ? esc(meta.sha256) : "—"}</td></tr>`;
    }).join("");
    const rules = D.rules.map((r) => `<li><b>${esc(ruleLabel(r))}</b> <span class="mono">${esc(r)}</span>${r === "all_ids" ? " — a skipped slot counts as incorrect." : ""}${r === "both_finished" ? " — only ids finished on both arms of the pair." : ""}</li>`).join("");
    const lows = [];
    D.modes.forEach((m) => scoringSets().forEach((s) => { if (isLow(m, s)) lows.push(`${s} (${modeLabel(m)}, n=${fmtInt(questionN(m, s))})`); }));
    return `<div class="head"><div class="tt"><h1>Data &amp; methods</h1><div class="sub">Source files, the loaded pin, and the definitions the tables use. This page does not restate findings.</div></div></div>
      <div class="content" style="flex-direction:column">
        <div class="panel" style="flex:1 1 auto"><div class="pb methods">
          <section><h2>Status pin, from the generated file</h2>
            <p>dashboard_data.json <span class="mono">official_settlement</span> is <b>${esc(pin)}</b>. packet_manifest.json <span class="mono">official_settlement</span> is <b>${esc(manifestPin)}</b>. Distinct values on loaded rows: ${esc(D.settlementValues.join(", ") || "—")}.</p>
            <p>Official results of these completed flies. This study is not Official Evaluation Protocol v1.1. The banner does not read a not-official flag or a folder name. Not READY. Not a published paper. Personal study, not a product.</p>
          </section>
          <section><h2>Files this view loaded</h2>
            <table><thead><tr><th>Dataset</th><th>Path</th><th>Rows</th><th>sha256 from the packet manifest</th></tr></thead><tbody>${fileRows}</tbody></table>
          </section>
          <section><h2>Sign convention, from the generated file</h2><p>${esc(D.sign)}</p></section>
          <section><h2>How a row is chosen</h2>
            <ul>
              <li>Thinking modes are the distinct <span class="mono">thinking_mode</span> values (${esc(D.modes.join(", "))} ). Side by side keeps each mode in its own columns.</li>
              <li>Scoring sets are scopes that are not <span class="mono">POOLED_*</span>, <span class="mono">GROUP_*</span>, or <span class="mono">SENSITIVITY_*</span>. There are ${scoringSets().length} in this load. The pooled badge uses that count.</li>
              <li>Comparisons are the distinct <span class="mono">pair</span> values, with <span class="mono">arm_A</span> and <span class="mono">arm_B</span>.</li>
              <li>Small-n styling follows <span class="mono">low_power_flag</span> on the accuracy and token rows. Flagged in this load: ${esc(lows.join("; ") || "none")}.</li>
              <li>Skip badges compare per-case <span class="mono">finished_*</span> with the scoring n. An overview or matrix token cell prints the paired n when that n differs from the question n. Set detail and the token popover always show the paired n.</li>
              <li>The reference line on the 15% view is the <span class="mono">threshold</span> column, not a fixed number in the page.</li>
            </ul>
          </section>
          <section><h2>Tests</h2>
            <ul>
              <li>Accuracy: two-sided paired McNemar exact. Δ pp = accuracy(A) − accuracy(B). Pairing rules in this load:</li>
            </ul>
            <ul>${rules}</ul>
            <ul>
              <li>Tokens: one-sided test that saving &gt; 0. Saving = 1 − Σ tokens(A) / Σ tokens(B). Positive means A used fewer tokens. The result shown first is the one-sided 95% lower bound (the bound at p = 0.05). The point estimate is secondary and labelled pt.</li>
              <li>BH p is a sensitivity inside a thinking-mode × pairing-rule family. It does not replace the raw p. A filled square is raw p &lt; 0.05; an open square is raw p ≥ 0.05. The number is always printed. No colour means win or loss.</li>
              <li>Missing tests read “not computed”. That is not a zero and not a claim of no difference.</li>
              <li>X cue: a stratum or summary row from the x-fire tables. The flag records that the presented tools differed. It does not record that the model used the cue.</li>
              <li>Independence, tokens: observed SX saving versus the multiplicative prediction. Independence, accuracy: additive interaction in percentage points.</li>
              <li>On the independence view, a low-power scope whose n is small enough that an exact sign-flip cannot reach p &lt; 0.05 is marked “tiny-N artifact”. The p itself is still the value from the file.</li>
            </ul>
          </section>
          <section><h2>Arms</h2>
            <p><b>U</b> unmodified tools. <b>S</b> edits one tool at a time. <b>X</b> appends at most one contrast cue. <b>SX</b> is S, then that cue. Times on the banner are Asia/Hong_Kong, from the test-file timestamps when the server sends them.</p>
          </section>
        </div></div>
      </div>`;
  }

  function render() {
    document.querySelectorAll(".nav").forEach((b) => {
      const on = b.dataset.view === (state.view === "detail" ? "overview" : state.view);
      b.classList.toggle("on", on);
      if (on) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    const refocusCell = document.activeElement && document.activeElement.matches && document.activeElement.matches("button[data-cell]");
    let html = "";
    if (state.view === "overview") html = renderOverview();
    else if (state.view === "detail") html = renderDetail();
    else if (state.view === "accuracy") html = renderMatrix("acc");
    else if (state.view === "tokens") html = renderMatrix("tok");
    else if (state.view === "s15") html = render15();
    else if (state.view === "xfire") html = renderXfire();
    else if (state.view === "indep") html = renderIndep();
    else html = renderMethods();
    main.innerHTML = html;
    const src = document.getElementById("src");
    if (src && window.__sourceLine) src.textContent = window.__sourceLine;
    if (state.view === "tokens" && state.popOpen && state.sel) openPop();
    else pop.hidden = true;
    const selectedBtn = main.querySelector("td.cellsel button");
    if (selectedBtn && refocusCell) selectedBtn.focus({ preventScroll: true });
  }

  function openPop() {
    if (!state.sel) return;
    pop.hidden = false;
    pop.innerHTML = detailBody(state.sel.mode, state.sel.scope, state.sel.pair);
    const btn = main.querySelector(`button[data-cell][data-scope="${CSS.escape(state.sel.scope)}"][data-pair="${CSS.escape(state.sel.pair)}"][data-mode="${CSS.escape(state.sel.mode)}"]`);
    if (!btn) return;
    const cell = btn.closest("td");
    const r = cell.getBoundingClientRect();
    const table = cell.closest("table").getBoundingClientRect();
    pop.style.maxHeight = "";
    pop.style.overflow = "";
    const pw = pop.offsetWidth || 372;
    const ph = pop.offsetHeight || 280;
    const gap = 10;
    const cellMid = r.left + r.width / 2;
    const tableMid = table.left + table.width / 2;
    let left = cellMid >= tableMid ? r.left - pw - gap : r.right + gap;
    left = Math.max(8, Math.min(left, window.innerWidth - pw - 8));
    const spaceBelow = Math.max(80, window.innerHeight - r.bottom - gap - 8);
    const spaceAbove = Math.max(80, r.top - gap - 8);
    let top;
    if (ph <= spaceBelow || spaceBelow >= spaceAbove) {
      top = r.bottom + gap;
      if (ph > spaceBelow) {
        pop.style.maxHeight = spaceBelow + "px";
        pop.style.overflow = "auto";
      }
    } else {
      const h = Math.min(ph, spaceAbove);
      pop.style.maxHeight = h + "px";
      pop.style.overflow = "auto";
      top = r.top - h - gap;
    }
    pop.style.left = left + "px";
    pop.style.top = top + "px";
  }

  function onAction(act, value, el) {
    if (act === "thinking") {
      state.thinking = value;
      state.pairingMode = "default";
      state.popOpen = false;
    } else if (act === "pairing") {
      state.pairingMode = "explicit";
      state.pairing = value;
    } else if (act === "set") {
      state.setFilter = value;
      if (value.startsWith("set:")) {
        state.view = "detail";
        state.sel = { scope: value.slice(4), pair: state.sel && state.sel.pair, mode: viewModes()[0] };
      }
    } else if (act === "detail-set") {
      state.sel = { scope: value, pair: null, mode: viewModes()[0] };
    } else if (act === "pair") {
      state.pairFilter = value;
    } else if (act === "sort") {
      state.sort = value;
    } else if (act === "measure") {
      state.measure = value;
    } else if (act === "scale") {
      state.scale = value;
    } else if (act === "open-set") {
      state.view = "detail";
      state.sel = { scope: el.dataset.scope, pair: null, mode: viewModes()[0] };
    }
    render();
  }

  main.addEventListener("click", (ev) => {
    const cell = ev.target.closest("button[data-cell]");
    if (cell) {
      state.sel = { scope: cell.dataset.scope, pair: cell.dataset.pair, mode: cell.dataset.mode };
      if (state.view === "tokens") state.popOpen = true;
      render();
      return;
    }
    const el = ev.target.closest("[data-act]");
    if (!el) return;
    onAction(el.dataset.act, el.dataset.value, el);
  });
  main.addEventListener("change", (ev) => {
    const el = ev.target.closest("[data-act]");
    if (!el) return;
    onAction(el.dataset.act, el.value, el);
  });
  document.querySelectorAll(".nav").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.view = btn.dataset.view;
      state.popOpen = false;
      if (state.view !== "detail") state.pairFilter = state.view === "xfire" ? "S vs X" : "all";
      if (state.view === "xfire" && !D.pairs.some((p) => p.pair === "S vs X")) state.pairFilter = "all";
      render();
    });
  });
  document.addEventListener("keydown", (ev) => {
    const segBtn = ev.target.closest(".seg button");
    if (segBtn && (ev.key === "ArrowRight" || ev.key === "ArrowLeft")) {
      const buttons = [...segBtn.parentElement.querySelectorAll("button")];
      const i = buttons.indexOf(segBtn);
      const next = buttons[(i + (ev.key === "ArrowRight" ? 1 : buttons.length - 1)) % buttons.length];
      next.focus();
      next.click();
      ev.preventDefault();
      return;
    }
    if (ev.key === "Escape") {
      state.popOpen = false;
      pop.hidden = true;
      return;
    }
    const cell = ev.target.closest("button[data-cell]");
    if (!cell) return;
    const cells = [...main.querySelectorAll("button[data-cell]")];
    const i = cells.indexOf(cell);
    const cols = main.querySelectorAll("table thead th").length - 2;
    if (!cols) return;
    let n = null;
    if (ev.key === "ArrowRight") n = i + 1;
    else if (ev.key === "ArrowLeft") n = i - 1;
    else if (ev.key === "ArrowDown") n = i + cols;
    else if (ev.key === "ArrowUp") n = i - cols;
    else if (ev.key === "Enter") {
      state.sel = { scope: cell.dataset.scope, pair: cell.dataset.pair, mode: cell.dataset.mode };
      if (state.view === "tokens") state.popOpen = true;
      render();
      ev.preventDefault();
      return;
    }
    if (n == null || n < 0 || n >= cells.length) return;
    ev.preventDefault();
    const next = cells[n];
    state.sel = { scope: next.dataset.scope, pair: next.dataset.pair, mode: next.dataset.mode };
    render();
  });
  document.addEventListener("click", (ev) => {
    if (pop.hidden) return;
    if (ev.target.closest("#pop") || ev.target.closest("button[data-cell]")) return;
    state.popOpen = false;
    pop.hidden = true;
  });

  function fmtHKT(date) {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Hong_Kong",
      day: "numeric", month: "short", year: "numeric",
      hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    }).formatToParts(date);
    const g = (t) => (parts.find((p) => p.type === t) || {}).value || "";
    return `${g("day")} ${g("month")} ${g("year")} ${g("hour")}:${g("minute")} HKT`;
  }

  async function sourceLine(raw) {
    const urls = [];
    Object.values(raw.datasets).forEach((ds) => {
      if (!ds.source_csv || ds.source_csv.endsWith("per_case_accuracy_tokens.csv")) return;
      urls.push(new URL("../" + ds.source_csv, window.location.href));
    });
    urls.push(DATA_URL);
    let best = null;
    await Promise.all(urls.map(async (url) => {
      try {
        const res = await fetch(url, { method: "HEAD", cache: "no-store" });
        const lm = res.headers.get("Last-Modified");
        if (!lm) return;
        const t = new Date(lm);
        if (!Number.isFinite(t.getTime())) return;
        const perCase = String(url.pathname).endsWith("per_case_accuracy_tokens.csv");
        const bundle = String(url.pathname).endsWith("dashboard_data.json");
        const rank = perCase || bundle ? 0 : 1;
        if (!best || rank > best.rank || (rank === best.rank && t > best.t)) best = { t, rank };
      } catch (e) { /* timestamp stays unbound */ }
    }));
    window.__sourceLine = best ? `Snapshot of generated data, ${fmtHKT(best.t)}` : "Snapshot of generated data";
    const src = document.getElementById("src");
    if (src) src.textContent = window.__sourceLine;
  }

  async function boot() {
    main.innerHTML = `<div class="loading">Loading generated tables…</div>`;
    try {
      const res = await fetch(DATA_URL, { cache: "no-store" });
      if (!res.ok) throw new Error(res.status + " " + res.statusText);
      packet = await res.json();
      try {
        const m = await fetch(MANIFEST_URL, { cache: "no-store" });
        if (m.ok) manifest = await m.json();
      } catch (e) { manifest = null; }
      build(packet);
      render();
      sourceLine(packet);
    } catch (err) {
      main.innerHTML = `<div class="err"><b>The generated tables did not load.</b><p>${esc(err.message)}</p><p>Open this page from a static server so it can read the files next to it. From the study folder:</p><p><code>python3 -m http.server 8765</code></p><p>Then open <code>http://127.0.0.1:8765/dashboard/</code>. A file:// address cannot fetch the JSON.</p></div>`;
    }
  }
  boot();
})();
