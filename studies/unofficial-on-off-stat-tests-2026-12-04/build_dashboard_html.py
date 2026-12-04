#!/usr/bin/env python3
"""Write one self-contained dashboard HTML file from the generated tables.

Reads data/dashboard_data.json and packet_manifest.json, inlines
dashboard_src/dash.css and dashboard_src/app.js, and writes dashboard.html.
The source tables are not modified. official_settlement is copied through
as stored. Re-run this after those data files are regenerated.

    python3 build_dashboard_html.py
"""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
DATA_JSON = HERE / "data" / "dashboard_data.json"
MANIFEST = HERE / "packet_manifest.json"
CSS = HERE / "dashboard_src" / "dash.css"
JS = HERE / "dashboard_src" / "app.js"
OUT = HERE / "dashboard.html"


def embed_json(value) -> str:
    raw = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    return raw.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def snapshot_line() -> str:
    """Same preference as the previous page: test CSV mtimes outrank the JSON bundle."""
    data = HERE / "data"
    best = None
    for path in sorted(data.iterdir()):
        if path.name == "per_case_accuracy_tokens.csv":
            continue
        if path.suffix == ".csv":
            rank = 1
        elif path.name == "dashboard_data.json":
            rank = 0
        else:
            continue
        mtime = path.stat().st_mtime
        if best is None or rank > best[0] or (rank == best[0] and mtime > best[1]):
            best = (rank, mtime)
    if best is None:
        return "Snapshot of generated data"
    when = datetime.fromtimestamp(best[1], tz=timezone.utc).astimezone(ZoneInfo("Asia/Hong_Kong"))
    return "Snapshot of generated data, " + when.strftime("%-d %b %Y %H:%M HKT")


def manifest_for_page(raw: dict) -> dict:
    files = []
    for item in raw.get("files") or []:
        files.append({
            "path": item.get("path"),
            "bytes": item.get("bytes"),
            "sha256": item.get("sha256"),
        })
    out = {"files": files}
    if "official_settlement" in raw:
        out["official_settlement"] = raw["official_settlement"]
    return out


SHELL = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Official results of these completed flies</title>
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' rx='2' fill='%231f1e1b'/%3E%3C/svg%3E">
  <style>
/*__CSS__*/
  </style>
</head>
<body>
<div class="app" id="app">
  <div class="banner">
    <div class="brow">
      <div class="tags">
        <span class="tag">OFFICIAL RESULTS OF THESE FLIES</span>
        <span class="tag">NOT OEP v1.1 SETTLEMENT</span>
        <span class="tag">NOT READY</span>
      </div>
      <span class="src" id="src">/*__SNAPSHOT__*/</span>
    </div>
    <div class="txt">Official results of these completed flies. This study is not Official Evaluation Protocol v1.1; official_settlement remains false. Not a published paper.</div>
  </div>
  <div class="shell">
    <aside class="rail">
      <div class="brand">
        <div class="k">Personal study<br>not a product</div>
        <div class="t">Official results<br>of these completed flies</div>
      </div>
      <div class="navscroll">
        <div class="grp">Explore</div>
        <button class="nav on" type="button" data-view="overview"><svg viewBox="0 0 16 16"><rect x="2" y="2" width="5" height="5"/><rect x="9" y="2" width="5" height="5"/><rect x="2" y="9" width="5" height="5"/><rect x="9" y="9" width="5" height="5"/></svg><span class="lbl">Overview</span></button>
        <button class="nav" type="button" data-view="accuracy"><svg viewBox="0 0 16 16"><path d="M2 13h12M4 13V8M8 13V4M12 13V6"/></svg><span class="lbl">Accuracy · pairwise</span></button>
        <button class="nav" type="button" data-view="tokens"><svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="6"/><path d="M8 4.5V8l2.5 1.5"/></svg><span class="lbl">Token saving · pairwise</span></button>
        <div class="grp">Special analyses</div>
        <button class="nav" type="button" data-view="s15"><svg viewBox="0 0 16 16"><path d="M2 12l4-4 3 3 5-6"/><path d="M2 3v10"/></svg><span class="lbl">S vs 15% reduction</span></button>
        <button class="nav" type="button" data-view="xfire"><svg viewBox="0 0 16 16"><path d="M3 4h10M3 8h6M3 12h8"/></svg><span class="lbl">S vs X when X fired</span></button>
        <button class="nav" type="button" data-view="indep"><svg viewBox="0 0 16 16"><rect x="2" y="2" width="5" height="12"/><rect x="9" y="2" width="5" height="12"/></svg><span class="lbl">S and X in SX</span></button>
        <div class="grp">Reference</div>
        <button class="nav" type="button" data-view="methods"><svg viewBox="0 0 16 16"><ellipse cx="8" cy="4" rx="5.5" ry="2"/><path d="M2.5 4v8c0 1.1 2.5 2 5.5 2s5.5-.9 5.5-2V4"/></svg><span class="lbl">Data &amp; methods</span></button>
      </div>
      <div class="foot">
        <b>U</b> unmodified tools<br>
        <b>S</b> edits one tool at a time<br>
        <b>X</b> appends ≤ 1 contrast cue<br>
        <b>SX</b> S, then that cue<br>
        <span style="display:block;margin-top:6px">Times in HKT</span>
        <span style="display:block;margin-top:6px">Not OEP v1.1 settlement<br>Not READY</span>
      </div>
    </aside>
    <div class="main" id="main"></div>
  </div>
</div>
<div id="pop" class="pop" hidden></div>
<script type="application/json" id="packet">/*__PACKET__*/</script>
<script type="application/json" id="manifest">/*__MANIFEST__*/</script>
<script>
/*__JS__*/
</script>
</body>
</html>
"""


def main() -> None:
    packet = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    css = CSS.read_text(encoding="utf-8")
    js = JS.read_text(encoding="utf-8")
    if "fetch(" in js:
        raise SystemExit("dashboard_src/app.js still fetches a sidecar file")
    page = SHELL
    page = page.replace("/*__CSS__*/", css)
    page = page.replace("/*__SNAPSHOT__*/", html.escape(snapshot_line()))
    page = page.replace("/*__PACKET__*/", embed_json(packet))
    page = page.replace("/*__MANIFEST__*/", embed_json(manifest_for_page(manifest)))
    page = page.replace("/*__JS__*/", js)
    if page.count("/*__") :
        raise SystemExit("a template marker was left in the page")
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
