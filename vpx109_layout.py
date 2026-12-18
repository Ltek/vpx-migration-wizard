#!/usr/bin/env python3
"""VPX Migration Wizard: single-folder VPX 10.9 layout (Ltek additions).

Everything the wizard adds on top of sharkusk/vpx109-migrator lives here, so that
``migrate_vpx109.py`` and ``migrate_vpx109_ui.py`` only need small hooks and upstream
changes keep merging cleanly.  Standard library only (Python 3.9+).

Layout this module works with::

    <root>\\                         VPX 10.9 program (release zip, unchanged)
    <root>\\Settings\\10.9\\          VPinballX.ini (used with -PrefPath)
    <root>\\Tables\\<Table>\\         migrated tables
"""

from __future__ import annotations

import os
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


@dataclass
class Vpx109Layout:
    """Where the single-folder 10.9 install lives."""

    root: str  # e.g. C:\vPinball ("" = not configured)
    pref_path: str  # e.g. C:\vPinball\Settings\10.9

    @property
    def configured(self) -> bool:
        return bool(self.root or self.pref_path)

    @property
    def exe(self) -> str:
        return join_path(self.root, EXE_NAME) if self.root else EXE_NAME

    @property
    def tables(self) -> str:
        return join_path(self.root, "Tables") if self.root else ""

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


def layout_from_values(root: Any = "", pref_path: Any = "") -> Vpx109Layout:
    """Build a layout from the two settings; a root alone implies ``<root>\\Settings\\10.9``."""

    r = str(root or "").strip().strip('"')
    p = str(pref_path or "").strip().strip('"')
    if r and not p:
        p = default_pref_path(r)
    return Vpx109Layout(root=r, pref_path=p)


def layout_from_args(args: Any) -> Vpx109Layout:
    return layout_from_values(
        getattr(args, "vpx109_root", None), getattr(args, "vpx109_pref_path", None)
    )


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
        f"Verify VPX 10.9 x64 (BGFX) is installed in <code>{_esc(root_label)}</code> alongside your existing 10.8 install "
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
            "     Turn on subfolder scanning when you import tables."
        )
    return (
        "  3. In Popper, add a new emulator. Point it at {root}. Do not reuse\n"
        "     Scripts\\vpx_launch.bat. Launch VPinballX_BGFX64.exe with -play \"[GAMEFULLNAME]\".\n"
        "     Turn on subfolder scanning when you import tables."
    )


def _esc(s: str) -> str:
    return (
        s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def suggest_tables_folder(root: str) -> str:
    return join_path(root, "Tables") if root else ""


# --------------------------------------------------------------------------- self test


def self_test() -> None:
    import tempfile

    # path joining keeps Windows style on any host
    assert join_path("C:\\vPinball", "Settings", "10.9") == "C:\\vPinball\\Settings\\10.9"
    assert join_path("C:\\vPinball\\", "Tables") == "C:\\vPinball\\Tables"
    assert default_pref_path("C:\\vPinball") == "C:\\vPinball\\Settings\\10.9"
    assert same_path("C:\\vPinball\\Settings\\10.9\\", "c:/vpinball/settings/10.9")

    lay = layout_from_values("C:\\vPinball", "")
    assert lay.pref_path == "C:\\vPinball\\Settings\\10.9"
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


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
