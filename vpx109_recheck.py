#!/usr/bin/env python3
"""VPX Migration Wizard: "Recheck all drive paths and path settings" (step 3).

Reads what the saved layout says and what is on the disk now, and lists every place where they differ, one item
each, so the user decides per item whether to fix it.  Nothing here writes: an item names a fix (``use-install``,
``write-launcher`` or ``popper``) that the page runs through the wizard's own endpoints after the user clicks it.

An item is ``{id, area, status, title, detail, fix}``: ``status`` is ``ok`` / ``warn`` / ``bad`` / ``info``, ``fix``
is ``None`` or ``{kind, label, root}``.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import vpx109_install as inst
import vpx109_layout as lay


def _item(id_: str, area: str, status: str, title: str, detail: str = "", fix: dict[str, str] | None = None) -> dict[str, Any]:
    return {"id": id_, "area": area, "status": status, "title": title, "detail": detail, "fix": fix}


def _parent(p: str) -> str:
    t = str(p or "").rstrip("\\/")
    i = max(t.rfind("\\"), t.rfind("/"))
    if i <= 0:
        return ""
    head = t[:i]
    return head + "\\" if len(head) == 2 and head[1] == ":" else head


def _build(folder: str) -> str:
    ver = lay.exe_version(Path(lay.join_path(folder, lay.EXE_NAME)))
    return f"build {ver[3]}" if ver else "build unknown"


def _tables_count(folder: str) -> int:
    try:
        return sum(1 for c in Path(lay.join_path(folder, "Tables")).iterdir() if c.is_dir())
    except OSError:
        return 0


def other_copies(root: str, pref_path: str = "", tables: str = "") -> list[str]:
    """Folders other than ``root`` that hold ``VPinballX_BGFX64.exe``: ``<root>\\VPinballX``, root's parent, the
    folder the settings folder or the Tables folder belongs to, and the sub-folders of root and of its parent
    that carry the wizard's marker, launcher or a ``Settings\\10.9`` folder."""

    cands: list[str] = []
    if root:
        cands.append(lay.join_path(root, "VPinballX"))
        parent = _parent(root)
        if parent and not lay.same_path(parent, root):
            cands.append(parent)
    pp = str(pref_path or "").strip()
    if pp and pp.casefold() not in {"appdata", "%appdata%"}:
        cands.append(_parent(_parent(pp)))
    if tables:
        cands.append(_parent(str(tables)))
    for base in {root, _parent(root)} - {""}:
        try:
            for c in sorted(Path(base).iterdir()):
                if c.is_dir() and ((c / inst.MARKER_NAME).is_file() or (c / inst.LAUNCHER_NAME).is_file() or (c / "Settings" / "10.9").is_dir()):
                    cands.append(str(c))
        except OSError:
            continue
    out: list[str] = []
    for c in cands:
        c = c.rstrip("\\/")
        if not c or (root and lay.same_path(c, root)) or any(lay.same_path(c, o) for o in out):
            continue
        if Path(lay.join_path(c, lay.EXE_NAME)).is_file():
            out.append(c)
    return out


def scan(
    layout: lay.Vpx109Layout,
    sources: dict[str, str],
    *,
    layout_check: dict[str, Any] | None = None,
    popper: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """The items.  ``sources``: the saved 10.8 folders (``source_vpx``, ``source_tables``, ``source_popper_db``);
    ``layout_check``: ``choose.check`` of the saved layout (drives, free space); ``popper``: ``popper_check``."""

    items: list[dict[str, Any]] = []
    root = layout.root
    if not root:
        return [_item("install", "10.9 install", "bad", "No install folder is set yet", "Choose the layout and folder above first.")]

    exe_here = Path(lay.join_path(root, lay.EXE_NAME)).is_file()
    others = other_copies(root, layout.pref_path, layout.tables_dir if layout.kind == "unified" else layout.tables)

    # 1. the install folder, and any other copy of VPX 10.9
    if exe_here:
        items.append(_item("install", "10.9 install", "ok", f"VPX 10.9 is in {root}", f"{_build(root)}."))
    elif others:
        items.append(_item("install", "10.9 install", "bad", f"No VPX 10.9 in {root}", "The saved install folder holds no VPinballX_BGFX64.exe, but another folder does (below)."))
    else:
        items.append(_item("install", "10.9 install", "warn", f"No VPX 10.9 in {root} yet", "Install it in step 3's install part, or correct the folder above."))
    for o in others:
        n = _tables_count(o)
        ini = Path(lay.join_path(o, "Settings", "10.9", lay.INI_NAME)).is_file()
        detail = (f"{_build(o)}; " + (f"{n} table folders" if n else "no tables") + "; "
                  + ("has its own Settings\\10.9\\VPinballX.ini" if ini else "no settings file") + ". "
                  + (f"The wizard uses {root} ({_build(root)})." if exe_here else "The wizard's saved folder holds no VPX."))
        items.append(_item("copy:" + o, "10.9 install", "warn", f"Another VPX 10.9 is in {o}", detail,
                           {"kind": "use-install", "label": f"Use {o}", "root": o}))

    # 2. a Tables folder that is not <root>\Tables in a Unified layout
    if layout.kind == "unified" and layout.tables_dir and not lay.same_path(layout.tables_dir, lay.join_path(root, "Tables")):
        parent_of_tables = _parent(layout.tables_dir)
        belongs = next((o for o in others if lay.same_path(o, parent_of_tables)), "")
        items.append(_item("tables-mismatch", "10.9 tables", "warn",
                           f"The Tables folder ({layout.tables_dir}) is not {lay.join_path(root, 'Tables')}",
                           "A Unified layout keeps its tables under the install folder. "
                           + (f"They sit under the VPX copy in {belongs}." if belongs else "Move them there, or choose the folder they are under as the install folder."),
                           {"kind": "use-install", "label": f"Use {belongs}", "root": belongs} if belongs else None))
    tdir = layout.tables
    if tdir:
        items.append(_item("tables", "10.9 tables", "ok" if Path(tdir).is_dir() else "info",
                           f"10.9 Tables folder: {tdir}", "" if Path(tdir).is_dir() else "It does not exist yet; the migration creates it."))

    # 3. the settings folder
    pref = layout.pref_path
    if pref:
        ini = Path(lay.join_path(pref, lay.INI_NAME))
        items.append(_item("settings", "10.9 settings", "ok" if ini.is_file() else "info",
                           f"Settings folder: {pref}", "" if ini.is_file() else "No VPinballX.ini there yet; VPX writes it the first time it starts."))

    # 4. the launcher (Unified)
    if layout.kind == "unified" and exe_here:
        cmd = Path(lay.join_path(root, inst.LAUNCHER_NAME))
        want = inst.launcher_text(layout)
        if not cmd.is_file():
            items.append(_item("launcher", "10.9 install", "warn", f"{inst.LAUNCHER_NAME} is missing in {root}",
                               "It starts VPX with this layout's settings folder (-PrefPath).",
                               {"kind": "write-launcher", "label": f"Write {inst.LAUNCHER_NAME}", "root": root}))
        else:
            try:
                have = cmd.read_text(encoding="utf-8", errors="replace")
            except OSError:
                have = ""
            if inst.LAUNCHER_MARK in have and have.replace("\r\n", "\n") != want.replace("\r\n", "\n"):
                items.append(_item("launcher", "10.9 install", "warn", f"{inst.LAUNCHER_NAME} in {root} points somewhere else", "The wizard's launcher no longer matches this layout.",
                                   {"kind": "write-launcher", "label": f"Rewrite {inst.LAUNCHER_NAME}", "root": root}))
            elif inst.LAUNCHER_MARK not in have:
                items.append(_item("launcher", "10.9 install", "info", f"{inst.LAUNCHER_NAME} in {root} is yours", "The wizard leaves a launcher it did not write alone."))
            else:
                items.append(_item("launcher", "10.9 install", "ok", f"{inst.LAUNCHER_NAME} is in {root}"))

    # 5. the 10.8 folders and the drives
    for key, label in (("source_vpx", "10.8 install"), ("source_tables", "10.8 Tables folder"), ("source_popper_db", "Popper's PUPDatabase.db")):
        val = str(sources.get(key) or "").strip()
        if not val:
            continue
        p = Path(val)
        ok = p.is_file() if key == "source_popper_db" else p.is_dir()
        items.append(_item("src:" + key, "10.8 folders", "ok" if ok else "bad", f"{label}: {val}", "" if ok else "Not found. Check it in step 1 (drive letters change after a restart or remount)."))
    if layout_check:
        for e in layout_check.get("errors", []):
            items.append(_item("check-error:" + e[:40], "folders and drives", "bad", e))
        for w in layout_check.get("warnings", []):
            items.append(_item("check-warn:" + w[:40], "folders and drives", "warn", w))
        if layout_check.get("hardlink") is True:
            items.append(_item("drive", "folders and drives", "ok", "The 10.8 tables and the 10.9 Tables folder are on the same drive: hardlinks possible."))
        if layout_check.get("free_gb") is not None:
            items.append(_item("free", "folders and drives", "info", f"{layout_check['free_gb']} GB free where the 10.9 tables go."))

    # 6. Popper's 10.9 emulator against this layout
    if popper is not None:
        probs = popper.get("problems") or []
        if not popper.get("found"):
            items.append(_item("popper", "PinUP Popper", "info", "No 10.9 emulator in Popper yet", "The PinUP Popper step adds it."))
        elif probs:
            lines = [str(p.get("label") or p.get("column") or p) + (f": {p.get('why')}" if isinstance(p, dict) and p.get("why") else "") for p in probs[:6]]
            items.append(_item("popper", "PinUP Popper", "warn", f"Popper's 10.9 emulator does not match this layout ({len(probs)} thing{'s' if len(probs) != 1 else ''})",
                               "; ".join(lines), {"kind": "popper", "label": "Review the Popper fix", "root": root} if popper.get("can_auto") else None))
        else:
            items.append(_item("popper", "PinUP Popper", "ok", "Popper's 10.9 emulator matches this layout"))
    return items


def summary(items: list[dict[str, Any]]) -> dict[str, int]:
    out = {"ok": 0, "warn": 0, "bad": 0, "info": 0}
    for it in items:
        out[it["status"]] = out.get(it["status"], 0) + 1
    return out


def self_test(core: Any = None) -> None:
    import tempfile

    def touch(p: Path, text: str = "x") -> None:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "vPinball"
        real = base / "VPinballX"
        touch(real / lay.EXE_NAME, "exe")
        (real / "Tables" / "T1").mkdir(parents=True)
        touch(real / "Settings" / "10.9" / lay.INI_NAME)
        touch(base / lay.EXE_NAME, "exe2")  # the stray second copy, as on the author's cabinet

        # saved root is the parent while the tables live under the real copy
        wrong = lay.layout_from_values(str(base), "", str(real / "Tables"))
        its = scan(wrong, {})
        by = {i["id"]: i for i in its}
        assert by["install"]["status"] == "ok"
        cp = by["copy:" + str(real)]
        assert cp["status"] == "warn" and cp["fix"]["kind"] == "use-install" and cp["fix"]["root"] == str(real), cp
        assert "1 table folders" in cp["detail"] and "own Settings" in cp["detail"], cp["detail"]
        assert by["tables-mismatch"]["fix"]["root"] == str(real), by["tables-mismatch"]
        assert by["launcher"]["fix"]["kind"] == "write-launcher"

        # saved root is the real copy: the parent's exe shows as the other copy
        right = lay.layout_from_values(str(real), "")
        its2 = {i["id"]: i for i in scan(right, {})}
        assert "tables-mismatch" not in its2 and its2["copy:" + str(base)]["fix"]["root"] == str(base), list(its2)

        # the launcher the wizard writes matches; a changed one is offered again; the user's own is left alone
        (real / inst.LAUNCHER_NAME).write_bytes(inst.launcher_text(right).encode("utf-8"))
        assert {i["id"]: i for i in scan(right, {})}["launcher"]["status"] == "ok"
        (real / inst.LAUNCHER_NAME).write_bytes((inst.launcher_text(right).replace("Settings", "Elsewhere")).encode("utf-8"))
        assert {i["id"]: i for i in scan(right, {})}["launcher"]["fix"]["kind"] == "write-launcher"
        (real / inst.LAUNCHER_NAME).write_bytes(b"@echo mine\r\n")
        assert {i["id"]: i for i in scan(right, {})}["launcher"]["status"] == "info"

        # nothing installed in the saved folder, another one has it
        empty = Path(td) / "empty"
        empty.mkdir()
        gone = {i["id"]: i for i in scan(lay.layout_from_values(str(empty), ""), {})}
        assert gone["install"]["status"] == "warn" and not [k for k in gone if k.startswith("copy:")]

        # sources, drives and Popper
        its3 = {i["id"]: i for i in scan(right, {"source_vpx": str(Path(td) / "VP108"), "source_tables": str(real / "Tables")},
                                         layout_check={"errors": [], "warnings": ["x on another drive"], "hardlink": False, "free_gb": 12},
                                         popper={"found": True, "can_auto": True, "problems": [{"label": "Launch script", "why": "starts another exe"}]})}
        assert its3["src:source_vpx"]["status"] == "bad" and its3["src:source_tables"]["status"] == "ok"
        assert its3["popper"]["fix"]["kind"] == "popper" and "starts another exe" in its3["popper"]["detail"]
        assert its3["free"]["status"] == "info" and any(k.startswith("check-warn") for k in its3)
        assert summary(list(its3.values()))["bad"] == 1
        assert {i["id"]: i for i in scan(lay.layout_from_values("", ""), {})}["install"]["status"] == "bad"
    print("vpx109_recheck self-test passed")


if __name__ == "__main__":
    self_test()
