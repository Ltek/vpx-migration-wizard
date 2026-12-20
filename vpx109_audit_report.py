"""Audit report: every table's VPX 10.9 ``-Audit`` findings grouped by cause, for the user to review.

The audit counts thousands of "errors" and "warnings", but almost all of them are about how sounds
and images are stored.  This report sorts them the way a person would: what to check first (likely
to fail or misbehave), what may stutter, and what is safe to ignore on a cabinet, naming the tables
in each group.  ``build_report`` returns the same report as Markdown and as HTML.
"""

from __future__ import annotations

import html
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import vpx109_audit as aud

TOP = 10  # longest lists of "the largest" / "the most"


# --------------------------------------------------------------------------- what each finding means

# (id, title, what it means / what to do, pattern; group 1 = the name to list, if any)
CHECK: list[tuple[str, str, str, re.Pattern[str]]] = [
    ("empty", "Tables that loaded empty",
     "No images or sounds were found in the file. The .vpx in the 10.9 folder is probably damaged or not a full table file. "
     "Compare its size with the 10.8 file, and download the table again if the 10.8 one is the same.",
     re.compile(r"Total image size:\s*0 B in VPX file", re.I)),
    ("load", "Errors while loading",
     "VPX reported a problem reading the file, for example a checksum (hash) mismatch. Check the file as above.",
     re.compile(r"\bERROR\b.*?((?:Table )?hash mismatch|could not.*|failed.*|corrupt.*)", re.I)),
    ("dup", "Script errors: duplicate declarations",
     "The script defines the same name twice. VBScript is the same Windows engine in 10.8 and 10.9, so a table that played in 10.8 "
     "will most likely start in 10.9 too. Only the last definition is used, which can hide a bug (often a sound or physics helper "
     "pasted in twice). Check these if one plays oddly; the line numbers are in the log.",
     re.compile(r"Duplicate declaration of '(.+?)' in script", re.I)),
    ("sound", "Sounds that cannot be played",
     "These sounds are damaged or in a format VPX 10.9 can't decode; they will be silent.",
     re.compile(r"sound '(.+)' could not be decoded", re.I)),
    ("videocap", "Old video-capture flasher API (VideoCap)",
     "Replaced by plugins; it may stop working in a later VPX.",
     re.compile(r"Flasher '(.+)' uses the deprecated 'VideoCap' API", re.I)),
    ("neglight", "Lights with a negative intensity",
     "The light may show wrong or not at all.",
     re.compile(r"Light '(.+)' has a negative intensity", re.I)),
    ("vpminit", "VPinMAME used without vpmInit",
     "Pause, resume and exit may misbehave, and physical outputs (DOF) are not supported.",
     re.compile(r"vpmInit is not called", re.I)),
    ("static", "Primitives marked static but changed by the script",
     "They won't move or change in 10.9.",
     re.compile(r"Primitive '(.+)' seems to be referenced from the script while it is marked as static", re.I)),
    ("cabbackdrop", "Cabinet backdrop image missing",
     "The table's own cabinet backdrop renders black.",
     re.compile(r"Cabinet backdrop image '(.+)' is not present", re.I)),
]
EXECUTE_RE = re.compile(r"'Execute' command", re.I)
TIMER_RE = re.compile(r"timer with a very short period", re.I)
GPU_RE = re.compile(r"Total image size:.*?at least ([\d.]+)\s*(B|KiB|MiB|GiB) in GPU memory", re.I)
# safe to ignore on a cabinet: (id, title, why)
INFO: list[tuple[str, str, str, re.Pattern[str]]] = [
    ("stereo", "Stereo sounds used as table sounds",
     "VPX 10.9 can't place a stereo sound on the playfield, so it plays without position. Not a failure.",
     re.compile(r"has multiple channels \(not mono\)", re.I)),
    ("storage", "Sounds not stored as Ogg Opus, images not stored as WebP",
     "Only file size.", re.compile(r"is not stored in the .* format|is stored in the .* format instead of", re.I)),
    ("gpucompress", "Images that can't be GPU-compressed",
     "Their size is not a multiple of 4: a little more GPU memory.", re.compile(r"can not be GPU compressed", re.I)),
    ("vr", "Ball spherical mapping, translucency on opaque primitives, Textbox used as DMD",
     "Only looks different in VR or stereo, or slightly less sharp.",
     re.compile(r"legacy 'spherical mapping'|uses translucency .* fully opaque|legacy Textbox .* DMD rendering", re.I)),
    ("desktop", "Full Single Screen or Desktop backdrop missing",
     "Only matters in desktop modes, not in cabinet mode.", re.compile(r"(Full Single Screen|Desktop) backdrop image .* not present", re.I)),
]
_BYTES = {"b": 1 / 2**30, "kib": 1 / 2**20, "mib": 1 / 2**10, "gib": 1.0}


# --------------------------------------------------------------------------- reading the logs


def _lines(record: dict[str, Any]) -> tuple[list[str], list[str]]:
    """``(lines before the audit block, audit lines)`` from the table's log, or from the saved findings."""

    log = Path(str(record.get("log") or "")) if record.get("log") else None
    if log is not None and log.is_file():
        try:
            text = log.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            text = []
        start = next((i for i, ln in enumerate(text) if aud.MARKER_RE.search(ln)), None)
        if start is not None:
            return text[:start], [ln.strip() for ln in text[start + 1 :] if ln.strip()]
    found = [re.sub(r"^\[(check|stutter)\]\s*", "", str(f)) for f in record.get("findings") or []]
    return ["ERROR " + f[len("Loading: "):] for f in found if f.startswith("Loading: ")], [f for f in found if not f.startswith("Loading: ")]


def _table(record: dict[str, Any]) -> dict[str, Any]:
    """What one table's audit says, by group."""

    before, block = _lines(record)
    out: dict[str, Any] = {"check": {}, "other": [], "execute": False, "timers": 0, "gpu_gib": 0.0, "info": {}}
    for ln in before:
        m = CHECK[1][3].search(ln)
        if m:
            out["check"].setdefault("load", []).append(m.group(1).strip())
    for ln in block:
        if re.search(r"\bClosing VPX\b", ln) or aud.CLEAN_RE.search(ln):
            continue
        if (m := GPU_RE.search(ln)):
            out["gpu_gib"] = max(out["gpu_gib"], float(m.group(1)) * _BYTES[m.group(2).casefold()])
            if CHECK[0][3].search(ln):
                out["check"].setdefault("empty", [])
            continue
        if EXECUTE_RE.search(ln):
            out["execute"] = True
            continue
        if TIMER_RE.search(ln):
            out["timers"] += 1
            continue
        hit = False
        for cid, _t, _w, rx in CHECK[2:]:
            if (m := rx.search(ln)):
                names = out["check"].setdefault(cid, [])
                if m.groups() and m.group(1) and m.group(1) not in names:
                    names.append(m.group(1))
                hit = True
                break
        if hit:
            continue
        for iid, _t, _w, rx in INFO:
            if rx.search(ln):
                out["info"][iid] = out["info"].get(iid, 0) + 1
                hit = True
                break
        if not hit and aud.finding_kind(ln) == "problem":
            out["other"].append(re.sub(r"^\W*(Error|Warning)\s*:\s*", "", ln))
    return out


# --------------------------------------------------------------------------- the report


def build_report(tables: dict[str, Any], *, version: str = "") -> dict[str, Any]:
    """``{'markdown', 'html', 'counts'}`` for the status file's ``tables``."""

    per: dict[str, dict[str, Any]] = {}
    status: dict[str, list[str]] = {"failed": [], "timeout": [], "not audited": []}
    builds: set[str] = set()
    for stem in sorted(tables, key=str.casefold):
        rec = aud.reclassify((tables.get(stem) or {}).get("audit")) or {}
        st = rec.get("status") or "not audited"
        if st != "ok":
            status.setdefault(st, []).append(stem)
            continue
        if rec.get("vpx_build") or rec.get("vpx_version"):
            builds.add(str(rec.get("vpx_build") or rec.get("vpx_version")))
        per[stem] = _table(rec)

    audited = len(per)
    to_check = sorted(s for s, t in per.items() if t["check"] or t["other"])
    stutter = sorted(s for s, t in per.items() if s not in to_check and (t["execute"] or t["timers"] or t["gpu_gib"] >= 4))
    clean = audited - len(to_check) - len(stutter)
    counts = {"audited": audited, "to_check": len(to_check), "may_stutter": len(stutter), "fine": clean,
              **{k.replace(" ", "_"): len(v) for k, v in status.items()}}

    md: list[str] = []
    h: list[str] = []
    e = html.escape

    def head(level: int, text: str) -> None:
        md.extend(["#" * level + " " + text, ""])
        h.append(f"<h{level + 1}>{e(text)}</h{level + 1}>")

    def para(text: str) -> None:
        md.extend([text, ""])
        h.append(f"<p>{e(text)}</p>")

    def bullets(items: list[tuple[str, str]]) -> None:  # (bold part, rest)
        for b, rest in items:
            md.append(f"- **{b}**{': ' + rest if rest else ''}")
        md.append("")
        h.append("<ul>" + "".join(f"<li><strong>{e(b)}</strong>{': ' + e(rest) if rest else ''}</li>" for b, rest in items) + "</ul>")

    when = datetime.now().strftime("%Y-%m-%d %H:%M")
    head(1, f"VPX 10.9 audit report: {audited} table{'' if audited == 1 else 's'}")
    para(f"Made by VPX Migration Wizard {version} on {when}" + (f", from audits run with VPX {', '.join(sorted(builds))}" if builds else "") + ".")
    para(f"{len(to_check)} to check first, {len(stutter)} may stutter, {clean} with nothing that matters on a cabinet. "
         "VPX's own error and warning counts are much higher, but almost all of them are about how sounds and images are stored, "
         "not about whether a table works.")
    not_done = [(k, v) for k, v in status.items() if v]
    if not_done:
        bullets([(f"{k.capitalize()} ({len(v)})", ", ".join(v)) for k, v in not_done])

    head(2, "1. Check first: likely to fail or misbehave")
    any_check = False
    for cid, title, why, _rx in CHECK:
        rows = [(s, ", ".join(per[s]["check"][cid])) for s in to_check if cid in per[s]["check"]]
        if not rows:
            continue
        any_check = True
        head(3, f"{title} ({len(rows)})")
        para(why)
        bullets(rows)
    other = [(s, "; ".join(dict.fromkeys(per[s]["other"]))[:400]) for s in to_check if per[s]["other"]]
    if other:
        any_check = True
        head(3, f"Other errors and warnings ({len(other)})")
        para("Findings the wizard does not know yet. Read them in the table's log.")
        bullets(other)
    if not any_check:
        para("Nothing. No table has a finding that is likely to break it.")

    head(2, "2. May stutter")
    rows2: list[tuple[str, str]] = []
    ex = sorted((s for s, t in per.items() if t["execute"]), key=str.casefold)
    if ex:
        rows2.append((f"'Execute' in the script ({len(ex)} tables)", "triggers Windows security checks during play. " + ", ".join(ex)))
    tm = sorted(((s, t["timers"]) for s, t in per.items() if t["timers"]), key=lambda x: (-x[1], x[0].casefold()))
    if tm:
        rows2.append((f"Timers faster than 60 FPS ({len(tm)} tables)",
                      "can cause stutters and turn off frame pacing. Most timers: " + ", ".join(f"{s} ({n})" for s, n in tm[:TOP])))
    gp = sorted(((s, t["gpu_gib"]) for s, t in per.items() if t["gpu_gib"] >= 1), key=lambda x: (-x[1], x[0].casefold()))
    if gp:
        rows2.append((f"GPU memory ({len(gp)} tables need 1 GiB or more)",
                      "the largest: " + ", ".join(f"{s} ({g:.1f} GiB)" for s, g in gp[:TOP])
                      + ". Fine on a graphics card with 8 GB or more; on smaller cards these may load slowly or stutter."))
    if rows2:
        bullets(rows2)
    else:
        para("Nothing.")

    head(2, "3. Safe to ignore on a cabinet")
    rows3 = []
    for iid, title, why, _rx in INFO:
        n = sum(t["info"].get(iid, 0) for t in per.values())
        k = sum(1 for t in per.values() if t["info"].get(iid))
        if n:
            rows3.append((title, f"{n:,} line{'' if n == 1 else 's'} in {k} table{'' if k == 1 else 's'}. {why}"))
    if rows3:
        bullets(rows3)
    else:
        para("Nothing.")
    para("The audit loads each table without playing it. It does not test ROMs, backglasses, PuP packs, DOF or screen positions: "
         "play the tables to check those.")

    body = "".join(h)
    return {"markdown": "\n".join(md).rstrip() + "\n", "html": body, "page": _page(body), "counts": counts}


STYLE = (
    ":root{color-scheme:dark}body{background:#0f131a;color:#f0f4f8;font:15px/1.55 'Segoe UI',system-ui,sans-serif;"
    "max-width:1000px;margin:0 auto;padding:0 20px 40px}h2{font-size:1.6em;margin:24px 0 6px}"
    "h3{font-size:1.2em;margin:28px 0 6px;padding-bottom:4px;border-bottom:1px solid #344158}"
    "h4{font-size:1.02em;margin:18px 0 4px;color:#f0c14b}p{margin:6px 0}ul{margin:4px 0;padding-left:22px}li{margin:3px 0}"
    "strong{color:#fff}.bar{position:sticky;top:0;background:#171d27;border-bottom:1px solid #344158;margin:0 -20px;"
    "padding:10px 20px;display:flex;gap:10px;align-items:center}.bar .t{font-weight:600;flex:1}"
    ".bar a{color:#56d364;border:1px solid #56d364;border-radius:6px;padding:6px 14px;text-decoration:none;font-weight:600}"
    ".bar a:hover{background:#1a7f37;color:#fff}@media print{.bar{display:none}body{background:#fff;color:#000}strong{color:#000}h4{color:#7a5b00}}"
)


def _page(body: str, bar: str = "") -> str:
    return ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>VPX 10.9 audit report</title><style>{STYLE}</style></head><body>{bar}{body}</body></html>")


def view_page(report: dict[str, Any]) -> str:
    """The report as a page of its own (View Audit), with a Download button at the top."""

    bar = ('<div class="bar"><span class="t">VPX 10.9 audit report</span>'
           '<a href="/api/guide/audit-report.html" download>Download report</a></div>')
    if not report["counts"]["audited"]:
        return _page("<h2>No audits yet</h2><p>Audit some tables in the wizard first (Audit all tables, or Audit on a table).</p>")
    return _page(report["html"], bar)


# --------------------------------------------------------------------------- self test


def self_test() -> None:
    import tempfile

    def log(lines: list[str], before: list[str] | None = None) -> str:
        return "\n".join(["[1] [info] Starting VPX - v10.9.0 Beta (Rev. 7328, BGFX 64-bit)", *(before or []), "[2] [info] Table audit:",
                          *[". " + x for x in lines], "[3] [info] Closing VPX"])

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        logs = {
            "Black Knight 2000": log(["Total image size: 0 B in VPX file, at least 0 B in GPU memory when played", "Total sound size: 0 B"],
                                     ["[1] [ERROR] Table hash mismatch"]),
            "Cirqus Voltaire": log(["Error: Duplicate declaration of 'vol' in script at line 10", "Error: Duplicate declaration of 'pitch' in script at line 20",
                                    "Error: Duplicate declaration of 'vol' in script at line 30",
                                    "Error: sound 'BottomJet' is used for playfield physical sound but has multiple channels (not mono)."]),
            "Scarface": log(["Error: sound 'drums2' could not be decoded (invalid or unsupported file)",
                             "Warning: Scripts seems to use the 'Execute' command. This command triggers computer security checks and will likely cause stutters during play."]),
            "Spooky": log(["Total image size: 900 MiB in VPX file, at least 6.9 GiB in GPU memory when played",
                           *["Warning: Part 't' uses a timer with a very short period of 1ms, below a 60FPS framerate."] * 3,
                           "sound 'x' is not stored in the 'Ogg Opus' format, which is much more compact"]),
            "Quiet": log(["Total image size: 24 MiB in VPX file, at least 245.8 MiB in GPU memory when played", "No issue identified."]),
            "Odd": log(["Warning: Something new nobody has seen"]),
            "Pappy": log(["Warning: Primitive 'gate' seems to be referenced from the script while it is marked as static (most properties)"]),
        }
        tables: dict[str, Any] = {}
        for stem, text in logs.items():
            p = base / f"{stem}.log"
            p.write_text(text, encoding="utf-8")
            tables[stem] = {"audit": {"status": "ok", "log": str(p), "problem": 1, "vpx_build": "10.9.0 Beta Rev. 7328"}}
        tables["Slow"] = {"audit": {"status": "timeout"}}
        tables["New"] = {}
        r = build_report(tables, version="2026.12.20.36")
        md = r["markdown"]
        c = r["counts"]
        assert c["audited"] == 7 and c["to_check"] == 5 and c["may_stutter"] == 1 and c["fine"] == 1, c
        assert c["timeout"] == 1 and c["not_audited"] == 1
        assert "### Tables that loaded empty (1)" in md and "- **Black Knight 2000**" in md
        assert "### Errors while loading (1)" in md and "Table hash mismatch" in md
        assert "- **Cirqus Voltaire**: vol, pitch" in md, md  # each name once, in log order
        assert "- **Scarface**: drums2" in md and "'Execute' in the script (1 tables)" in md
        assert "Spooky (3)" in md and "Spooky (6.9 GiB)" in md
        assert "- **Odd**: Something new nobody has seen" in md
        assert "- **Pappy**: gate" in md
        assert "1 line in 1 table. VPX 10.9 can't place a stereo sound" in md
        assert "Timeout (1)" in md and "Not audited (1)" in md and "VPX 10.9.0 Beta Rev. 7328" in md
        assert "<h4>Tables that loaded empty (1)</h4>" in r["html"] and "<script" not in r["html"]
        v = view_page(r)
        assert 'href="/api/guide/audit-report.html" download' in v and "<script" not in v and r["html"] in v
        assert "Download report" not in r["page"], "the saved file has no button that only works inside the wizard"
        assert "No audits yet" in view_page(build_report({}))
        # names are escaped in HTML
        (base / "x.log").write_text(log(["Error: Duplicate declaration of '<b>' in script at line 1"]), encoding="utf-8")
        r2 = build_report({"<T>": {"audit": {"status": "ok", "log": str(base / "x.log"), "problem": 1}}})
        assert "&lt;T&gt;" in r2["html"] and "<b>" not in r2["html"]
        # a record whose log is gone: the saved findings are used
        r3 = build_report({"Gone": {"audit": {"status": "ok", "log": str(base / "missing.log"), "problem": 1,
                                              "findings": ["[check] Error: sound 'a' could not be decoded (invalid)", "[check] Loading: Table hash mismatch"]}}})
        assert "- **Gone**: a" in r3["markdown"] and "Errors while loading (1)" in r3["markdown"]
        assert "Nothing. No table" in build_report({})["markdown"]
    print("vpx109_audit_report self-test passed")


if __name__ == "__main__":
    self_test()
