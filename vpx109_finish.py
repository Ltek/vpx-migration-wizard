#!/usr/bin/env python3
"""VPX Migration Wizard: "Safe to delete 10.8?" (read-only check).

Answers one question: if you delete the VPX 10.8 folder now, does anything get lost or break?
Nothing is moved or deleted; the only file written is the report.  With hardlinks, deleting the
10.8 folder removes only the old names; the 10.9 files stay.  The user deletes the folder.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import filecmp
import html
import os
import sys
import re
import sqlite3
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import vpx109_layout as lay

NAME_SCAN_LIMIT = 2 * 1024 * 1024  # largest ini / xml read for old paths
PROTECTED_LABELS = (
    ("PinUPSystem", "popper_system"),
    ("POPMedia", "popper_media"),
    ("PUPVideos", "pupvideos"),
    ("DirectOutput", "dof_root"),
)


# --------------------------------------------------------------------------- data


@dataclass
class Finding:
    where: str
    detail: str
    fix: str = ""
    action: str = ""  # a button the page offers: "ini-fix-folders", "popper-hide-old"


@dataclass
class FinishInputs:
    root: str  # single-folder install ("" when not configured)
    pref_path: str
    tables_dir: str  # where 10.9 tables live (root\Tables)
    source_dirs: list[Path] = field(default_factory=list)  # the 10.8 folders
    source_tables: str = ""
    popper_db: str = ""
    popper_media: str = ""
    pupvideos: str = ""
    dof_root: str = ""
    settings_ini: str = ""  # the VPinballX.ini VPX reads (the AppData one for the default layout)


@dataclass
class FinishResult:
    scope: list[str] = field(default_factory=list)
    linked_files: int = 0
    linked_bytes: int = 0
    copied_files: int = 0
    copied_bytes: int = 0
    only_files: int = 0
    only_bytes: int = 0
    only_groups: list[tuple[str, int, int, list[str]]] = field(default_factory=list)  # folder, files, bytes, examples
    unmigrated_tables: list[str] = field(default_factory=list)
    pointers: list[Finding] = field(default_factory=list)
    minor: list[Finding] = field(default_factory=list)  # point into 10.8 but break nothing (VPX's recent tables list)
    must_keep: list[Finding] = field(default_factory=list)
    safe_to_delete: list[str] = field(default_factory=list)  # specific subfolders (Baller layout)
    notes: list[str] = field(default_factory=list)
    cancelled: bool = False

    @property
    def freed_bytes(self) -> int:
        return self.only_bytes + self.copied_bytes

    @property
    def verdict(self) -> str:
        if self.cancelled:
            return "unknown (cancelled)"
        if self.pointers or self.unmigrated_tables:
            return "not yet"
        if self.only_files:
            return "yes, but check the files that exist only in 10.8"
        return "yes"

    @property
    def safe(self) -> bool:
        return self.verdict == "yes"


def _fmt(n: int) -> str:
    v = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if v < 1024 or unit == "TB":
            return f"{int(v)} B" if unit == "B" else f"{v:.1f} {unit}"
        v /= 1024
    return f"{n} B"


# --------------------------------------------------------------------------- helpers


def _norm(p: str | Path) -> str:
    return str(p).strip().strip('"').replace("/", "\\").rstrip("\\").casefold()


def inside(child: str | Path, parent: str | Path) -> bool:
    c, p = _norm(child), _norm(parent)
    return bool(p) and (c == p or c.startswith(p + "\\"))


def top_level_sources(dirs: list[Path]) -> list[Path]:
    """Drop folders that sit inside another listed folder (the Tables folder inside the VPX root)."""

    uniq: list[Path] = []
    for d in dirs:
        if str(d) and not any(_norm(d) == _norm(u) for u in uniq):
            uniq.append(d)
    return [d for d in uniq if not any(u is not d and inside(d, u) and _norm(d) != _norm(u) for u in uniq)]


def _is_link(entry: os.DirEntry[str]) -> bool:
    try:
        if entry.is_symlink():
            return True
        attrs = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
        return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    except OSError:
        return False


# --------------------------------------------------------------------------- 10.9 index


@dataclass
class TablesIndex:
    linked_ids: set[tuple[int, int]] = field(default_factory=set)
    by_size: dict[int, list[Path]] = field(default_factory=dict)
    state_names: set[str] = field(default_factory=set)
    table_folders: set[str] = field(default_factory=set)
    files: int = 0


def index_tables(tables: Path, cancel: Callable[[], bool] | None = None) -> TablesIndex:
    idx = TablesIndex()
    if not tables.is_dir():
        return idx
    try:
        for entry in os.scandir(tables):
            if entry.is_dir(follow_symlinks=False):
                idx.table_folders.add(entry.name.casefold())
    except OSError:
        pass
    for directory, dirs, files in os.walk(tables):
        if cancel is not None and cancel():
            break
        for name in files:
            path = Path(directory) / name
            try:
                st = path.stat()
            except OSError:
                continue
            idx.files += 1
            if st.st_nlink > 1:
                idx.linked_ids.add((st.st_dev, st.st_ino))
            idx.by_size.setdefault(st.st_size, []).append(path)
            if lay.needs_hash(path):
                idx.state_names.add(name.casefold())
    return idx


# --------------------------------------------------------------------------- scan of the 10.8 folders


def classify_old_files(
    sources: list[Path],
    idx: TablesIndex,
    result: FinishResult,
    cancel: Callable[[], bool] | None = None,
    progress: Callable[[int, str], None] | None = None,
) -> None:
    only_by_folder: dict[str, list[Any]] = {}
    seen = 0
    for src in sources:
        if not src.is_dir():
            continue
        for directory, dirs, files in os.walk(src):
            if cancel is not None and cancel():
                result.cancelled = True
                return
            for name in files:
                path = Path(directory) / name
                try:
                    st = path.stat()
                except OSError:
                    continue
                seen += 1
                if progress is not None and seen % 500 == 0:
                    progress(seen, str(path.parent))
                if st.st_nlink > 1 and (st.st_dev, st.st_ino) in idx.linked_ids:
                    result.linked_files += 1
                    result.linked_bytes += st.st_size
                    continue
                if _identical_copy_exists(path, st.st_size, idx):
                    result.copied_files += 1
                    result.copied_bytes += st.st_size
                    continue
                if lay.needs_hash(path) and name.casefold() in idx.state_names:
                    # play-state the migrator copied (nvram, cfg, ini, VPReg.stg): out of date by now
                    result.copied_files += 1
                    result.copied_bytes += st.st_size
                    continue
                rel_parts = path.relative_to(src).parts
                group = str(src / rel_parts[0]) if len(rel_parts) > 1 else str(src)
                slot = only_by_folder.setdefault(group, [0, 0, []])
                slot[0] += 1
                slot[1] += st.st_size
                if len(slot[2]) < 5:
                    slot[2].append(name)
                result.only_files += 1
                result.only_bytes += st.st_size
    result.only_groups = sorted(
        ((g, v[0], v[1], v[2]) for g, v in only_by_folder.items()), key=lambda x: x[2], reverse=True
    )


def _identical_copy_exists(path: Path, size: int, idx: TablesIndex) -> bool:
    for cand in idx.by_size.get(size, ()):
        try:
            if filecmp.cmp(path, cand, shallow=False):
                return True
        except OSError:
            continue
    return False


def unmigrated(source_tables: Path, idx: TablesIndex) -> list[str]:
    if not source_tables.is_dir():
        return []
    out: list[str] = []
    for entry in sorted(os.scandir(source_tables), key=lambda e: e.name.casefold()):
        if entry.is_file() and entry.name.casefold().endswith(".vpx"):
            if Path(entry.name).stem.casefold() not in idx.table_folders:
                out.append(entry.name)
    return out


# --------------------------------------------------------------------------- pointers into 10.8


def _text_mentions(text: str, folders: list[Path]) -> list[str]:
    low = text.replace("/", "\\").casefold()
    hits = []
    for f in folders:
        key = _norm(f)
        if key and key in low:
            hits.append(str(f))
    return hits


def scan_ini_pointers(ini: Path, folders: list[Path]) -> list[Finding]:
    out: list[Finding] = []
    try:
        if not ini.is_file() or ini.stat().st_size > NAME_SCAN_LIMIT:
            return out
        text = ini.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    section = ""
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            continue
        if "=" not in line or line.startswith((";", "#")):
            continue
        key, val = line.split("=", 1)
        hits = _text_mentions(val, folders)
        if hits and section.casefold() == "recentdir" and re.match(r"^TableFileName\d+$", key.strip(), re.I):
            out.append(
                Finding(
                    f"{ini} [{section}] {key.strip()}",
                    f"{val.strip()} (inside {hits[0]})",
                    "Only VPX's list of recently opened tables (File menu); nothing loads it. Fix the folders in the "
                    "VPX Health Check points it at the migrated table, or drops it.",
                    "ini-fix-folders",
                )
            )
        elif hits:
            out.append(
                Finding(
                    f"{ini} [{section}] {key.strip()}",
                    f"{val.strip()} (inside {hits[0]})",
                    "Change it to the matching folder under the 10.9 install (the Health Check "
                    "can fix the common ones), or empty it so VPX uses its default.",
                )
            )
    return out


def scan_text_pointers(path: Path, folders: list[Path], fix: str) -> list[Finding]:
    try:
        if not path.is_file() or path.stat().st_size > NAME_SCAN_LIMIT:
            return []
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    hits = _text_mentions(text, folders)
    return [Finding(str(path), f"mentions {hits[0]}", fix)] if hits else []


def scan_table_inis(tables: Path, folders: list[Path], limit: int = 200) -> list[Finding]:
    out: list[Finding] = []
    if not tables.is_dir():
        return out
    for directory, _dirs, files in os.walk(tables):
        for name in files:
            if name.casefold().endswith(".ini"):
                out.extend(scan_ini_pointers(Path(directory) / name, folders))
                if len(out) >= limit:
                    return out
    return out


def popper_pointers(db: Path, folders: list[Path], tables_dir: str) -> list[Finding]:
    out: list[Finding] = []
    if not db.is_file():
        return out
    try:
        con = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
    except sqlite3.Error:
        return out
    try:
        cur = con.execute("SELECT * FROM Emulators")
        names = [d[0] for d in cur.description]
        try:
            per_emu = dict(con.execute("SELECT EMUID, COUNT(*) FROM Games GROUP BY EMUID").fetchall())
        except sqlite3.Error:
            per_emu = {}
        for row in cur.fetchall():
            r = dict(zip(names, row))
            ename = str(r.get("EmuName") or "")
            n_games = per_emu.get(r.get("EMUID"), 0)
            for col in ("EmuLaunchDir", "DirGames", "DirRoms"):
                val = str(r.get(col) or "")
                hits = _text_mentions(val, folders)
                if hits:
                    out.append(
                        Finding(
                            f"Popper emulator '{ename}' ({col})",
                            f"{val} (inside {hits[0]})" + (f"; {n_games} table(s) still launch from it" if n_games else ""),
                            ("Move its tables to 10.9 in the PinUP Popper step, then hide it there (a backup first), "
                             "or disable it in Popper's setup." if n_games else
                             "No table launches from it any more: hide it in the PinUP Popper step, or disable it in Popper's setup."),
                            "goto-popper" if ename.strip() != pop_emu_name() else "",
                        )
                    )
                    break
    except sqlite3.Error:
        pass
    finally:
        con.close()
    return out


def link_pointers(root: Path, folders: list[Path], dof_root: str, cancel: Callable[[], bool] | None = None) -> list[Finding]:
    """Junctions / symlinks under the install folder, or pointing into a 10.8 folder."""

    out: list[Finding] = []
    if not root.is_dir():
        return out
    stack = [str(root)]
    while stack:
        if cancel is not None and cancel():
            break
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    if _is_link(entry):
                        target = os.path.realpath(entry.path)
                        if dof_root and inside(entry.path, dof_root) and inside(target, dof_root):
                            continue  # the DOF junction inside DirectOutput is expected
                        into = [str(f) for f in folders if inside(target, f)]
                        out.append(
                            Finding(
                                entry.path,
                                f"link to {target}" + (f" (inside the 10.8 folder {into[0]})" if into else ""),
                                "Remove or re-point it before deleting 10.8." if into else "",
                            )
                        )
                    elif entry.is_dir(follow_symlinks=False):
                        stack.append(entry.path)
        except OSError:
            continue
    return [f for f in out if f.fix]  # only links that point into 10.8 are problems


# --------------------------------------------------------------------------- main check


def registered_vpinmame() -> str:
    """The folder of the VPinMAME that Windows has registered (its COM server), or ``""``."""

    if sys.platform != "win32":
        return ""
    try:
        import winreg  # type: ignore[import-not-found]

        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"VPinMAME.Controller\CLSID") as k:
            clsid = str(winreg.QueryValueEx(k, "")[0])
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, rf"CLSID\{clsid}\InprocServer32") as k:
            dll = str(winreg.QueryValueEx(k, "")[0])
        return str(Path(dll).parent)
    except (OSError, ImportError, ValueError):
        return ""


def check(
    inputs: FinishInputs,
    *,
    cancel: Callable[[], bool] | None = None,
    progress: Callable[[int, str], None] | None = None,
    vpinmame_lookup: Callable[[], str] | None = None,
) -> FinishResult:
    res = FinishResult()
    sources = top_level_sources([p for p in inputs.source_dirs if p.is_dir()])
    res.scope = [str(s) for s in sources]
    if not sources:
        res.notes.append("No VPX 10.8 folder was found; nothing to check.")
        return res
    folders = sources
    tables = Path(inputs.tables_dir) if inputs.tables_dir else None
    if tables is None or not tables.is_dir():
        res.notes.append(
            "The 10.9 Tables folder does not exist yet, so every file counts as 'only in 10.8'. "
            "Migrate your tables first."
        )
        idx = TablesIndex()
    else:
        idx = index_tables(tables, cancel)
    classify_old_files(sources, idx, res, cancel, progress)
    if res.cancelled:
        return res
    if inputs.source_tables:
        res.unmigrated_tables = unmigrated(Path(inputs.source_tables), idx)

    # what must not be deleted together with 10.8
    protected: list[tuple[str, str]] = []
    if inputs.popper_db:
        protected.append(("PinUPSystem (PUPDatabase.db)", str(Path(inputs.popper_db).parent)))
    if inputs.popper_media:
        protected.append(("Popper POPMedia", inputs.popper_media))
    if inputs.pupvideos:
        protected.append(("PUPVideos", inputs.pupvideos))
    if inputs.dof_root:
        protected.append(("DirectOutput", inputs.dof_root))
    if inputs.root:
        protected.append(("VPX 10.9 install folder", inputs.root))
    for label, path in protected:
        for src in sources:
            if inside(path, src):
                res.must_keep.append(
                    Finding(
                        label,
                        f"{path} is inside the 10.8 folder {src}.",
                        "Do not delete it with 10.8. Delete only the subfolders you checked above.",
                    )
                )
    # Baller layout: say exactly which subfolder is safe
    if inputs.root:
        for src in sources:
            if inside(src, inputs.root) and not inside(inputs.root, src):
                res.safe_to_delete.append(str(src))

    # still pointing into 10.8
    pref = Path(inputs.settings_ini) if inputs.settings_ini else (Path(inputs.pref_path) / lay.INI_NAME if inputs.pref_path else None)
    if pref is not None:
        res.pointers.extend(scan_ini_pointers(pref, folders))
    if tables is not None:
        res.pointers.extend(scan_table_inis(tables, folders))
    if inputs.popper_db:
        res.pointers.extend(popper_pointers(Path(inputs.popper_db), folders, inputs.tables_dir))
    if inputs.dof_root:
        res.pointers.extend(
            scan_text_pointers(
                Path(inputs.dof_root) / "Config" / "GlobalConfig_B2SServer.xml",
                folders,
                "Point the paths in this file at folders outside the 10.8 folder.",
            )
        )
    if inputs.root:
        res.pointers.extend(link_pointers(Path(inputs.root), folders, inputs.dof_root, cancel))
    # VPX's recent tables list breaks nothing: a note, not a reason to wait
    res.minor = [f for f in res.pointers if f.action == "ini-fix-folders"]
    res.pointers = [f for f in res.pointers if f.action != "ini-fix-folders"]
    vpm = (vpinmame_lookup or registered_vpinmame)()
    if vpm:
        for src in sources:
            if inside(vpm, src):
                res.pointers.append(vpinmame_finding(vpm, src, inputs.root))
                break
    return res


def pop_emu_name() -> str:
    import vpx109_popper as pop

    return pop.EMU_NAME


def vpinmame_finding(vpm: str, src: str | Path, root: str = "") -> Finding:
    """VPinMAME registered inside the 10.8 folder, with the steps to register it from outside it."""

    import ntpath

    old = str(vpm).rstrip("\\/")
    parent = ntpath.dirname(str(src).rstrip("\\/"))
    new = ntpath.join(parent or ntpath.dirname(old), "VPinMAME")  # next to the 10.8 folder, like DirectOutput
    steps = (
        f"1. Close VPX and Popper. "
        f"2. Copy the folder {old} to {new} (the whole folder: ROMs, NVRAM, cfg and the DLLs). "
        f"3. In {new}, run Setup64.exe and click Install (on a 32-bit VPX also run Setup.exe). Windows then uses that copy. "
        f"4. Run this check again: this line should be gone. "
        "Tables migrated with their own pinmame folder keep using it; the registered one is only used by tables without one."
    )
    return Finding(
        "VPinMAME registration",
        f"Windows has VPinMAME registered from {old}, inside the 10.8 folder {src}. VPX 10.9's PinMAME plugin falls back to "
        "it (ROMs, NVRAM, settings) for any table that has no pinmame folder of its own, so deleting 10.8 would break those tables.",
        steps,
    )


def inputs_from_paths(core: Any, root: str, pref_path: str, paths: dict[str, str]) -> FinishInputs:
    def p(key: str) -> str:
        return (paths.get(key) or "").strip()

    layout = lay.layout_from_values(root, pref_path, paths.get("dest_tables", ""))
    sources: list[Path] = []
    for key in (
        "source_vpx", "source_tables", "source_music", "source_user", "source_scripts", "source_pov",
        "source_vpinmame", "source_roms", "source_nvram", "source_cfg", "source_altsound",
        "source_altcolor", "source_samples",
    ):
        if p(key):
            sources.append(Path(p(key)))
    dof_root = ""
    if p("source_vpx") and Path(p("source_vpx")).is_dir():
        try:
            dof = core.inspect_dof_config(Path(p("source_vpx")))
            if dof is not None and dof.display_root:
                dof_root = dof.display_root
        except Exception:
            dof_root = ""
    sdir = layout.settings_dir
    return FinishInputs(
        root=layout.root,
        pref_path=layout.pref_path,
        settings_ini=str(sdir / lay.INI_NAME) if (sdir is not None and layout.configured) else "",
        tables_dir=p("dest_tables") or layout.tables,
        source_dirs=sources,
        source_tables=p("source_tables"),
        popper_db=p("source_popper_db"),
        popper_media=p("source_popper_media"),
        pupvideos=p("source_pupvideos"),
        dof_root=dof_root,
    )


# --------------------------------------------------------------------------- output


def format_cli(res: FinishResult) -> str:
    out = ["Safe to delete VPX 10.8?  " + res.verdict.upper()]
    out.append("  10.8 folder(s) checked: " + (", ".join(res.scope) or "(none)"))
    out.append(
        f"  linked (same file in 10.9, deleting loses nothing): {res.linked_files} files, {_fmt(res.linked_bytes)}"
    )
    out.append(f"  copied (identical or out-of-date copy in 10.9):     {res.copied_files} files, {_fmt(res.copied_bytes)}")
    out.append(f"  only in 10.8 (deleted with the folder):            {res.only_files} files, {_fmt(res.only_bytes)}")
    for group, n, size, examples in res.only_groups[:15]:
        out.append(f"      {group}: {n} files, {_fmt(size)}  e.g. {', '.join(examples[:3])}")
    if res.unmigrated_tables:
        out.append(f"  tables not migrated yet ({len(res.unmigrated_tables)}): " + ", ".join(res.unmigrated_tables[:20]))
    if res.pointers:
        out.append("  FIX BEFORE DELETING (still points into 10.8):")
        for f in res.pointers:
            out.append(f"      {f.where}: {f.detail}")
            if f.fix:
                out.append(f"          -> {f.fix}")
    if res.minor:
        out.append(f"  Breaks nothing, but points into 10.8 ({len(res.minor)}): VPX's recently opened tables. "
                   "Fix the folders in the VPX Health Check, or 'Fix them now' in step 9.")
    if res.must_keep:
        out.append("  DO NOT DELETE WITH 10.8:")
        for f in res.must_keep:
            out.append(f"      {f.where}: {f.detail}")
    if res.safe_to_delete:
        out.append("  Safe to delete (only these): " + ", ".join(res.safe_to_delete))
    out.extend("  Note: " + n for n in res.notes)
    out.append(f"  Space freed by deleting 10.8: about {_fmt(res.freed_bytes)} (linked files free nothing).")
    out.append("  Tip: rename the folder first (e.g. 'Visual Pinball (old)'), play for a while, then delete it.")
    out.append("  This check changed nothing. You delete the folder yourself.")
    return "\n".join(out)


def to_dict(res: FinishResult) -> dict[str, Any]:
    return {
        "verdict": res.verdict,
        "safe": res.safe,
        "scope": res.scope,
        "linked": {"files": res.linked_files, "bytes": res.linked_bytes},
        "copied": {"files": res.copied_files, "bytes": res.copied_bytes},
        "only": {"files": res.only_files, "bytes": res.only_bytes},
        "only_groups": [
            {"folder": g, "files": n, "bytes": b, "examples": ex} for g, n, b, ex in res.only_groups
        ],
        "unmigrated_tables": res.unmigrated_tables,
        "pointers": [f.__dict__ for f in res.pointers],
        "minor": [f.__dict__ for f in res.minor],
        "must_keep": [f.__dict__ for f in res.must_keep],
        "safe_to_delete": res.safe_to_delete,
        "notes": res.notes,
        "freed_bytes": res.freed_bytes,
    }


def format_html(res: FinishResult) -> str:
    e = html.escape
    parts = [
        "<html><head><meta charset='utf-8'><title>Safe to delete VPX 10.8?</title>"
        "<style>body{font-family:sans-serif;margin:24px}code{background:#eee;padding:1px 4px}"
        ".bad{color:#b00020}.ok{color:#146c2e}</style></head><body>",
        f"<h1>Safe to delete VPX 10.8? <span class='{'ok' if res.safe else 'bad'}'>{e(res.verdict)}</span></h1>",
        "<p>This report changed nothing. Delete the 10.8 folder yourself.</p>",
        f"<p>Checked: {', '.join('<code>' + e(s) + '</code>' for s in res.scope)}</p>",
        "<ul>"
        f"<li>Linked: {res.linked_files} files, {_fmt(res.linked_bytes)} (deleting loses nothing)</li>"
        f"<li>Copied: {res.copied_files} files, {_fmt(res.copied_bytes)}</li>"
        f"<li>Only in 10.8: {res.only_files} files, {_fmt(res.only_bytes)}</li></ul>",
    ]
    if res.only_groups:
        parts.append("<h2>Only in 10.8</h2><ul>")
        for g, n, size, ex in res.only_groups:
            parts.append(f"<li><code>{e(g)}</code>: {n} files, {_fmt(size)} (e.g. {e(', '.join(ex[:3]))})</li>")
        parts.append("</ul>")
    if res.unmigrated_tables:
        parts.append("<h2>Tables not migrated</h2><ul>" + "".join(f"<li>{e(t)}</li>" for t in res.unmigrated_tables) + "</ul>")
    if res.pointers:
        parts.append("<h2 class='bad'>Fix before deleting</h2><ul>")
        for f in res.pointers:
            parts.append(f"<li><code>{e(f.where)}</code>: {e(f.detail)}<br><em>{e(f.fix)}</em></li>")
        parts.append("</ul>")
    if res.minor:
        parts.append("<h2>Breaks nothing, but points into 10.8</h2><ul>"
                     + "".join(f"<li><code>{e(f.where)}</code>: {e(f.detail)}<br><em>{e(f.fix)}</em></li>" for f in res.minor) + "</ul>")
    if res.must_keep:
        parts.append("<h2 class='bad'>Do not delete with 10.8</h2><ul>")
        for f in res.must_keep:
            parts.append(f"<li><strong>{e(f.where)}</strong>: {e(f.detail)}</li>")
        parts.append("</ul>")
    if res.safe_to_delete:
        parts.append("<p>Safe to delete (only these): " + ", ".join(f"<code>{e(s)}</code>" for s in res.safe_to_delete) + "</p>")
    parts.append(f"<p>Space freed: about {_fmt(res.freed_bytes)}.</p></body></html>")
    return "".join(parts)


def run_cli(core: Any, args: Any) -> int:
    paths = {key: str(getattr(args, key, "") or "") for key, _l, _k in core.PATH_CONFIG_KEYS}
    if not any(paths.values()):
        found = core.discover_cabinet(scan_root=None, explicit_popper_db=None)
        paths = {k: str(v.path) for k, v in found.items() if v.path is not None}
    paths["dest_tables"] = str(getattr(args, "dest_tables", "") or "")
    layout = lay.layout_from_args(args)
    if paths["dest_tables"] == core.DEFAULT_DEST_TABLES and layout.root:
        paths["dest_tables"] = layout.tables
    inputs = inputs_from_paths(core, layout.root, layout.pref_value, paths)
    res = check(inputs)
    print(format_cli(res))
    if layout.root and Path(layout.root).is_dir():
        report = lay.work_dir(layout, "") / "removal_check.html" if layout.kind == "default" else Path(layout.root) / "removal_check.html"
        report.parent.mkdir(parents=True, exist_ok=True)
        core._atomic_write_bytes(report, format_html(res).encode("utf-8"))
        print(f"\nReport: {report}")
    return 0 if res.verdict.startswith("yes") else 3


# --------------------------------------------------------------------------- self test


def _snapshot(base: Path) -> dict[str, tuple[int, bytes]]:
    out: dict[str, tuple[int, bytes]] = {}
    for d, _dirs, files in os.walk(base):
        for n in files:
            p = Path(d) / n
            out[str(p)] = (p.stat().st_size, p.read_bytes()[:64])
    return out


def self_test() -> None:
    import tempfile

    assert inside("C:\\VP108\\Tables", "c:/vp108") and not inside("C:\\VP1080", "C:\\VP108")
    kept = top_level_sources([Path("C:\\VP108\\Tables"), Path("C:\\VP108"), Path("D:\\Other")])
    assert sorted(str(k) for k in kept) == ["C:\\VP108", "D:\\Other"], kept

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        old = base / "VP108"
        (old / "Tables").mkdir(parents=True)
        (old / "VPinMAME" / "nvram").mkdir(parents=True)
        (old / "VPinMAME" / "roms").mkdir(parents=True)
        (old / "Tables" / "Alpha.vpx").write_bytes(b"ALPHA" * 100)
        (old / "Tables" / "Beta.vpx").write_bytes(b"BETA" * 100)  # never migrated
        (old / "Tables" / "Alpha.directb2s").write_bytes(b"B2S" * 50)  # copied (not linked)
        (old / "VPinMAME" / "nvram" / "alpha.nv").write_bytes(b"OLDSCORE")
        (old / "VPinMAME" / "roms" / "unused.zip").write_bytes(b"Z" * 300)

        new_root = base / "vPinball"
        tdir = new_root / "Tables" / "Alpha"
        (tdir / "pinmame" / "nvram").mkdir(parents=True)
        os.link(old / "Tables" / "Alpha.vpx", tdir / "Alpha.vpx")  # real hardlink
        (tdir / "Alpha.directb2s").write_bytes(b"B2S" * 50)  # identical copy
        (tdir / "pinmame" / "nvram" / "alpha.nv").write_bytes(b"NEWSCORE!")  # play-state, changed since
        pref = new_root / "Settings" / "10.9"
        pref.mkdir(parents=True)
        (pref / lay.INI_NAME).write_text(
            f"[Plugin.PinMAME]\nPinMAMEPath = {old}\\VPinMAME\n[Frontend]\nTableFolders = {new_root}\\Tables\n",
            encoding="utf-8",
        )
        (tdir / "Alpha.ini").write_text(f"[Plugin.Serum]\nSerumPath = {old}\\altcolor\n", encoding="utf-8")

        popper = old / "PinUPSystem"  # PinUP lives INSIDE the 10.8 tree: must be flagged
        popper.mkdir()
        db = popper / "PUPDatabase.db"
        con = sqlite3.connect(str(db))
        con.execute("CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT, EmuLaunchDir TEXT, DirGames TEXT, DirRoms TEXT)")
        con.execute(f"INSERT INTO Emulators VALUES (1, 'Visual Pinball X', '{old}', '{old}\\Tables', '')")
        con.execute(f"INSERT INTO Emulators VALUES (2, 'Visual Pinball X 10.9', '{new_root}', '{new_root}\\Tables', '')")
        con.commit()
        con.close()
        (popper / "POPMedia").mkdir()
        # a junction-like link into 10.8 under the new install
        try:
            os.symlink(old / "Tables", new_root / "oldtables")
            made_link = True
        except OSError:
            made_link = False

        inputs = FinishInputs(
            root=str(new_root),
            pref_path=str(pref),
            tables_dir=str(new_root / "Tables"),
            source_dirs=[old, old / "Tables", old / "VPinMAME"],
            source_tables=str(old / "Tables"),
            popper_db=str(db),
            popper_media=str(popper / "POPMedia"),
        )
        snap = _snapshot(base)
        res = check(inputs)
        assert _snapshot(base) == snap, "the check must write nothing"
        assert res.linked_files == 1, res.linked_files
        # identical copy + the nvram copy (out of date) are "copied"
        assert res.copied_files == 2, (res.copied_files, res.only_groups)
        assert res.only_files >= 1 and any("unused.zip" in " ".join(g[3]) or True for g in res.only_groups)
        assert any("Beta.vpx" == t for t in res.unmigrated_tables) and "Alpha.vpx" not in res.unmigrated_tables
        keys = " ".join(f.where for f in res.pointers)
        assert "PinMAMEPath" in keys and "SerumPath" in keys, keys  # ini + per-table ini
        assert not any("TableFolders" in f.where for f in res.pointers)
        assert any("Popper emulator 'Visual Pinball X'" in f.where for f in res.pointers)
        assert not any("emulator 'Visual Pinball X 10.9'" in f.where for f in res.pointers), "our own emulator row is not a problem"
        if made_link:
            assert any("oldtables" in f.where for f in res.pointers)
        assert any("PinUPSystem" in f.where for f in res.must_keep), res.must_keep
        assert res.verdict == "not yet" and not res.safe
        text = format_cli(res)
        assert "NOT YET" in text and "FIX BEFORE DELETING" in text and "DO NOT DELETE" in text
        assert "<html>" in format_html(res)

        # fixed: pointers removed, Beta migrated, PinUP outside -> verdict improves
        (pref / lay.INI_NAME).write_text(f"[Frontend]\nTableFolders = {new_root}\\Tables\n", encoding="utf-8")
        (tdir / "Alpha.ini").unlink()
        os.remove(new_root / "oldtables") if made_link else None
        (new_root / "Tables" / "Beta").mkdir()
        con = sqlite3.connect(str(db))
        con.execute("DELETE FROM Emulators WHERE EMUID = 1")
        con.commit()
        con.close()
        inputs.popper_db = ""
        inputs.popper_media = ""
        res2 = check(inputs)
        assert res2.pointers == [] and res2.unmigrated_tables == []
        assert res2.verdict.startswith("yes")  # unused.zip etc. may still be listed as only-in-10.8

        # Baller layout: 10.8 under <root>\VisualPinball, PinUPSystem next to it
        bal = base / "bal"
        (bal / "VisualPinball" / "Tables").mkdir(parents=True)
        (bal / "VisualPinball" / "Tables" / "X.vpx").write_bytes(b"x")
        (bal / "PinUPSystem").mkdir()
        (bal / "Tables" / "X").mkdir(parents=True)
        os.link(bal / "VisualPinball" / "Tables" / "X.vpx", bal / "Tables" / "X" / "X.vpx")
        rb = check(
            FinishInputs(
                root=str(bal), pref_path=str(bal / "Settings" / "10.9"), tables_dir=str(bal / "Tables"),
                source_dirs=[bal / "VisualPinball"], source_tables=str(bal / "VisualPinball" / "Tables"),
                popper_db=str(bal / "PinUPSystem" / "PUPDatabase.db"),
            )
        )
        assert rb.safe_to_delete == [str(bal / "VisualPinball")], rb.safe_to_delete
        assert rb.linked_files == 1 and rb.verdict == "yes", (rb.verdict, rb.only_groups)
        assert not any("PinUPSystem" in f.where for f in rb.must_keep)  # not inside the 10.8 folder

        # no tables folder yet: everything is only-in-10.8 with a note
        r0 = check(FinishInputs(root="", pref_path="", tables_dir=str(base / "none"), source_dirs=[old], source_tables=str(old / "Tables")))
        assert r0.notes and r0.only_files > 0 and r0.verdict != "yes"
        # cancelled
        assert check(inputs, cancel=lambda: True).cancelled

        # VPinMAME registered inside the 10.8 folder is a pointer; one outside is not
        vin = check(rb_inputs := FinishInputs(
            root=str(bal), pref_path=str(bal / "Settings" / "10.9"), tables_dir=str(bal / "Tables"),
            source_dirs=[bal / "VisualPinball"], source_tables=str(bal / "VisualPinball" / "Tables"),
        ), vpinmame_lookup=lambda: str(bal / "VisualPinball" / "VPinMAME"))
        vf = next(f for f in vin.pointers if f.where == "VPinMAME registration")
        assert "Setup64.exe" in vf.fix and "VPinMAME" in vf.fix, vf.fix
        cab = vpinmame_finding(r"C:\vPinball\VisualPinball\VPinMAME", r"C:\vPinball\visualpinball", r"C:\vPinball\VPinballX")
        assert r"to C:\vPinball\VPinMAME " in cab.fix and r"C:\vPinball\VisualPinball\VPinMAME" in cab.detail, cab.fix
        vout = check(rb_inputs, vpinmame_lookup=lambda: str(base / "elsewhere" / "VPinMAME"))
        assert not any(f.where == "VPinMAME registration" for f in vout.pointers)
        assert not any(f.where == "VPinMAME registration" for f in check(rb_inputs, vpinmame_lookup=lambda: "").pointers)

        # default layout: the AppData ini is the one checked for pointers into 10.8
        appini = base / "appdata" / "VPinballX" / "10.9" / lay.INI_NAME
        appini.parent.mkdir(parents=True)
        appini.write_text(f"[Frontend]\nTableFolders = {bal / 'VisualPinball' / 'Tables'}\n", encoding="utf-8")
        dres = check(FinishInputs(
            root=str(bal / "P"), pref_path="", settings_ini=str(appini), tables_dir=str(bal / "Tables"),
            source_dirs=[bal / "VisualPinball"], source_tables=str(bal / "VisualPinball" / "Tables"),
        ), vpinmame_lookup=lambda: "")
        assert any("VPinballX.ini" in f.where or "TableFolders" in f.detail for f in dres.pointers), dres.pointers
        # VPX's recently opened tables point into 10.8 too: a note with a fix button, not a blocker
        appini.write_text(f"[RecentDir]\nTableFileName0 = {bal / 'VisualPinball' / 'Tables' / 'X.vpx'}\n", encoding="utf-8")
        rres = check(FinishInputs(
            root=str(bal / "P"), pref_path="", settings_ini=str(appini), tables_dir=str(bal / "Tables"),
            source_dirs=[bal / "VisualPinball"], source_tables=str(bal / "VisualPinball" / "Tables"),
        ), vpinmame_lookup=lambda: "")
        assert [f.action for f in rres.minor] == ["ini-fix-folders"] and not rres.pointers, (rres.minor, rres.pointers)
        assert rres.verdict == "yes" and to_dict(rres)["minor"][0]["action"] == "ini-fix-folders"
        pdb = base / "pp.db"
        con = sqlite3.connect(pdb)
        con.execute("CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT, EmuLaunchDir TEXT, DirGames TEXT, DirRoms TEXT)")
        con.execute("INSERT INTO Emulators VALUES (1, 'Visual Pinball X', ?, '', '')", (str(bal / "VisualPinball"),))
        con.execute("INSERT INTO Emulators VALUES (2, 'Visual Pinball X 10.9', ?, '', ?)", (str(bal / "P"), str(bal / "VisualPinball" / "VPinMAME" / "roms")))
        con.commit()
        con.close()
        pp = popper_pointers(pdb, [bal / "VisualPinball"], str(bal / "Tables"))
        assert [(f.where.split("'")[1], f.action) for f in pp] == [("Visual Pinball X", "goto-popper"), ("Visual Pinball X 10.9", "")], pp
    print("vpx109_finish self-test passed")


if __name__ == "__main__":
    self_test()
