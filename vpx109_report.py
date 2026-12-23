#!/usr/bin/env python3
"""VPX Migration Wizard: the scan report as a download, with the same table as the wizard's step 5.

``build_html`` takes the table rows the wizard shows (``_serialize_plan`` in the web UI, with their
``notes``: user action / fixed by app / info) and writes one self-contained page: summary cards,
search, filters and the same columns (Table, Size, ROM, PuP pack, Action, Table info, Missing).
``build_csv`` writes the same columns as CSV.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import csv
import html
import io
import json
from datetime import datetime
from typing import Any

CSS = """
:root { --bg:#0f131a; --card:#171d27; --card2:#121720; --border:#344158; --text:#f0f4f8; --muted:#aab7c9; --accent:#6cb6ff; }
* { box-sizing:border-box; }
body { margin:0; padding:20px; background:var(--bg); color:var(--text); font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
h1 { margin:0 0 2px; font-size:22px; } .muted { color:var(--muted); } .small { font-size:13px; }
h3 { margin:16px 0 8px; font-size:14px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color:var(--accent); }
code { background:#0b0f15; padding:1px 5px; border-radius:4px; font-size:13px; white-space:nowrap; }
.cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:8px; margin:12px 0; }
.card { border:1px solid var(--border); border-left:3px solid var(--accent); border-radius:8px; padding:8px 10px; background:var(--card); }
.card .num { font-size:20px; font-weight:700; } .card .lbl { font-size:12.5px; color:var(--muted); }
.row { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin:8px 0; }
input { background:var(--card2); color:var(--text); border:1px solid var(--border); border-radius:6px; padding:7px 9px; font:inherit; min-width:260px; }
.pill { background:#252f40; color:var(--text); border:1px solid var(--border); border-radius:20px; padding:3px 11px; font-size:13px; cursor:pointer; }
.pill.active { background:#1f6feb; border-color:#1f6feb; }
table { border-collapse:collapse; width:100%; }
th, td { text-align:left; padding:7px 8px; border-bottom:1px solid var(--border); vertical-align:top; font-size:13.5px; }
th { position:sticky; top:0; background:var(--card); }
tr.dim td { opacity:.6; }
.note { font-size:13px; padding:4px 7px; border-radius:5px; margin-bottom:4px; border:1px solid var(--border); white-space:normal; overflow-wrap:anywhere; }
.ntag { font-size:10px; font-weight:700; letter-spacing:.04em; padding:1px 5px; border-radius:3px; margin-right:6px; }
.n-user { border-color:rgba(248,81,73,.45); background:rgba(248,81,73,.10); } .n-user .ntag { background:rgba(248,81,73,.3); color:#ffa198; }
.n-fixed { border-color:rgba(63,185,80,.40); background:rgba(63,185,80,.10); } .n-fixed .ntag { background:rgba(63,185,80,.28); color:#7ee787; }
.n-info .ntag { background:rgba(88,166,255,.22); color:#8cc4ff; }
.n-miss { border-color:rgba(255,155,113,.35); background:rgba(255,155,113,.08); color:#ffb190; }
.chip { font-size:11px; font-weight:700; padding:1px 8px; border-radius:20px; color:#0d1117; background:#56d364; }
ul.files { margin:4px 0 0; padding-left:18px; } ul.files li { margin:2px 0; }
"""

JS = """
(() => {
  const rows = [...document.querySelectorAll('tbody tr')];
  let f = 'all';
  const q = document.getElementById('q');
  const apply = () => { const t = q.value.toLowerCase(); rows.forEach(r => {
    const tags = (r.dataset.tags || '').split(' ');
    r.style.display = (f === 'all' || tags.includes(f)) && (!t || r.dataset.search.includes(t)) ? '' : 'none'; }); };
  q.addEventListener('input', apply);
  document.querySelectorAll('.pill').forEach(p => p.addEventListener('click', () => {
    f = p.dataset.f; document.querySelectorAll('.pill').forEach(x => x.classList.toggle('active', x === p)); apply(); }));
})();
"""

_TAGS = {"user": ("n-user", "USER ACTION NEEDED"), "fixed": ("n-fixed", "FIXED BY APP"), "info": ("n-info", "INFO")}


def _notes(t: dict[str, Any], kinds: tuple[str, ...]) -> str:
    esc = html.escape
    out = []
    for kind in kinds:
        cls, tag = _TAGS[kind]
        for n in t.get("notes") or []:
            if n.get("kind") == kind:
                out.append(f'<div class="note {cls}" title="{esc(n.get("full", ""))}"><span class="ntag">{tag}</span>{esc(n.get("short", ""))}</div>')
    return "".join(out) or '<span class="muted">-</span>'


def build_html(tables: list[dict[str, Any]], summary: dict[str, Any] | None = None, title: str = "VPX Migration Wizard: scan report", version: str = "") -> str:
    esc = html.escape
    summary = summary or {}
    has = lambda t, tag: tag in (t.get("tags") or [])  # noqa: E731
    cnt = lambda tag: sum(1 for t in tables if has(t, tag))  # noqa: E731
    cards = [("Tables", len(tables)), ("User action needed", cnt("action-needed")), ("Missing ROM", cnt("missing-rom")),
             ("No backglass or PuP", cnt("missing-b2s")), ("Already migrated", cnt("migrated")), ("Errors", cnt("errors"))]
    filters = [("all", "All", len(tables)), ("pending", "Not migrated", cnt("pending")), ("migrated", "Migrated", cnt("migrated")),
               ("action-needed", "User action needed", cnt("action-needed")), ("missing-rom", "Missing ROM", cnt("missing-rom")),
               ("missing-b2s", "No backglass or PuP", cnt("missing-b2s")), ("errors", "Errors", cnt("errors"))]
    rows = []
    for t in sorted(tables, key=lambda x: str(x.get("stem", "")).casefold()):
        rom = (f'<code>{esc(t.get("rom", ""))}</code>' + (f'<div class="small muted">needs {esc(", ".join(t.get("parent_roms") or []))}</div>' if t.get("parent_roms") else "")) if t.get("rom") \
            else f'<span class="muted">{"no ROM (original / EM)" if t.get("rom_source") == "non-ROM (Original/EM)" else "none"}</span>'
        files = "".join(f'<li>{esc(tr.get("action", ""))} <code>{esc(tr.get("rel", ""))}</code>{(" " + esc(tr.get("size", ""))) if tr.get("size") else ""}</li>' for tr in t.get("transfers") or [])
        miss = "".join(f'<div class="note n-miss">{esc(m)}</div>' for m in t.get("missing") or []) or '<span class="muted">-</span>'
        search = " ".join(str(x) for x in (t.get("stem"), t.get("rom"), t.get("pup_pack")) if x).lower()
        rows.append(
            f'<tr class="{"dim" if t.get("migrated") else ""}" data-tags="{esc(" ".join(t.get("tags") or []))}" data-search="{esc(search)}">'
            f'<td><strong>{esc(t.get("stem", ""))}</strong>{" <span class=chip>migrated</span>" if t.get("migrated") else ""}'
            f'<details class="small"><summary>{len(t.get("transfers") or [])} files</summary><ul class="files">{files}</ul></details></td>'
            f'<td>{esc(t.get("size", ""))}</td><td>{rom}</td>'
            f'<td>{("<code>" + esc(t["pup_pack"]) + "</code>") if t.get("pup_pack") else "<span class=muted>-</span>"}</td>'
            f'<td>{_notes(t, ("user", "fixed"))}</td><td>{_notes(t, ("info",))}</td><td>{miss}</td></tr>'
        )
    made = datetime.now().strftime("%Y-%m-%d %H:%M")
    where = summary.get("dest_tables") or ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><style>{CSS}</style></head><body>
<h1>{esc(title)}</h1>
<div class="muted small">{esc(made)}{(" &middot; " + esc(str(summary.get("mode_label", "")))) if summary.get("mode_label") else ""}{(" into <code>" + esc(where) + "</code>") if where else ""}{(" &middot; wizard v" + esc(version)) if version else ""}</div>
<div class="cards">{"".join(f'<div class="card"><div class="num">{esc(str(v))}</div><div class="lbl">{esc(l)}</div></div>' for l, v in cards)}</div>
<div class="row"><input id="q" type="search" placeholder="Search table, ROM or PuP pack"></div>
<div class="row">{"".join(f'<button class="pill{" active" if k == "all" else ""}" data-f="{k}">{esc(l)} ({n})</button>' for k, l, n in filters)}</div>
<h3>Tables</h3>
<table><thead><tr><th>Table</th><th>Size</th><th>ROM</th><th>PuP pack</th><th>Action</th><th>Table info</th><th>Missing</th></tr></thead>
<tbody>{"".join(rows) or '<tr><td colspan="7" class="muted">No tables.</td></tr>'}</tbody></table>
<p class="small muted">USER ACTION NEEDED: something you have to do or check. FIXED BY APP: handled by the wizard during the migration. Hover over a line for the full note.</p>
<script>{JS}</script></body></html>"""


def build_csv(tables: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Table", "Size", "ROM", "PuP pack", "Migrated", "User action needed", "Fixed by app", "Table info", "Missing", "Files"])
    for t in sorted(tables, key=lambda x: str(x.get("stem", "")).casefold()):
        n = t.get("notes") or []
        pick = lambda k: " | ".join(x.get("short", "") for x in n if x.get("kind") == k)  # noqa: E731
        w.writerow([t.get("stem", ""), t.get("size", ""), t.get("rom", ""), t.get("pup_pack", ""), "yes" if t.get("migrated") else "",
                    pick("user"), pick("fixed"), pick("info"), " | ".join(t.get("missing") or []), t.get("transfer_count", "")])
    return buf.getvalue().encode("utf-8-sig")


def self_test(core: Any = None) -> None:
    t = [{"stem": "B <x>", "size": "4 KB", "rom": "afm", "parent_roms": [], "pup_pack": "", "migrated": False, "tags": ["pending", "action-needed"],
          "notes": [{"kind": "user", "short": "Do it", "full": "Do it now"}, {"kind": "fixed", "short": "Done", "full": "d"}, {"kind": "info", "short": "FYI", "full": "f"}],
          "missing": ["ROM zip x"], "transfers": [{"action": "COPY", "rel": "B.vpx", "size": "4 KB"}], "transfer_count": 1},
         {"stem": "A", "size": "1 KB", "rom": "", "rom_source": "non-ROM (Original/EM)", "migrated": True, "tags": ["migrated"], "notes": [], "missing": [], "transfers": []}]
    h = build_html(t, {"dest_tables": "C:\\VPX\\Tables", "mode_label": "hardlink"}, version="2026.1.1.1")
    assert "USER ACTION NEEDED" in h and "FIXED BY APP" in h and "B &lt;x&gt;" in h and "<script>" in h and h.index(">A<") < h.index("B &lt;x&gt;")
    assert "no ROM (original / EM)" in h and "User action needed (1)" in h and "C:\\VPX\\Tables" in h
    c = build_csv(t).decode("utf-8-sig").splitlines()
    assert c[0].startswith("Table,Size") and c[1].startswith("A,") and "Do it" in c[2] and "Done" in c[2]
    print("vpx109_report self-test passed")


if __name__ == "__main__":
    self_test()
