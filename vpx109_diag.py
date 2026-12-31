#!/usr/bin/env python3
"""VPX Migration Wizard: "Export scan results" (step 5).

One JSON file the user can hand to someone who helps: what is in the 10.8 Tables folder, what is in the 10.9
Tables folder, what the last scan decided for each table, and the reason a table counts as "not migrated".
The reason is worked out here, from names and the scan, the same way for every table:

- ``migrated``          a 10.9 folder of that name holds a ``.vpx``;
- ``left-out``          left out by hand in step 5;
- ``duplicate-name``    two ``.vpx`` files in 10.8 have the same name (in different folders);
- ``ignored-by-popper`` named in Popper's IgnoreFileScan list: the scan skips it;
- ``scan-failed``       the scan raised an error for it;
- ``copy-failed``       the scan was fine, copying some of its files failed;
- ``name-mismatch``     no folder of that name, but a 10.9 folder with a very similar name exists;
- ``folder-without-vpx``the 10.9 folder is there but holds no ``.vpx``;
- ``not-selected``      scanned, but not ticked in the last migration;
- ``not-in-scan``       a scan was run and this table was not in it;
- ``not-scanned``       no scan yet.

No file contents are read and nothing is written.  Paths are those the wizard shows on its pages (they may carry
the user's Windows name).  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

MAX_WARN = 12
MAX_ITEMS = 25


def norm(name: str) -> str:
    """A name reduced to letters and digits, so ``Foo - Bar (1990)`` and ``foo_bar_1990`` meet."""

    return re.sub(r"[^0-9a-z]+", "", str(name).casefold())


def classify(stem: str, *, dest_names: dict[str, bool], dest_norm: dict[str, list[str]], duplicate: bool, ignored: bool,
             left_out: bool, plan: Any, scanned: bool) -> dict[str, Any]:
    """``{reason, detail, similar}`` for one 10.8 table.  ``dest_names`` maps a 10.9 folder name (case-folded) to
    "holds a .vpx"; ``dest_norm`` maps a reduced name to the 10.9 folder names that reduce to it."""

    key = stem.casefold()
    if key in dest_names:
        if dest_names[key]:
            return {"reason": "migrated", "detail": "", "similar": []}
        return {"reason": "folder-without-vpx", "detail": "The 10.9 folder has this name but no .vpx file in it.", "similar": []}
    if left_out:
        return {"reason": "left-out", "detail": "Left out by hand in step 5.", "similar": []}
    if duplicate:
        return {"reason": "duplicate-name", "detail": "Two .vpx files in 10.8 have this name; they share one 10.9 folder name.", "similar": []}
    if ignored:
        return {"reason": "ignored-by-popper", "detail": "Named in Popper's IgnoreFileScan list: the scan skips it unless that is switched off.", "similar": []}
    if plan is not None:
        if getattr(plan, "error", ""):
            return {"reason": "scan-failed", "detail": str(plan.error)[:300], "similar": []}
        bad = [t for t in getattr(plan, "transfers", []) or [] if getattr(t, "status", "") == "error"]
        if bad:
            return {"reason": "copy-failed", "detail": f"{len(bad)} file(s) failed to copy.", "similar": []}
    sim = [n for n in dest_norm.get(norm(stem), []) if n.casefold() != key]
    if sim:
        return {"reason": "name-mismatch", "detail": "No 10.9 folder has this exact name; a similar one exists.", "similar": sim[:5]}
    if plan is not None:
        return {"reason": "not-selected", "detail": "Scanned, but not ticked in the last migration.", "similar": []}
    if scanned:
        return {"reason": "not-in-scan", "detail": "A scan was run and this table was not part of it.", "similar": []}
    return {"reason": "not-scanned", "detail": "No scan yet this session: scan the tables first.", "similar": []}


def _disk(path: str) -> dict[str, Any]:
    try:
        p = Path(path)
        while p and not p.exists() and p != p.parent:
            p = p.parent
        u = shutil.disk_usage(p)
        return {"path": path, "free_gb": round(u.free / 1e9, 1), "total_gb": round(u.total / 1e9, 1)}
    except (OSError, ValueError):
        return {"path": path}


def source_files(src: str, recursive: bool) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    root = Path(src) if src else None
    if root is None or not root.is_dir():
        return out
    it = root.rglob("*.vpx") if recursive else root.glob("*.vpx")
    for p in it:
        try:
            st = p.stat()
        except OSError:
            continue
        if p.is_file():
            out.append({"stem": p.stem, "file": str(p.relative_to(root)), "mb": round(st.st_size / 1048576, 1),
                        "modified": datetime.fromtimestamp(st.st_mtime, timezone.utc).strftime("%Y-%m-%d")})
    out.sort(key=lambda r: r["file"].casefold())
    return out


def dest_folders(dest: str) -> dict[str, dict[str, Any]]:
    """Each folder directly under the 10.9 Tables folder: its .vpx names."""

    out: dict[str, dict[str, Any]] = {}
    root = Path(dest) if dest else None
    if root is None or not root.is_dir():
        return out
    try:
        entries = sorted(os.scandir(root), key=lambda e: e.name.casefold())
    except OSError:
        return out
    for e in entries:
        if not e.is_dir(follow_symlinks=False):
            continue
        try:
            names = [n for n in os.listdir(e.path)]
        except OSError:
            names = []
        out[e.name] = {"vpx": [n for n in names if n.casefold().endswith(".vpx")], "files": len(names)}
    return out


def plan_row(plan: Any) -> dict[str, Any]:
    c: Counter[str] = Counter()
    failed: list[str] = []
    for t in getattr(plan, "transfers", []) or []:
        c[f"{t.kind}/{t.action}/{t.status or 'pending'}"] += 1
        if getattr(t, "status", "") == "error" and len(failed) < MAX_ITEMS:
            failed.append(f"{t.kind}: {t.dest}")
    return {
        "stem": plan.stem,
        "dest_folder": Path(plan.dest_dir).name,
        "selected": bool(getattr(plan, "selected", True)),
        "error": str(getattr(plan, "error", "") or ""),
        "rom": getattr(plan, "rom", None),
        "pup_pack": getattr(plan, "pup_pack", None),
        "used_popper": bool(getattr(plan, "used_popper", False)),
        "path_too_long": int(getattr(plan, "path_too_long", 0) or 0),
        "missing": list(getattr(plan, "missing", []) or [])[:MAX_ITEMS],
        "warnings": [str(w)[:240] for w in (getattr(plan, "warnings", []) or [])[:MAX_WARN]],
        "transfers": dict(sorted(c.items())),
        "failed_files": failed,
    }


def build(*, version: str, mode: str, options: dict[str, Any], paths: dict[str, str], plans: Sequence[Any],
          skip_keys: set[str], ignored_fn: Callable[[Path, set[str]], bool], left_out: Iterable[str],
          scanned: bool, extras: dict[str, Any] | None = None) -> dict[str, Any]:
    """The whole export.  ``ignored_fn(Path("X.vpx"), skip_keys)`` is the wizard's own IgnoreFileScan test."""

    src = source_files(paths.get("source_tables", ""), bool(options.get("recursive")))
    dest = dest_folders(paths.get("dest_tables", ""))
    by_stem = {str(p.stem).casefold(): p for p in plans}
    counts = Counter(r["stem"].casefold() for r in src)
    dnames = {n.casefold(): bool(v["vpx"]) for n, v in dest.items()}
    dnorm: dict[str, list[str]] = {}
    for n in dest:
        dnorm.setdefault(norm(n), []).append(n)
    lo = {str(x).casefold() for x in left_out}
    rows: list[dict[str, Any]] = []
    summary: Counter[str] = Counter()
    seen: set[str] = set()
    for r in src:
        k = r["stem"].casefold()
        if k in seen:
            continue
        seen.add(k)
        try:
            ign = bool(skip_keys) and ignored_fn(Path(r["stem"] + ".vpx"), skip_keys)
        except Exception:  # noqa: BLE001 - a bad name must not stop the export
            ign = False
        why = classify(r["stem"], dest_names=dnames, dest_norm=dnorm, duplicate=counts[k] > 1, ignored=ign,
                       left_out=k in lo, plan=by_stem.get(k), scanned=scanned)
        summary[why["reason"]] += 1
        rows.append({**r, **why})
    src_keys = {r["stem"].casefold() for r in src}
    extra_dest = sorted(n for n in dest if n.casefold() not in src_keys and dest[n]["vpx"])
    out: dict[str, Any] = {
        "what": "VPX Migration Wizard: scan export",
        "wizard_version": version,
        "exported": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "system": {"os": platform.platform(), "python": sys.version.split()[0]},
        "mode": mode,
        "options": {k: v for k, v in options.items() if isinstance(v, (bool, int, str))},
        "paths": {k: v for k, v in paths.items() if isinstance(v, str) and v},
        "disks": [d for d in (_disk(paths.get("source_tables", "")), _disk(paths.get("dest_tables", ""))) if d.get("path")],
        "scanned_this_session": bool(scanned),
        "counts": {"in_10_8_folder": len(src), "distinct_names": len(rows), "folders_in_10_9": len(dest),
                   "scanned_plans": len(plans), "ignored_names_from_popper": len(skip_keys), "by_reason": dict(sorted(summary.items()))},
        "not_migrated": [r for r in rows if r["reason"] != "migrated"],
        "migrated": [r["stem"] for r in rows if r["reason"] == "migrated"],
        "folders_in_10_9_without_a_10_8_table": extra_dest[:200],
        "popper_ignore_list": sorted(skip_keys)[:300],
        "plans": [plan_row(p) for p in plans],
    }
    if extras:
        out.update(extras)
    return out


def to_json(data: dict[str, Any]) -> bytes:
    return json.dumps(data, indent=1, ensure_ascii=False, default=str).encode("utf-8")


def self_test() -> None:
    import tempfile
    from types import SimpleNamespace as NS

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        s, d = root / "10.8", root / "10.9"
        for n in ("Alpha (1990)", "Beta", "Gamma Test", "Delta - 2000", "Eps", "Zeta"):
            (s / f"{n}.vpx").parent.mkdir(parents=True, exist_ok=True)
            (s / f"{n}.vpx").write_text("x")
        (s / "sub").mkdir()
        (s / "sub" / "Beta.vpx").write_text("x")
        (d / "Alpha (1990)").mkdir(parents=True)
        (d / "Alpha (1990)" / "Alpha (1990).vpx").write_text("x")
        (d / "Delta_2000").mkdir()
        (d / "Delta_2000" / "Delta_2000.vpx").write_text("x")
        (d / "Eps").mkdir()
        (d / "Old table").mkdir()
        (d / "Old table" / "a.vpx").write_text("x")
        plan_bad = NS(stem="Zeta", vpx=s / "Zeta.vpx", dest_dir=d / "Zeta", transfers=[], error="boom", selected=True,
                      warnings=[], missing=[], rom=None, pup_pack=None, used_popper=False, path_too_long=0)
        paths = {"source_tables": str(s), "dest_tables": str(d)}
        ign = lambda p, keys: p.stem.casefold() in keys  # noqa: E731
        data = build(version="t", mode="hardlink", options={"recursive": True}, paths=paths, plans=[plan_bad],
                     skip_keys={"gamma test"}, ignored_fn=ign, left_out=[], scanned=True)
        why = {r["stem"]: r for r in data["not_migrated"]}
        assert "Alpha (1990)" in data["migrated"] and "Alpha (1990)" not in why
        assert why["Beta"]["reason"] == "duplicate-name"
        assert why["Gamma Test"]["reason"] == "ignored-by-popper"
        assert why["Delta - 2000"]["reason"] == "name-mismatch" and why["Delta - 2000"]["similar"] == ["Delta_2000"], why["Delta - 2000"]
        assert why["Eps"]["reason"] == "folder-without-vpx"
        assert why["Zeta"]["reason"] == "scan-failed" and why["Zeta"]["detail"] == "boom"
        assert data["folders_in_10_9_without_a_10_8_table"] == ["Delta_2000", "Old table"]
        assert data["counts"]["by_reason"]["migrated"] == 1
        assert json.loads(to_json(data))["wizard_version"] == "t"
        again = build(version="t", mode="copy", options={}, paths=paths, plans=[], skip_keys=set(), ignored_fn=ign, left_out=["Zeta"], scanned=False)
        assert {r["stem"]: r["reason"] for r in again["not_migrated"]}["Zeta"] == "left-out"
        assert {r["stem"]: r["reason"] for r in again["not_migrated"]}["Gamma Test"] == "not-scanned"
    print("  diag self-test passed")
