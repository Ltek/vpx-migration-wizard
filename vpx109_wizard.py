#!/usr/bin/env python3
"""VPX Migration Wizard: the Migration guide (saved status, steps, table checklist).

The migration runs over days or weeks, so the web UI gets a guide page (``/guide``) that lists
every step, remembers where you are in ``migration-status.json`` and keeps a per-table checklist
(played in 10.9, result, problem boxes, notes, audit).  The guide wraps the original stages
(Paths -> Scan -> Migrate); it does not replace them.

Standard library only (Python 3.9+).  ``handle_get`` / ``handle_post`` are called by the web UI
for every ``/guide`` and ``/api/guide/*`` request.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import vpx109_choose as choose
import vpx109_displays as disp
import vpx109_finish as fin
import vpx109_nix as nixr
import vpx109_tableini as tini
import vpx109_b2sart as b2art
import vpx109_refresh as refresh
import vpx109_diag as diag
import vpx109_pupdmd as pupdmd
import vpx109_medialoop as mloop
import vpx109_popper_move as pmove
import vpx109_popper_add as padd
import vpx109_iniclean as iniclean
import vpx109_install as inst
import vpx109_layout as lay
import vpx109_popper as pop
import vpx109_recheck as recheck
import vpx109_selfupdate as selfup
import vpx109_history as hist

STATUS_NAME = "migration-status.json"
STATUS_VERSION = 1

STEPS: list[tuple[str, str]] = [
    ("cabinet", "Find the vPin"),
    ("before", "Before starting"),
    ("layout", "Choose the layout"),
    ("install", "Install VPX 10.9"),
    ("migrate", "Migrate tables"),
    ("settings", "Health Check"),  # after Migrate (the folders exist), before Popper (a table must look right first)
    ("popper", "PinUP Popper"),  # everything Popper: keys, the 10.9 emulator and its check, moving the games
    ("test", "Table Audit & Testing"),
    ("remove", "Ready to remove 10.8?"),
]

# id, label, where to look
PROBLEMS: list[tuple[str, str, str]] = [
    ("load", "Won't load / crashes", "VPX log (vpinball.log beside the table or in the settings folder); script errors"),
    ("rom", "ROM / PinMAME", "the table's pinmame\\roms (active + parent ROM), alias, 'Action needed' notes from the scan"),
    ("dmd", "DMD / ScoreView", "ScoreView priorities and Windowed mode in the Health Check, per-table [ScoreView]"),
    ("b2s", "Backglass (B2S)", "Backglass priorities, 3-screen Priority.B2S, a .directb2s restored from a parked file"),
    ("pup", "PuP pack", "pupvideos\\<rom> present, PUPFolder, FullDMD displays.pup, screens.pup warnings"),
    ("color", "Colorization (Serum / VNI)", "serum\\ and vni\\ folders; legacy .cRZ / .cROM needs .cROMc in 10.9"),
    ("sound", "Sound / music / AltSound", "music\\ and altsound\\ folders"),
    ("dof", "DOF / feedback", "DOFPath, the directoutputconfig junction"),
    ("controls", "Controls / physics", "(no check; use the note)"),
    ("graphics", "Graphics / performance", "(no check; use the note)"),
    ("saves", "High scores / saves", "pinmame\\nvram and user\\VPReg.stg are copied, not linked; 10.9 saves to user\\VPReg.ini and still reads VPReg.stg"),
    ("popper", "Popper launch / exit", "the PinUP Popper step: which emulator the table is on, its launch script, PinUpMenu.exe v2.0.0.24 (or VPX 10.9 build 7447 or newer)"),
    ("other", "Other", "(use the note)"),
]
PROBLEM_IDS = {p[0] for p in PROBLEMS}


# What each step panel shows besides the controls: the information to gather and the decisions to make.
STEP_GUIDE: dict[str, dict[str, list[str]]] = {
    "cabinet": {
        "gather": [
            "Where the tool runs: on the vPin, on a remote PC with the vPin on a mapped drive, or on a backup copy.",
            "The 10.8 VPX folder and its Tables folder.",
            "Popper's PUPDatabase.db, the ROMs and media folders, the DirectOutput (DOF) folder.",
            "Remote or backup only: the drive letter shown here (for example Z:\\) and the path the vPin itself uses (for example C:\\).",
        ],
        "decide": [
            "Where the tool runs (below). A remote or backup run can scan and stage tables but cannot install, change settings or edit Popper: those are done on the vPin.",
            "Whether the folders Auto-Discover found are the right ones.",
        ],
    },
    "layout": {
        "gather": [
            "Which structure to use: Default (VPX's own: program, settings in AppData, tables in a chosen folder) or Unified (everything under one top-level folder).",
            "The folders for it. They start from what the wizard found on this PC; type any folder.",
        ],
        "decide": [
            "Default or Unified. Unified is not VPX's discouraged \"legacy\" layout: tables still get their own folders and settings stay per version.",
            "Whether the tables stay on the same drive as the 10.8 tables (hardlinks) or go elsewhere (Copy). Nothing in 10.8 is ever moved.",
        ],
    },
    "before": {
        "gather": ["Where the backup is (a note)."],
        "decide": ["Whether there is a full backup of the VPX 10.8 folder, PinUPSystem and DirectOutput. A backup tool may store hardlinked files twice; that is fine."],
    },
    "install": {
        "gather": [
            "The VPX 10.9 release zip (VPinballX-10.9.*-windows-x64-Release.zip, the BGFX x64 build). It is a ZIP, not an installer: the wizard unpacks it into the chosen layout.",
            "Download it by hand from the release page, or let the wizard download it and check it against GitHub's checksum.",
        ],
        "decide": [
            "Fresh install or update of an existing folder (the plan says which).",
            "Review the plan and tick the box before anything is written.",
        ],
    },
    "settings": {
        "gather": [
            "Nothing to type: the Health Check reads VPinballX.ini (Settings\\10.9 or %APPDATA%\\VPinballX\\10.9, depending on the layout). Run Checks at the top reads everything on this page again.",
            "On its first start, VPX 10.9 shows its own startup wizard (displays, cabinet size, table folders). Finish it, or dismiss it with \"Don't ask again\" (do not import settings from 10.8), then click Run Checks again.",
        ],
        "decide": ["Which recommended fixes to apply (the safe ones are ticked; a backup is made first)."],
    },
    "popper": {
        "gather": [
            "The location of PUPDatabase.db (found in step 1).",
            "PinUpMenu.exe v2.0.0.24 or later: older Popper misses key presses while VPX 10.9 runs.",
        ],
        "decide": [
            "Add the 10.9 emulator after a backup, or by hand.",
            "Which tables play in 10.9: they move to the 10.9 emulator with their media, playlists and play counts. Tables with an Alt Launch EXE stay on 10.8.",
            "Hide the 10.8 emulator once no table launches from it.",
        ],
    },
    "migrate": {
        "gather": [
            "The source Tables folder (10.8) and the destination Tables folder (10.9).",
            "Scan options: recursive folders, DMD positions, nix files, PuP packs.",
        ],
        "decide": [
            "Copy, Hardlink (one NTFS drive only) or Move.",
            "Which tables to migrate now; a few first is fine.",
        ],
    },
    "test": {
        "gather": ["For each table: whether it was played in 10.9 and any problem seen."],
        "decide": [
            "Pass or Fail per table, with the problem boxes and a note.",
            "Audit one table first, then all; whether new tables are audited after each migration.",
        ],
    },
    "remove": {
        "gather": ["Nothing: the check is read-only."],
        "decide": [
            "Rename, keep or delete the 10.8 folder. The tool never deletes it.",
            "Delete only when the check says yes and the tables have been played in 10.9.",
        ],
    },
}

WHERE_CHOICES = ("cabinet", "remote", "backup")
# Steps that write to, or run programs on, the cabinet: they cannot be done from a remote or backup run.
CABINET_ONLY_STEPS = ("install", "settings", "popper")
# Write actions refused unless the tool runs on the cabinet.
CABINET_ONLY_ACTIONS = {
    "/api/guide/dmd-brightness-reset": "Clearing DMD brightness values",
    "/api/guide/table-ini-repair": "Changing table settings files",
    "/api/guide/input-copy": "Copying the input settings",
    "/api/guide/b2sart-apply": "Changing backglasses",
    "/api/guide/refresh-apply": "Updating changed tables",
    "/api/guide/b2sart-undo": "Changing backglasses",
    "/api/guide/pupdmd-apply": "Changing table settings and PuP packs",
    "/api/guide/pupdmd-undo": "Changing table settings and PuP packs",
    "/api/guide/pupdmd-global": "Changing VPinballX.ini",
    "/api/guide/pupdmd-reset": "Changing PuP packs",
    "/api/guide/pupdmd-restore": "Changing PuP packs",
    "/api/guide/medialoop-restore": "Changing table settings",
    "/api/guide/medialoop-reset": "Changing table settings",
    "/api/guide/medialoop-apply": "Changing table settings",
    "/api/guide/medialoop-undo": "Changing table settings",
    "/api/guide/medialoop-global": "Changing VPinballX.ini",
    "/api/guide/medialoop-install": "Installing MediaLoop",
    "/api/guide/install-execute": "Installing VPX 10.9",
    "/api/guide/paths-recheck-launcher": "Writing VPinballX.cmd",
    "/api/guide/popper-apply": "Changing Popper's database",
    "/api/guide/popper-hide-old": "Hiding the old Popper emulator",
    "/api/guide/popper-move": "Moving tables between Popper emulators",
    "/api/guide/popper-add": "Adding tables to Popper",
    "/api/guide/popper-restore": "Restoring Popper's database",
    "/api/guide/audit-run": "Auditing tables (it starts VPX 10.9)",
    "/api/fix-vpx109-ini": "Changing VPinballX.ini",
    "/api/guide/ini-clean-apply": "Cleaning up VPinballX.ini",
    "/api/guide/ini-fix-folders": "Changing VPinballX.ini",
    "/api/guide/display-place": "Changing VPinballX.ini",
    "/api/guide/nix-repair": "Repairing table layouts",
    "/api/save-ini-to-pref": "Saving the settings file",
}


def where_runs(data: dict[str, Any]) -> str:
    value = str(data.get("settings", {}).get("where") or "cabinet")
    return value if value in WHERE_CHOICES else "cabinet"


def require_cabinet(state: Any, path: str) -> None:
    """Refuse a write that only makes sense on the vPin itself (remote and backup runs)."""

    what = CABINET_ONLY_ACTIONS.get(path)
    if what is None:
        return
    where = where_runs(load_status(state))
    if where != "cabinet":
        raise ValueError(
            f"{what} has to be done on the vPin. The wizard was set to run "
            f"{'on a backup copy' if where == 'backup' else 'on a remote PC'} (step 1), so this is switched off. "
            "Run the wizard on the vPin for this step."
        )


def _norm(p: str) -> str:
    return str(p).replace("/", "\\")


def to_cabinet(value: str, local_prefix: str, cabinet_prefix: str) -> str:
    """Turn a path as seen from this PC (``Z:\\vPinball``) into the path the vPin uses (``C:\\vPinball``)."""

    lp, cp = _norm(local_prefix).rstrip("\\"), _norm(cabinet_prefix).rstrip("\\")
    if not lp or not cp:
        return value
    v = _norm(value)
    if v.casefold() == lp.casefold() or v.casefold().startswith(lp.casefold() + "\\"):
        return cp + v[len(lp):]
    return value


# --------------------------------------------------------------------------- status file


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def config_status_path(state: Any) -> Path:
    """The copy in the folder the wizard runs from (next to its migrate_vpx109.ini)."""

    return Path(state.config_path).resolve().parent / STATUS_NAME


def appdata_status_path() -> Path | None:
    """The copy in %APPDATA%\\VPinballX\\VPX Migration Wizard (kept when folders move)."""

    app = os.environ.get("APPDATA")
    return Path(app) / "VPinballX" / "VPX Migration Wizard" / STATUS_NAME if app else None


def status_paths(state: Any) -> list[Path]:
    """Where the progress file is written: next to the wizard and in AppData (both, every time)."""

    out = [config_status_path(state)]
    app = appdata_status_path()
    if app is not None and app != out[0]:
        out.append(app)
    return out


def legacy_status_paths(state: Any) -> list[Path]:
    """Older places (read only, to carry progress over): the install folder used before ltek.16."""

    root = (state.paths.get("vpx109_root") or "").strip()
    if not root:
        return []
    out = [Path(root) / STATUS_NAME]
    if not (Path(root) / lay.EXE_NAME).is_file():
        moved = find_moved_install(root)
        if moved:
            out.append(Path(moved) / STATUS_NAME)  # the user moved the install with its progress file
    return out


def status_path(state: Any) -> Path:
    return status_paths(state)[0]


def _stamp_of(data: dict[str, Any]) -> tuple[int, str]:
    try:
        rev = int(data.get("rev") or 0)
    except (TypeError, ValueError):
        rev = 0
    return rev, str(data.get("saved") or "")


def load_status_info(state: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """The newest progress file of all copies (by its save counter, then its time) and what was found."""

    found: list[tuple[tuple[int, str], Path, dict[str, Any]]] = []
    seen: set[str] = set()
    for path in status_paths(state) + legacy_status_paths(state):
        key = str(path).casefold()
        if key in seen:
            continue
        seen.add(key)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            found.append((_stamp_of(data), path, data))
    info = {"copies": [{"path": str(p), "rev": st[0], "saved": st[1]} for st, p, _d in found], "used": ""}
    if not found:
        return {"version": STATUS_VERSION, "steps": {}, "ui": {}, "tables": {}}, info
    best = max(found, key=lambda x: x[0])
    data = best[2]
    info["used"] = str(best[1])
    # Carry over an old copy (install folder, before ltek.16) once: what the newest copy does not have
    # yet is taken from it (the newest copy wins where both have something).
    legacy = {str(p).casefold() for p in legacy_status_paths(state)}
    imported = set(data.get("imported") or [])
    for _st, path, old in found:
        key = str(path).casefold()
        if old is data or key not in legacy or key in imported:
            continue
        for part in ("steps", "tables", "settings", "ui", "done_once"):
            if isinstance(old.get(part), dict):
                merged = dict(old[part])
                merged.update(data.get(part) or {})
                data[part] = merged
        if isinstance(old.get("layout"), dict) and not data.get("layout"):
            data["layout"] = old["layout"]
        imported.add(key)
        info.setdefault("imported", []).append(str(path))
    if imported:
        data["imported"] = sorted(imported)
    for k in ("steps", "ui", "tables"):
        data.setdefault(k, {})
    return data, info


def load_status(state: Any) -> dict[str, Any]:
    return load_status_info(state)[0]


def save_status(core: Any, state: Any, data: dict[str, Any]) -> None:
    """Write both copies; one failing (for example a read-only wizard folder) is fine, both is an error."""

    data["version"] = STATUS_VERSION
    data["saved"] = _now()
    data["rev"] = _stamp_of(data)[0] + 1
    blob = json.dumps(data, indent=2).encode("utf-8")
    errors: list[str] = []
    paths = status_paths(state)
    for path in paths:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            core._atomic_write_bytes(path, blob)
        except OSError as exc:
            errors.append(f"{path}: {exc}")
    if len(errors) == len(paths):
        raise OSError("Could not save the progress file: " + "; ".join(errors))


# --------------------------------------------------------------------------- table checklist


def read_info_block(table_dir: Path, stem: str) -> dict[str, Any]:
    """``{'played': bool, 'last_run': str, 'run_count': int}`` from the ``VPX`` block VPX 10.9 writes."""

    info = table_dir / f"{stem}.info"
    out: dict[str, Any] = {"played": False, "last_run": "", "run_count": 0}
    try:
        doc = json.loads(info.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return out
    if not isinstance(doc, dict):
        return out
    block = next((v for k, v in doc.items() if k.casefold() == "vpx" and isinstance(v, dict)), None)
    if not block:
        return out
    for key, val in block.items():
        low = key.casefold().replace("_", "")
        if low == "lastrun" and val:
            out["last_run"] = str(val)
        elif low in {"runcount", "startcount", "runs"}:
            try:
                out["run_count"] = int(val)
            except (TypeError, ValueError):
                pass
    out["played"] = bool(out["last_run"]) or out["run_count"] > 0
    return out


def differs_from_old(table_dir: Path, source_tables: Path | None) -> list[str]:
    """Top-level files that share a name with the 10.8 tables folder but are no longer the same file.

    While both versions are installed a linked file is one file; if a tool replaces it in one place
    the two versions quietly separate.  Informational, not an error.
    """

    if source_tables is None or not source_tables.is_dir():
        return []
    out: list[str] = []
    try:
        names = [e for e in os.scandir(table_dir) if e.is_file()]
    except OSError:
        return out
    for entry in names:
        old = source_tables / entry.name
        try:
            if not old.is_file() or os.path.samefile(old, entry.path):
                continue
            a, b = old.stat(), Path(entry.path).stat()
        except OSError:
            continue
        if entry.name.casefold().endswith((".vpx", ".directb2s", ".pov", ".vbs")) and (
            a.st_size != b.st_size or int(a.st_mtime) != int(b.st_mtime)
        ):
            out.append(entry.name)
    return out


def _safe_listdir(path: str) -> list[str]:
    try:
        return os.listdir(path)
    except OSError:
        return []


def table_dirs(dest: Path) -> list[Path]:
    if not dest.is_dir():
        return []
    out = []
    for entry in sorted(os.scandir(dest), key=lambda e: e.name.casefold()):
        if entry.is_dir(follow_symlinks=False) and any(
            n.casefold().endswith(".vpx") for n in _safe_listdir(entry.path)
        ):
            out.append(Path(entry.path))
    return out


def table_rows(state: Any, data: dict[str, Any]) -> list[dict[str, Any]]:
    dest = Path(state.paths["dest_tables"]) if state.paths.get("dest_tables") else None
    if dest is None:
        return []
    src = Path(state.paths["source_tables"]) if state.paths.get("source_tables") else None
    rows: list[dict[str, Any]] = []
    for d in table_dirs(dest):
        stem = d.name
        saved = data["tables"].get(stem, {})
        info = read_info_block(d, stem)
        rows.append(
            {
                "stem": stem,
                "played": info["played"],
                "last_run": info["last_run"],
                "run_count": info["run_count"],
                "result": saved.get("result", ""),
                "problems": list(saved.get("problems", [])),
                "note": saved.get("note", ""),
                "differs": differs_from_old(d, src),
                "audit": _audit_record(saved.get("audit")),
            }
        )
    return rows


def set_table_result(core: Any, state: Any, body: dict[str, Any]) -> dict[str, Any]:
    stem = str(body.get("stem") or "").strip()
    if not stem or "/" in stem or "\\" in stem or stem in {".", ".."}:
        raise ValueError("Missing or invalid table name.")
    result = str(body.get("result", "") or "").strip().casefold()
    if result not in {"", "pass", "fail"}:
        raise ValueError("Result must be pass, fail or empty.")
    data = load_status(state)
    cur = data["tables"].setdefault(stem, {})
    if "problems" in body:
        raw = body.get("problems")
        if not isinstance(raw, list):
            raise ValueError("problems must be a list.")
        # ids from newer / older versions are kept as they are
        problems = [str(p) for p in raw if str(p)]
    else:
        problems = list(cur.get("problems", []))
    if "result" in body:
        cur["result"] = result
    if problems and not cur.get("result"):
        cur["result"] = "fail"  # ticking a problem on a not-tested table means it failed
    cur["problems"] = problems
    if "note" in body:
        cur["note"] = str(body.get("note") or "")[:4000]
    cur["updated"] = _now()
    save_status(core, state, data)
    return {"ok": True, "row": {"stem": stem, **cur}}


def export_csv(state: Any) -> bytes:
    data = load_status(state)
    labels = {pid: lab for pid, lab, _h in PROBLEMS}
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(
        ["Table", "Result", "Played in 10.9", "Last run", "Run count", "Problems", "Note",
         "10.8 and 10.9 differ", "Audit: to check", "Audit: may stutter", "Audit errors (VPX's count)", "Audit warnings (VPX's count)", "Audit log"]
    )
    for r in table_rows(state, data):
        a = r.get("audit") or {}
        w.writerow(
            [
                r["stem"],
                r["result"] or "Not tested",
                "yes" if r["played"] else "no",
                r["last_run"],
                r["run_count"],
                "; ".join(labels.get(p, p) for p in r["problems"]),
                r["note"],
                "; ".join(r["differs"]),
                a.get("problem", ""),
                a.get("stutter", ""),
                a.get("errors", ""),
                a.get("warnings", ""),
                a.get("log", ""),
            ]
        )
    return out.getvalue().encode("utf-8-sig")


# --------------------------------------------------------------------------- steps


def _exists_dir(p: str) -> bool:
    try:
        return bool(p) and Path(p).is_dir()
    except OSError:
        return False


def _source_stems(state: Any) -> list[str]:
    src = (state.paths.get("source_tables") or "").strip()
    if not src or not Path(src).is_dir():
        return []
    pattern = "**/*.vpx" if state.options.get("recursive") else "*.vpx"
    return sorted({p.stem for p in Path(src).glob(pattern) if p.is_file()}, key=str.casefold)


def _step(sid: str, state_name: str, summary: str, **extra: Any) -> dict[str, Any]:
    return {"id": sid, "label": dict(STEPS)[sid], "state": state_name, "summary": summary, **extra}


def popper_row(db: str) -> dict[str, str] | None:
    """The wizard's 10.9 emulator row in PUPDatabase.db (read only), or ``None``."""

    if not db or not Path(db).is_file():
        return None
    try:
        con = sqlite3.connect(Path(db).as_uri() + "?mode=ro", uri=True)
    except sqlite3.Error:
        return None
    try:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM Emulators WHERE EmuName = ?", (pop.EMU_NAME,)).fetchone()
        return {k: ("" if row[k] is None else str(row[k])) for k in row.keys()} if row else None
    except sqlite3.Error:
        return None
    finally:
        con.close()


_KEYS_CACHE: dict[tuple[str, int, str, int], dict[str, Any]] = {}


def popper_keys(db: str, ini: Path | None, build: int | None = None) -> dict[str, Any]:
    """``vpx109_popper_move.keys_check``, cached on the two files' times (it reads PinUpMenu.exe)."""

    def stamp(p: Path | None) -> int:
        try:
            return p.stat().st_mtime_ns if p is not None and p.is_file() else 0
        except OSError:
            return 0

    exe = Path(db).parent / "PinUpMenu.exe" if db else None
    key = (str(exe), stamp(exe), str(ini), stamp(ini), build)
    if key not in _KEYS_CACHE:
        _KEYS_CACHE.clear()
        _KEYS_CACHE[key] = pmove.keys_check(db, ini, build)
    return _KEYS_CACHE[key]


def popper_check(paths: dict[str, str], ticks: dict[str, Any], share_check: Any = None, *, local: bool = False) -> dict[str, Any] | None:
    """The Health Check of the 10.9 emulator(s) in Popper, or ``None`` (no Popper, or not readable).

    ``local``: the wizard runs on the cabinet, so local folders (``C:\\...``) are looked for on disk too.
    """

    db = paths.get("source_popper_db", "")
    if ticks.get("popper_skip", {}).get("done") or not db or not Path(db).is_file():
        return None
    try:
        return pop.check_emulator(Path(db), lay.layout_from_paths(paths),
                                  inst.emulator_media_dir(paths.get("source_popper_media", "")), share_check=share_check,
                                  exists=(lambda p: Path(p).exists()) if local and os.name == "nt" else None)
    except Exception:  # noqa: BLE001 - a broken database must not break the guide
        return None


def find_moved_install(root: str) -> str:
    """VPX 10.9 is no longer in ``root``: look in ``root``'s subfolders and next to it for a 10.9 install
    made by the wizard (the exe plus its install marker, its VPinballX.cmd or a Settings\\10.9 folder).
    Returns the folder, or ``""``."""

    if not root:
        return ""
    base = Path(root)
    cands: list[Path] = []
    for parent in (base, base.parent):
        try:
            cands.extend(sorted(c for c in parent.iterdir() if c.is_dir()))
        except OSError:
            continue
    for c in cands:
        if lay.same_path(c, base):
            continue
        if (c / lay.EXE_NAME).is_file() and (
            (c / inst.MARKER_NAME).is_file() or (c / inst.LAUNCHER_NAME).is_file() or (c / "Settings" / "10.9").is_dir()
        ):
            return str(c)
    return ""


def ini_folder_problems(ini: Path | None, tables: str) -> list[str]:
    """Folders in VPinballX.ini that no longer fit: TableFolders without the 10.9 Tables folder, or
    with folders that are gone; LoadDir pointing at a folder that is gone."""

    if ini is None or not ini.is_file() or not tables:
        return []
    cp = disp._read_ini(ini)
    out: list[str] = []
    tf = disp._get(cp, "Frontend", "TableFolders")
    parts = [x.strip() for x in tf.split(";") if x.strip()]
    if not any(lay.same_path(x, tables) for x in parts):
        out.append(f"[Frontend] TableFolders does not list the 10.9 Tables folder {tables}" + (f" (it says {tf})" if tf else "") + ".")
    gone = [x for x in parts if not Path(x).is_dir() and not lay.same_path(x, tables)]
    if gone:
        out.append("[Frontend] TableFolders lists folders that do not exist: " + ", ".join(gone) + ".")
    ld = disp._get(cp, "RecentDir", "LoadDir")
    # the 10.9 Tables folder itself may not exist yet (step 5 creates it): that is fine
    if ld and not Path(ld).is_dir() and not lay.same_path(ld, tables):
        out.append(f"[RecentDir] LoadDir points at {ld}, which does not exist.")
    before, after, changed = recent_tables_plan(cp, tables)
    if changed:
        old = [v for v in before if not any(lay.same_path(v, a) for a in after)]
        out.append(f"[RecentDir] {len(old)} recently opened table{'' if len(old) == 1 else 's'} (VPX's File menu) "
                   f"point{'s' if len(old) == 1 else ''} outside the 10.9 Tables folder, for example {old[0]}. "
                   "Fix the folders points them at the migrated tables and drops the rest.")
    return out


RECENT_RE = re.compile(r"^TableFileName(\d+)$", re.IGNORECASE)


def _win_stem(path: str) -> str:
    import ntpath

    return ntpath.splitext(ntpath.basename(str(path).strip().strip('"')))[0]


def recent_tables_plan(cp: Any, tables: str) -> tuple[list[str], list[str], bool]:
    """VPX's recently opened tables (``[RecentDir] TableFileName0..``): ``(now, after, changed)``.

    An entry in the 10.9 Tables folder that exists stays.  Any other entry becomes the migrated table
    (``Tables\\<name>\\<name>.vpx``) when that exists, and is dropped otherwise: VPX's File menu then
    only lists 10.9 tables, and nothing points into 10.8."""

    now: list[tuple[int, str]] = []
    for s in (cp.sections() if cp is not None else []):
        if s.casefold() == "recentdir":
            for k, v in cp.items(s):
                if (m := RECENT_RE.match(k)) and str(v).strip():
                    now.append((int(m.group(1)), str(v).strip()))
    now.sort()
    before = [v for _n, v in now]
    after: list[str] = []
    for v in before:
        if fin.inside(v, tables) and Path(v).is_file():
            keep = v
        else:
            stem = _win_stem(v)
            cand = Path(tables) / stem / f"{stem}.vpx"
            keep = str(cand) if stem and cand.is_file() else ""
        if keep and not any(lay.same_path(keep, a) for a in after):
            after.append(keep)
    return before, after, after != before


def write_recent_tables(text: str, after: list[str]) -> str:
    """``text`` with its ``[RecentDir] TableFileName`` lines replaced by ``after`` (numbered from 0)."""

    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    section, placed, saw_recent = "", False, False
    new = [f"TableFileName{i} = {v}{eol}" for i, v in enumerate(after)]
    for ln in lines:
        st = ln.strip()
        if st.startswith("[") and st.endswith("]"):
            if section.casefold() == "recentdir" and not placed:
                out.extend(new)
                placed = True
            section = st[1:-1]
            saw_recent = saw_recent or section.casefold() == "recentdir"
            out.append(ln)
            continue
        if section.casefold() == "recentdir" and "=" in st and RECENT_RE.match(st.split("=", 1)[0].strip()):
            if not placed:
                out.extend(new)
                placed = True
            continue
        out.append(ln)
    if not placed:
        if not saw_recent and after:
            if out and not out[-1].endswith(("\n", "\r")):
                out.append(eol)
            out.append(f"[RecentDir]{eol}")
        if saw_recent or after:
            out.extend(new)
    return "".join(out)


def ini_folder_problems_text(text: str, where: Path, tables: str) -> list[str]:
    """Same as ``ini_folder_problems`` for a text (self-test helper)."""

    f = where / "_check.ini"
    f.write_text(text, encoding="utf-8")
    try:
        return ini_folder_problems(f, tables)
    finally:
        f.unlink()


def fix_ini_folders(core: Any, ini: Path, tables: str) -> dict[str, Any]:
    """TableFolders: keep the folders that exist, add the 10.9 Tables folder; LoadDir: the Tables folder.  Backup first."""

    text = ini.read_bytes().decode("utf-8", errors="surrogateescape")  # bytes: keep the CRLF line ends
    cp = disp._read_ini(ini)
    parts = [x.strip() for x in disp._get(cp, "Frontend", "TableFolders").split(";") if x.strip()]
    keep = [x for x in parts if Path(x).is_dir() and not lay.same_path(x, tables)]
    new = core.merge_ini_section(text, "Frontend", {"TableFolders": ";".join([tables] + keep)})
    new = core.merge_ini_section(new, "RecentDir", {"LoadDir": tables})
    _b, recent, changed = recent_tables_plan(cp, tables)
    if changed:
        new = write_recent_tables(new, recent)
    if new == text:
        return {"changed": False, "message": "Nothing to change."}
    bak = ini.with_name(f"{ini.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    import shutil as _sh

    _sh.copy2(ini, bak)
    core._atomic_write_bytes(ini, new.encode("utf-8", errors="surrogateescape"))
    return {"changed": True, "backup": str(bak), "message": f"Updated the folders in {ini.name}. Backup: {bak.name}"}


def popper_has_emulator(db: str) -> bool:
    if not db or not Path(db).is_file():
        return False
    try:
        con = sqlite3.connect(Path(db).as_uri() + "?mode=ro", uri=True)
    except sqlite3.Error:
        return False
    try:
        return bool(con.execute("SELECT 1 FROM Emulators WHERE EmuName = ?", (pop.EMU_NAME,)).fetchone())
    except sqlite3.Error:
        return False
    finally:
        con.close()


def _scan_roms(state: Any) -> dict[str, str]:
    """Each scanned table's ROM name, for the Games row of a table added to Popper."""

    return {str(p.stem): str(p.rom) for p in (getattr(state, "last_plans", None) or []) if getattr(p, "rom", None)}


def _migration_mode(state: Any) -> str:
    m = str((getattr(state, "options", None) or {}).get("mode", "copy")).strip().casefold()
    return m if m in {"copy", "hardlink", "move"} else "copy"


def _why_not_migrated(state: Any, stem: str) -> dict[str, str]:
    """A 10.8 table that is not in 10.9 yet, and why (from the last scan)."""

    plans = getattr(state, "last_plans", None) or []
    plan = next((p for p in plans if str(p.stem).casefold() == stem.casefold()), None)
    if not plans:
        why = "Scan the tables, then migrate it."
    elif plan is None:
        why = "Not part of the last scan (for example a table Popper hides, with that exception ticked). Scan again or leave it out."
    elif getattr(plan, "error", ""):
        why = f"The scan failed for this table: {plan.error}"
    elif any(getattr(t, "status", "") == "error" for t in plan.transfers):
        why = "Copying failed for some of its files: migrate it again."
    else:
        why = "Not selected in the last migration: tick it in the scan results and migrate."
    return {"stem": stem, "why": why}


def _compute_steps_raw(core: Any, state: Any, data: dict[str, Any]) -> list[dict[str, Any]]:
    paths = state.paths
    ticks = data["steps"]
    layout = lay.layout_from_paths(paths)
    out: list[dict[str, Any]] = []

    blockers = inst.running_blockers()
    have_backup = bool(ticks.get("backup", {}).get("done"))
    if blockers:
        out.append(_step("before", "attention", "Close " + ", ".join(blockers) + " (VPX and Popper must not run).", backup=have_backup))
    elif have_backup:
        out.append(_step("before", "done", "Backup confirmed.", backup=True))
    else:
        out.append(_step("before", "todo", "Make a full backup, then tick the box.", backup=False))

    vpx_ok = _exists_dir(paths.get("source_vpx", "")) and _exists_dir(paths.get("source_tables", ""))
    stems = _source_stems(state)
    out.append(
        _step(
            "cabinet",
            "done" if vpx_ok else "todo",
            f"10.8 tables folder found: {len(stems)} table(s)." if vpx_ok else "Find the 10.8 install (Auto-Discover, below).",
        )
    )

    exe = Path(layout.root) / lay.EXE_NAME if layout.root else None
    marker = inst.read_marker(Path(layout.root)) if layout.root else {}
    if exe is not None and exe.is_file():
        vt = vpx_version_text(state.paths)
        ver = f" ({vt})" if vt else (f" {marker['version']}" if marker.get("version") else "")
        out.append(_step("install", "done", f"VPX 10.9{ver} is in {layout.root}."))
    elif layout.root and (moved := find_moved_install(layout.root)):
        out.append(_step("install", "changed", f"VPX 10.9 is no longer in {layout.root}. The wizard found it in {moved}.", moved_to=moved, changed_from=f"VPX 10.9 was in {layout.root}"))
    elif layout.root:
        out.append(_step("install", "todo", f"Not installed in {layout.root} yet."))
    else:
        out.append(_step("install", "todo", "Choose an install folder and the release zip."))

    sdir = layout.settings_dir
    ini = sdir / lay.INI_NAME if (sdir is not None and layout.configured) else None
    if ini is not None and ini.is_file():
        try:
            dest_for_check = Path(paths["dest_tables"]) if paths.get("dest_tables") else None
            chk = core.inspect_vpx109_ini(ini, dest_tables=dest_for_check)
            verdicts = disp.advice(data.get("settings", {}).get("display")).get("fixes", {})

            def wanted(fx: Any) -> bool:  # recommended for this cabinet (the screens the user confirmed)
                v = verdicts.get(fx.id, {}).get("verdict")
                return v == "recommended" if v else fx.tier == 1

            pend_names = [re.sub(r"\s*\(.*\)\s*$", "", fx.title) for fx in chk.fixes if fx.needs_fix and wanted(fx)]
            pending = len(pend_names) + len(ini_folder_problems(ini, layout.tables))
        except Exception:  # noqa: BLE001 - a broken file must not break the guide
            pending, pend_names = 0, []
        out.append(
            _step("settings", "done" if pending == 0 else "attention",
                  "Settings file is good." if pending == 0
                  else f"VPinballX.ini needs {pending} recommended fix{'' if pending == 1 else 'es'}" + (f": {', '.join(pend_names)}." if pend_names else "."),
                  pending_fixes=pend_names)
        )
    else:
        out.append(_step("settings", "todo", "No settings file yet (the install creates it)." if layout.kind == "unified" else "No settings file yet: start VPX 10.9 once (the install creates it from the 10.8 settings)."))

    db = paths.get("source_popper_db", "")
    if ticks.get("popper_skip", {}).get("done"):
        out.append(_step("popper", "done", "Skipped: not using Popper."))
    elif (pc := popper_check(paths, ticks, local=where_runs(data) == "cabinet")) and pc.get("found"):
        def _short(v: str) -> str:
            v = str(v or "")
            return "(empty)" if not v.strip() else "" if ("\n" in v or len(v) > 80) else v

        stale = [(("" if p.get("emulator", pop.EMU_NAME) == pop.EMU_NAME else f"{p['emulator']}: ") + f"{p['label']} {_short(p['now'])}").strip()
                 for p in pc.get("problems") or []]
        if stale:
            out.append(_step("popper", "attention", f"The 10.9 emulator in Popper has {len(stale)} path{'' if len(stale) == 1 else 's'} to fix ({'; '.join(stale)}). The check below lists them; Fix the 10.9 emulator fixes the ones the wizard wrote.", stale=stale))
        elif popper_row(db) is not None:
            out.append(_step("popper", "done", f"'{pop.EMU_NAME}' is in Popper's database."))
        else:
            out.append(_step("popper", "done", "A 10.9 emulator added by hand is in Popper's database."))
    elif ticks.get("popper_manual", {}).get("done"):
        out.append(_step("popper", "done", "Emulator added by hand."))
    else:
        out.append(_step("popper", "todo", "Add the 10.9 emulator in Popper (manual or automatic)." if db else "No PUPDatabase.db found; tick 'not using Popper' if that is right."))

    dest = paths.get("dest_tables", "")
    migrated = {p.name.casefold() for p in table_dirs(Path(dest))} if dest else set()
    left_out = {str(x).casefold() for x in (data.get("left_out") or [])}
    remaining = [s for s in stems if s.casefold() not in migrated and s.casefold() not in left_out]
    skipped = [s for s in stems if s.casefold() not in migrated and s.casefold() in left_out]
    extra = {"total": len(stems), "migrated": sum(1 for x in stems if x.casefold() in migrated),  # of the 10.8 tables, not every folder in 10.9 (VPMU, VR and other tables live there too)
              "remaining": [_why_not_migrated(state, s) for s in remaining[:200]],
             "left_out": skipped}
    lo_note = f" ({len(skipped)} left out by hand)" if skipped else ""
    if not stems:
        out.append(_step("migrate", "todo", "No 10.8 tables to migrate yet.", **extra))
    elif not remaining:
        out.append(_step("migrate", "done", f"All {len(stems) - len(skipped)} table(s) are in {dest}{lo_note}.", **extra))
    else:
        names = ", ".join(remaining[:3]) + (f" and {len(remaining) - 3} more" if len(remaining) > 3 else "")
        # some migrated: the step is done, with MORE (like Popper's moves) for the tables that can still be migrated
        out.append(_step("migrate", "done" if migrated else "todo",
                         f"{len(remaining)} table(s) can be migrated, not migrated yet: {names}{lo_note}." if migrated
                         else f"{len(remaining)} of {len(stems)} table(s) not migrated yet: {names}{lo_note}.", **extra))

    rows = table_rows(state, data)
    if not rows:
        out.append(_step("test", "todo", "No migrated tables to test yet."))
    else:
        fails = sum(1 for r in rows if r["result"] == "fail")
        untested = sum(1 for r in rows if not r["result"])
        passed = sum(1 for r in rows if r["result"] == "pass")
        if fails:
            out.append(_step("test", "attention", f"{fails} failed, {untested} not tested, {passed} passed."))
        elif untested:
            out.append(_step("test", "todo", f"{untested} of {len(rows)} not tested, {passed} passed."))
        else:
            out.append(_step("test", "done", f"All {len(rows)} passed."))

    rem = ticks.get("remove_check", {})
    verdict = str(rem.get("verdict", ""))
    if verdict.startswith("yes"):
        out.append(_step("remove", "done", f"Last check ({rem.get('at', '')}): {verdict}."))
    elif verdict:
        out.append(_step("remove", "attention", f"Last check ({rem.get('at', '')}): {verdict}."))
    else:
        out.append(_step("remove", "todo", "Run the check once the tables have been played in 10.9."))
    return out


# Steps whose Done can quietly stop being true when files or folders move (marked "changed" then).
# Not: Before you start (VPX running is normal), Migrate and Test (new tables are normal).
TRACKED_STEPS = ("cabinet", "layout", "install", "settings", "popper")


def _build_hint(paths: dict[str, str], exe: bool) -> str:
    if not exe:
        return "Install it first."
    b = vpx_build_number(paths)
    if b is None:
        return "The wizard cannot tell which build is installed: start VPX 10.9 once (it writes its build to vpinball.log), or install the newest release above."
    return (f"Build {b} is installed. Build {pmove.RC_BUILD} fixes Popper's keys (no more low-level keyboard mode), stops the "
            "backglass and DMD windows stalling the playfield, and brings the new DMD look. Download the newest release above and install it.")


def _items(sid: str, step: dict[str, Any], paths: dict[str, str], data: dict[str, Any]) -> list[dict[str, Any]]:
    """The "To do" checklist of a step: what the tool can see is done."""

    ticks = data["steps"]
    cfg = data.get("settings", {})
    layout = lay.layout_from_paths(paths)
    exe = bool(layout.root) and (Path(layout.root) / lay.EXE_NAME).is_file()
    done = step["state"] == "done"
    if sid == "cabinet":
        return [
            {"text": "Say where the tool runs", "hint": "Choose below. On the vPin is the normal case; on a remote PC or a backup copy the steps that change the vPin are switched off.", "done": "where" in cfg},
            {"text": "10.8 VPX and Tables folders found", "hint": "Press Auto-Discover below and check the folders it fills in.", "done": _exists_dir(paths.get("source_vpx", "")) and _exists_dir(paths.get("source_tables", ""))},
            {"text": "Popper database found (or Popper is not used)", "hint": "Auto-Discover finds it. No Popper on this vPin? Tick the box below.", "done": bool(paths.get("source_popper_db")) or bool(ticks.get("popper_skip", {}).get("done"))},
        ]
    if sid == "layout":
        return [
            {"text": "Choose Default or Unified", "hint": "Click one of the two boxes below. Nothing is created or moved.", "done": bool(step.get("chosen"))},
            {"text": "The folders pass the checks", "hint": "Keep the suggested folders or type others. Another drive than the 10.8 tables means Copy instead of Hardlink.", "done": bool(step.get("chosen")) and not step.get("problems")},
        ]
    if sid == "before":
        return [
            {"text": "VPX and Popper are closed", "hint": "Close them; the wizard checks this itself.", "done": not inst.running_blockers()},
            {"text": "Full backup made", "hint": "Back up the VPX 10.8 folder, PinUPSystem and DirectOutput, then tick the box below.", "done": bool(ticks.get("backup", {}).get("done"))},
        ]
    if sid == "install":
        return [
            {"text": "Layout chosen (step 3)", "hint": "Change it in step 3.", "done": bool(layout.root)},
            {"text": "Release zip chosen", "hint": "Let the wizard download it, or enter a downloaded file.", "done": bool(ticks.get("install_zip", {}).get("path")) or exe},
            {"text": "VPX 10.9 installed", "hint": "Click Review Plan, tick \"Plan Reviewed & Approved\", then Install.", "done": exe},
            {"text": f"VPX 10.9 is build {pmove.RC_BUILD} (Release Candidate) or newer", "hint": _build_hint(paths, exe),
             "done": exe and (vpx_build_number(paths) or 0) >= pmove.RC_BUILD},
        ]
    if sid == "settings":
        sdir = layout.settings_dir
        ini = sdir / lay.INI_NAME if (sdir is not None and layout.configured) else None
        return [
            {"text": "Settings file exists", "hint": "The install creates it. Start VPX 10.9 once and finish (or dismiss) its own setup wizard.", "done": bool(ini and ini.is_file())},
            {"text": "Folders in VPinballX.ini point at the 10.9 Tables folder", "hint": "They still point at an old folder: click Fix the folders just below (a backup is made first).", "done": bool(ini and ini.is_file()) and not ini_folder_problems(ini, layout.tables), "problems": ini_folder_problems(ini, layout.tables)},
            {"text": "VPX settings synced: default location and custom location have the same input setup",
             "hint": "The plunger, nudge or button settings in VPX's default location (%APPDATA%\\VPinballX\\10.9, used when VPinballX_BGFX64.exe is started on its own) differ from the custom location (Settings\\10.9, used by VPinballX.cmd and Popper). Copy them across, or keep the custom location as it is, below.",
             "done": not input_drift_open(paths, data)},
            {"text": "Settings file has no repeated or unused settings", "hint": "Clean it up below: a dated backup is made first, and nothing changes in how VPX behaves.", "done": bool(ini and ini.is_file()) and not _ini_findings(ini)},
            {"text": "Screens confirmed", "hint": "Check the screens the wizard found and pick the setup below. The checks after it then only recommend what fits it.", "done": bool((cfg.get("display") or {}).get("screens"))},
            {"text": "VPinballX.ini has nothing left to fix",
             "hint": (f"To fix now: {', '.join(step.get('pending_fixes') or [])}. " if step.get("pending_fixes") else "")
                     + "Click Run Checks at the top, then Apply ticked fixes under VPinballX.ini settings to fix.", "done": done},
        ]
    if sid == "popper":
        db = paths.get("source_popper_db", "")
        skip = bool(ticks.get("popper_skip", {}).get("done"))
        sdir = layout.settings_dir
        keys = popper_keys(db, sdir / lay.INI_NAME if sdir is not None else None, vpx_build_number(paths)) if db and not skip else {"ok": skip}
        pc = popper_check(paths, ticks, local=where_runs(data) == "cabinet") if not skip else None
        emu_ok = skip or bool(ticks.get("popper_manual", {}).get("done")) or bool(pc and pc.get("found") and not pc.get("problems"))
        mp = pmove.move_plan(Path(db), layout) if db and not skip and Path(db).is_file() else {"ok": False}
        cnt = mp.get("counts") or {}
        # Done once tables play in 10.9; tables still ready to move show the step as MORE (not To do)
        moved = skip or bool(ticks.get("popper_moved", {}).get("done")) or (mp.get("ok") and cnt.get("on109", 0) > 0)
        more = int(cnt.get("ready", 0) or 0) if (mp.get("ok") and not skip) else 0
        return [
            {"text": "Popper database found, or Popper not used", "hint": "Found in step 1. No Popper? Tick 'I don't use Popper' below.", "done": bool(db) or skip},
            {"text": "Popper sees VPX 10.9's keys", "hint": keys.get("why", "") + (" Update PinUpMenu.exe to v2.0.0.24 or later (link below), or update VPX 10.9 to build 7447 or newer (step 4)." if not keys.get("ok") else ""), "done": bool(keys.get("ok"))},
            {"text": "10.9 emulator added and every path checks out", "hint": "Add it below (Automatic, or by hand as 'Visual Pinball X 10.9'), then fix what the check lists.", "done": emu_ok},
            {"text": "Tables moved to the 10.9 emulator", "hint": "Tick the tables to play in 10.9 below and click Backup & Apply. Their media, playlists and play counts move with them.", "done": bool(moved), "more": more},
        ]
    if sid == "migrate":
        return [
            {"text": "10.8 tables found", "hint": "From step 1.", "done": step.get("total", 0) > 0},
            {"text": "Destination folder chosen", "hint": "From the layout (step 3).", "done": bool(paths.get("dest_tables"))},
            {"text": "Scan the tables", "hint": "Set the migration type, then click Scan. Scanning only reads; nothing is copied yet.", "done": bool(step.get("scanned")) or done},
            {"text": "Tables migrated (the rest left out)", "hint": "Pick the tables in the scan results, then migrate. A table not wanted in 10.9 can be left out below.", "done": done,
             "more": len(step.get("remaining") or [])},
        ]
    if sid == "test":
        return [
            {"text": "Tables migrated", "hint": "Step 5.", "done": bool(step.get("tested_any")) or done},
            {"text": "Every table marked Pass or Fail", "hint": "Play each table in 10.9, then mark Pass or Fail below.", "done": done},
        ]
    if sid == "remove":
        verdict = str(ticks.get("remove_check", {}).get("verdict", ""))
        return [
            {"text": "Check run", "hint": "Run the read-only check below.", "done": bool(verdict)},
            {"text": "Check says yes", "hint": "Fix what it lists, then run it again.", "done": verdict.startswith("yes")},
        ]
    return []


# Items of the original page's post-migration checklist that wizard steps already cover
POST_COVERED = {"install-109": 4, "configure-109": 5, "configure-scoreview": 5, "dof-global": 5, "popper-emu": 6}


def post_checklist(state: Any) -> dict[str, Any]:
    """The original page's post-migration checklist for the last scan, without what steps 4, 6 and 7 cover."""

    import sys

    ui = sys.modules.get("migrate_vpx109_ui")
    plans = getattr(state, "last_plans", None) or []
    if ui is None or not plans or not hasattr(ui, "_build_checklist"):
        return {"items": [], "scanned": bool(plans)}
    try:
        items = ui._build_checklist(
            plans, getattr(state, "last_dest", None),
            dmd_global=getattr(state, "last_dmd_global", None), screenres=getattr(state, "last_screenres", None),
            dof_check=getattr(state, "last_dof_check", None), orphans=getattr(state, "last_orphans", None),
        )
    except Exception as exc:  # noqa: BLE001 - the checklist is extra, never break the step
        return {"items": [], "scanned": True, "error": str(exc)}
    ticks = load_status(state).get("settings", {}).get("post_check", {})
    out = [{"id": it["id"], "html": it["html"], "done": bool(ticks.get(it["id"]))} for it in items if it.get("id") not in POST_COVERED]
    return {"items": out, "scanned": True, "covered": sorted(set(POST_COVERED.values()))}


def settings_ini(state: Any) -> Path | None:
    layout = lay.layout_from_paths(state.paths)
    sdir = layout.settings_dir
    return sdir / lay.INI_NAME if (sdir is not None and layout.configured) else None


def _ini_findings(ini: Path | None) -> list[dict[str, Any]]:
    if ini is None or not ini.is_file():
        return []
    try:
        return iniclean.scan(ini.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return []


def _layout_step(core: Any, state: Any, data: dict[str, Any]) -> dict[str, Any]:
    saved = data.get("layout") if isinstance(data.get("layout"), dict) else None
    cur = lay.layout_from_paths(state.paths)
    if not cur.root:
        sug = choose.detect(core, state)
        return _step("layout", "todo", f"Choose Default or Unified. Suggested: {sug['recommended'].capitalize()}.", chosen=False, recommended=sug["recommended"])
    res = choose.check(core, state, cur.kind, cur.root, cur.tables)
    what = "Unified" if cur.kind == "unified" else "Default"
    where = cur.root if cur.kind == "unified" else f"program {cur.root}, tables {cur.tables}"
    origin = "" if saved else " (from the saved settings)"
    if res["errors"]:
        return _step("layout", "attention", f"{what}: {res['errors'][0]}", chosen=True, problems=res["errors"])
    return _step("layout", "done", f"{what}: {where}{origin}", chosen=True, problems=[])


def source_scan_notes(state: Any) -> list[dict[str, Any]]:
    """Problems in the 10.8 Tables folder the scan will not handle well, each as
    ``{issue, risk, fix, items}``: .vpx files in subfolders a normal scan skips, and table names
    that exist more than once (they would share one folder in 10.9)."""

    src = (state.paths.get("source_tables") or "").strip()
    if not src or not Path(src).is_dir():
        return []
    skip = {"pupvideos", "altsound", "altcolor", "music", "pinmame", "serum", "vni", "cache", "medias", "autosave", "user", "videos"}
    top: list[str] = []
    sub: list[str] = []
    seen = 0
    base_depth = len(Path(src).parts)
    for dirpath, dirnames, filenames in os.walk(src):
        depth = len(Path(dirpath).parts) - base_depth
        dirnames[:] = sorted(d for d in dirnames if d.casefold() not in skip) if depth < 3 else []
        for f in sorted(filenames):
            seen += 1
            if f.casefold().endswith(".vpx"):
                (top if depth == 0 else sub).append(os.path.relpath(os.path.join(dirpath, f), src))
        if seen > 20000:
            break
    out: list[dict[str, Any]] = []
    if sub and not state.options.get("recursive"):
        dmdish = all(re.search(r"\.(flexdmd|ultradmd)[\\/]", p, re.IGNORECASE) for p in sub)
        out.append({
            "issue": f"{len(sub)} .vpx file{'s' if len(sub) != 1 else ''} in subfolders {'are' if len(sub) != 1 else 'is'} not part of the scan",
            "risk": "If they are tables in use, they will not be migrated to 10.9 and will not show up there.",
            "fix": ("They all sit in FlexDMD / UltraDMD folders, which usually hold DMD content, not tables: most likely safe to ignore."
                    if dmdish else "If they are real tables, turn on Scan subfolders in the scan options. If they belong to DMD or asset folders, ignore this."),
            "items": sub[:60],
            "more": max(0, len(sub) - 60),
        })
    groups: dict[str, list[str]] = {}
    for rel in top + sub:
        groups.setdefault(Path(rel).stem.casefold(), []).append(rel)
    dups = {k: v for k, v in groups.items() if len(v) > 1}
    if dups:
        items = [f"{Path(v[0]).stem}: " + ", ".join(v) for v in dups.values()]
        out.append({
            "issue": f"{len(dups)} table name{'s' if len(dups) != 1 else ''} {'exist' if len(dups) != 1 else 'exists'} in more than one place",
            "risk": "In 10.9 each table gets a folder named after it, so two tables with the same name would end up in one folder and share (or overwrite) each other's files.",
            "fix": "Keep one of them, or rename one in 10.8 before migrating. If one is in a DMD folder only, it can ignore it.",
            "items": items[:60],
            "more": max(0, len(items) - 60),
        })
    return out


def restore_mig_options(state: Any, data: dict[str, Any]) -> None:
    """Once per start: step 5's Migration type and Advanced Options as the user last left them."""

    opts = getattr(state, "options", None)
    if getattr(state, "_mig_restored", False) or not isinstance(opts, dict):
        return
    state._mig_restored = True
    saved = data.get("settings", {}).get("mig_options") or {}
    if isinstance(saved, dict) and not getattr(state, "last_plans", None):
        for k, v in saved.items():
            if k in opts and (k != "mode" or v in {"copy", "hardlink", "move"}):
                opts[k] = v


def compute_steps(core: Any, state: Any, data: dict[str, Any]) -> list[dict[str, Any]]:
    """The steps in wizard order, each with a state, a summary, a "To do" list and its Gather / Decide text."""

    choose.restore(state, data)
    restore_mig_options(state, data)
    raw = {s["id"]: s for s in _compute_steps_raw(core, state, data)}
    raw["layout"] = _layout_step(core, state, data)
    if not raw["layout"]["chosen"] and raw["install"]["state"] != "done":
        raw["install"]["summary"] = "Choose the layout first (step 3)."
    raw["migrate"]["notes"] = source_scan_notes(state)
    where = where_runs(data)
    ticks = data["steps"]
    out: list[dict[str, Any]] = []
    for sid, _label in STEPS:
        step = raw[sid]
        step["manual"] = False
        step["cabinet_only"] = False
        if where != "cabinet" and sid in CABINET_ONLY_STEPS and step["state"] != "done":
            step["cabinet_only"] = True
            step["state"] = "todo"
            step["summary"] = "Do this on the vPin: the wizard is not running there." if where == "remote" else "Do this on the vPin after copying the tables over."
        manual = ticks.get(f"manual_{sid}", {})
        if manual.get("done") and step["state"] != "done":
            note = str(manual.get("note") or "").strip()
            step["state"] = "done"
            step["manual"] = True
            step["summary"] = "Done (by hand)" + (f": {note}" if note else ".")
        if sid == "migrate":
            step["scanned"] = bool(getattr(state, "last_plans", None))
        if sid == "test":
            step["tested_any"] = raw["migrate"].get("migrated", 0) > 0
        if sid == "popper":  # the step's two boxes, so a reload shows them as the user left them
            step["manual_done"] = bool(ticks.get("popper_manual", {}).get("done"))
            step["skip"] = bool(ticks.get("popper_skip", {}).get("done"))
        step["items"] = _items(sid, step, state.paths, data)
        step["more"] = max((int(i.get("more") or 0) for i in step["items"]), default=0)
        if step["state"] == "done" and not step["manual"] and not all(i["done"] for i in step["items"]):
            # a step is only Done when its whole To do list is done
            step["state"] = "todo"
            left = next(i["text"] for i in step["items"] if not i["done"])
            step["summary"] = f"{step['summary'].rstrip('.')}. Still to do: {left}."
        if sid == "cabinet":
            step["where_chosen"] = "where" in data.get("settings", {})
        # Was this step done before and is not now?  Then something changed on disk: say so (red).
        memory = data.setdefault("done_once", {})
        # Only an item that was done and is undone now counts: a To do item a newer build added is just
        # still to do, not a change (records from older builds have no item list: never flagged).
        if sid in TRACKED_STEPS and not step["cabinet_only"]:
            done_items = [i["text"] for i in step["items"] if i["done"]]
            if step["state"] == "done":
                memory[sid] = {"summary": step["summary"], "at": memory.get(sid, {}).get("at") or _now(), "items_done": done_items}
            elif sid in memory and memory[sid].get("items_done"):
                lost = [i for i in step["items"] if not i["done"] and i["text"] in memory[sid]["items_done"]]
                if lost:
                    step["changed_from"] = memory[sid].get("summary", "")
                    step["changed_items"] = [{"text": i["text"], "hint": i.get("hint", "")} for i in lost]
                    step["state"] = "changed"
        step["gather"] = STEP_GUIDE[sid]["gather"]
        step["decide"] = STEP_GUIDE[sid]["decide"]
        out.append(step)
    return out


def persist_layout_config(core: Any, state: Any) -> None:
    """Write the chosen folders into the config file too, so a restart or the original page sees them."""

    cfg = Path(state.config_path)
    layout = lay.layout_from_paths(state.paths)
    if not layout.root:
        return
    try:
        existing = cfg.read_text(encoding="utf-8") if cfg.is_file() else ""
        merged = core.merge_ini_section(existing, "vpx109", {"root": layout.root, "pref_path": layout.pref_value})
        if layout.tables:
            merged = core.merge_ini_section(merged, "paths", {"dest_tables": layout.tables})
        core._atomic_write_bytes(cfg, merged.encode("utf-8"))
    except OSError:
        pass  # the status file already has the choice


def _existing_file(p: str) -> str:
    """The remembered zip, only while it still exists (an old path in the field would just fail)."""

    try:
        return p if p and Path(p).is_file() else ""
    except OSError:
        return ""


def _installed_version(state: Any) -> str:
    layout = lay.layout_from_paths(state.paths)
    if not layout.root or not (Path(layout.root) / lay.EXE_NAME).is_file():
        return ""
    return str(inst.read_marker(Path(layout.root)).get("version") or "installed")


def installed_build(state: Any) -> str:
    """The VPX 10.9 build VPX itself logged last (``10.9.0 Beta Rev. 7328``), for an install the wizard
    did not make (no marker).  '' when there is no log."""

    return _logged_build(state.paths)


def vpx_build_number(paths: dict[str, str]) -> int | None:
    """The installed VPX 10.9 build number (7447): from the exe's own version, else the install marker or VPX's log."""

    return lay.installed_build(lay.layout_from_paths(paths))


def vpx_version_text(paths: dict[str, str]) -> str:
    """``10.9.0 build 7447`` as read from the installed exe ('' when it has no version resource)."""

    v = lay.installed_version(lay.layout_from_paths(paths))
    return f"{v[0]}.{v[1]}.{v[2]} build {v[3]}" if v and v[3] else ""


def input_drift(paths: dict[str, str]) -> dict[str, Any]:
    """Input set up with the exe (AppData settings) instead of VPinballX.cmd (the Unified file Popper uses)."""

    layout = lay.layout_from_paths(paths)
    if layout.kind != "unified" or not layout.pref_path:
        return {"found": False, "diffs": []}
    return tini.input_drift(lay.appdata_ini(), Path(layout.pref_path) / lay.INI_NAME)


def input_drift_open(paths: dict[str, str], data: dict[str, Any]) -> bool:
    """The input settings differ and the user has not chosen to keep Popper's file as it is."""

    d = input_drift(paths)
    # only when the default-location file was saved last (the setup was most likely made there): an older file
    # that differs is optional to look at, not a step left to do
    return bool(d["found"]) and bool(d.get("newer")) and data.get("ui", {}).get("input_keep") != d.get("sig")


def beta_brightness(ini: Path | None) -> list[str]:
    """``[DMD]`` / ``[Alpha]`` brightness values saved in the ini (``DMD Profile1DotBrightness = 40``).

    VPX 10.9 build 7447 reworked DMD and segment brightness: values saved by Beta 1 / 2 may look far too
    bright (scale DMD by about 1/25, segments by about 1/2, or clear them)."""

    if ini is None or not ini.is_file():
        return []
    out: list[str] = []
    section = ""
    try:
        lines = ini.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    for raw in lines:
        line = raw.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
        elif section.casefold() in {"dmd", "alpha"} and "=" in line and not line.startswith((";", "#")):
            k, v = (x.strip() for x in line.split("=", 1))
            if k.casefold().endswith("brightness") and v:
                out.append(f"[{section}] {k} = {v}")
    return out


def _logged_build(paths: dict[str, str]) -> str:
    import vpx109_audit as aud

    layout = lay.layout_from_paths(paths)
    if not layout.root or not (Path(layout.root) / lay.EXE_NAME).is_file():
        return ""
    logs = [d / aud.LOG_NAME for d in (layout.settings_dir, Path(layout.root)) if d is not None]
    logs = [p for p in logs if p.is_file()]
    for log in sorted(logs, key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            with log.open(encoding="utf-8", errors="replace") as fh:
                head = fh.read(4096)
        except OSError:
            continue
        if (b := aud.vpx_build(head)):
            return b
    return ""


def same_release(release: str, marker: str, built: str) -> bool | None:
    """Whether the installed VPX is ``release`` (``10.9.0-7328-abc1234``). ``None`` when unknown."""

    if not release:
        return None
    if marker and marker != "installed":
        return marker == release
    m = re.match(r"^(\d+\.\d+\.\d+)-(\d+)", release)
    b = re.match(r"^(\d+\.\d+\.\d+)\b.*?\bRev\.\s*(\d+)", built or "")
    if not m or not b:
        return None
    return m.group(1) == b.group(1) and m.group(2) == b.group(2)


def auto_discover(core: Any, state: Any, data: dict[str, Any]) -> str:
    """Once per start: when the 10.8 folders are not set (or are gone), run Auto-Discover by itself and
    save what it finds in the wizard's config.  Returns a note for step 1 ("" when nothing was done)."""

    with state.lock:
        if getattr(state, "_auto_discover", None) is not None:
            return str(state._auto_discover)
        state._auto_discover = ""
    if where_runs(data) != "cabinet" or not callable(getattr(state, "discover", None)):
        return ""
    src_vpx = (state.paths.get("source_vpx") or "").strip()
    src_tables = (state.paths.get("source_tables") or "").strip()
    if src_vpx and Path(src_vpx).is_dir() and src_tables and Path(src_tables).is_dir():
        return ""
    before = src_vpx or "not set"
    try:
        sr = (getattr(state, "scan_root", "") or "").strip()
        state.discover(scan_root=Path(sr) if sr else None)
    except Exception as exc:  # noqa: BLE001 - discovery is best effort
        state._auto_discover = f"Auto-Discover did not finish ({exc}). Press it below."
        return state._auto_discover
    now = (state.paths.get("source_vpx") or "").strip()
    if now:
        note = (f"The 10.8 folders were found by Auto-Discover when the wizard started ({now}). Check the folders below." if before == "not set"
                else f"The 10.8 folder {before} is gone; Auto-Discover found {now} when the wizard started. Check the folders below.")
        try:  # remember them for the next start
            cfg = Path(state.config_path)
            text = cfg.read_text(encoding="utf-8") if cfg.is_file() else ""
            keep = {k: state.paths.get(k, "") for k, _l, _k in core.PATH_CONFIG_KEYS if state.paths.get(k)}
            core._atomic_write_bytes(cfg, core.merge_ini_section(text, "paths", keep).encode("utf-8"))
        except OSError:
            pass
    else:
        note = "Auto-Discover ran when the wizard started but found no VPX 10.8 install. Enter the folders below."
    state._auto_discover = note
    return note


def fix_install_root(core: Any, state: Any, data: dict[str, Any]) -> str:
    """When the install folder in the settings does not hold VPinballX_BGFX64.exe but the folder VPX 10.9 really
    runs from does (its settings folder's install, <root>\\VPinballX, the 10.9 Tables folder's parent), use that
    one everywhere (the status bar, the Popper emulator, the launcher, the checks).  Returns a note, or ''."""

    root = (state.paths.get("vpx109_root") or "").strip()
    pref = (state.paths.get("vpx109_pref_path") or "").strip()
    if not root or Path(lay.join_path(root, lay.EXE_NAME)).is_file():
        return ""
    real = lay.find_install(root, pref, state.paths.get("dest_tables", ""))
    if not real or lay.same_path(real, root):
        return ""
    with state.lock:
        state.paths["vpx109_root"] = real
        if not pref or lay.same_path(pref, lay.default_pref_path(root)):
            state.paths["vpx109_pref_path"] = ""  # unified: <real>\Settings\10.9
    saved = data.get("layout")
    if isinstance(saved, dict) and saved.get("root") and lay.same_path(saved["root"], root):
        saved["root"] = real
        try:
            save_status(core, state, data)
        except OSError:
            pass
    note = f"The install folder was set to {root}, but VPX 10.9 is in {real} (VPinballX_BGFX64.exe): the wizard now uses {real}."
    try:
        history_of(state).observe("install-folder", "VPX 10.9 install folder", "install", {"corrected": note})
    except Exception:  # noqa: BLE001
        pass
    return note


def light_paths_check(state: Any, data: dict[str, Any]) -> dict[str, Any]:
    """The cheap, read-only part of the path recheck, for every refresh: the saved install folder, another VPX 10.9
    copy, the Tables folder, the launcher and the 10.8 folders.  Not Popper's database, shares or free space
    (those are the button's).  Findings go to the history once, and again when they clear."""

    out: dict[str, Any] = {"warn": 0, "bad": 0, "titles": []}
    if where_runs(data) != "cabinet":
        return out
    layout = lay.layout_from_paths(state.paths)
    if not layout.root:
        return out
    try:
        items = recheck.scan(layout, state.paths)
    except Exception:  # noqa: BLE001 - a check must never break the page
        return out
    todo = [i for i in items if i["status"] in ("warn", "bad")]
    out["warn"] = sum(1 for i in todo if i["status"] == "warn")
    out["bad"] = sum(1 for i in todo if i["status"] == "bad")
    out["titles"] = [i["title"] for i in todo[:3]]
    try:
        history_of(state).observe("paths", "Folders and paths", "layout", {i["id"]: i["title"] for i in todo})
    except Exception:  # noqa: BLE001
        pass
    return out


def state_payload(core: Any, state: Any) -> dict[str, Any]:
    data = load_status(state)
    choose.restore(state, data)
    root_note = fix_install_root(core, state, data)
    discover_note = auto_discover(core, state, data)
    before = json.dumps(data.get("done_once", {}), sort_keys=True)
    steps = compute_steps(core, state, data)
    try:
        hist.observe_steps(history_of(state), steps, history_cause(state))
    except Exception:  # noqa: BLE001 - history never breaks the page
        traceback.print_exc()
    if json.dumps(data.get("done_once", {}), sort_keys=True) != before:
        try:  # remember newly finished steps (only when that changed)
            save_status(core, state, data)
        except OSError:
            pass
    if discover_note:
        for st_ in steps:
            if st_["id"] == "cabinet":
                st_["discover_note"] = discover_note
    return {
        "steps": steps,
        "ui": data.get("ui", {}),
        "problems": [{"id": i, "label": lab, "hint": h} for i, lab, h in PROBLEMS],
        "paths": {k: state.paths.get(k, "") for k in ("vpx109_root", "vpx109_pref_path", "dest_tables", "source_tables", "source_popper_db")},
        "status_file": " and ".join(str(x) for x in status_paths(state)),
        "zip_path": _existing_file(data.get("steps", {}).get("install_zip", {}).get("path", "")),
        "installed_version": _installed_version(state),
        "paths_check": light_paths_check(state, data),
        "vpx_build": vpx_build_number(state.paths),
        "rc_build": pmove.RC_BUILD,
        "beta_brightness": beta_brightness((lay.layout_from_paths(state.paths).settings_dir or Path("/nonexistent")) / lay.INI_NAME)
        if (vpx_build_number(state.paths) or 0) >= pmove.RC_BUILD else [],
        "settings": data.get("settings", {}),
        "where": where_runs(data),
        "layout": data.get("layout") or {},
        "layout_kind": lay.layout_from_paths(state.paths).kind,
        "current": data.get("ui", {}).get("current", ""),
        "counts": _counts(state, data, steps),
        "root_note": root_note,
    }


def _counts(state: Any, data: dict[str, Any], steps: list[dict[str, Any]]) -> dict[str, int]:
    """The status bar's numbers: tables migrated and audited, of all (without the ones left out)."""

    mig = next((s for s in steps if s.get("id") == "migrate"), {})
    total = int(mig.get("total") or 0) - len(mig.get("left_out") or [])
    try:
        rows = table_rows(state, data)
    except Exception:  # noqa: BLE001
        rows = []
    audited = sum(1 for r in rows if (r.get("audit") or {}).get("status"))
    return {"total": max(total, 0), "migrated": int(mig.get("migrated") or 0), "in109": len(rows), "audited": audited,
            "tested": sum(1 for r in rows if r.get("result"))}


# --------------------------------------------------------------------------- jobs


class Job:
    """One background job at a time (install, removal check, audit)."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.cancel = threading.Event()
        self.data: dict[str, Any] = {"status": "idle", "name": "", "message": "", "current": 0, "total": 0, "result": None, "error": ""}

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return dict(self.data)

    def start(self, name: str, fn: Callable[[Callable[[int, int, str], None], Callable[[], bool]], Any]) -> None:
        with self.lock:
            if self.data["status"] == "running":
                raise ValueError("Another job is still running; wait for it or cancel it.")
            self.cancel.clear()
            self.data = {"status": "running", "name": name, "message": "Starting...", "current": 0, "total": 0, "result": None, "error": ""}

        def progress(done: int, total: int, msg: str) -> None:
            with self.lock:
                self.data.update({"current": done, "total": total, "message": msg})

        def work() -> None:
            try:
                res = fn(progress, self.cancel.is_set)
                cancelled = self.cancel.is_set()
                with self.lock:
                    self.data.update({"status": "cancelled" if cancelled else "done", "result": res, "message": "Cancelled." if cancelled else "Done."})
            except Exception as exc:  # noqa: BLE001 - shown to the user
                traceback.print_exc()
                with self.lock:
                    self.data.update({"status": "error", "error": str(exc), "message": str(exc)})

        threading.Thread(target=work, daemon=True).start()


def job_of(state: Any) -> Job:
    job = getattr(state, "_guide_job", None)
    if job is None:
        job = Job()
        state._guide_job = job
    return job


# --------------------------------------------------------------------------- handlers


def _core() -> Any:
    import sys

    return sys.modules.get("migrate_vpx109") or sys.modules["__main__"]


def _need_idle(state: Any) -> None:
    with state.lock:
        if state.job.get("status") == "running":
            raise ValueError("A scan or migration is running; wait for it to finish.")


def nix_review(core: Any, state: Any, tables: Path) -> dict[str, Any]:
    """The ScoreView layouts review plus the DMD positions report (step 4)."""

    rev = nixr.review(tables, settings_ini(state))
    rev["dmd"] = dmd_report(core, state)
    return rev


def dmd_report(core: Any, state: Any) -> dict[str, Any]:
    """The DMD positions report (step 6, and the reminder in step 5), from this session's scan and the files now."""

    info: dict[str, Any] = {}
    dkeys: set[str] = set()
    try:
        vm = (state.paths.get("source_vpinmame") or "").strip()
        if vm and Path(vm).is_dir():
            g_ov, per_rom = core.load_dmddevice_overrides(Path(vm))
            info = {"per_rom": len(per_rom), "global": bool(g_ov)}
            dkeys = set(per_rom)
    except Exception:  # noqa: BLE001 - a report line only
        info = {}
    tables = Path(state.paths.get("dest_tables") or "")
    root = (state.paths.get("vpx109_root") or "").strip()
    ml_on = bool(mloop.plugin_info(Path(root) if root and Path(root).is_dir() else None).get("installed"))

    def fulldmd(plan: Any) -> str:  # what puts this table's DMD on its FullDMD video (Health Check, DMD & FullDMD)
        dest = getattr(plan, "dest_dir", None)
        if not dest or not tables.is_dir():
            return ""
        folder = tables / Path(dest).name
        if not folder.is_dir():
            return ""
        names = [str(n) for n in (getattr(plan, "pup_dir", None) and Path(plan.pup_dir).name, getattr(plan, "rom", None), getattr(plan, "base_rom", None), getattr(plan, "pup_pack", None)) if n]
        try:
            pack, _e = pupdmd.find_pack(folder, names)
            if pack is not None and core.inspect_pup_screens(pack).has_active_scoreview:
                return "its PuP pack"
        except Exception:  # noqa: BLE001 - a report line only
            pass
        return "MediaLoop" if ml_on and mloop.scoreview_media(folder) else ""

    return nixr.dmd_report(getattr(state, "last_plans", None) or [],
                           bool((getattr(state, "options", None) or {}).get("migrate_dmd_positions")), info,
                           keys=dkeys, section_matches=core.ini_section_matches, placed_by_medialoop=core.medialoop_places_dmd,
                           fulldmd=fulldmd)


def b2s_art_review(core: Any, state: Any) -> dict[str, Any]:
    """The tables that can show their backglass's FullDMD art with the DMD inside it, and the ones that show
    an empty DMD window today (step 6)."""

    data = load_status(state)
    build = vpx_build_number(state.paths)
    disp_saved = data.get("settings", {}).get("display") or {}
    out: dict[str, Any] = {"ok": False, "reason": "", "offer": [], "empty": [], "applied": [], "skipped": [], "build": build,
                           "popper": bool(state.paths.get("source_popper_db")) and not data["steps"].get("popper_skip", {}).get("done")}
    plans = getattr(state, "last_plans", None) or []
    tables = Path(state.paths.get("dest_tables") or "")
    if not plans or not tables.is_dir():
        out["reason"] = "Scan the tables in step 5 first."
        return out
    vm = (state.paths.get("source_vpinmame") or "").strip()
    g_ov, per_rom = core.load_dmddevice_overrides(Path(vm)) if vm and Path(vm).is_dir() else (None, {})
    mons = disp.detect(core, state).get("monitors") or []
    app = settings_ini(state)
    av = core.read_ini_values(app) if app is not None and app.is_file() else {}
    app_prio: dict[str, int] = {}
    for r in ("nixie", "b2s", "pup"):
        try:
            app_prio[r] = int(float(av.get("scoreview", {}).get(f"priority.{r}", "") or 0))
        except ValueError:
            app_prio[r] = 0

    def pup_sv(plan: Any) -> dict[str, Any]:  # the same ScoreView check as Migrate, plus the screens the pack uses
        pd = getattr(plan, "pup_dir", None)
        if pd is None or not Path(pd).is_dir():
            return {"pack": "", "on_dmd": False, "uses": None}
        return {"pack": getattr(plan, "pup_pack", None) or Path(pd).name, "on_dmd": bool(core.inspect_pup_screens(Path(pd)).has_active_scoreview),
                "uses": b2art.pup_screens_used(Path(pd))}

    rv = b2art.review(tables, plans, per_rom, g_ov, mons, lambda p: core.read_ini_values(p) if p is not None and p.is_file() else {}, app_prio, pup_sv)
    out.update(rv)
    if (disp_saved.get("screens") or 0) < 3 or disp_saved.get("real_dmd"):
        out["reason"] = "Only for a DMD screen (three or four screens, no real DMD): pick the setup above."
        out["offer"], out["skipped"] = [], []
    elif build is not None and build < b2art.MIN_BUILD:
        out["reason"] = f"Needs VPX 10.9 build {b2art.MIN_BUILD} or newer (installed: {build}): the B2S plugin of older builds does not read the DMD entry."
        out["offer"], out["skipped"] = [], []
    out["ok"] = True
    return out


def pupdmd_review(core: Any, state: Any) -> dict[str, Any]:
    """DMD & FullDMD of the tables with a PuP pack (step 6): which need their DMD placed from DmdDevice.ini,
    their DMD screen made whole, PuP given the screen, or their FullDMD video copied into the table's pack."""

    out: dict[str, Any] = {"ok": False, "reason": "", "fix": [], "good": [], "other": [], "applied": [], "custom": [], "global": None, "screen": None}
    plans = getattr(state, "last_plans", None) or []
    tables = Path(state.paths.get("dest_tables") or "")
    if not plans or not tables.is_dir():
        out["reason"] = "Shown after this session's table scan."
        return out
    vm = (state.paths.get("source_vpinmame") or "").strip()
    g_ov, per_rom = core.load_dmddevice_overrides(Path(vm)) if vm and Path(vm).is_dir() else (None, {})
    app = settings_ini(state)
    av = core.read_ini_values(app) if app is not None and app.is_file() else {}
    sv = av.get("scoreview", {})
    mons = disp.detect(core, state).get("monitors") or []
    screen = pupdmd.scoreview_screen(sv, mons)
    sysv = (state.paths.get("source_pupvideos") or "").strip()

    def active(pack: Path) -> tuple[bool, int | None]:
        info = core.inspect_pup_screens(pack)
        return bool(info.has_active_scoreview), info.scoreview_screen_num

    rv = pupdmd.review(tables, plans, per_rom, g_ov, screen, lambda p: core.read_ini_values(p) if p.is_file() else {}, active,
                       Path(sysv) if sysv and Path(sysv).is_dir() else None, sv)
    out.update({"fix": rv["fix"], "good": rv["ok"], "other": rv["other"], "applied": rv["applied"], "custom": rv["custom"], "restore": rv["restore"]})
    out["screen"] = {"origin": list(screen[0]), "size": list(screen[1])} if screen else None
    if app is not None and app.is_file() and (rv["fix"] or rv["ok"]):
        g = pupdmd.global_priority(sv)
        out["global"] = {**g, "ini": str(app)}
    out["dmddevice"] = bool(per_rom or g_ov)
    out["ok"] = True
    return out


def medialoop_review(core: Any, state: Any) -> dict[str, Any]:
    """DMD & FullDMD of the tables without a PuP pack on the DMD screen, through MediaLoop."""

    out: dict[str, Any] = {"ok": False, "reason": "", "fix": [], "good": [], "other": [], "applied": [], "custom": [], "global": None, "plugin": None}
    root = (state.paths.get("vpx109_root") or "").strip()
    out["plugin"] = mloop.plugin_info(Path(root) if root and Path(root).is_dir() else None)
    plans = getattr(state, "last_plans", None) or []
    tables = Path(state.paths.get("dest_tables") or "")
    if not plans or not tables.is_dir():
        out["reason"] = "Shown after this session's table scan."
        return out
    vm = (state.paths.get("source_vpinmame") or "").strip()
    g_ov, per_rom = core.load_dmddevice_overrides(Path(vm)) if vm and Path(vm).is_dir() else (None, {})
    app = settings_ini(state)
    av = core.read_ini_values(app) if app is not None and app.is_file() else {}
    screen = pupdmd.scoreview_screen(av.get("scoreview", {}), disp.detect(core, state).get("monitors") or [])
    rv = mloop.review(tables, plans, per_rom, g_ov, screen, lambda p: core.read_ini_values(p) if p.is_file() else {},
                      lambda pk: bool(core.inspect_pup_screens(pk).has_active_scoreview), av.get("scoreview", {}))
    out.update(rv)
    if app is not None and app.is_file():
        out["global"] = {**mloop.global_plan(av), "ini": str(app)}
    out["dmddevice"] = bool(per_rom or g_ov)
    out["ok"] = True
    return out


_ONLINE_CACHE: dict[str, tuple[float, Any]] = {}


def _cached(key: str, fn: Callable[[], Any], seconds: float = 6 * 3600, fresh: bool = False) -> Any:
    """GitHub lookups at most every 6 hours (the API allows 60 an hour without an account)."""

    hit = _ONLINE_CACHE.get(key)
    if hit and not fresh and time.time() - hit[0] < seconds:
        return hit[1]
    val = fn()
    _ONLINE_CACHE[key] = (time.time(), val)
    return val


def medialoop_online(fresh: bool = False) -> dict[str, Any]:
    return _cached("medialoop", mloop.newest_online, fresh=fresh)


def _restore_old_medialoop(vpx_root: Path) -> str:
    """After a VPX update whose MediaLoop install failed: put the MediaLoop the update moved to _previous back."""

    prev = vpx_root / "_previous"
    cands = sorted((p for p in prev.glob("*/plugins/medialoop") if p.is_dir()), key=lambda p: p.stat().st_mtime, reverse=True) if prev.is_dir() else []
    dest = vpx_root / "plugins" / "medialoop"
    if not cands or dest.exists():
        return ""
    shutil.copytree(cands[0], dest)
    return mloop.plugin_info(vpx_root).get("version") or "(unknown version)"


def medialoop_install_newest(vpx_root: Path) -> dict[str, Any]:
    info = medialoop_online(fresh=True)
    if not info.get("url"):
        raise ValueError(str(info.get("error") or "no MediaLoop build found on GitHub"))
    res = mloop.install(vpx_root, mloop._get(info["url"], timeout=120))
    res.setdefault("message", f"MediaLoop {res.get('version', '')} installed in {vpx_root}\\plugins\\medialoop.")
    return res


def _vkey(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", str(v or ""))) or (0,)


def updates_status(core: Any, state: Any, fresh: bool = False) -> dict[str, Any]:
    """The status bar's update line: VPX 10.9 and MediaLoop, installed and newest (GitHub, cached)."""

    root = (state.paths.get("vpx109_root") or "").strip()
    pi = mloop.plugin_info(Path(root) if root and Path(root).is_dir() else None)
    out: dict[str, Any] = {"vpx": None, "medialoop": {"installed": pi.get("installed"), "version": pi.get("version", ""), "folder": pi.get("folder", ""),
                                                      "newest": "", "newer": False, "error": ""}}
    try:
        on = medialoop_online(fresh)
        out["medialoop"]["newest"] = str(on.get("version") or "")
        out["medialoop"]["error"] = str(on.get("error") or "")
        if on.get("version"):
            out["medialoop"]["newer"] = (not pi.get("installed")) or bool(pi.get("mismatch")) or _vkey(on["version"]) > _vkey(pi.get("version", ""))
    except Exception as exc:  # noqa: BLE001 - offline: the bar says so
        out["medialoop"]["error"] = str(exc)
    try:
        out["vpx"] = _cached("vpx-release", lambda: handle_post(state, "/api/guide/release-info", {}), fresh=fresh)
    except Exception as exc:  # noqa: BLE001
        out["vpx"] = {"error": str(exc)}
    out["medialoop"]["mismatch"] = bool(pi.get("mismatch"))
    out["medialoop"]["cfg_version"] = pi.get("cfg_version", "")
    if getattr(state, "_ml_warning", ""):
        out["medialoop"]["warning"] = state._ml_warning
    auto = medialoop_auto(state, out["medialoop"], root)
    if auto.startswith("WAIT: "):
        out["medialoop"]["waiting"] = auto[6:]
        auto = ""
    if auto:
        state._ml_warning = "" if "could not" not in auto else auto
        out["medialoop_auto"] = auto
        pi = mloop.plugin_info(Path(root))
        out["medialoop"].update(installed=pi.get("installed"), version=pi.get("version", ""), folder=pi.get("folder", ""),
                                newer=bool(out["medialoop"].get("newest")) and _vkey(out["medialoop"]["newest"]) > _vkey(pi.get("version", "")))
    return out


def core_values(ini: Path) -> dict[str, dict[str, str]]:
    return _core().read_ini_values(ini)


def medialoop_auto(state: Any, ml: dict[str, Any], root: str) -> str:
    """The wizard keeps MediaLoop installed and current by itself (VPX 10.9 may have been installed without it):
    once per session, on the vPin, when VPX 10.9 is there and not running, and GitHub has a newer build.
    Returns what it did, or ''."""

    if not ml.get("newer") or not ml.get("newest") or getattr(state, "_ml_auto_done", False):
        return ""
    if not root or not Path(lay.join_path(root, lay.EXE_NAME)).is_file():
        return ""
    if where_runs(load_status(state)) != "cabinet":
        return ""  # a remote or backup run: the status bar keeps its button
    busy = inst.running_blockers()
    if busy:  # tried again on the next look (the page asks every minute while this shows)
        return f"WAIT: MediaLoop {ml.get('newest')} is ready to install: close {', '.join(busy)} and it installs by itself."
    state._ml_auto_done = True
    was = ml.get("version") or ""
    try:
        res = medialoop_install_newest(Path(root))
    except Exception as exc:  # noqa: BLE001 - the button stays for a try by hand
        msg = f"MediaLoop {ml.get('newest')} could not be installed by itself ({exc}): use Install MediaLoop in the status bar."
    else:
        msg = (f"MediaLoop updated by itself: {was} -> {res.get('version')}" if was else f"MediaLoop {res.get('version')} installed by itself") + f" in {root}\\plugins\\medialoop."
        try:  # and switched on (Enable = 1, its ScoreView priority), as the MediaLoop section would
            ini = settings_ini(state)
            if ini is not None and ini.is_file():
                g = mloop.global_plan(core_values(ini))
                if g.get("needs"):
                    msg += " " + mloop.apply_global(ini, g["updates"], _core().merge_ini_section)
        except Exception as exc:  # noqa: BLE001
            msg += f" (switch it on in the MediaLoop section: {exc})"
    try:
        history_of(state).observe("medialoop-install", "MediaLoop plugin", "settings", {"auto": msg})
    except Exception:  # noqa: BLE001
        pass
    return msg


def scan_export(core: Any, state: Any) -> bytes:
    """The JSON of step 5's Export scan results: what is in 10.8 and 10.9, and why each table is or is not migrated."""

    import vpx109_version as ver

    plans = list(getattr(state, "last_plans", None) or [])
    data = load_status(state)
    skip: set[str] = set()
    try:
        skip = set(core.layout_for(state._build_args(state.paths, state.options, media_only=False)).skip_stems)
    except Exception:  # noqa: BLE001 - the export still works without the Popper list
        pass
    extras: dict[str, Any] = {}

    def add(key: str, fn: Callable[[], Any]) -> None:
        try:
            extras[key] = fn()
        except Exception as exc:  # noqa: BLE001 - one failing part must not stop the export
            extras[key] = {"error": str(exc)[:200]}

    add("scan_notes", lambda: source_scan_notes(state))
    add("scan_summary", lambda: state._summary_payload())
    add("hardlink_issue", lambda: state._hardlink_issue())
    add("update_changed_tables", lambda: {k: [t["table"] if isinstance(t, dict) else t for t in v] if isinstance(v, list) else v
                                          for k, v in refresh.review(plans, _migration_mode(state), core.MUTABLE_KINDS).items() if k in {"ok", "reason", "tables", "newer", "checked", "same"}})
    add("steps", lambda: [{"id": x["id"], "state": x["state"], "summary": x["summary"]} for x in _compute_steps_raw(core, state, data)])
    add("popper", lambda: {"database": state.paths.get("source_popper_db", ""), "not_using_popper": bool(data["steps"].get("popper_skip", {}).get("done"))})
    return diag.to_json(diag.build(version=ver.VERSION, mode=_migration_mode(state), options=dict(getattr(state, "options", {}) or {}),
                                   paths={k: str(v) for k, v in (state.paths or {}).items()}, plans=plans, skip_keys=skip,
                                   ignored_fn=core.ignored_table, left_out=data.get("left_out") or [], scanned=bool(plans), extras=extras))


def handle_get(state: Any, path: str, query: dict[str, list[str]]) -> tuple[int, Any, str]:
    """``(status, payload, kind)``; kind is ``json`` or ``csv``."""

    core = _core()
    if path == "/api/guide/state":
        return 200, state_payload(core, state), "json"
    if path == "/api/guide/tables":
        data = load_status(state)
        return 200, {"tables": table_rows(state, data), "problems": [{"id": i, "label": lab, "hint": h} for i, lab, h in PROBLEMS]}, "json"
    if path in {"/api/guide/report.html", "/api/guide/report.csv"}:
        import sys as _sys

        import vpx109_report as rep
        import vpx109_version as ver

        ui = _sys.modules.get("migrate_vpx109_ui")
        if ui is None or not getattr(state, "last_plans", None):
            return 404, {"error": "Scan the tables first (step 5)."}, "json"
        full = state.get_state_payload(include_tables=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M")
        if path.endswith(".html"):
            body_ = rep.build_html(full.get("tables") or [], full.get("scan_summary") or {}, version=ver.VERSION).encode("utf-8")
            return 200, (body_, "text/html; charset=utf-8", f"vpx-migration-report-{stamp}.html"), "download"
        return 200, (rep.build_csv(full.get("tables") or []), "text/csv; charset=utf-8", f"vpx-migration-report-{stamp}.csv"), "download"
    if path in {"/api/guide/audit-report", "/api/guide/audit-report.html", "/api/guide/audit-report-view"}:
        import vpx109_audit_report as arep
        import vpx109_version as ver

        rep = arep.build_report(load_status(state).get("tables") or {}, version=ver.VERSION)
        if path.endswith("-view"):
            return 200, (arep.view_page(rep).encode("utf-8"), "text/html; charset=utf-8"), "page"
        if path.endswith(".html"):
            if not rep["counts"]["audited"]:
                return 404, {"error": "No audits yet: audit some tables first."}, "json"
            stamp = datetime.now().strftime("%Y%m%d-%H%M")
            return 200, (rep["page"].encode("utf-8"), "text/html; charset=utf-8", f"vpx109-audit-report-{stamp}.html"), "download"
        return 200, {"html": rep["html"], "counts": rep["counts"]}, "json"
    if path == "/api/guide/audit-logs.zip":
        import vpx109_audit as aud
        import vpx109_version as ver

        blob, n = aud.build_logs_zip(lay.layout_from_paths(state.paths), load_status(state).get("tables") or {}, version=ver.VERSION)
        if not n:
            return 404, {"error": "No audit logs yet: audit some tables first."}, "json"
        stamp = datetime.now().strftime("%Y%m%d-%H%M")
        return 200, (blob, "application/zip", f"vpx109-audit-logs-{stamp}.zip"), "download"
    if path in {"/api/guide/scoreview-report.csv", "/api/guide/scoreview-report.html"}:
        import vpx109_version as ver

        tables = Path(state.paths.get("dest_tables") or "")
        if not tables.is_dir():
            return 404, {"error": "No 10.9 Tables folder yet: migrate the tables first (step 5)."}, "json"
        rev = nix_review(core, state, tables)
        stamp = datetime.now().strftime("%Y%m%d-%H%M")
        if path.endswith(".html"):
            return 200, (nixr.report_html(rev, ver.VERSION).encode("utf-8"), "text/html; charset=utf-8", f"vpx109-scoreview-dmd-report-{stamp}.html"), "download"
        return 200, (nixr.report_csv(rev), "text/csv; charset=utf-8", f"vpx109-scoreview-dmd-report-{stamp}.csv"), "download"
    if path == "/api/guide/scan-export.json":
        stamp = datetime.now().strftime("%Y%m%d-%H%M")
        return 200, (scan_export(core, state), "application/json; charset=utf-8", f"vpx-migration-scan-export-{stamp}.json"), "download"
    if path == "/api/guide/export.csv":
        return 200, export_csv(state), "csv"
    if path in {"/api/guide/heartbeat", "/api/guide/bye"}:
        watcher = getattr(state, "_autostop", None)
        tab = (query.get("tab") or [""])[0]
        if watcher is not None:
            (watcher.beat if path.endswith("heartbeat") else watcher.bye)(tab)
        return 200, {"ok": True}, "json"
    if path == "/api/guide/job":
        return 200, job_of(state).snapshot(), "json"
    if path == "/api/guide/removal-result":
        return 200, getattr(state, "_guide_removal", None) or {}, "json"
    return 404, {"error": "Not found"}, "json"


def history_of(state: Any) -> hist.History:
    return hist.of(state, lambda st: status_path(st).parent)


def history_cause(state: Any) -> str:
    """What happened just before a check changed, when the wizard can see it: a new VPX build, or VPinballX.ini
    written since the last check (VPX rewrites it when it exits)."""

    h = history_of(state)
    meta = h.snap.setdefault("_meta", {})
    notes: list[str] = []
    try:
        build = str(vpx_build_number(state.paths) or "")
    except Exception:  # noqa: BLE001
        build = ""
    if build and meta.get("vpx_build") and meta["vpx_build"] != build:
        meta["vpx_build_changed"] = f"VPX build {meta['vpx_build']} -> {build} at {datetime.now():%H:%M}"
    if build:
        meta["vpx_build"] = build
    ini = settings_ini(state)
    try:
        mt = f"{ini.stat().st_mtime:.0f}" if ini is not None and ini.is_file() else ""
    except OSError:
        mt = ""
    if mt and meta.get("ini_mtime") and meta["ini_mtime"] != mt:
        notes.append(f"VPinballX.ini was written at {datetime.fromtimestamp(float(mt)):%H:%M:%S}")
    if mt:
        meta["ini_mtime"] = mt
    if meta.get("vpx_build_changed"):
        notes.insert(0, str(meta["vpx_build_changed"]))
    return "; ".join(notes)


def observe_history(state: Any, path: str, res: Any) -> None:
    try:
        if hist.items_for(path, res) is not None:
            hist.observe_result(history_of(state), path, res, history_cause(state))
    except Exception:  # noqa: BLE001 - history never breaks a check
        traceback.print_exc()


def handle_post(state: Any, path: str, body: dict[str, Any]) -> dict[str, Any]:
    if path == "/api/guide/updates":
        return updates_status(_core(), state, bool(body.get("fresh")))
    if path == "/api/guide/history":
        step = str(body.get("step") or "") or None
        h = history_of(state)
        return {"entries": h.recent(step, int(body.get("limit") or 60)), "log": str(h.log)}
    res = _handle_post(state, path, body)
    observe_history(state, path, res)
    return res


def _handle_post(state: Any, path: str, body: dict[str, Any]) -> dict[str, Any]:
    core = _core()
    job = job_of(state)
    if path == "/api/guide/recheck":
        return state_payload(core, state)
    if path == "/api/guide/tick":
        key = str(body.get("key") or "")
        if key not in {"backup", "popper_manual", "popper_skip"}:
            raise ValueError("Unknown tick.")
        data = load_status(state)
        data["steps"][key] = {"done": bool(body.get("value")), "at": _now()}
        save_status(core, state, data)
        return state_payload(core, state)
    if path == "/api/guide/open":
        data = load_status(state)
        data["ui"][str(body.get("id") or "")] = bool(body.get("open"))
        save_status(core, state, data)
        return {"ok": True}
    if path == "/api/guide/current":
        sid = str(body.get("id") or "")
        if sid not in dict(STEPS):
            raise ValueError("Unknown step.")
        data = load_status(state)
        data["ui"]["current"] = sid
        save_status(core, state, data)
        return {"ok": True}
    if path == "/api/guide/manual-done":
        sid = str(body.get("id") or "")
        if sid not in dict(STEPS):
            raise ValueError("Unknown step.")
        data = load_status(state)
        if body.get("value"):
            data["steps"][f"manual_{sid}"] = {"done": True, "note": str(body.get("note") or "")[:300], "at": _now()}
        else:
            data["steps"].pop(f"manual_{sid}", None)
        save_status(core, state, data)
        return state_payload(core, state)
    require_cabinet(state, path)
    if path == "/api/guide/table-result":
        return set_table_result(core, state, body)
    if path == "/api/guide/job-cancel":
        job.cancel.set()
        return {"ok": True}

    if path == "/api/guide/layout-detect":
        return choose.detect(core, state)
    if path == "/api/guide/layout-check":
        return choose.check(core, state, str(body.get("kind") or ""), str(body.get("root") or ""), str(body.get("tables") or ""))
    if path == "/api/guide/layout-set":
        data = load_status(state)
        res = choose.apply(core, state, data, str(body.get("kind") or ""), str(body.get("root") or ""), str(body.get("tables") or ""), _now())
        save_status(core, state, data)
        persist_layout_config(core, state)
        return {"check": res, "state": state_payload(core, state)}
    if path == "/api/guide/paths-recheck":
        sd = load_status(state)
        if where_runs(sd) != "cabinet":
            return {"items": [], "summary": {}, "note": "The folders are checked on the vPin itself. Run the wizard there (step 1) to recheck them."}
        layout = lay.layout_from_paths(state.paths)
        try:
            lchk = choose.check(core, state, layout.kind, layout.root, layout.tables if layout.kind == "default" else "")
        except Exception:  # noqa: BLE001 - one failing check must not hide the others
            lchk = None
        pchk = popper_check(state.paths, sd["steps"], local=True)
        items = recheck.scan(layout, state.paths, layout_check=lchk, popper=pchk)
        return {"items": items, "summary": recheck.summary(items), "note": ""}
    if path == "/api/guide/paths-recheck-launcher":
        layout = lay.layout_from_paths(state.paths)
        if layout.kind != "unified" or not layout.root or not Path(layout.exe).is_file():
            raise ValueError("The launcher belongs in the Unified install folder, next to VPinballX_BGFX64.exe.")
        return {"ok": True, "message": inst.write_launcher(layout)}
    if path == "/api/guide/use-install":
        new_root = str(body.get("root") or "").strip()
        if not new_root or not (Path(new_root) / lay.EXE_NAME).is_file():
            raise ValueError("VPX 10.9 is not in that folder.")
        data = load_status(state)
        cur = lay.layout_from_paths(state.paths)
        choose.apply(core, state, data, cur.kind, new_root, cur.tables if cur.kind == "default" else "", _now())
        save_status(core, state, data)
        persist_layout_config(core, state)
        return state_payload(core, state)
    if path == "/api/guide/ini-fix-folders":
        ini = settings_ini(state)
        layout = lay.layout_from_paths(state.paths)
        if ini is None or not ini.is_file() or not layout.tables:
            raise ValueError("No VPinballX.ini or no 10.9 Tables folder yet.")
        if inst.running_blockers():
            raise ValueError("Close VPX first: it rewrites VPinballX.ini when it exits.")
        res = fix_ini_folders(core, ini, layout.tables)
        res["problems"] = ini_folder_problems(ini, layout.tables)
        return res
    if path == "/api/guide/leave-out":
        stem = str(body.get("stem") or "").strip()
        if not stem:
            raise ValueError("Which table?")
        data = load_status(state)
        lo = [x for x in (data.get("left_out") or []) if str(x).casefold() != stem.casefold()]
        if body.get("value", True):
            lo.append(stem)
        data["left_out"] = lo
        save_status(core, state, data)
        return state_payload(core, state)
    if path == "/api/guide/set-paths":
        # the wizard's own folder fields (step 1): only the 10.8 source folders, saved in the config too
        keys = {k for k, _l, _k in core.PATH_CONFIG_KEYS}
        given = body.get("paths") or {}
        if not isinstance(given, dict):
            raise ValueError("paths must be an object.")
        _need_idle(state)
        with state.lock:
            for k, v in given.items():
                if k in keys:
                    state.paths[k] = str(v or "").strip().strip('"')[:400]
                    getattr(state, "provenance", {})[k] = "set by hand" if state.paths[k] else "not set"
        try:
            cfg = Path(state.config_path)
            text = cfg.read_text(encoding="utf-8") if cfg.is_file() else ""
            keep = {k: state.paths.get(k, "") for k in keys}
            core._atomic_write_bytes(cfg, core.merge_ini_section(text, "paths", keep).encode("utf-8"))
        except OSError:
            pass
        import sys as _sys

        ui = _sys.modules.get("migrate_vpx109_ui")
        meta = ui._describe_paths(state.paths, getattr(state, "provenance", {})) if ui is not None else {}
        return {"paths": dict(state.paths), "path_meta": meta}
    if path == "/api/guide/post-checklist":
        return post_checklist(state)
    if path == "/api/guide/post-tick":
        cid = str(body.get("id") or "")[:60]
        data = load_status(state)
        ticks = data.setdefault("settings", {}).setdefault("post_check", {})
        ticks[cid] = bool(body.get("value"))
        save_status(core, state, data)
        return post_checklist(state)
    if path == "/api/guide/ini-clean-scan":
        ini = settings_ini(state)
        return {"ini": str(ini) if ini else "", "exists": bool(ini and ini.is_file()), "findings": _ini_findings(ini)}
    if path == "/api/guide/ini-clean-apply":
        ini = settings_ini(state)
        if ini is None or not ini.is_file():
            raise ValueError("No VPinballX.ini to clean (install VPX 10.9 first).")
        if inst.running_blockers():
            raise ValueError("Close VPX first: it rewrites VPinballX.ini when it exits.")
        ids = body.get("ids")
        res = iniclean.clean_file(core, ini, [str(i) for i in ids] if isinstance(ids, list) else None)
        res["findings"] = _ini_findings(ini)
        return res
    if path == "/api/guide/display-detect":
        data = load_status(state)
        det = disp.detect(core, state)
        saved = data.get("settings", {}).get("display") or {}
        det["saved"] = saved
        det["advice"] = disp.advice(saved, det["vpx"])
        return det
    if path in {"/api/guide/display-place-plan", "/api/guide/display-place"}:
        ini = settings_ini(state)
        if ini is None or not ini.is_file():
            raise ValueError("No VPinballX.ini yet: install VPX 10.9 and start it once.")
        det = disp.detect(core, state)
        _r = (state.paths.get("vpx109_root") or "").strip()
        det["medialoop_installed"] = bool(mloop.plugin_info(Path(_r) if _r and Path(_r).is_dir() else None).get("installed"))
        plan = disp.place_plan(det, load_status(state).get("settings", {}).get("display"), disp._read_ini(ini))
        plan["ini"] = str(ini)
        if path.endswith("-plan") or not plan["ok"]:
            if not path.endswith("-plan"):
                raise ValueError(plan["reason"])
            return plan
        if inst.running_blockers():
            raise ValueError("Close VPX first: it rewrites VPinballX.ini when it exits.")
        if not plan["updates"]:
            return {**plan, "changed": False, "message": "The windows are already placed like this."}
        text = ini.read_bytes().decode("utf-8", errors="surrogateescape")
        new = text
        for sec, kv in plan["updates"].items():
            new = core.merge_ini_section(new, sec, kv)
        bak = ini.with_name(f"{ini.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        import shutil as _sh

        _sh.copy2(ini, bak)
        core._atomic_write_bytes(ini, new.encode("utf-8", errors="surrogateescape"))
        extra = ""
        if plan.get("fulldmd"):
            # a FullDMD cabinet: each table's own dmddevice.ini position becomes its ScoreView window too (step 5)
            data = load_status(state)
            mo = data.setdefault("settings", {}).setdefault("mig_options", {})
            if "migrate_dmd_positions" not in mo:
                mo["migrate_dmd_positions"] = True
                save_status(core, state, data)
                if isinstance(getattr(state, "options", None), dict) and not getattr(state, "last_plans", None):
                    state.options["migrate_dmd_positions"] = True
                extra = " Migrate DMD positions is now on in step 5, so tables with their own DMD position get it too."
        return {**plan, "changed": True, "backup": str(bak),
                "message": f"Placed the windows in {ini.name}. Backup: {bak.name}. Start a table to check each screen.{extra}"}
    if path in {"/api/guide/nix-review", "/api/guide/nix-repair"}:
        tables = Path(state.paths.get("dest_tables") or "")
        if not tables.is_dir():
            raise ValueError("No 10.9 Tables folder yet: migrate the tables first (step 5).")
        if path.endswith("review"):
            return nix_review(core, state, tables)
        if inst.running_blockers():
            raise ValueError("Close VPX first.")
        ids = [str(x) for x in (body.get("ids") or [])]
        if not ids:
            raise ValueError("Tick at least one item to repair.")
        return nixr.repair(tables, ids, settings_ini(state), core.merge_ini_section)
    if path == "/api/guide/display-set":
        screens = int(body.get("screens") or 0)
        if screens not in disp.SETUPS:
            raise ValueError("Choose how many screens the vPin has (1 to 4).")
        data = load_status(state)
        data.setdefault("settings", {})["display"] = {"screens": screens, "real_dmd": bool(body.get("real_dmd")), "at": _now()}
        save_status(core, state, data)
        det = disp.detect(core, state)
        return {"saved": data["settings"]["display"], "advice": disp.advice(data["settings"]["display"], det["vpx"]), "state": state_payload(core, state)}
    if path == "/api/guide/self-install":
        # the update unpacked by self-download with install: start the helper, then this wizard stops (the UI
        # server sees "_shutdown"); the helper swaps the files and starts the wizard again on the same port
        prep = getattr(state, "_self_update", None)
        if not prep:
            raise ValueError("Download the update first.")
        app_dir = Path(getattr(core, "__file__", __file__)).resolve().parent
        why = selfup.install_blocker(app_dir)
        if why:
            raise ValueError(why)
        import vpx109_autostop as _ast

        if job.snapshot().get("status") == "running" or _ast.state_busy(state):
            raise ValueError("Wait for the job that is running to finish first.")
        port = int(getattr(state, "web_port", 0) or 0)
        if not port:
            raise ValueError("The wizard's port is not known: unzip the download over this folder by hand.")
        args = selfup.restart_args(list(getattr(state, "web_argv", None) or []), port)
        import vpx109_winlog as _wl

        try:  # the cmd.exe running run_wizard.bat; none when the wizard runs without a window (pythonw)
            console = 0 if _wl.windowless() else os.getppid()
        except (AttributeError, OSError):
            console = 0
        selfup.launch_helper(selfup.helper_script(app_dir, prep, os.getpid(), args, console_pid=console))
        state._self_update = None
        return {"ok": True, "_shutdown": True, "version": prep.get("version"), "port": port,
                "message": f"Installing {prep.get('version')}: the wizard closes, updates itself and starts again. This page reloads by itself."}
    if path in {"/api/guide/self-check", "/api/guide/self-download"}:
        app_dir = Path(getattr(core, "__file__", __file__)).resolve().parent
        info = selfup.check(str(core.__version__), selfup.is_portable(app_dir))
        info["app_dir"] = str(app_dir)
        info["install_blocker"] = selfup.install_blocker(app_dir)
        if path.endswith("self-check"):
            return info
        if info.get("status") != "newer":
            raise ValueError(str(info.get("text") or "No newer version to download."))
        dest = inst.default_download_dir()
        want_install = bool(body.get("install")) and not info["install_blocker"]

        def up_work(progress: Callable[[int, int, str], None], cancelled: Callable[[], bool]) -> Any:
            got = selfup.download(info, dest, progress, cancelled)
            out = {"path": str(got), "version": info.get("latest"), "app_dir": str(app_dir), "ready": False}
            if want_install:
                progress(0, 0, "Unpacking the update and backing up the files it replaces")
                state._self_update = selfup.prepare(got, app_dir, str(core.__version__), str(info.get("latest") or ""))
                out["ready"] = True
                out["backup"] = state._self_update["backup_dir"]
            return out

        job.start("wizard-update", up_work)
        return {"started": True, "asset": info.get("asset"), "install": want_install}
    if path == "/api/guide/refresh-review":
        return refresh.review(getattr(state, "last_plans", None) or [], _migration_mode(state), core.MUTABLE_KINDS)
    if path == "/api/guide/refresh-apply":
        require_cabinet(state, path)
        if inst.running_blockers():
            raise ValueError("Close VPX and Popper first.")
        mode = _migration_mode(state)
        if mode == "hardlink":
            why = state._hardlink_issue()
            if why:
                raise ValueError(why)
        want = [str(x) for x in (body.get("tables") or [])]
        if not want:
            raise ValueError("Tick at least one table.")
        return refresh.apply(getattr(state, "last_plans", None) or [], want, mode, core.MUTABLE_KINDS)
    if path == "/api/guide/b2sart-review":
        return b2s_art_review(core, state)
    if path in {"/api/guide/b2sart-apply", "/api/guide/b2sart-undo"}:
        require_cabinet(state, path)
        if inst.running_blockers():
            raise ValueError("Close VPX first.")
        want = {str(x) for x in (body.get("tables") or [])}
        rv = b2s_art_review(core, state)
        rows = [r for r in (rv["offer"] if path.endswith("apply") else rv["applied"]) if r["table"] in want]
        if not rows:
            raise ValueError("Tick at least one table." if path.endswith("apply") else "Nothing to put back.")
        fn_ = b2art.apply if path.endswith("apply") else b2art.undo
        return fn_(rows, core.merge_ini_section, core.INI_DELETE_KEY)
    if path == "/api/guide/dmd-report":
        return dmd_report(core, state)
    if path == "/api/guide/pupdmd-review":
        return pupdmd_review(core, state)
    if path in {"/api/guide/pupdmd-apply", "/api/guide/pupdmd-undo", "/api/guide/pupdmd-global", "/api/guide/pupdmd-reset", "/api/guide/pupdmd-restore"}:
        require_cabinet(state, path)
        if inst.running_blockers():
            raise ValueError("Close VPX first.")
        rv = pupdmd_review(core, state)
        if path.endswith("global"):
            g = rv.get("global")
            if not g or not g.get("needs"):
                raise ValueError("Nothing to change.")
            return {"message": pupdmd.apply_global(Path(g["ini"]), g["set_to"], core.merge_ini_section)}
        want = {str(x) for x in (body.get("tables") or [])}
        if path.endswith("restore"):
            rows = [r for r in rv.get("restore") or [] if r["table"] in want]
            if not rows:
                raise ValueError("Tick at least one table.")
            return pupdmd.restore_own(rows)
        rows = [r for r in (rv["fix"] if path.endswith("apply") else rv["custom"] if path.endswith("reset") else rv["applied"]) if r["table"] in want]
        if not rows:
            raise ValueError("Nothing to put back." if path.endswith("undo") else "Tick at least one table.")
        if path.endswith(("apply", "reset")):
            return pupdmd.apply(rows, core.merge_ini_section, core.INI_DELETE_KEY, core.render_pup_displays_json)
        return pupdmd.undo(rows)
    if path.startswith("/api/guide/medialoop-"):
        if path == "/api/guide/medialoop-review":
            return medialoop_review(core, state)
        if path == "/api/guide/medialoop-online":
            return medialoop_online(fresh=True)
        require_cabinet(state, path)
        if inst.running_blockers():
            raise ValueError("Close VPX first.")
        if path == "/api/guide/medialoop-install":
            root = (state.paths.get("vpx109_root") or "").strip()
            if not root or not Path(root).is_dir():
                raise ValueError("VPX 10.9's folder is not known: install VPX 10.9 (step 4) first.")
            res = medialoop_install_newest(Path(root))
            _ONLINE_CACHE.pop("medialoop", None)
            return res
        rv = medialoop_review(core, state)
        if path == "/api/guide/medialoop-global":
            g = rv.get("global")
            if not g or not g.get("needs"):
                raise ValueError("Nothing to change.")
            return {"message": mloop.apply_global(Path(g["ini"]), g["updates"], core.merge_ini_section)}
        want = {str(x) for x in (body.get("tables") or [])}
        if path.endswith("restore"):
            rows = [r for r in rv.get("restore") or [] if r["table"] in want]
            if not rows:
                raise ValueError("Tick at least one table.")
            return mloop.restore_own(rows, core.merge_ini_section)
        rows = [r for r in (rv["fix"] if path.endswith("apply") else rv["custom"] if path.endswith("reset") else rv["applied"]) if r["table"] in want]
        if not rows:
            raise ValueError("Nothing to put back." if path.endswith("undo") else "Tick at least one table.")
        return mloop.apply(rows, core.merge_ini_section, core.INI_DELETE_KEY) if path.endswith(("apply", "reset")) else mloop.undo(rows)
    if path == "/api/guide/input-drift":
        d = input_drift(state.paths)
        d["kept"] = bool(d["found"]) and load_status(state).get("ui", {}).get("input_keep") == d.get("sig")
        return d
    if path == "/api/guide/input-keep":
        data = load_status(state)
        data["ui"]["input_keep"] = input_drift(state.paths).get("sig", "")
        save_status(core, state, data)
        return {"ok": True, "message": "Kept the custom-location settings file as it is."}
    if path == "/api/guide/input-copy":
        require_cabinet(state, path)
        if inst.running_blockers():
            raise ValueError("Close VPX first.")
        layout = lay.layout_from_paths(state.paths)
        app = lay.appdata_ini()
        if layout.kind != "unified" or not layout.pref_path or app is None:
            raise ValueError("Only for the Unified layout.")
        return tini.copy_input(app, Path(layout.pref_path) / lay.INI_NAME, core.merge_ini_section)
    if path in {"/api/guide/table-ini-review", "/api/guide/table-ini-repair"}:
        tables = Path(state.paths.get("dest_tables") or "")
        vpm = Path(state.paths["source_vpinmame"]) if state.paths.get("source_vpinmame") else None
        if path.endswith("review"):
            rev = tini.review(tables, settings_ini(state), vpm) if tables.is_dir() else {"windows": [], "default_cfg": {"source": "", "missing": []}, "ties_global": [], "ties_tables": []}
            src108 = Path(state.paths["source_tables"]) if state.paths.get("source_tables") else None
            rev["dof_twice"] = tini.dof_twice(src108, settings_ini(state))
            return rev
        require_cabinet(state, path)
        if inst.running_blockers():
            raise ValueError("Close VPX first.")
        what = [str(x) for x in (body.get("what") or []) if str(x) in {"windows", "default_cfg"}]
        if not what or not tables.is_dir():
            raise ValueError("Nothing to repair.")
        return tini.repair(tables, what, vpm)
    if path == "/api/guide/dmd-brightness-reset":
        require_cabinet(state, path)
        if inst.running_blockers():
            raise ValueError("Close VPX first.")
        ini = settings_ini(state)
        found = beta_brightness(ini)
        if ini is None or not found:
            return {"message": "No DMD or segment brightness values to clear."}
        text = ini.read_bytes().decode("utf-8", errors="surrogateescape")
        bak = ini.with_name(f"{ini.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(ini, bak)
        for sec in ("DMD", "Alpha"):
            keys = {x.split("] ", 1)[1].split(" = ", 1)[0]: "" for x in found if x.startswith(f"[{sec}]")}
            if keys:
                text = core.merge_ini_section(text, sec, keys)
        tmp = ini.with_name(ini.name + ".tmp")
        tmp.write_bytes(text.encode("utf-8", errors="surrogateescape"))
        tmp.replace(ini)
        return {"message": f"Cleared {len(found)} brightness value(s) in {ini.name}: VPX 10.9 uses its new defaults. Backup: {bak.name}."}
    if path == "/api/guide/release-info":
        if body.get("fresh"):  # Refresh version info: read the exe and Popper's exe again
            lay._EXE_VER.clear()
            _KEYS_CACHE.clear()
        info = inst.fetch_release(str(body.get("version") or ""))
        if "error" not in info:
            have, built = _installed_version(state), installed_build(state)
            vt = vpx_version_text(state.paths)
            info["installed"] = vt or (have if have and have != "installed" else built)
            info["same"] = same_release(info.get("version", ""), have, built)
            rb = re.match(r"^\d+\.\d+\.\d+-(\d+)", str(info.get("version", "")))
            info["release_build"] = int(rb.group(1)) if rb else None
            info["installed_build"] = vpx_build_number(state.paths)
            ib = info["installed_build"]
            if info["release_build"] and ib:
                info["same"] = info["release_build"] == ib  # the exe's own build beats a stale marker
            info["newer"] = (info["release_build"] > ib) if (info["release_build"] and ib) else (None if info["same"] is None else not info["same"])
        return info
    if path == "/api/guide/download":
        info = inst.fetch_release(str(body.get("version") or ""))
        if info.get("error"):
            raise ValueError(str(info["error"]))
        folder = str(body.get("folder") or "").strip().strip('"')
        dest = Path(folder) if folder else inst.default_download_dir()

        def dl_work(progress: Callable[[int, int, str], None], cancelled: Callable[[], bool]) -> Any:
            got = inst.download_release(info, dest, progress, cancelled)
            data2 = load_status(state)
            data2["steps"]["install_zip"] = {"path": str(got), "at": _now()}
            save_status(core, state, data2)
            return {"path": str(got)}

        job.start("download", dl_work)
        return {"started": True, "asset": info.get("asset"), "size": info.get("size")}

    if path in {"/api/guide/install-plan", "/api/guide/install-execute"}:
        zip_path = str(body.get("zip_path") or "").strip().strip('"')
        data0 = load_status(state)
        choose.restore(state, data0)
        decided = data0.get("layout") if isinstance(data0.get("layout"), dict) else {}
        root = str(decided.get("root") or "").strip() or lay.layout_from_paths(state.paths).root
        if not root:
            root = str(body.get("root") or "").strip()
            if not root:
                raise ValueError("Choose the layout first (step 3).")
            with state.lock:  # no layout chosen: the old behaviour, a unified install in this folder
                state.paths["vpx109_root"] = root
                state.paths["vpx109_pref_path"] = ""
        installed = _installed_version(state)
        if not zip_path and installed and path.endswith("install-plan"):
            # Already installed and no zip given: nothing to plan, which is not an error
            return {"ok": False, "installed_only": True, "installed_version": installed, "rows": [], "errors": [], "warnings": [], "notes": []}
        inputs = inst.inputs_from_paths(core, root, zip_path, state.paths)
        plan = inst.plan_install(core, inputs)
        if body.get("verify") and plan.sha256 and plan.version:
            status, text = inst.checksum_status(plan.sha256, inst.fetch_release(plan.version))
            plan.checksum = {"status": status, "text": text}  # type: ignore[attr-defined]
            if status == "mismatch":
                plan.errors.append(text)
        payload = inst.plan_to_dict(plan)
        payload["checksum"] = getattr(plan, "checksum", None)
        if path.endswith("install-plan"):
            return payload
        _need_idle(state)
        if not plan.ok:
            raise ValueError("; ".join(plan.errors))
        if not body.get("confirm"):
            raise ValueError("Confirm the install first.")
        cfg = Path(state.config_path)

        def work(progress: Callable[[int, int, str], None], cancelled: Callable[[], bool]) -> Any:
            log = inst.execute_install(core, plan, config_path=cfg, progress=progress, skip_plugins={"medialoop"})
            with state.lock:
                lay_new = inst.layout_of(inputs, root)
            # MediaLoop with the install too (the wizard also keeps it current by itself: medialoop_auto)
            progress(0, 0, "Installing the MediaLoop plugin")
            try:
                ml = medialoop_install_newest(Path(lay_new.root))
                log = list(log) + [ml["message"]] if isinstance(log, list) else log
            except Exception as exc:  # noqa: BLE001 - VPX is installed; keep the old MediaLoop and say so
                back = _restore_old_medialoop(Path(lay_new.root))
                note = (f"The newest MediaLoop could not be installed ({exc})."
                        + (f" The previous MediaLoop {back} was put back for now." if back else "")
                        + " Use Update MediaLoop in the status bar.")
                log = list(log) + [note] if isinstance(log, list) else log
                state._ml_warning = note
            with state.lock:
                state.paths["vpx109_root"] = lay_new.root
                state.paths["vpx109_pref_path"] = lay_new.pref_value
                if not state.paths.get("dest_tables") or state.paths["dest_tables"] == core.DEFAULT_DEST_TABLES:
                    state.paths["dest_tables"] = lay_new.tables
            data = load_status(state)
            data["steps"]["install_zip"] = {"path": zip_path, "at": _now()}
            save_status(core, state, data)
            return {"log": log}

        job.start("install", work)
        return {"started": True}

    if path == "/api/guide/popper-add-plan":
        db = state.paths.get("source_popper_db", "")
        if not db or not Path(db).is_file():
            return {"ok": False, "reason": "PUPDatabase.db was not found (step 1).", "tables": [], "counts": {}}
        return padd.scan(Path(db), lay.layout_from_paths(state.paths), _scan_roms(state))
    if path == "/api/guide/popper-add":
        require_cabinet(state, path)
        db = state.paths.get("source_popper_db", "")
        if not db or not Path(db).is_file():
            raise ValueError("PUPDatabase.db was not found.")
        if not body.get("confirm"):
            raise ValueError("Confirm first: this adds games to Popper's database (after a backup).")
        stems = [str(x) for x in (body.get("tables") or [])]
        res = padd.add(Path(db), lay.layout_from_paths(state.paths), stems, _scan_roms(state))
        sd = load_status(state)
        sd["steps"]["popper_added"] = {"done": bool(res["added"]), "at": _now()}
        save_status(core, state, sd)
        return res
    if path == "/api/guide/popper-move-plan":
        db = state.paths.get("source_popper_db", "")
        if not db or not Path(db).is_file():
            return {"ok": False, "reason": "PUPDatabase.db was not found (step 1).", "games": []}
        sd = load_status(state)
        saved = sd.get("settings", {}).get("popper_move") or {}
        layout = lay.layout_from_paths(state.paths)
        res = pmove.move_plan(Path(db), layout, saved.get("originals") or {})
        sdir = layout.settings_dir
        res["keys"] = popper_keys(db, sdir / lay.INI_NAME if sdir is not None else None, vpx_build_number(state.paths))
        return res
    if path == "/api/guide/popper-move":
        db = state.paths.get("source_popper_db", "")
        if not db or not Path(db).is_file():
            raise ValueError("PUPDatabase.db was not found.")
        if not body.get("confirm"):
            raise ValueError("Confirm first: this changes which emulator starts the tables (after a backup).")
        ids = lambda k: [int(x) for x in (body.get(k) or []) if str(x).lstrip("-").isdigit()]  # noqa: E731
        sd = load_status(state)
        saved = sd.setdefault("settings", {}).get("popper_move") or {}
        res = pmove.apply_move(Path(db), lay.layout_from_paths(state.paths), ids("to_109"), ids("to_108"),
                               originals=saved.get("originals") or {}, saved_playlists=saved.get("playlists") or {})
        sd = load_status(state)
        sd.setdefault("settings", {})["popper_move"] = {"originals": res["originals"], "playlists": res["playlists_saved"]}
        sd["steps"]["popper_moved"] = {"done": bool(res["originals"]) or bool(res["moved_109"]), "at": _now()}
        save_status(core, state, sd)
        return res

    if path == "/api/guide/popper-check":
        sd = load_status(state)
        res = popper_check(state.paths, sd["steps"], share_check=pop.share_reachable if body.get("shares") else None,
                           local=where_runs(sd) == "cabinet")
        return res or {"found": False, "problems": [], "none": True}

    if path in {"/api/guide/popper-plan", "/api/guide/popper-apply", "/api/guide/popper-manual"}:
        layout = lay.layout_from_paths(state.paths)
        db = state.paths.get("source_popper_db", "")
        media_root = state.paths.get("source_popper_media", "")
        media = inst.emulator_media_dir(media_root)
        if path.endswith("popper-manual"):
            values = inst.popper_values(layout, inst.InstallInputs(layout.root, "", popper_media=media_root))
            cfg = load_status(state).get("settings", {})
            if where_runs(load_status(state)) != "cabinet":
                values = {k: to_cabinet(str(v), cfg.get("remote_local", ""), cfg.get("remote_cabinet", "")) for k, v in values.items()}
            return {"values": values}
        if not db:
            raise ValueError("PUPDatabase.db was not found; use the manual values.")
        plan = pop.plan_popper(Path(db), layout, media)
        payload = pop.plan_to_dict(plan)
        payload["text"] = pop.format_before_after(plan)
        payload["digest"] = hashlib.sha256(json.dumps(payload["changes"], sort_keys=True).encode()).hexdigest()[:16]
        if path.endswith("popper-plan"):
            return payload
        if not plan.can_auto:
            raise ValueError("Not automatic: " + plan.reason)
        if not body.get("confirm") or body.get("digest") != payload["digest"]:
            raise ValueError("Review the before/after and confirm again (the database changed since it was shown).")
        backup, msg = pop.apply_popper(plan)
        return {"ok": True, "backup": str(backup), "message": msg}
    if path == "/api/guide/popper-hide-old":
        db = state.paths.get("source_popper_db", "")
        if not db:
            raise ValueError("PUPDatabase.db was not found.")
        if not body.get("confirm"):
            raise ValueError("Confirm first: this hides the 10.8 emulator in Popper (after a backup).")
        layout = lay.layout_from_paths(state.paths)
        backup, names = pop.hide_old_emulators(Path(db), layout)
        return {"ok": True, "backup": str(backup), "hidden": names}
    if path == "/api/guide/setting":
        key = str(body.get("key") or "")
        if key not in {"audit_after", "where", "remote_local", "remote_cabinet", "popper_mode", "auto_scan"}:
            raise ValueError("Unknown setting.")
        data = load_status(state)
        if key == "where":
            value: Any = str(body.get("value") or "")
            if value not in WHERE_CHOICES:
                raise ValueError("Choose the vPin, a remote PC or a backup copy.")
        elif key == "popper_mode":
            value = str(body.get("value") or "")
            if value not in {"manual", "auto"}:
                raise ValueError("Choose manual or automatic.")
        elif key in {"remote_local", "remote_cabinet"}:
            value = str(body.get("value") or "").strip().strip('"')[:260]
        else:
            value = bool(body.get("value"))
        data.setdefault("settings", {})[key] = value
        save_status(core, state, data)
        return {"ok": True, "settings": data["settings"]}
    if path == "/api/guide/mig-options":
        opts = getattr(state, "options", None)
        given = body.get("options") or {}
        if not isinstance(opts, dict) or not isinstance(given, dict):
            raise ValueError("No options to save.")
        keep = {k: v for k, v in given.items() if k in opts and isinstance(v, (bool, str, int)) and (k != "mode" or v in {"copy", "hardlink", "move"})}
        data = load_status(state)
        merged = dict(data.setdefault("settings", {}).get("mig_options") or {})
        merged.update(keep)
        data["settings"]["mig_options"] = merged
        save_status(core, state, data)
        if not getattr(state, "last_plans", None):  # before a scan the choices apply now; after one, Scan again uses them
            for k, v in keep.items():
                if k != "mode":
                    opts[k] = v
        return {"ok": True, "saved": merged}
    if path == "/api/guide/popper-restore":
        db = state.paths.get("source_popper_db", "")
        bak = str(body.get("file") or "").strip().strip('"')
        if not db or not bak:
            raise ValueError("Give the backup file to restore.")
        keep = pop.restore_database(Path(db), Path(bak))
        return {"ok": True, "kept": str(keep)}

    if path == "/api/guide/removal-check":
        layout = lay.layout_from_paths(state.paths)
        inputs = fin.inputs_from_paths(core, layout.root, layout.pref_value, dict(state.paths))

        def work(progress: Callable[[int, int, str], None], cancelled: Callable[[], bool]) -> Any:
            res = fin.check(inputs, cancel=cancelled, progress=lambda n, where: progress(n, 0, f"Checked {n} files ({where})"))
            result = fin.to_dict(res)
            result["text"] = fin.format_cli(res)
            state._guide_removal = result
            if not res.cancelled:
                data = load_status(state)
                data["steps"]["remove_check"] = {"verdict": res.verdict, "at": _now()}
                save_status(core, state, data)
                if layout.root and Path(layout.root).is_dir():
                    report = (lay.work_dir(layout, "") / "removal_check.html") if layout.kind == "default" else Path(layout.root) / "removal_check.html"
                    report.parent.mkdir(parents=True, exist_ok=True)
                    core._atomic_write_bytes(report, fin.format_html(res).encode("utf-8"))
            return {"verdict": res.verdict}

        job.start("removal-check", work)
        return {"started": True}

    audit = _audit_module()
    if audit is not None and path.startswith("/api/guide/audit"):
        return audit.handle_post(core, state, job, path, body, load_status, save_status)
    raise ValueError("Unknown request.")


def audit_after_migration(state: Any, stems: list[str]) -> str:
    """Called when a migration finishes: audit the new tables if the user switched that on.

    Best effort; returns a short note (empty when nothing was started).  The audit needs VPX 10.9
    installed and VPX / Popper closed, otherwise it is skipped.
    """

    try:
        if not load_status(state).get("settings", {}).get("audit_after") or not stems:
            return ""
        handle_post(state, "/api/guide/audit-run", {"stems": list(stems)})
        return f"Auditing {len(stems)} table(s) in the background (Migration guide, step 5)."
    except (ValueError, OSError) as exc:
        return f"Audit after migration skipped: {exc}"


def _audit_record(rec: Any) -> Any:
    """An audit record with its findings sorted by kind (older records are sorted again from their log)."""

    mod = _audit_module()
    return mod.reclassify(rec) if mod is not None and isinstance(rec, dict) else rec


def _audit_module() -> Any:
    try:
        import vpx109_audit

        return vpx109_audit
    except ImportError:
        return None


# --------------------------------------------------------------------------- terminal view


class _ArgsState:
    """Just enough of the web UI state for ``compute_steps`` when run from the terminal."""

    def __init__(self, core: Any, args: Any) -> None:
        paths = {k: str(getattr(args, k, "") or "") for k, _l, _k in core.PATH_CONFIG_KEYS}
        if not any(paths.values()):
            found = core.discover_cabinet(scan_root=None, explicit_popper_db=None)
            paths = {k: str(v.path) for k, v in found.items() if v.path is not None}
        layout = lay.layout_from_args(args)
        paths["vpx109_root"] = layout.root
        paths["vpx109_pref_path"] = layout.pref_value
        dest = str(getattr(args, "dest_tables", "") or "")
        paths["dest_tables"] = layout.tables if layout.root and dest == core.DEFAULT_DEST_TABLES else dest
        self.paths = paths
        self.options = {"recursive": bool(getattr(args, "recursive", False))}
        self.config_path = str(getattr(args, "config", None) or core.DEFAULT_CONFIG_NAME)
        self.lock = threading.RLock()
        self.job: dict[str, Any] = {"status": "idle"}


def run_guide_cli(core: Any, args: Any) -> int:
    """``--guide``: the same steps and saved status as the web page, as text."""

    st = _ArgsState(core, args)
    data = load_status(st)
    mark = {"done": "[x]", "todo": "[ ]", "attention": "[!]"}
    print("VPX Migration Wizard: progress")
    for i, step in enumerate(compute_steps(core, st, data), start=1):
        print(f"  {mark[step['state']]} {i}. {step['label']}: {step['summary']}")
    rows = table_rows(st, data)
    if rows:
        fails = sum(1 for r in rows if r["result"] == "fail")
        print(f"  Tables in 10.9: {len(rows)}, passed {sum(1 for r in rows if r['result'] == 'pass')}, failed {fails}")
    print(f"  Status file: {status_path(st)}")
    print("  The table checklist, audit and the install steps are on the web page: run with --web and open /guide.")
    return 0


# --------------------------------------------------------------------------- self test


class _FakeState:
    def __init__(self, base: Path) -> None:
        self.paths: dict[str, str] = {
            "vpx109_root": str(base / "vPinball"),
            "vpx109_pref_path": str(base / "vPinball" / "Settings" / "10.9"),
            "dest_tables": str(base / "vPinball" / "Tables"),
            "source_tables": str(base / "VP108" / "Tables"),
            "source_vpx": str(base / "VP108"),
            "source_popper_db": "",
        }
        self.options: dict[str, Any] = {"recursive": False}
        self.config_path = str(base / "migrate_vpx109.ini")
        self.lock = threading.RLock()
        self.job: dict[str, Any] = {"status": "idle"}


def self_test(core: Any) -> None:
    # the install folder set to a folder without VPX, while VPX 10.9 runs from <root>\VPinballX: corrected
    import tempfile as _tf

    with _tf.TemporaryDirectory() as _td:
        _r = Path(_td) / "vPinball"
        (_r / "VPinballX").mkdir(parents=True)
        (_r / "VPinballX" / lay.EXE_NAME).write_bytes(b"x")

        class _FS:
            pass
        fs = _FS()
        fs.lock = threading.Lock()
        fs.config_path = str(Path(_td) / "migrate_vpx109.ini")
        fs.paths = {"vpx109_root": str(_r), "vpx109_pref_path": "", "dest_tables": str(_r / "VPinballX" / "Tables")}
        d0 = {"layout": {"root": str(_r), "kind": "unified"}}
        note = fix_install_root(core, fs, d0)
        assert fs.paths["vpx109_root"] == str(_r / "VPinballX") and "VPinballX_BGFX64.exe" in note and d0["layout"]["root"] == str(_r / "VPinballX"), (fs.paths, note)
        assert fix_install_root(core, fs, d0) == ""  # right now: nothing to do
        # MediaLoop by itself: nothing without a newer build, without VPX, or twice in a session
        assert medialoop_auto(fs, {"newer": False, "newest": "1"}, str(_r / "VPinballX")) == ""
        assert medialoop_auto(fs, {"newer": True, "newest": "1"}, str(_r)) == ""  # no VPinballX_BGFX64.exe there
        fs._ml_auto_done = True
        assert medialoop_auto(fs, {"newer": True, "newest": "1"}, str(_r / "VPinballX")) == ""
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        (base / "vPinball" / "Tables" / "Alpha").mkdir(parents=True)
        (base / "vPinball" / "Tables" / "Beta").mkdir(parents=True)
        (base / "VP108" / "Tables").mkdir(parents=True)
        for stem in ("Alpha", "Beta", "Gamma"):
            (base / "VP108" / "Tables" / f"{stem}.vpx").write_bytes(b"V" * 10)
        (base / "vPinball" / "Tables" / "Alpha" / "Alpha.vpx").write_bytes(b"V" * 10)
        (base / "vPinball" / "Tables" / "Beta" / "Beta.vpx").write_bytes(b"V" * 10)
        # 10.9 wrote its VPX block into Alpha's .info; Beta only has the migrator's own User block
        (base / "vPinball" / "Tables" / "Alpha" / "Alpha.info").write_text(
            json.dumps({"Info": {"Title": "A"}, "User": {"LastRun": "2020", "StartCount": 9}, "VPX": {"LastRun": "2026-12-01", "RunCount": 3}}),
            encoding="utf-8",
        )
        (base / "vPinball" / "Tables" / "Beta" / "Beta.info").write_text(
            json.dumps({"Info": {"Title": "B"}, "User": {"LastRun": "2020", "StartCount": 9}}), encoding="utf-8"
        )
        st = _FakeState(base)
        data = load_status(st)
        assert data["steps"] == {} and status_path(st) == base / STATUS_NAME
        rows = table_rows(st, data)
        assert [r["stem"] for r in rows] == ["Alpha", "Beta"]
        assert rows[0]["played"] and rows[0]["run_count"] == 3 and rows[0]["last_run"] == "2026-12-01"
        assert not rows[1]["played"], "the migrator's own User block must not count as played"

        set_table_result(core, st, {"stem": "Alpha", "result": "pass"})
        r = set_table_result(core, st, {"stem": "Beta", "problems": ["dmd", "from_a_newer_version"], "note": "DMD off screen"})
        assert r["row"]["result"] == "fail", "a problem on a not-tested table means fail"
        again = {x["stem"]: x for x in table_rows(st, load_status(st))}
        assert again["Alpha"]["result"] == "pass" and again["Beta"]["problems"] == ["dmd", "from_a_newer_version"]
        assert again["Beta"]["note"] == "DMD off screen"
        for bad in ({"stem": "../x"}, {"stem": "Alpha", "result": "maybe"}, {"stem": "Alpha", "problems": "dmd"}):
            try:
                set_table_result(core, st, bad)
                raise AssertionError(bad)
            except ValueError:
                pass
        text = export_csv(st).decode("utf-8-sig")
        assert "Table,Result" in text and "DMD / ScoreView" in text and "DMD off screen" in text

        # step 1 is Done only when its whole To do list is: folders found, where the wizard runs, Popper (or not used)
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["cabinet"]["state"] == "todo" and not steps["cabinet"]["where_chosen"], steps["cabinet"]
        assert "Still to do: Say where the tool runs" in steps["cabinet"]["summary"], steps["cabinet"]["summary"]
        handle_post(st, "/api/guide/setting", {"key": "where", "value": "cabinet"})
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["cabinet"]["state"] == "todo" and steps["cabinet"]["where_chosen"] and "Popper" in steps["cabinet"]["summary"]
        handle_post(st, "/api/guide/tick", {"key": "popper_skip", "value": True})
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["cabinet"]["state"] == "done" and steps["cabinet"]["summary"] == "10.8 tables folder found: 3 table(s).", steps["cabinet"]
        assert steps["popper"]["state"] == "done" and all(i["done"] for i in steps["popper"]["items"])
        handle_post(st, "/api/guide/tick", {"key": "popper_skip", "value": False})
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        # it was done before, so it is "changed" (red), with what it used to say
        assert steps["cabinet"]["state"] == "changed" and steps["cabinet"]["changed_from"].startswith("10.8 tables folder found"), steps["cabinet"]
        assert steps["cabinet"]["changed_items"] and all(i["text"] for i in steps["cabinet"]["changed_items"]), steps["cabinet"]
        # a record from an older build (no item list) never flags "changed": a new To do item is just to do
        mem = load_status(st)
        mem["done_once"]["cabinet"].pop("items_done", None)
        save_status(core, st, mem)
        assert {x["id"]: x for x in state_payload(core, st)["steps"]}["cabinet"]["state"] != "changed"
        assert steps["migrate"]["state"] != "changed", "Migrate is not tracked: new 10.8 tables are normal"
        if steps["migrate"]["migrated"] and steps["migrate"]["remaining"]:  # some migrated, more to go: Done with MORE
            assert steps["migrate"]["state"] == "done" and steps["migrate"]["more"] == len(steps["migrate"]["remaining"]), steps["migrate"]
            assert "can be migrated, not migrated yet" in steps["migrate"]["summary"], steps["migrate"]
        for x in steps.values():  # no step is Done with an unticked item, unless the user marked it done
            assert x["state"] != "done" or x["manual"] or all(i["done"] for i in x["items"]), x
        handle_post(st, "/api/guide/tick", {"key": "popper_skip", "value": True})
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["cabinet"]["state"] == "done" and steps["migrate"]["state"] == "done" and steps["migrate"]["more"] == 1, steps["migrate"]
        assert "1 table(s) can be migrated, not migrated yet: Gamma" in steps["migrate"]["summary"], steps["migrate"]
        assert steps["migrate"]["remaining"][0]["stem"] == "Gamma" and "Scan" in steps["migrate"]["remaining"][0]["why"]
        import shutil as _sh

        for extra_ in ("VPMU One", "VR Two"):  # tables in 10.9 that never were in 10.8: not counted as migrated
            (base / "vPinball" / "Tables" / extra_).mkdir()
            (base / "vPinball" / "Tables" / extra_ / f"{extra_}.vpx").write_bytes(b"V" * 10)
        more = {x["id"]: x for x in compute_steps(core, st, load_status(st))}["migrate"]
        assert more["migrated"] == 2 and more["migrated"] <= more["total"] == 3, more  # not 4: only 10.8 tables count
        for extra_ in ("VPMU One", "VR Two"):
            _sh.rmtree(base / "vPinball" / "Tables" / extra_)
        lo = {x["id"]: x for x in handle_post(st, "/api/guide/leave-out", {"stem": "Gamma"})["steps"]}["migrate"]
        assert lo["state"] == "done" and "left out" in lo["summary"] and lo["left_out"] == ["Gamma"], lo
        code, body_, kind_ = handle_get(st, "/api/guide/scan-export.json", {})
        assert code == 200 and kind_ == "download" and body_[2].endswith(".json"), (code, kind_)
        exp = json.loads(body_[0])
        assert exp["counts"]["by_reason"].get("left-out") == 1 and exp["counts"]["in_10_8_folder"] == 3, exp["counts"]
        assert {r["stem"]: r["reason"] for r in exp["not_migrated"]}["Gamma"] == "left-out" and "steps" in exp and "scan_summary" in exp
        handle_post(st, "/api/guide/leave-out", {"stem": "Gamma", "value": False})
        assert steps["test"]["state"] == "attention", steps["test"]
        assert steps["install"]["state"] == "todo" and steps["before"]["state"] == "todo"
        (base / "vPinball" / "Tables" / "Gamma").mkdir()
        (base / "vPinball" / "Tables" / "Gamma" / "Gamma.vpx").write_bytes(b"V" * 10)
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["migrate"]["state"] == "done", steps["migrate"]
        (base / "VP108" / "Tables" / "Delta.vpx").write_bytes(b"V")  # a table added to 10.8: still Done, with MORE
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["migrate"]["state"] == "done" and steps["migrate"]["more"] == 1, steps["migrate"]
        handle_post(st, "/api/guide/tick", {"key": "backup", "value": True})
        assert {s["id"]: s for s in compute_steps(core, st, load_status(st))}["before"]["state"] in {"done", "attention"}
        d = load_status(st)
        d["tables"]["Alpha"]["problems"].append("future_id")
        save_status(core, st, d)
        assert "future_id" in load_status(st)["tables"]["Alpha"]["problems"]

        # "differs" marker: replace one name of a linked pair
        old = base / "VP108" / "Tables" / "Alpha.vpx"
        new = base / "vPinball" / "Tables" / "Alpha" / "Alpha.vpx"
        new.unlink()
        os.link(old, new)
        assert differs_from_old(new.parent, base / "VP108" / "Tables") == []
        new.unlink()
        new.write_bytes(b"CHANGED, a different size")
        assert differs_from_old(new.parent, base / "VP108" / "Tables") == ["Alpha.vpx"]

        # job runner: one at a time, result kept
        job = Job()
        release = threading.Event()
        job.start("t", lambda p, c: (p(1, 2, "half"), release.wait(2), {"x": 1})[2])
        try:
            job.start("t2", lambda p, c: None)
            raise AssertionError("second job must be refused")
        except ValueError:
            pass
        release.set()
        for _ in range(100):
            if job.snapshot()["status"] != "running":
                break
            time.sleep(0.02)
        assert job.snapshot()["status"] == "done" and job.snapshot()["result"] == {"x": 1}

        # removal check through the handler
        assert handle_post(st, "/api/guide/removal-check", {}) == {"started": True}
        for _ in range(250):
            if job_of(st).snapshot()["status"] != "running":
                break
            time.sleep(0.02)
        assert job_of(st).snapshot()["status"] == "done", job_of(st).snapshot()
        assert load_status(st)["steps"]["remove_check"]["verdict"]
        assert (base / "vPinball" / "removal_check.html").is_file()
        vals = handle_post(st, "/api/guide/popper-manual", {})["values"]
        assert "-PrefPath" in vals["Launch"]

        # audit through the handler, with a stand-in for VPinballX_BGFX64.exe
        import stat

        import vpx109_audit

        try:
            handle_post(st, "/api/guide/audit-run", {})
            raise AssertionError("audit needs the installed VPX")
        except ValueError as exc:
            assert "Install VPX 10.9" in str(exc)
        exe = base / "vPinball" / lay.EXE_NAME
        exe.write_text(vpx109_audit.FAKE_VPX, encoding="utf-8")
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
        (base / "vPinball" / "Settings" / "10.9").mkdir(parents=True, exist_ok=True)

        def wait_job() -> dict[str, Any]:
            for _ in range(400):
                snap = job_of(st).snapshot()
                if snap["status"] != "running":
                    return snap
                time.sleep(0.02)
            raise AssertionError("job did not finish")

        assert handle_post(st, "/api/guide/audit-run", {"stems": ["Alpha", "Beta"]})["tables"] == 2
        snap = wait_job()
        assert snap["status"] == "done" and snap["result"]["audited"] == 2, snap
        audits = {r["stem"]: r["audit"] for r in table_rows(st, load_status(st))}
        assert audits["Alpha"]["errors"] == 1 and audits["Alpha"]["warnings"] == 2
        assert Path(audits["Beta"]["log"]).is_file()
        code_r, rep_r, kind_r = handle_get(st, "/api/guide/audit-report", {})
        assert code_r == 200 and kind_r == "json" and rep_r["counts"]["audited"] == 2 and "<h2>" in rep_r["html"], rep_r["counts"]
        code_r, pg_r, kind_r = handle_get(st, "/api/guide/audit-report-view", {})
        assert code_r == 200 and kind_r == "page" and b'href="/api/guide/audit-report.html"' in pg_r[0] and b"<h2>" in pg_r[0]
        code_r, dl_r, kind_r = handle_get(st, "/api/guide/audit-report.html", {})
        assert code_r == 200 and kind_r == "download" and dl_r[2].endswith(".html") and b"audit report" in dl_r[0]
        assert "Audit" in export_csv(st).decode("utf-8-sig").splitlines()[0]
        # unchanged tables are skipped the second time, and "force" runs them again
        handle_post(st, "/api/guide/audit-run", {})
        assert wait_job()["result"]["skipped"] >= 2
        handle_post(st, "/api/guide/audit-run", {"stems": ["Alpha"], "force": True})
        assert wait_job()["result"]["audited"] == 1
        code, dl, kind = handle_get(st, "/api/guide/audit-logs.zip", {})
        assert code == 200 and kind == "download" and dl[2].endswith(".zip") and dl[0][:2] == b"PK", (code, kind)
        assert "audit-report.md" in __import__("zipfile").ZipFile(io.BytesIO(dl[0])).namelist()
        # opt-in audit after a migration: off by default, on when switched on
        assert audit_after_migration(st, ["Alpha"]) == ""
        handle_post(st, "/api/guide/setting", {"key": "popper_mode", "value": "auto"})
        assert load_status(st)["settings"]["popper_mode"] == "auto"
        assert state_payload(core, st)["settings"]["popper_mode"] == "auto"
        handle_post(st, "/api/guide/tick", {"key": "popper_manual", "value": True})
        assert {x["id"]: x for x in state_payload(core, st)["steps"]}["popper"]["manual_done"] is True
        handle_post(st, "/api/guide/tick", {"key": "popper_manual", "value": False})
        try:
            handle_post(st, "/api/guide/setting", {"key": "popper_mode", "value": "both"})
            raise AssertionError("a bad Popper mode was saved")
        except ValueError:
            pass
        # step 5's choices survive a restart
        assert same_release("10.9.0-7328-abc1234", "", "10.9.0 Beta Rev. 7328") is True
        assert same_release("10.9.0-7400-abc1234", "", "10.9.0 Beta Rev. 7328") is False
        assert same_release("10.9.0-7328-abc1234", "10.9.0-7328-abc1234", "") is True
        assert same_release("10.9.0-7400-abc1234", "10.9.0-7328-abc1234", "10.9.0 Beta Rev. 7400") is False  # the marker wins
        assert same_release("10.9.0-7328-abc1234", "installed", "") is None and same_release("", "x", "") is None
        st.options.setdefault("mode", "copy")
        handle_post(st, "/api/guide/mig-options", {"options": {"mode": "hardlink", "nope": 1}})
        assert load_status(st)["settings"]["mig_options"] == {"mode": "hardlink"}
        st.options["mode"] = "copy"
        st._mig_restored = False
        had_plans = getattr(st, "last_plans", None)
        st.last_plans = []
        restore_mig_options(st, load_status(st))
        assert st.options["mode"] == "hardlink"
        st.last_plans = had_plans
        st.options["mode"] = "copy"
        handle_post(st, "/api/guide/mig-options", {"options": {"mode": "copy"}})
        handle_post(st, "/api/guide/setting", {"key": "audit_after", "value": True})
        assert "Auditing 1 table" in audit_after_migration(st, ["Alpha"])
        wait_job()
        try:
            handle_post(st, "/api/guide/setting", {"key": "nope", "value": True})
            raise AssertionError("unknown setting")
        except ValueError:
            pass
        # the audit never changes the user's verdict
        assert {r["stem"]: r["result"] for r in table_rows(st, load_status(st))}["Alpha"] == "pass"

        # ---- wizard front page: order, To do lists, Gather / Decide text
        steps = compute_steps(core, st, load_status(st))
        assert [x["id"] for x in steps] == [i for i, _ in STEPS] and steps[0]["id"] == "cabinet" and steps[1]["id"] == "before"
        for x in steps:
            assert x["items"] and all({"text", "done"} <= set(i) for i in x["items"]), x["id"]
            assert x["gather"] and x["decide"] and x["manual"] is False
        by = {x["id"]: x for x in steps}
        assert [i["done"] for i in by["migrate"]["items"]][:2] == [True, True]
        assert by["cabinet"]["items"][0]["done"] is True  # "where" was chosen above

        # ---- mark a step done by hand, with a note; and take it back
        handle_post(st, "/api/guide/tick", {"key": "popper_skip", "value": False})  # so the Popper step is not done by itself
        res = handle_post(st, "/api/guide/manual-done", {"id": "popper", "value": True, "note": "added on the vPin"})
        got = {x["id"]: x for x in res["steps"]}["popper"]
        assert got["state"] == "done" and got["manual"] and "added on the vPin" in got["summary"]
        res = handle_post(st, "/api/guide/manual-done", {"id": "popper", "value": False})
        assert {x["id"]: x for x in res["steps"]}["popper"]["manual"] is False
        try:
            handle_post(st, "/api/guide/manual-done", {"id": "bogus", "value": True})
            raise AssertionError("unknown step")
        except ValueError:
            pass
        handle_post(st, "/api/guide/current", {"id": "migrate"})
        assert state_payload(core, st)["current"] == "migrate"

        # ---- where the tool runs: remote and backup runs cannot write to the cabinet
        assert state_payload(core, st)["where"] == "cabinet"
        require_cabinet(st, "/api/guide/install-execute")  # allowed on the vPin
        for bad in ("elsewhere", ""):
            try:
                handle_post(st, "/api/guide/setting", {"key": "where", "value": bad})
                raise AssertionError("bad where")
            except ValueError:
                pass
        handle_post(st, "/api/guide/setting", {"key": "where", "value": "remote"})
        handle_post(st, "/api/guide/setting", {"key": "remote_local", "value": "Z:\\"})
        handle_post(st, "/api/guide/setting", {"key": "remote_cabinet", "value": "C:\\"})
        for blocked in CABINET_ONLY_ACTIONS:
            try:
                require_cabinet(st, blocked)
                raise AssertionError("not blocked: " + blocked)
            except ValueError as exc:
                assert "on the vPin" in str(exc)
        for blocked in ("/api/guide/popper-apply", "/api/guide/popper-hide-old", "/api/guide/popper-restore", "/api/guide/audit-run"):
            try:
                handle_post(st, blocked, {"confirm": True, "stems": None})
                raise AssertionError("not blocked: " + blocked)
            except ValueError as exc:
                assert "on the vPin" in str(exc), exc
        require_cabinet(st, "/api/guide/removal-check")  # read-only checks stay available
        steps = {x["id"]: x for x in compute_steps(core, st, load_status(st))}
        assert steps["popper"]["cabinet_only"] and steps["popper"]["state"] == "todo" and "vPin" in steps["popper"]["summary"]
        assert not any(x["cabinet_only"] and x["state"] == "done" for x in steps.values())
        assert steps["migrate"]["cabinet_only"] is False and steps["cabinet"]["items"][0]["done"] is True
        # the Popper values are shown the way the cabinet sees the folders
        rem_vals = handle_post(st, "/api/guide/popper-manual", {})["values"]
        assert "-PrefPath" in rem_vals["Launch"]
        assert to_cabinet("Z:\\vPinball\\Tables", "Z:\\", "C:\\") == "C:\\vPinball\\Tables"
        assert to_cabinet("z:/vPinball", "Z:", "C:\\") == "C:\\vPinball"
        assert to_cabinet("Z:\\vPinballX", "Z:\\vPinball", "C:\\vPinball") == "Z:\\vPinballX", "a longer folder name must not match"
        assert to_cabinet("D:\\other", "Z:\\", "C:\\") == "D:\\other" and to_cabinet("Z:\\a", "", "C:\\") == "Z:\\a"
        handle_post(st, "/api/guide/setting", {"key": "where", "value": "cabinet"})
        require_cabinet(st, "/api/guide/popper-apply")

        # ---- the layout step
        old_app = os.environ.get("APPDATA")
        os.environ["APPDATA"] = str(base / "AppData")
        try:
            steps = {x["id"]: x for x in compute_steps(core, st, load_status(st))}
            assert [x["id"] for x in compute_steps(core, st, load_status(st))][:3] == ["cabinet", "before", "layout"]
            assert steps["layout"]["state"] == "done" and "saved settings" in steps["layout"]["summary"], steps["layout"]

            st2 = _FakeState(base)
            (base / "w2").mkdir()
            st2.config_path = str(base / "w2" / "migrate_vpx109.ini")  # a fresh wizard: its own progress file
            st2.paths["vpx109_root"] = ""
            st2.paths["vpx109_pref_path"] = ""
            st2.paths["dest_tables"] = ""
            s2 = {x["id"]: x for x in compute_steps(core, st2, load_status(st2))}
            assert s2["layout"]["state"] == "todo" and s2["layout"]["recommended"] in {"unified", "default"}
            assert s2["install"]["summary"] == "Choose the layout first (step 3)."
            det = handle_post(st2, "/api/guide/layout-detect", {})
            assert det["unified"]["root"] and det["default"]["tables"] and det["facts"]
            prog = base / "Prog"
            chk = handle_post(st2, "/api/guide/layout-check", {"kind": "default", "root": str(prog), "tables": str(base / "NewTables")})
            assert chk["ok"] and "-PrefPath" not in chk["launch"]
            bad = handle_post(st2, "/api/guide/layout-check", {"kind": "default", "root": str(prog), "tables": str(prog / "T")})
            assert not bad["ok"]
            try:
                handle_post(st2, "/api/guide/layout-set", {"kind": "default", "root": str(prog), "tables": str(prog / "T")})
                raise AssertionError("a bad layout must not be saved")
            except ValueError:
                pass
            assert not prog.exists(), "choosing a layout creates nothing"
            res = handle_post(st2, "/api/guide/layout-set", {"kind": "default", "root": str(prog), "tables": str(base / "NewTables")})
            assert res["check"]["ok"] and res["state"]["layout_kind"] == "default" and res["state"]["layout"]["kind"] == "default"
            assert st2.paths["vpx109_pref_path"] == "APPDATA" and st2.paths["dest_tables"] == str(base / "NewTables")
            assert status_paths(st2) == [base / "w2" / STATUS_NAME, base / "AppData" / "VPinballX" / "VPX Migration Wizard" / STATUS_NAME]
            assert all(x.is_file() for x in status_paths(st2))
            s2 = {x["id"]: x for x in compute_steps(core, st2, load_status(st2))}
            assert s2["layout"]["state"] == "done" and s2["layout"]["summary"].startswith("Default: program")
            assert "APPDATA" in Path(st2.config_path).read_text(encoding="utf-8")
            assert s2["settings"]["state"] == "todo" and "start VPX 10.9 once" in s2["settings"]["summary"]
            (prog).mkdir(parents=True, exist_ok=True)
            (prog / lay.EXE_NAME).write_bytes(b"x")
            only = handle_post(st2, "/api/guide/install-plan", {"zip_path": ""})
            assert only["installed_only"] and only["installed_version"] == "installed" and not only["errors"], only
            assert state_payload(core, st2)["installed_version"] == "installed"
            (prog / lay.EXE_NAME).unlink()
            pl = handle_post(st2, "/api/guide/install-plan", {"zip_path": "nope.zip"})
            assert pl["layout"] == "default" and not pl["ok"]
            vals_def = handle_post(st2, "/api/guide/popper-manual", {})["values"]
            assert "-PrefPath" not in vals_def["Launch"] and vals_def["Games folder"] == str(base / "NewTables")
            # a new session that only has the saved config
            st3 = _FakeState(base)
            st3.config_path = st2.config_path
            loaded = core.load_config_ini(Path(st2.config_path))
            st3.paths["vpx109_root"] = loaded.vpx109["root"]
            st3.paths["vpx109_pref_path"] = loaded.vpx109["pref_path"]
            st3.paths["dest_tables"] = loaded.paths.get("dest_tables", "")
            s3 = {x["id"]: x for x in compute_steps(core, st3, load_status(st3))}
            assert s3["layout"]["summary"].startswith("Default"), s3["layout"]
            # progress file: two copies (wizard folder + AppData), the newest wins; an old copy in the
            # install folder is still read once to carry progress over
            os.environ["APPDATA"] = str(base / "AppData4")  # its own AppData: the copy there is shared by every wizard on a PC
            st4 = _FakeState(base / "w4")
            (base / "w4").mkdir()
            st4.config_path = str(base / "w4" / "migrate_vpx109.ini")
            st4.paths["vpx109_root"] = str(base / "old-install")
            (base / "old-install").mkdir()
            (base / "old-install" / STATUS_NAME).write_text(json.dumps({"steps": {"backup": {"done": True}}, "ui": {}, "tables": {}}), encoding="utf-8")
            d4, info4 = load_status_info(st4)
            assert d4["steps"]["backup"]["done"] and info4["used"].endswith(str(Path("old-install") / STATUS_NAME)), info4
            save_status(core, st4, d4)
            local4, app4 = status_paths(st4)
            assert local4 == base / "w4" / STATUS_NAME and local4.is_file() and app4.is_file()
            assert json.loads(local4.read_text())["rev"] == 1 == json.loads(app4.read_text())["rev"]
            # one copy newer (for example the wizard was run from another folder): that one is used
            newer = json.loads(app4.read_text())
            newer["rev"] = 7
            newer["steps"]["from_appdata"] = {"done": True}
            app4.write_text(json.dumps(newer), encoding="utf-8")
            d4b, info4b = load_status_info(st4)
            assert "from_appdata" in d4b["steps"] and info4b["used"] == str(app4)
            save_status(core, st4, d4b)  # both copies catch up
            assert json.loads(local4.read_text())["rev"] == 8 and "from_appdata" in json.loads(local4.read_text())["steps"]
            # the AppData copy is lost: the local one still has everything
            app4.unlink()
            assert "from_appdata" in load_status(st4)["steps"]
            os.environ["APPDATA"] = str(base / "AppData")

            # settings file clean-up: found, refused remotely, applied with a backup, item ticks
            app_ini = base / "AppData" / "VPinballX" / "10.9" / lay.INI_NAME
            app_ini.parent.mkdir(parents=True, exist_ok=True)
            app_ini.write_bytes(b"[Controller]\r\nDOFDroptargets = 2\r\nDOFDropTargets = 2\r\n[Player]\r\nPBWRotationValue = 0\r\n")
            sc = handle_post(st2, "/api/guide/ini-clean-scan", {})
            assert sc["exists"] and len(sc["findings"]) == 2, sc
            def clean_item() -> dict[str, Any]:
                its = {x["id"]: x for x in state_payload(core, st2)["steps"]}["settings"]["items"]
                return next(i for i in its if i["text"].startswith("Settings file has no repeated"))

            assert not clean_item()["done"]
            cl = handle_post(st2, "/api/guide/ini-clean-apply", {"ids": None})
            assert cl["removed"] == 2 and cl["findings"] == [] and Path(cl["backup"]).is_file()
            assert app_ini.read_bytes() == b"[Controller]\r\nDOFDropTargets = 2\r\n[Player]\r\n"
            assert clean_item()["done"]

            # screens: detect, refuse a bad setup, save a good one, and the Health Check step's item ticks
            dd = handle_post(st2, "/api/guide/display-detect", {})
            assert "monitors" in dd and dd["saved"] == {} and dd["advice"]["fixes"] == {}
            for bad in (0, 5, "x"):
                try:
                    handle_post(st2, "/api/guide/display-set", {"screens": bad if bad != "x" else 0})
                    raise AssertionError("bad screens accepted")
                except ValueError:
                    pass
            ds = handle_post(st2, "/api/guide/display-set", {"screens": 3, "real_dmd": False})
            # Place the windows: monitor names from VPX's own log, the three outputs placed after a backup
            sini = settings_ini(st2)
            assert sini is not None and sini.is_file(), "the placement test needs the test VPinballX.ini"
            if True:
                real_detect = disp.detect
                disp.detect = lambda c, s_: {**real_detect(c, s_), "monitors": [  # type: ignore[assignment]
                    {"left": 0, "top": 0, "width": 2560, "height": 1440, "primary": True, "role": "Playfield", "vpx_id": "LG TV [0, 0]"},
                    {"left": 2560, "top": 0, "width": 1920, "height": 1080, "primary": False, "role": "Backglass", "vpx_id": "Dell [2560, 0]"},
                    {"left": 4480, "top": 0, "width": 1280, "height": 390, "primary": False, "role": "DMD", "vpx_id": "Small [4480, 0]"}]}
                try:
                    pp2 = handle_post(st2, "/api/guide/display-place-plan", {})
                    assert pp2["ok"] and pp2["updates"]["ScoreView"]["ScoreViewDisplay"] == "Small [4480, 0]", pp2
                    pl2 = handle_post(st2, "/api/guide/display-place", {})
                    assert pl2["changed"] and Path(pl2["backup"]).is_file()
                    txt2 = sini.read_text(encoding="utf-8")
                    assert "BackglassDisplay = Dell [2560, 0]" in txt2 and "ScoreViewFullScreen = 1" in txt2 and "PlayfieldDisplay = LG TV [0, 0]" in txt2, txt2
                    assert not handle_post(st2, "/api/guide/display-place", {})["changed"]
                    # a 16:10 FullDMD with the DMD's 10.8 position: ScoreView becomes a window there, and step 5's
                    # Migrate DMD positions is switched on (it was not set yet)
                    disp.detect = lambda c, s_: {**real_detect(c, s_), "dmd_rects": {"dmddevice": [4480 + 64, 700, 1792, 448], "popper": None}, "monitors": [  # type: ignore[assignment]
                        {"left": 0, "top": 0, "width": 2560, "height": 1440, "primary": True, "role": "Playfield", "vpx_id": "LG TV [0, 0]"},
                        {"left": 2560, "top": 0, "width": 1920, "height": 1080, "primary": False, "role": "Backglass", "vpx_id": "Dell [2560, 0]"},
                        {"left": 4480, "top": 0, "width": 1920, "height": 1200, "primary": False, "role": "DMD", "vpx_id": "Big [4480, 0]"}]}
                    fd2 = handle_post(st2, "/api/guide/display-place", {})
                    assert fd2["changed"] and fd2["fulldmd"] and "Migrate DMD positions is now on" in fd2["message"], fd2
                    assert "ScoreViewFullScreen = 0" in sini.read_text(encoding="utf-8") and "ScoreViewWndX = 64" in sini.read_text(encoding="utf-8")
                    assert load_status(st2)["settings"]["mig_options"]["migrate_dmd_positions"] is True
                    Path(st2.paths["dest_tables"]).mkdir(parents=True, exist_ok=True)
                    nr = handle_post(st2, "/api/guide/nix-review", {})
                    assert "items" in nr and nr["scoreview_windowed"] is True, nr
                finally:
                    disp.detect = real_detect  # type: ignore[assignment]
            assert ds["saved"]["screens"] == 3 and ds["advice"]["fixes"]["topper_priorities"]["verdict"] == "not_needed"
            item = next(i for i in {x["id"]: x for x in ds["state"]["steps"]}["settings"]["items"] if i["text"] == "Screens confirmed")
            assert item["done"]
            assert {x["id"]: x for x in ds["state"]["steps"]}["settings"]["label"] == "Health Check"

            # moved install: found next to the old folder, one click uses it, then the stale ini folders
            # and the Popper row are caught and fixed; the steps that were done turn "changed" meanwhile
            mv = base / "mv"
            (mv / "w").mkdir(parents=True)
            st5 = _FakeState(mv)
            st5.config_path = str(mv / "w" / "migrate_vpx109.ini")
            old_root, new_root = mv / "vPinball", mv / "vPinball" / "VPX109"
            (old_root / "Settings" / "10.9").mkdir(parents=True)
            (old_root / lay.EXE_NAME).write_bytes(b"x")
            (old_root / inst.MARKER_NAME).write_text('{"version": "10.9.0-7447-53174468b"}', encoding="utf-8")
            (old_root / "Tables").mkdir()
            ini5 = old_root / "Settings" / "10.9" / lay.INI_NAME
            ini5.write_bytes(f"[Frontend]\r\nTableFolders = {old_root / 'Tables'}\r\n[RecentDir]\r\nLoadDir = {old_root / 'Tables'}\r\n".encode())
            handle_post(st5, "/api/guide/layout-set", {"kind": "unified", "root": str(old_root)})
            p5 = {x["id"]: x for x in state_payload(core, st5)["steps"]}
            assert p5["install"]["state"] == "done", p5["install"]
            assert vpx_build_number(st5.paths) == 7447
            # the recheck lists the saved folders; a missing launcher is its own item with its own fix
            rc5 = handle_post(st5, "/api/guide/paths-recheck", {})
            assert "items" in rc5, rc5
            rcb = {i["id"]: i for i in rc5["items"]}
            assert rcb["install"]["status"] == "ok" and rcb["launcher"]["fix"]["kind"] == "write-launcher", rc5
            pc0 = state_payload(core, st5)["paths_check"]  # every refresh runs the light part
            assert pc0["warn"] >= 1 and any("VPinballX.cmd" in t for t in pc0["titles"]), pc0
            wl = handle_post(st5, "/api/guide/paths-recheck-launcher", {})
            assert (old_root / inst.LAUNCHER_NAME).is_file() and "wrote" in wl["message"], wl
            assert {i["id"]: i for i in handle_post(st5, "/api/guide/paths-recheck", {})["items"]}["launcher"]["status"] == "ok"
            assert state_payload(core, st5)["paths_check"]["warn"] == 0
            (old_root / inst.MARKER_NAME).write_text('{"version": "10.9.0-7328-01908a0fb"}', encoding="utf-8")
            p5b = {x["id"]: x for x in state_payload(core, st5)["steps"]}
            assert p5b["install"]["state"] in ("todo", "changed") and "Build 7328 is installed" in p5b["install"]["items"][-1]["hint"], p5b["install"]
            (old_root / inst.MARKER_NAME).write_text('{"version": "10.9.0-7447-53174468b"}', encoding="utf-8")
            bri = base / "bri.ini"
            bri.write_text("[DMD]\nProfile1DotBrightness = \nProfile2Brightness = 40\n[Alpha]\nProfile1Brightness = 2\n[Player]\nBrightness = 1\n", encoding="utf-8")
            assert beta_brightness(bri) == ["[DMD] Profile2Brightness = 40", "[Alpha] Profile1Brightness = 2"], beta_brightness(bri)
            # the user moves everything into VPX109 by hand
            new_root.mkdir()
            for name in (lay.EXE_NAME, inst.MARKER_NAME, "Settings", "Tables"):
                (old_root / name).rename(new_root / name)
            p5 = {x["id"]: x for x in state_payload(core, st5)["steps"]}
            assert p5["install"]["state"] == "changed" and p5["install"]["moved_to"] == str(new_root), p5["install"]
            assert find_moved_install(str(mv / "nothing")) == ""
            try:
                handle_post(st5, "/api/guide/use-install", {"root": str(mv)})
                raise AssertionError("a folder without VPX accepted")
            except ValueError:
                pass
            p5 = {x["id"]: x for x in handle_post(st5, "/api/guide/use-install", {"root": str(new_root)})["steps"]}
            assert p5["install"]["state"] == "done" and st5.paths["vpx109_root"] == str(new_root)
            ini5 = new_root / "Settings" / "10.9" / lay.INI_NAME
            # the right folder that does not exist yet is not a problem
            assert ini_folder_problems_text(f"[Frontend]\nTableFolders = {mv / 'nope'}\n[RecentDir]\nLoadDir = {mv / 'nope'}\n", mv, str(mv / "nope")) == []
            probs = ini_folder_problems(ini5, str(new_root / "Tables"))
            assert len(probs) == 3 and any("does not list" in x for x in probs), probs
            folder_item = next(i for i in p5["settings"]["items"] if i["text"].startswith("Folders in VPinballX.ini"))
            assert not folder_item["done"] and folder_item["problems"]
            fx = handle_post(st5, "/api/guide/ini-fix-folders", {})
            assert fx["changed"] and fx["problems"] == [] and Path(fx["backup"]).is_file()
            txt = ini5.read_bytes()
            assert f"TableFolders = {new_root / 'Tables'}".encode() in txt and f"LoadDir = {new_root / 'Tables'}".encode() in txt and b"\r\n" in txt
            assert not handle_post(st5, "/api/guide/ini-fix-folders", {})["changed"]
            # VPX's recently opened tables: moved to the migrated table, or dropped
            (new_root / "Tables" / "KISS").mkdir(parents=True, exist_ok=True)
            (new_root / "Tables" / "KISS" / "KISS.vpx").write_bytes(b"V")
            txt5 = ini5.read_bytes().decode()
            txt5 = txt5.replace("[RecentDir]\r\n", "[RecentDir]\r\nTableFileName0 = C:\\VP108\\Tables\\KISS.vpx\r\n"
                                "TableFileName1 = C:\\VP108\\Tables\\Gone.vpx\r\nTableFileName2 = C:\\VP108\\Tables\\KISS.vpx\r\n", 1)
            ini5.write_bytes(txt5.encode())
            pr5 = ini_folder_problems(ini5, str(new_root / "Tables"))
            assert len(pr5) == 1 and "3 recently opened tables" in pr5[0], pr5
            fx5 = handle_post(st5, "/api/guide/ini-fix-folders", {})
            assert fx5["changed"] and fx5["problems"] == [], fx5
            txt5 = ini5.read_bytes().decode()
            assert f"TableFileName0 = {new_root / 'Tables' / 'KISS' / 'KISS.vpx'}\r\n" in txt5 and "TableFileName1" not in txt5 and "VP108" not in txt5, txt5
            assert not handle_post(st5, "/api/guide/ini-fix-folders", {})["changed"]
            assert write_recent_tables("[A]\nx = 1\n", ["C:\\T\\a.vpx"]) == "[A]\nx = 1\n[RecentDir]\nTableFileName0 = C:\\T\\a.vpx\n"
            assert write_recent_tables("[RecentDir]\nTableFileName0 = a\n[B]\n", []) == "[RecentDir]\n[B]\n"
            # Popper row with the old folders
            db5 = mv / "PUPDatabase.db"
            con = sqlite3.connect(db5)
            con.execute("CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT, EmuLaunchDir TEXT, DirGames TEXT)")
            con.execute("INSERT INTO Emulators (EmuName, EmuLaunchDir, DirGames) VALUES (?, ?, ?)", (pop.EMU_NAME, str(old_root), str(old_root / "Tables")))
            con.commit()
            con.close()
            st5.paths["source_popper_db"] = str(db5)
            pp = {x["id"]: x for x in state_payload(core, st5)["steps"]}["popper"]
            assert pp["state"] == "attention" and pp["stale"] and "paths to fix" in pp["summary"], pp
            assert any(x.startswith("Launch EXE Folder") for x in pp["stale"]) and any(x.startswith("Games Folder") for x in pp["stale"]), pp["stale"]
            pc5 = handle_post(st5, "/api/guide/popper-check", {})
            assert pc5["found"] and {p["column"] for p in pc5["problems"]} == {"EmuLaunchDir", "DirGames"} and "shares" not in pc5
            sts5 = {x["id"]: x for x in state_payload(core, st5)["steps"]}
            assert not any("emulator" in i["text"] for i in sts5["settings"]["items"]), "the Health Check is VPinballX.ini only"
            sitem = next((i for i in sts5["popper"]["items"] if "every path checks out" in i["text"]), None)
            assert sitem is not None and not sitem["done"], sitem
            kitem = next(i for i in sts5["popper"]["items"] if "keys" in i["text"])
            assert kitem["done"] and "still recommended" in kitem["hint"], kitem  # build 7447: the PinUpMenu update is only recommended
            mp5 = handle_post(st5, "/api/guide/popper-move-plan", {})
            assert not mp5["ok"] and "10.8" in mp5["reason"] and "keys" in mp5, mp5  # this test database has no 10.8 emulator
            pa5 = handle_post(st5, "/api/guide/popper-add-plan", {})  # the add-to-Popper list answers, and adding asks for a confirmation
            assert "ok" in pa5 and isinstance(pa5.get("tables"), list), pa5
            try:
                handle_post(st5, "/api/guide/popper-add", {"tables": ["x"]})
                raise AssertionError("added without a confirmation")
            except ValueError as exc:
                assert "Confirm" in str(exc), exc
            # with a 10.8 emulator and a migrated table: move it to 10.9 and back through the wizard
            con = sqlite3.connect(db5)
            con.execute("INSERT INTO Emulators (EmuName, EmuLaunchDir, DirGames) VALUES ('Visual Pinball X', ?, ?)", (str(old_root), str(old_root / "Tables")))
            con.execute("CREATE TABLE Games (GameID INTEGER PRIMARY KEY, EMUID INTEGER, GameName TEXT, GameDisplay TEXT, GameFileName TEXT, ALTEXE TEXT)")
            old_emu = con.execute("SELECT EMUID FROM Emulators WHERE EmuName = 'Visual Pinball X'").fetchone()[0]
            con.execute("INSERT INTO Games VALUES (50, ?, 'KISS', 'KISS (Stern 2015)', 'KISS.vpx', NULL)", (old_emu,))
            con.execute("CREATE TABLE PlayLists (PlayListID INTEGER PRIMARY KEY, PlayName TEXT, PlayListSQL TEXT)")
            con.commit()
            con.close()
            kiss = Path(lay.layout_from_paths(st5.paths).tables) / "KISS"
            kiss.mkdir(parents=True, exist_ok=True)
            (kiss / "KISS.vpx").write_bytes(b"V")
            mp6 = handle_post(st5, "/api/guide/popper-move-plan", {})
            assert mp6["ok"] and [g["status"] for g in mp6["games"]] == ["ready"], mp6
            try:
                handle_post(st5, "/api/guide/popper-move", {"to_109": [50]})
                raise AssertionError("moving needs a confirm")
            except ValueError:
                pass
            mv6 = handle_post(st5, "/api/guide/popper-move", {"to_109": [50], "confirm": True})
            assert mv6["moved_109"] == [50] and load_status(st5)["settings"]["popper_move"]["originals"] == {"50": "KISS.vpx"}
            assert next(i for i in {x["id"]: x for x in state_payload(core, st5)["steps"]}["popper"]["items"] if "moved" in i["text"])["done"]
            bk6 = handle_post(st5, "/api/guide/popper-move", {"to_108": [50], "confirm": True})
            assert bk6["moved_108"] == [50] and load_status(st5)["settings"]["popper_move"]["originals"] == {}
            con = sqlite3.connect(db5)
            assert con.execute("SELECT EMUID, GameFileName FROM Games WHERE GameID = 50").fetchone() == (old_emu, "KISS.vpx")
            con.close()
            assert popper_row(str(db5))["DirGames"] == str(old_root / "Tables") and popper_row("") is None

            # a moved install without the marker file is still found, shows "changed" even with no history,
            # and its old progress file is carried over (what the new copy lacks)
            mv2 = base / "mv2"
            (mv2 / "w").mkdir(parents=True)
            os.environ["APPDATA"] = str(mv2 / "AppData")  # its own AppData copy
            (mv2 / "vPinball" / "VPX109" / "Settings" / "10.9").mkdir(parents=True)
            (mv2 / "vPinball" / "VPX109" / lay.EXE_NAME).write_bytes(b"x")
            (mv2 / "vPinball" / "VPX109" / STATUS_NAME).write_text(json.dumps({"steps": {"backup": {"done": True}}, "settings": {"where": "remote", "audit_after": True}, "ui": {}, "tables": {"T1": {"result": "pass"}}}), encoding="utf-8")
            st6 = _FakeState(mv2)
            st6.config_path = str(mv2 / "w" / "migrate_vpx109.ini")
            st6.paths.update({"vpx109_root": str(mv2 / "vPinball"), "vpx109_pref_path": "", "dest_tables": str(mv2 / "vPinball" / "Tables")})
            (mv2 / "w" / STATUS_NAME).write_text(json.dumps({"rev": 3, "steps": {}, "settings": {"where": "cabinet"}, "ui": {}, "tables": {}}), encoding="utf-8")
            d6, info6 = load_status_info(st6)
            assert d6["steps"]["backup"]["done"] and d6["tables"]["T1"]["result"] == "pass", d6
            assert d6["settings"]["where"] == "cabinet" and d6["settings"]["audit_after"] is True, "newest wins where both have it"
            assert info6["imported"] and d6["imported"]
            save_status(core, st6, d6)
            assert load_status_info(st6)[1].get("imported") is None, "carried over once"
            st6.paths["vpx109_root"] = str(mv2 / "vPinball")
            p6 = {x["id"]: x for x in compute_steps(core, st6, load_status(st6))}
            assert p6["install"]["state"] == "changed" and p6["install"]["moved_to"].endswith("VPX109"), p6["install"]

            os.environ["APPDATA"] = str(base / "AppData")

            # after-migration checklist: from the original page's builder, minus what steps 4, 6 and 7 cover
            import sys as _sys
            import types as _types

            assert post_checklist(st)["items"] == [] and post_checklist(st)["scanned"] is False
            fake_ui = _types.ModuleType("migrate_vpx109_ui")
            fake_ui._build_checklist = lambda plans, dest, **kw: [{"id": "install-109", "html": "x"}, {"id": "review-roms", "html": "<b>ROMs</b>"}]
            had_ui = _sys.modules.get("migrate_vpx109_ui")
            _sys.modules["migrate_vpx109_ui"] = fake_ui
            try:
                st.last_plans = ["p"]
                pc = post_checklist(st)
                assert [i["id"] for i in pc["items"]] == ["review-roms"] and not pc["items"][0]["done"], pc
                pc = handle_post(st, "/api/guide/post-tick", {"id": "review-roms", "value": True})
                assert pc["items"][0]["done"]
            finally:
                st.last_plans = []
                if had_ui is not None:
                    _sys.modules["migrate_vpx109_ui"] = had_ui
                else:
                    _sys.modules.pop("migrate_vpx109_ui", None)

            # Auto-Discover runs by itself once per start when the 10.8 folders are not set
            class _DS(_FakeState):
                calls = 0

                def discover(self, scan_root: Any = None) -> dict[str, Any]:
                    _DS.calls += 1
                    self.paths["source_vpx"] = str(base / "VP108")
                    self.paths["source_tables"] = str(base / "VP108" / "Tables")
                    return {}

            st7 = _DS(base / "w7")
            (base / "w7").mkdir()
            st7.config_path = str(base / "w7" / "migrate_vpx109.ini")
            st7.paths["source_vpx"] = ""
            st7.paths["source_tables"] = ""
            sp7 = state_payload(core, st7)
            cab = {x["id"]: x for x in sp7["steps"]}["cabinet"]
            assert _DS.calls == 1 and "found by Auto-Discover" in cab["discover_note"], cab
            assert "source_vpx" in Path(st7.config_path).read_text(encoding="utf-8")
            state_payload(core, st7)
            assert _DS.calls == 1, "once per start"
            st8 = _DS(base / "w7")
            st8.config_path = st7.config_path
            st8.paths["source_vpx"], st8.paths["source_tables"] = str(base / "VP108"), str(base / "VP108" / "Tables")
            state_payload(core, st8)
            assert _DS.calls == 1, "folders already set and present: no discovery"

            # wizard update check through the handler (no network: fake GitHub)
            real_get = selfup._http_json
            selfup._http_json = lambda url, timeout=15: [] if "/releases" in url else [{"name": "v0.0.1"}]
            try:
                sc = handle_post(st2, "/api/guide/self-check", {})
                assert sc["status"] == "current" and sc["current"] == core.__version__ and sc["app_dir"]
                try:
                    handle_post(st2, "/api/guide/self-download", {})
                    raise AssertionError("nothing newer to download")
                except ValueError:
                    pass
                assert "install_blocker" in sc
                try:
                    handle_post(st2, "/api/guide/self-install", {})
                    raise AssertionError("install without a download")
                except ValueError as exc:
                    assert "Download the update first" in str(exc)
            finally:
                selfup._http_json = real_get

            # release info, download and checksum through the handlers (no network: fakes)
            real_http, real_dl = inst._http_json, inst.download_release
            zname = "VPinballX-10.9.0-5-eeeeeee-windows-x64-Release.zip"
            rel = {"tag_name": "v10.9.0-5-eeeeeee", "name": "10.9 Beta", "prerelease": True, "published_at": "2026-12-12T00:00:00Z",
                   "assets": [{"name": zname, "size": 10, "digest": "sha256:" + "ab" * 32,
                               "browser_download_url": "https://github.com/vpinball/vpinball/releases/download/v10.9.0-5-eeeeeee/" + zname}]}
            inst._http_json = lambda url, timeout=15: [rel] if "per_page" in url else rel
            try:
                ri = handle_post(st2, "/api/guide/release-info", {})
                assert ri["asset"] == zname and ri["prerelease"] and ri["sha256"] == "ab" * 32

                def fake_dl(info: dict[str, Any], dest: Path, progress: Any = None, cancelled: Any = None, opener: Any = None) -> Path:
                    dest.mkdir(parents=True, exist_ok=True)
                    (dest / info["asset"]).write_bytes(b"zip")
                    return dest / info["asset"]

                inst.download_release = fake_dl
                assert handle_post(st2, "/api/guide/download", {"folder": str(base / "dl")})["started"]
                for _ in range(400):
                    snap = job_of(st2).snapshot()
                    if snap["status"] != "running":
                        break
                    time.sleep(0.02)
                assert snap["status"] == "done" and Path(snap["result"]["path"]).name == zname, snap
                assert load_status(st2)["steps"]["install_zip"]["path"].endswith(zname)
                inst._http_json = lambda url, timeout=15: (_ for _ in ()).throw(OSError("offline"))
                assert "error" in handle_post(st2, "/api/guide/release-info", {})
                try:
                    handle_post(st2, "/api/guide/download", {})
                    raise AssertionError("offline download")
                except ValueError as exc:
                    assert "Could not reach GitHub" in str(exc)
            finally:
                inst._http_json, inst.download_release = real_http, real_dl

            # scan notes: .vpx the scan skips, and names that would collide
            (base / "VP108" / "Tables" / "Alpha.FlexDMD").mkdir()
            (base / "VP108" / "Tables" / "Alpha.FlexDMD" / "Alpha.vpx").write_bytes(b"V")
            notes = source_scan_notes(st)
            assert any("not part of the scan" in n["issue"] and any("Alpha.FlexDMD" in i for i in n["items"]) for n in notes), notes
            assert any("FlexDMD" in n["fix"] for n in notes if "scan" in n["issue"]), notes
            assert any("more than one place" in n["issue"] and n["risk"] and n["fix"] for n in notes), notes
            st.options["recursive"] = True
            assert not any("subfolders" in n["issue"] for n in source_scan_notes(st))
            st.options["recursive"] = False
            (base / "VP108" / "Tables" / "Alpha.FlexDMD" / "Alpha.vpx").unlink()
            (base / "VP108" / "Tables" / "Alpha.FlexDMD").rmdir()
        finally:
            if old_app is None:
                os.environ.pop("APPDATA", None)
            else:
                os.environ["APPDATA"] = old_app
    print("vpx109_wizard self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
