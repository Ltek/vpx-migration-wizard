#!/usr/bin/env python3
"""VPX Migration Wizard: install VPX 10.9 into one folder (Ltek additions).

``plan_install`` only looks (dry run, any OS); ``execute_install`` writes.  Nothing here touches
the 10.8 folders, ``DirectOutput`` or ``PUPDatabase.db``.  Functions that need the migrator's
helpers take the ``migrate_vpx109`` module as their first argument (``core``) so the module is
not imported twice when the migrator runs as a script.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import vpx109_layout as lay

ZIP_RE = re.compile(
    r"^VPinballX-(?P<version>10\.9\.[^\\/]+?)-windows-x64-Release\.zip$", re.IGNORECASE
)
RIGHT_ZIP = "VPinballX-10.9.*-windows-x64-Release.zip"
MARKER_NAME = "vpx-wizard-install.json"
LAUNCHER_NAME = "VPinballX.cmd"
LAUNCHER_MARK = "REM VPX Migration Wizard launcher"
SHORTCUT_NAME = "VPX 10.9 (Wizard).lnk"
# Subfolders the Baller installer puts under the same root; never written or overwritten
PROTECTED_TOP = {"visualpinball", "pinupsystem"}
PROCESS_NAMES = {
    "vpinballx_bgfx64.exe",
    "vpinballx64.exe",
    "vpinballx.exe",
    "vpinballx_gl.exe",
    "pinupmenu.exe",
    "pinuppopper.exe",
    "pinupplayer.exe",
}


# --------------------------------------------------------------------------- data


@dataclass
class InstallRow:
    action: str  # NEW, REPLACE, KEEP, CREATE, MERGE, SKIP, INFO
    path: str
    note: str = ""


@dataclass
class InstallInputs:
    root: str
    zip_path: str
    source_dirs: list[Path] = field(default_factory=list)  # 10.8 folders that must stay untouched
    tables_10_8: str = ""  # a 10.8 tables folder (drive check)
    popper_db: str = ""
    popper_media: str = ""
    dof_root: str = ""
    legacy_ini_candidates: list[Path] = field(default_factory=list)
    allow_non_windows: bool = False  # tests only


@dataclass
class InstallPlan:
    root: str
    zip_path: str
    version: str = ""
    sha256: str = ""
    update: bool = False
    old_version: str = ""
    rows: list[InstallRow] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    top_items: list[str] = field(default_factory=list)
    unpack_bytes: int = 0
    settings_source: str = ""
    settings_updates: dict[str, dict[str, str]] = field(default_factory=dict)
    previous_exists: bool = False
    same_drive_as_10_8: bool | None = None
    inputs: InstallInputs | None = None

    @property
    def ok(self) -> bool:
        return not self.errors


# --------------------------------------------------------------------------- zip checks


def classify_zip_name(name: str) -> tuple[str, str]:
    """``(version, "")`` for the right release zip, else ``("", reason)``."""

    m = ZIP_RE.match(name)
    if m:
        return m.group("version"), ""
    low = name.casefold()
    if not low.endswith(".zip"):
        return "", f"{name} is not a .zip file. Download {RIGHT_ZIP} from the VPX 10.9 release page."
    bad = ""
    for key, label in (
        ("legacy", "the Legacy build"),
        ("_gl", "the OpenGL (GL) build"),
        ("-gl", "the OpenGL (GL) build"),
        ("x86", "a 32-bit (x86) build"),
        ("linux", "a Linux build"),
        ("macos", "a macOS build"),
        ("android", "an Android build"),
        ("debug", "a Debug build"),
    ):
        if key in low:
            bad = label
            break
    if bad:
        return "", (
            f"{name} is {bad}. The wizard installs the BGFX x64 build only: download "
            f"{RIGHT_ZIP} from the VPX 10.9 release page."
        )
    return "", (
        f"{name} is not the expected release file. Download {RIGHT_ZIP} from the VPX 10.9 "
        "release page."
    )


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_member_parts(name: str) -> list[str] | None:
    """Split a zip entry name into safe path parts, or ``None`` (zip-slip, absolute, drive letter)."""

    norm = name.replace("\\", "/")
    if not norm or norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return None
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        return None
    if any(":" in p for p in parts):  # also blocks NTFS alternate data streams
        return None
    return parts


def inspect_zip(zip_path: Path) -> tuple[list[str], int, list[str]]:
    """``(top-level names, unpacked bytes, problems)``; reads the central directory only."""

    problems: list[str] = []
    tops: list[str] = []
    total = 0
    try:
        with zipfile.ZipFile(zip_path) as zf:
            names = zf.namelist()
            for info in zf.infolist():
                parts = safe_member_parts(info.filename)
                if parts is None:
                    problems.append(f"unsafe entry in the zip: {info.filename!r}")
                    continue
                if parts[0] not in tops:
                    tops.append(parts[0])
                total += info.file_size
            if lay.EXE_NAME not in names:
                problems.append(
                    f"{lay.EXE_NAME} is not at the top of the zip: this is not the BGFX x64 release "
                    f"({RIGHT_ZIP})."
                )
    except zipfile.BadZipFile:
        problems.append(f"{zip_path.name} is not a valid zip file (download it again).")
    except OSError as exc:
        problems.append(f"cannot read {zip_path}: {exc}")
    return tops, total, problems


# --------------------------------------------------------------------------- environment checks


def list_processes() -> set[str]:
    """Lower-case names of running processes (Windows ``tasklist``); empty elsewhere."""

    if sys.platform != "win32":
        return set()
    try:
        out = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=30, check=False
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return set()
    names: set[str] = set()
    for line in out.splitlines():
        line = line.strip()
        if line.startswith('"'):
            names.add(line.split('"')[1].casefold())
    return names


def running_blockers(lister: Callable[[], set[str]] | None = None) -> list[str]:
    found = (lister or list_processes)()
    return sorted(n for n in found if n in PROCESS_NAMES or n.startswith("pupcloud"))


def _inside(child: Path, parent: Path) -> bool:
    try:
        c = os.path.normcase(str(child.resolve()))
        p = os.path.normcase(str(parent.resolve()))
    except OSError:
        c, p = os.path.normcase(str(child)), os.path.normcase(str(parent))
    return c == p or c.startswith(p.rstrip("\\/") + os.sep)


def check_root_vs_sources(root: Path, sources: list[Path]) -> tuple[list[str], list[str]]:
    """``(errors, notes)``: the install folder must not be inside a 10.8 folder or contain one.

    The Baller-installer layout (``<root>\\VisualPinball`` and ``<root>\\PinUPSystem``) is
    allowed; those subfolders are never written to.
    """

    errors: list[str] = []
    notes: list[str] = []
    for src in sources:
        if not str(src) or not src.exists():
            continue
        if _inside(root, src):
            errors.append(
                f"{root} is inside the 10.8 folder {src}. Choose a folder outside your VPX 10.8 install."
            )
        elif _inside(src, root):
            try:
                rel = src.resolve().relative_to(root.resolve())
                first = rel.parts[0].casefold() if rel.parts else ""
            except (OSError, ValueError):
                first = ""
            if first in PROTECTED_TOP:
                note = (
                    f"{src} is under the install folder (Baller-installer layout). It is never "
                    "written or overwritten."
                )
                if note not in notes:
                    notes.append(note)
            else:
                errors.append(
                    f"{root} contains the 10.8 folder {src}. Choose a folder that does not contain "
                    "your 10.8 install."
                )
    return errors, notes


def _drive(path: str) -> str:
    return os.path.splitdrive(str(path))[0].casefold()


# --------------------------------------------------------------------------- settings seeding


def appdata_dir() -> Path | None:
    app = os.environ.get("APPDATA")
    return Path(app) / "VPinballX" if app else None


def _version_key(name: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", name)) or (0,)


def find_settings_source(inputs: InstallInputs) -> tuple[str, Path | None]:
    """Where to seed ``Settings\\10.9`` from, in order: AppData 10.9, newest older AppData
    version, a 10.8 ``VPinballX.ini``.  ``("", None)`` means a minimal new file."""

    base = appdata_dir()
    if base is not None and base.is_dir():
        cur = base / "10.9"
        if (cur / lay.INI_NAME).is_file():
            return "AppData 10.9", cur
        older = sorted(
            (
                d
                for d in base.iterdir()
                if d.is_dir()
                and re.match(r"^\d+(\.\d+)*$", d.name)
                and _version_key(d.name) < (10, 9)
                and (d / lay.INI_NAME).is_file()
            ),
            key=lambda d: _version_key(d.name),
            reverse=True,
        )
        if older:
            return f"AppData {older[0].name}", older[0]
    for cand in inputs.legacy_ini_candidates:
        if cand.is_file():
            return f"10.8 {cand.name}", cand.parent
    return "", None


def plan_settings_updates(inputs: InstallInputs, layout: lay.Vpx109Layout) -> dict[str, dict[str, str]]:
    updates: dict[str, dict[str, str]] = {
        "Frontend": {"TableFolders": layout.tables},
        "RecentDir": {"LoadDir": layout.tables},
    }
    if inputs.popper_db:
        updates["Plugin.PUP"] = {"PUPFolder": str(Path(inputs.popper_db).parent)}
    if inputs.dof_root:
        updates["Plugin.DOF"] = {"Enable": "1", "DOFPath": inputs.dof_root}
    return updates


# --------------------------------------------------------------------------- plan


def read_marker(root: Path) -> dict[str, Any]:
    try:
        return json.loads((root / MARKER_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def plan_install(
    core: Any,
    inputs: InstallInputs,
    *,
    process_lister: Callable[[], set[str]] | None = None,
    fs_type: Callable[[Path], str | None] | None = None,
) -> InstallPlan:
    plan = InstallPlan(root=inputs.root, zip_path=inputs.zip_path, inputs=inputs)
    root_s = inputs.root.strip().strip('"')
    if not root_s:
        plan.errors.append("Choose the install folder first (for example C:\\vPinball).")
        return plan
    root = Path(root_s)
    layout = lay.layout_from_values(root_s, "")

    if sys.platform != "win32" and not inputs.allow_non_windows:
        plan.warnings.append("Preview only: installing needs Windows (NTFS).")
    if not inputs.zip_path:
        plan.errors.append(f"Choose the VPX 10.9 release zip ({RIGHT_ZIP}).")
        return plan
    zp = Path(inputs.zip_path)
    version, why = classify_zip_name(zp.name)
    if why:
        plan.errors.append(why)
        return plan
    if not zp.is_file():
        plan.errors.append(f"{zp} does not exist.")
        return plan
    plan.version = version
    tops, total, problems = inspect_zip(zp)
    plan.errors.extend(problems)
    plan.top_items = tops
    plan.unpack_bytes = total
    if plan.errors:
        return plan
    plan.sha256 = sha256_of(zp)

    # the zip must never write into folders the wizard owns or the Baller installer uses
    clash = [t for t in tops if t.casefold() in PROTECTED_TOP or t.casefold() in {"settings", "tables"}]
    if clash:
        plan.errors.append(f"The zip has top-level folders that would clash with the install: {clash}.")
        return plan

    errs, notes = check_root_vs_sources(root, inputs.source_dirs)
    plan.errors.extend(errs)
    plan.warnings.extend(notes)
    blockers = running_blockers(process_lister)
    if blockers:
        plan.errors.append(
            "Close these programs first: " + ", ".join(blockers) + " (VPX and Popper must not be running)."
        )
    if plan.errors:
        return plan

    fs = (fs_type or core.windows_filesystem_type)(root if root.exists() else root.parent)
    if fs is not None and fs != "NTFS":
        plan.warnings.append(
            f"The install drive is {fs}, not NTFS. Installing works, but table hardlinks need NTFS."
        )
    if inputs.tables_10_8 and _drive(root_s) and _drive(inputs.tables_10_8):
        plan.same_drive_as_10_8 = _drive(root_s) == _drive(inputs.tables_10_8)
        if not plan.same_drive_as_10_8:
            plan.warnings.append(
                "The install folder is on a different drive than your 10.8 tables, so the table "
                "step must use Copy (hardlinks only work on one drive)."
            )

    plan.update = (root / lay.EXE_NAME).is_file()
    if plan.update:
        plan.old_version = str(read_marker(root).get("version") or "")
        prev_dir = root / "_previous"
        plan.previous_exists = prev_dir.is_dir() and any(prev_dir.iterdir())

    for top in tops:
        if plan.update and (root / top).exists():
            plan.rows.append(
                InstallRow(
                    "REPLACE",
                    str(root / top),
                    "old copy moves to _previous\\" + (plan.old_version or "unknown"),
                )
            )
        else:
            plan.rows.append(InstallRow("NEW", str(root / top)))
    if plan.update:
        plan.rows.append(InstallRow("KEEP", str(root / "Settings"), "never touched"))
        plan.rows.append(InstallRow("KEEP", str(root / "Tables"), "never touched"))
        if plan.previous_exists:
            plan.warnings.append(
                f"{root / '_previous'} already holds an older update. It is kept; delete it yourself "
                "when you no longer need it."
            )

    ini = Path(layout.pref_path) / lay.INI_NAME
    if ini.is_file():
        plan.rows.append(InstallRow("SKIP", str(ini), "already exists; only the folders below are merged"))
        plan.settings_source = "existing"
    else:
        label, _src_dir = find_settings_source(inputs)
        plan.settings_source = label or "new minimal file"
        plan.rows.append(
            InstallRow("CREATE", str(ini), f"seeded from {label}" if label else "minimal new file")
        )
    plan.settings_updates = plan_settings_updates(inputs, layout)
    for sec, kv in plan.settings_updates.items():
        plan.rows.append(
            InstallRow("MERGE", str(ini), f"[{sec}] " + ", ".join(f"{k} = {v}" for k, v in kv.items()))
        )
    if not inputs.dof_root:
        plan.warnings.append("DirectOutput was not found: DOFPath is not set.")
    if not inputs.popper_db:
        plan.warnings.append("No PUPDatabase.db found: PUPFolder is not set.")

    cmd = root / LAUNCHER_NAME
    if cmd.is_file() and LAUNCHER_MARK not in _read(cmd):
        plan.rows.append(InstallRow("SKIP", str(cmd), "exists and is not ours; not overwritten"))
    else:
        plan.rows.append(InstallRow("CREATE", str(cmd), "launcher with -PrefPath"))
    plan.rows.append(
        InstallRow("CREATE", "Desktop\\" + SHORTCUT_NAME, "shortcut to the launcher (skipped if it fails)")
    )
    plan.rows.append(InstallRow("INFO", "Popper", "emulator values are shown after the install"))
    return plan


def plan_to_dict(plan: InstallPlan) -> dict[str, Any]:
    return {
        "root": plan.root,
        "zip_path": plan.zip_path,
        "version": plan.version,
        "sha256": plan.sha256,
        "update": plan.update,
        "old_version": plan.old_version,
        "ok": plan.ok,
        "errors": list(plan.errors),
        "warnings": list(plan.warnings),
        "unpack_bytes": plan.unpack_bytes,
        "settings_source": plan.settings_source,
        "rows": [{"action": r.action, "path": r.path, "note": r.note} for r in plan.rows],
    }


def format_plan_cli(plan: InstallPlan) -> str:
    lines = [f"VPX 10.9 install plan: {plan.root}"]
    if plan.version:
        lines.append(f"  release: {plan.version}   ({'update' if plan.update else 'new install'})")
    if plan.sha256:
        lines.append(f"  zip SHA-256: {plan.sha256}  (compare with the one GitHub lists next to the download)")
    for r in plan.rows:
        lines.append(f"  {r.action:<8} {r.path}" + (f"  - {r.note}" if r.note else ""))
    for w in plan.warnings:
        lines.append(f"  WARNING: {w}")
    for e in plan.errors:
        lines.append(f"  ERROR: {e}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- execute


def extract_safely(
    zip_path: Path, staging: Path, progress: Callable[[int, int, str], None] | None = None
) -> int:
    """Unpack into ``staging`` entry by entry, refusing anything that would land outside it."""

    staging.mkdir(parents=True, exist_ok=True)
    base = staging.resolve()
    count = 0
    with zipfile.ZipFile(zip_path) as zf:
        infos = zf.infolist()
        for i, info in enumerate(infos, start=1):
            parts = safe_member_parts(info.filename)
            if parts is None:
                raise OSError(f"unsafe entry in the zip: {info.filename!r}")
            target = staging.joinpath(*parts)
            resolved = target.resolve()
            if resolved != base and base not in resolved.parents:
                raise OSError(f"entry would leave the staging folder: {info.filename!r}")
            if info.is_dir() or info.filename.endswith(("/", "\\")):
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            count += 1
            if progress is not None and (i % 200 == 0 or i == len(infos)):
                progress(i, len(infos), f"Unpacking {i}/{len(infos)}")
    return count


def _stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def minimal_ini() -> str:
    return "; VPinballX.ini created by VPX Migration Wizard. VPX adds the rest when it starts.\n"


def seed_settings(core: Any, plan: InstallPlan, layout: lay.Vpx109Layout) -> list[str]:
    """Create/merge ``Settings\\10.9``; returns log lines."""

    log: list[str] = []
    pref = Path(layout.pref_path)
    pref.mkdir(parents=True, exist_ok=True)
    ini = pref / lay.INI_NAME
    if not ini.is_file():
        label, src_dir = find_settings_source(plan.inputs or InstallInputs(plan.root, plan.zip_path))
        if src_dir is not None:
            shutil.copy2(src_dir / lay.INI_NAME, ini)
            pop = src_dir / lay.POPPER_INI_NAME
            if pop.is_file() and not (pref / lay.POPPER_INI_NAME).exists():
                shutil.copy2(pop, pref / lay.POPPER_INI_NAME)
            plug = src_dir / "plugins"
            if plug.is_dir() and not (pref / "plugins").exists():
                shutil.copytree(plug, pref / "plugins")
            log.append(f"seeded {ini} from {label}")
        else:
            ini.write_text(minimal_ini(), encoding="utf-8")
            log.append(f"created minimal {ini}")
    before = ini.read_text(encoding="utf-8", errors="replace") if ini.is_file() else ""
    merged = before
    for sec, kv in plan.settings_updates.items():
        kv = dict(kv)
        if sec == "Frontend":
            m = re.search(r"(?im)^\s*TableFolders\s*=\s*(.*)$", merged)
            cur = m.group(1).strip() if m else ""
            parts = [p.strip() for p in cur.split(";") if p.strip()]
            want = kv["TableFolders"]
            if any(lay.same_path(p, want) for p in parts):
                kv["TableFolders"] = cur
            elif parts:
                kv["TableFolders"] = f"{cur};{want}"
        merged = core.merge_ini_section(merged, sec, kv)
    if merged != before:
        if before.strip():
            bak = ini.with_name(f"{lay.INI_NAME}.bak-{_stamp()}")
            shutil.copy2(ini, bak)
            log.append(f"backup {bak.name}")
        core._atomic_write_bytes(ini, merged.encode("utf-8"))
        log.append(f"merged folders into {ini}")
    return log


def launcher_text(layout: lay.Vpx109Layout) -> str:
    pref = layout.pref_path
    pref_arg = pref
    root_n = layout.root.rstrip("\\/")
    if lay.same_path(pref[: len(root_n)], root_n) and len(pref) > len(root_n):
        pref_arg = "%~dp0" + pref[len(root_n):].lstrip("\\/").replace("/", "\\")
    return (
        "@echo off\r\n"
        f"{LAUNCHER_MARK} (rewritten by the wizard; edit a copy instead)\r\n"
        f'start "" "%~dp0{lay.EXE_NAME}" -PrefPath "{pref_arg}" %*\r\n'
    )


def write_launcher(layout: lay.Vpx109Layout) -> str:
    cmd = Path(layout.root) / LAUNCHER_NAME
    if cmd.is_file() and LAUNCHER_MARK not in _read(cmd):
        return f"kept your own {cmd.name}"
    cmd.write_bytes(launcher_text(layout).encode("utf-8"))
    return f"wrote {cmd}"


def make_shortcut(layout: lay.Vpx109Layout) -> str:
    if sys.platform != "win32":
        return "shortcut skipped (not Windows)"
    desktop = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    if not desktop.is_dir():
        return "shortcut skipped (no Desktop folder)"
    link = desktop / SHORTCUT_NAME
    if link.exists():
        return "shortcut already exists"
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
        "$s.TargetPath='{tgt}';$s.WorkingDirectory='{wd}';$s.IconLocation='{ico}';$s.Save()"
    ).format(
        lnk=str(link).replace("'", "''"),
        tgt=str(Path(layout.root) / LAUNCHER_NAME).replace("'", "''"),
        wd=layout.root.replace("'", "''"),
        ico=str(Path(layout.root) / lay.EXE_NAME).replace("'", "''"),
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=60, check=True)
        return f"created shortcut {link.name}"
    except (OSError, subprocess.SubprocessError) as exc:
        return f"shortcut skipped ({exc})"


def save_vpx109_config(core: Any, config_path: Path, layout: lay.Vpx109Layout) -> str:
    existing = config_path.read_text(encoding="utf-8") if config_path.is_file() else ""
    merged = core.merge_ini_section(
        existing, "vpx109", {"root": layout.root, "pref_path": layout.pref_path}
    )
    core._atomic_write_bytes(config_path, merged.encode("utf-8"))
    return f"saved [vpx109] in {config_path}"


def execute_install(
    core: Any,
    plan: InstallPlan,
    *,
    config_path: Path | None = None,
    progress: Callable[[int, int, str], None] | None = None,
    process_lister: Callable[[], set[str]] | None = None,
) -> list[str]:
    """Do the install.  Raises ``OSError`` with a clear message on any failure; staging is kept then."""

    if not plan.ok:
        raise OSError("; ".join(plan.errors))
    inputs = plan.inputs
    if sys.platform != "win32" and not (inputs and inputs.allow_non_windows):
        raise OSError("Installing needs Windows (NTFS). Use this on the cabinet.")
    blockers = running_blockers(process_lister)
    if blockers:
        raise OSError("Close these programs first: " + ", ".join(blockers))
    root = Path(plan.root)
    layout = lay.layout_from_values(plan.root, "")
    log: list[str] = []
    root.mkdir(parents=True, exist_ok=True)
    staging = root / ".staging" / plan.version
    if staging.exists():
        shutil.rmtree(staging)

    def say(done: int, total: int, msg: str) -> None:
        if progress is not None:
            progress(done, total, msg)

    say(0, 1, "Unpacking the release zip...")
    n = extract_safely(Path(plan.zip_path), staging, progress)
    log.append(f"unpacked {n} files to {staging}")

    moved_old: list[tuple[Path, Path]] = []
    moved_new: list[Path] = []
    try:
        if plan.update:
            old = plan.old_version or f"unknown-{_stamp()}"
            prev_dir = root / "_previous" / old
            if prev_dir.exists():
                prev_dir = root / "_previous" / f"{old}-{_stamp()}"
            prev_dir.mkdir(parents=True, exist_ok=True)
            for top in plan.top_items:
                cur = root / top
                if cur.exists():
                    dest = prev_dir / top
                    shutil.move(str(cur), str(dest))
                    moved_old.append((cur, dest))
            log.append(f"moved the old program files to {prev_dir}")
        for top in plan.top_items:
            dest = root / top
            if dest.exists():
                raise OSError(f"{dest} already exists; not overwriting it")
            shutil.move(str(staging / top), str(dest))
            moved_new.append(dest)
        log.append(f"installed {len(plan.top_items)} items into {root}")
    except (OSError, shutil.Error) as exc:
        for dest in moved_new:  # put the old program back so VPX still starts
            try:
                shutil.rmtree(dest) if dest.is_dir() else dest.unlink()
            except OSError:
                pass
        for cur, saved in moved_old:
            try:
                shutil.move(str(saved), str(cur))
            except OSError:
                pass
        raise OSError(f"install failed: {exc}. The unpacked files stay in {staging}.") from exc

    say(0, 1, "Settings...")
    log.extend(seed_settings(core, plan, layout))
    log.append(write_launcher(layout))
    log.append(make_shortcut(layout))
    marker = {
        "version": plan.version,
        "zip": Path(plan.zip_path).name,
        "sha256": plan.sha256,
        "installed": datetime.now().isoformat(timespec="seconds"),
    }
    core._atomic_write_bytes(root / MARKER_NAME, json.dumps(marker, indent=2).encode("utf-8"))
    if config_path is not None:
        log.append(save_vpx109_config(core, config_path, layout))
    shutil.rmtree(root / ".staging", ignore_errors=True)
    say(1, 1, "Done")
    return log


# --------------------------------------------------------------------------- inputs from args / settings


def inputs_from_paths(
    core: Any, root: str, zip_path: str, paths: dict[str, str], *, allow_non_windows: bool = False
) -> InstallInputs:
    """Build ``InstallInputs`` from the migrator's path settings (``source_*`` keys)."""

    def p(key: str) -> Path | None:
        raw = (paths.get(key) or "").strip()
        return Path(raw) if raw else None

    sources: list[Path] = []
    for key in (
        "source_vpx", "source_tables", "source_music", "source_user", "source_scripts", "source_pov",
        "source_vpinmame",
    ):
        val = p(key)
        if val is not None:
            sources.append(val)
    vpx = p("source_vpx")
    dof_root = ""
    if vpx is not None and vpx.is_dir():
        try:
            dof = core.inspect_dof_config(vpx)
            if dof is not None and dof.display_root:
                dof_root = dof.display_root
        except Exception:  # discovery is best effort
            dof_root = ""
    return InstallInputs(
        root=root,
        zip_path=zip_path,
        source_dirs=sources,
        tables_10_8=str(p("source_tables") or ""),
        popper_db=str(p("source_popper_db") or ""),
        popper_media=str(p("source_popper_media") or ""),
        dof_root=dof_root,
        legacy_ini_candidates=[vpx / lay.INI_NAME] if vpx is not None else [],
        allow_non_windows=allow_non_windows,
    )


def inputs_from_args(core: Any, args: Any) -> InstallInputs:
    paths = {key: str(getattr(args, key, "") or "") for key, _lbl, _kind in core.PATH_CONFIG_KEYS}
    if not any(paths.values()):
        found = core.discover_cabinet(scan_root=None, explicit_popper_db=None)
        paths = {k: str(v.path) for k, v in found.items() if v.path is not None}
    return inputs_from_paths(
        core, str(args.install_vpx109), str(getattr(args, "vpx109_zip", "") or ""), paths
    )


def run_install_cli(core: Any, args: Any) -> int:
    inputs = inputs_from_args(core, args)
    plan = plan_install(core, inputs)
    print(format_plan_cli(plan))
    if not plan.ok:
        return 2
    layout = lay.layout_from_values(plan.root, "")
    if not getattr(args, "execute", False):
        print("\n[DRY-RUN] Nothing was written. Add --execute to install.")
        print(format_popper_manual(layout, inputs))
        return 0
    cfg = Path(args.config) if getattr(args, "config", None) else Path(core.DEFAULT_CONFIG_NAME)
    try:
        log = execute_install(core, plan, config_path=cfg)
    except OSError as exc:
        print(f"ERROR: {exc}")
        return 1
    for line in log:
        print("  " + line)
    print(format_popper_manual(layout, inputs))
    return 0


# --------------------------------------------------------------------------- Popper (manual values)


def popper_values(layout: lay.Vpx109Layout, inputs: InstallInputs, popper_ini: bool = False) -> dict[str, str]:
    media = lay.join_path(inputs.popper_media, "Visual Pinball X") if inputs.popper_media else ""
    return {
        "Emulator name": "Visual Pinball X 10.9",
        "Launch": layout.launch_line(popper_ini=popper_ini),
        "Games folder": layout.tables,
        "Subfolder scan": "on",
        "Media folder": media or "(your existing POPMedia\\Visual Pinball X)",
        "ROMs folder": "(blank)",
    }


def format_popper_manual(layout: lay.Vpx109Layout, inputs: InstallInputs) -> str:
    out = ["", "Popper: add an emulator (Popper Setup > Emulators) with these values:"]
    out += [f"  {k + ':':<16} {v}" for k, v in popper_values(layout, inputs).items()]
    out.append("  Then run Games Manager > Scan for new games on the new emulator.")
    return "\n".join(out)


# --------------------------------------------------------------------------- self test


def _make_zip(path: Path, files: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)


def self_test(core: Any) -> None:
    import tempfile

    assert classify_zip_name("VPinballX-10.9.0-7328-01908a0fb-windows-x64-Release.zip") == (
        "10.9.0-7328-01908a0fb",
        "",
    )
    for bad in (
        "VPinballX_GL-10.9.0-1-windows-x64-Release.zip",
        "VPinballX-10.9.0-1-windows-x86-Release.zip",
        "VPinballX-10.9.0-1-linux-x64-Release.zip",
        "VPinballX_Legacy-10.9.0-windows-x64-Release.zip",
        "notes.txt",
    ):
        ver, why = classify_zip_name(bad)
        assert ver == "" and RIGHT_ZIP in why, (bad, why)
    assert safe_member_parts("../evil.dll") is None
    assert safe_member_parts("a/../../evil") is None
    assert safe_member_parts("/abs/x") is None
    assert safe_member_parts("C:\\x\\y") is None
    assert safe_member_parts("a\\b\\c.txt") == ["a", "b", "c.txt"]
    assert safe_member_parts("file.txt:stream") is None

    old_app = os.environ.get("APPDATA")
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        os.environ["APPDATA"] = str(base / "AppData")
        try:
            _run_checks(core, base)
        finally:
            if old_app is None:
                os.environ.pop("APPDATA", None)
            else:
                os.environ["APPDATA"] = old_app
    print("vpx109_install self-test passed")


def _run_checks(core: Any, base: Path) -> None:
    none_running: Callable[[], set[str]] = lambda: set()  # noqa: E731
    ntfs: Callable[[Path], str | None] = lambda p: "NTFS"  # noqa: E731
    zpath = base / "VPinballX-10.9.0-1-aaaaaaa-windows-x64-Release.zip"
    _make_zip(
        zpath,
        {
            lay.EXE_NAME: b"EXE1",
            "avcodec.dll": b"DLL1",
            "plugins/PUP/plugin.txt": b"p1",
            "scripts/core.vbs": b"s1",
            "assets/a.png": b"a",
            "docs/readme.txt": b"d",
        },
    )
    root = base / "vPinball"
    src108 = base / "VP108"
    (src108 / "Tables").mkdir(parents=True)
    popper = base / "PinUPSystem"
    popper.mkdir()
    (popper / "PUPDatabase.db").write_bytes(b"")
    dof = base / "DirectOutput"
    dof.mkdir()
    (base / "AppData" / "VPinballX" / "10.8").mkdir(parents=True)
    (base / "AppData" / "VPinballX" / "10.8" / lay.INI_NAME).write_text(
        "[Player]\nSyncMode = 1\n[Frontend]\nTableFolders = D:\\Other\n", encoding="utf-8"
    )
    inp = InstallInputs(
        root=str(root),
        zip_path=str(zpath),
        source_dirs=[src108, src108 / "Tables"],
        tables_10_8=str(src108 / "Tables"),
        popper_db=str(popper / "PUPDatabase.db"),
        popper_media=str(popper / "POPMedia"),
        dof_root=str(dof),
        allow_non_windows=True,
    )
    plan = plan_install(core, inp, process_lister=none_running, fs_type=ntfs)
    assert plan.ok, plan.errors
    assert plan.version == "10.9.0-1-aaaaaaa" and not plan.update and len(plan.sha256) == 64
    assert not root.exists(), "a plan must write nothing"
    assert "10.9.0-1-aaaaaaa" in format_plan_cli(plan)

    def planned(**kw: Any) -> InstallPlan:
        return plan_install(
            core, InstallInputs(**{"allow_non_windows": True, **kw}), process_lister=none_running, fs_type=ntfs
        )

    bad = planned(root=str(root), zip_path=str(base / "VPinballX_GL-10.9.0-windows-x64-Release.zip"))
    assert not bad.ok and RIGHT_ZIP in bad.errors[0]
    inside = planned(root=str(src108 / "new"), zip_path=str(zpath), source_dirs=[src108])
    assert any("inside the 10.8 folder" in e for e in inside.errors)
    contains = planned(root=str(base), zip_path=str(zpath), source_dirs=[src108])
    assert any("contains the 10.8 folder" in e for e in contains.errors)
    running = plan_install(core, inp, process_lister=lambda: {"vpinballx_bgfx64.exe"}, fs_type=ntfs)
    assert not running.ok and "Close these programs" in running.errors[0]
    baller = base / "baller"
    (baller / "VisualPinball" / "Tables").mkdir(parents=True)
    bal = planned(root=str(baller), zip_path=str(zpath), source_dirs=[baller / "VisualPinball"])
    assert bal.ok and any("Baller" in w for w in bal.warnings), (bal.errors, bal.warnings)
    clash_zip = base / "VPinballX-10.9.0-2-bbbbbbb-windows-x64-Release.zip"
    _make_zip(clash_zip, {lay.EXE_NAME: b"x", "Tables/x.vpx": b"y"})
    assert not planned(root=str(base / "r2"), zip_path=str(clash_zip)).ok
    no_exe = base / "VPinballX-10.9.0-3-ccccccc-windows-x64-Release.zip"
    _make_zip(no_exe, {"VPinballX64.exe": b"x"})
    ne = planned(root=str(base / "r3"), zip_path=str(no_exe))
    assert not ne.ok and "BGFX" in ne.errors[0]
    slip = base / "VPinballX-10.9.0-4-ddddddd-windows-x64-Release.zip"
    with zipfile.ZipFile(slip, "w") as zf:
        zf.writestr(lay.EXE_NAME, b"x")
        zf.writestr("../evil.txt", b"x")
    sp = planned(root=str(base / "r4"), zip_path=str(slip))
    assert not sp.ok and "unsafe" in sp.errors[0]
    assert not (base / "evil.txt").exists()

    # fresh install
    cfg = base / "migrate_vpx109.ini"
    log = execute_install(core, plan, config_path=cfg, process_lister=none_running)
    assert (root / lay.EXE_NAME).read_bytes() == b"EXE1"
    assert (root / "plugins" / "PUP" / "plugin.txt").is_file()
    assert not (root / ".staging").exists()
    assert not (root / lay.INI_NAME).exists(), "never create <root>\\VPinballX.ini"
    ini = (root / "Settings" / "10.9" / lay.INI_NAME).read_text(encoding="utf-8")
    assert "SyncMode = 1" in ini, ini  # seeded from AppData 10.8
    assert "D:\\Other" in ini and str(root / "Tables") in ini  # existing folder kept, ours appended
    assert "PUPFolder" in ini and "DOFPath" in ini and "LoadDir" in ini
    assert list((root / "Settings" / "10.9").glob("VPinballX.ini.bak-*")), log
    cmd = (root / LAUNCHER_NAME).read_text(encoding="utf-8")
    assert LAUNCHER_MARK in cmd and "-PrefPath" in cmd and lay.EXE_NAME in cmd
    assert read_marker(root)["version"] == "10.9.0-1-aaaaaaa"
    assert core.load_config_ini(cfg).vpx109["root"] == str(root)

    # update: Settings and Tables stay; the old program goes to _previous
    (root / "Tables" / "Game").mkdir(parents=True)
    (root / "Tables" / "Game" / "g.vpx").write_bytes(b"T")
    ini_before = (root / "Settings" / "10.9" / lay.INI_NAME).read_bytes()
    z2 = base / "VPinballX-10.9.0-2-bbbbbbb-windows-x64-Release.zip"
    _make_zip(
        z2,
        {lay.EXE_NAME: b"EXE2", "avcodec.dll": b"DLL2", "plugins/PUP/plugin.txt": b"p2", "scripts/core.vbs": b"s2"},
    )
    plan2 = plan_install(core, InstallInputs(**{**inp.__dict__, "zip_path": str(z2)}), process_lister=none_running, fs_type=ntfs)
    assert plan2.ok and plan2.update and plan2.old_version == "10.9.0-1-aaaaaaa"
    execute_install(core, plan2, process_lister=none_running)
    assert (root / lay.EXE_NAME).read_bytes() == b"EXE2"
    prev = root / "_previous" / "10.9.0-1-aaaaaaa"
    assert (prev / lay.EXE_NAME).read_bytes() == b"EXE1"
    assert (prev / "plugins" / "PUP" / "plugin.txt").read_bytes() == b"p1"
    assert (root / "Tables" / "Game" / "g.vpx").read_bytes() == b"T"
    assert (root / "Settings" / "10.9" / lay.INI_NAME).read_bytes() == ini_before
    assert (root / "assets" / "a.png").is_file()  # not in the new zip: moved nowhere, left alone
    (root / LAUNCHER_NAME).write_text("@echo mine\r\n", encoding="utf-8")
    assert "kept your own" in write_launcher(lay.layout_from_values(str(root), ""))

    # a failure part-way puts the old program back and keeps the unpacked files
    z3 = base / "VPinballX-10.9.0-5-eeeeeee-windows-x64-Release.zip"
    _make_zip(z3, {lay.EXE_NAME: b"EXE3", "avcodec.dll": b"DLL3"})
    plan3 = plan_install(core, InstallInputs(**{**inp.__dict__, "zip_path": str(z3)}), process_lister=none_running, fs_type=ntfs)
    real_move = shutil.move
    state = {"staging_moves": 0}

    def flaky(src: str, dst: str, *a: Any, **k: Any) -> Any:
        if ".staging" in str(src):
            state["staging_moves"] += 1
            if state["staging_moves"] > 1:
                raise OSError("disk full")
        return real_move(src, dst, *a, **k)

    shutil.move = flaky
    try:
        try:
            execute_install(core, plan3, process_lister=none_running)
            raise AssertionError("expected a failure")
        except OSError as exc:
            assert "install failed" in str(exc), exc
    finally:
        shutil.move = real_move
    assert (root / lay.EXE_NAME).read_bytes() == b"EXE2", "the old program must be put back"
    assert (root / ".staging").exists()

    vals = popper_values(lay.layout_from_values(str(root), ""), inp)
    assert vals["Games folder"].endswith("Tables") and "-PrefPath" in vals["Launch"]
    assert "Visual Pinball X" in vals["Media folder"]


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
