#!/usr/bin/env python3
"""VPX Migration Wizard: automatic table audit (VPX 10.9 ``-Audit``).

VPX 10.9 can check a table without playing it:

    VPinballX_BGFX64.exe -PrefPath <folder> -Audit "<table>.vpx"

It loads the table, runs its built-in static check and writes the findings to ``vpinball.log`` in
the settings folder (``Error:`` / ``Warning:`` lines after ``Table audit:``, or "No issue
identified.").  It does not play the table, so ROM, B2S, PuP, DOF and display problems are not
found: those still need a real play.

* A separate settings folder ``<root>\\Settings\\audit`` is used (a copy of ``VPinballX.ini`` with
  logging on), so the real settings and log stay untouched and each table gets a clean log.
* One table at a time, with a timeout; a stuck run is ended and recorded as "Timed out".
* The full log goes to ``<root>\\Audit\\<Table>.log``, the parsed result into the status file.
* A table whose ``.vpx`` has not changed since its last audit (same size, date and VPX release) is
  skipped.

NOTE: how ``-Audit`` behaves on a real cabinet (exits by itself, no window, time per table, log
format of the installed release) has not been verified yet; the first run is best done on one table.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import csv
import io
import os
import re
import zipfile
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import vpx109_install as inst
import vpx109_layout as lay
import vpx109_proc

DEFAULT_TIMEOUT = 120
LOG_NAME = "vpinball.log"
MARKER_RE = re.compile(r"table\s+audit\s*:", re.IGNORECASE)
ERROR_RE = re.compile(r"\bError\s*:", re.IGNORECASE)
WARN_RE = re.compile(r"\bWarning\s*:", re.IGNORECASE)
CLEAN_RE = re.compile(r"no\s+issue\s+identified", re.IGNORECASE)
BUILD_RE = re.compile(r"Starting VPX\s*-\s*v([0-9][^\s(]*(?:\s+(?:Beta|RC\d*|Alpha))?)\s*\((?:Rev\.\s*(\d+))?", re.IGNORECASE)

# What an audit line means for playing on a cabinet (checked in order; first match wins).
#   info    = storage or desktop/VR notes: safe to ignore on a cabinet
#   stutter = may cause stutters
#   problem = may break or misbehave (also any Error/Warning not known here)
KINDS: list[tuple[str, re.Pattern[str]]] = [
    ("info", re.compile(r"has multiple channels \(not mono\)", re.I)),
    ("info", re.compile(r"is not stored in the .* format|is stored in the .* format instead of", re.I)),
    ("info", re.compile(r"can not be GPU compressed", re.I)),
    ("info", re.compile(r"legacy 'spherical mapping'|uses translucency .* fully opaque|legacy Textbox .* DMD rendering", re.I)),
    ("info", re.compile(r"(Full Single Screen|Desktop) backdrop image .* not present", re.I)),
    ("stutter", re.compile(r"timer with a very short period|'Execute' command", re.I)),
    ("stutter", re.compile(r"at least ([4-9]|\d\d+)(\.\d+)? GiB in GPU memory", re.I)),
    ("info", re.compile(r"^\W*Total (sound|image) size|^\W*Total number of faces", re.I)),
]
EMPTY_RE = re.compile(r"Total image size:\s*0 B in VPX file", re.I)
LOAD_ERROR_RE = re.compile(r"\bERROR\b.*(hash mismatch|could not|failed|corrupt)", re.I)
KIND_ORDER = {"problem": 0, "stutter": 1, "info": 2}


def finding_kind(line: str) -> str:
    for kind, rx in KINDS:
        if rx.search(line):
            return kind
    return "problem" if (ERROR_RE.search(line) or WARN_RE.search(line)) else "info"


def vpx_build(text: str) -> str:
    """``10.9.0 Beta Rev. 7328`` from the log's start line ('' when not there)."""

    m = BUILD_RE.search(text or "")
    if not m:
        return ""
    return m.group(1).strip() + (f" Rev. {m.group(2)}" if m.group(2) else "")


# --------------------------------------------------------------------------- parsing


def parse_audit_log(text: str) -> dict[str, Any]:
    """``{'status': 'ok'|'failed', 'errors', 'warnings', 'findings'}`` from a ``vpinball.log``.

    ``failed`` means the log has no audit block at all (VPX did not get as far as auditing).
    """

    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if MARKER_RE.search(ln)), None)
    if start is None:
        return {"status": "failed", "errors": 0, "warnings": 0, "findings": [], "problem": 0, "stutter": 0, "info": 0}
    block = lines[start + 1 :]
    errors = warnings = 0
    found: list[tuple[str, str]] = []
    # problems VPX logs while loading, before the audit block (a damaged file)
    for ln in lines[:start]:
        if LOAD_ERROR_RE.search(ln):
            found.append(("problem", "Loading: " + re.sub(r"^.*?\]\s*\[[^\]]*\]\s*", "", ln.strip())))
    for ln in block:
        stripped = ln.strip()
        if not stripped or re.search(r"\bClosing VPX\b", stripped):
            continue
        if ERROR_RE.search(stripped):
            errors += 1
        elif WARN_RE.search(stripped):
            warnings += 1
        elif CLEAN_RE.search(stripped):
            continue
        found.append((finding_kind(stripped), stripped))
    if any(EMPTY_RE.search(t) for _k, t in found):
        found.insert(0, ("problem", "The table loaded empty (no images or sounds): the .vpx may be damaged or incomplete. Compare it with the 10.8 file."))
    counts = {k: sum(1 for kk, _t in found if kk == k) for k in KIND_ORDER}
    found.sort(key=lambda kt: KIND_ORDER[kt[0]])  # problems first, then stutters, then notes
    findings = [("" if k == "info" else ("[check] " if k == "problem" else "[stutter] ")) + t for k, t in found]
    return {"status": "ok", "errors": errors, "warnings": warnings, "findings": findings[:80], **counts}


def reclassify(record: dict[str, Any] | None) -> dict[str, Any] | None:
    """An audit record saved before the findings were sorted by kind: sort them again from its log."""

    if not record or "problem" in record or record.get("status") != "ok":
        return record
    log = Path(str(record.get("log") or ""))
    try:
        key = (str(log), log.stat().st_mtime_ns)
    except OSError:
        return record
    if key not in _RECLASSIFIED:
        try:
            text = log.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return record
        _RECLASSIFIED[key] = {**parse_audit_log(text), "vpx_build": vpx_build(text)}
    out = dict(record)
    built = _RECLASSIFIED[key]
    out.update({k: v for k, v in built.items() if k != "vpx_build"})
    out.setdefault("vpx_build", built["vpx_build"])
    return out


_RECLASSIFIED: dict[tuple[str, int], dict[str, Any]] = {}


# --------------------------------------------------------------------------- audit settings folder


def audit_pref_dir(layout: lay.Vpx109Layout) -> Path:
    """``<root>\\Settings\\audit`` (unified layout) or ``%APPDATA%\\VPinballX\\audit-settings`` (default layout)."""

    if layout.kind == "default":
        return lay.work_dir(layout, "audit-settings")
    return Path(layout.root) / "Settings" / "audit"


def prepare_audit_pref(core: Any, layout: lay.Vpx109Layout) -> Path:
    """Create ``Settings\\audit`` with a copy of the real ``VPinballX.ini`` and logging switched on."""

    folder = audit_pref_dir(layout)
    folder.mkdir(parents=True, exist_ok=True)
    sdir = layout.settings_dir
    real = (sdir / lay.INI_NAME) if sdir is not None else Path(lay.INI_NAME)
    text = real.read_text(encoding="utf-8", errors="replace") if real.is_file() else ""
    text = core.merge_ini_section(text, "Global", {"EnableLog": "1"})
    core._atomic_write_bytes(folder / lay.INI_NAME, text.encode("utf-8"))
    return folder


# --------------------------------------------------------------------------- one table


def vpx_fingerprint(vpx: Path) -> dict[str, Any]:
    st = vpx.stat()
    return {"size": st.st_size, "mtime": int(st.st_mtime)}


def up_to_date(previous: dict[str, Any] | None, vpx: Path, vpx_version: str) -> bool:
    if not previous or previous.get("status") not in {"ok", "failed", "timeout"}:
        return False
    try:
        fp = vpx_fingerprint(vpx)
    except OSError:
        return False
    return (
        previous.get("size") == fp["size"]
        and previous.get("mtime") == fp["mtime"]
        and previous.get("vpx_version") == vpx_version
    )


def run_one(
    layout: lay.Vpx109Layout,
    pref: Path,
    vpx: Path,
    stem: str,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    exe: str | None = None,
    cancelled: Callable[[], bool] | None = None,
    vpx_version: str = "",
) -> dict[str, Any]:
    """Audit one table.  Returns the result record saved in the status file."""

    exe_path = exe or layout.exe
    log_file = pref / LOG_NAME
    log_file.unlink(missing_ok=True)  # a clean log per table
    started = time.time()
    status_override = ""
    out_text = ""
    try:
        proc = subprocess.Popen(
            [exe_path, "-PrefPath", str(pref), "-Audit", str(vpx)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            cwd=str(Path(exe_path).parent) if Path(exe_path).parent.is_dir() else None,
            **vpx109_proc.hidden(),
        )
    except OSError as exc:
        return {"status": "failed", "errors": 0, "warnings": 0, "findings": [f"could not start VPX: {exc}"], "log": ""}
    while proc.poll() is None:
        if cancelled is not None and cancelled():
            proc.kill()
            proc.wait(timeout=10)
            status_override = "cancelled"
            break
        if time.time() - started > timeout:
            proc.kill()
            proc.wait(timeout=10)
            status_override = "timeout"
            break
        time.sleep(0.1)
    try:
        out_text = log_file.read_text(encoding="utf-8", errors="replace") if log_file.is_file() else ""
    except OSError:
        out_text = ""
    seconds = round(time.time() - started, 1)
    if status_override == "cancelled":
        return {"status": "cancelled"}
    if status_override == "timeout":
        parsed = {"status": "timeout", "errors": 0, "warnings": 0, "findings": [f"VPX did not finish within {timeout} s and was ended."]}
    else:
        parsed = parse_audit_log(out_text)
        if parsed["status"] == "failed":
            parsed["findings"] = ["The log has no 'Table audit:' block (VPX did not audit this table)."]
    audit_dir = lay.work_dir(layout, "Audit")
    audit_dir.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r'[<>:"/\\|?*]', "_", stem)
    log_out = audit_dir / f"{safe}.log"
    log_out.write_text(out_text or "(no log was written)\n", encoding="utf-8")
    record = dict(parsed)
    try:
        record.update(vpx_fingerprint(vpx))
    except OSError:
        pass
    record.update({"log": str(log_out), "at": datetime.now().isoformat(timespec="seconds"), "seconds": seconds, "vpx_version": vpx_version,
                   "vpx_build": vpx_build(out_text) or vpx_version})
    return record


# --------------------------------------------------------------------------- export

ZIP_README = """VPX 10.9 table audit logs, exported by VPX Migration Wizard {version} on {when}.

What is in here
- audit-report.md: the findings of every table grouped by cause (check first, may stutter, safe to
  ignore on a cabinet), naming the tables in each group. The same report as in step 8.
- summary.csv: one row per migrated table: audit status; how many findings are worth checking, may
  cause stutters, or are notes that are safe to ignore on a cabinet (storage formats, stereo sounds,
  desktop/VR only); VPX's own error and warning counts; seconds; the VPX 10.9 build that ran it; the
  result given in step 8 (if any); and the findings ([check] and [stutter] first).
- logs/<Table>.log: the full vpinball.log VPX 10.9 wrote while auditing that table
  (VPinballX_BGFX64.exe -Audit). The findings are the "Error:" / "Warning:" lines after "Table audit:".

How the audit works
- VPX 10.9 loads each table without playing it and runs its static check (script, sounds, images,
  settings). It does not test ROMs, backglass, PuP packs, DOF or screen positions.
- Status "ok" = audited (errors/warnings may still be listed), "failed" = VPX did not get as far as
  auditing, "timeout" = it did not finish in time and was stopped.

Suggested question for an AI
"These are VPX 10.9 -Audit logs from a vPin migrated from VPX 10.8. Group the problems by cause,
say which tables are likely to fail or misbehave in play, and how to fix each kind of problem."
"""


def build_logs_zip(layout: lay.Vpx109Layout, tables: dict[str, Any], *, version: str = "") -> tuple[bytes, int]:
    """All audit logs + a summary in one ZIP. ``tables`` is the status file's ``tables``. Returns
    ``(zip bytes, number of logs)``."""

    out = io.BytesIO()
    logs = 0
    sheet = io.StringIO()
    w = csv.writer(sheet)
    w.writerow(["table", "audit status", "to check", "may stutter", "notes (safe to ignore)", "errors (VPX's count)", "warnings (VPX's count)",
                "seconds", "vpx version", "audited at", "result", "log file", "findings"])
    seen: set[str] = set()
    audit_dir = lay.work_dir(layout, "Audit") if layout.root else None
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for stem in sorted(tables, key=str.casefold):
            entry = tables.get(stem) or {}
            a = reclassify(entry.get("audit")) or {}
            name = ""
            log = Path(str(a.get("log") or "")) if a.get("log") else None
            if log is not None and log.is_file():
                name = "logs/" + log.name
                if name not in seen:
                    z.write(log, name)
                    seen.add(name)
                    logs += 1
            w.writerow([stem, a.get("status", "not audited"), a.get("problem", ""), a.get("stutter", ""), a.get("info", ""), a.get("errors", ""),
                        a.get("warnings", ""), a.get("seconds", ""), a.get("vpx_build") or a.get("vpx_version", ""), a.get("at", ""),
                        entry.get("result", ""), name, " | ".join(a.get("findings") or [])])
        # logs on disk that the status file does not know (an older or reset progress file)
        if audit_dir is not None and audit_dir.is_dir():
            for log in sorted(audit_dir.glob("*.log")):
                name = "logs/" + log.name
                if name not in seen:
                    z.write(log, name)
                    seen.add(name)
                    logs += 1
        z.writestr("summary.csv", sheet.getvalue())
        import vpx109_audit_report as arep

        z.writestr("audit-report.md", arep.build_report(tables, version=version)["markdown"])
        z.writestr("README.txt", ZIP_README.format(version=version, when=datetime.now().isoformat(timespec="minutes")))
    return out.getvalue(), logs


# --------------------------------------------------------------------------- web handler


def handle_post(
    core: Any,
    state: Any,
    job: Any,
    path: str,
    body: dict[str, Any],
    load_status: Callable[[Any], dict[str, Any]],
    save_status: Callable[[Any, Any, dict[str, Any]], None],
) -> dict[str, Any]:
    if path != "/api/guide/audit-run":
        raise ValueError("Unknown request.")
    layout = lay.layout_from_paths(state.paths)
    if not layout.root or not (Path(layout.root) / lay.EXE_NAME).is_file():
        raise ValueError("Install VPX 10.9 first (step 4): the audit runs the installed VPX.")
    blockers = inst.running_blockers()
    if blockers:
        raise ValueError("Close " + ", ".join(blockers) + " first: the audit must not run next to VPX or Popper.")
    dest = Path(state.paths.get("dest_tables") or "")
    stems_req = body.get("stems")
    force = bool(body.get("force"))
    timeout = int(body.get("timeout") or DEFAULT_TIMEOUT)
    version = str(inst.read_marker(Path(layout.root)).get("version") or "")
    import vpx109_wizard as wiz

    tables = [d for d in wiz.table_dirs(dest)]
    if isinstance(stems_req, list):
        wanted = {str(s) for s in stems_req}
        tables = [d for d in tables if d.name in wanted]
    if not tables:
        raise ValueError("No migrated tables to audit.")
    pref = prepare_audit_pref(core, layout)

    def work(progress: Callable[[int, int, str], None], cancelled: Callable[[], bool]) -> Any:
        done = skipped = 0
        counts = {"errors": 0, "warnings": 0, "timeout": 0, "failed": 0}
        for idx, d in enumerate(tables, start=1):
            if cancelled():
                break
            progress(idx - 1, len(tables), f"Auditing {d.name} ({idx}/{len(tables)})")
            vpx = next((p for p in sorted(d.glob("*.vpx"))), None)
            if vpx is None:
                continue
            data = load_status(state)
            prev = data["tables"].get(d.name, {}).get("audit")
            if not force and up_to_date(prev, vpx, version):
                skipped += 1
                continue
            rec = run_one(layout, pref, vpx, d.name, timeout=timeout, cancelled=cancelled, vpx_version=version)
            if rec.get("status") == "cancelled":
                break
            data = load_status(state)
            entry = data["tables"].setdefault(d.name, {})
            entry["audit"] = rec
            # the audit only informs; the Result stays the user's verdict
            save_status(core, state, data)
            done += 1
            counts["errors"] += int(rec.get("errors") or 0)
            counts["warnings"] += int(rec.get("warnings") or 0)
            if rec.get("status") in {"timeout", "failed"}:
                counts[rec["status"]] += 1
        progress(len(tables), len(tables), f"Audited {done}, skipped {skipped} unchanged.")
        return {"audited": done, "skipped": skipped, **counts}

    job.start("audit", work)
    return {"started": True, "tables": len(tables)}


# --------------------------------------------------------------------------- self test


FAKE_VPX = r'''#!/usr/bin/env python3
import sys, time, pathlib
args = sys.argv[1:]
pref = pathlib.Path(args[args.index("-PrefPath") + 1])
vpx = pathlib.Path(args[args.index("-Audit") + 1])
name = vpx.stem
log = pref / "vpinball.log"
if name.startswith("Hang"):
    time.sleep(60)
elif name.startswith("NoBlock"):
    log.write_text("[1] starting\n[2] loaded table\n", encoding="utf-8")
elif name.startswith("Clean"):
    log.write_text("[1] starting\n[2] Table audit:\n[3] No issue identified.\n", encoding="utf-8")
else:
    log.write_text("[1] starting\n[2] Table audit:\n[3] Error: duplicate declaration of 'x'\n[4] Warning: negative light intensity\n[5] Warning: Execute used\n", encoding="utf-8")
'''


def self_test(core: Any) -> None:
    import stat
    import tempfile

    # ---- parser
    clean = parse_audit_log("a\nTable audit:\nNo issue identified.\n")
    assert clean == {"status": "ok", "errors": 0, "warnings": 0, "findings": [], "problem": 0, "stutter": 0, "info": 0}, clean
    # real VPX 10.9 lines: sorted into check / stutter / notes
    real = parse_audit_log(
        "2026-12-19 18:32:57.649 INFO  [Main] [VPApp::InitInstance@354] Starting VPX - v10.9.0 Beta (Rev. 7328 (01908a0fb), windows BGFX 64bits)\n"
        "2026-12-19 18:32:57.663 ERROR [Main] [PinTable::LoadGameFromVPXStorage@1886] Table hash mismatch over 80 bytes\n"
        "2026-12-19 18:32:57.665 INFO  [Main] [PinTable::AuditTable@5382] Table audit:\n"
        ". Error: sound 'drain' is used for playfield physical sound but has multiple channels (not mono).\n"
        ". sound 'coin' is not stored in the 'Ogg Opus' format, which is much more compact\n"
        ". Warning: Part 'CorTimer' uses a timer with a very short period of 10ms, below a 60FPS framerate.\n"
        ". Error: Duplicate declaration of 'vol' in script at line 991\n"
        ". Error: sound 'fx1' could not be decoded (invalid or unsupported file)\n"
        ". Warning: Ball uses legacy 'spherical mapping', it will be rendered like a 2D object\n"
        ". Total image size: 0 B in VPX file, at least 0 B in GPU memory when played\n"
        ". Total image size: 900 MiB in VPX file, at least 6.9 GiB in GPU memory when played\n"
        ". Warning: Something new that nobody knows\n"
        "2026-12-19 18:32:57.665 INFO  [Main] [WinMain@307] Closing VPX...\n")
    assert real["errors"] == 3 and real["warnings"] == 3, real
    assert (real["problem"], real["stutter"], real["info"]) == (5, 2, 4), real
    assert real["findings"][0].startswith("[check] The table loaded empty") and real["findings"][-1].startswith(".")
    assert any("Loading: Table hash mismatch" in f for f in real["findings"]) and not any("Closing VPX" in f for f in real["findings"])
    assert vpx_build("Starting VPX - v10.9.0 Beta (Rev. 7328 (01908a0fb), windows") == "10.9.0 Beta Rev. 7328"
    assert vpx_build("Starting VPX - v10.9.1 (Rev. 8000 (x))") == "10.9.1 Rev. 8000" and vpx_build("nothing") == ""
    mixed = parse_audit_log("x\n[1] Table audit:\n[2] Error: e1\n[3] Warning: w1\n[4] warning: w2\n[5] note something\n")
    assert mixed["errors"] == 1 and mixed["warnings"] == 2 and len(mixed["findings"]) == 4, mixed
    assert parse_audit_log("only startup lines\n")["status"] == "failed"
    assert parse_audit_log("Error: before the audit block\nTable audit:\nNo issue identified.\n")["errors"] == 0

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        root = base / "vPinball"
        pref = root / "Settings" / "10.9"
        pref.mkdir(parents=True)
        (pref / lay.INI_NAME).write_text("[Player]\nSyncMode = 1\n", encoding="utf-8")
        layout = lay.layout_from_values(str(root), "")
        fake = root / "fake_vpx.py"
        fake.write_text(FAKE_VPX, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)

        audit_pref = prepare_audit_pref(core, layout)
        txt = (audit_pref / lay.INI_NAME).read_text(encoding="utf-8")
        assert "EnableLog = 1" in txt and "SyncMode = 1" in txt
        assert "EnableLog" not in (pref / lay.INI_NAME).read_text(encoding="utf-8"), "real settings stay untouched"

        def table(name: str) -> Path:
            d = root / "Tables" / name
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{name}.vpx").write_bytes(b"V" * 7)
            return d / f"{name}.vpx"

        exe = str(fake)  # a script with a shebang and the exec bit stands in for VPinballX_BGFX64.exe

        def run(name: str, **kw: Any) -> dict[str, Any]:
            # the audit starts [exe, ...]; make that a real executable file
            return run_one(layout, audit_pref, table(name), name, exe=exe, **kw)

        rec = run("Twilight", vpx_version="10.9.0-1")
        assert rec["status"] == "ok" and rec["errors"] == 1 and rec["warnings"] == 2, rec
        assert Path(rec["log"]).is_file() and "duplicate declaration" in Path(rec["log"]).read_text(encoding="utf-8")
        assert Path(rec["log"]).parent == root / "Audit"
        assert run("Clean One")["errors"] == 0
        nb = run("NoBlock")
        assert nb["status"] == "failed" and nb["findings"]
        assert not (pref / LOG_NAME).exists(), "the real settings folder gets no log"
        started = time.time()
        hung = run("Hang", timeout=1)
        assert hung["status"] == "timeout" and time.time() - started < 10, hung
        cancelled = run_one(layout, audit_pref, table("Hang2"), "Hang2", exe=exe, cancelled=lambda: True)
        assert cancelled == {"status": "cancelled"}
        # a missing exe is a failed record, not a crash
        gone = run_one(layout, audit_pref, table("Twilight2"), "Twilight2", exe=str(root / "nope.exe"))
        assert gone["status"] == "failed"

        # export: every log + summary.csv + README.txt in one ZIP
        (root / "Audit" / "Old Table.log").write_text("Table audit:\nNo issue identified.\n", encoding="utf-8")
        blob, n = build_logs_zip(layout, {"Twilight": {"audit": rec, "result": "works"}, "Never": {}}, version="t")
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            names = set(z.namelist())
            assert {"summary.csv", "README.txt", "logs/Twilight.log", "logs/Old Table.log"} <= names, names
            summ = z.read("summary.csv").decode("utf-8")
            assert "Twilight,ok,3,0,0,1,2" in summ and "works" in summ and "Never,not audited" in summ, summ
            assert "duplicate declaration" in z.read("logs/Twilight.log").decode("utf-8")
        assert n >= 2

        # unchanged tables are skipped; a changed one or a new VPX release is audited again
        vpx = root / "Tables" / "Twilight" / "Twilight.vpx"
        os.utime(vpx, (rec["mtime"], rec["mtime"]))
        assert up_to_date(rec, vpx, "10.9.0-1")
        assert not up_to_date(rec, vpx, "10.9.0-2")
        vpx.write_bytes(b"CHANGED")
        os.utime(vpx, (1, 1))
        assert not up_to_date(rec, vpx, "10.9.0-1")
        assert not up_to_date(None, vpx, "x")
    print("vpx109_audit self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
