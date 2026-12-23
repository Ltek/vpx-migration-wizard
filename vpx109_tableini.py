#!/usr/bin/env python3
"""VPX Migration Wizard: per-table settings VPX 10.9 reads differently from 10.8.

- **10.8 window settings.**  A table ``.ini`` written by VPX 10.8 may name a window's display by its
  index (``PlayfieldDisplay = 1``) with desktop positions.  VPX 10.9 names displays
  ``"\\\\.\\DISPLAY2 [1920, 0]"``; it does not find an index and puts that window on the primary display,
  whatever ``VPinballX.ini`` says.  Removing ``<Window>Display`` / ``<Window>WndX`` / ``<Window>WndY``
  from such a table ini lets ``VPinballX.ini`` place the window (VPin Studio 6.1.1 does the same).
- **PinMAME ``default.cfg``.**  The PinMAME plugin reads ``<table>/pinmame/cfg/default.cfg`` (VPX 10.9's
  FileLayout.md), the defaults VPinMAME applies to every ROM.  It is copied there when missing.
- **Tied renderer priorities.**  When two renderers have the same ``Priority.<id>`` on a window, the plugin
  load order decides which one shows.
- **DOF driven twice.**  DirectOutput registered as a B2S Server plugin, B2S plugins switched on and VPX
  10.9's own DOF plugin enabled: a table that starts the B2S Server fires the toys twice.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

WINDOWS = (("Player", "Playfield"), ("Backglass", "Backglass"), ("ScoreView", "ScoreView"), ("Topper", "Topper"))
DISPLAY_ID = re.compile(r".*\[\s*-?\d+\s*,\s*-?\d+\s*\]\s*$")  # VPX 10.9: "\\.\DISPLAY2 [1920, 0]"
RENDERERS = {  # the renderers that can draw on each window
    "ScoreView": ("Nixie", "B2S", "PUP", "Frontend"),
    "Backglass": ("PUP", "B2S", "Nixie", "Frontend"),
    "Topper": ("PUP", "Nixie", "Frontend"),
}
_SECTION = re.compile(r"^\s*\[(?P<name>[^\]]*)\]\s*$")
_KEY = re.compile(r"^\s*(?P<key>[^;#=\s][^=]*?)\s*=(?P<val>.*)$")


# --------------------------------------------------------------------------- ini helpers


def _values(text: str) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    sec = ""
    for line in text.splitlines():
        m = _SECTION.match(line)
        if m:
            sec = m.group("name").strip().casefold()
            continue
        k = _KEY.match(line)
        if k:
            out.setdefault(sec, {})[k.group("key").strip().casefold()] = k.group("val").strip()
    return out


def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8", errors="surrogateescape")


def _write(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(text.encode("utf-8", errors="surrogateescape"))
    tmp.replace(path)


def legacy_window_keys(text: str) -> list[str]:
    """``[Section] Key`` of every 10.8-style window display / position in a table ini."""

    vals = _values(text)
    out: list[str] = []
    for sec, prefix in WINDOWS:
        s = vals.get(sec.casefold(), {})
        disp = s.get(f"{prefix}display".casefold(), "")
        if not disp or DISPLAY_ID.match(disp):
            continue
        for key in (f"{prefix}Display", f"{prefix}WndX", f"{prefix}WndY"):
            if key.casefold() in s:
                out.append(f"[{sec}] {key}")
    return out


def strip_legacy_windows(text: str) -> tuple[str, list[str]]:
    """``text`` without the 10.8 window keys (other lines, comments and line endings kept)."""

    drop = {(x.split("] ", 1)[0][1:].casefold(), x.split("] ", 1)[1].casefold()) for x in legacy_window_keys(text)}
    if not drop:
        return text, []
    nl = "\r\n" if "\r\n" in text else "\n"
    out: list[str] = []
    sec = ""
    for line in text.split(nl):
        m = _SECTION.match(line)
        if m:
            sec = m.group("name").strip().casefold()
        else:
            k = _KEY.match(line)
            if k and (sec, k.group("key").strip().casefold()) in drop:
                continue
        out.append(line)
    return nl.join(out), sorted(f"[{s}] {k}" for s, k in drop)


# --------------------------------------------------------------------------- during the scan (step 5)


def _find_ci(folder: Path, name: str) -> Path | None:
    try:
        for p in folder.iterdir():
            if p.name.casefold() == name.casefold():
                return p
    except OSError:
        return None
    return None


def source_default_cfg(vpinmame: Path | None) -> Path | None:
    if vpinmame is None:
        return None
    cfg = _find_ci(vpinmame, "cfg")
    f = _find_ci(cfg, "default.cfg") if cfg is not None and cfg.is_dir() else None
    return f if f is not None and f.is_file() else None


def plan_hook(core: Any, plan: Any, cabinet: Any) -> None:
    """Called at the end of each table's scan: clean 10.8 window keys out of its ini, add default.cfg."""

    for i, tr in enumerate(list(plan.transfers)):
        if tr.kind != "ini" or not str(tr.dest).casefold().endswith(".ini"):
            continue
        try:
            text = tr.payload.decode("utf-8", errors="surrogateescape") if tr.payload is not None else (
                _read(tr.source) if tr.source is not None and Path(tr.source).is_file() else None)
        except OSError:
            text = None
        if text is None:
            continue
        new, removed = strip_legacy_windows(text)
        if not removed:
            continue
        note = (tr.note + "; " if tr.note else "") + "10.8 window settings removed"
        plan.transfers[i] = core.Transfer("CREATE" if tr.action in {"COPY", "LINK", "MOVE"} else tr.action, None, tr.dest, "ini", note,
                                          payload=new.encode("utf-8", errors="surrogateescape"),
                                          merge_sections=list(getattr(tr, "merge_sections", []) or []))
        plan.warnings.append(f"removed 10.8 window settings from {Path(tr.dest).name} ({', '.join(removed)}): "
                             "VPX 10.9 would put those windows on the primary display; VPinballX.ini places them now")
    if not getattr(plan, "rom", None):
        return
    pm = Path(plan.dest_dir) / "pinmame"
    if not any(str(t.dest).casefold().startswith(str(pm).casefold()) for t in plan.transfers):
        return  # the table gets no pinmame folder
    src = source_default_cfg(getattr(cabinet, "vpinmame", None))
    dest = pm / "cfg" / "default.cfg"
    if src is not None and not any(Path(t.dest) == dest for t in plan.transfers):
        core._add(plan, "COPY", src, dest, "cfg", "VPinMAME defaults for every ROM (the PinMAME plugin reads pinmame/cfg/default.cfg)")


# --------------------------------------------------------------------------- the Health Check (step 6)


def _priorities(vals: dict[str, dict[str, str]]) -> dict[tuple[str, str], int]:
    out: dict[tuple[str, str], int] = {}
    for win, rends in RENDERERS.items():
        s = vals.get(win.casefold(), {})
        for r in rends:
            v = s.get(f"priority.{r}".casefold(), "")
            try:
                out[(win, r)] = int(float(v))
            except ValueError:
                continue
    return out


def _ties(pr: dict[tuple[str, str], int]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for win, rends in RENDERERS.items():
        by: dict[int, list[str]] = {}
        for r in rends:
            if (win, r) in pr:
                by.setdefault(pr[(win, r)], []).append(r)
        for val, names in sorted(by.items()):
            if len(names) > 1:
                out.append({"window": win, "renderers": names, "value": val})
    return out


def _table_inis(tables: Path) -> list[Path]:
    out: list[Path] = []
    if not tables.is_dir():
        return out
    for d in sorted((x for x in tables.iterdir() if x.is_dir()), key=lambda p: p.name.casefold()):
        try:
            files = list(d.iterdir())
        except OSError:
            continue
        stems = {f.stem.casefold() for f in files if f.is_file() and f.suffix.casefold() == ".vpx"}
        if not stems:
            continue
        out += [f for f in files if f.is_file() and f.suffix.casefold() == ".ini"
                and (f.stem.casefold() in stems or f.stem.casefold() == d.name.casefold() or f.stem.casefold().rsplit("_", 1)[0] in stems)]
    return out


def review(tables: Path, app_ini: Path | None, vpinmame: Path | None) -> dict[str, Any]:
    """``{windows, default_cfg, ties_global, ties_tables}`` for the Health Check."""

    windows: list[dict[str, Any]] = []
    ties_tables: list[dict[str, Any]] = []
    app = _values(_read(app_ini)) if app_ini is not None and app_ini.is_file() else {}
    gpr = _priorities(app)
    for ini in _table_inis(tables):
        try:
            text = _read(ini)
        except OSError:
            continue
        keys = legacy_window_keys(text)
        if keys:
            windows.append({"table": ini.parent.name, "file": str(ini), "keys": keys})
        tpr = _priorities(_values(text))
        if tpr:
            eff = {**gpr, **tpr}
            ties = [t for t in _ties(eff) if any((t["window"], r) in tpr for r in t["renderers"])]
            if ties:
                ties_tables.append({"table": ini.parent.name, "file": str(ini), "ties": ties})
    src = source_default_cfg(vpinmame)
    missing: list[str] = []
    if src is not None and tables.is_dir():
        for d in sorted((x for x in tables.iterdir() if x.is_dir()), key=lambda p: p.name.casefold()):
            pm = _find_ci(d, "pinmame")
            roms = _find_ci(pm, "roms") if pm is not None and pm.is_dir() else None
            cfg = _find_ci(pm, "cfg") if pm is not None and pm.is_dir() else None
            if roms is not None and roms.is_dir() and (cfg is None or _find_ci(cfg, "default.cfg") is None):
                missing.append(d.name)
    return {"windows": windows, "default_cfg": {"source": str(src or ""), "missing": missing},
            "ties_global": _ties(gpr), "ties_tables": ties_tables}


def repair(tables: Path, what: list[str], vpinmame: Path | None) -> dict[str, Any]:
    """``what``: ``windows`` (remove 10.8 window keys, a dated backup of each ini first) and/or
    ``default_cfg`` (copy VPinMAME's default.cfg into each table's pinmame/cfg)."""

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    done: list[str] = []
    rev = review(tables, None, vpinmame)
    if "windows" in what:
        for w in rev["windows"]:
            p = Path(w["file"])
            new, removed = strip_legacy_windows(_read(p))
            if removed:
                shutil.copy2(p, p.with_name(f"{p.name}.bak-{stamp}"))
                _write(p, new)
                done.append(f"{w['table']}: 10.8 window settings removed")
    if "default_cfg" in what:
        src = source_default_cfg(vpinmame)
        if src is not None:
            for name in rev["default_cfg"]["missing"]:
                d = tables / name
                pm = _find_ci(d, "pinmame") or d / "pinmame"
                cfg = _find_ci(pm, "cfg") or pm / "cfg"
                cfg.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, cfg / "default.cfg")
                done.append(f"{name}: default.cfg copied")
    return {"done": done, "message": (f"Done for {len(done)} item(s)." if done else "Nothing to change.")}


# --------------------------------------------------------------------------- DOF driven twice


def dof_twice(tables_108: Path | None, app_ini: Path | None) -> dict[str, Any]:
    """``{risk, why, plugin_dir, xml}``: DirectOutput as a B2S Server plugin, B2S plugins on, and the
    VPX 10.9 DOF plugin enabled."""

    out: dict[str, Any] = {"risk": False, "why": "", "plugin_dir": "", "xml": ""}
    if tables_108 is None or not tables_108.is_dir() or app_ini is None or not app_ini.is_file():
        return out
    dof = _values(_read(app_ini)).get("plugin.dof", {})
    if dof.get("enable", "").strip() not in {"1", "true"}:
        return out
    plug = None
    for name in ("Plugins64", "Plugins"):
        base = _find_ci(tables_108, name)
        if base is not None and base.is_dir():
            try:
                hit = next((p for p in base.rglob("DirectOutput*.dll")), None)
            except OSError:
                hit = None
            if hit is not None:
                plug = hit.parent
                break
    if plug is None:
        return out
    xml = _find_ci(tables_108, "B2STableSettings.xml")
    on = False
    if xml is not None and xml.is_file():
        m = re.search(r"<ArePluginsOn>\s*(\d)\s*</ArePluginsOn>", _read(xml))
        on = bool(m and m.group(1) == "1")
    if not on:
        return out
    out.update(risk=True, plugin_dir=str(plug), xml=str(xml),
               why=("DirectOutput is a B2S Server plugin here and B2S plugins are switched on, while VPX 10.9 drives DOF itself "
                    "(its DOF plugin is enabled). A table that starts the B2S Server then fires the toys twice."))
    return out


# --------------------------------------------------------------------------- input set up in the wrong file


INPUT_PLAYER = re.compile(r"^(lockbar|nudge|tilt|plunger|startupwizard)", re.IGNORECASE)


def _input_items(vals: dict[str, dict[str, str]], raw: dict[str, dict[str, str]]) -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    for sec, keys in raw.items():
        if sec.casefold() == "input":
            out.update({("Input", k): v for k, v in keys.items()})
        elif sec.casefold() == "player":
            out.update({("Player", k): v for k, v in keys.items() if INPUT_PLAYER.match(k)})
    return out


def _raw(text: str) -> dict[str, dict[str, str]]:
    """Like ``_values`` but keeps the keys' spelling (to write them back)."""

    out: dict[str, dict[str, str]] = {}
    sec = ""
    for line in text.splitlines():
        m = _SECTION.match(line)
        if m:
            sec = m.group("name").strip()
            continue
        k = _KEY.match(line)
        if k:
            out.setdefault(sec, {})[k.group("key").strip()] = k.group("val").strip()
    return out


def input_drift(app_ini: Path | None, pref_ini: Path | None) -> dict[str, Any]:
    """VPX was started without -PrefPath (the exe, not VPinballX.cmd) and the input set up there (plunger, nudge,
    buttons, lockbar) went into ``%APPDATA%\\VPinballX\\10.9\\VPinballX.ini``, not the Unified file Popper uses.

    ``{found, newer, sig, app, pref, diffs: [{section, key, unified, appdata}]}``.  ``newer``: the AppData file was
    saved last (the setup was most likely made there); ``sig`` identifies this set of differences (to keep them)."""

    out: dict[str, Any] = {"found": False, "newer": False, "sig": "", "app": str(app_ini or ""), "pref": str(pref_ini or ""), "diffs": []}
    if app_ini is None or pref_ini is None or not app_ini.is_file() or not pref_ini.is_file():
        return out
    try:
        if app_ini.resolve() == pref_ini.resolve():
            return out
        out["newer"] = app_ini.stat().st_mtime > pref_ini.stat().st_mtime
        a = _input_items({}, _raw(_read(app_ini)))
        u = {(s, k.casefold()): v for (s, k), v in _input_items({}, _raw(_read(pref_ini))).items()}
    except OSError:
        return out
    every = [{"section": s, "key": k, "unified": u.get((s, k.casefold())), "appdata": v}
             for (s, k), v in sorted(a.items()) if u.get((s, k.casefold())) != v and not (v == "" and u.get((s, k.casefold())) is None)]
    # a mapping is "code;type;label": a new VPX build renames the labels (Axis #6 -> Axis #7) and writes them into
    # the file it starts with, which changes nothing in what the buttons do; only the code and type count
    diffs = [x for x in every if _mapping_part(x["unified"]) != _mapping_part(x["appdata"])]
    out["labels_only"] = len(every) - len(diffs)
    import hashlib

    sig = hashlib.sha1(repr([(x["section"], x["key"], x["appdata"]) for x in diffs]).encode("utf-8")).hexdigest()[:12] if diffs else ""
    out.update(found=bool(diffs), diffs=diffs, sig=sig)
    return out


def _mapping_part(v: Any) -> Any:
    """``518;A;Axis #6`` -> ``518;A`` (a device mapping without its label); other values unchanged."""

    if not isinstance(v, str):
        return v
    parts = v.split(";")
    return ";".join(parts[:2]).strip() if len(parts) >= 3 and parts[0].strip().lstrip("-").isdigit() else v.strip()


def copy_input(app_ini: Path, pref_ini: Path, merge_ini_section: Any) -> dict[str, Any]:
    """Copy the input settings that differ from the AppData file into the Unified one, after a dated backup."""

    d = input_drift(app_ini, pref_ini)
    if not d["found"]:
        return {"changed": 0, "message": "The input settings already match."}
    text = _read(pref_ini)
    bak = pref_ini.with_name(f"{pref_ini.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(pref_ini, bak)
    for sec in ("Input", "Player"):
        vals = {x["key"]: x["appdata"] for x in d["diffs"] if x["section"] == sec}
        if vals:
            text = merge_ini_section(text, sec, vals)
    _write(pref_ini, text)
    return {"changed": len(d["diffs"]), "backup": str(bak),
            "message": f"Copied {len(d['diffs'])} input setting(s) from VPX's default location into the custom location ({pref_ini}). Backup: {bak.name}."}


# --------------------------------------------------------------------------- self test


def self_test() -> None:
    import tempfile

    t = "[Player]\r\nPlayfieldDisplay = 1\r\nPlayfieldWndX = 0\r\nDayNight = 40\r\n[Backglass]\r\nBackglassDisplay = \\\\.\\DISPLAY2 [2560, 0]\r\nBackglassWndX = 5\r\n"
    assert legacy_window_keys(t) == ["[Player] PlayfieldDisplay", "[Player] PlayfieldWndX"], legacy_window_keys(t)
    new, rem = strip_legacy_windows(t)
    assert "PlayfieldDisplay" not in new and "DayNight = 40" in new and "BackglassWndX = 5" in new and "\r\n" in new and len(rem) == 2
    pr = _priorities(_values("[ScoreView]\nPriority.Nixie = 30\nPriority.B2S = 30\nPriority.PUP = 10\n"))
    assert _ties(pr) == [{"window": "ScoreView", "renderers": ["Nixie", "B2S"], "value": 30}], _ties(pr)
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        tables = base / "Tables"; d = tables / "AFM"; (d / "pinmame" / "roms").mkdir(parents=True)
        (d / "AFM.vpx").write_bytes(b"x"); (d / "AFM.ini").write_text(t, encoding="utf-8")
        (d / "AFM.ini").with_name("AFM.ini").write_text(t + "[ScoreView]\r\nPriority.B2S = 30\r\n", encoding="utf-8")
        vpm = base / "VPinMAME"; (vpm / "cfg").mkdir(parents=True); (vpm / "cfg" / "default.cfg").write_bytes(b"cfg")
        app = base / "VPinballX.ini"; app.write_text("[ScoreView]\nPriority.Nixie = 30\nPriority.B2S = 20\n", encoding="utf-8")
        r = review(tables, app, vpm)
        assert len(r["windows"]) == 1 and r["default_cfg"]["missing"] == ["AFM"] and not r["ties_global"], r
        assert r["ties_tables"] and r["ties_tables"][0]["ties"][0]["renderers"] == ["Nixie", "B2S"], r
        out = repair(tables, ["windows", "default_cfg"], vpm)
        assert len(out["done"]) == 2 and (d / "pinmame" / "cfg" / "default.cfg").read_bytes() == b"cfg"
        assert not review(tables, app, vpm)["windows"] and list(d.glob("AFM.ini.bak-*"))
        # DOF twice
        t108 = base / "t108"; (t108 / "Plugins" / "DirectOutput").mkdir(parents=True)
        (t108 / "Plugins" / "DirectOutput" / "DirectOutput.dll").write_bytes(b"x")
        (t108 / "B2STableSettings.xml").write_text("<B2STableSettings><ArePluginsOn>1</ArePluginsOn></B2STableSettings>", encoding="utf-8")
        app.write_text("[Plugin.DOF]\nEnable = 1\n", encoding="utf-8")
        assert dof_twice(t108, app)["risk"]
        app.write_text("[Plugin.DOF]\nEnable = 0\n", encoding="utf-8")
        assert not dof_twice(t108, app)["risk"]
        # input set up in the AppData file instead of the Unified one
        import os, time
        pref = base / "pref.ini"; appd = base / "app.ini"
        pref.write_text("[Input]\r\nMapping.Plunger0.Position = J;517;P\r\nMapping.Plunger0.Velocity = J;512;V\r\nMapping.PlungerPos = old\r\n[Player]\r\nDayNight = 40\r\n", encoding="utf-8")
        appd.write_text("[Input]\nMapping.Plunger0.Position = J;514;P\nMapping.Plunger0.Velocity = \nMapping.Nudge0.AccX = J;512;A\n[Player]\nLockbarWidth = 70.0\nPlayfieldWidth = 2560\n", encoding="utf-8")
        os.utime(pref, (time.time() - 60, time.time() - 60))
        dd = input_drift(appd, pref)
        assert dd["found"] and {x["key"] for x in dd["diffs"]} == {"Mapping.Plunger0.Position", "Mapping.Plunger0.Velocity", "Mapping.Nudge0.AccX", "LockbarWidth"}, dd
        import sys
        core = sys.modules.get("migrate_vpx109") or __import__("migrate_vpx109")
        r2 = copy_input(appd, pref, core.merge_ini_section)
        t2 = pref.read_bytes().decode("utf-8")
        assert r2["changed"] == 4 and "J;514;P" in t2 and "Mapping.PlungerPos = old" in t2 and "DayNight = 40" in t2 and "PlayfieldWidth" not in t2 and "\r\n" in t2, t2
        assert not input_drift(appd, pref)["found"]  # copied: they match
        appd.write_text("[Input]\nMapping.Plunger0.Position = J;999;P\n", encoding="utf-8"); os.utime(appd, (time.time() - 600, time.time() - 600))
        d3 = input_drift(appd, pref)
        assert d3["found"] and not d3["newer"] and d3["sig"], d3  # an older AppData file that differs: shown, but only to check
        # a new VPX build renamed the device labels only (Axis #6 -> Axis #7): nothing to sync
        pref.write_text("[Input]\r\nDevice.SDLJoy_1.Element6 = 518;A;Axis #6\r\nDevice.SDLJoy_1.Element7 = 0;B;Button #0\r\n", encoding="utf-8")
        appd.write_text("[Input]\nDevice.SDLJoy_1.Element6 = 518;A;Axis #7\nDevice.SDLJoy_1.Element7 = 0;B;Button #1\n", encoding="utf-8")
        d4 = input_drift(appd, pref)
        assert not d4["found"] and d4["labels_only"] == 2, d4
        appd.write_text("[Input]\nDevice.SDLJoy_1.Element6 = 519;A;Axis #7\n", encoding="utf-8")
        assert [x["key"] for x in input_drift(appd, pref)["diffs"]] == ["Device.SDLJoy_1.Element6"]  # a real change still counts
    print("vpx109_tableini self-test passed")


if __name__ == "__main__":
    self_test()
