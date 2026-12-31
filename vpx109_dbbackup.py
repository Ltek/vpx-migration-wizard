#!/usr/bin/env python3
"""VPX Migration Wizard: backups of Popper's ``PUPDatabase.db`` in one folder.

Every write to the database makes a backup first.  They go to ``<Popper folder>\\_vpx109_db_backups\\`` (not beside the
database, where each write used to leave one more ``PUPDatabase.db.bak-<stamp>``), and:

- a backup is not made again while the newest one is the same file (the database is unchanged): that one is used;
- the 10 newest are kept, and the newest of each day for the last 14 days; older ones are removed;
- backups an older wizard left beside the database are moved into the folder once.

A backup is checked (``PRAGMA integrity_check``) before it counts.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
import time
from datetime import datetime
from pathlib import Path

DIRNAME = "_vpx109_db_backups"
KEEP_NEWEST = 10
KEEP_DAYS = 14
SIDES = ("-wal", "-shm")


def folder(db: Path) -> Path:
    return db.parent / DIRNAME


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_side(p: Path) -> bool:
    return p.name.endswith(SIDES)


def listing(db: Path) -> list[Path]:
    """The backups of this database, newest first (the ``-wal`` / ``-shm`` copies are not listed)."""

    d = folder(db)
    if not d.is_dir():
        return []
    found = [p for p in d.iterdir() if p.is_file() and p.name.startswith(db.name + ".bak-") and not _is_side(p)]
    return sorted(found, key=lambda p: (p.stat().st_mtime, p.name), reverse=True)


def _remove(p: Path) -> None:
    p.unlink(missing_ok=True)
    for s in SIDES:
        Path(str(p) + s).unlink(missing_ok=True)


def tidy_legacy(db: Path) -> int:
    """Move the ``.bak-`` and ``.before-restore-`` files an older wizard left beside the database into the folder."""

    moved = 0
    d = folder(db)
    for p in list(db.parent.iterdir()):
        if not p.is_file() or not (p.name.startswith(db.name + ".bak-") or p.name.startswith(db.name + ".before-restore-")):
            continue
        d.mkdir(exist_ok=True)
        dest = d / p.name
        if dest.exists():
            continue
        try:
            os.replace(p, dest)
            moved += 1
        except OSError:
            continue
    return moved


def retain(db: Path, keep: Path | None = None, now: float | None = None) -> list[Path]:
    """Remove the backups beyond the rule (never ``keep``); returns what was removed."""

    now = time.time() if now is None else now
    files = listing(db)
    keepers = set(files[:KEEP_NEWEST])
    seen_days: set[str] = set()
    for p in files[KEEP_NEWEST:]:
        age_days = (now - p.stat().st_mtime) / 86400
        day = datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d")
        if age_days <= KEEP_DAYS and day not in seen_days:
            seen_days.add(day)
            keepers.add(p)
    for p in files[:KEEP_NEWEST]:
        seen_days.add(datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d"))
    gone = [p for p in files if p not in keepers and p != keep]
    for p in gone:
        _remove(p)
    return gone


def _check(bak: Path) -> None:
    con = sqlite3.connect(bak.as_uri() + "?mode=ro", uri=True)
    try:
        res = con.execute("PRAGMA integrity_check").fetchone()
        if not res or str(res[0]).casefold() != "ok":
            raise OSError(f"the backup {bak.name} did not pass the integrity check; nothing was changed")
        con.execute("SELECT COUNT(*) FROM Emulators").fetchone()
    except sqlite3.Error as exc:
        raise OSError(f"the backup {bak.name} cannot be read ({exc}); nothing was changed") from exc
    finally:
        con.close()


def backup(db: Path) -> Path:
    """A checked backup of ``db`` in the backup folder: the newest one when the database has not changed since."""

    tidy_legacy(db)
    d = folder(db)
    d.mkdir(exist_ok=True)
    wal = Path(str(db) + "-wal")
    busy = wal.is_file() and wal.stat().st_size > 0  # changes still in the log: the main file alone is not the whole state
    newest = next(iter(listing(db)), None)
    if newest is not None and not busy and not any(Path(str(newest) + s).is_file() for s in SIDES):
        try:
            if newest.stat().st_size == db.stat().st_size and _sha(newest) == _sha(db):
                os.utime(newest, None)  # it is the newest backup still, and counts as made now
                return newest
        except OSError:
            pass
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = d / f"{db.name}.bak-{stamp}"
    n = 2
    while bak.exists():
        bak = d / f"{db.name}.bak-{stamp}-{n}"
        n += 1
    shutil.copy2(db, bak)
    for s in SIDES:
        side = Path(str(db) + s)
        if side.is_file():
            shutil.copy2(side, Path(str(bak) + s))
    try:
        _check(bak)
    except OSError:
        _remove(bak)
        raise
    retain(db, keep=bak)
    return bak


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        db = base / "PUPDatabase.db"
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE Emulators (EMUID INTEGER PRIMARY KEY, EmuName TEXT)")
        con.execute("INSERT INTO Emulators VALUES (1, 'a')")
        con.commit()
        con.close()
        # an older wizard's backup beside the database moves into the folder
        old = base / "PUPDatabase.db.bak-20250101-000000"
        shutil.copy2(db, old)
        first = backup(db)
        assert first.parent == folder(db) and first.is_file() and not old.exists() and (folder(db) / old.name).is_file()
        # the database did not change: the same backup comes back and no new file is made
        n = len(list(folder(db).iterdir()))
        assert backup(db) == first and len(list(folder(db).iterdir())) == n
        # it changed: a new one
        con = sqlite3.connect(db)
        con.execute("INSERT INTO Emulators VALUES (2, 'b')")
        con.commit()
        con.close()
        second = backup(db)
        assert second != first and second.is_file()
        # retention: many old backups, the newest 10 and one per recent day stay, the rest go; the new one is never removed
        now = time.time()
        for i in range(30):
            p = folder(db) / f"PUPDatabase.db.bak-2024{i:04d}-000000"
            shutil.copy2(db, p)
            t = now - (i + 1) * 3 * 3600 - (40 * 86400 if i > 20 else 0)
            os.utime(p, (t, t))
        os.utime(second, (now, now))
        gone = retain(db, keep=second, now=now)
        left = listing(db)
        assert second in left and gone and len(left) < 30 + 3, (len(left), len(gone))
        assert all((now - p.stat().st_mtime) / 86400 <= KEEP_DAYS or p in left[:KEEP_NEWEST] for p in left)
        # a broken database is not backed up as if it were fine
        bad = base / "Bad" / "PUPDatabase.db"
        bad.parent.mkdir()
        bad.write_bytes(b"not a database")
        try:
            backup(bad)
            raise AssertionError("a bad copy counted as a backup")
        except OSError:
            assert not listing(bad)
    print("  dbbackup self-test passed")
