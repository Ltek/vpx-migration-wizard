#!/usr/bin/env python3
"""VPX Migration Wizard: "Update changed tables" (step 5).

A table is migrated once; later the user replaces its files in the 10.8 folder (a new version of the ``.vpx``, a
new backglass, a new ROM).  With Hardlink the old link then points at the old data, and 10.9 keeps the old file;
the normal migration never touches a file that already exists in 10.9, and a table that is complete is skipped.

This module compares, for each migrated table, every file the scan planned to link or copy with the file in 10.9:

- ``linked``   the same file (hardlink): nothing to do;
- ``update``   the 10.8 file is newer or different: the 10.9 file is replaced (a new hardlink, or a copy);
- ``relink``   an identical separate copy (same size and time): in Hardlink mode it becomes a link, which frees space;
- ``newer``    the 10.9 file is newer than the 10.8 one (for example the table was saved in VPX 10.9): left alone;
- ``new``      a file that is in 10.8 for the table and not in 10.9 yet: added.

Settings VPX writes (``.ini``, ``nvram``, ``cfg``, ``VPReg``, ``.info``, ``.nix``, aliases, user files) are never
touched.  Each replacement goes through a temporary name and ``os.replace``, so a failure leaves the old file.
Standard library only (Python 3.9+).
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

TIME_SLACK = 2.0  # seconds: FAT and copy tools round times
MAX_LISTED = 40  # files named per table in a review
ACTIONS = {"LINK", "COPY"}  # a MOVE leaves nothing in 10.8 to compare


def _same_file(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _classify(source: Path, dest: Path) -> str:
    """``linked`` / ``update`` / ``relink`` / ``newer`` / ``new`` for one file pair."""

    if not dest.exists():
        return "new"
    if _same_file(source, dest):
        return "linked"
    try:
        s, d = source.stat(), dest.stat()
    except OSError:
        return "linked"  # cannot read one of them: do nothing
    if s.st_size == d.st_size and abs(s.st_mtime - d.st_mtime) <= TIME_SLACK:
        return "relink"
    if d.st_mtime > s.st_mtime + TIME_SLACK:
        return "newer"
    return "update"


def _pairs(source: Path, dest: Path) -> Iterable[tuple[Path, Path, str]]:
    """``(source file, dest file, relative name)`` for a file or for every file under a folder."""

    if source.is_file():
        yield source, dest, source.name
    elif source.is_dir():
        for directory, _dirs, files in os.walk(source):
            rel = Path(directory).relative_to(source)
            for name in files:
                yield Path(directory) / name, dest / rel / name, str(rel / name) if str(rel) != "." else name


def table_changes(plan: Any, mutable: Iterable[str], keep_kinds: Iterable[str] = ()) -> list[dict[str, Any]]:
    """Every file of this migrated table that is not the linked file, with what to do about it."""

    skip = set(mutable)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for tr in getattr(plan, "transfers", None) or []:
        if tr.action not in ACTIONS or tr.source is None or tr.kind in skip:
            continue
        try:
            if not Path(tr.source).exists():
                continue
        except OSError:
            continue
        for src, dst, rel in _pairs(Path(tr.source), Path(tr.dest)):
            key = str(dst).casefold()
            if key in seen:
                continue
            seen.add(key)
            state = _classify(src, dst)
            if state == "linked":
                continue
            try:
                size = src.stat().st_size
            except OSError:
                size = 0
            out.append({"source": str(src), "dest": str(dst), "rel": rel, "kind": tr.kind, "state": state, "size": size})
    return out


def review(plans: Sequence[Any], mode: str, mutable: Iterable[str]) -> dict[str, Any]:
    """What the wizard would replace, per migrated table.  Reads only."""

    res: dict[str, Any] = {"ok": False, "reason": "", "mode": mode, "tables": [], "newer": [], "checked": 0, "same": 0}
    if not plans:
        res["reason"] = "Scan the tables in step 5 first."
        return res
    if mode == "move":
        res["reason"] = "Move mode leaves nothing in 10.8 to compare: update by migrating the new table again."
        return res
    res["ok"] = True
    for plan in plans:
        dest_dir = Path(plan.dest_dir)
        if getattr(plan, "error", "") or not dest_dir.is_dir() or not (dest_dir / plan.vpx.name).is_file():
            continue  # not migrated (yet): the normal migration handles it
        res["checked"] += 1
        files = table_changes(plan, mutable)
        if not files:
            res["same"] += 1
            continue
        row = {
            "table": plan.stem,
            "update": [f for f in files if f["state"] in {"update", "new"}],
            "relink": [f for f in files if f["state"] == "relink"],
            "newer": [f for f in files if f["state"] == "newer"],
        }
        row["bytes"] = sum(f["size"] for f in row["update"])
        if row["newer"] and not row["update"] and not (mode == "hardlink" and row["relink"]):
            res["newer"].append({"table": plan.stem, "files": [f["rel"] for f in row["newer"]][:MAX_LISTED]})
            continue
        if not row["update"] and not (mode == "hardlink" and row["relink"]):
            res["same"] += 1
            continue
        res["tables"].append(
            {
                "table": plan.stem,
                "update": len(row["update"]),
                "relink": len(row["relink"]) if mode == "hardlink" else 0,
                "newer": len(row["newer"]),
                "bytes": row["bytes"],
                "files": [{"rel": f["rel"], "state": f["state"], "size": f["size"]} for f in (row["update"] + (row["relink"] if mode == "hardlink" else []))][:MAX_LISTED],
                "newer_files": [f["rel"] for f in row["newer"]][:MAX_LISTED],
            }
        )
        if row["newer"]:
            res["newer"].append({"table": plan.stem, "files": [f["rel"] for f in row["newer"]][:MAX_LISTED]})
    res["tables"].sort(key=lambda r: r["table"].casefold())
    return res


def _put(source: Path, dest: Path, link: bool) -> str:
    """Put ``source`` at ``dest`` (a hardlink, else a copy), through a temporary name; ``dest`` is replaced last."""

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.refresh_tmp")
    tmp.unlink(missing_ok=True)
    try:
        if link:
            try:
                os.link(source, tmp)
                if _same_file(source, tmp):
                    os.replace(tmp, dest)
                    return "hardlinked"
                tmp.unlink(missing_ok=True)
            except OSError:
                tmp.unlink(missing_ok=True)  # another volume or no hardlinks here: copy instead
        shutil.copy2(source, tmp)
        if tmp.stat().st_size != source.stat().st_size:
            raise OSError(f"the copy of {source.name} has the wrong size")
        os.replace(tmp, dest)
        return "copied"
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def apply(plans: Sequence[Any], tables: Iterable[str], mode: str, mutable: Iterable[str]) -> dict[str, Any]:
    """Replace the changed files of the named tables.  Only ``update``, ``new`` and (Hardlink) ``relink`` are touched."""

    want = {str(t).casefold() for t in tables}
    link = mode == "hardlink"
    done = {"hardlinked": 0, "copied": 0, "failed": 0}
    errors: list[str] = []
    touched: list[str] = []
    for plan in plans:
        if str(plan.stem).casefold() not in want:
            continue
        n = 0
        for f in table_changes(plan, mutable):
            if f["state"] not in ({"update", "new", "relink"} if link else {"update", "new"}):
                continue
            try:
                done[_put(Path(f["source"]), Path(f["dest"]), link)] += 1
                n += 1
            except OSError as exc:
                done["failed"] += 1
                errors.append(f"{plan.stem}: {f['rel']}: {exc}")
        if n:
            touched.append(plan.stem)
    total = done["hardlinked"] + done["copied"]
    parts = [f"{done['hardlinked']} linked"] if done["hardlinked"] else []
    if done["copied"]:
        parts.append(f"{done['copied']} copied")
    if done["failed"]:
        parts.append(f"{done['failed']} failed")
    msg = (f"Updated {len(touched)} table(s): " + ", ".join(parts) + ".") if total else "Nothing needed replacing."
    if done["failed"]:
        msg += " The old file stays where a replacement failed."
    return {"message": msg, "tables": touched, "done": done, "errors": errors[:20]}


def self_test() -> None:
    import tempfile
    import time
    from types import SimpleNamespace as NS

    MUT = {"ini", "nvram"}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        s, d = root / "10.8", root / "10.9" / "T1"
        s.mkdir()
        d.mkdir(parents=True)
        for name, text in (("T1.vpx", "old"), ("T1.directb2s", "bg"), ("T1.ini", "user")):
            (s / name).write_text(text)
        try:
            os.link(s / "T1.vpx", d / "T1.vpx")
            os.link(s / "T1.directb2s", d / "T1.directb2s")
        except OSError:
            print("  (hardlinks unavailable here: refresh self-test skipped)")
            return
        (d / "T1.ini").write_text("mine")
        tr = [
            NS(action="LINK", source=s / "T1.vpx", dest=d / "T1.vpx", kind="vpx"),
            NS(action="LINK", source=s / "T1.directb2s", dest=d / "T1.directb2s", kind="b2s"),
            NS(action="COPY", source=s / "T1.ini", dest=d / "T1.ini", kind="ini"),
        ]
        plan = NS(stem="T1", vpx=s / "T1.vpx", dest_dir=d, transfers=tr, error="")
        assert review([plan], "hardlink", MUT)["tables"] == [] and review([plan], "hardlink", MUT)["same"] == 1
        # the user replaces the 10.8 table with a new file: the 10.9 name keeps the old data
        (s / "T1.vpx").unlink()
        (s / "T1.vpx").write_text("a longer new table")
        t = time.time() + 60
        os.utime(s / "T1.vpx", (t, t))
        rv = review([plan], "hardlink", MUT)
        assert [x["table"] for x in rv["tables"]] == ["T1"] and rv["tables"][0]["update"] == 1, rv
        assert rv["tables"][0]["files"][0]["rel"] == "T1.vpx"  # the ini is never listed
        out = apply([plan], ["T1"], "hardlink", MUT)
        assert out["done"]["hardlinked"] == 1 and not out["errors"], out
        assert _same_file(s / "T1.vpx", d / "T1.vpx") and (d / "T1.vpx").read_text() == "a longer new table"
        assert (d / "T1.ini").read_text() == "mine"
        assert review([plan], "hardlink", MUT)["tables"] == []
        # a 10.9 file saved later is left alone
        (d / "T1.vpx").unlink()
        (d / "T1.vpx").write_text("saved in 10.9")
        t2 = time.time() + 600
        os.utime(d / "T1.vpx", (t2, t2))
        rv = review([plan], "hardlink", MUT)
        assert rv["tables"] == [] and rv["newer"][0]["table"] == "T1", rv
        assert apply([plan], ["T1"], "hardlink", MUT)["tables"] == []
        assert (d / "T1.vpx").read_text() == "saved in 10.9"
        # identical separate copy: Hardlink relinks it, Copy leaves it
        (d / "T1.vpx").unlink()
        shutil.copy2(s / "T1.vpx", d / "T1.vpx")
        assert review([plan], "copy", MUT)["tables"] == []
        assert review([plan], "hardlink", MUT)["tables"][0]["relink"] == 1
        apply([plan], ["T1"], "hardlink", MUT)
        assert _same_file(s / "T1.vpx", d / "T1.vpx")
        # Copy mode replaces a changed file with a copy
        (s / "T1.directb2s").unlink()
        (s / "T1.directb2s").write_text("new backglass!")
        os.utime(s / "T1.directb2s", (t, t))
        out = apply([plan], ["T1"], "copy", MUT)
        assert out["done"]["copied"] == 1 and (d / "T1.directb2s").read_text() == "new backglass!"
        assert not _same_file(s / "T1.directb2s", d / "T1.directb2s")
        assert review([plan], "move", MUT)["ok"] is False and review([], "copy", MUT)["ok"] is False
    print("  refresh self-test passed")
