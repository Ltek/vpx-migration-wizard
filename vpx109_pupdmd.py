#!/usr/bin/env python3
"""VPX Migration Wizard: DMD & FullDMD repair for tables with a PuP pack (Health Check, step 6).

VPX 10.9's PuP plugin draws a pack's FullDMD screen (5), or its DMD screen (1), on the ScoreView, and puts
the live DMD over it where the pack's ``displays.pup`` says (window pixels from the top left).  For that to
look as it did in 10.8 (Popper's DMD window in the black area of the FullDMD video):

- the table's ScoreView must be the whole DMD screen.  Its own ``.ini`` says so (``ScoreViewWndX/Y = 0``,
  ``ScoreViewWidth/Height`` = the screen), so a DMD-sized window in ``VPinballX.ini`` (Popper-style play) or in
  the table's ``.ini`` (earlier builds) does not squeeze the video into it;
- PuP must win the ScoreView: ``Priority.PUP = 40`` in the table's ``.ini``, and, because VPX ignores a
  table's renderer priorities when the table is started from its own table menu, a global
  ``[ScoreView] Priority.PUP`` above the other renderers;
- ``displays.pup`` must hold the table's 10.8 position from ``DmdDevice.ini`` (its own section, else
  ``[virtualdmd]``), measured from the DMD screen's top left.  A position the user set by hand (one the wizard
  did not write, see ``dmd-positions.json`` in ``vpxwiz-backup``) is kept and listed, never overwritten unless
  the user ticks it;
- the background video ``screens.pup`` names must exist in the table's copy of the pack.

Only a ``pupvideos\\<name>`` folder with a ``screens.pup`` counts as a pack (PinUP makes an empty folder for
every ROM table).  ``PinUPSystem`` is never changed.  Every file is backed up into ``vpxwiz-backup`` first.
Standard library only (Python 3.9+).
"""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

BACKUP_DIR = "vpxwiz-backup"
BACKUP_TAG = "pupdmd"
RECORD = "dmd-positions.json"  # in BACKUP_DIR: the DMD positions the wizard wrote, so a hand-set one is told apart
TABLE_PRIO = "40"
WINDOW_KEYS = ("ScoreViewWndX", "ScoreViewWndY", "ScoreViewWidth", "ScoreViewHeight", "ScoreViewFullScreen", "ScoreViewFSWidth", "ScoreViewFSHeight")
_RENDERERS = ("nixie", "b2s", "medialoop", "vpx.frontend")


def _find_ci(parent: Path, name: str, want_dir: bool | None = None) -> Path | None:
    try:
        for c in parent.iterdir():
            if c.name.casefold() == name.casefold() and (want_dir is None or c.is_dir() == want_dir):
                return c
    except OSError:
        return None
    return None


def _num(v: Any) -> int | None:
    try:
        return int(float(str(v).strip()))
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- shared by this repair and MediaLoop's


def read_record(folder: Path) -> dict[str, Any]:
    """The DMD positions the wizard wrote for the table in ``folder`` (``{"displays.pup": [x, y, w, h],
    "ScoreView.DMD": "x,y,w,h"}``)."""

    f = folder / BACKUP_DIR / RECORD
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_record(folder: Path, key: str, value: Any) -> None:
    data = read_record(folder)
    data[key] = value
    bak = folder / BACKUP_DIR
    bak.mkdir(exist_ok=True)
    (bak / RECORD).write_text(json.dumps(data, indent=1), encoding="utf-8")


def set_by_user(folder: Path, key: str, have: Any) -> bool:
    """True when the table's DMD position ``have`` is not the one the wizard last wrote: the user set it (by hand,
    or in F12 > PUP > Displays), so a review keeps it."""

    if have in (None, "", "auto"):
        return False
    return read_record(folder).get(key) != have


_ORIGIN = re.compile(r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*\]\s*$")


def _origin(display: str) -> tuple[int, int] | None:
    m = _ORIGIN.search(display or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def whole_screen(table_sv: dict[str, str], app_sv: dict[str, str], screen: tuple[tuple[int, int], tuple[int, int]] | None,
                 table_bg: dict[str, str] | None = None) -> tuple[str, dict[str, str]]:
    """``(why, updates)`` when the table's ScoreView is not the whole DMD screen (its own ``.ini`` over
    ``VPinballX.ini``), else ``("", {})``.  ``updates`` are the lines for the table's ``[ScoreView]``: the window
    over the whole screen (``ScoreViewFullScreen = 0`` keeps Popper's overlays working)."""

    def eff(k: str) -> str:
        k = k.casefold()
        return (table_sv.get(k) if k in table_sv else app_sv.get(k, "")) or ""

    # a table .ini naming another screen (a 10.8 DMD position on the backglass, say): filling that screen would put the
    # FullDMD video over the backglass, so the table goes back to the DMD screen.  A backglass moved onto the DMD screen
    # is a swap made on purpose, and is left as it is.
    other = _origin(table_sv.get("scoreviewdisplay", ""))
    if screen is not None and other is not None and other != screen[0]:
        if _origin((table_bg or {}).get("backglassdisplay", "")) == screen[0]:
            return "", {}
        sw, sh = screen[1]
        updates = {"ScoreViewDisplay": "\0", "ScoreViewFullScreen": "0", "ScoreViewWndX": "0", "ScoreViewWndY": "0",
                   "ScoreViewWidth": str(sw), "ScoreViewHeight": str(sh)}
        updates.update({k: "\0" for k in ("ScoreViewFSWidth", "ScoreViewFSHeight") if k.casefold() in table_sv})
        name = table_sv["scoreviewdisplay"].split(" [")[0]
        return f"its .ini puts the DMD screen on another monitor ({name}), not your DMD screen", updates
    if eff("ScoreViewFullScreen") == "1":
        return "", {}
    if screen is None:  # the screen's size is unknown: only take out the table's own window lines
        win = [k for k in WINDOW_KEYS if k.casefold() in table_sv and not (k == "ScoreViewFullScreen" and table_sv[k.casefold()] == "1")]
        return (("its .ini makes the DMD screen a small window (" + ", ".join(win) + ")"), {k: "\0" for k in win}) if win else ("", {})
    sw, sh = screen[1]
    x, y, w, h = (_num(eff(k)) for k in ("ScoreViewWndX", "ScoreViewWndY", "ScoreViewWidth", "ScoreViewHeight"))
    if x is not None and y is not None and x <= 0 and y <= 0 and (w or 0) >= sw and (h or 0) >= sh:
        return "", {}
    own = any(k.casefold() in table_sv for k in WINDOW_KEYS[:5])
    where = "its .ini" if own else "VPinballX.ini"
    size = f"{w} x {h} at {x}, {y}" if w and h else "not set"
    return (f"{where} makes the DMD screen a window smaller than the screen ({size}; the screen is {sw} x {sh})",
            {"ScoreViewFullScreen": "0", "ScoreViewWndX": "0", "ScoreViewWndY": "0", "ScoreViewWidth": str(sw), "ScoreViewHeight": str(sh)})


def window_updates(updates: dict[str, str], delete_key: str) -> dict[str, str]:
    """``whole_screen`` updates for ``merge_ini_section`` (``"\\0"`` marks a line to delete)."""

    return {k: (delete_key if v == "\0" else v) for k, v in updates.items()}


# --------------------------------------------------------------------------- the pack


def find_pack(table_folder: Path, names: list[str]) -> tuple[Path | None, Path | None]:
    """``(pack, empty_folder)``: the table's own ``pupvideos\\<name>`` holding a ``screens.pup``, or an empty
    such folder (PinUP creates one for every ROM table)."""

    pv = _find_ci(table_folder, "pupvideos", want_dir=True)
    if pv is None:
        return None, None
    empty = None
    for n in names:
        if not n:
            continue
        d = _find_ci(pv, n, want_dir=True)
        if d is None:
            continue
        if _find_ci(d, "screens.pup", want_dir=False) is not None:
            return d, None
        empty = empty or d
    return None, empty


def screen_rows(pack: Path) -> dict[int, list[str]]:
    f = _find_ci(pack, "screens.pup", want_dir=False)
    if f is None:
        return {}
    try:
        text = f.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    rows: dict[int, list[str]] = {}
    for row in list(csv.reader(text.splitlines()))[1:]:
        if row and row[0].strip().isdigit():
            rows[int(row[0].strip())] = [c.strip() for c in row] + [""] * max(0, 8 - len(row))
    return rows


def background_check(pack: Path, rows: dict[int, list[str]], screen: int, system_pack: Path | None) -> dict[str, Any]:
    """The screen's background video (PlayList / PlayFile columns): ``{named, ok, missing, source}``.
    ``source`` is the same file in PinUPSystem's copy of the pack, when the table's copy lacks it."""

    row = rows.get(screen)
    out: dict[str, Any] = {"named": "", "ok": True, "missing": "", "source": ""}
    if not row or not row[2]:
        return out
    playlist, playfile = row[2], row[3]
    out["named"] = f"{playlist}\\{playfile}" if playfile else playlist
    folder = _find_ci(pack, playlist, want_dir=True)
    if playfile:
        if folder is not None and _find_ci(folder, playfile, want_dir=False) is not None:
            return out
        out["ok"] = False
        out["missing"] = f"{playlist}\\{playfile}"
        out["dest"] = str((folder if folder is not None else pack / playlist) / playfile)
        if system_pack is not None:
            sf = _find_ci(system_pack, playlist, want_dir=True)
            src = _find_ci(sf, playfile, want_dir=False) if sf is not None else None
            if src is not None:
                out["source"] = str(src)
        return out
    try:
        has_files = folder is not None and any(p.is_file() for p in folder.iterdir())
    except OSError:
        has_files = False
    if not has_files:
        out["ok"] = False
        out["missing"] = f"{playlist} (empty)"
    return out


def own_backup(folder: Path, now: Any) -> dict[str, Any] | None:
    """The newest ``displays.pup`` backup in ``vpxwiz-backup`` with another DMD position than ``now``: a position set
    by hand that a repair replaced.  ``{file, rect, at}`` or ``None``."""

    bak = folder / BACKUP_DIR
    if not bak.is_dir():
        return None
    for f in sorted(bak.glob(f"displays.pup.{BACKUP_TAG}-*"), reverse=True):
        if f.name.endswith((".none", ".added")):
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
        except (OSError, ValueError):
            continue
        entries = data.get("Displays") if isinstance(data, dict) else data
        sv = [e for e in entries or [] if isinstance(e, dict) and str(e.get("Target", "")).casefold() == "scoreview"]
        if sv:
            rect = [_num(sv[0].get(k)) or 0 for k in ("X", "Y", "W", "H")]
            if rect != now:
                m = re.search(r"(\d{8})-(\d{6})(?:-\d+)?$", f.name)
                at = f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]} {m.group(2)[:2]}:{m.group(2)[2:4]}" if m else ""
                return {"file": str(f), "rect": rect, "at": at}
    return None


def restore_own(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Put back each table's own ``displays.pup`` from its backup (the current one is backed up first)."""

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    done = []
    for r in rows:
        pack, src = Path(r["pack"]), Path(r["backup"])
        dp = _find_ci(pack, "displays.pup", want_dir=False) or pack / "displays.pup"
        folder = Path(r["ini"]).parent
        mine = src.read_bytes()  # before the backup below: it may have the same name within one second
        _backup(dp, folder / BACKUP_DIR, stamp)
        tmp = dp.with_name(dp.name + ".tmp")
        tmp.write_bytes(mine)
        tmp.replace(dp)
        rec = read_record(folder)
        rec.pop("displays.pup", None)  # not the wizard's any more: kept as set by hand
        (folder / BACKUP_DIR / RECORD).write_text(json.dumps(rec, indent=1), encoding="utf-8")
        done.append(r["table"])
    return {"done": done, "message": f"Put back the DMD position set by hand for {len(done)} table(s)." if done else "Nothing to put back."}


def read_displays(pack: Path) -> dict[str, Any]:
    """``{exists, ours, rect}``: ``ours`` when the file is the plain one the wizard writes (one ScoreView entry
    with only Target, X, Y, W, H), as opposed to one the pack's author made."""

    f = _find_ci(pack, "displays.pup", want_dir=False)
    out: dict[str, Any] = {"exists": f is not None, "ours": False, "rect": None, "path": str(f) if f else str(pack / "displays.pup")}
    if f is None:
        return out
    try:
        data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return out
    entries = data.get("Displays") if isinstance(data, dict) else data
    if not isinstance(entries, list):
        return out
    sv = [e for e in entries if isinstance(e, dict) and str(e.get("Target", "")).casefold() == "scoreview"]
    if sv:
        e = sv[0]
        out["rect"] = [_num(e.get(k)) or 0 for k in ("X", "Y", "W", "H")]
    out["ours"] = len(entries) == 1 and len(sv) == 1 and set(sv[0]) <= {"Target", "X", "Y", "W", "H"}
    return out


# --------------------------------------------------------------------------- the 10.8 position


def expected_rect(ov: Any, global_ov: Any, origin: tuple[int, int], size: tuple[int, int]) -> tuple[list[int] | None, str]:
    """The table's DMD on the DMD screen (x, y, w, h from its top left) and where it comes from."""

    src, label = (ov, "its own DmdDevice.ini section") if ov is not None and ov.left is not None and ov.top is not None else (global_ov, "DmdDevice.ini [virtualdmd]")
    if src is None or src.left is None or src.top is None:
        return None, "DmdDevice.ini has no position for it"
    w = (ov.width if ov is not None and ov.width else None) or (global_ov.width if global_ov is not None else None)
    h = (ov.height if ov is not None and ov.height else None) or (global_ov.height if global_ov is not None else None)
    if not w or not h:
        return None, "DmdDevice.ini has no size for it"
    x, y = int(src.left) - origin[0], int(src.top) - origin[1]
    sw, sh = size
    if x < 0 or y < 0 or x >= sw or y >= sh:
        return None, f"its DmdDevice.ini position ({src.left}, {src.top}) is not on the DMD screen ({origin[0]}, {origin[1]}, {sw} x {sh})"
    return [x, y, min(int(w), sw - x), min(int(h), sh - y)], label


def scoreview_screen(app_sv: dict[str, str], monitors: list[dict[str, Any]]) -> tuple[tuple[int, int], tuple[int, int]] | None:
    """The DMD screen's desktop origin and size, from VPinballX.ini [ScoreView] (ScoreViewDisplay = NAME [x, y])
    and the detected monitors."""

    m = re.search(r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*\]", app_sv.get("scoreviewdisplay", ""))
    if m is None:
        return None
    ox, oy = int(m.group(1)), int(m.group(2))
    mon = next((x for x in monitors if x.get("left") == ox and x.get("top") == oy), None)
    w = (mon or {}).get("width") or _num(app_sv.get("scoreviewfswidth")) or _num(app_sv.get("scoreviewwidth"))
    h = (mon or {}).get("height") or _num(app_sv.get("scoreviewfsheight")) or _num(app_sv.get("scoreviewheight"))
    if not w or not h:
        return None
    return (ox, oy), (int(w), int(h))


def global_priority(app_sv: dict[str, str]) -> dict[str, Any]:
    """``{pup, others, needs, set_to}``: whether the global [ScoreView] Priority.PUP must go above the others."""

    pup = _num(app_sv.get("priority.pup")) or 0
    others = {r: _num(app_sv.get(f"priority.{r}")) or 0 for r in _RENDERERS}
    top = max(others.values()) if others else 0
    return {"pup": pup, "others": others, "needs": pup <= top, "set_to": str(max(45, top + 5))}


# --------------------------------------------------------------------------- review


def review(tables: Path, plans: list[Any], per_rom: dict[str, Any], global_ov: Any, screen: tuple[tuple[int, int], tuple[int, int]] | None,
           ini_values: Callable[[Path], dict[str, dict[str, str]]], scoreview_active: Callable[[Path], tuple[bool, int | None]],
           system_pupvideos: Path | None, app_sv: dict[str, str] | None = None) -> dict[str, Any]:
    """``{fix: [...], ok: [...], other: [...], applied: [...], custom: [...]}`` for the migrated tables.

    ``fix``: tables whose pack uses the DMD screen and that need a change, each with ``issues`` and ``plan``;
    ``ok``: those already right; ``other``: tables with a pack that does not use the DMD screen, or only an
    empty PuP folder (nothing is changed for them); ``applied``: tables this repair changed (a backup exists);
    ``custom``: tables whose DMD position the user set (not the 10.8 one, not written by the wizard): kept, and
    put back to the 10.8 position only when ticked (``plan`` ``{"displays": want}``)."""

    out: dict[str, list[dict[str, Any]]] = {"fix": [], "ok": [], "other": [], "applied": [], "custom": [], "restore": []}
    app_sv = app_sv or {}
    seen: set[str] = set()
    for plan in plans:
        dest = getattr(plan, "dest_dir", None)
        if not dest:
            continue
        folder = tables / Path(dest).name
        if not folder.is_dir() or folder.name.casefold() in seen:
            continue
        seen.add(folder.name.casefold())
        names = [getattr(plan, "pup_dir", None) and Path(plan.pup_dir).name, getattr(plan, "rom", None), getattr(plan, "base_rom", None), getattr(plan, "pup_pack", None)]
        names = [str(n) for n in names if n]
        pack, empty = find_pack(folder, names)
        if pack is None:
            if empty is not None:
                out["other"].append({"table": folder.name, "why": f"pupvideos\\{empty.name} is empty (PinUP makes one for every ROM table): no PuP pack"})
            continue
        active, num = scoreview_active(pack)
        rows = screen_rows(pack)
        if not active:
            uses = sorted({_root(rows, n) for n, r in rows.items() if r[5].casefold() not in {"", "off", "musiconly"}} - {None})
            names_ = {0: "Topper", 1: "DMD", 2: "Backglass", 5: "FullDMD"}
            out["other"].append({"table": folder.name, "why": f"its PuP pack {pack.name} does not use the DMD screen"
                                 + (f" (only {', '.join(names_.get(u, f'screen {u}') for u in uses)})" if uses else "")})
            continue
        ini = _find_ci(folder, f"{plan.stem}.ini", want_dir=False) or _find_ci(folder, f"{folder.name}.ini", want_dir=False) or folder / f"{plan.stem}.ini"
        sv = ini_values(ini).get("scoreview", {}) if ini.is_file() else {}
        row: dict[str, Any] = {"table": folder.name, "stem": plan.stem, "pack": str(pack), "ini": str(ini), "screen": num, "issues": [], "plan": {}}
        # 1. full screen
        why, upd = whole_screen(sv, app_sv, screen, ini_values(ini).get("backglass", {}) if ini.is_file() else {})
        if upd:
            row["issues"].append(why)
            row["plan"]["window"] = upd
        # 2. PuP wins
        if (_num(sv.get("priority.pup")) or 0) < int(TABLE_PRIO):
            row["issues"].append(f"its .ini does not give PuP the DMD screen (Priority.PUP {sv.get('priority.pup') or 'not set'}, needs {TABLE_PRIO})")
            row["plan"]["prio"] = True
        # 3. DMD placement
        disp = read_displays(pack)
        ov = None
        for c in (getattr(plan, "rom", None), getattr(plan, "base_rom", None), getattr(plan, "pup_pack", None), plan.stem):
            if c and str(c).casefold() in per_rom:
                ov = per_rom[str(c).casefold()]
                break
        want, src = expected_rect(ov, global_ov, screen[0], screen[1]) if screen else (None, "the DMD screen's position is unknown (VPinballX.ini [ScoreView] ScoreViewDisplay)")
        row["want"], row["from"], row["have"] = want, src, disp["rect"]
        mine = own_backup(folder, disp["rect"]) if disp["rect"] and read_record(folder).get("displays.pup") == disp["rect"] else None
        if mine is not None:  # the wizard replaced a position set by hand: offer it back
            out["restore"].append({"table": folder.name, "pack": str(pack), "ini": str(ini), "now": disp["rect"], "mine": mine["rect"],
                                   "backup": mine["file"], "at": mine["at"]})
        if want is None:
            row["note"] = f"DMD position not checked: {src}"
        elif disp["rect"] != want:
            if disp["exists"] and not disp["ours"]:
                row["note"] = f"the pack's own displays.pup places the DMD at {_fmt(disp['rect'])}; {src} says {_fmt(want)}. Left as the pack's author made it (change it in F12 > PUP > Displays)"
            elif disp["rect"] and set_by_user(folder, "displays.pup", disp["rect"]):
                row["custom"] = True
                out["custom"].append({**{k: row[k] for k in ("table", "stem", "pack", "ini", "screen")}, "have": disp["rect"], "want": want, "from": src,
                                      "issues": [], "plan": {"displays": want}})
            else:
                row["issues"].append(f"DMD at {_fmt(disp['rect']) if disp['rect'] else 'no position (no displays.pup)'}; {src} says {_fmt(want)}")
                row["plan"]["displays"] = want
        # 4. the video
        bg = background_check(pack, rows, num or 5, _find_ci(system_pupvideos, pack.name, want_dir=True) if system_pupvideos else None)
        row["video"] = bg["named"]
        if not bg["ok"]:
            if bg["source"]:
                row["issues"].append(f"its FullDMD video {bg['missing']} is missing from the table's copy of the pack (it is in PinUPSystem)")
                row["plan"]["copy"] = [bg["source"], bg["dest"]]
            else:
                row["note"] = (row.get("note", "") + "; " if row.get("note") else "") + f"its background {bg['missing']} is missing, also in PinUPSystem"
        bak = folder / BACKUP_DIR
        if bak.is_dir() and any(bak.glob(f"*.{BACKUP_TAG}-*")):
            row["has_backup"] = True
            out["applied"].append(row)
        (out["fix"] if row["plan"] else out["ok"]).append(row)
    return out


def _root(rows: dict[int, list[str]], n: int) -> int | None:
    seen: set[int] = set()
    while n in rows and n not in seen:
        seen.add(n)
        tok = rows[n][7].split(",", 1)[0].strip() if rows[n][7] else ""
        if not tok.isdigit() or int(tok) == n:
            break
        n = int(tok)
    return None if n in (3, 4) else n


def _fmt(r: Any) -> str:
    return f"{r[0]}, {r[1]}, {r[2]} x {r[3]}" if r else "-"


# --------------------------------------------------------------------------- writing


def unique(p: Path) -> Path:
    """``p``, or ``p-2``, ``p-3`` ... when it exists: a backup never replaces an older one made in the same second."""

    n, q = 2, p
    while q.exists():
        q, n = p.with_name(f"{p.name}-{n}"), n + 1
    return q


def _backup(path: Path, bak: Path, stamp: str) -> None:
    if path.is_file():
        bak.mkdir(exist_ok=True)
        shutil.copy2(path, unique(bak / f"{path.name}.{BACKUP_TAG}-{stamp}"))


def apply(rows: list[dict[str, Any]], merge_ini_section: Callable[..., str], delete_key: str, render_displays: Callable[[tuple[int, int, int, int]], str]) -> dict[str, Any]:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    done: list[str] = []
    for r in rows:
        p = r["plan"]
        ini, pack = Path(r["ini"]), Path(r["pack"])
        bak = ini.parent / BACKUP_DIR
        if p.get("window") or p.get("prio"):
            if ini.is_file():
                _backup(ini, bak, stamp)
            else:
                bak.mkdir(exist_ok=True)
                (bak / f"{ini.name}.{BACKUP_TAG}-{stamp}.none").write_text(str(ini), encoding="utf-8")  # put back = delete
            text = ini.read_bytes().decode("utf-8", errors="surrogateescape") if ini.is_file() else ""
            upd = window_updates(p.get("window", {}), delete_key)
            if p.get("prio"):
                upd["Priority.PUP"] = TABLE_PRIO
            text = merge_ini_section(text, "ScoreView", upd, header_comment="PuP pack FullDMD on the whole DMD screen (VPX Migration Wizard)")
            ini.write_bytes(text.encode("utf-8", errors="surrogateescape"))
        if p.get("displays"):
            dp = _find_ci(pack, "displays.pup", want_dir=False) or pack / "displays.pup"
            if dp.is_file():
                _backup(dp, bak, stamp)
            else:
                bak.mkdir(exist_ok=True)
                (bak / f"displays.pup.{BACKUP_TAG}-{stamp}.none").write_text(str(dp), encoding="utf-8")  # put back = delete
            tmp = dp.with_name(dp.name + ".tmp")
            tmp.write_text(render_displays(tuple(p["displays"])), encoding="utf-8")  # type: ignore[arg-type]
            tmp.replace(dp)  # a new file: a hardlinked copy keeps the original
            write_record(ini.parent, "displays.pup", list(p["displays"]))
        if p.get("copy"):
            src, dst = Path(p["copy"][0]), Path(p["copy"][1])
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                try:
                    os.link(src, dst)
                except OSError:
                    shutil.copy2(src, dst)
                bak.mkdir(exist_ok=True)
                (bak / f"{dst.name}.{BACKUP_TAG}-{stamp}.added").write_text(str(dst), encoding="utf-8")
        done.append(r["table"])
    return {"done": done, "message": (f"Fixed {len(done)} table(s). Start one from VPX's menu or Popper to check the FullDMD video and the DMD's place."
                                      if done else "Nothing was changed.")}


def apply_global(app_ini: Path, set_to: str, merge_ini_section: Callable[..., str]) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(app_ini, app_ini.with_name(f"{app_ini.name}.bak-{stamp}"))
    text = app_ini.read_bytes().decode("utf-8", errors="surrogateescape")
    app_ini.write_bytes(merge_ini_section(text, "ScoreView", {"Priority.PUP": set_to}).encode("utf-8", errors="surrogateescape"))
    return f"[ScoreView] Priority.PUP = {set_to} in {app_ini.name} (backup {app_ini.name}.bak-{stamp})."


def undo(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Put back each table's .ini and displays.pup, and remove a background video the repair added, from its
    oldest repair backup (the state before the first repair)."""

    done: list[str] = []
    for r in rows:
        ini, pack = Path(r["ini"]), Path(r["pack"])
        bak = ini.parent / BACKUP_DIR
        if not bak.is_dir():
            continue
        stamps = sorted({m.group(1) for f in bak.iterdir() if (m := re.search(rf"\.{BACKUP_TAG}-(\d{{8}}-\d{{6}})", f.name))})
        if not stamps:
            continue
        first = stamps[0]
        for f in sorted(bak.iterdir()):
            m = re.search(rf"^(.*)\.{BACKUP_TAG}-(\d{{8}}-\d{{6}})(?:-\d+)?(\.none|\.added)?$", f.name)
            if not m:
                continue
            name, st, kind = m.group(1), m.group(2), m.group(3)
            if kind in (".none", ".added"):
                target = Path(f.read_text(encoding="utf-8").strip())
                if target.is_file():
                    target.unlink()
            elif st == first:
                target = ini if name.casefold() == ini.name.casefold() else (_find_ci(pack, name, want_dir=False) or pack / name)
                shutil.copy2(f, target)
            f.unlink()
        rec = read_record(ini.parent)
        if rec.pop("displays.pup", None) is not None:
            (bak / RECORD).write_text(json.dumps(rec, indent=1), encoding="utf-8")
        done.append(r["table"])
    return {"done": done, "message": f"Put back as before for {len(done)} table(s)." if done else "Nothing to put back."}


# --------------------------------------------------------------------------- self test


def self_test(core: Any) -> None:
    dmd = ((4480, 0), (1280, 720))
    app = {"scoreviewdisplay": "HETECH [4480, 0]"}
    astray = {"scoreviewdisplay": "K3A8F HDMI [2560, 0]", "scoreviewfullscreen": "0", "scoreviewwndx": "0", "scoreviewwndy": "0",
              "scoreviewwidth": "1280", "scoreviewheight": "720"}
    why, upd = whole_screen(astray, app, dmd)
    assert "another monitor (K3A8F HDMI)" in why and upd["ScoreViewDisplay"] == "\0" and upd["ScoreViewWidth"] == "1280", (why, upd)
    assert whole_screen(astray, app, dmd, {"backglassdisplay": "HETECH [4480, 0]"}) == ("", {})  # a swap, on purpose
    assert whole_screen(dict(astray, scoreviewdisplay="HETECH [4480, 0]"), app, dmd) == ("", {})
    import tempfile

    class Ov:
        def __init__(self, l, t, w, h):
            self.left, self.top, self.width, self.height = l, t, w, h

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        tables = base / "Tables"
        sysvid = base / "PinUPSystem" / "PUPVideos"

        def table(name: str, rom: str, screens: str | None, ini: str) -> Any:
            d = tables / name
            d.mkdir(parents=True)
            (d / f"{name}.vpx").write_bytes(b"x")
            (d / f"{name}.ini").write_text(ini, encoding="utf-8")
            pv = d / "pupvideos" / rom
            pv.mkdir(parents=True)
            if screens is not None:
                (pv / "screens.pup").write_text("ScreenNum,ScreenDes,PlayList,PlayFile,Loopit,Active,Priority,CustomPos\n" + screens, encoding="utf-8")

            class P:
                pass
            p = P()
            p.stem, p.rom, p.base_rom, p.pup_pack, p.pup_dir, p.dest_dir = name, rom, None, None, None, d
            return p

        bat = table("Batman", "bdk_294", "1,DMD,,,,off,0,\n2,BG,,,,ForceBack,,\n5,FullDMD,FullDMD,FullDMD_LTek.mp4,0,ForceBack,0,\n",
                    "[ScoreView]\r\nPriority.PUP = 40\r\nScoreViewWndX = 62\r\nScoreViewWndY = 388\r\nScoreViewWidth = 1151\r\nScoreViewHeight = 279\r\nScoreViewFullScreen = 0\r\n")
        (sysvid / "bdk_294" / "FullDMD").mkdir(parents=True)
        (sysvid / "bdk_294" / "FullDMD" / "FullDMD_LTek.mp4").write_bytes(b"video")
        cc = table("Cactus", "cc_13", "1,DMD,,,0,off,,\n2,Backglass,,,0,ForceBack,,\n5,Music2,,,0,off,,\n12,BGV,,,0,ForcePopBack,,\"2,10,6,78,78\"\n", "")
        bbh = table("BBH", "bbh_170", None, "")
        per_rom = {"bdk_294": Ov(4542, 388, 1151, 279)}
        g = Ov(4625, 333, 1008, 331)
        scr = scoreview_screen({"scoreviewdisplay": "HETECH [4480, 0]", "scoreviewfswidth": "1280", "scoreviewfsheight": "720"}, [{"left": 4480, "top": 0, "width": 1280, "height": 720}])
        assert scr == ((4480, 0), (1280, 720)), scr
        vals = lambda p: core.read_ini_values(p) if p.is_file() else {}
        act = lambda pk: (lambda i: (i.has_active_scoreview, i.scoreview_screen_num))(core.inspect_pup_screens(pk))
        rv = review(tables, [bat, cc, bbh], per_rom, g, scr, vals, act, sysvid)
        assert [r["table"] for r in rv["fix"]] == ["Batman"], rv
        b = rv["fix"][0]
        assert b["plan"]["displays"] == [62, 388, 1151, 279] and b["plan"]["window"] == {"ScoreViewFullScreen": "0", "ScoreViewWndX": "0", "ScoreViewWndY": "0", "ScoreViewWidth": "1280", "ScoreViewHeight": "720"}, b
        assert "prio" not in b["plan"] and b["plan"]["copy"][0].endswith("FullDMD_LTek.mp4"), b
        why = {r["table"]: r["why"] for r in rv["other"]}
        assert "does not use the DMD screen (only Backglass)" in why["Cactus"] and "empty" in why["BBH"], why
        out = apply(rv["fix"], core.merge_ini_section, core.INI_DELETE_KEY, core.render_pup_displays_json)
        assert out["done"] == ["Batman"]
        ini = (tables / "Batman" / "Batman.ini").read_text(encoding="utf-8")
        assert "ScoreViewWndX = 0" in ini and "ScoreViewWidth = 1280" in ini and "ScoreViewHeight = 720" in ini and "Priority.PUP = 40" in ini, ini
        assert read_record(tables / "Batman") == {"displays.pup": [62, 388, 1151, 279]}
        assert json.loads((tables / "Batman" / "pupvideos" / "bdk_294" / "displays.pup").read_text())["Displays"][0]["X"] == 62
        assert (tables / "Batman" / "pupvideos" / "bdk_294" / "FullDMD" / "FullDMD_LTek.mp4").read_bytes() == b"video"
        rv2 = review(tables, [bat, cc, bbh], per_rom, g, scr, vals, act, sysvid)
        assert not rv2["fix"] and [r["table"] for r in rv2["ok"]] == ["Batman"] and [r["table"] for r in rv2["applied"]] == ["Batman"], rv2
        # a pack's own displays.pup is left alone, only reported
        (tables / "Batman" / "pupvideos" / "bdk_294" / "displays.pup").write_text('{"Displays":[{"Target":"ScoreView","X":1,"Y":2,"W":30,"H":8,"Style":"Plasma"}]}', encoding="utf-8")
        rv3 = review(tables, [bat], per_rom, g, scr, vals, act, sysvid)
        assert not rv3["fix"] and "pack's own displays.pup" in rv3["ok"][0]["note"], rv3
        # a plain displays.pup the wizard did not write (the user set it): kept, listed, put back only when ticked
        (tables / "Batman" / "pupvideos" / "bdk_294" / "displays.pup").write_text('{"Displays":[{"Target":"ScoreView","X":48,"Y":441,"W":1184,"H":237}]}', encoding="utf-8")
        rv4 = review(tables, [bat], per_rom, g, scr, vals, act, sysvid)
        assert not rv4["fix"] and rv4["ok"][0].get("custom") and rv4["custom"][0]["have"] == [48, 441, 1184, 237] and rv4["custom"][0]["plan"] == {"displays": [62, 388, 1151, 279]}, rv4
        # "Use the 10.8 position" on it: the next review offers the hand-set position back, and restoring keeps it
        apply(rv4["custom"], core.merge_ini_section, core.INI_DELETE_KEY, core.render_pup_displays_json)
        rv5 = review(tables, [bat], per_rom, g, scr, vals, act, sysvid)
        assert rv5["restore"] and rv5["restore"][0]["mine"] == [48, 441, 1184, 237] and rv5["restore"][0]["now"] == [62, 388, 1151, 279], rv5
        restore_own(rv5["restore"])
        rv6 = review(tables, [bat], per_rom, g, scr, vals, act, sysvid)
        assert not rv6["restore"] and [x["have"] for x in rv6["custom"]] == [[48, 441, 1184, 237]], (rv6["fix"], rv6["custom"], rv6["ok"])
        # a whole-screen VPinballX.ini window is enough when the table's .ini has none; a DMD-sized one is not
        nop = tables / "NoLines"
        bare = table("NoLines", "nl_1", "5,FullDMD,FullDMD,v.mp4,0,ForceBack,0,\n", "[ScoreView]\r\nPriority.PUP = 40\r\n")
        (nop / "pupvideos" / "nl_1" / "FullDMD").mkdir()
        (nop / "pupvideos" / "nl_1" / "FullDMD" / "v.mp4").write_bytes(b"v")
        whole = {"scoreviewwndx": "0", "scoreviewwndy": "0", "scoreviewwidth": "1280", "scoreviewheight": "720", "scoreviewfullscreen": "0"}
        small = {"scoreviewwndx": "145", "scoreviewwndy": "333", "scoreviewwidth": "1008", "scoreviewheight": "331", "scoreviewfullscreen": "0"}
        assert not review(tables, [bare], {}, None, scr, vals, act, sysvid, whole)["fix"]
        rs = review(tables, [bare], {}, None, scr, vals, act, sysvid, small)["fix"]
        assert rs and "VPinballX.ini makes the DMD screen a window" in rs[0]["issues"][0] and rs[0]["plan"]["window"]["ScoreViewWidth"] == "1280", rs
        import shutil as _sh
        _sh.rmtree(nop)
        (tables / "Batman" / "pupvideos" / "bdk_294" / "displays.pup").write_text('{"Displays":[{"Target":"ScoreView","X":62,"Y":388,"W":1151,"H":279}]}', encoding="utf-8")
        u = undo(rv2["applied"])
        assert u["done"] == ["Batman"]
        ini = (tables / "Batman" / "Batman.ini").read_text(encoding="utf-8")
        assert "ScoreViewWndX = 62" in ini and not (tables / "Batman" / "pupvideos" / "bdk_294" / "FullDMD" / "FullDMD_LTek.mp4").exists(), ini
        assert "displays.pup" not in read_record(tables / "Batman")
        assert not (tables / "Batman" / "pupvideos" / "bdk_294" / "displays.pup").exists()  # there was none before
        gp = global_priority({"priority.pup": "10", "priority.nixie": "30", "priority.medialoop": "35"})
        assert gp["needs"] and gp["set_to"] == "45", gp
        assert not global_priority({"priority.pup": "45", "priority.nixie": "30"})["needs"]
        app = base / "VPinballX.ini"
        app.write_text("[ScoreView]\r\nPriority.PUP = 10\r\nPriority.Nixie = 30\r\n", encoding="utf-8")
        apply_global(app, "45", core.merge_ini_section)
        assert "Priority.PUP = 45" in app.read_text(encoding="utf-8") and list(base.glob("VPinballX.ini.bak-*"))
    print("vpx109_pupdmd self-test passed")
