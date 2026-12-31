#!/usr/bin/env python3
"""VPX Migration Wizard: is there room on the destination drive for what is about to be migrated?

``check`` compares the new disk space the ticked tables need with the free space of the drive the 10.9 Tables
folder is on:

- source and destination on one drive: each table's ``new_disk_bytes`` (a hardlink needs almost nothing);
- different drives: the whole size of the table's files (a link cannot cross drives, so it is a copy).

``insufficient`` means short of space; ``low_headroom`` means it fits but less than ``MARGIN`` is left.
Standard library only (Python 3.9+).
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Iterable

MARGIN = 256 * 1024 * 1024


def fmt(n: int) -> str:
    v = float(max(0, int(n)))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if v < 1024 or unit == "TB":
            return f"{int(v)} B" if unit == "B" else f"{v:.1f} {unit}"
        v /= 1024
    return f"{n} B"


def nearest_existing(path: Path) -> Path | None:
    p = Path(path)
    for _ in range(64):
        if p.exists():
            return p
        if p == p.parent:
            return None
        p = p.parent
    return None


def same_volume(a: Path | None, b: Path | None) -> bool | None:
    """True / False when both places can be looked at, ``None`` when not."""

    if a is None or b is None:
        return None
    pa, pb = nearest_existing(a), nearest_existing(b)
    if pa is None or pb is None:
        return None
    try:
        da, db = os.path.splitdrive(str(pa.resolve()))[0].casefold(), os.path.splitdrive(str(pb.resolve()))[0].casefold()
        if da or db:  # Windows: the drive letter or the \\server\share
            return da == db
        return os.stat(pa).st_dev == os.stat(pb).st_dev
    except OSError:
        return None


def free_space(dest: Path) -> dict[str, Any]:
    """``{available, free_bytes, total_bytes, drive_label, probe}`` for the drive the destination is on."""

    probe = nearest_existing(dest)
    if probe is None:
        return {"available": False, "free_bytes": 0, "total_bytes": 0, "drive_label": "", "probe": str(dest)}
    try:
        u = shutil.disk_usage(probe)
    except OSError:
        return {"available": False, "free_bytes": 0, "total_bytes": 0, "drive_label": "", "probe": str(probe)}
    label = os.path.splitdrive(str(probe))[0] or str(probe)
    return {"available": True, "free_bytes": int(u.free), "total_bytes": int(u.total), "drive_label": label, "probe": str(probe)}


def required_bytes(plans: Iterable[Any], same: bool | None) -> int:
    """The new space the plans need: ``new_disk_bytes`` on one drive, the whole ``size_bytes`` across drives."""

    total = 0
    for p in plans:
        total += int(getattr(p, "new_disk_bytes", 0) or 0) if same is not False else int(getattr(p, "size_bytes", 0) or 0)
    return total


def check(dest: Path, plans: Iterable[Any], source_root: Path | None = None, margin: int = MARGIN) -> dict[str, Any]:
    """Free space against what the plans need.  Never raises."""

    plans = list(plans)
    same = same_volume(source_root, dest)
    need = required_bytes(plans, same)
    free = free_space(dest)
    out: dict[str, Any] = {**free, "same_drive": same, "required_bytes": need, "required_fmt": fmt(need),
                           "free_fmt": fmt(free["free_bytes"]), "shortfall_bytes": 0, "shortfall_fmt": "0 B",
                           "insufficient": False, "low_headroom": False, "warning": ""}
    if not free["available"]:
        return out
    left = free["free_bytes"] - need
    if left < 0:
        out.update(insufficient=True, shortfall_bytes=-left, shortfall_fmt=fmt(-left),
                   warning=f"Not enough free space on {free['drive_label']}: the ticked tables need {fmt(need)} and "
                           f"{fmt(free['free_bytes'])} is free (short by {fmt(-left)}).")
    elif need > 0 and left < margin:
        out.update(low_headroom=True, warning=f"Low free space on {free['drive_label']}: {fmt(free['free_bytes'])} free, "
                                                f"{fmt(need)} needed, {fmt(left)} left afterwards.")
    return out


def self_test() -> None:
    import tempfile
    from types import SimpleNamespace as NS

    assert fmt(0) == "0 B" and fmt(1536) == "1.5 KB" and fmt(5 * 1024 ** 3) == "5.0 GB"
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        (base / "src").mkdir()
        plans = [NS(new_disk_bytes=100, size_bytes=10_000), NS(new_disk_bytes=50, size_bytes=5_000)]
        assert required_bytes(plans, True) == 150 and required_bytes(plans, False) == 15_000 and required_bytes(plans, None) == 150
        assert same_volume(base / "src", base / "not" / "yet" / "there") is True and same_volume(None, base) is None
        ok = check(base / "dest", plans, base / "src")
        assert ok["available"] and not ok["insufficient"] and not ok["low_headroom"] and ok["required_bytes"] == 150, ok
        huge = check(base / "dest", [NS(new_disk_bytes=10 ** 18, size_bytes=10 ** 18)], base / "src")
        assert huge["insufficient"] and "Not enough free space" in huge["warning"] and huge["shortfall_bytes"] > 0, huge
        free = free_space(base)["free_bytes"]
        tight = check(base / "dest", [NS(new_disk_bytes=max(1, free - 1024), size_bytes=0)], base / "src")
        assert tight["low_headroom"] and not tight["insufficient"], tight
    print("  space self-test passed")
