"""ScoreView layouts (.nix): review every table's Nixie layout files the way VPX 10.9 reads them, and repair
what can be repaired safely.

VPX 10.9's Nixie plugin draws the DMD / score displays from a ``.nix`` layout.  For a table it loads
``<table>.nix``, then ``<table folder>.nix``, beside the table, then the layouts of the
``[Plugin.Nixie] LayoutFolder`` setting, then its built-in ones (``NixiePlugin.cpp``).  The reader
(``NixieLayoutFile.cpp``) drops the whole file on the first error, with no message on screen, and the
next layout source is used: a broken or misnamed file just looks like "my layout is ignored".

``check_text`` is a line-by-line port of that reader (VPX 10.9.0 Beta 2, Rev. 7328), so a file it
accepts is a file VPX accepts.  On top it notes what loads but shows nothing: a picture or glass image
that is not there, a segment display without a source.

Repairs (``repair``), each after a dated backup or without touching the original:
- ``copy-name``: a ``.nix`` named after neither the table nor its folder is never loaded; it is copied
  to ``<table>.nix`` (the original stays).
- ``b2s-fullscreen``: a table whose B2S backglass draws the DMD screen itself (``Priority.B2S`` above
  Nixie in its ``<table>.ini``) shows that art squeezed into the small ScoreView window of a FullDMD
  cabinet; its ``<table>.ini`` gets ``ScoreViewFullScreen = 1`` so it fills the DMD screen.
"""

from __future__ import annotations

import configparser
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

TARGETS = {"Backglass", "ScoreView", "Topper"}
# as VPX's plugins/nixie/NixieLayoutFile.cpp reads them. "Auto" (the default) and "Colorized" came for a DMD in VPX
# commit ed18c2d4d (2026-12-19), in every 10.9 build from 7447 on; an older build drops a .nix that uses them
DMD_STYLES = {"Auto", "Neon Plasma", "Red LED", "Green LED", "Yellow LED", "Generic Plasma", "Generic LED", "Colorized"}
SCREEN_STYLES = {"LCD", "CRT"}
SEG_STYLES = {"Auto", "Neon Plasma", "Blue VFD", "Green VFD", "Red LED", "Green LED", "Yellow LED", "Generic Plasma", "Generic LED"}
SEG_TYPES = {"Atari", "Bally", "Gottlieb", "Williams"}
SEG_MAX = 32  # CTLPI_SEG_MAX_DISP_ELEMENTS
WS = " \t\r"


def _float(v: str) -> float | None:
    """``std::stof``: a leading number is enough ("12px" is 12)."""

    v = v.lstrip(WS)
    for i in range(len(v), 0, -1):
        try:
            return float(v[:i])
        except ValueError:
            continue
    return None


def _int(v: str) -> int | None:
    f = _float(v)
    return int(f) if f is not None else None


def _array(v: str) -> list[float]:
    """``parseArray``: ``[a, b, ...]``; empty when malformed."""

    p1 = v.find("[")
    if p1 < 0:
        return []
    out: list[float] = []
    while True:
        cands = [i for i in (v.find("]", p1 + 1), v.find(",", p1 + 1), v.find("\n", p1 + 1)) if i >= 0]
        if not cands:
            return []
        p2 = min(cands)
        if v[p2] == "\n":
            return []
        f = _float(v[p1 + 1 : p2])
        if f is None:
            return []
        out.append(f)
        if v[p2] == "]":
            return out
        p1 = p2


def check_text(text: str) -> dict[str, Any]:
    """``{ok, error, line, layouts}`` the way VPX 10.9 reads a .nix: on the first error VPX drops the file.

    ``layouts``: ``[{target, width, height, visuals: [{type, line, src, image, glass, size, n}]}]``.
    """

    layouts: list[dict[str, Any]] = []
    layout: dict[str, Any] | None = None
    visual: dict[str, Any] | None = None

    def fail(msg: str, line: int = 0) -> dict[str, Any]:
        return {"ok": False, "error": msg, "line": line, "layouts": layouts}

    def end_layout() -> str:
        assert layout is not None
        if not layout["visuals"]:
            return "Layout section without visuals"
        for vis in layout["visuals"]:
            pad = vis.get("pad")
            if pad and any(pad):
                if vis.get("w", 0) - pad[0] - pad[2] <= 0 or vis.get("h", 0) - pad[1] - pad[3] <= 0:
                    return "Pad leaves no display area"
            t = vis["type"]
            if t in ("DMD", "Screen") and not vis.get("size"):
                return f"{'DMD' if t == 'DMD' else 'Screen'} display needs Size to be defined"
            if t == "SegDisplay":
                n = vis.get("n", -1)
                if n == -1:
                    n = len(vis.get("xpos") or [])
                if n == 0:
                    return "Segment display needs at least one of XPos/NElements to be defined"
                vis["n"] = n
            if t == "Picture" and not vis.get("image"):
                return "Picture visual needs Image to be defined"
        layouts.append(layout)
        return ""

    indent_size = 0
    expected = 0
    for idx, raw in enumerate(text.split("\n"), start=1):
        line = raw.rstrip(WS)
        if not line:
            continue
        after = len(line) - len(line.lstrip(WS))
        if indent_size == 0 and after != 0:
            indent_size = after
        if indent_size and after % indent_size:
            return fail(f"Invalid indentation at line {idx}", idx)
        indent = after // indent_size if indent_size else 0
        if indent > expected:
            return fail(f"Invalid indentation ({indent} while expecting {expected} at line {idx})", idx)
        if indent < expected:
            if indent <= 2:
                visual = None
            expected = indent
        if line[after] == "#":
            continue
        if indent == 0 and line[after] == "-":
            if layout is not None and not layout.get("_pre") and (err := end_layout()):
                return fail(err, idx)
            target = line[after + 1 :].lstrip(WS)
            if target not in TARGETS:
                return fail(f"Unknown target display '{target}' at line {idx}", idx)
            layout = {"target": target, "width": None, "height": None, "visuals": [], "line": idx}
            visual = None
            expected = 1
            continue
        colon = line.find(":")
        if colon < 0:
            return fail(f"Field is missing ':' separator at line {idx}", idx)
        if colon == after:
            return fail(f"Field is missing a key before ':' separator at line {idx}", idx)
        key = line[after:colon]
        value = line[colon + 1 :].lstrip(WS)

        def bad() -> dict[str, Any]:
            return fail(f"Invalid field '{key}: {value}' at line {idx}", idx)

        if layout is None:
            # VPX keeps fields before the first section on a default layout; they are only an error when
            # they are malformed, and the file then has no section at the end
            layout_fields: dict[str, Any] = {"target": "", "width": None, "height": None, "visuals": [], "line": idx}
            layout = layout_fields
            layout["_pre"] = True
        if key in ("Width", "Height"):
            f = _float(value)
            if not (indent == 1 and f is not None and f >= 1):
                return bad()
            layout[key.lower()] = f
        elif key == "Fit":
            if not (indent == 1 and value == "Contain"):
                return bad()
        if key == "Visuals":
            if indent != 1:
                return bad()
            expected = 2
        elif key in ("- DMD", "- Screen", "- SegDisplay", "- Picture"):
            if indent != 2:
                return bad()
            expected = indent + 1
            t = key[2:]
            visual = {"type": t, "line": idx, "src": "ctrl://default/display" if t in ("DMD", "Screen") else "", "n": -1}
            layout["visuals"].append(visual)
        elif key == "Rect":
            r = _array(value)
            if not (indent == 3 and visual is not None and len(r) == 4):
                return bad()
            visual.update({"x": r[0], "y": r[1], "w": r[2], "h": r[3]})
        elif key == "Pad":
            r = _array(value)
            if not (indent == 3 and visual is not None and len(r) == 4 and all(v >= 0 for v in r)):
                return bad()
            visual["pad"] = r
        elif key == "Style":
            if not (indent == 3 and visual is not None):
                return bad()
            ok = {"DMD": DMD_STYLES, "Screen": SCREEN_STYLES, "SegDisplay": SEG_STYLES}.get(visual["type"])
            if ok is not None and value not in ok:
                return bad()
        elif key == "Src":
            if not (indent == 3 and visual is not None and visual["type"] != "Picture"):
                return bad()
            visual["src"] = value
        elif key == "Size":
            r = _array(value)
            if not (indent == 3 and visual is not None and visual["type"] in ("DMD", "Screen") and len(r) == 2):
                return bad()
            visual["size"] = [int(r[0]), int(r[1])]
        elif key == "Type":
            if not (indent == 3 and visual is not None and visual["type"] == "SegDisplay" and value in SEG_TYPES):
                return bad()
        elif key == "XPos":
            if not (indent == 3 and visual is not None and visual["type"] == "SegDisplay"):
                return bad()
            xs = _array(value)
            if not (xs and len(xs) <= SEG_MAX and (visual["n"] == -1 or len(xs) == visual["n"])):
                return bad()
            visual["xpos"] = xs
        elif key == "NElements":
            n = _int(value)
            if not (indent == 3 and visual is not None and visual["type"] == "SegDisplay" and n is not None):
                return bad()
            if not (0 < n <= SEG_MAX and (not visual.get("xpos") or len(visual["xpos"]) == n)):
                return bad()
            visual["n"] = n
        elif key == "Glass":
            if not (indent == 3 and visual is not None):
                return bad()
            expected = 4
        elif key == "Tint":
            if not (indent in (3, 4) and visual is not None and len(_array(value)) == 3):
                return bad()
        elif key == "Roughness":
            if not (indent == 4 and visual is not None and _float(value) is not None):
                return bad()
        elif key == "Image":
            if not (indent in (3, 4) and visual is not None):
                return bad()
            if indent == 3:
                if visual["type"] != "Picture":
                    return bad()
                visual["image"] = value
            else:
                visual["glass"] = value
        elif key in ("Area",):
            if not (indent == 4 and visual is not None and len(_array(value)) == 4):
                return bad()
        elif key == "Ambient":
            if not (indent == 4 and visual is not None and len(_array(value)) == 3):
                return bad()
        # any other key is ignored by VPX
    if layout is not None and not layout.get("_pre") and (err := end_layout()):
        return fail(err)
    if not layouts:
        return fail("No layout section")
    return {"ok": True, "error": "", "line": 0, "layouts": layouts}


# --------------------------------------------------------------------------- review


def _ini_get(path: Path, sec: str, key: str) -> str:
    if not path.is_file():
        return ""
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    cp.optionxform = str
    try:
        cp.read_string(path.read_text(encoding="utf-8", errors="replace"))
    except (configparser.Error, OSError):
        return ""
    for s in cp.sections():
        if s.casefold() == sec.casefold():
            for k, v in cp.items(s):
                if k.casefold() == key.casefold():
                    return str(v).strip()
    return ""


def _num(v: str, default: int) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def review(tables: Path, app_ini: Path | None = None) -> dict[str, Any]:
    """Every table folder's .nix files and B2S DMD screens.  ``{items, counts, scoreview_windowed}``.

    Each item: ``{id, table, file, kind, status, problems, notes, fix, fix_text}``; ``status`` is ``ok``,
    ``problem`` (VPX drops the file), ``warning`` (it loads, but part of it shows nothing) or
    ``unused`` (never loaded).  ``fix`` names a repair when one is safe.
    """

    windowed = app_ini is not None and _ini_get(app_ini, "ScoreView", "ScoreViewFullScreen") == "0" \
        and _ini_get(app_ini, "ScoreView", "ScoreViewOutput") == "1"
    app_nixie = _num(_ini_get(app_ini, "ScoreView", "Priority.Nixie"), 0) if app_ini is not None else 0
    app_b2s = _num(_ini_get(app_ini, "ScoreView", "Priority.B2S"), 0) if app_ini is not None else 0
    items: list[dict[str, Any]] = []
    dirs = sorted((d for d in tables.iterdir() if d.is_dir()), key=lambda p: p.name.casefold()) if tables.is_dir() else []
    for d in dirs:
        try:
            files = list(d.iterdir())
        except OSError:
            continue
        stems = sorted(f.stem for f in files if f.is_file() and f.suffix.casefold() == ".vpx")
        if not stems:
            continue
        nixes = sorted((f for f in files if f.is_file() and f.suffix.casefold() == ".nix"), key=lambda p: p.name.casefold())
        wanted = {f"{s}.nix".casefold() for s in stems} | {f"{d.name}.nix".casefold()}
        used = [f for f in nixes if f.name.casefold() in wanted]
        for f in nixes:
            it: dict[str, Any] = {"id": f"{d.name}/{f.name}", "table": d.name, "file": str(f), "kind": "nix",
                                  "status": "ok", "problems": [], "notes": [], "fix": "", "fix_text": ""}
            if f not in used:
                it["status"] = "unused"
                names = list(dict.fromkeys([f"{stems[0]}.nix", f"{d.name}.nix"]))
                it["problems"].append(f"VPX only loads {' or '.join(names)} from this folder, so this file is never used.")
                if not used and len(stems) == 1:
                    it["fix"], it["fix_text"] = "copy-name", f"Copy it as {stems[0]}.nix (the original stays)"
                elif used:
                    it["notes"].append(f"{used[0].name} is the one VPX loads.")
                items.append(it)
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                it["status"] = "problem"
                it["problems"].append(f"cannot be read ({exc})")
                items.append(it)
                continue
            res = check_text(text)
            if not res["ok"]:
                it["status"] = "problem"
                it["problems"].append(f"VPX drops the whole file: {res['error']}. The table then uses the next layout (a plain DMD).")
                items.append(it)
                continue
            for lay in res["layouts"]:
                for vis in lay["visuals"]:
                    for k, what in (("image", "picture"), ("glass", "glass image")):
                        rel = vis.get(k)
                        if rel and not (f.parent / rel).is_file() and not Path(rel).is_file():
                            it["problems"].append(f"line {vis['line']}: the {what} {rel} is not there, so it shows nothing.")
                    if vis["type"] == "SegDisplay" and not vis.get("src"):
                        it["problems"].append(f"line {vis['line']}: a segment display without Src draws nothing.")
            if it["problems"]:
                it["status"] = "warning"
            it["notes"].append(", ".join(f"{lay['target']} {int(lay['width'] or 0)} x {int(lay['height'] or 0)}" for lay in res["layouts"]))
            items.append(it)
        # a B2S backglass that draws the DMD screen itself, squeezed into a windowed ScoreView
        for stem in stems:
            ini = d / f"{stem}.ini"
            b2s = _num(_ini_get(ini, "ScoreView", "Priority.B2S"), app_b2s)
            nixie = _num(_ini_get(ini, "ScoreView", "Priority.Nixie"), app_nixie)
            fs = _ini_get(ini, "ScoreView", "ScoreViewFullScreen")
            if windowed and b2s > nixie and fs != "1":
                items.append({"id": f"{d.name}/{stem}.ini", "table": d.name, "file": str(ini), "kind": "b2s", "status": "warning",
                              "problems": ["Its B2S backglass draws the DMD screen art itself, but the ScoreView is the small DMD window of the FullDMD screen, so the art is squeezed into it."],
                              "notes": [], "fix": "b2s-fullscreen", "fix_text": f"Set ScoreViewFullScreen = 1 in {stem}.ini (backup first)"})
    counts = {k: sum(1 for i in items if i["status"] == k) for k in ("ok", "warning", "problem", "unused")}
    return {"items": items, "counts": counts, "scoreview_windowed": windowed, "tables": str(tables)}


def repair(tables: Path, ids: list[str], app_ini: Path | None, merge_ini_section: Callable[..., str]) -> dict[str, Any]:
    """Apply the safe repairs to the picked items. ``{done, skipped, backups, message}``."""

    rev = review(tables, app_ini)
    by_id = {i["id"]: i for i in rev["items"]}
    done: list[str] = []
    backups: list[str] = []
    skipped: list[str] = []
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for iid in ids:
        it = by_id.get(iid)
        if it is None or not it["fix"]:
            skipped.append(iid)
            continue
        src = Path(it["file"])
        if it["fix"] == "copy-name":
            stems = sorted(f.stem for f in src.parent.iterdir() if f.is_file() and f.suffix.casefold() == ".vpx")
            dest = src.parent / f"{stems[0]}.nix"
            if dest.exists():
                skipped.append(iid)
                continue
            shutil.copy2(src, dest)
            done.append(f"{it['table']}: {src.name} copied as {dest.name}")
        elif it["fix"] == "b2s-fullscreen":
            text = src.read_bytes().decode("utf-8", errors="surrogateescape") if src.is_file() else ""
            if src.is_file():
                bak = src.with_name(f"{src.name}.bak-{stamp}")
                shutil.copy2(src, bak)
                backups.append(str(bak))
            new = merge_ini_section(text, "ScoreView", {"ScoreViewFullScreen": "1"})
            tmp = src.with_name(src.name + ".tmp")
            tmp.write_bytes(new.encode("utf-8", errors="surrogateescape"))
            tmp.replace(src)
            done.append(f"{it['table']}: ScoreViewFullScreen = 1 in {src.name}")
    msg = (f"Repaired {len(done)}: " + "; ".join(done[:5]) + (f" and {len(done) - 5} more" if len(done) > 5 else "") + "."
           if done else "Nothing was repaired.")
    if skipped:
        msg += f" {len(skipped)} skipped (no safe repair, or already done)."
    return {"done": done, "skipped": skipped, "backups": backups, "message": msg}


def dmd_report(plans: list[Any], option_on: bool, in_file: dict[str, Any] | None = None, *,
               keys: set[str] | None = None, section_matches: Callable[..., bool] | None = None,
               placed_by_medialoop: Callable[[Path], str] | None = None,
               fulldmd: Callable[[Any], str] | None = None) -> dict[str, Any]:
    """What happened to each table's 10.8 DMD position (``VPinMAME/DmdDevice.ini``), from the last scan.

    Every scanned table counts, migrated ones too (the scan deselects tables already in the 10.9 folder).
    ``keys`` are dmddevice.ini's per-table section names (casefolded): a table that matches one but got no
    note is listed with the likely reason.  ``section_matches(path, section, settings)`` checks the table's
    10.9 ``.ini`` on disk, so a position the scan planned but that was never written (the ``.ini`` already
    existed) shows as not migrated.

    ``{scanned, option_on, in_file, rows, counts}``; each row ``{table, rom, status, text}``, ``status`` one of
    ``migrated``, ``check``, ``global``, ``kept``, ``b2s``, ``not``, ``fulldmd``.

    ``fulldmd(plan)`` names what places the table's DMD on its FullDMD video (``"its PuP pack"``, ``"MediaLoop"``)
    or ``""``: such a table is not to be migrated again for its DMD window (that window would squeeze the video),
    it is set up in the Health Check's DMD & FullDMD sections (``fulldmd`` rows).
    """

    keys = keys or set()
    upd = "switch on Update existing 10.9 .ini / .nix files in step 5, then Scan and Migrate again"
    rows: list[dict[str, str]] = []
    for plan in plans:
        rom = getattr(plan, "rom", "") or ""
        found: list[tuple[str, str]] = []
        for w in plan.warnings:
            low = w.lower()
            if w.startswith("migrated DmdDevice.ini"):
                found.append(("migrated", w[len("migrated "):]))
            elif w.startswith("DMD placed by MediaLoop"):
                found.append(("migrated", w.split(";")[0] + "."))
            elif "override needs display check: wrote" in w:
                found.append(("check", w))
            elif "matches global [virtualdmd]" in w:
                found.append(("global", "Same position as the global [virtualdmd] entry, so the global ScoreView settings already cover it."))
            elif w.startswith("kept ScoreView on 3rd screen"):
                found.append(("kept", "Skipped on purpose: this B2S table draws its DMD on the third screen and VPX has one ScoreView window. Priority.B2S = 40 keeps the B2S scores visible."))
            elif w.startswith("detected 3-screen B2S DMD"):
                found.append(("b2s", "3-screen B2S DMD: Priority.B2S = 40 set in the table's ini."))
            elif "dmddevice.ini" in low and ("per-rom override" in low or "needs display check" in low):
                head, _, note = w.partition("; ")
                found.append(("not", f"Not migrated: Migrate DMD positions is off in step 5. {head}." if not option_on else f"Not migrated. {note or head}."))
        if not found:
            cands = [c for c in (rom, getattr(plan, "base_rom", None), getattr(plan, "pup_pack", None), plan.stem) if c]
            hit = next((c for c in cands if c.casefold() in keys), None)
            if hit is None:
                continue
            if not option_on:
                why = "Migrate DMD positions is off in step 5."
            elif getattr(plan, "pup_dir", None) is not None:
                why = "Its PuP pack draws on the ScoreView (screens.pup), so VPX shows PuP there and the DMD position is not used."
            else:
                why = "The table makes its own FullDMD layout (.nix), which places the DMD."
            found.append(("not", f"Not migrated: dmddevice.ini has [{hit}]. {why}"))
        # what the scan planned, against the table's 10.9 .ini on disk
        if section_matches is not None and any(st in ("migrated", "check", "kept", "b2s") for st, _ in found):
            for tr in getattr(plan, "transfers", []):
                if tr.kind != "ini":
                    continue
                for sec, vals, _c in tr.merge_sections:
                    if sec.casefold() != "scoreview" or not vals:
                        continue
                    dest = Path(tr.dest)
                    ml = placed_by_medialoop(dest) if placed_by_medialoop is not None else ""
                    if ml:  # the DMD window was replaced by MediaLoop's DMD position (step 6): done, not "migrate again"
                        found = [("migrated", f"DMD placed by MediaLoop at {ml} ({dest.name} [Plugin.MediaLoop] ScoreView.DMD).")
                                 if st in ("migrated", "check") else (st, t) for st, t in found]
                    elif dest.is_file() and not section_matches(dest, "ScoreView", vals) and getattr(tr, "status", "") != "updated":
                        found = [("not", f"Not written: {dest.name} already existed in the 10.9 folder, so the migration left it as it was. To write it, {upd}.")
                                 if st in ("migrated", "check", "kept", "b2s") else (st, t) for st, t in found]
                    elif not dest.is_file() and getattr(tr, "status", "") == "":
                        found = [(st, t + " (planned: Migrate to write it)") if st in ("migrated", "check") else (st, t) for st, t in found]
        who = fulldmd(plan) if fulldmd is not None and any(st == "not" for st, _ in found) else ""
        if who:
            found = [("fulldmd", f"Its DMD sits on its FullDMD video, placed by {who}: set it up in the Health Check's DMD & FullDMD sections, not by migrating it again (a DMD window would squeeze the video).")
                     if st == "not" else (st, t) for st, t in found]
        for st, text in found:
            rows.append({"table": plan.stem, "rom": rom, "status": st, "text": text, **_verdict(st, text)})
    counts = {k: sum(1 for r in rows if r["status"] == k) for k in ("migrated", "check", "global", "kept", "b2s", "not", "fulldmd")}
    counts["to_migrate"] = sum(1 for r in rows if r["verdict"] == "migrate")
    counts["leave"] = sum(1 for r in rows if r["verdict"] == "leave")
    to_migrate = sorted({r["table"] for r in rows if r["verdict"] == "migrate"}, key=str.casefold)
    return {"scanned": bool(plans), "option_on": option_on, "in_file": in_file or {}, "rows": rows, "counts": counts,
            "to_migrate": to_migrate}


def _verdict(status: str, text: str) -> dict[str, str]:
    """What to do about a DMD position row: ``migrate`` (migrate the table again), ``leave`` (fine as it is),
    ``check`` (look at it on screen) or '' (done)."""

    if status == "check":
        return {"verdict": "check", "advice": "Migrated: check where the DMD shows in play (it was on another screen in 10.8)."}
    if status != "not":
        return {"verdict": "", "advice": ""}
    if text.startswith("Not written:") or "Migrate DMD positions is off" in text:
        return {"verdict": "migrate", "advice": "Migrate it again to carry its 10.8 DMD position over (Prepare, above)."}
    if "PuP pack draws on the ScoreView" in text:
        return {"verdict": "leave", "advice": "Leave it: VPX 10.9 shows the PuP pack on the ScoreView, so the position would not be used."}
    m = re.search(r"pos=(-?\d+),(-?\d+) did not match any connected monitor", text)
    if m:
        return {"verdict": "leave", "advice": f"Leave it: its position (X {m.group(1)}, Y {m.group(2)}) is off all the screens, so it was off-screen in 10.8 too. Set the DMD in F12 if the table needs one."}
    if "own FullDMD layout" in text:
        return {"verdict": "leave", "advice": "Leave it: the table's own .nix layout places the DMD."}
    return {"verdict": "check", "advice": "Check the DMD in play, and set it in F12 if needed."}


NIX_LABEL = {"ok": "fine", "warning": "shows part of it", "problem": "VPX ignores it", "unused": "never loaded"}
DMD_LABEL = {"migrated": "migrated", "check": "migrated, check the screen", "global": "covered by the global position",
             "kept": "kept on purpose (3-screen B2S)", "b2s": "3-screen B2S", "not": "not migrated", "fulldmd": "on its FullDMD video (DMD & FullDMD)"}


def _report_rows(rev: dict[str, Any]) -> list[list[str]]:
    rows: list[list[str]] = []
    for i in rev.get("items") or []:
        res = "B2S DMD squeezed" if i["kind"] == "b2s" else NIX_LABEL.get(i["status"], i["status"])
        det = " ".join([*i["problems"], *i["notes"]] + ([f"Repair: {i['fix_text']}"] if i.get("fix") else []))
        rows.append(["ScoreView layout", i["table"], "", Path(i["file"]).name, res, "Repair" if i.get("fix") else ("" if i["status"] == "ok" else "Check"), det])
    for r in (rev.get("dmd") or {}).get("rows") or []:
        rows.append(["DMD position", r["table"], r["rom"], "dmddevice.ini", DMD_LABEL.get(r["status"], r["status"]),
                     {"migrate": "Migrate again", "leave": "Leave it", "check": "Check on screen"}.get(r.get("verdict", ""), ""),
                     " ".join(x for x in (r.get("advice", ""), r["text"]) if x)])
    return rows


REPORT_HEAD = ["Section", "Table", "ROM", "File", "Result", "Recommendation", "Details"]


def report_csv(rev: dict[str, Any]) -> bytes:
    """The ScoreView layouts review and the DMD positions report as one CSV (Excel-friendly UTF-8)."""

    import csv
    import io

    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(REPORT_HEAD)
    w.writerows(_report_rows(rev))
    return out.getvalue().encode("utf-8-sig")


def report_html(rev: dict[str, Any], version: str = "") -> str:
    """The same as a standalone HTML page."""

    from html import escape as e

    made = datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = _report_rows(rev)
    d = rev.get("dmd") or {}
    c, f = d.get("counts") or {}, d.get("in_file") or {}

    def table(sec: str) -> str:
        body = "".join("<tr>" + "".join(f"<td>{e(x)}</td>" for x in r[1:]) + "</tr>" for r in rows if r[0] == sec)
        return (f"<table><thead><tr>{''.join(f'<th>{e(h)}</th>' for h in REPORT_HEAD[1:])}</tr></thead><tbody>{body}</tbody></table>"
                if body else "<p class=m>Nothing to list.</p>")

    nix = [i for i in rev.get("items") or [] if i["kind"] == "nix"]
    b2s = sum(1 for i in rev.get("items") or [] if i["kind"] == "b2s")
    dmd_line = (f"dmddevice.ini has {f.get('per_rom', '?')} per-table position(s)" + (" and a global one" if f.get("global") else "") + ". "
                + ", ".join(f"{c.get(k, 0)} {DMD_LABEL[k]}" for k in DMD_LABEL)) if d.get("scanned") else "No scan results: scan the tables in step 5 first."
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>ScoreView and DMD report</title>
<style>body{{font:14px system-ui,sans-serif;margin:24px;color:#111}}table{{border-collapse:collapse;width:100%;margin:8px 0 20px}}
th,td{{border:1px solid #ccc;padding:4px 8px;text-align:left;vertical-align:top}}th{{background:#f2f2f2}}.m{{color:#666}}</style></head><body>
<h1>ScoreView layouts and DMD positions</h1><p class=m>VPX Migration Wizard {e(version)} &middot; {e(made)} &middot; {e(str(rev.get('tables', '')))}</p>
<h2>ScoreView layouts (.nix)</h2><p>{len(nix)} .nix layout file(s), {b2s} table(s) whose B2S draws the DMD screen itself.</p>{table("ScoreView layout")}
<h2>DMD positions from dmddevice.ini (10.8)</h2><p>{e(dmd_line)}</p>{f"<p><strong>Recommended: migrate {c.get('to_migrate', 0)} table(s) again</strong> to carry their DMD position over: {e(', '.join(d.get('to_migrate') or []))}.</p>" if c.get("to_migrate") else ""}{table("DMD position")}
</body></html>"""


# --------------------------------------------------------------------------- self test


def self_test(core: Any) -> None:
    import tempfile

    class _P:
        def __init__(self, stem, warnings, rom="r"): self.stem, self.warnings, self.rom, self.selected, self.transfers = stem, warnings, rom, False, []
    dr = dmd_report([_P("A", ["migrated DmdDevice.ini [r] override to A.ini [ScoreView] (x)"]),
                     _P("B", ["DmdDevice.ini has per-ROM override (1,2); needs origin"]), _P("C", ["other"])], False)
    assert [r["status"] for r in dr["rows"]] == ["migrated", "not"] and "off in step 5" in dr["rows"][1]["text"], dr
    assert dmd_report([], True)["scanned"] is False
    assert dr["counts"]["to_migrate"] == 1 and dr["to_migrate"] == ["B"] and dr["rows"][1]["verdict"] == "migrate", dr
    assert _verdict("not", "Not migrated. pos=9648,361 did not match any connected monitor.")["verdict"] == "leave"
    assert _verdict("not", "Not migrated: dmddevice.ini has [x]. Its PuP pack draws on the ScoreView (screens.pup), so VPX")["verdict"] == "leave"
    assert _verdict("not", "Not written: A.ini already existed")["verdict"] == "migrate"
    rv = {"items": [{"kind": "b2s", "table": "T", "file": "/x/T.ini", "status": "warning", "problems": ["p"], "notes": [], "fix": "f", "fix_text": "do"}], "dmd": dr, "tables": "/x"}
    assert report_csv(rv).decode("utf-8-sig").splitlines()[0] == "Section,Table,ROM,File,Result,Recommendation,Details" and len(report_csv(rv).decode().splitlines()) == 4
    assert "B2S DMD squeezed" in report_html(rv, "v") and "not migrated" in report_html(rv)
    d2 = dmd_report([_P("D", [], rom="goonies"), _P("E", [], rom="zzz")], True, keys={"goonies"})
    assert len(d2["rows"]) == 1 and d2["rows"][0]["status"] == "not" and "[goonies]" in d2["rows"][0]["text"], d2  # deselected (migrated) tables count
    d3 = dmd_report([_P("B", ["DmdDevice.ini has per-ROM override (1,2); needs origin"])], False, fulldmd=lambda p: "MediaLoop")
    assert d3["rows"][0]["status"] == "fulldmd" and not d3["to_migrate"] and d3["counts"]["fulldmd"] == 1, d3
    gen = core.render_nix_layout(1920, 1200, "./medias/(Nixie) KISS.png", (64, 700, 1792, 448), table_stem="KISS")
    r = check_text(gen)
    assert r["ok"] and [l["target"] for l in r["layouts"]][:2] == ["ScoreView", "ScoreView"], r  # the wizard's own files pass
    base = "- ScoreView\n\tWidth: 128\n\tHeight: 32\n\tVisuals:\n\t\t- DMD:\n\t\t\tRect: [0,0,128,32]\n\t\t\tSize: [128, 32]\n"
    assert check_text(base)["ok"]
    assert "Invalid indentation" in check_text(base.replace("\t\t\tSize", "\t\t\t Size"))["error"]
    assert check_text("- ScoreView\n\t\tWidth: 128\n\t\tVisuals:\n\t\t\t\t- DMD:\n\t\t\t\t\t\tSize: [1,1]\n")["ok"], "the first indent sets the indent size"
    assert "expecting" in check_text("- ScoreView\n\tWidth: 128\n\t\t\tHeight: 3\n")["error"]
    assert "Invalid field 'Width: 5'" in check_text("Width: 5\n" + base)["error"]  # VPX wants Width inside a section
    assert check_text("# a comment\n" + base)["ok"]
    assert "Unknown target display 'DMD'" in check_text("- DMD\n\tWidth: 1\n")["error"]
    assert "needs Size" in check_text(base.replace("\t\t\tSize: [128, 32]\n", ""))["error"]
    assert "without visuals" in check_text("- ScoreView\n\tWidth: 128\n")["error"]
    assert "Invalid field 'Style: Blue'" in check_text(base + "\t\t\tStyle: Blue\n")["error"]
    # VPX 10.9 builds from 7447 on (commit ed18c2d4d): a DMD takes Auto and Colorized too (Wasteland Clowns' .nix)
    assert check_text(base + "\t\t\tStyle: Auto\n")["ok"] and check_text(base + "\t\t\tStyle: Colorized\n")["ok"]
    screen = "- ScoreView\n\tWidth: 1360\n\tHeight: 768\n\tVisuals:\n\t\t- Screen:\n\t\t\tRect: [0,0,1360,768]\n\t\t\tSize: [1360, 768]\n"
    assert check_text(screen + "\t\t\tStyle: LCD\n")["ok"]
    assert "Invalid field 'Style: Auto'" in check_text(screen + "\t\t\tStyle: Auto\n")["error"]  # a Screen: LCD or CRT only
    assert "missing ':'" in check_text(base + "\t\t\tSize [1,2]\n")["error"]
    assert check_text("# only a comment\n")["error"] == "No layout section"
    assert check_text(base + "\t\t\tWhatever: 1\n")["ok"], "unknown keys are ignored, as in VPX"
    seg = "- Backglass\n\tWidth: 100\n\tHeight: 20\n\tVisuals:\n\t\t- SegDisplay:\n\t\t\tRect: [0,0,100,20]\n\t\t\tNElements: 7\n"
    assert check_text(seg)["ok"] and "Segment display needs" in check_text(seg.replace("\t\t\tNElements: 7\n", ""))["error"]
    with tempfile.TemporaryDirectory() as td:
        t = Path(td) / "Tables"
        for name in ("KISS", "AFM", "Diner", "Bad"):
            (t / name).mkdir(parents=True)
            (t / name / f"{name}.vpx").write_bytes(b"V")
        (t / "KISS" / "KISS.nix").write_text(gen, encoding="utf-8")  # picture missing
        (t / "AFM" / "afm-layout.nix").write_text(base, encoding="utf-8")  # wrong name
        (t / "Bad" / "Bad.nix").write_text(base.replace("\t\t\tSize", "  Size"), encoding="utf-8")
        (t / "Diner" / "Diner.ini").write_text("[ScoreView]\nPriority.B2S = 40\n", encoding="utf-8")
        app = Path(td) / "VPinballX.ini"
        app.write_text("[ScoreView]\nScoreViewOutput = 1\nScoreViewFullScreen = 0\nPriority.Nixie = 30\nPriority.B2S = 20\n", encoding="utf-8")
        rv = review(t, app)
        by = {i["id"]: i for i in rv["items"]}
        assert by["KISS/KISS.nix"]["status"] == "warning" and "not there" in by["KISS/KISS.nix"]["problems"][0], by["KISS/KISS.nix"]
        assert by["AFM/afm-layout.nix"]["status"] == "unused" and by["AFM/afm-layout.nix"]["fix"] == "copy-name"
        assert by["Bad/Bad.nix"]["status"] == "problem"
        assert by["Diner/Diner.ini"]["fix"] == "b2s-fullscreen" and rv["scoreview_windowed"]
        out = repair(t, ["AFM/afm-layout.nix", "Diner/Diner.ini", "Bad/Bad.nix"], app, core.merge_ini_section)
        assert len(out["done"]) == 2 and out["skipped"] == ["Bad/Bad.nix"] and len(out["backups"]) == 1, out
        assert (t / "AFM" / "AFM.nix").is_file() and (t / "AFM" / "afm-layout.nix").is_file()
        assert "ScoreViewFullScreen = 1" in (t / "Diner" / "Diner.ini").read_text(encoding="utf-8")
        rv2 = review(t, app)
        assert "Diner/Diner.ini" not in {i["id"] for i in rv2["items"]} and {i["id"]: i for i in rv2["items"]}["AFM/AFM.nix"]["status"] == "ok"
        app.write_text("[ScoreView]\nScoreViewOutput = 1\nScoreViewFullScreen = 1\n", encoding="utf-8")
        assert not any(i["kind"] == "b2s" for i in review(t, app)["items"]), "a fullscreen ScoreView squeezes nothing"
    print("vpx109_nix self-test passed")
