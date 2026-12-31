#!/usr/bin/env python3
"""VPX Migration Wizard: add the 10.9 tables that Popper does not have yet (step 7).

Looks in the 10.9 Tables folder (one folder per table, ``Folder\\Name.vpx``) and in Popper's ``Games`` table, and
lists each table by what Popper knows of it:

- ``in109``      a game of the wizard's 10.9 emulator has this file: nothing to do;
- ``on108``      Popper has the table under another emulator (the 10.8 one): it is moved, not added twice (Set Tables to
                 launch with 10.9);
- ``name-taken`` the 10.9 emulator already has another game with this name: not added (choose another name in Popper);
- ``missing``    Popper has no game for it: it can be added.

Adding writes one ``Games`` row per ticked table (name and display name from the file name, the ROM name when the scan
found one), after a backup, in one transaction, checked afterwards; the backup is put back on any problem.  Nothing is
deleted.  The 10.9 emulator's Games Folder has to be the Tables folder (it is, when the wizard added the emulator).
Standard library only (Python 3.9+).
"""

from __future__ import annotations

import ntpath
import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Callable, Iterable

import vpx109_layout as lay
import vpx109_popper as pop
import vpx109_popper_move as pmove


def _norm(path: str) -> str:
    return ntpath.normcase(ntpath.normpath(str(path or ""))).rstrip("\\")


def _stem(file_name: str) -> str:
    return pmove._stem(file_name)


def table_files(tables: Path) -> list[tuple[str, str, str]]:
    """``(folder, file name, relative path)`` of every ``.vpx`` one level down in the Tables folder."""

    out: list[tuple[str, str, str]] = []
    try:
        folders = sorted((e for e in os.scandir(tables) if e.is_dir(follow_symlinks=False)), key=lambda e: e.name.casefold())
    except OSError:
        return out
    for d in folders:
        try:
            names = sorted(n for n in os.listdir(d.path) if n.casefold().endswith(".vpx"))
        except OSError:
            continue
        out += [(d.name, n, f"{d.name}\\{n}") for n in names]
    return out


def scan(db: Path, layout: lay.Vpx109Layout, roms: dict[str, str] | None = None) -> dict[str, Any]:
    """``{ok, reason, emu_id, tables: [{stem, folder, file, status, why, rom}], counts}``.  Reads only."""

    roms = roms or {}
    out: dict[str, Any] = {"ok": False, "reason": "", "emu_id": None, "tables": [], "counts": {}}
    tables = Path(layout.tables) if layout.tables else None
    if tables is None or not tables.is_dir():
        out["reason"] = "there is no 10.9 Tables folder yet"
        return out
    try:
        con = pop._open_ro(db)
    except (sqlite3.Error, OSError) as exc:
        out["reason"] = f"cannot open the Popper database ({exc})"
        return out
    try:
        emus = pmove._emulators(con)
        new = next((e for e in emus if pop._s(e.get("EmuName")).strip() == pop.EMU_NAME), None)
        if new is None:
            out["reason"] = f"the '{pop.EMU_NAME}' emulator is not in Popper yet: add it above first"
            return out
        games = con.execute("SELECT GameID, EMUID, GameName, GameFileName FROM Games").fetchall()
    except sqlite3.Error as exc:
        out["reason"] = f"cannot read Popper's database ({exc})"
        return out
    finally:
        con.close()
    new_id = new.get("EMUID")
    out["emu_id"] = new_id
    if _norm(pop._s(new.get("DirGames"))) != _norm(str(tables)):
        out["reason"] = (f"the Games Folder of '{pop.EMU_NAME}' is {pop._s(new.get('DirGames')) or '(empty)'}, not your 10.9 Tables folder "
                         f"{tables}: fix the emulator above first, or Popper would look for the tables in the wrong place")
        return out
    have = {_norm(pop._s(fn)) for _g, emu, _n, fn in games if emu == new_id}
    names = {pop._s(n).casefold() for _g, emu, n, _fn in games if emu == new_id}
    elsewhere = {_stem(pop._s(fn)).casefold() for _g, emu, _n, fn in games if emu != new_id and _stem(pop._s(fn))}
    rows: list[dict[str, Any]] = []
    for folder, name, rel in table_files(tables):
        stem = name[:-4]
        row = {"stem": stem, "folder": folder, "file": rel, "rom": roms.get(stem) or "", "status": "missing", "why": ""}
        if _norm(rel) in have:
            row["status"], row["why"] = "in109", "In Popper."
        elif stem.casefold() in elsewhere:
            row["status"], row["why"] = "on108", "Popper has it under another emulator: move it in 'Set Tables to launch with 10.9'."
        elif stem.casefold() in names:
            row["status"], row["why"] = "name-taken", "The 10.9 emulator already has another game with this name."
        else:
            row["why"] = "Not in Popper: can be added."
        rows.append(row)
    out["tables"] = rows
    out["counts"] = {s: sum(1 for r in rows if r["status"] == s) for s in ("missing", "in109", "on108", "name-taken")}
    out["ok"] = True
    return out


def add(db: Path, layout: lay.Vpx109Layout, stems: Iterable[str], roms: dict[str, str] | None = None,
        process_lister: Callable[[], set[str]] | None = None) -> dict[str, Any]:
    """Add the named ``missing`` tables as games of the 10.9 emulator."""

    plan = scan(db, layout, roms)
    if not plan["ok"]:
        raise OSError(plan["reason"])
    want = {str(s).casefold() for s in stems}
    todo = [r for r in plan["tables"] if r["status"] == "missing" and r["stem"].casefold() in want]
    if not todo:
        raise OSError("Nothing to add: tick at least one table that Popper does not have.")
    hits = pop.popper_running(process_lister)
    if hits:
        raise OSError("Close Popper first (it holds the database open): " + ", ".join(hits))
    con = sqlite3.connect(str(db), timeout=10)
    try:
        cols = {r[1]: (r[2], r[3], r[4]) for r in con.execute("PRAGMA table_info(Games)")}
        stat_cols = {r[1]: (r[2], r[3], r[4], r[5]) for r in con.execute("PRAGMA table_info(GamesStats)")}  # empty without that table
    finally:
        con.close()
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    backup = pop.backup_database(db)
    try:
        con = sqlite3.connect(str(db), isolation_level=None, timeout=10)
        try:
            con.execute("BEGIN IMMEDIATE")
            for r in todo:
                # GameName is the file name without .vpx, MediaSearch is empty (not NULL) and the game has a GamesStats row:
                # what Popper's Media Manager needs to show the media it downloads for the game
                values = {"EMUID": plan["emu_id"], "GameName": r["stem"], "GameDisplay": r["stem"], "GameFileName": r["file"],
                          "ROM": r["rom"], "Visible": 1, "DateAdded": now, "DateUpdated": now, "DateFileUpdated": now, "MediaSearch": ""}
                values = {k: v for k, v in values.items() if k in cols}
                for c, (kind, notnull, default) in cols.items():
                    if notnull and default is None and c not in values and c != "GameID":
                        values[c] = 0 if "INT" in str(kind).upper() else ""
                cur = con.execute(f"INSERT INTO Games ({', '.join(values)}) VALUES ({', '.join('?' * len(values))})", list(values.values()))
                if stat_cols and "GameID" in stat_cols:
                    sv: dict[str, Any] = {"GameID": cur.lastrowid, "NumberPlays": 0, "TimePlayedSecs": 0}
                    sv = {k: v for k, v in sv.items() if k in stat_cols}
                    for c, (kind, notnull, default, pk) in stat_cols.items():
                        if notnull and default is None and c not in sv and not pk:
                            sv[c] = 0 if "INT" in str(kind).upper() else ""
                    con.execute(f"INSERT INTO GamesStats ({', '.join(sv)}) VALUES ({', '.join('?' * len(sv))})", list(sv.values()))
            con.execute("COMMIT")
        except BaseException:
            try:
                con.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            con.close()
        problem = _verify(db, plan["emu_id"], todo)
    except (sqlite3.Error, OSError) as exc:
        problem = f"write failed: {exc}"
    if problem:
        pop._copy_over(backup, db)
        raise OSError(f"{problem}. The backup {backup.name} was put back; nothing is changed.")
    return {"added": [r["stem"] for r in todo], "backup": str(backup),
            "message": f"{len(todo)} table(s) added to Popper ({pop.EMU_NAME}). Backup: {backup.name}. Do not run Scan for new games on that emulator."}


def _verify(db: Path, emu_id: Any, todo: list[dict[str, Any]]) -> str:
    con = pop._open_ro(db)
    try:
        res = con.execute("PRAGMA integrity_check").fetchone()
        if not res or str(res[0]).casefold() != "ok":
            return "the database did not pass the integrity check after writing"
        for r in todo:
            row = con.execute("SELECT GameID FROM Games WHERE EMUID = ? AND GameFileName = ?", (emu_id, r["file"])).fetchone()
            if row is None:
                return f"{r['stem']} was not written as planned"
            try:
                has_stats = con.execute("SELECT 1 FROM GamesStats WHERE GameID = ?", (row[0],)).fetchone() is not None
            except sqlite3.Error:
                has_stats = True  # no such table in this Popper
            if not has_stats:
                return f"{r['stem']} has no GamesStats row"
    except sqlite3.Error as exc:
        return f"cannot re-read the database ({exc})"
    finally:
        con.close()
    return ""


def self_test() -> None:
    import tempfile

    never: Callable[[], set[str]] = lambda: set()  # noqa: E731
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        layout = lay.layout_from_values(str(base / "VPinballX"), "")
        tables = Path(layout.tables)
        for stem in ("Have (X 2020)", "Old (Y 2019)", "New One (Z 2021)", "Taken (W 2018)"):
            (tables / stem).mkdir(parents=True)
            (tables / stem / f"{stem}.vpx").write_bytes(b"V")
        db = base / "PUPDatabase.db"
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT, DirGames TEXT, Description TEXT)")
        con.execute("INSERT INTO Emulators VALUES (1, 'Visual Pinball X', 'C:\\\\VP108\\\\Tables', '')")
        con.execute("CREATE TABLE Games (GameID INTEGER PRIMARY KEY, EMUID INTEGER, GameName TEXT, GameDisplay TEXT, GameFileName TEXT, ROM TEXT, "
                    "Visible INTEGER, DateAdded TEXT, DateUpdated TEXT, Extra TEXT NOT NULL, MediaSearch TEXT, DateFileUpdated TEXT)")
        con.execute("CREATE TABLE GamesStats (UniqueID INTEGER PRIMARY KEY, GameID INTEGER NOT NULL, LastPlayed TEXT, NumberPlays INTEGER, TimePlayedSecs INTEGER)")
        con.executemany("INSERT INTO Games VALUES (?, ?, ?, ?, ?, ?, 1, '', '', '', NULL, '')", [
            (10, 7, "Have", "Have", "Have (X 2020)\\Have (X 2020).vpx", ""),
            (11, 1, "Old", "Old", "Old (Y 2019).vpx", ""),
            (12, 7, "Taken (W 2018)", "x", "Elsewhere\\x.vpx", "")])
        con.execute("INSERT INTO Emulators VALUES (7, ?, ?, ?)", (pop.EMU_NAME, str(tables), pop.MARKER_NOTE))
        con.commit()
        con.close()
        p = scan(db, layout, {"New One (Z 2021)": "newone_1"})
        st = {r["stem"]: r["status"] for r in p["tables"]}
        assert p["ok"] and st == {"Have (X 2020)": "in109", "Old (Y 2019)": "on108", "New One (Z 2021)": "missing", "Taken (W 2018)": "name-taken"}, (p, st)
        assert p["counts"]["missing"] == 1 and next(r for r in p["tables"] if r["stem"] == "New One (Z 2021)")["rom"] == "newone_1"
        # the emulator's games folder is somewhere else: nothing is offered
        con = sqlite3.connect(db)
        con.execute("UPDATE Emulators SET DirGames = 'D:\\\\Elsewhere' WHERE EMUID = 7")
        con.commit()
        bad = scan(db, layout)
        assert not bad["ok"] and "not your 10.9 Tables folder" in bad["reason"], bad
        con.execute("UPDATE Emulators SET DirGames = ? WHERE EMUID = 7", (str(tables),))
        con.commit()
        con.close()
        try:
            add(db, layout, ["Have (X 2020)"], process_lister=never)
            raise AssertionError("a table Popper has was added again")
        except OSError as exc:
            assert "Nothing to add" in str(exc), exc
        try:
            add(db, layout, ["New One (Z 2021)"], process_lister=lambda: {"pinuppopper.exe"})
            raise AssertionError("added while Popper runs")
        except OSError as exc:
            assert "Close Popper first" in str(exc), exc
        res = add(db, layout, ["New One (Z 2021)", "Old (Y 2019)"], {"New One (Z 2021)": "newone_1"}, process_lister=never)
        assert res["added"] == ["New One (Z 2021)"] and Path(res["backup"]).is_file(), res
        con = sqlite3.connect(db)
        row = con.execute("SELECT EMUID, GameName, GameFileName, ROM, Visible FROM Games WHERE GameName = 'New One (Z 2021)'").fetchone()
        n_old = con.execute("SELECT COUNT(*) FROM Games WHERE GameName = 'Old'").fetchone()[0]
        con.close()
        assert row == (7, "New One (Z 2021)", "New One (Z 2021)\\New One (Z 2021).vpx", "newone_1", 1) and n_old == 1, row
        con = sqlite3.connect(db)
        ms, dfu, stats = con.execute("SELECT g.MediaSearch, g.DateFileUpdated, (SELECT COUNT(*) FROM GamesStats s WHERE s.GameID = g.GameID) "
                                     "FROM Games g WHERE g.GameName = 'New One (Z 2021)'").fetchone()
        con.close()
        assert ms == "" and dfu and stats == 1, (ms, dfu, stats)  # empty (not NULL) MediaSearch, a date, one GamesStats row
        assert scan(db, layout)["counts"]["missing"] == 0
    print("  popper-add self-test passed")
