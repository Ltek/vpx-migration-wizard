#!/usr/bin/env python3
"""VPX Migration Wizard: single-folder VPX 10.9 layout (Ltek additions).

Everything the wizard adds on top of sharkusk/vpx109-migrator lives here, so that
``migrate_vpx109.py`` and ``migrate_vpx109_ui.py`` only need small hooks and upstream
changes keep merging cleanly.  Standard library only (Python 3.9+).

Two layouts (``kind``) are supported::

    unified   <root>\\                         VPX 10.9 program (release zip, unchanged)
              <root>\\Settings\\10.9\\          VPinballX.ini (used with -PrefPath)
              <root>\\Tables\\<Table>\\         migrated tables

    default   <root>\\                         VPX 10.9 program (any folder)
              %APPDATA%\\VPinballX\\10.9\\      VPinballX.ini (VPX's own place, no -PrefPath)
              <tables>\\<Table>\\                migrated tables (a folder the user picks)

The kind is stored in the existing ``pref_path`` setting: the value ``APPDATA`` means "default".
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

EXE_NAME = "VPinballX_BGFX64.exe"
INI_NAME = "VPinballX.ini"
POPPER_INI_NAME = "VPinballX_Popper.ini"
DEFAULT_ROOT = "C:\\vPinball"


# --------------------------------------------------------------------------- paths


def _sep_for(text: str) -> str:
    """Use backslashes for Windows-style paths even when running on another OS (tests, previews)."""

    if "\\" in text or (len(text) > 1 and text[1] == ":"):
        return "\\"
    return os.sep


def join_path(base: str, *parts: str) -> str:
    """Join with the separator style of ``base`` (``C:\\vPinball`` stays backslash-separated)."""

    sep = _sep_for(base)
    out = base.rstrip("\\/")
    for part in parts:
        out = f"{out}{sep}{part.strip(chr(92) + '/')}"
    return out


def same_path(a: str | Path, b: str | Path) -> bool:
    def norm(x: str | Path) -> str:
        return str(x).strip().strip('"').replace("/", "\\").rstrip("\\").casefold()

    return norm(a) == norm(b)


# --------------------------------------------------------------------------- layout


APPDATA_VALUE = "APPDATA"  # stored in ``pref_path`` for the "default" layout


@dataclass
class Vpx109Layout:
    """Where the 10.9 install lives (``kind`` is ``unified`` or ``default``)."""

    root: str  # e.g. C:\vPinball ("" = not configured)
    pref_path: str  # unified: C:\vPinball\Settings\10.9; default: "" (= %APPDATA%\VPinballX\10.9)
    kind: str = "unified"
    tables_dir: str = ""  # default layout: the Tables folder chosen; unified: set only when it is not <root>\Tables

    @property
    def configured(self) -> bool:
        return bool(self.root or self.pref_path)

    @property
    def exe(self) -> str:
        return join_path(self.root, EXE_NAME) if self.root else EXE_NAME

    @property
    def tables(self) -> str:
        if self.kind == "default" or self.tables_dir:
            return self.tables_dir
        return join_path(self.root, "Tables") if self.root else ""

    @property
    def pref_value(self) -> str:
        """What is saved in the ``pref_path`` setting."""

        return APPDATA_VALUE if self.kind == "default" else self.pref_path

    @property
    def settings_dir(self) -> Path | None:
        """The folder holding ``VPinballX.ini`` (the AppData one for the default layout)."""

        if self.pref_path:
            return Path(self.pref_path)
        app = appdata_ini()
        return app.parent if app is not None else None

    @property
    def ini(self) -> str:
        """The ``VPinballX.ini`` VPX reads: ``<pref_path>\\VPinballX.ini`` or the AppData default."""

        if self.pref_path:
            return join_path(self.pref_path, INI_NAME)
        return appdata_ini_label()

    @property
    def popper_ini(self) -> str:
        if self.pref_path:
            return join_path(self.pref_path, POPPER_INI_NAME)
        return appdata_ini_label().replace(INI_NAME, POPPER_INI_NAME)

    @property
    def settings_label(self) -> str:
        return self.pref_path or "%APPDATA%\\VPinballX\\10.9"

    def launch_line(self, table: str = "[GAMEFULLNAME]", popper_ini: bool = False) -> str:
        parts = [f'"{self.exe}"']
        if self.pref_path:
            parts.append(f'-PrefPath "{self.pref_path}"')
        if popper_ini:
            parts.append(f'-Ini "{self.popper_ini}"')
        parts.append(f'-play "{table}"')
        return " ".join(parts)


def default_pref_path(root: str) -> str:
    return join_path(root, "Settings", "10.9") if root else ""


def appdata_ini_label() -> str:
    return "%APPDATA%\\VPinballX\\10.9\\" + INI_NAME


def appdata_ini() -> Path | None:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return Path(appdata) / "VPinballX" / "10.9" / INI_NAME


def layout_from_values(root: Any = "", pref_path: Any = "", tables: Any = "") -> Vpx109Layout:
    """Build a layout from the settings.

    A root alone implies the unified layout (``<root>\\Settings\\10.9``); ``pref_path = APPDATA`` means
    the default layout, whose Tables folder is ``tables``.
    """

    r = str(root or "").strip().strip('"')
    p = str(pref_path or "").strip().strip('"')
    if p.casefold() in {"appdata", "%appdata%"}:
        return Vpx109Layout(root=r, pref_path="", kind="default", tables_dir=str(tables or "").strip().strip('"'))
    if r and not p:
        p = default_pref_path(r)
    # the unified layout keeps its Tables in the install folder, unless the 10.9 Tables folder was set elsewhere:
    # then that is the folder (Popper's Games Folder and every check use it, never a <root>\Tables that is not there)
    t = str(tables or "").strip().strip('"')
    return Vpx109Layout(root=r, pref_path=p, tables_dir=t if t and r and not same_path(t, join_path(r, "Tables")) else "")


def find_install(root: str, pref_path: str = "", tables: str = "", is_file: Any = None) -> str:
    """The folder that really holds ``VPinballX_BGFX64.exe``: ``root`` when it does, else the first of the
    settings folder's install (``<x>\\Settings\\10.9`` -> ``<x>``), ``<root>\\VPinballX``, the 10.9 Tables
    folder's parent.  ``""`` when none has it (not installed yet, or not on this PC)."""

    has = is_file or (lambda p: Path(p).is_file())
    cands: list[str] = []
    if root:
        cands.append(root)
    pp = str(pref_path or "").strip()
    if pp and pp.casefold() not in {"appdata", "%appdata%"}:
        parts = Path(pp.replace("\\", "/")).parts
        if len(parts) >= 3 and parts[-2].casefold() == "settings":
            cands.append(str(pp).rsplit("\\", 2)[0] if "\\" in pp else str(Path(pp).parent.parent))
    if root:
        cands.append(join_path(root, "VPinballX"))
    if tables:
        cands.append(str(tables).rsplit("\\", 1)[0] if "\\" in str(tables) else str(Path(tables).parent))
    for c in cands:
        if c and has(join_path(c, EXE_NAME)):
            return c
    return ""


def layout_from_args(args: Any) -> Vpx109Layout:
    return layout_from_values(
        getattr(args, "vpx109_root", None),
        getattr(args, "vpx109_pref_path", None),
        getattr(args, "dest_tables", None),
    )


def layout_from_paths(paths: dict[str, str]) -> Vpx109Layout:
    """The layout described by the web UI / config path settings."""

    return layout_from_values(paths.get("vpx109_root", ""), paths.get("vpx109_pref_path", ""), paths.get("dest_tables", ""))


def make_layout(root: str, kind: str, tables: str = "") -> Vpx109Layout:
    """A layout of the given kind (``unified`` or ``default``)."""

    if kind == "default":
        return layout_from_values(root, APPDATA_VALUE, tables)
    return layout_from_values(root, "")


def appdata_base() -> Path | None:
    app = os.environ.get("APPDATA")
    return Path(app) / "VPinballX" if app else None


def work_dir(layout: Vpx109Layout, name: str) -> Path:
    """A folder the wizard writes its own files into (audit logs, reports): the install folder for the
    unified layout, ``%APPDATA%\\VPinballX`` for the default one (the program folder may be read-only)."""

    if layout.kind == "default":
        base = appdata_base()
        if base is not None:
            return base / name
    return Path(layout.root) / name


def state_dir(layout: Vpx109Layout) -> Path | None:
    """Where ``migration-status.json`` lives."""

    if layout.kind == "default":
        base = appdata_base()
        return base / "VPX Migration Wizard" if base is not None else None
    return Path(layout.root) if layout.root else None


_active: Vpx109Layout = Vpx109Layout("", "")


def set_active(layout: Vpx109Layout | None) -> None:
    """Remember the layout for the wording in reports and checklists (display text only)."""

    global _active
    _active = layout or Vpx109Layout("", "")


def active() -> Vpx109Layout:
    return _active


# --------------------------------------------------------------------------- ini lookup


def ini_search_order(
    explicit: Path | None, pref_path: str | Path | None
) -> list[Path]:
    """Order in which VPX 10.9's ``VPinballX.ini`` is looked for.

    explicit path -> ``<pref_path>\\VPinballX.ini`` -> ``%APPDATA%\\VPinballX\\10.9\\VPinballX.ini``.
    ``<dest_tables parent>\\VPinballX.ini`` is no longer a candidate: with a single-folder
    install that file would switch VPX to the shared-folder ("AppOnly") layout.
    """

    out: list[Path] = []
    if explicit is not None:
        out.append(Path(explicit))
    if pref_path:
        out.append(Path(str(pref_path)) / INI_NAME)
    app = appdata_ini()
    if app is not None:
        out.append(app)
    return out


def find_ini(explicit: Path | None, pref_path: str | Path | None) -> Path | None:
    if explicit is not None:
        return Path(explicit)
    for cand in ini_search_order(None, pref_path):
        if cand.is_file():
            return cand
    return None


def apponly_ini(root: str | Path | None) -> Path | None:
    """``<root>\\VPinballX.ini`` exists: VPX then keeps everything in one shared ``user\\`` folder."""

    if not root:
        return None
    cand = Path(str(root)) / INI_NAME
    return cand if cand.is_file() else None


def ini_outside_pref_note(chosen: Path | None, layout: Vpx109Layout) -> str:
    """Note shown when the checked ini is not the one VPX reads with ``-PrefPath``."""

    if chosen is None or not layout.pref_path:
        return ""
    if same_path(chosen, join_path(layout.pref_path, INI_NAME)):
        return ""
    return (
        f"This file is not the one VPX reads. With the launcher VPX uses {layout.ini}. "
        "Apply the fixes and save the fixed file there, or fix that file directly."
    )


RC_BUILD = 7447  # VPX 10.9.0 Release Candidate: no more raw keyboard input mode ([Input] RawKeyboard is gone)


_EXE_VER: dict[tuple[str, int, int], tuple[int, int, int, int] | None] = {}


def exe_version(path: Path) -> tuple[int, int, int, int] | None:
    """The file version of a Windows exe (``(10, 9, 0, 7447)`` for VPX 10.9 build 7447) from its
    VS_FIXEDFILEINFO, read on any OS.  Cached on the file's size and time (the exe is large)."""

    import struct

    try:
        st = path.stat()
    except OSError:
        return None
    key = (str(path), st.st_size, st.st_mtime_ns)
    if key not in _EXE_VER:
        ver = None
        try:
            data = path.read_bytes()
            i = data.rfind(b"\xbd\x04\xef\xfe")  # VS_FIXEDFILEINFO.dwSignature (the resources sit at the end)
            if 0 <= i and i + 16 <= len(data):
                _sig, _struc, ms, ls = struct.unpack_from("<4I", data, i)
                ver = (ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF)
        except OSError:
            ver = None
        _EXE_VER.clear()
        _EXE_VER[key] = ver
    return _EXE_VER[key]


def installed_version(layout: Vpx109Layout) -> tuple[int, int, int, int] | None:
    """The installed VPX 10.9 exe's version, or None."""

    root = Path(layout.root) if layout.root else None
    return exe_version(root / EXE_NAME) if root is not None and (root / EXE_NAME).is_file() else None


def installed_build(layout: Vpx109Layout) -> int | None:
    """The VPX 10.9 build in this layout (7447): from the exe itself first (always right, also after an
    update made by hand), then the wizard's install marker, then VPX's own log."""

    import json

    root = Path(layout.root) if layout.root else None
    if root is None or not (root / EXE_NAME).is_file():
        return None
    ev = installed_version(layout)
    if ev is not None and ev[:2] == (10, 9) and ev[3] > 0:
        return ev[3]
    try:
        ver = str(json.loads((root / "vpx-wizard-install.json").read_text(encoding="utf-8")).get("version") or "")
    except (OSError, ValueError):
        ver = ""
    m = re.match(r"^\d+\.\d+\.\d+-(\d+)", ver) or re.search(r"\bRev\.\s*(\d+)", ver)
    if m:
        return int(m.group(1))
    for d in (layout.settings_dir, root):
        log = d / "vpinball.log" if d is not None else None
        try:
            head = log.open(encoding="utf-8", errors="replace").read(4096) if log is not None and log.is_file() else ""
        except OSError:
            head = ""
        m = re.search(r"Starting VPX - v10\.9[^\n]*?Rev\.\s*(\d+)", head)
        if m:
            return int(m.group(1))
    return None


def current_fixes(layout: Vpx109Layout, fixes: list[Any]) -> list[Any]:
    """Drop Health Check fixes the installed build no longer has: ``RawKeyboard`` from build 7447 on."""

    b = installed_build(layout)
    if b is not None and b >= RC_BUILD:
        return [f for f in fixes if getattr(f, "fix_id", getattr(f, "id", "")) != "raw_keyboard"]
    return fixes


def health_warnings(layout: Vpx109Layout, chosen: Path | None) -> list[str]:
    """Layout problems to show next to the ``VPinballX.ini`` health check."""

    warnings: list[str] = []
    if not layout.configured:
        return warnings
    stray = apponly_ini(layout.root)
    if stray is not None:
        warnings.append(
            f"{stray} exists next to the VPX 10.9 program. VPX then keeps all tables in one shared "
            "'user' folder and ignores each table's own VPReg.stg. Move it to "
            f"{layout.pref_path or 'Settings'} (or delete it) and start VPX with the launcher."
        )
    pref_ini = Path(layout.pref_path) / INI_NAME if layout.pref_path else None
    app = appdata_ini()
    if pref_ini is not None and not pref_ini.is_file() and app is not None and app.is_file():
        warnings.append(
            f"{pref_ini} is missing but {app} exists: VPX 10.9 was started without -PrefPath. "
            "Install step 'Settings' copies the AppData settings into the new folder."
        )
    note = ini_outside_pref_note(chosen, layout)
    if note:
        warnings.append(note)
    return warnings


def copy_ini_to_pref(chosen: Path, layout: Vpx109Layout) -> tuple[Path, Path | None]:
    """Save a (fixed) user-supplied ``VPinballX.ini`` as ``<pref_path>\\VPinballX.ini``.

    An existing file there is kept as ``VPinballX.ini.bak-<stamp>`` first.  Returns
    ``(destination, backup or None)``.
    """

    import shutil
    from datetime import datetime

    if not layout.pref_path:
        raise ValueError("No settings folder is configured (set the install folder first).")
    chosen = Path(chosen)
    if not chosen.is_file():
        raise ValueError(f"{chosen} does not exist.")
    dest_dir = Path(layout.pref_path)
    dest = dest_dir / INI_NAME
    if same_path(chosen, dest):
        raise ValueError("That file already is the settings file.")
    dest_dir.mkdir(parents=True, exist_ok=True)
    backup: Path | None = None
    if dest.is_file():
        backup = dest.with_name(f"{INI_NAME}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(dest, backup)
    shutil.copy2(chosen, dest)
    return dest, backup


# --------------------------------------------------------------------------- safer transfers

# Windows stops at 260 characters including the terminating NUL, so 259 is the longest usable path.
# VPX, PinMAME, B2S and Popper can't be assumed to handle longer ones even with long paths switched on.
MAX_PATH_CHARS = 259
MAX_DIR_CHARS = 247
TMP_EXTRA = len(".") + len(".migrate_tmp")  # temp copy is "<dir>\\.<name>.migrate_tmp"
LONG_PATH_MARK = "Paths too long"

# files that hold high scores and settings: always checked with SHA-256 after a copy
_STATE_SUFFIXES = {".nv", ".cfg", ".ini", ".info", ".stg"}
_STATE_NAMES = {"vpreg.stg", "alias.txt"}
_STATE_DIRS = {"nvram", "cfg"}

_verify_all = False


def set_verify_all(flag: bool) -> None:
    global _verify_all
    _verify_all = bool(flag)


def verify_all() -> bool:
    return _verify_all


def needs_hash(path: Path) -> bool:
    name = path.name.casefold()
    if name in _STATE_NAMES or path.suffix.casefold() in _STATE_SUFFIXES:
        return True
    return any(part.casefold() in _STATE_DIRS for part in path.parent.parts[-2:])


def sha256_file(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_copied_file(source: Path, copy: Path) -> None:
    """Raise ``OSError`` when ``copy`` is not a faithful copy of ``source``.

    Size is always compared. Play-state files (nvram, cfg, ini, VPReg.stg, .info, alias.txt) are
    compared by SHA-256; so is everything else when the "check every copied file" option is on.
    """

    if source.stat().st_size != copy.stat().st_size:
        raise OSError(f"copy check failed (size differs): {source.name}")
    if (_verify_all or needs_hash(source)) and sha256_file(source) != sha256_file(copy):
        raise OSError(f"copy check failed (content differs): {source.name}")


def link_is_same(source: Path, dest: Path) -> bool:
    try:
        return os.path.samefile(source, dest)
    except OSError:
        return False


def long_path_findings(dest: Path, source: Path | None, is_dir: bool) -> list[tuple[int, str]]:
    """``(length, path)`` for every destination path of this transfer at or over the limit."""

    out: list[tuple[int, str]] = []
    base = str(dest)
    sep = _sep_for(base)

    def check(full: str, directory: str) -> None:
        if len(full) > MAX_PATH_CHARS or len(directory) > MAX_DIR_CHARS:
            out.append((len(full), full))
        elif len(full) + TMP_EXTRA > MAX_PATH_CHARS:  # the temp name used while copying is longer
            out.append((len(full) + TMP_EXTRA, full))

    if is_dir and source is not None and source.is_dir():
        for directory, _dirs, files in os.walk(source):
            rel = os.path.relpath(directory, source)
            target_dir = base if rel == "." else base + sep + rel.replace(os.sep, sep)
            if not files and len(target_dir) > MAX_DIR_CHARS:
                out.append((len(target_dir), target_dir))
            for filename in files:
                check(target_dir + sep + filename, target_dir)
    else:
        check(base, base[: base.rfind(sep)] if sep in base else "")
    return out


def flag_long_paths(plans: Any) -> int:
    """Add an "Action needed" note to every table with too-long destination paths (idempotent).

    Such a table is left unselected: it fails partway through the copy with a raw Windows error
    otherwise.  The user can still tick it after reading the note.  Returns the table count.
    """

    flagged = 0
    for plan in plans:
        plan.warnings[:] = [w for w in plan.warnings if not w.startswith(LONG_PATH_MARK)]
        found: list[tuple[int, str]] = []
        for tr in plan.transfers:
            if tr.action == "REMOVE":
                continue
            src = tr.source
            is_dir = bool(src is not None and src.is_dir())
            found.extend(long_path_findings(tr.dest, src, is_dir))
        plan.path_too_long = len(found)
        if not found:
            continue
        found.sort(reverse=True)
        worst = found[0]
        plan.warnings.append(
            f"{LONG_PATH_MARK}: {len(found)} file(s) over {MAX_PATH_CHARS} characters, longest "
            f"{worst[0]}: {worst[1]}. The wizard can copy it, but VPX and Popper may not open files that deep "
            "(unless Windows long paths are on). Better: shorten the table's folder name or use a shorter install "
            "folder, then scan again."
        )
        plan.selected = False
        flagged += 1
    return flagged


# --------------------------------------------------------------------------- wording


def settings_text_html() -> str:
    lay = active()
    return f"<code>{_esc(lay.ini)}</code>"


def install_note_html(root_label: str) -> str:
    """Checklist item 'verify VPX 10.9 is installed' (HTML)."""

    lay = active()
    if lay.configured:
        return (
            f"Verify VPX 10.9 x64 (BGFX) is installed in <code>{_esc(lay.root or root_label)}</code> "
            f"(the Install step does this). Start it with <code>VPinballX.cmd</code> or with "
            f"<code>-PrefPath \"{_esc(lay.pref_path)}\"</code> so it reads <code>{_esc(lay.ini)}</code>. "
            "Never put a <code>VPinballX.ini</code> next to the exe."
        )
    return (
        f"Verify VPX 10.9 x64 (BGFX) is installed in <code>{_esc(root_label)}</code> alongside the existing 10.8 install "
        "(if not already installed, install and launch it once so it creates "
        "<code>%APPDATA%\\VPinballX\\10.9\\VPinballX.ini</code>). Settings stay isolated from 10.8; for a custom local "
        "folder pass <code>-PrefPath \"&lt;folder&gt;\"</code> instead of placing an empty <code>VPinballX.ini</code> next to the exe."
    )


def popper_launch_html() -> str:
    """The Popper ``-Ini`` launch example used in the dual-mode (.nix) checklist item."""

    lay = active()
    ini = lay.popper_ini if lay.configured else "%APPDATA%\\VPinballX\\10.9\\" + POPPER_INI_NAME
    pref = f'-PrefPath "{lay.pref_path}" ' if lay.pref_path else ""
    return f'<code>{_esc(pref)}-Ini "{_esc(ini)}" -play "[GAMEFULLNAME]"</code>'


def install_note_cli(root_label: str, source_vpx: str) -> str:
    lay = active()
    if lay.configured:
        return (
            f"  1. Verify VPX 10.9 x64 (BGFX) is installed in {lay.root or root_label}\n"
            f"     (the Install step does this). Start it with VPinballX.cmd or with\n"
            f"     -PrefPath \"{lay.pref_path}\" so it reads {lay.ini}.\n"
            "     Never place a VPinballX.ini next to the exe."
        )
    return (
        f"  1. Verify VPX 10.9 x64 (BGFX) is installed in {root_label} alongside {source_vpx}\n"
        "     (if not already installed, install and launch it once so it creates\n"
        "     %AppData%\\VPinballX\\10.9\\VPinballX.ini isolated from 10.8). To use a\n"
        "     custom local settings folder instead, pass -PrefPath \"<folder>\" (do not\n"
        "     place an empty VPinballX.ini next to the exe)."
    )


def popper_emulator_cli() -> str:
    lay = active()
    if lay.configured:
        return (
            f"  3. In Popper, add a new emulator. Point it at {lay.root}. Do not reuse\n"
            "     Scripts\\vpx_launch.bat. Launch with:\n"
            f"       {lay.launch_line()}\n"
            "     Turn on subfolder scanning when importing tables."
        )
    return (
        "  3. In Popper, add a new emulator. Point it at {root}. Do not reuse\n"
        "     Scripts\\vpx_launch.bat. Launch VPinballX_BGFX64.exe with -play \"[GAMEFULLNAME]\".\n"
        "     Turn on subfolder scanning when importing tables."
    )


def _esc(s: str) -> str:
    return (
        s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def suggest_tables_folder(root: str) -> str:
    return join_path(root, "Tables") if root else ""


# --------------------------------------------------------------------------- self test


def self_test() -> None:
    have = {r"C:\vPinball\VPinballX\VPinballX_BGFX64.exe"}
    fi = lambda p: p in have  # noqa: E731
    assert find_install(r"C:\vPinball", r"C:\vPinball\VPinballX\Settings\10.9", "", fi) == r"C:\vPinball\VPinballX"
    assert find_install(r"C:\vPinball", "", r"C:\vPinball\VPinballX\Tables", fi) == r"C:\vPinball\VPinballX"
    assert find_install(r"C:\vPinball", "", "", fi) == r"C:\vPinball\VPinballX"
    assert find_install(r"C:\vPinball\VPinballX", "", "", fi) == r"C:\vPinball\VPinballX"
    assert find_install(r"D:\x", "", "", fi) == ""
    import tempfile

    # path joining keeps Windows style on any host
    assert join_path("C:\\vPinball", "Settings", "10.9") == "C:\\vPinball\\Settings\\10.9"
    assert join_path("C:\\vPinball\\", "Tables") == "C:\\vPinball\\Tables"
    assert default_pref_path("C:\\vPinball") == "C:\\vPinball\\Settings\\10.9"
    assert same_path("C:\\vPinball\\Settings\\10.9\\", "c:/vpinball/settings/10.9")

    lay = layout_from_values("C:\\vPinball", "")
    assert lay.pref_path == "C:\\vPinball\\Settings\\10.9"
    # Health Check fixes the installed build no longer has: RawKeyboard went away in build 7447
    with tempfile.TemporaryDirectory() as td:
        r = Path(td); (r / EXE_NAME).write_bytes(b"x")
        lt = layout_from_values(str(r), "")
        class _F:
            def __init__(self, i): self.id = i
        assert installed_version(lt) is None  # b"x" has no version resource: the marker / log decide
        (r / "vpx-wizard-install.json").write_text('{"version": "10.9.0-7328-01908a0fb"}', encoding="utf-8")
        assert installed_build(lt) == 7328 and [f.id for f in current_fixes(lt, [_F("raw_keyboard"), _F("x")])] == ["raw_keyboard", "x"]
        (r / "vpx-wizard-install.json").write_text('{"version": "10.9.0-7447-53174468b"}', encoding="utf-8")
        assert installed_build(lt) == 7447 and [f.id for f in current_fixes(lt, [_F("raw_keyboard"), _F("x")])] == ["x"]
    assert lay.exe == "C:\\vPinball\\VPinballX_BGFX64.exe"
    assert lay.tables == "C:\\vPinball\\Tables"
    assert lay.ini == "C:\\vPinball\\Settings\\10.9\\VPinballX.ini"
    line = lay.launch_line()
    assert line == (
        '"C:\\vPinball\\VPinballX_BGFX64.exe" -PrefPath "C:\\vPinball\\Settings\\10.9" -play "[GAMEFULLNAME]"'
    ), line
    assert "-Ini" in lay.launch_line(popper_ini=True)
    assert not Vpx109Layout("", "").configured
    assert layout_from_values("", "D:\\prefs").pref_path == "D:\\prefs"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        pref = root / "Settings" / "10.9"
        pref.mkdir(parents=True)
        appdata = root / "AppData"
        (appdata / "VPinballX" / "10.9").mkdir(parents=True)
        app_ini = appdata / "VPinballX" / "10.9" / INI_NAME
        app_ini.write_text("[Player]\n", encoding="utf-8")
        old = os.environ.get("APPDATA")
        os.environ["APPDATA"] = str(appdata)
        try:
            # AppData is the fallback when pref_path has no file yet
            assert find_ini(None, pref) == app_ini
            (pref / INI_NAME).write_text("[Player]\n", encoding="utf-8")
            assert find_ini(None, pref) == pref / INI_NAME  # pref_path wins
            assert find_ini(Path("X.ini"), pref) == Path("X.ini")  # explicit wins
            # <root>\VPinballX.ini is never a candidate, but it is reported
            (root / INI_NAME).write_text("", encoding="utf-8")
            assert all(root / INI_NAME != p for p in ini_search_order(None, pref))
            layout = Vpx109Layout(str(root), str(pref))
            warns = health_warnings(layout, pref / INI_NAME)
            assert any("shared" in w for w in warns), warns
            (root / INI_NAME).unlink()
            assert health_warnings(layout, pref / INI_NAME) == []
            # started without -PrefPath: AppData has the file, pref does not
            (pref / INI_NAME).unlink()
            assert any("without -PrefPath" in w for w in health_warnings(layout, app_ini))
            # a user-supplied file outside pref_path gets the note
            (pref / INI_NAME).write_text("", encoding="utf-8")
            assert "not the one VPX reads" in ini_outside_pref_note(app_ini, layout)
            assert ini_outside_pref_note(pref / INI_NAME, layout) == ""
            # saving a fixed copy into pref_path keeps a backup of what was there
            dest, bak = copy_ini_to_pref(app_ini, layout)
            assert dest == pref / INI_NAME and bak is not None and bak.is_file()
            assert dest.read_text(encoding="utf-8") == app_ini.read_text(encoding="utf-8")
            try:
                copy_ini_to_pref(dest, layout)
                raise AssertionError("copying onto itself must be refused")
            except ValueError:
                pass
        finally:
            if old is None:
                os.environ.pop("APPDATA", None)
            else:
                os.environ["APPDATA"] = old

    print("vpx109_layout self-test passed")


def integration_self_test(core: Any) -> None:
    """Checks that need the migrator module (``migrate_vpx109``); called from its ``--self-test``."""

    import argparse
    import tempfile

    self_test()
    old_app = os.environ.get("APPDATA")
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        os.environ["APPDATA"] = str(base / "AppData")
        try:
            # 1. config file round trip
            text = core.render_config_ini(
                {}, vpx109_root="C:\\vPinball", vpx109_pref_path="C:\\vPinball\\Settings\\10.9"
            )
            assert "[vpx109]" in text and "root = C:\\vPinball" in text, text
            cfg_path = base / "cfg.ini"
            cfg_path.write_text(text, encoding="utf-8")
            cfg = core.load_config_ini(cfg_path)
            assert cfg.vpx109 == {
                "root": "C:\\vPinball",
                "pref_path": "C:\\vPinball\\Settings\\10.9",
            }, cfg.vpx109
            args = argparse.Namespace(vpx109_root=None, vpx109_pref_path=None)
            core.apply_config_to_args(args, cfg, set())
            assert args.vpx109_root == "C:\\vPinball"
            args2 = argparse.Namespace(vpx109_root="D:\\x", vpx109_pref_path=None)
            core.apply_config_to_args(args2, cfg, {"vpx109_root"})
            assert args2.vpx109_root == "D:\\x"  # command line wins
            empty = core.load_config_ini(_write(base / "e.ini", core.render_config_ini({})))
            assert empty.vpx109 == {}

            # 2. the old "<dest_tables parent>\\VPinballX.ini" fallback is gone
            dest = base / "root" / "Tables"
            dest.mkdir(parents=True)
            (dest.parent / INI_NAME).write_text("[Player]\n", encoding="utf-8")
            assert core.find_vpx109_ini(None, dest) is None
            pref = base / "root" / "Settings" / "10.9"
            pref.mkdir(parents=True)
            (pref / INI_NAME).write_text("[Player]\n", encoding="utf-8")
            assert core.find_vpx109_ini(None, dest, pref) == pref / INI_NAME
            assert core.load_vpx109_display_origins(dest, pref)[1] == {}

            # 3. folder suggestion
            assert core.suggest_dest_tables({}, None, "C:\\vPinball") == "C:\\vPinball\\Tables"

            # 4. wording follows the configured layout
            set_active(layout_from_values("C:\\vPinball", ""))
            html_text = core.vpx109_layout.install_note_html("C:\\vPinball")
            assert "Settings\\10.9" in html_text and "VPinballX.cmd" in html_text
            cli_text = core.vpx109_layout.install_note_cli("C:\\vPinball", "X")
            assert "-PrefPath" in cli_text
            assert "-PrefPath" in core.vpx109_layout.popper_emulator_cli()
            set_active(None)
            assert "%AppData%" in core.vpx109_layout.install_note_cli("C:\\VP", "X")
            assert "%APPDATA%" in core.vpx109_layout.install_note_html("C:\\VP")

            _transfer_checks(core, base)

            # 5. warnings travel with the check result
            chk = core.inspect_vpx109_ini(pref / INI_NAME)
            chk.warnings = ["example warning"]
            assert core.vpx109_ini_check_to_dict(chk)["warnings"] == ["example warning"]
            assert "example warning" in (core.format_vpx109_ini_checklist_html(chk) or "")
            assert "example warning" in (core.format_vpx109_ini_checklist_cli(chk) or "")
        finally:
            set_active(None)
            if old_app is None:
                os.environ.pop("APPDATA", None)
            else:
                os.environ["APPDATA"] = old_app
    print("vpx109_layout integration self-test passed")


def _transfer_checks(core: Any, base: Path) -> None:
    import shutil

    # ---- path length: 259 passes, 260 is flagged; the temp name is counted; folders are walked
    def plan_for(dest: Path, src: Path | None = None, kind: str = "ini") -> Any:
        plan = core.TablePlan(stem="T", vpx=base / "T.vpx", dest_dir=dest.parent)
        plan.transfers.append(core.Transfer("COPY", src, dest, kind))
        return plan

    def with_len(prefix: str, total: int) -> Path:
        name = "x" * (total - len(prefix) - 1)
        return Path(prefix + os.sep + name)

    pre = str(base / "long")
    ok = plan_for(with_len(pre, 259 - core_tmp_extra() ))  # final 245, temp 259: passes
    over_tmp = plan_for(with_len(pre, 259 - core_tmp_extra() + 1))  # temp name hits 260
    exact = plan_for(with_len(pre, 259))
    too = plan_for(with_len(pre, 260))
    assert flag_long_paths([ok]) == 0 and ok.selected and ok.path_too_long == 0
    assert flag_long_paths([over_tmp]) == 1, "temp name must be counted"
    assert flag_long_paths([too]) == 1 and too.selected is False
    assert flag_long_paths([exact]) == 1  # 259 final is fine, but the temp name is longer
    assert any(w.startswith(LONG_PATH_MARK) for w in too.warnings)
    assert core.classify_warning(too.warnings[-1]) == "action"
    flag_long_paths([too])  # idempotent
    assert sum(w.startswith(LONG_PATH_MARK) for w in too.warnings) == 1
    # folder transfer: one long file inside makes the table flagged
    src_dir = base / "srcdir" / "pack"
    (src_dir / "sub").mkdir(parents=True)
    (src_dir / "sub" / "a.txt").write_text("a", encoding="utf-8")
    (src_dir / "sub" / ("y" * 150 + ".txt")).write_text("b", encoding="utf-8")
    short = plan_for(base / "dst" / "pack", src_dir, "pup")
    assert flag_long_paths([short]) == 0
    deep = plan_for(base / "dst" / ("d" * 120) / ("e" * 120) / "pack", src_dir, "pup")
    assert flag_long_paths([deep]) == 1 and deep.path_too_long >= 1

    # ---- copy check: corrupted temp file caught, destination untouched
    src = base / "state" / "nvram"
    src.mkdir(parents=True)
    nv = src / "game.nv"
    nv.write_bytes(b"HIGHSCORE" * 10)
    dst = base / "out" / "game.nv"
    dst.parent.mkdir(parents=True)
    real_copy2 = shutil.copy2

    def bad_copy(a: Any, b: Any, **kw: Any) -> Any:
        real_copy2(a, b, **kw)
        data = bytearray(Path(b).read_bytes())
        data[0] ^= 0xFF  # same size, different content
        Path(b).write_bytes(bytes(data))

    shutil.copy2 = bad_copy
    try:
        try:
            core._transfer_file(nv, dst, "COPY")
            raise AssertionError("corrupted play-state copy must be caught")
        except OSError as exc:
            assert "copy check failed" in str(exc)
        assert not dst.exists()  # nothing half-written under the final name
        assert not list(dst.parent.glob("*.migrate_tmp"))
        # other files: only the size is compared unless "check every copied file" is on
        media = base / "state" / "clip.mp4"
        media.write_bytes(b"M" * 100)
        mdst = base / "out" / "clip.mp4"
        assert core._transfer_file(media, mdst, "COPY") == "copied"
        mdst.unlink()
        set_verify_all(True)
        try:
            core._transfer_file(media, mdst, "COPY")
            raise AssertionError("verify-all must hash every file")
        except OSError:
            pass
        finally:
            set_verify_all(False)
        assert not mdst.exists()
    finally:
        shutil.copy2 = real_copy2
    # a good copy goes through and a size mismatch is caught
    assert core._transfer_file(nv, base / "out" / "good.nv", "COPY") == "copied"
    assert (base / "out" / "good.nv").read_bytes() == nv.read_bytes()
    tmp_small = base / "out" / "t.tmp"
    tmp_small.write_bytes(b"xx")
    try:
        verify_copied_file(nv, tmp_small)
        raise AssertionError("size mismatch must be caught")
    except OSError:
        pass
    assert needs_hash(Path("a/VPReg.stg")) and needs_hash(Path("pinmame/nvram/x.bin"))
    assert not needs_hash(Path("a/clip.mp4"))
    # ---- link: samefile confirmed after os.link
    lsrc = base / "state" / "table.vpx"
    lsrc.write_bytes(b"V" * 10)
    ldst = base / "out" / "table.vpx"
    status = core._transfer_file(lsrc, ldst, "LINK")
    assert status in {"hardlinked", "copied"}
    if status == "hardlinked":
        assert os.path.samefile(lsrc, ldst)


def core_tmp_extra() -> int:
    return TMP_EXTRA


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
