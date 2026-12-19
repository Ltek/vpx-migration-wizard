#!/usr/bin/env python3
"""VPX Migration Wizard: the "Choose your install layout" step.

Two layouts, chosen by the user:

* **unified**: the program, ``Settings\\10.9`` and ``Tables`` all under one top-level folder
  (started with ``-PrefPath``).
* **default**: VPX's own layout: the program in a folder of its choice, settings in
  ``%APPDATA%\\VPinballX\\10.9``, tables in a folder the user picks.

This module looks at what is on the PC, suggests folders, checks a choice and writes it into the
wizard's settings.  It never moves, copies or deletes anything: a different drive just means the
table step has to use Copy instead of Hardlink (10.8 stays exactly where it is).
Standard library only (Python 3.9+).
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any

import vpx109_install as inst
import vpx109_layout as lay

KINDS = ("unified", "default")


# --------------------------------------------------------------------------- helpers


def _norm(p: Any) -> str:
    """Trim quotes, spaces and a trailing separator; the separators themselves are left alone."""

    text = str(p or "").strip().strip('"').strip()
    return text.rstrip("\\/") if len(text) > 3 else text


def looks_absolute(p: str) -> bool:
    n = _norm(p)
    return bool(re.match(r"^[A-Za-z]:[\\/]", n + "\\") or n.startswith("\\\\") or n.startswith("/"))


def _under(child: str, parent: str) -> bool:
    c = _norm(child).replace("/", "\\").casefold()
    q = _norm(parent).replace("/", "\\").casefold().rstrip("\\")
    return bool(q) and (c == q or c.startswith(q + "\\"))


def _sources(paths: dict[str, str]) -> list[Path]:
    out: list[Path] = []
    for key in ("source_vpx", "source_tables", "source_music", "source_user", "source_scripts", "source_pov", "source_vpinmame"):
        val = str(paths.get(key) or "").strip()
        if val:
            out.append(Path(val))
    return out


def drive_of(p: str) -> str:
    m = re.match(r"^([A-Za-z]:)", _norm(p))
    return m.group(1).upper() if m else ""


def _exists(p: str) -> bool:
    try:
        return bool(p) and Path(p).exists()
    except OSError:
        return False


def _free_bytes(p: str) -> int | None:
    cur = Path(p) if p else None
    while cur is not None:
        try:
            if cur.exists():
                return shutil.disk_usage(cur).free
        except OSError:
            return None
        if cur.parent == cur:
            return None
        cur = cur.parent
    return None


def _parent(p: str) -> str:
    n = _norm(p)
    i = max(n.rfind("\\"), n.rfind("/"))
    if i <= 0:
        return ""
    head = n[:i]
    if re.fullmatch(r"[A-Za-z]:", head):
        return head + "\\"
    return head


# --------------------------------------------------------------------------- detection


def suggested_subfolder(home: str, src_vpx: str = "") -> str:
    """``VPinballX`` (like VPX's own %APPDATA%\VPinballX), or ``VPinballX-10.9`` when that name is taken
    by something that is not a 10.9 install (for example the 10.8 folder itself)."""

    cand = Path(lay.join_path(home, "VPinballX"))
    if src_vpx and lay.same_path(cand, src_vpx):
        return "VPinballX-10.9"
    try:
        if cand.exists() and not (cand / lay.EXE_NAME).is_file() and any(cand.iterdir()):
            return "VPinballX-10.9"
    except OSError:
        return "VPinballX-10.9"
    return "VPinballX"


def detect(core: Any, state: Any) -> dict[str, Any]:
    """What is on this PC, and the folders to suggest for each layout."""

    paths = state.paths
    src_vpx = _norm(paths.get("source_vpx", ""))
    src_tables = _norm(paths.get("source_tables", ""))
    popper_db = _norm(paths.get("source_popper_db", ""))
    facts: list[str] = []

    parent = _parent(src_vpx) if src_vpx else ""
    baller = False
    if parent and _exists(parent):
        try:
            sibs = {c.name.casefold() for c in Path(parent).iterdir()}
        except OSError:
            sibs = set()
        baller = Path(src_vpx).name.casefold() == "visualpinball" or "pinupsystem" in sibs
    saved = lay.layout_from_paths(paths)

    # home folder: the one that holds the 10.8 install (and Popper ...), else C:\vPinball.  10.9 gets its
    # own subfolder there, named like VPX's own settings folder (%APPDATA%\VPinballX).
    if saved.root:
        base = _parent(saved.root) or _norm(saved.root)
        basis = "your saved setting"
    elif baller:
        base, basis = parent, "the folder that holds your 10.8 install and Popper"
    elif src_vpx and drive_of(src_vpx):
        base, basis = drive_of(src_vpx) + "\\vPinball", "the drive of your 10.8 install"
    else:
        base, basis = lay.DEFAULT_ROOT, "the usual folder"

    sub = suggested_subfolder(base, src_vpx)
    prog = lay.join_path(base, sub)
    unified = {"root": prog, "tables": lay.join_path(prog, "Tables")}
    default = {"root": prog, "tables": lay.join_path(base, "VPinballX Tables")}
    if saved.root and saved.kind == "default":
        default = {"root": _norm(saved.root), "tables": _norm(saved.tables) or default["tables"]}
    elif saved.root and saved.kind == "unified":
        unified = {"root": _norm(saved.root), "tables": lay.join_path(saved.root, "Tables")}

    if src_vpx:
        n_tables = len(list(Path(src_tables).glob('*.vpx'))) if src_tables and _exists(src_tables) else -1
        facts.append(f"10.8 install: {src_vpx}" + (f" ({n_tables} table{'' if n_tables == 1 else 's'} in {src_tables})" if n_tables >= 0 else ""))
    else:
        facts.append("No 10.8 install found yet (use Find the cabinet first).")
    if popper_db:
        facts.append(f"Popper database: {popper_db}")
    if baller:
        facts.append(f"{parent} already holds your 10.8 install and PinUPSystem, so everything lives under one folder.")

    # an install that is already there
    found: list[str] = []
    for cand in {unified["root"], default["root"], _norm(saved.root)} - {""}:
        if _exists(lay.join_path(cand, lay.EXE_NAME)):
            found.append(cand)
    for f in sorted(found):
        marker = inst.read_marker(Path(f))
        facts.append(f"VPX 10.9 is already installed in {f}" + (f" (version {marker['version']})" if marker.get("version") else "") + ".")
    app = lay.appdata_ini()
    if app is not None and app.is_file():
        facts.append(f"VPX 10.9 settings already exist: {app.parent}")

    fs = None
    try:
        probe = Path(unified["root"])
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        fs = core.windows_filesystem_type(probe)
    except Exception:  # noqa: BLE001 - best effort
        fs = None
    if fs:
        facts.append(f"{drive_of(unified['root']) or 'The drive'} is {fs}" + (" (hardlinks are possible)." if fs == "NTFS" else " (hardlinks need NTFS: use Copy)."))
    free = _free_bytes(unified["root"])
    if free is not None:
        facts.append(f"Free space on {drive_of(unified['root']) or 'that drive'}: {free / 1024 ** 3:.1f} GB.")

    recommended = "unified" if (baller or saved.kind == "unified" and saved.root) else "default"
    if recommended == "unified":
        why = (f"Your 10.8 install, Popper and DirectOutput already live under {base}, so 10.9 goes into its own folder there ({prog}): "
               "everything for 10.9 in one folder, easy to back up, and the tables stay on the same drive for hardlinks.")
    else:
        why = "VPX's own layout is what its authors recommend; nothing on this PC points to a single top-level folder."
    return {
        "recommended": recommended,
        "why": why,
        "basis": basis,
        "facts": facts,
        "unified": unified,
        "default": default,
        "installed_in": sorted(found),
        "chosen": {"kind": saved.kind if saved.root else "", "root": saved.root, "tables": saved.tables},
    }


# --------------------------------------------------------------------------- check and preview


def check(core: Any, state: Any, kind: str, root: str, tables: str = "") -> dict[str, Any]:
    """Errors, warnings and a picture of what the choice means.  Writes nothing."""

    errors: list[str] = []
    warnings: list[str] = []
    if kind not in KINDS:
        return {"ok": False, "errors": ["Choose Default or Unified."], "warnings": [], "tree": [], "launch": ""}
    root = _norm(root)
    tables = _norm(tables)
    if not root:
        errors.append("Enter the program folder." if kind == "default" else "Enter the top-level folder.")
    elif not looks_absolute(root):
        errors.append(f"{root} is not a full path (for example C:\\vPinball).")
    if kind == "default":
        if not tables:
            errors.append("Enter the Tables folder.")
        elif not looks_absolute(tables):
            errors.append(f"{tables} is not a full path (for example C:\\vPinball\\Tables).")
    layout = lay.make_layout(root, kind, tables)

    paths = state.paths
    sources = _sources(paths) if root else []
    if root and not errors:
        errs, notes = inst.check_root_vs_sources(Path(root), sources)
        errors.extend(errs)
        warnings.extend(notes)  # one line, naming the 10.8 folders that sit inside
        if kind == "default":
            if "\\program files" in root.replace("/", "\\").casefold():
                warnings.append("C:\\Program Files needs administrator rights. Start the wizard as administrator, or choose a folder outside Program Files.")
            if _under(tables, root):
                errors.append("Put the Tables folder outside the program folder, so updating the program never touches your tables.")
            terrs, _tn = inst.check_root_vs_sources(Path(tables), sources)
            for e in terrs:
                msg = e.replace("Choose a folder outside your VPX 10.8 install.", "Choose a Tables folder outside your VPX 10.8 install.")
                if msg not in errors:
                    errors.append(msg)
            src_tables = _norm(paths.get("source_tables", ""))
            if src_tables and lay.same_path(tables, src_tables):
                errors.append("The 10.9 Tables folder cannot be your 10.8 Tables folder.")

    src_tables = _norm(paths.get("source_tables", ""))
    t = layout.tables
    hardlink = None
    if src_tables and t and drive_of(src_tables) and drive_of(t):
        hardlink = drive_of(src_tables) == drive_of(t)
        if not hardlink:
            warnings.append(
                f"The 10.9 Tables folder is on {drive_of(t)} but your 10.8 tables are on {drive_of(src_tables)}. "
                "The table step will use Copy (hardlinks only work on one drive) and needs the free space for a full copy. "
                "Nothing in 10.8 is moved or changed."
            )
    if kind == "unified" and root and not errors:
        if not notes and _exists(root) and not _exists(lay.join_path(root, lay.EXE_NAME)):
            try:
                if any(Path(root).iterdir()):
                    warnings.append(f"{root} already has files in it. The wizard only adds its own folders and never overwrites the folders of your 10.8 install or Popper.")
            except OSError:
                pass
    existing = lay.join_path(root, lay.EXE_NAME) if root else ""
    if existing and _exists(existing):
        warnings.append(f"VPX 10.9 is already installed in {root}: the Install step will update it, keeping settings and tables.")
    prior = lay.layout_from_paths(paths)
    if prior.root and not lay.same_path(prior.root, root) and _exists(lay.join_path(prior.root, lay.EXE_NAME)):
        warnings.append(f"VPX 10.9 is installed in {prior.root}. Choosing a different folder does not move it: the next install goes to the new folder.")

    free = _free_bytes(t or root)
    tree = preview_tree(layout, sources_note=bool(sources))
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "tree": tree,
        "launch": layout.launch_line() if root else "",
        "settings": str(layout.settings_dir) if layout.settings_dir else "%APPDATA%\\VPinballX\\10.9",
        "tables": t,
        "hardlink": hardlink,
        "free_gb": round(free / 1024 ** 3, 1) if free is not None else None,
        "kind": kind,
    }


def preview_tree(layout: lay.Vpx109Layout, sources_note: bool = False) -> list[str]:
    """A small folder picture of the layout (plain text, shown in a box)."""

    root = layout.root or "<folder>"
    out: list[str] = []
    if layout.kind == "default":
        out.append(f"{root}\\                         VPX 10.9 program (from the release zip)")
        out.append(f"    VPinballX_BGFX64.exe, plugins\\, scripts\\, assets\\, docs\\ ...")
        out.append("")
        out.append("%APPDATA%\\VPinballX\\10.9\\            settings (VPinballX.ini), VPX's own place")
        out.append("")
        out.append(f"{layout.tables or '<tables folder>'}\\          your migrated tables, one folder each")
        out.append("    <Table name>\\<Table name>.vpx, pinmame\\, pupvideos\\, user\\ ...")
        out.append("")
        out.append("Start it with VPinballX_BGFX64.exe (no -PrefPath needed).")
    else:
        out.append(f"{root}\\                         the one top-level folder")
        out.append("    VPinballX_BGFX64.exe, plugins\\, scripts\\, assets\\, docs\\ ...   VPX 10.9 program")
        out.append("    Settings\\10.9\\VPinballX.ini                                 settings (used with -PrefPath)")
        out.append("    Tables\\<Table name>\\                                        your migrated tables, one folder each")
        out.append("    VPinballX.cmd                                                launcher that adds -PrefPath")
        if sources_note:
            out.append("    (your 10.8 folders such as VisualPinball and PinUPSystem are never written to)")
        out.append("")
        out.append("Start it with VPinballX.cmd, or with -PrefPath in Popper's launch line.")
    return out


# --------------------------------------------------------------------------- apply


def apply(core: Any, state: Any, data: dict[str, Any], kind: str, root: str, tables: str, now: str) -> dict[str, Any]:
    """Save the choice into the wizard's settings.  Moves nothing."""

    res = check(core, state, kind, root, tables)
    if not res["ok"]:
        raise ValueError(" ".join(res["errors"]))
    layout = lay.make_layout(_norm(root), kind, _norm(tables))
    with state.lock:
        state.paths["vpx109_root"] = layout.root
        state.paths["vpx109_pref_path"] = lay.APPDATA_VALUE if kind == "default" else ""
        state.paths["dest_tables"] = layout.tables
    data["layout"] = {"kind": kind, "root": layout.root, "tables": layout.tables, "at": now}
    if res.get("hardlink") is False and str(getattr(state, "options", {}).get("mode", "")) == "hardlink":
        setter = getattr(state, "set_transfer_mode", None)
        if callable(setter):
            try:
                setter("copy")
            except ValueError:
                pass
    return res


def restore(state: Any, data: dict[str, Any]) -> None:
    """Put a saved choice back into ``state.paths`` (a new session, or another browser)."""

    saved = data.get("layout")
    if not isinstance(saved, dict) or not saved.get("root"):
        return
    kind = saved.get("kind") if saved.get("kind") in KINDS else "unified"
    want_pref = lay.APPDATA_VALUE if kind == "default" else ""
    with state.lock:
        cur_root = state.paths.get("vpx109_root", "")
        cur_pref = state.paths.get("vpx109_pref_path", "")
        if lay.same_path(cur_root, saved["root"]) and (cur_pref == want_pref or (kind == "unified" and cur_pref)):
            return
        if cur_root and not lay.same_path(cur_root, saved["root"]):
            return  # the user set something else by hand; do not fight it
        state.paths["vpx109_root"] = saved["root"]
        state.paths["vpx109_pref_path"] = want_pref
        if saved.get("tables"):
            state.paths["dest_tables"] = saved["tables"]


# --------------------------------------------------------------------------- self test


def self_test(core: Any) -> None:
    import tempfile
    import threading

    class _S:
        def __init__(self, paths: dict[str, str]) -> None:
            self.paths = paths
            self.options: dict[str, Any] = {"mode": "hardlink"}
            self.lock = threading.RLock()
            self.mode_set = ""

        def set_transfer_mode(self, mode: str) -> dict[str, Any]:
            self.mode_set = mode
            self.options["mode"] = mode
            return {}

    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "vPinball"
        (base / "VisualPinball" / "Tables").mkdir(parents=True)
        (base / "PinUPSystem").mkdir()
        for n in ("A", "B"):
            (base / "VisualPinball" / "Tables" / f"{n}.vpx").write_bytes(b"V")
        st = _S({"source_vpx": str(base / "VisualPinball"), "source_tables": str(base / "VisualPinball" / "Tables"),
                 "source_popper_db": "", "vpx109_root": "", "vpx109_pref_path": "", "dest_tables": "x"})

        d = detect(core, st)
        assert d["recommended"] == "unified" and d["unified"]["root"] == str(base / "VPinballX"), d
        assert d["default"]["root"] == str(base / "VPinballX") and d["default"]["tables"] == str(base / "VPinballX Tables"), d
        assert suggested_subfolder(str(base), str(base / "VPinballX")) == "VPinballX-10.9"
        (base / "VPinballX").mkdir()
        (base / "VPinballX" / "other.txt").write_text("x")
        assert suggested_subfolder(str(base)) == "VPinballX-10.9", "a folder of something else is not reused"
        (base / "VPinballX" / lay.EXE_NAME).write_text("x")
        assert suggested_subfolder(str(base)) == "VPinballX", "an existing 10.9 install there is fine"
        import shutil as _sh

        _sh.rmtree(base / "VPinballX")
        assert any("PinUPSystem" in f for f in d["facts"]) and not d["installed_in"]

        # a flat folder with no Popper beside it: default is recommended
        solo = Path(td) / "VP108"
        (solo / "Tables").mkdir(parents=True)
        d2 = detect(core, _S({"source_vpx": str(solo), "source_tables": str(solo / "Tables"), "vpx109_root": "", "vpx109_pref_path": ""}))
        assert d2["recommended"] == "default", d2

        # unified: root alone, tables implied, -PrefPath in the launch line
        ok = check(core, st, "unified", str(base))
        assert ok["ok"], ok
        assert "-PrefPath" in ok["launch"] and ok["tables"].endswith("Tables") and any("VPinballX.cmd" in x for x in ok["tree"])
        # the unified root may hold the Baller folders, but not sit inside 10.8
        bad = check(core, st, "unified", str(base / "VisualPinball" / "New"))
        assert not bad["ok"] and "inside the 10.8 folder" in " ".join(bad["errors"])
        bad = check(core, st, "unified", "vPinball")
        assert not bad["ok"] and "full path" in " ".join(bad["errors"])

        # default: program folder + tables folder, no -PrefPath, settings in AppData
        dflt = check(core, st, "default", str(base / "VPinballX-10.9"), str(base / "Tables"))
        assert dflt["ok"], dflt
        assert "-PrefPath" not in dflt["launch"] and "%APPDATA%" in " ".join(dflt["tree"])
        for args, why in (
            ((str(base / "VPinballX-10.9"), ""), "Enter the Tables"),
            ((str(base / "VPinballX-10.9"), str(base / "VPinballX-10.9" / "Tables")), "outside the program folder"),
            ((str(base / "VPinballX-10.9"), str(base / "VisualPinball" / "Tables")), "10.8"),
        ):
            r = check(core, st, "default", *args)
            assert not r["ok"] and why in " ".join(r["errors"]), (args, r)

        # apply: saved into the settings, nothing created on disk
        before = sorted(p.name for p in base.iterdir())
        data: dict[str, Any] = {}
        res = apply(core, st, data, "default", str(base / "VPinballX-10.9"), str(base / "Tables"), "now")
        assert st.paths["vpx109_pref_path"] == "APPDATA" and st.paths["dest_tables"] == str(base / "Tables")
        assert lay.layout_from_paths(st.paths).kind == "default" and data["layout"]["kind"] == "default"
        assert sorted(p.name for p in base.iterdir()) == before, "choosing a layout must not create or move anything"
        apply(core, st, data, "unified", str(base), "", "now")
        assert st.paths["vpx109_pref_path"] == "" and st.paths["dest_tables"] == str(base) + os.sep + "Tables"
        try:
            apply(core, st, data, "unified", "relative", "", "now")
            raise AssertionError("bad folder accepted")
        except ValueError:
            pass

        # restore into a fresh session
        fresh = _S({"vpx109_root": "", "vpx109_pref_path": "", "dest_tables": ""})
        restore(fresh, data)
        assert fresh.paths["vpx109_root"] == str(base) and fresh.paths["vpx109_pref_path"] == ""
        data["layout"] = {"kind": "default", "root": str(base / "P"), "tables": str(base / "T"), "at": "x"}
        fresh2 = _S({"vpx109_root": "", "vpx109_pref_path": "", "dest_tables": ""})
        restore(fresh2, data)
        assert fresh2.paths["vpx109_pref_path"] == "APPDATA" and fresh2.paths["dest_tables"] == str(base / "T")
        other = _S({"vpx109_root": "D:\\mine", "vpx109_pref_path": "", "dest_tables": ""})
        restore(other, data)
        assert other.paths["vpx109_root"] == "D:\\mine", "a folder set by hand is not overwritten"

        # a different drive only switches the table step to Copy; it needs two drive letters, so test the helper
        assert drive_of("D:\\x") == "D:" and drive_of("/tmp/x") == ""
        assert _parent("C:\\vPinball\\VisualPinball") == "C:\\vPinball" and _parent("C:\\x") == "C:\\"
    print("vpx109_choose self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
