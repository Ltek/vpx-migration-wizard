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
import sqlite3
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import vpx109_finish as fin
import vpx109_install as inst
import vpx109_layout as lay
import vpx109_popper as pop

STATUS_NAME = "migration-status.json"
STATUS_VERSION = 1

STEPS: list[tuple[str, str]] = [
    ("before", "Before you start"),
    ("cabinet", "Find the cabinet"),
    ("install", "Install VPX 10.9"),
    ("settings", "Settings"),
    ("popper", "Popper emulator"),
    ("migrate", "Migrate tables"),
    ("test", "Test in 10.9"),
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
    ("saves", "High scores / saves", "pinmame\\nvram and user\\VPReg.stg are copied, not linked"),
    ("popper", "Popper launch / exit", "the Popper emulator step; launch script -PrefPath; [Input] RawKeyboard"),
    ("other", "Other", "(use the note)"),
]
PROBLEM_IDS = {p[0] for p in PROBLEMS}


# --------------------------------------------------------------------------- status file


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def status_path(state: Any) -> Path:
    root = (state.paths.get("vpx109_root") or "").strip()
    if root and Path(root).is_dir():
        return Path(root) / STATUS_NAME
    return Path(state.config_path).resolve().parent / STATUS_NAME


def load_status(state: Any) -> dict[str, Any]:
    path = status_path(state)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("steps", {})
            data.setdefault("ui", {})
            data.setdefault("tables", {})
            return data
    except (OSError, ValueError):
        pass
    return {"version": STATUS_VERSION, "steps": {}, "ui": {}, "tables": {}}


def save_status(core: Any, state: Any, data: dict[str, Any]) -> None:
    data["version"] = STATUS_VERSION
    data["saved"] = _now()
    core._atomic_write_bytes(status_path(state), json.dumps(data, indent=2).encode("utf-8"))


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
                "audit": saved.get("audit"),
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
         "10.8 and 10.9 differ", "Audit errors", "Audit warnings", "Audit log"]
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


def compute_steps(core: Any, state: Any, data: dict[str, Any]) -> list[dict[str, Any]]:
    paths = state.paths
    ticks = data["steps"]
    layout = lay.layout_from_values(paths.get("vpx109_root", ""), paths.get("vpx109_pref_path", ""))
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
            f"10.8 tables folder found: {len(stems)} table(s)." if vpx_ok else "Find your 10.8 install (Auto-Discover on the main page).",
        )
    )

    exe = Path(layout.root) / lay.EXE_NAME if layout.root else None
    marker = inst.read_marker(Path(layout.root)) if layout.root else {}
    if exe is not None and exe.is_file():
        ver = f" {marker['version']}" if marker.get("version") else ""
        out.append(_step("install", "done", f"VPX 10.9{ver} is in {layout.root}."))
    elif layout.root:
        out.append(_step("install", "todo", f"Not installed in {layout.root} yet."))
    else:
        out.append(_step("install", "todo", "Choose an install folder and the release zip."))

    ini = Path(layout.pref_path) / lay.INI_NAME if layout.pref_path else None
    if ini is not None and ini.is_file():
        try:
            dest_for_check = Path(paths["dest_tables"]) if paths.get("dest_tables") else None
            pending = core.inspect_vpx109_ini(ini, dest_tables=dest_for_check).pending_tier1_count
        except Exception:  # noqa: BLE001 - a broken file must not break the guide
            pending = 0
        out.append(
            _step("settings", "done" if pending == 0 else "attention",
                  "Settings file is good." if pending == 0 else f"{pending} recommended fix(es) in the Health Check.")
        )
    else:
        out.append(_step("settings", "todo", "No settings file yet (the install creates it)."))

    db = paths.get("source_popper_db", "")
    if ticks.get("popper_skip", {}).get("done"):
        out.append(_step("popper", "done", "Skipped: not using Popper."))
    elif popper_has_emulator(db):
        out.append(_step("popper", "done", f"'{pop.EMU_NAME}' is in Popper's database."))
    elif ticks.get("popper_manual", {}).get("done"):
        out.append(_step("popper", "done", "You added the emulator by hand."))
    else:
        out.append(_step("popper", "todo", "Add the 10.9 emulator in Popper (manual or automatic)." if db else "No PUPDatabase.db found; tick 'not using Popper' if that is right."))

    dest = paths.get("dest_tables", "")
    migrated = {p.name.casefold() for p in table_dirs(Path(dest))} if dest else set()
    remaining = [s for s in stems if s.casefold() not in migrated]
    if not stems:
        out.append(_step("migrate", "todo", "No 10.8 tables to migrate yet.", total=0, migrated=len(migrated)))
    elif not remaining:
        out.append(_step("migrate", "done", f"All {len(stems)} table(s) are in {dest}.", total=len(stems), migrated=len(migrated)))
    else:
        out.append(_step("migrate", "todo", f"{len(remaining)} of {len(stems)} table(s) not migrated yet.", total=len(stems), migrated=len(migrated)))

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
        out.append(_step("remove", "todo", "Run the check when you have played your tables in 10.9."))
    return out


def state_payload(core: Any, state: Any) -> dict[str, Any]:
    data = load_status(state)
    return {
        "steps": compute_steps(core, state, data),
        "ui": data.get("ui", {}),
        "problems": [{"id": i, "label": lab, "hint": h} for i, lab, h in PROBLEMS],
        "paths": {k: state.paths.get(k, "") for k in ("vpx109_root", "vpx109_pref_path", "dest_tables", "source_tables", "source_popper_db")},
        "status_file": str(status_path(state)),
        "zip_path": data.get("steps", {}).get("install_zip", {}).get("path", ""),
        "settings": data.get("settings", {}),
    }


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


def handle_get(state: Any, path: str, query: dict[str, list[str]]) -> tuple[int, Any, str]:
    """``(status, payload, kind)``; kind is ``json`` or ``csv``."""

    core = _core()
    if path == "/api/guide/state":
        return 200, state_payload(core, state), "json"
    if path == "/api/guide/tables":
        data = load_status(state)
        return 200, {"tables": table_rows(state, data), "problems": [{"id": i, "label": lab, "hint": h} for i, lab, h in PROBLEMS]}, "json"
    if path == "/api/guide/export.csv":
        return 200, export_csv(state), "csv"
    if path == "/api/guide/job":
        return 200, job_of(state).snapshot(), "json"
    if path == "/api/guide/removal-result":
        return 200, getattr(state, "_guide_removal", None) or {}, "json"
    return 404, {"error": "Not found"}, "json"


def handle_post(state: Any, path: str, body: dict[str, Any]) -> dict[str, Any]:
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
    if path == "/api/guide/table-result":
        return set_table_result(core, state, body)
    if path == "/api/guide/job-cancel":
        job.cancel.set()
        return {"ok": True}

    if path in {"/api/guide/install-plan", "/api/guide/install-execute"}:
        root = str(body.get("root") or "").strip()
        zip_path = str(body.get("zip_path") or "").strip().strip('"')
        if not root:
            raise ValueError("Choose the install folder first.")
        with state.lock:
            state.paths["vpx109_root"] = root
            state.paths["vpx109_pref_path"] = ""  # follows the install folder
        inputs = inst.inputs_from_paths(core, root, zip_path, state.paths)
        plan = inst.plan_install(core, inputs)
        payload = inst.plan_to_dict(plan)
        if path.endswith("install-plan"):
            return payload
        _need_idle(state)
        if not plan.ok:
            raise ValueError("; ".join(plan.errors))
        if not body.get("confirm"):
            raise ValueError("Confirm the install first.")
        cfg = Path(state.config_path)

        def work(progress: Callable[[int, int, str], None], cancelled: Callable[[], bool]) -> Any:
            log = inst.execute_install(core, plan, config_path=cfg, progress=progress)
            with state.lock:
                lay_new = lay.layout_from_values(root, "")
                state.paths["vpx109_root"] = lay_new.root
                state.paths["vpx109_pref_path"] = lay_new.pref_path
                if not state.paths.get("dest_tables") or state.paths["dest_tables"] == core.DEFAULT_DEST_TABLES:
                    state.paths["dest_tables"] = lay_new.tables
            data = load_status(state)
            data["steps"]["install_zip"] = {"path": zip_path, "at": _now()}
            save_status(core, state, data)
            return {"log": log}

        job.start("install", work)
        return {"started": True}

    if path in {"/api/guide/popper-plan", "/api/guide/popper-apply", "/api/guide/popper-manual"}:
        layout = lay.layout_from_values(state.paths.get("vpx109_root", ""), state.paths.get("vpx109_pref_path", ""))
        db = state.paths.get("source_popper_db", "")
        media_root = state.paths.get("source_popper_media", "")
        media = lay.join_path(media_root, "Visual Pinball X") if media_root else ""
        if path.endswith("popper-manual"):
            return {"values": inst.popper_values(layout, inst.InstallInputs(layout.root, "", popper_media=media_root))}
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
            raise ValueError("Review the before/after and confirm again (the database changed since you looked).")
        backup, msg = pop.apply_popper(plan)
        return {"ok": True, "backup": str(backup), "message": msg}
    if path == "/api/guide/popper-hide-old":
        db = state.paths.get("source_popper_db", "")
        if not db:
            raise ValueError("PUPDatabase.db was not found.")
        if not body.get("confirm"):
            raise ValueError("Confirm first: this hides the 10.8 emulator in Popper (after a backup).")
        layout = lay.layout_from_values(state.paths.get("vpx109_root", ""), state.paths.get("vpx109_pref_path", ""))
        backup, names = pop.hide_old_emulators(Path(db), layout)
        return {"ok": True, "backup": str(backup), "hidden": names}
    if path == "/api/guide/setting":
        key = str(body.get("key") or "")
        if key not in {"audit_after"}:
            raise ValueError("Unknown setting.")
        data = load_status(state)
        data.setdefault("settings", {})[key] = bool(body.get("value"))
        save_status(core, state, data)
        return {"ok": True, "settings": data["settings"]}
    if path == "/api/guide/popper-restore":
        db = state.paths.get("source_popper_db", "")
        bak = str(body.get("file") or "").strip().strip('"')
        if not db or not bak:
            raise ValueError("Give the backup file to restore.")
        keep = pop.restore_database(Path(db), Path(bak))
        return {"ok": True, "kept": str(keep)}

    if path == "/api/guide/removal-check":
        layout = lay.layout_from_values(state.paths.get("vpx109_root", ""), state.paths.get("vpx109_pref_path", ""))
        inputs = fin.inputs_from_paths(core, layout.root, layout.pref_path, dict(state.paths))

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
                    core._atomic_write_bytes(Path(layout.root) / "removal_check.html", fin.format_html(res).encode("utf-8"))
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
        return f"Auditing {len(stems)} table(s) in the background (Migration guide, step 7)."
    except (ValueError, OSError) as exc:
        return f"Audit after migration skipped: {exc}"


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
        paths["vpx109_pref_path"] = layout.pref_path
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
    print("VPX Migration Wizard: where you are")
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
        assert data["steps"] == {} and status_path(st) == base / "vPinball" / STATUS_NAME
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

        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["cabinet"]["state"] == "done" and steps["migrate"]["state"] == "todo"
        assert "1 of 3" in steps["migrate"]["summary"]
        assert steps["test"]["state"] == "attention", steps["test"]
        assert steps["install"]["state"] == "todo" and steps["before"]["state"] == "todo"
        (base / "vPinball" / "Tables" / "Gamma").mkdir()
        (base / "vPinball" / "Tables" / "Gamma" / "Gamma.vpx").write_bytes(b"V" * 10)
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["migrate"]["state"] == "done", steps["migrate"]
        (base / "VP108" / "Tables" / "Delta.vpx").write_bytes(b"V")  # a table added to 10.8 turns it back
        steps = {s["id"]: s for s in compute_steps(core, st, load_status(st))}
        assert steps["migrate"]["state"] == "todo"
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
        assert "Audit" in export_csv(st).decode("utf-8-sig").splitlines()[0]
        # unchanged tables are skipped the second time, and "force" runs them again
        handle_post(st, "/api/guide/audit-run", {})
        assert wait_job()["result"]["skipped"] >= 2
        handle_post(st, "/api/guide/audit-run", {"stems": ["Alpha"], "force": True})
        assert wait_job()["result"]["audited"] == 1
        # opt-in audit after a migration: off by default, on when switched on
        assert audit_after_migration(st, ["Alpha"]) == ""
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
    print("vpx109_wizard self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
