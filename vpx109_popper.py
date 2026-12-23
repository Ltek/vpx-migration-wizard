#!/usr/bin/env python3
"""VPX Migration Wizard: add or update the "Visual Pinball X 10.9" emulator in Popper's database.

Optional ("Backup + auto-update").  Popper keeps its emulators in the ``Emulators`` table of
``PUPDatabase.db``.  This module

* refuses to run while Popper is running,
* backs up the database first and checks the copy,
* clones the existing 10.8 VPX emulator row as the template (so every column the installed Popper
  version has gets a valid value), changes only the columns that must differ,
* shows the full before/after and writes only when the caller confirms,
* writes one row in one transaction, re-reads it, runs ``PRAGMA integrity_check`` and puts the
  backup back automatically if anything is wrong.

It never touches the 10.8 emulator row, the ``Games`` table, playlists or any other table.
Standard library only (Python 3.9+).
"""

from __future__ import annotations

import re
import shutil
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import vpx109_install as inst
import vpx109_layout as lay

EMU_NAME = "Visual Pinball X 10.9"
MARKER_NOTE = "Added by VPX Migration Wizard"
EXE_RE = re.compile(r'"?([^\s"]*?)VPinballX[A-Za-z0-9_]*\.exe"?', re.IGNORECASE)
POPPER_PROCESSES = {"pinupmenu.exe", "pinuppopper.exe", "pinupplayer.exe"}


# --------------------------------------------------------------------------- data


@dataclass
class PopperPlan:
    db_path: str
    layout: lay.Vpx109Layout
    mode: str = "insert"  # insert | update
    can_auto: bool = True
    reason: str = ""  # why auto is not possible
    columns: list[str] = field(default_factory=list)
    template: dict[str, Any] = field(default_factory=dict)  # the 10.8 row (read-only)
    before: dict[str, Any] | None = None  # our existing row (update mode)
    after: dict[str, Any] = field(default_factory=dict)
    changes: list[tuple[str, str, str]] = field(default_factory=list)  # column, before, after
    manual_script: str = ""
    notes: list[str] = field(default_factory=list)
    pk: str = "EMUID"
    emu_id: int | None = None


# --------------------------------------------------------------------------- db helpers


def _open_ro(db: Path) -> sqlite3.Connection:
    return sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)


def _columns(con: sqlite3.Connection) -> list[tuple[str, str, int]]:
    """``(name, declared type, pk flag)`` for the Emulators table."""

    return [(str(r[1]), str(r[2]).upper(), int(r[5])) for r in con.execute("PRAGMA table_info(Emulators)")]


def _s(value: Any) -> str:
    return "" if value is None else str(value)


def popper_running(lister: Callable[[], set[str]] | None = None) -> list[str]:
    found = (lister or inst.list_processes)()
    return sorted(n for n in found if n in POPPER_PROCESSES or n.startswith("pupcloud"))


def backup_database(db: Path) -> Path:
    """Copy the database (and any -wal / -shm) to ``<db>.bak-<stamp>`` and check the copy."""

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = db.with_name(f"{db.name}.bak-{stamp}")
    n = 2
    while bak.exists():
        bak = db.with_name(f"{db.name}.bak-{stamp}-{n}")
        n += 1
    shutil.copy2(db, bak)
    for suffix in ("-wal", "-shm"):
        side = Path(str(db) + suffix)
        if side.is_file():
            shutil.copy2(side, Path(str(bak) + suffix))
    con = _open_ro(bak)
    try:
        res = con.execute("PRAGMA integrity_check").fetchone()
        if not res or str(res[0]).casefold() != "ok":
            raise OSError(f"the backup {bak.name} did not pass the integrity check; nothing was changed")
        con.execute("SELECT COUNT(*) FROM Emulators").fetchone()
    except sqlite3.Error as exc:
        raise OSError(f"the backup {bak.name} cannot be read ({exc}); nothing was changed") from exc
    finally:
        con.close()
    return bak


def restore_database(db: Path, backup: Path, *, process_lister: Callable[[], set[str]] | None = None) -> Path:
    """Put ``backup`` back as ``db``.  The current file is kept as ``<db>.before-restore-<stamp>``."""

    hits = popper_running(process_lister)
    if hits:
        raise OSError("Close Popper first: " + ", ".join(hits))
    if not backup.is_file():
        raise OSError(f"{backup} does not exist")
    con = _open_ro(backup)
    try:
        res = con.execute("PRAGMA integrity_check").fetchone()
        if not res or str(res[0]).casefold() != "ok":
            raise OSError(f"{backup.name} did not pass the integrity check; not restoring it")
    except sqlite3.Error as exc:
        raise OSError(f"{backup.name} is not a readable database ({exc})") from exc
    finally:
        con.close()
    keep = db.with_name(f"{db.name}.before-restore-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    if db.is_file():
        shutil.copy2(db, keep)
    _copy_over(backup, db)
    return keep


def _copy_over(backup: Path, db: Path) -> None:
    for suffix in ("-wal", "-shm"):
        side = Path(str(db) + suffix)
        side.unlink(missing_ok=True)
    shutil.copy2(backup, db)
    for suffix in ("-wal", "-shm"):
        side_bak = Path(str(backup) + suffix)
        if side_bak.is_file():
            shutil.copy2(side_bak, Path(str(db) + suffix))


# --------------------------------------------------------------------------- script rewriting


# Options VPX 10.8 took that VPX 10.9 refuses ("Invalid Parameter", then it exits): fullscreen and the
# screen now come from VPinballX.ini (FullScreen, Display).
REMOVED_OPTIONS = ("EnableTrueFullScreen", "DisableTrueFullScreen", "Primary")
_REMOVED_RE = re.compile(r"[ \t]+[-/](?:" + "|".join(REMOVED_OPTIONS) + r")\b", re.IGNORECASE)
_SET_EXE_RE = re.compile(r'\bSET[ \t]+("?)(\w+)=("?)([^"\r\n()]*?VPinballX\w*\.exe)"?\1?', re.IGNORECASE)
_BROKEN_SET_RE = re.compile(r'^([ \t]*@?[ \t]*)SET[ \t]+"[^"=\r\n]*VPinballX\w*\.exe"[^=\r\n]*$', re.IGNORECASE)
_FS_SET_RE = re.compile(r"\bSET[ \t]+\"?(\w+)=[ \t]*(?:Enable|Disable)TrueFullScreen\b", re.IGNORECASE)
_PREF_RE = re.compile(r'[ \t]+[-/]PrefPath[ \t]+(?:"[^"]*"|\S+)', re.IGNORECASE)
_INI_RE = re.compile(r'[ \t]+[-/]Ini[ \t]+(?:"[^"]*"|\S+)', re.IGNORECASE)
_PROG_VAR_RE = re.compile(r'(^[ \t]*@?[ \t]*|\bSTART\b(?:[ \t]+/\w+)*[ \t]+(?:"[^"]*"[ \t]+)?)"?(?:\[DIREMU\]\\)?%(\w+)%"?', re.IGNORECASE)


def _script_parts(text: str) -> dict[str, Any]:
    """What a launch/close script does with VPX: the variables holding the program, the run lines."""

    lines = text.splitlines(keepends=True)
    exe_vars = {m.group(2).casefold() for ln in lines for m in _SET_EXE_RE.finditer(ln)}
    fs_vars = {m.group(1).casefold() for ln in lines for m in _FS_SET_RE.finditer(ln)}
    broken = [i for i, ln in enumerate(lines) if _BROKEN_SET_RE.match(ln.rstrip("\r\n"))]
    prog_vars: list[str] = []
    for ln in lines:
        if "-play" in ln.casefold() and (m := _PROG_VAR_RE.search(ln)):
            prog_vars.append(m.group(2))
    if broken and prog_vars:
        exe_vars.add(prog_vars[0].casefold())
    run = []
    for i, ln in enumerate(lines):
        low = ln.casefold()
        if i in broken or _SET_EXE_RE.search(ln) or "taskkill" in low or low.lstrip().startswith("rem"):
            continue
        m = _PROG_VAR_RE.search(ln)
        if EXE_RE.search(ln) or (m and m.group(2).casefold() in exe_vars):
            run.append(i)
    return {"lines": lines, "exe_vars": exe_vars, "fs_vars": fs_vars, "broken": broken, "prog_vars": prog_vars, "run": run}


def rewrite_script(text: str, layout: lay.Vpx109Layout, popper_ini: bool = False) -> tuple[str, bool]:
    """Point a launch/close script at the 10.9 exe. ``(new text, recognised)``.

    Recognised means the script runs a ``VPinballX*.exe``, directly or through a variable
    (Popper's usual ``SET VPXEXE=VPinballX64.exe`` then ``START "" %VPXEXE% ... -play``).  Then:
    the program becomes ``<root>\\VPinballX_BGFX64.exe`` (in the ``SET`` line when it is a variable,
    which also repairs the ``SET "<exe>" -PrefPath ...`` line builds before 2026.12.20.41 wrote);
    each line that runs VPX gets this layout's ``-PrefPath`` (and ``-Ini``), replacing any other one;
    the options VPX 10.9 refuses are removed (``-EnableTrueFullScreen``, ``-DisableTrueFullScreen``,
    ``-primary``, or ``-%FSMODE%`` when that variable holds one of them); ``[GAMENAME]`` after
    ``-play`` becomes ``[GAMEFULLNAME]``; ``taskkill`` lines get the 10.9 program name.
    """

    parts = _script_parts(text)
    lines = list(parts["lines"])
    if not parts["exe_vars"] and not parts["run"] and not any(EXE_RE.search(ln) for ln in lines):
        return text, False
    exe_q = f'"{layout.exe}"'

    def eol(ln: str) -> tuple[str, str]:
        body = ln.rstrip("\r\n")
        return body, ln[len(body):]

    var_name = parts["prog_vars"][0] if parts["prog_vars"] else "VPXEXE"
    for i, ln in enumerate(lines):
        body, end = eol(ln)
        if i in parts["broken"]:
            lead = _BROKEN_SET_RE.match(body).group(1)
            lines[i] = f"{lead}SET {var_name}={exe_q}{end}"
        elif _SET_EXE_RE.search(body):
            lines[i] = _SET_EXE_RE.sub(lambda m: f"SET {m.group(2)}={exe_q}", body) + end
        elif "taskkill" in body.casefold():
            lines[i] = re.sub(r"VPinballX\w*\.exe", lay.EXE_NAME, body, flags=re.IGNORECASE) + end

    fs_opt = re.compile(r"[ \t]+-%(?:" + "|".join(re.escape(v) for v in parts["fs_vars"]) + r")%", re.IGNORECASE) if parts["fs_vars"] else None
    for i in parts["run"]:
        body, end = eol(lines[i])
        body = _REMOVED_RE.sub("", body)
        if fs_opt is not None:
            body = fs_opt.sub("", body)
        body = _PREF_RE.sub("", body)
        if popper_ini:
            body = _INI_RE.sub("", body)
        extra = ""
        if layout.pref_path:
            extra += f' -PrefPath "{layout.pref_path}"'
        if popper_ini:
            extra += f' -Ini "{layout.popper_ini}"'
        if EXE_RE.search(body):
            body = EXE_RE.sub(lambda m: exe_q + extra, body, count=1)
        else:  # the program is a variable: plain %VAR%, the SET line holds the quoted path
            body = _PROG_VAR_RE.sub(lambda m: f"{m.group(1)}%{m.group(2)}%{extra}", body, count=1)
        body = re.sub(r'(-play\s+"?)\[GAMENAME\](")?', lambda m: f'{m.group(1)}[GAMEFULLNAME]{m.group(2) or ""}', body, flags=re.IGNORECASE)
        lines[i] = body + end
    return "".join(lines), True


def script_issues(text: str, layout: lay.Vpx109Layout, exists: Callable[[str], bool] | None = None) -> list[str]:
    """What is wrong in a launch script for VPX 10.9 (empty when ``rewrite_script`` would change nothing)."""

    parts = _script_parts(text)
    out: list[str] = []
    if parts["broken"]:
        out.append('has a SET line that sets no variable (SET "...VPinballX...exe" -PrefPath ..., written by wizard builds '
                   "before 2026.12.20.41), so VPX does not start")
    for ln in parts["lines"]:
        for m in _SET_EXE_RE.finditer(ln):
            exe = m.group(4).strip().strip('"')
            if layout.exe and not lay.same_path(exe, layout.exe):
                out.append(f"sets {m.group(2)} to {exe}, not the 10.9 program {layout.exe}")
    for i in parts["run"]:
        ln = parts["lines"][i]
        m = EXE_RE.search(ln)
        if m:
            exe = m.group(0).strip().strip('"')
            if layout.exe and not lay.same_path(exe, layout.exe):
                out.append(f"starts {exe}, not the 10.9 program {layout.exe}")
            elif exists is not None and _DRIVE_RE.match(exe) and not exists(exe):
                out.append(f"starts {exe}, which is not on this PC")
        bad = sorted({x.strip().lstrip("-/") for x in _REMOVED_RE.findall(ln)})
        bad += [f"%{m.group(1)}%" for m in re.finditer(r"-%(\w+)%", ln) if m.group(1).casefold() in parts["fs_vars"]]
        if bad:
            out.append("passes " + ", ".join("-" + b for b in bad) + ", which VPX 10.9 refuses (Invalid Parameter): it does not start. "
                       "Fullscreen and the screen now come from VPinballX.ini")
        if layout.pref_path:
            pm = re.search(r'[-/]PrefPath[ \t]+("[^"]*"|\S+)', ln, re.IGNORECASE)
            if not pm:
                out.append(f'has no -PrefPath "{layout.pref_path}": VPX 10.9 would not find its settings')
            elif not lay.same_path(pm.group(1).strip('"'), layout.pref_path):
                out.append(f'has -PrefPath {pm.group(1)}, not "{layout.pref_path}": VPX 10.9 would use another settings file')
    return list(dict.fromkeys(out))


# --------------------------------------------------------------------------- network shares


def _segments(path: str) -> list[str]:
    return [p for p in re.split(r"[\\/]+", str(path or "").strip()) if p]


def _shared_tail(unc: str, local: str) -> int:
    """How many trailing folder names ``unc`` and ``local`` have in common (case-insensitive)."""

    u, lo = _segments(unc), _segments(local)
    k = 0
    while k < min(len(u), len(lo)) - 1 and u[-1 - k].casefold() == lo[-1 - k].casefold():
        k += 1
    return k


def rewrite_unc(unc: str, old_local: str, new_local: str) -> str | None:
    """The network share (UNC) path for ``new_local``, given that ``unc`` is the share of ``old_local``.

    ``\\\\pc\\vPinball\\VisualPinball\\Tables`` for ``C:\\vPinball\\visualpinball\\Tables`` means the share
    ``\\\\pc\\vPinball`` is ``C:\\vPinball``, so ``C:\\vPinball\\VPinballX\\Tables`` becomes
    ``\\\\pc\\vPinball\\VPinballX\\Tables``.  ``""`` when ``new_local`` is empty; ``None`` when the new
    folder is outside the share (or ``unc`` does not match ``old_local``): set by hand.
    """

    if not str(new_local or "").strip():
        return ""
    if lay.same_path(old_local, new_local) and _shared_tail(unc, old_local):
        return unc  # the folder did not move: keep the share as the user typed it
    k = _shared_tail(unc, old_local)
    if k == 0:
        return None
    u, lo, nw = _segments(unc), _segments(old_local), _segments(new_local)
    share, root = u[: len(u) - k], lo[: len(lo) - k]
    if len(nw) < len(root) or [s.casefold() for s in nw[: len(root)]] != [s.casefold() for s in root]:
        return None
    return "\\\\" + "\\".join(share + nw[len(root) :])


# --------------------------------------------------------------------------- plan


def _find_template(rows: list[dict[str, Any]], cols: list[str]) -> dict[str, Any] | None:
    """The legacy VPX row: name mentions Visual Pinball, not 10.9 and not ours."""

    for row in rows:
        name = _s(row.get("EmuName"))
        if "visual pinball" in name.casefold() and "10.9" not in name:
            return row
    return None


def _is_ours(row: dict[str, Any], layout: lay.Vpx109Layout) -> bool:
    if _s(row.get("EmuName")).strip() != EMU_NAME:
        return False
    if MARKER_NOTE.casefold() in _s(row.get("Description")).casefold():
        return True
    return lay.same_path(_s(row.get("DirGames")), layout.tables)


def plan_popper(
    db: Path,
    layout: lay.Vpx109Layout,
    popper_media_visual_pinball: str = "",
    *,
    popper_ini: bool = False,
) -> PopperPlan:
    plan = PopperPlan(db_path=str(db), layout=layout)
    if not db.is_file():
        plan.can_auto, plan.reason = False, f"{db} does not exist"
        return plan
    if not layout.root:
        plan.can_auto, plan.reason = False, "set the install folder first"
        return plan
    try:
        con = _open_ro(db)
    except sqlite3.Error as exc:
        plan.can_auto, plan.reason = False, f"cannot open the database ({exc})"
        return plan
    try:
        meta = _columns(con)
        if not meta:
            plan.can_auto, plan.reason = False, "the database has no Emulators table"
            return plan
        plan.columns = [m[0] for m in meta]
        pk_cols = [m[0] for m in meta if m[2] == 1]
        plan.pk = pk_cols[0] if pk_cols else next((c for c in plan.columns if c.casefold() == "emuid"), plan.columns[0])
        cur = con.execute("SELECT * FROM Emulators ORDER BY 1")
        names = [d[0] for d in cur.description]
        rows = [dict(zip(names, r)) for r in cur.fetchall()]
    except sqlite3.Error as exc:
        plan.can_auto, plan.reason = False, f"cannot read the Emulators table ({exc})"
        return plan
    finally:
        con.close()

    colset = {c.casefold(): c for c in plan.columns}
    if "emuname" not in colset:
        plan.can_auto, plan.reason = False, "the Emulators table has no EmuName column"
        return plan
    template = _find_template(rows, plan.columns)
    if template is None:
        plan.can_auto, plan.reason = False, "no Visual Pinball 10.8 emulator was found to copy"
        return plan
    plan.template = dict(template)
    ours = next((r for r in rows if _is_ours(r, layout)), None)
    if ours is None:  # one row with our name but other folders (the install moved): update it, never add a second
        named = [r for r in rows if _s(r.get("EmuName")).strip() == EMU_NAME]
        if len(named) == 1:
            ours = named[0]
    base = dict(ours if ours is not None else template)
    if ours is not None:
        plan.mode, plan.before, plan.emu_id = "update", dict(ours), ours.get(plan.pk)
    new = dict(base)

    def put(name: str, value: Any) -> None:
        col = colset.get(name.casefold())
        if col is not None:
            new[col] = value

    put("EmuName", EMU_NAME)
    put("EmuDisplay", EMU_NAME)
    put("EmuLaunchDir", layout.root)
    put("DirGames", layout.tables)
    put("DirRoms", "")
    # Keep Displays On stays as on 10.8 (copied): on a FullDMD cabinet Popper keeps showing its FullDMD media while a
    # table runs, behind the ScoreView window placed in the DMD's spot (nailbuster: blank it only when 10.9 draws the
    # underlay itself)
    if popper_media_visual_pinball:
        put("DirMedia", popper_media_visual_pinball)
    # subfolder scan: any column that says so; keep the template's type (0/1 or 'true')
    sub_cols = [c for c in plan.columns if "subfolder" in c.casefold() or "recurs" in c.casefold()]
    for c in sub_cols:
        old = template.get(c)
        new[c] = "true" if isinstance(old, str) and old.casefold() in {"true", "false"} else 1
    # no such column in Popper's Emulators table: sub-folders are a Scan option, and the wizard moves the
    # games instead of scanning, so there is nothing to tick
    if "description" in colset:
        new[colset["description"]] = MARKER_NOTE
    if plan.pk in new and plan.mode == "insert":
        new[plan.pk] = None  # SQLite assigns EMUID

    # network shares (Popper's Network tab): any other column holding a \\pc\share path is the share
    # of one of the 10.8 folders; point it at the matching 10.9 folder the same way
    local_cols = [colset[c] for c in ("dirgames", "dirroms", "dirmedia") if c in colset]
    unc_cols: set[str] = set()
    for col in plan.columns:
        val = new.get(col)
        if col == plan.pk or col in local_cols or not isinstance(val, str) or not re.match(r"^(\\\\|//)[^\\/]", val.strip()):
            continue
        unc_cols.add(col)
        best: tuple[int, str, str] | None = None  # (shared tail, old local, new local)
        for lc in local_cols:
            for old in (_s(template.get(lc)), _s(base.get(lc))):
                k = _shared_tail(val, old) if old.strip() else 0
                if k and (best is None or k > best[0]):
                    best = (k, old, _s(new.get(lc)))
        fixed = rewrite_unc(val, best[1], best[2]) if best else None
        if fixed is None:
            plan.notes.append(f"{col} ({val}) does not match a folder the wizard changed: check it on Popper's Network tab.")
        else:
            new[col] = fixed

    # scripts: any other text column that calls a VPinballX*.exe
    unrecognised: list[str] = []
    for col in plan.columns:
        if col == plan.pk or col in unc_cols or col.casefold() in {"emuname", "emudisplay", "emulaunchdir", "dirgames", "dirroms", "dirmedia", "description"}:
            continue
        val = new.get(col)
        if not isinstance(val, str) or not val.strip():
            continue
        if "script" in col.casefold() or EXE_RE.search(val):
            fixed, recognised = rewrite_script(val, layout, popper_ini)
            if recognised:
                new[col] = fixed
            elif "launch" in col.casefold() and "script" in col.casefold():
                unrecognised.append(col)
                plan.manual_script += f"[{col}]\n{val}\n"
    if unrecognised:
        plan.can_auto = False
        plan.reason = (
            "the launch script is not in a form the wizard recognises ("
            + ", ".join(unrecognised)
            + "); add the emulator by hand in Popper's setup and paste the values shown"
        )
    plan.after = new
    for col in plan.columns:
        b = _s((plan.before or {}).get(col)) if plan.before is not None else _s(template.get(col))
        a = _s(new.get(col))
        if col == plan.pk:
            continue
        if plan.mode == "insert" or a != b:
            if a != _s(template.get(col)) or plan.mode == "update":
                plan.changes.append((col, b, a))
    return plan


def format_before_after(plan: PopperPlan) -> str:
    out = [f"Popper database: {plan.db_path}"]
    if not plan.can_auto:
        out.append(f"  Not automatic: {plan.reason}")
        if plan.manual_script:
            out.append("  Existing script:\n" + plan.manual_script)
        return "\n".join(out)
    out.append(
        "  Update the emulator this wizard added before:"
        if plan.mode == "update"
        else "  Add a new emulator (copy of the 10.8 VPX emulator with these columns changed):"
    )
    if not plan.changes:
        out.append("  (nothing to change)")
    for col, before, after in plan.changes:
        out.append(f"  {col}:")
        out.append(f"      before: {before if before != '' else '(empty)'}")
        out.append(f"      after:  {after if after != '' else '(empty)'}")
    out.extend("  Note: " + n for n in plan.notes)
    out.append("  The 10.8 emulator row, the Games table and all playlists stay untouched.")
    return "\n".join(out)


FIELD_LABELS = {
    "emulaunchdir": "Launch EXE Folder",
    "dirgames": "Games Folder",
    "dirroms": "Roms Folder",
    "dirmedia": "Media Dir",
}


def field_label(col: str, value: str = "") -> str:
    """The name Popper's setup shows for a column, as far as the wizard knows it."""

    low = col.casefold()
    if low in FIELD_LABELS:
        return FIELD_LABELS[low]
    if "script" in low:
        return f"{col} (Launch Setup tab)"
    if "share" in low or "unc" in low or re.match(r"^(\\\\|//)[^\\/]", str(value).strip()):
        partner = _share_partner(col)
        return f"{FIELD_LABELS[partner]} UNC (Network tab)" if partner else f"{col} (Network tab)"
    return col


def _old_folders(plan: PopperPlan) -> list[str]:
    """The 10.8 install's folders (local and as network shares), minus any that the 10.9 paths sit in."""

    t = plan.template
    colset = {c.casefold(): c for c in plan.columns}
    local = [_s(t.get(colset[c])) for c in ("emulaunchdir", "dirgames", "dirroms") if c in colset]
    local = [p for p in local if p.strip()]
    out = list(local)
    for col in plan.columns:  # each 10.8 share, and the share form of the 10.8 install folder
        val = _s(t.get(col))
        if not re.match(r"^(\\\\|//)[^\\/]", val.strip()):
            continue
        out.append(val)
        for lp in local:
            for root in local:
                if _shared_tail(val, lp):
                    unc_root = rewrite_unc(val, lp, root)
                    if unc_root:
                        out.append(unc_root)
    keep = [plan.layout.root, plan.layout.tables, _s(plan.after.get(colset.get("dirmedia", "")))]
    keep += [_s(plan.after.get(c)) for c in plan.columns if re.match(r"^(\\\\|//)[^\\/]", _s(plan.after.get(c)).strip())]

    def inside(child: str, parent: str) -> bool:
        c, p = [s.casefold() for s in _segments(child)], [s.casefold() for s in _segments(parent)]
        return bool(p) and c[: len(p)] == p

    seen: set[str] = set()
    result = []
    for p in out:
        key = "\\".join(_segments(p)).casefold()
        if key in seen or any(k and inside(k, p) for k in keep):
            continue  # a 10.9 path is inside this folder (an in-place or nested install): not a 10.8 sign
        seen.add(key)
        result.append(p)
    return result


def _mentions(value: str, folder: str) -> bool:
    v = str(value or "").replace("/", "\\")
    f = "\\".join(_segments(folder))
    if str(folder).strip().startswith(("\\\\", "//")):
        f = "\\\\" + f
    return bool(f) and re.search(re.escape(f) + r'(?=[\\"\s;]|$)', v, re.IGNORECASE) is not None


def share_reachable(path: str, timeout: float = 5.0) -> bool | None:
    """Whether a ``\\\\pc\\share\\folder`` opens from this PC. ``None`` off Windows (not checked).

    Runs in a thread so a PC that is off cannot hang the page: no answer in ``timeout`` seconds is False.
    """

    import os
    import threading

    if os.name != "nt":
        return None
    box: list[bool] = []

    def probe() -> None:
        try:
            box.append(Path(path).is_dir())
        except OSError:
            box.append(False)

    t = threading.Thread(target=probe, daemon=True)
    t.start()
    t.join(timeout)
    return box[0] if box else False


def _is_unc(value: str) -> bool:
    return re.match(r"^(\\\\|//)[^\\/]", str(value or "").strip()) is not None


def _check_ours(
    db: Path,
    layout: lay.Vpx109Layout,
    popper_media_visual_pinball: str = "",
    *,
    popper_ini: bool = False,
    share_check: Callable[[str], bool | None] | None = None,
) -> tuple[dict[str, Any], PopperPlan]:
    """The wizard's own 10.9 emulator compared with what the Popper step would write.

    ``found`` is False when there is no such emulator yet.  ``problems``: fields that do not point at
    the 10.9 install, each ``{column, label, now, should_be, fixable}``: ``fixable`` ones are corrected
    by the Popper step's Automatic run; the others still name a 10.8 folder and need a look in Popper.
    With ``share_check`` (``share_reachable``), ``shares`` lists each network share in the emulator
    and whether it opens from this PC, and a problem's ``should_be`` share gets ``should_be_opens``.
    """

    plan = plan_popper(db, layout, popper_media_visual_pinball, popper_ini=popper_ini)
    res: dict[str, Any] = {"found": plan.mode == "update", "problems": [], "can_auto": plan.can_auto, "reason": plan.reason}
    if plan.mode != "update" and plan.template == {}:
        # no 10.8 emulator to copy (removed, renamed): still check our row's own folders
        try:
            con = _open_ro(db)
            try:
                cur = con.execute("SELECT * FROM Emulators WHERE EmuName = ?", (EMU_NAME,))
                names = [d[0] for d in cur.description]
                row = cur.fetchone()
            finally:
                con.close()
        except (sqlite3.Error, OSError):
            row = None
        if row is not None:
            mine = dict(zip(names, row))
            low = {n.casefold(): n for n in names}
            want = {"emulaunchdir": layout.root, "dirgames": layout.tables, "dirroms": ""}
            if popper_media_visual_pinball:
                want["dirmedia"] = popper_media_visual_pinball
            res["found"] = True
            for key, should in want.items():
                col = low.get(key)
                now = _s(mine.get(col)) if col else ""
                if col and should is not None and not (lay.same_path(now, should) if now and should else now == should):
                    res["problems"].append({"column": col, "label": field_label(col, now), "now": now, "should_be": should,
                                            "fixable": False, "why": f"should be {should or '(empty)'}: change it in Popper's setup"})
        return res, plan
    if plan.mode != "update" or plan.before is None:
        return res, plan
    changed = {c for c, b, a in plan.changes if b != a}
    for col, before, after in plan.changes:
        if before != after and col.casefold() != "description":
            res["problems"].append(
                {"column": col, "label": field_label(col, before or after), "now": before, "should_be": after, "fixable": plan.can_auto}
            )
    old = _old_folders(plan)
    for col in plan.columns:
        if col == plan.pk or col in changed:
            continue
        val = _s(plan.after.get(col))
        hit = next((f for f in old if _mentions(val, f)), None)
        if hit:
            res["problems"].append(
                {"column": col, "label": field_label(col, val), "now": val, "should_be": "", "fixable": False,
                 "why": f"still names the 10.8 folder {hit}: change it in Popper's setup"}
            )
    # every path the emulator holds, local folders first, then the Network tab's shares
    order = ["emulaunchdir", "dirgames", "dirroms", "dirmedia"]
    local = [c for k in order for c in plan.columns if c.casefold() == k]
    unc = [c for c in plan.columns if c != plan.pk and c not in local and ("share" in c.casefold() or _is_unc(_s(plan.before.get(c))))]
    res["paths"] = [{"column": c, "label": field_label(c, _s(plan.before.get(c))), "value": _s(plan.before.get(c)),
                     "network": c in unc} for c in local + unc]
    if share_check is not None:
        res["shares"] = []
        for col in plan.columns:
            val = _s(plan.before.get(col)).strip()
            if col != plan.pk and _is_unc(val):
                res["shares"].append({"column": col, "label": field_label(col, val), "path": val, "opens": share_check(val)})
        for p in res["problems"]:
            if _is_unc(p["should_be"]):
                p["should_be_opens"] = share_check(p["should_be"])
    return res, plan


_DRIVE_RE = re.compile(r"^[A-Za-z]:\\")


def path_issues(value: str) -> list[str]:
    """What is wrong with how a Windows folder path is written (no disk or network access)."""

    raw = str(value or "")
    if not raw.strip():
        return []
    out: list[str] = []
    if raw != raw.strip():
        out.append("has spaces at the start or end")
    s = raw.strip()
    if s[:1] in "\"'" or s[-1:] in "\"'":
        out.append("is in quotes: Popper wants the bare path")
        s = s.strip("\"'")
    if "/" in s:
        out.append("uses / where Windows uses \\")
    t = s.replace("/", "\\")
    if t.startswith("\\\\"):
        parts = t[2:].split("\\")
        if len(parts) < 2 or not parts[0] or not parts[1]:
            out.append("is a network path without a share name (it should be \\\\pc\\share\\folder)")
        body = t[2:]
    elif _DRIVE_RE.match(t):
        body = t[3:]
    elif re.match(r"^[A-Za-z]:", t):
        out.append("has no \\ after the drive letter")
        body = t[2:]
    else:
        out.append("is not a full path (it should start with a drive like C:\\ or a share like \\\\pc\\share)")
        body = t
    if "\\\\" in body:
        out.append("has \\\\ in the middle")
    if t.endswith("\\") and not re.match(r"^[A-Za-z]:\\$", t):
        out.append("ends with \\")
    if re.search(r'[<>|?*":]', body):
        out.append("has a character Windows does not allow in a folder name")
    segs = [x for x in body.split("\\") if x]
    for a, b in zip(segs, segs[1:]):
        if a.casefold() == b.casefold():
            out.append(f"repeats the folder {a} ({a}\\{b})")
            break
    return out


def _is_path_col(col: str, value: str) -> bool:
    low = col.casefold()
    return low in FIELD_LABELS or low.startswith("dir") or _is_unc(value)


def _inside(child: str, parent: str) -> bool:
    c, p = [s.casefold() for s in _segments(child)], [s.casefold() for s in _segments(parent)]
    return bool(p) and len(c) >= len(p) and c[: len(p)] == p


def _share_partner(col: str) -> str:
    low = col.casefold()
    return "dirgames" if "game" in low else "dirroms" if "rom" in low else "dirmedia" if "media" in low else ""


def lint_row(
    row: dict[str, Any], layout: lay.Vpx109Layout, exists: Callable[[str], bool] | None = None
) -> dict[str, list[str]]:
    """Per column, what is wrong with an emulator's paths as written; ``exists`` also checks local folders."""

    low = {c.casefold(): c for c in row}
    val = lambda key: _s(row.get(low[key])) if key in low else ""  # noqa: E731
    out: dict[str, list[str]] = {}

    def add(col: str, why: str) -> None:
        out.setdefault(col, []).append(why)

    for col, v in row.items():
        v = _s(v)
        if not v.strip() or col.casefold() in {"emuname", "emudisplay", "description"}:
            continue
        if "script" in col.casefold():
            for why in script_issues(v, layout, exists):
                add(col, why)
            continue
        if not _is_path_col(col, v):
            continue
        for why in path_issues(v):
            add(col, why)
        if exists is not None and _DRIVE_RE.match(v.strip()) and not path_issues(v) and not exists(v.strip()):
            add(col, "is not on this PC")
        if _is_unc(v) and (partner := _share_partner(col)):
            local = val(partner)
            if not local.strip():
                add(col, f"is set, but the {FIELD_LABELS[partner]} is empty")
            elif not path_issues(local) and _shared_tail(v, local) < min(2, len(_segments(local)) - 1):
                add(col, f"does not end in the same folders as the {FIELD_LABELS[partner]} ({local})")
    games, launch = val("dirgames"), val("emulaunchdir")
    if layout.kind == "unified" and games.strip() and launch.strip() and not _inside(games, launch) and "dirgames" in low:
        add(low["dirgames"], "is not inside the Launch EXE Folder (the unified layout keeps Tables in the install folder)")
    return out


def _points_at(row: dict[str, Any], layout: lay.Vpx109Layout) -> bool:
    """A hand-made emulator for 10.9: its games or launch folder, or a script, points into the 10.9 install."""

    low = {c.casefold(): c for c in row}
    games, launch = _s(row.get(low.get("dirgames", ""))), _s(row.get(low.get("emulaunchdir", "")))
    if layout.tables and games.strip() and _inside(games, layout.tables):
        return True
    if layout.root and launch.strip() and lay.same_path(launch, layout.root):
        return True
    return bool(layout.exe) and any("script" in c.casefold() and _mentions(_s(v), layout.exe) for c, v in row.items())


def check_emulator(
    db: Path,
    layout: lay.Vpx109Layout,
    popper_media_visual_pinball: str = "",
    *,
    popper_ini: bool = False,
    share_check: Callable[[str], bool | None] | None = None,
    exists: Callable[[str], bool] | None = None,
) -> dict[str, Any]:
    """Health check of every 10.9 emulator in Popper (reads the database only).

    The wizard's own ``Visual Pinball X 10.9`` is compared with what the Popper step writes; any other
    emulator that points into the 10.9 install (added by hand under another name) is checked too.  Every
    path is checked for how it is written (``path_issues``, shares against their local folder, the launch
    script's program), and with ``exists`` (only on the vPin) whether local folders are there.
    ``problems``: ``{emulator, column, label, now, should_be, fixable, why}``.
    """

    res, plan = _check_ours(db, layout, popper_media_visual_pinball, popper_ini=popper_ini, share_check=share_check)
    for p in res["problems"]:
        p["emulator"] = EMU_NAME
    try:
        con = _open_ro(db)
        try:
            cur = con.execute("SELECT * FROM Emulators")
            names = [d[0] for d in cur.description]
            rows = [dict(zip(names, r)) for r in cur.fetchall()]
        finally:
            con.close()
    except (sqlite3.Error, OSError):
        return res
    template_key = plan.template.get(plan.pk) if plan.template else None
    for row in rows:
        name = _s(row.get("EmuName")).strip()
        ours = name == EMU_NAME
        if not ours and (row.get(plan.pk) == template_key and template_key is not None or not _points_at(row, layout)):
            continue
        res["found"] = True
        for col, whys in lint_row(row, layout, exists).items():
            hit = next((p for p in res["problems"] if p["emulator"] == name and p["column"] == col), None)
            text = "; ".join(whys)
            if hit is not None:
                hit["why"] = f"{hit['why']}; {text}" if hit.get("why") else text
            else:
                res["problems"].append({"emulator": name, "column": col, "label": field_label(col, _s(row.get(col))),
                                        "now": _s(row.get(col)), "should_be": "", "fixable": False,
                                        "why": text + ": change it in Popper's setup"})
        if not ours:  # a hand-made 10.9 emulator: its main folders against the install, and 10.8 leftovers
            low = {c.casefold(): c for c in row}
            for key, should in (("emulaunchdir", layout.root), ("dirgames", layout.tables)):
                col = low.get(key)
                now = _s(row.get(col)) if col else ""
                if col and should and now.strip() and not path_issues(now) and not lay.same_path(now, should) \
                        and not (key == "dirgames" and _inside(now, should)):
                    res["problems"].append({"emulator": name, "column": col, "label": field_label(col, now), "now": now,
                                            "should_be": should, "fixable": False,
                                            "why": f"should be {should}: change it in Popper's setup"})
            for f in _old_folders(plan) if plan.template else []:
                for col, v in row.items():
                    if _mentions(_s(v), f) and not any(p["emulator"] == name and p["column"] == col for p in res["problems"]):
                        res["problems"].append({"emulator": name, "column": col, "label": field_label(col, _s(v)),
                                                "now": _s(v), "should_be": "", "fixable": False,
                                                "why": f"still names the 10.8 folder {f}: change it in Popper's setup"})
    return res


def plan_to_dict(plan: PopperPlan) -> dict[str, Any]:
    return {
        "db_path": plan.db_path,
        "mode": plan.mode,
        "can_auto": plan.can_auto,
        "reason": plan.reason,
        "manual_script": plan.manual_script,
        "notes": list(plan.notes),
        "changes": [{"column": c, "before": b, "after": a} for c, b, a in plan.changes],
    }


# --------------------------------------------------------------------------- apply


def apply_popper(
    plan: PopperPlan,
    *,
    process_lister: Callable[[], set[str]] | None = None,
) -> tuple[Path, str]:
    """Write the emulator row.  Returns ``(backup path, message)``.  Restores the backup on failure."""

    if not plan.can_auto:
        raise OSError(f"not automatic: {plan.reason}")
    hits = popper_running(process_lister)
    if hits:
        raise OSError("Close Popper first (it holds the database open): " + ", ".join(hits))
    db = Path(plan.db_path)
    backup = backup_database(db)
    try:
        con = sqlite3.connect(str(db), isolation_level=None, timeout=10)
        try:
            con.execute("BEGIN IMMEDIATE")
            if plan.mode == "update":
                cols = [c for c in plan.columns if c != plan.pk]
                sets = ", ".join(f'"{c}" = ?' for c in cols)
                con.execute(
                    f'UPDATE Emulators SET {sets} WHERE "{plan.pk}" = ?',
                    [plan.after.get(c) for c in cols] + [plan.emu_id],
                )
            else:
                cols = [c for c in plan.columns if c != plan.pk]
                names = ", ".join(f'"{c}"' for c in cols)
                marks = ", ".join("?" for _ in cols)
                con.execute(f"INSERT INTO Emulators ({names}) VALUES ({marks})", [plan.after.get(c) for c in cols])
            con.execute("COMMIT")
        except BaseException:
            try:
                con.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            con.close()
        problem = verify_written(plan)
    except (sqlite3.Error, OSError) as exc:
        problem = f"write failed: {exc}"
    if problem:
        _copy_over(backup, db)
        raise OSError(f"{problem}. The backup {backup.name} was put back; nothing is changed.")
    return backup, (
        f"{'Updated' if plan.mode == 'update' else 'Added'} the '{EMU_NAME}' emulator. Backup: {backup}. "
        "Then move the tables to it in this step (no Scan for new games: that would add every table a second time)."
    )


def verify_written(plan: PopperPlan) -> str:
    """Re-open read-only, check the row and the database. Returns a problem text or ''."""

    con = _open_ro(Path(plan.db_path))
    try:
        res = con.execute("PRAGMA integrity_check").fetchone()
        if not res or str(res[0]).casefold() != "ok":
            return "the database did not pass the integrity check after writing"
        cur = con.execute("SELECT * FROM Emulators WHERE EmuName = ?", (EMU_NAME,))
        names = [d[0] for d in cur.description]
        rows = [dict(zip(names, r)) for r in cur.fetchall()]
    except sqlite3.Error as exc:
        return f"cannot re-read the database ({exc})"
    finally:
        con.close()
    mine = [r for r in rows if _is_ours(r, plan.layout)]
    if len(mine) != 1:
        return f"expected one '{EMU_NAME}' row after writing, found {len(mine)}"
    for col, _before, after in plan.changes:
        if _s(mine[0].get(col)) != after:
            return f"column {col} was not written as planned"
    return ""


# --------------------------------------------------------------------------- hide the old emulator


def hide_old_emulators(
    db: Path,
    layout: lay.Vpx109Layout,
    *,
    process_lister: Callable[[], set[str]] | None = None,
) -> tuple[Path, list[str]]:
    """Set ``Visible = 0`` on the legacy Visual Pinball emulator rows (after a backup).

    Used when you no longer launch 10.8 from Popper and want to delete the 10.8 folder.  Only rows
    whose name mentions Visual Pinball, is not 10.9 and is not ours are touched, and only the
    ``Visible`` column.  Nothing is deleted; set it back to 1 in Popper (or restore the backup) to
    undo.  Needs Popper closed and an ``Emulators.Visible`` column.
    """

    hits = popper_running(process_lister)
    if hits:
        raise OSError("Close Popper first (it holds the database open): " + ", ".join(hits))
    con = _open_ro(db)
    try:
        cols = [c[0] for c in _columns(con)]
        vis = next((c for c in cols if c.casefold() == "visible"), None)
        pk = next((c for c in cols if c.casefold() == "emuid"), cols[0])
        if vis is None:
            raise OSError("This Popper version has no Emulators.Visible column: hide the emulator in Popper's setup instead.")
        cur = con.execute("SELECT * FROM Emulators")
        names = [d[0] for d in cur.description]
        rows = [dict(zip(names, r)) for r in cur.fetchall()]
    except sqlite3.Error as exc:
        raise OSError(f"cannot read the Emulators table ({exc})") from exc
    finally:
        con.close()
    todo = [
        r for r in rows
        if "visual pinball" in _s(r.get("EmuName")).casefold()
        and "10.9" not in _s(r.get("EmuName"))
        and not _is_ours(r, layout)
        and _s(r.get(vis)) not in {"0", "false", "False"}
    ]
    if not todo:
        raise OSError("No visible 10.8 Visual Pinball emulator to hide.")
    backup = backup_database(db)
    try:
        c = sqlite3.connect(str(db), isolation_level=None, timeout=10)
        try:
            c.execute("BEGIN IMMEDIATE")
            for r in todo:
                c.execute(f'UPDATE Emulators SET "{vis}" = 0 WHERE "{pk}" = ?', (r[pk],))
            c.execute("COMMIT")
        except BaseException:
            try:
                c.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            c.close()
        v = _open_ro(db)
        try:
            ok = str(v.execute("PRAGMA integrity_check").fetchone()[0]).casefold() == "ok"
            left = [
                x[0] for x in v.execute(f'SELECT "{pk}" FROM Emulators WHERE "{pk}" IN ({",".join("?" for _ in todo)}) AND "{vis}" != 0',
                                        [r[pk] for r in todo])
            ]
        finally:
            v.close()
        problem = "" if ok and not left else "the change did not verify"
    except (sqlite3.Error, OSError) as exc:
        problem = f"write failed: {exc}"
    if problem:
        _copy_over(backup, db)
        raise OSError(f"{problem}. The backup {backup.name} was put back; nothing is changed.")
    return backup, [_s(r.get("EmuName")) for r in todo]


# --------------------------------------------------------------------------- CLI


def run_popper_cli(core: Any, args: Any, *, assume_yes: bool = False, input_fn: Callable[[str], str] = input) -> int:
    """``--popper-emulator auto`` (dry run unless ``--execute``) and ``--restore-popper-db``."""

    restore = getattr(args, "restore_popper_db", None)
    paths = {k: str(getattr(args, k, "") or "") for k, _l, _k in core.PATH_CONFIG_KEYS}
    if not paths.get("source_popper_db"):
        found = core.discover_cabinet(scan_root=None, explicit_popper_db=None)
        paths = {k: str(v.path) for k, v in found.items() if v.path is not None}
    db_raw = paths.get("source_popper_db", "")
    if not db_raw:
        print("ERROR: PUPDatabase.db was not found; pass --source-popper-db.")
        return 2
    db = Path(db_raw)
    if restore:
        try:
            keep = restore_database(db, Path(restore))
        except OSError as exc:
            print(f"ERROR: {exc}")
            return 1
        print(f"Restored {db} from {restore}. The file it replaced is kept as {keep}.")
        return 0
    layout = lay.layout_from_args(args)
    media = inst.emulator_media_dir(paths.get("source_popper_media", ""))
    plan = plan_popper(db, layout, media)
    print(format_before_after(plan))
    if not plan.can_auto:
        print(inst.format_popper_manual(layout, inst.InstallInputs(layout.root, "", popper_media=paths.get("source_popper_media", ""))))
        return 2
    if not getattr(args, "execute", False):
        print("\n[DRY-RUN] Nothing was written. Add --execute to write after a backup.")
        return 0
    if not assume_yes and input_fn("\nWrite this to the Popper database after a backup? [y/N] ").strip().casefold() not in {"y", "yes"}:
        print("Cancelled; nothing was changed.")
        return 1
    try:
        _bak, msg = apply_popper(plan)
    except OSError as exc:
        print(f"ERROR: {exc}")
        return 1
    print(msg)
    return 0


# --------------------------------------------------------------------------- self test


def _make_db(path: Path, schema: str) -> None:
    con = sqlite3.connect(str(path))
    if schema == "old":
        con.execute(
            "CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT, EmuLaunchDir TEXT, DirGames TEXT, "
            "DirRoms TEXT, DirMedia TEXT, IgnoreFileScan TEXT, KeepDisplays TEXT)"
        )
        con.execute(
            "INSERT INTO Emulators VALUES (1, 'Visual Pinball X', 'C:\\VP108', 'C:\\VP108\\Tables', 'C:\\VP108\\VPinMAME\\roms', "
            "'C:\\PinUPSystem\\POPMedia\\Visual Pinball X', 'a;b', '5')"
        )
    else:
        con.execute(
            "CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY AUTOINCREMENT, EmuName TEXT, EmuDisplay TEXT, "
            "EmuLaunchDir TEXT, DirGames TEXT, DirRoms TEXT, DirMedia TEXT, IgnoreFileScan TEXT, KeepDisplays TEXT, "
            "Visible INTEGER, GamesExt TEXT, SubFolderScan INTEGER, LaunchScript TEXT, CloseScript TEXT, Description TEXT)"
        )
        con.execute(
            "INSERT INTO Emulators (EmuName, EmuDisplay, EmuLaunchDir, DirGames, DirRoms, DirMedia, IgnoreFileScan, KeepDisplays, "
            "Visible, GamesExt, SubFolderScan, LaunchScript, CloseScript, Description) VALUES "
            "('Visual Pinball X', 'Visual Pinball X', 'C:\\VP108', 'C:\\VP108\\Tables', 'C:\\VP108\\VPinMAME\\roms', "
            "'C:\\PinUPSystem\\POPMedia\\Visual Pinball X', '', '5', 1, 'vpx', 0, "
            "'\"C:\\VP108\\VPinballX64.exe\" -minimized -play \"[GAMENAME]\"', 'taskkill /im VPinballX64.exe /f', 'my own')"
        )
        con.execute(
            "INSERT INTO Emulators (EmuName, EmuDisplay, EmuLaunchDir, DirGames, DirRoms, DirMedia, Visible, SubFolderScan, "
            "LaunchScript, CloseScript, Description) VALUES ('Future Pinball', 'Future Pinball', 'C:\\FP', 'C:\\FP\\T', '', '', 1, 0, 'fp.exe', '', '')"
        )
    con.commit()
    con.close()


def self_test() -> None:
    import tempfile

    layout = lay.layout_from_values("C:\\vPinball", "")
    # script rewriting
    new, ok = rewrite_script('"C:\\VP108\\VPinballX64.exe" -minimized -play "[GAMENAME]"', layout)
    assert ok and new == '"C:\\vPinball\\VPinballX_BGFX64.exe" -PrefPath "C:\\vPinball\\Settings\\10.9" -minimized -play "[GAMEFULLNAME]"', new
    assert rewrite_script("echo hi", layout) == ("echo hi", False)
    again, _ = rewrite_script(new, layout)
    assert again.count("-PrefPath") == 1  # not added twice
    assert "-Ini" in rewrite_script('"x\\VPinballX.exe" -play "[GAMEFULLNAME]"', layout, popper_ini=True)[0]
    # the user's cabinet script, as builds before 2026.12.20.41 wrote it: broken SET, wrong -PrefPath, options 10.9 refuses
    cabl = lay.layout_from_values("C:\\vPinball\\VPinballX", "")
    broke = ('@echo off\r\nSTART "" "[STARTDIR]Launch\\VPXSTARTER.exe" 30 10 60 "Visual Pinball Player" 2\r\ncd /d "[DIREMU]"\r\n'
             'SET FSMODE=EnableTrueFullScreen\r\n'
             'SET "C:\\vPinball\\VPinballX\\VPinballX_BGFX64.exe" -PrefPath "C:\\vPinball\\Settings\\10.9"\r\n'
             'if "[RECMODE]"=="1" (SET FSMODE=DisableTrueFullScreen )\r\n'
             'if NOT "[ALTEXE]"=="" (SET VPXEXE=[ALTEXE] )\r\n'
             'START /min "" %VPXEXE% "[DIREMU]" -%FSMODE% -LessCPUThreads -primary -minimized -play "[GAMEFULLNAME]"\r\n'
             'if %FSMODE%==DisableTrueFullScreen (START "" "[STARTDIR]Launch\\PopperKeepFocus.exe" "Visual Pinball Player" 10)\r\n')
    iss = script_issues(broke, cabl)
    assert any("sets no variable" in x for x in iss) and any("-EnableTrueFullScreen" not in x and "-primary" in x.casefold() for x in iss), iss
    assert any("-%FSMODE%".casefold() in x.casefold() or "fsmode" in x.casefold() for x in iss), iss
    fixed, ok = rewrite_script(broke, cabl)
    assert ok and 'SET VPXEXE="C:\\vPinball\\VPinballX\\VPinballX_BGFX64.exe"\r\n' in fixed, fixed
    assert 'START /min "" %VPXEXE% -PrefPath "C:\\vPinball\\VPinballX\\Settings\\10.9" "[DIREMU]" -LessCPUThreads -minimized -play "[GAMEFULLNAME]"\r\n' in fixed, fixed
    assert "-primary" not in fixed and "-%FSMODE%" not in fixed and "C:\\vPinball\\Settings" not in fixed
    assert any("-%FSMODE%" in x for x in iss) and field_label("LaunchScript") == "LaunchScript (Launch Setup tab)"
    assert field_label("DirGamesShare") == "Games Folder UNC (Network tab)"
    assert "SET FSMODE=EnableTrueFullScreen" in fixed and "PopperKeepFocus" in fixed and "VPXSTARTER" in fixed  # the rest stays
    assert "(SET VPXEXE=[ALTEXE] )" in fixed, "the ALTEXE override stays"
    assert rewrite_script(fixed, cabl)[0] == fixed and script_issues(fixed, cabl) == [], script_issues(fixed, cabl)
    # Popper's usual 10.8 script: the program in a variable, "[DIREMU]\%VPXEXE%"
    pop108 = ('if "[ALTEXE]"=="" (SET VPXEXE=VPinballX64.exe) else (SET VPXEXE=[ALTEXE])\r\ncd /d "[DIREMU]"\r\n'
              'START "" "[DIREMU]\\%VPXEXE%" -DisableTrueFullScreen -minimized -play "[GAMENAME]"\r\n')
    f2, ok2 = rewrite_script(pop108, cabl)
    assert ok2 and '(SET VPXEXE="C:\\vPinball\\VPinballX\\VPinballX_BGFX64.exe") else (SET VPXEXE=[ALTEXE])' in f2, f2
    assert 'START "" %VPXEXE% -PrefPath "C:\\vPinball\\VPinballX\\Settings\\10.9" -minimized -play "[GAMEFULLNAME]"' in f2, f2
    assert rewrite_script(f2, cabl)[0] == f2 and script_issues(f2, cabl) == []
    # a direct exe with a -PrefPath to another folder: replaced, not added twice
    f3, _ = rewrite_script('"C:\\vPinball\\VPinballX\\VPinballX_BGFX64.exe" -PrefPath "C:\\old" -play "[GAMEFULLNAME]"', cabl)
    assert f3.count("-PrefPath") == 1 and 'Settings\\10.9"' in f3, f3
    # a close script: only the program name changes
    assert rewrite_script("taskkill /im VPinballX64.exe /f", cabl)[0] == "taskkill /im VPinballX_BGFX64.exe /f"
    assert script_issues("taskkill /im VPinballX64.exe /f", cabl) == []

    never_running: Callable[[], set[str]] = lambda: set()  # noqa: E731
    media = "C:\\PinUPSystem\\POPMedia\\Visual Pinball X"
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        # ---- old schema (few columns)
        old_db = base / "old.db"
        _make_db(old_db, "old")
        before_bytes = old_db.read_bytes()
        p_old = plan_popper(old_db, layout, media)
        assert p_old.can_auto and p_old.mode == "insert", p_old.reason
        assert old_db.read_bytes() == before_bytes, "planning must not write"
        assert p_old.after["EmuName"] == EMU_NAME and p_old.after["DirGames"] == "C:\\vPinball\\Tables"
        assert p_old.after["DirRoms"] == "" and p_old.after["IgnoreFileScan"] == "a;b"  # cloned, not rebuilt
        assert not any("sub-folder" in n for n in p_old.notes)
        # running Popper is refused
        try:
            apply_popper(p_old, process_lister=lambda: {"pinuppopper.exe"})
            raise AssertionError("must refuse while Popper runs")
        except OSError as exc:
            assert "Close Popper" in str(exc)
        bak, msg = apply_popper(p_old, process_lister=never_running)
        assert bak.is_file() and "Added" in msg
        con = sqlite3.connect(str(old_db))
        rows = con.execute("SELECT EMUID, EmuName, EmuLaunchDir, DirGames FROM Emulators ORDER BY EMUID").fetchall()
        con.close()
        assert rows[0] == (1, "Visual Pinball X", "C:\\VP108", "C:\\VP108\\Tables"), "10.8 row untouched"
        assert rows[1][1:] == (EMU_NAME, "C:\\vPinball", "C:\\vPinball\\Tables") and rows[1][0] == 2
        # second run updates our row instead of adding another
        p_again = plan_popper(old_db, layout, media)
        assert p_again.mode == "update" and not [c for c in p_again.changes if c[1] != c[2]]
        # the install moved (old schema, no Description marker): the same row is updated, none added
        moved = lay.layout_from_values("C:\\vPinball\\VPinballX", "")
        p_moved = plan_popper(old_db, moved, media)
        assert p_moved.mode == "update" and p_moved.emu_id == 2, (p_moved.mode, p_moved.emu_id)
        assert p_moved.after["DirGames"] == "C:\\vPinball\\VPinballX\\Tables"
        # restore puts the first backup back
        keep = restore_database(old_db, bak, process_lister=never_running)
        assert old_db.read_bytes() == bak.read_bytes() and keep.is_file()

        # ---- new schema (many columns, scripts, flags)
        new_db = base / "new.db"
        _make_db(new_db, "new")
        p_new = plan_popper(new_db, layout, media)
        assert p_new.can_auto, p_new.reason
        a = p_new.after
        assert a["EmuDisplay"] == EMU_NAME and a["Visible"] == 1 and a["GamesExt"] == "vpx"  # copied columns
        assert a["SubFolderScan"] == 1 and a["Description"] == MARKER_NOTE and a["KeepDisplays"] == "5", a["KeepDisplays"]
        assert "-PrefPath" in a["LaunchScript"] and "[GAMEFULLNAME]" in a["LaunchScript"]
        assert "VPinballX64.exe" not in a["LaunchScript"]
        assert "taskkill" in a["CloseScript"]  # no 10.9 exe in the close script: left as in the template
        text = format_before_after(p_new)
        assert "LaunchScript" in text and "before:" in text and "after:" in text
        apply_popper(p_new, process_lister=never_running)
        con = sqlite3.connect(str(new_db))
        n_future = con.execute("SELECT COUNT(*) FROM Emulators WHERE EmuName = 'Future Pinball'").fetchone()[0]
        n_vpx = con.execute("SELECT COUNT(*) FROM Emulators WHERE EmuName LIKE 'Visual Pinball X%'").fetchone()[0]
        con.close()
        assert n_future == 1 and n_vpx == 2
        p_up = plan_popper(new_db, layout, media)
        assert p_up.mode == "update"
        apply_popper(p_up, process_lister=never_running)
        con = sqlite3.connect(str(new_db))
        assert con.execute("SELECT COUNT(*) FROM Emulators WHERE EmuName LIKE 'Visual Pinball X%'").fetchone()[0] == 2
        con.close()

        # ---- hide the old 10.8 emulator (only Visible changes, ours and others stay)
        hide_db = base / "hide.db"
        _make_db(hide_db, "new")
        apply_popper(plan_popper(hide_db, layout, media), process_lister=never_running)
        try:
            hide_old_emulators(hide_db, layout, process_lister=lambda: {"pinupmenu.exe"})
            raise AssertionError("must refuse while Popper runs")
        except OSError as exc:
            assert "Close Popper" in str(exc)
        hbak, names = hide_old_emulators(hide_db, layout, process_lister=never_running)
        assert names == ["Visual Pinball X"] and hbak.is_file()
        con = sqlite3.connect(str(hide_db))
        vis = dict(con.execute("SELECT EmuName, Visible FROM Emulators").fetchall())
        con.close()
        assert vis == {"Visual Pinball X": 0, "Future Pinball": 1, EMU_NAME: 1}, vis
        try:
            hide_old_emulators(hide_db, layout, process_lister=never_running)
            raise AssertionError("nothing left to hide")
        except OSError:
            pass
        try:  # a schema without Visible is refused
            hide_old_emulators(old_db, layout, process_lister=never_running)
            raise AssertionError("no Visible column")
        except OSError as exc:
            assert "no Emulators.Visible" in str(exc)

        # ---- unrecognised launch script: no automatic write
        odd_db = base / "odd.db"
        _make_db(odd_db, "new")
        con = sqlite3.connect(str(odd_db))
        con.execute("UPDATE Emulators SET LaunchScript = 'run_my_launcher.bat [GAMEFULLNAME]' WHERE EMUID = 1")
        con.commit()
        con.close()
        p_odd = plan_popper(odd_db, layout, media)
        assert not p_odd.can_auto and "not in a form" in p_odd.reason and "run_my_launcher" in p_odd.manual_script
        try:
            apply_popper(p_odd, process_lister=never_running)
            raise AssertionError("must refuse")
        except OSError:
            pass

        # ---- failure after writing restores the backup automatically
        bad_db = base / "bad.db"
        _make_db(bad_db, "new")
        snapshot = bad_db.read_bytes()
        p_bad = plan_popper(bad_db, layout, media)
        p_bad.changes.append(("EmuName", "x", "this will not match"))  # makes the re-read check fail
        try:
            apply_popper(p_bad, process_lister=never_running)
            raise AssertionError("verification must fail")
        except OSError as exc:
            assert "put back" in str(exc), exc
        con = sqlite3.connect(str(bad_db))
        assert con.execute("SELECT COUNT(*) FROM Emulators").fetchone()[0] == 2
        con.close()
        assert bad_db.read_bytes()[:16] == snapshot[:16]
        # ---- a corrupt database is never written
        junk = base / "junk.db"
        junk.write_bytes(b"not a database" * 100)
        pj = plan_popper(junk, layout, media)
        assert not pj.can_auto
        # ---- no 10.8 emulator to copy
        empty = base / "empty.db"
        con = sqlite3.connect(str(empty))
        con.execute("CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT)")
        con.execute("INSERT INTO Emulators VALUES (1, 'Future Pinball')")
        con.commit()
        con.close()
        assert not plan_popper(empty, layout, media).can_auto

        # ---- network shares (Popper's Network tab) follow the 10.9 folders
        net = base / "net.db"
        con = sqlite3.connect(str(net))
        con.execute(
            "CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT, EmuLaunchDir TEXT, DirGames TEXT, DirRoms TEXT, "
            "DirMedia TEXT, DirGamesShare TEXT, DirRomsShare TEXT, DirMediaShare TEXT, Other TEXT, Description TEXT)"
        )
        con.execute(
            "INSERT INTO Emulators VALUES (1, 'Visual Pinball X', 'C:\\vPinball\\visualpinball', 'C:\\vPinball\\visualpinball\\Tables', "
            "'C:\\vPinball\\visualpinball\\vpinmame\\roms', 'C:\\vPinball\\pinupsystem\\POPMedia\\Visual Pinball X', "
            "'\\\\arcade-pin\\vPinball\\VisualPinball\\Tables', '\\\\arcade-pin\\vPinball\\VisualPinball\\VPinMAME\\roms', "
            "'\\\\arcade-pin\\vPinball\\PinUPSystem\\POPMedia\\Visual Pinball X', '\\\\nas\\elsewhere', '')"
        )
        con.commit()
        con.close()
        cab = lay.layout_from_values("C:\\vPinball\\VPinballX", "")
        cab_media = "C:\\vPinball\\pinupsystem\\POPMedia\\Visual Pinball X"
        pn = plan_popper(net, cab, cab_media)
        assert pn.can_auto, pn.reason
        assert pn.after["DirGamesShare"] == "\\\\arcade-pin\\vPinball\\VPinballX\\Tables", pn.after["DirGamesShare"]
        assert pn.after["DirRomsShare"] == "", "no ROM folder on the 10.9 emulator: no ROM share either"
        assert pn.after["DirMediaShare"] == "\\\\arcade-pin\\vPinball\\PinUPSystem\\POPMedia\\Visual Pinball X"
        assert pn.after["Other"] == "\\\\nas\\elsewhere" and "Other" in " ".join(pn.notes)  # unknown share: kept, flagged
        apply_popper(pn, process_lister=never_running)
        # a row written by an older build (shares still the 10.8 ones) is corrected on the next run
        con = sqlite3.connect(str(net))
        con.execute("UPDATE Emulators SET DirGamesShare = '\\\\arcade-pin\\vPinball\\VisualPinball\\Tables' WHERE EmuName = ?", (EMU_NAME,))
        con.commit()
        con.close()
        p2 = plan_popper(net, cab, cab_media)
        assert p2.mode == "update" and p2.after["DirGamesShare"] == "\\\\arcade-pin\\vPinball\\VPinballX\\Tables"
        apply_popper(p2, process_lister=never_running)
        p3 = plan_popper(net, cab, cab_media)  # a correct row stays as it is
        assert p3.after["DirGamesShare"] == "\\\\arcade-pin\\vPinball\\VPinballX\\Tables" and p3.after["DirRomsShare"] == ""
        # health check: a correct row has no problems
        assert check_emulator(net, cab, cab_media)["problems"] == []
        # the 10.9 Tables folder moved since the row was written (unified layout, Tables set elsewhere): Games
        # Folder must follow it, and the Automatic run fixes it (it is the wizard's own row)
        moved = lay.layout_from_values(cab.root, cab.pref_path, cab.root + "\\Tables2")
        mv = {p["column"]: p for p in check_emulator(net, moved, cab_media)["problems"]}
        assert mv["DirGames"]["should_be"] == cab.root + "\\Tables2" and mv["DirGames"]["fixable"], mv
        # the row as builds before 2026.12.20.33 wrote it on the user's cabinet
        con = sqlite3.connect(str(net))
        con.execute(
            "UPDATE Emulators SET DirMedia = ?, DirGamesShare = ?, DirRomsShare = ?, Other = ? WHERE EmuName = ?",
            (cab_media + "\\Visual Pinball X", "\\\\arcade-pin\\vPinball\\VisualPinball\\Tables",
             "\\\\arcade-pin\\vPinball\\VisualPinball\\VPinMAME\\roms", "C:\\vPinball\\visualpinball\\B2S", EMU_NAME),
        )
        con.commit()
        con.close()
        snap = net.read_bytes()
        hc = check_emulator(net, cab, cab_media)
        assert net.read_bytes() == snap, "the health check must not write"
        by = {p["column"]: p for p in hc["problems"]}
        assert hc["found"] and set(by) == {"DirMedia", "DirGamesShare", "DirRomsShare", "Other"}, sorted(by)
        assert by["DirMedia"]["label"] == "Media Dir" and by["DirMedia"]["should_be"] == cab_media and by["DirMedia"]["fixable"]
        assert by["DirGamesShare"]["should_be"] == "\\\\arcade-pin\\vPinball\\VPinballX\\Tables"
        assert by["DirGamesShare"]["label"] == "Games Folder UNC (Network tab)"
        assert not by["Other"]["fixable"] and "visualpinball" in by["Other"]["why"]
        opens = {"\\\\arcade-pin\\vPinball\\VPinballX\\Tables"}
        allp = {x["column"]: x for x in check_emulator(net, cab, cab_media)["paths"]}
        assert list(allp)[:4] == ["EmuLaunchDir", "DirGames", "DirRoms", "DirMedia"] and allp["DirGamesShare"]["network"], list(allp)
        assert allp["DirGamesShare"]["label"] == "Games Folder UNC (Network tab)" and not allp["DirMedia"]["network"]
        hs = check_emulator(net, cab, cab_media, share_check=lambda p: p in opens)
        sh = {s["column"]: s["opens"] for s in hs["shares"]}
        assert sh == {"DirGamesShare": False, "DirRomsShare": False, "DirMediaShare": False}, sh
        assert {p["column"]: p.get("should_be_opens") for p in hs["problems"]}["DirGamesShare"] is True
        assert "shares" not in hc  # only when asked: the page's status never touches the network
        assert share_reachable("\\\\nowhere\\x") in (None, False)
        # no 10.9 emulator yet
        fresh = base / "fresh.db"
        _make_db(fresh, "new")
        assert check_emulator(fresh, layout, media) == {"found": False, "problems": [], "can_auto": True, "reason": ""}
        # how paths are written: the doubled media folder and the 10.8 Games share get a reason
        by = {p["column"]: p for p in check_emulator(net, cab, cab_media)["problems"]}
        assert "repeats the folder Visual Pinball X" in by["DirMedia"].get("why", ""), by["DirMedia"]
        assert "same folders as the Games Folder" in by["DirGamesShare"]["why"] and by["DirGamesShare"]["fixable"]
        assert "Roms Folder is empty" in by["DirRomsShare"]["why"]
        assert "DirMediaShare" not in by, "the share is right; its Media Dir is the one written wrong"
        # local folders: only checked when asked (on the cabinet)
        there = {"C:\\vPinball\\VPinballX"}
        by = {p["column"]: p for p in check_emulator(net, cab, cab_media, exists=lambda p: p in there)["problems"]}
        assert by["DirGames"]["why"].startswith("is not on this PC") and "EmuLaunchDir" not in by
        assert "not on this PC" not in by["DirMedia"]["why"], "a path written wrong is not looked for on disk too"
        # an emulator added by hand under another name, pointing at the 10.9 tables
        con = sqlite3.connect(str(net))
        con.execute("INSERT INTO Emulators (EmuName, EmuLaunchDir, DirGames, DirRoms, DirMedia, DirGamesShare, DirRomsShare, DirMediaShare, Other, Description) "
                    "VALUES ('VPX 10.9 mine', 'C:\\vPinball\\VPinballX\\', 'C:\\vPinball\\VPinballX\\Tables', '', ' C:/vPinball/pinupsystem/POPMedia/Visual Pinball X', "
                    "'', '', '', 'C:\\vPinball\\visualpinball\\x', '')")
        con.commit()
        con.close()
        mine = [p for p in check_emulator(net, cab, cab_media)["problems"] if p["emulator"] == "VPX 10.9 mine"]
        mb = {p["column"]: p for p in mine}
        assert set(mb) == {"EmuLaunchDir", "DirMedia", "Other"}, sorted(mb)
        assert "ends with \\" in mb["EmuLaunchDir"]["why"] and not mb["EmuLaunchDir"]["fixable"]
        assert "spaces" in mb["DirMedia"]["why"] and "uses /" in mb["DirMedia"]["why"]
        assert "10.8 folder" in mb["Other"]["why"]
        # the 10.8 emulator itself is never checked
        assert not [p for p in check_emulator(net, cab, cab_media)["problems"] if p["emulator"] == "Visual Pinball X"]
        # an install nested in the 10.8 folder: the 10.8 root is not flagged for every 10.9 path
        nested = lay.layout_from_values("C:\\vPinball\\visualpinball\\VPX109", "")
        assert all(p["column"] != "EmuLaunchDir" or p["fixable"] for p in check_emulator(net, nested, cab_media)["problems"] if p["emulator"] == EMU_NAME)
    # path_issues on its own
    assert path_issues("C:\\vPinball\\VPinballX\\Tables") == [] and path_issues("\\\\arcade-pin\\vPinball\\VPinballX") == [] and path_issues("") == []
    assert path_issues("C:\\") == []
    assert any("full path" in x for x in path_issues("vPinball\\Tables"))
    assert any("after the drive" in x for x in path_issues("C:vPinball"))
    assert any("share name" in x for x in path_issues("\\\\arcade-pin"))
    assert any("quotes" in x for x in path_issues('"C:\\vPinball"'))
    assert any("in the middle" in x for x in path_issues("C:\\vPinball\\\\Tables"))
    assert any("not allow" in x for x in path_issues("C:\\vPin|ball"))
    # the launch script's program
    lr = lint_row({"LaunchScript": '"C:\\VP108\\VPinballX64.exe" -play "[GAMEFULLNAME]"'}, cab)
    assert "not the 10.9 program" in lr["LaunchScript"][0] and any("-PrefPath" in x for x in lr["LaunchScript"])
    good = f'"{cab.exe}" -PrefPath "{cab.pref_path}" -play "[GAMEFULLNAME]"' if cab.pref_path else f'"{cab.exe}" -play "[GAMEFULLNAME]"'
    assert lint_row({"LaunchScript": good}, cab) == {}
    assert "not on this PC" in lint_row({"LaunchScript": good}, cab, exists=lambda p: False)["LaunchScript"][0]
    # the share rule on its own
    assert rewrite_unc("\\\\pc\\Tables", "C:\\VP108\\Tables", "C:\\vPinball\\Tables") is None  # share is the old folder itself
    assert rewrite_unc("\\\\pc\\C$\\VP108\\Tables", "C:\\VP108\\Tables", "D:\\VP109\\Tables") is None  # other drive
    assert rewrite_unc("\\\\pc\\C$\\VP108\\Tables", "C:\\VP108\\Tables", "C:\\VP109\\Tables") == "\\\\pc\\C$\\VP109\\Tables"
    assert rewrite_unc("\\\\pc\\x", "C:\\a\\b", "") == ""
    print("vpx109_popper self-test passed")


if __name__ == "__main__":
    self_test()
