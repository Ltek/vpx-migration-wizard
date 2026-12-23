"""PinUP Popper: move games between the 10.8 emulator and the wizard's 10.9 emulator.

A game moves by changing two fields of its ``Games`` row: ``EMUID`` (which emulator, and so which
launch script, starts it) and ``GameFileName`` (relative to that emulator's Games Folder: the flat
``Table.vpx`` for 10.8, ``Table\\Table.vpx`` for 10.9's one-folder-per-table layout).  The game ID
stays, so its media (found by game name in the shared media folder), playlists, favorites and play
counts all follow it.  Moving back restores both fields.  Nothing is deleted.

Playlists built from a query on the 10.8 emulator (``... where EMUID=1 ...``) would lose the moved
games, so the first move widens them to both emulators (``(EMUID=1 OR EMUID=7)``), the change
nailbuster suggests for running 10.8 and 10.9 side by side.  Moving every game back restores them.

Also here: the ``PinUpMenu.exe`` version check (Popper only sees VPX 10.9's keys from v2.0.0.24).
"""

from __future__ import annotations

import re
import sqlite3
import struct
from pathlib import Path
from typing import Any, Callable

import vpx109_layout as lay
import vpx109_popper as pop

MIN_PINUPMENU = (2, 0, 0, 24)
RC_BUILD = 7447  # VPX 10.9.0 Release Candidate: the raw keyboard input mode was removed (keyboard hooks work again)
PINUPMENU_UPDATE = "https://nailbuster.com/pinupdates/PinUpMenu_v2_24.zip"
NAILBUSTER_PAGE = "https://www.nailbuster.com/wikipinup/doku.php?id=vpinball109"


# --------------------------------------------------------------------------- PinUpMenu.exe version


def exe_version(path: Path) -> tuple[int, int, int, int] | None:
    """The file version of a Windows exe from its VS_FIXEDFILEINFO (works on any OS), or None."""

    try:
        data = path.read_bytes()
    except OSError:
        return None
    i = data.find(b"\xbd\x04\xef\xfe")  # VS_FIXEDFILEINFO.dwSignature
    if i < 0 or i + 16 > len(data):
        return None
    _sig, _struc, ms, ls = struct.unpack_from("<4I", data, i)
    return (ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF)


def keys_check(popper_db: str, settings_ini: Path | None, vpx_build: int | None = None) -> dict[str, Any]:
    """Can Popper see key presses while VPX 10.9 runs?  ``{ok, version, exe, raw_keyboard_off, why, recommended, vpx_build}``.

    VPX 10.9 before build 7447 reads the keyboard at a low level; PinUpMenu.exe before v2.0.0.24 then
    misses keys (Popper does not come back after a table), and ``RawKeyboard = 0`` in [Input] is the other
    way out.  Build 7447 (the Release Candidate) removed that mode, so the update is only recommended there
    (``recommended``), and ``RawKeyboard`` no longer exists.
    """

    exe = Path(popper_db).parent / "PinUpMenu.exe" if popper_db else None
    ver = exe_version(exe) if exe is not None and exe.is_file() else None
    raw_off = False
    if settings_ini is not None and settings_ini.is_file():
        section = ""
        for raw in settings_ini.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.strip()
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].casefold()
            elif section == "input" and "=" in line:
                k, v = line.split("=", 1)
                if k.strip().casefold() == "rawkeyboard":
                    raw_off = v.strip() == "0"
    vtext = ".".join(str(x) for x in ver) if ver else ""
    new_vpx = vpx_build is not None and vpx_build >= RC_BUILD
    if new_vpx:
        up = ver is not None and ver >= MIN_PINUPMENU
        why = (f"VPX 10.9 build {vpx_build} no longer reads the keyboard at a low level, so Popper sees the keys"
               + (f" (PinUpMenu.exe v{vtext})." if up else ". Updating PinUpMenu.exe to v2.0.0.24 is still recommended"
                  + (f" (installed: v{vtext})." if vtext else ".")))
        return {"ok": True, "recommended": not up, "version": vtext, "exe": str(exe or ""), "raw_keyboard_off": raw_off,
                "why": why, "vpx_build": vpx_build, "update_url": PINUPMENU_UPDATE, "page": NAILBUSTER_PAGE}
    if ver is not None and ver >= MIN_PINUPMENU:
        ok, why = True, f"PinUpMenu.exe is v{vtext}."
    elif raw_off:
        ok, why = True, "RawKeyboard = 0 is set in VPinballX.ini, so VPX 10.9 leaves the keyboard to Popper."
    elif ver is not None:
        ok, why = False, f"PinUpMenu.exe is v{vtext}; v2.0.0.24 or later is needed for VPX 10.9's keys."
    else:
        ok, why = False, "The wizard could not read PinUpMenu.exe's version" + ("" if exe is None or exe.is_file() else f" ({exe} not found)") + "."
    return {"ok": ok, "recommended": False, "version": vtext, "exe": str(exe or ""), "raw_keyboard_off": raw_off, "why": why,
            "vpx_build": vpx_build, "update_url": PINUPMENU_UPDATE, "page": NAILBUSTER_PAGE}


# --------------------------------------------------------------------------- plan


def _emulators(con: sqlite3.Connection) -> list[dict[str, Any]]:
    cur = con.execute("SELECT * FROM Emulators ORDER BY EMUID")
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _stem(file_name: str) -> str:
    base = re.split(r"[\\/]", str(file_name or "").strip())[-1]
    return base[:-4] if base.casefold().endswith(".vpx") else ""


def emulator_ids(con: sqlite3.Connection) -> tuple[int | None, int | None]:
    """``(10.8 emulator EMUID, 10.9 emulator EMUID)`` in this database (None when missing)."""

    rows = _emulators(con)
    old = pop._find_template(rows, list(rows[0]) if rows else [])
    new = next((r for r in rows if pop._s(r.get("EmuName")).strip() == pop.EMU_NAME), None)
    return (old.get("EMUID") if old else None), (new.get("EMUID") if new else None)


def move_plan(db: Path, layout: lay.Vpx109Layout, originals: dict[str, str] | None = None) -> dict[str, Any]:
    """Every game of the 10.8 and 10.9 emulators, and whether it can move.

    Each game: ``{id, display, name, file, on, status, why, file_109, file_108}``.  ``on`` is
    ``"10.8"`` or ``"10.9"``.  ``status``: ``ready`` (its table is in 10.9: it can move), ``on109``,
    ``altexe`` (has an Alt Launch EXE for an older VPX: it stays on 10.8), ``missing`` (no 10.9
    folder for it yet) or ``other`` (a file the wizard does not handle).
    """

    originals = originals or {}
    out: dict[str, Any] = {"ok": False, "games": [], "old_id": None, "new_id": None, "reason": "", "playlists": []}
    try:
        con = pop._open_ro(db)
    except (sqlite3.Error, OSError) as exc:
        out["reason"] = f"cannot open the Popper database ({exc})"
        return out
    try:
        old_id, new_id = emulator_ids(con)
        out["old_id"], out["new_id"] = old_id, new_id
        if old_id is None:
            out["reason"] = "no Visual Pinball X (10.8) emulator was found"
            return out
        if new_id is None:
            out["reason"] = f"the '{pop.EMU_NAME}' emulator is not in Popper yet: add it above first"
            return out
        cur = con.execute("SELECT GameID, EMUID, GameName, GameDisplay, GameFileName, ALTEXE FROM Games WHERE EMUID IN (?, ?)",
                          (old_id, new_id))
        rows = cur.fetchall()
        pls = con.execute("SELECT PlayListID, PlayName, PlayListSQL FROM PlayLists").fetchall()
    except sqlite3.Error as exc:
        out["reason"] = f"cannot read the Games table ({exc})"
        return out
    finally:
        con.close()
    tables = Path(layout.tables) if layout.tables else None
    games = []
    for gid, emu, name, display, fname, altexe in rows:
        fname = pop._s(fname)
        g: dict[str, Any] = {"id": gid, "name": pop._s(name), "display": pop._s(display) or pop._s(name), "file": fname,
                             "alt_exe": pop._s(altexe).strip(), "on": "10.9" if emu == new_id else "10.8"}
        stem = _stem(fname)
        if emu == new_id:
            g["status"], g["why"] = "on109", "Plays in 10.9."
            g["file_108"] = originals.get(str(gid)) or (f"{stem}.vpx" if stem else "")
        elif g["alt_exe"]:
            g["status"], g["why"] = "altexe", f"Has an Alt Launch EXE ({g['alt_exe']}) for an older VPX: it stays on 10.8."
        elif not stem or re.search(r"[\\/]", fname):
            g["status"], g["why"] = "other", "Not a plain .vpx file name in the 10.8 Tables folder."
        elif tables is not None and (tables / stem / f"{stem}.vpx").is_file():
            g["status"], g["why"], g["file_109"] = "ready", "In 10.9: can move.", f"{stem}\\{stem}.vpx"
        else:
            g["status"], g["why"] = "missing", f"Not in 10.9 yet (no {stem}\\{stem}.vpx in the 10.9 Tables folder): migrate it first."
        games.append(g)
    games.sort(key=lambda g: g["display"].casefold())
    out["games"] = games
    out["playlists"] = [{"id": pid, "name": pop._s(pn), "sql": pop._s(sql), "new_sql": widen_sql(pop._s(sql), old_id, new_id)}
                        for pid, pn, sql in pls if widen_sql(pop._s(sql), old_id, new_id) != pop._s(sql)]
    out["ok"] = True
    out["counts"] = {s: sum(1 for g in games if g["status"] == s) for s in ("ready", "on109", "altexe", "missing", "other")}
    return out


def widen_sql(sql: str, old_id: Any, new_id: Any) -> str:
    """``... EMUID=1 ...`` -> ``... (EMUID=1 OR EMUID=7) ...``; unchanged when it already names the 10.9 one."""

    if not sql or re.search(rf"\bEMUID\s*=\s*{new_id}\b", sql, re.I):
        return sql
    return re.sub(rf"\bEMUID\s*=\s*{old_id}\b", f"(EMUID={old_id} OR EMUID={new_id})", sql, count=1, flags=re.I)


# --------------------------------------------------------------------------- apply


def apply_move(
    db: Path,
    layout: lay.Vpx109Layout,
    to_109: list[int],
    to_108: list[int],
    *,
    originals: dict[str, str] | None = None,
    saved_playlists: dict[str, str] | None = None,
    process_lister: Callable[[], set[str]] | None = None,
) -> dict[str, Any]:
    """Move the games: ``to_109`` from the 10.8 emulator, ``to_108`` back.  Backup first, one transaction,
    checked afterwards; the backup is put back on any problem.

    Returns ``{backup, moved_109, moved_108, originals, playlists_changed, playlists_saved, message}``:
    ``originals`` (game id -> 10.8 file name) and ``playlists_saved`` (playlist id -> its query before the
    first move) are for the caller to keep, so a later move back is exact.
    """

    originals = dict(originals or {})
    saved_playlists = dict(saved_playlists or {})
    plan = move_plan(db, layout, originals)
    if not plan["ok"]:
        raise OSError(plan["reason"])
    by_id = {g["id"]: g for g in plan["games"]}
    go = [by_id[i] for i in to_109 if i in by_id and by_id[i]["status"] == "ready"]
    back = [by_id[i] for i in to_108 if i in by_id and by_id[i]["status"] == "on109" and by_id[i].get("file_108")]
    skipped = [i for i in list(to_109) + list(to_108) if i not in {g["id"] for g in go + back}]
    if not go and not back:
        raise OSError("Nothing to move" + (f" ({len(skipped)} picked game(s) cannot move in that direction)" if skipped else "") + ".")
    hits = pop.popper_running(process_lister)
    if hits:
        raise OSError("Close Popper first (it holds the database open): " + ", ".join(hits))
    old_id, new_id = plan["old_id"], plan["new_id"]
    still_109 = plan["counts"]["on109"] + len(go) - len(back)
    pl_changes: list[tuple[int, str]] = []
    if go:  # games will be on the 10.9 emulator: playlists on the 10.8 one must include it
        for p in plan["playlists"]:
            saved_playlists.setdefault(str(p["id"]), p["sql"])
            pl_changes.append((p["id"], p["new_sql"]))
    elif still_109 == 0:  # every game is back on 10.8: put the queries back as they were
        for pid, sql in saved_playlists.items():
            pl_changes.append((int(pid), sql))
    backup = pop.backup_database(db)
    try:
        con = sqlite3.connect(str(db), isolation_level=None, timeout=10)
        try:
            con.execute("BEGIN IMMEDIATE")
            for g in go:
                originals[str(g["id"])] = g["file"]
                con.execute("UPDATE Games SET EMUID = ?, GameFileName = ? WHERE GameID = ? AND EMUID = ?",
                            (new_id, g["file_109"], g["id"], old_id))
            for g in back:
                con.execute("UPDATE Games SET EMUID = ?, GameFileName = ? WHERE GameID = ? AND EMUID = ?",
                            (old_id, g["file_108"], g["id"], new_id))
            for pid, sql in pl_changes:
                con.execute("UPDATE PlayLists SET PlayListSQL = ? WHERE PlayListID = ?", (sql, pid))
            con.execute("COMMIT")
        except BaseException:
            try:
                con.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            con.close()
        problem = _verify(db, go, back, new_id, old_id, pl_changes)
    except (sqlite3.Error, OSError) as exc:
        problem = f"write failed: {exc}"
    if problem:
        pop._copy_over(backup, db)
        raise OSError(f"{problem}. The backup {backup.name} was put back; nothing is changed.")
    for g in back:
        originals.pop(str(g["id"]), None)
    if still_109 == 0:
        saved_playlists = {}
    parts = []
    if go:
        parts.append(f"{len(go)} table(s) now play in 10.9")
    if back:
        parts.append(f"{len(back)} moved back to 10.8")
    if pl_changes:
        parts.append(f"{len(pl_changes)} playlist(s) updated")
    return {
        "backup": str(backup), "moved_109": [g["id"] for g in go], "moved_108": [g["id"] for g in back], "skipped": skipped,
        "originals": originals, "playlists_saved": saved_playlists, "playlists_changed": [p for p, _s in pl_changes],
        "message": "; ".join(parts) + f". Backup: {backup.name}. Do not run Scan for new games on the 10.9 emulator: the tables are already in it.",
    }


def _verify(db: Path, go: list[dict[str, Any]], back: list[dict[str, Any]], new_id: Any, old_id: Any,
            pls: list[tuple[int, str]]) -> str:
    con = pop._open_ro(db)
    try:
        res = con.execute("PRAGMA integrity_check").fetchone()
        if not res or str(res[0]).casefold() != "ok":
            return "the database did not pass the integrity check after writing"
        for g, emu, name in [(g, new_id, g["file_109"]) for g in go] + [(g, old_id, g["file_108"]) for g in back]:
            row = con.execute("SELECT EMUID, GameFileName FROM Games WHERE GameID = ?", (g["id"],)).fetchone()
            if row is None or row[0] != emu or pop._s(row[1]) != name:
                return f"game {g['display']} was not written as planned"
        for pid, sql in pls:
            row = con.execute("SELECT PlayListSQL FROM PlayLists WHERE PlayListID = ?", (pid,)).fetchone()
            if row is None or pop._s(row[0]) != sql:
                return f"playlist {pid} was not written as planned"
    except sqlite3.Error as exc:
        return f"cannot re-read the database ({exc})"
    finally:
        con.close()
    return ""


# --------------------------------------------------------------------------- self test


def self_test() -> None:
    import tempfile

    never: Callable[[], set[str]] = lambda: set()  # noqa: E731
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        layout = lay.layout_from_values(str(base / "VPinballX"), "")
        tables = Path(layout.tables)
        for stem in ("KISS (Stern 2015)", "Matrix (Original 2026)"):
            (tables / stem).mkdir(parents=True)
            (tables / stem / f"{stem}.vpx").write_bytes(b"V")
        db = base / "PUPDatabase.db"
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT, DirGames TEXT, Description TEXT)")
        con.execute("INSERT INTO Emulators VALUES (1, 'Visual Pinball X', 'C:\\\\VP108\\\\Tables', '')")
        con.execute("INSERT INTO Emulators VALUES (3, 'Pinball FX3', 'C:\\\\FX3', '')")
        con.execute("CREATE TABLE Games (GameID INTEGER PRIMARY KEY, EMUID INTEGER, GameName TEXT, GameDisplay TEXT, GameFileName TEXT, ALTEXE TEXT)")
        con.executemany("INSERT INTO Games VALUES (?, ?, ?, ?, ?, ?)", [
            (10, 1, "KISS", "KISS (Stern 2015)", "KISS (Stern 2015).vpx", None),
            (11, 1, "Matrix", "Matrix (Original 2026)", "Matrix (Original 2026).vpx", "VPinballXgl.exe"),
            (12, 1, "Gone", "Gone (Bally 1990)", "Gone (Bally 1990).vpx", ""),
            (13, 3, "FX", "FX table", "fx.pxp", None),
        ])
        con.execute("CREATE TABLE PlayLists (PlayListID INTEGER PRIMARY KEY, PlayName TEXT, PlayListSQL TEXT)")
        con.executemany("INSERT INTO PlayLists VALUES (?, ?, ?)", [
            (26, "Visual Pinball X", "Select * from Games where EMUID=1 AND visible=1 Order BY GameDisplay"),
            (28, "Pinball FX3", "Select * from Games where EMUID=3 AND visible=1"),
            (30, "Favorites", ""),
        ])
        con.commit()
        con.close()
        # no 10.9 emulator yet
        p0 = move_plan(db, layout)
        assert not p0["ok"] and "not in Popper yet" in p0["reason"], p0
        con = sqlite3.connect(db)
        con.execute("INSERT INTO Emulators VALUES (7, ?, ?, ?)", (pop.EMU_NAME, str(tables), pop.MARKER_NOTE))
        con.commit()
        con.close()
        p = move_plan(db, layout)
        st = {g["id"]: g["status"] for g in p["games"]}
        assert p["ok"] and (p["old_id"], p["new_id"]) == (1, 7) and st == {10: "ready", 11: "altexe", 12: "missing"}, (p, st)
        assert [x["id"] for x in p["playlists"]] == [26] and p["playlists"][0]["new_sql"].startswith("Select * from Games where (EMUID=1 OR EMUID=7) AND")
        assert widen_sql("x where EMUID=1 OR EMUID=7", 1, 7) == "x where EMUID=1 OR EMUID=7" and widen_sql("EMUID=10", 1, 7) == "EMUID=10"
        snap = db.read_bytes()
        try:
            apply_move(db, layout, [10], [], process_lister=lambda: {"pinupmenu.exe"})
            raise AssertionError("must refuse while Popper runs")
        except OSError as exc:
            assert "Close Popper" in str(exc) and db.read_bytes() == snap
        try:
            apply_move(db, layout, [11, 12], [], process_lister=never)
            raise AssertionError("an Alt Launch EXE game or a missing table must not move")
        except OSError as exc:
            assert "Nothing to move" in str(exc) and db.read_bytes() == snap
        r = apply_move(db, layout, [10, 11], [], process_lister=never)
        assert r["moved_109"] == [10] and r["skipped"] == [11] and Path(r["backup"]).is_file() and r["playlists_changed"] == [26], r
        con = sqlite3.connect(db)
        assert con.execute("SELECT EMUID, GameFileName FROM Games WHERE GameID=10").fetchone() == (7, "KISS (Stern 2015)\\KISS (Stern 2015).vpx")
        assert con.execute("SELECT EMUID, GameFileName, ALTEXE FROM Games WHERE GameID=11").fetchone() == (1, "Matrix (Original 2026).vpx", "VPinballXgl.exe")
        assert con.execute("SELECT EMUID FROM Games WHERE GameID=13").fetchone() == (3,), "other emulators untouched"
        assert "(EMUID=1 OR EMUID=7)" in con.execute("SELECT PlayListSQL FROM PlayLists WHERE PlayListID=26").fetchone()[0]
        assert con.execute("SELECT PlayListSQL FROM PlayLists WHERE PlayListID=28").fetchone()[0].endswith("EMUID=3 AND visible=1")
        con.close()
        p2 = move_plan(db, layout, r["originals"])
        g10 = next(g for g in p2["games"] if g["id"] == 10)
        assert g10["status"] == "on109" and g10["file_108"] == "KISS (Stern 2015).vpx" and not p2["playlists"]
        # moving back every game restores the file names and the playlist query
        b = apply_move(db, layout, [], [10], originals=r["originals"], saved_playlists=r["playlists_saved"], process_lister=never)
        assert b["moved_108"] == [10] and b["originals"] == {} and b["playlists_saved"] == {}, b
        con = sqlite3.connect(db)
        assert con.execute("SELECT EMUID, GameFileName FROM Games WHERE GameID=10").fetchone() == (1, "KISS (Stern 2015).vpx")
        assert con.execute("SELECT PlayListSQL FROM PlayLists WHERE PlayListID=26").fetchone()[0] == "Select * from Games where EMUID=1 AND visible=1 Order BY GameDisplay"
        con.close()
        # without the saved names (lost progress file) the 10.8 name comes from the 10.9 one
        apply_move(db, layout, [10], [], process_lister=never)
        assert move_plan(db, layout)["games"][1]["file_108"] in ("", "KISS (Stern 2015).vpx")
        assert next(g for g in move_plan(db, layout)["games"] if g["id"] == 10)["file_108"] == "KISS (Stern 2015).vpx"
        # PinUpMenu.exe version, read from its version resource
        exe = base / "PinUpMenu.exe"
        exe.write_bytes(b"MZ" + b"\0" * 64 + struct.pack("<4I", 0xFEEF04BD, 0x10000, (2 << 16) | 0, (0 << 16) | 22) + b"\0" * 16)
        assert exe_version(exe) == (2, 0, 0, 22)
        ini = base / "VPinballX.ini"
        ini.write_text("[Input]\nRawKeyboard = \n", encoding="utf-8")
        k = keys_check(str(db), ini)
        assert not k["ok"] and k["version"] == "2.0.0.22" and "2.0.0.24" in k["why"], k
        ini.write_text("[Input]\nRawKeyboard = 0\n", encoding="utf-8")
        assert keys_check(str(db), ini)["ok"]
        exe.write_bytes(b"MZ" + struct.pack("<4I", 0xFEEF04BD, 0x10000, 2 << 16, 24))
        assert keys_check(str(db), None)["ok"]
        assert not keys_check(str(base / "none" / "PUPDatabase.db"), None)["ok"]
        exe.write_bytes(b"MZ" + struct.pack("<4I", 0xFEEF04BD, 0x10000, 2 << 16, 22))
        k2 = keys_check(str(db), None, 7447)
        assert k2["ok"] and k2["recommended"] and "7447" in k2["why"], k2  # the Release Candidate: only recommended
        assert not keys_check(str(db), None, 7328)["ok"]
    print("vpx109_popper_move self-test passed")


if __name__ == "__main__":
    self_test()
