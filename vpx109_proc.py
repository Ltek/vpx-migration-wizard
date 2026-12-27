"""Keep helper programs from flashing console windows.

The wizard runs under ``pythonw`` (no console of its own).  On Windows a console program started from
such a process gets a brand-new console window for as long as it runs, so every ``tasklist``,
``vpxtool`` or ``powershell`` call flashed one.  ``hidden()`` returns the ``subprocess`` keyword
arguments that suppress it; elsewhere it returns nothing.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

_CREATE_NO_WINDOW = 0x08000000
_STARTF_USESHOWWINDOW = 0x00000001


def hidden(**extra: Any) -> dict[str, Any]:
    """``creationflags`` + a hidden ``startupinfo`` on Windows; just ``extra`` elsewhere."""

    kw: dict[str, Any] = dict(extra)
    if os.name != "nt":
        return kw
    kw["creationflags"] = int(kw.get("creationflags", 0)) | getattr(subprocess, "CREATE_NO_WINDOW", _CREATE_NO_WINDOW)
    si_cls = getattr(subprocess, "STARTUPINFO", None)
    if si_cls is not None and "startupinfo" not in kw:
        si = si_cls()
        si.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", _STARTF_USESHOWWINDOW)
        si.wShowWindow = 0  # SW_HIDE
        kw["startupinfo"] = si
    return kw


def self_test(core: Any = None) -> None:
    import ast

    # off Windows nothing is added; on Windows the no-window flag is set and caller flags are kept
    if os.name != "nt":
        assert hidden() == {} and hidden(timeout=3) == {"timeout": 3}
    else:
        kw = hidden(creationflags=0x200)
        assert kw["creationflags"] & 0x08000000 and kw["creationflags"] & 0x200
        assert kw["startupinfo"].wShowWindow == 0

    # every subprocess.run / Popen call in the wizard's own modules goes through hidden()
    # (the selfupdate helper is deliberately detached with its own flags and a minimised window)
    root = Path(__file__).resolve().parent
    bad: list[str] = []
    for path in sorted(root.glob("*.py")):
        if path.name in ("vpx109_proc.py", "vpx109_selfupdate.py"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            if not (isinstance(f, ast.Attribute) and f.attr in ("run", "Popen", "check_output", "check_call", "call")
                    and isinstance(f.value, ast.Name) and f.value.id == "subprocess"):
                continue
            ok = any(
                (k.arg is None and "hidden" in ast.dump(k.value)) or (k.arg == "creationflags")
                for k in node.keywords
            )
            if not ok:
                bad.append(f"{path.name}:{node.lineno}")
    # the audit helper script is a string written for VPX, not a call; xdg-open/open are non-Windows
    bad = [b for b in bad if not b.startswith("migrate_vpx109_ui.py") or b.split(":")[1] not in _NON_WINDOWS_LINES(root)]
    assert not bad, "subprocess call without vpx109_proc.hidden(): " + ", ".join(bad)


def _NON_WINDOWS_LINES(root: Path) -> set[str]:
    """Line numbers of the macOS/Linux ``open`` / ``xdg-open`` calls in the UI module."""

    out: set[str] = set()
    for i, line in enumerate((root / "migrate_vpx109_ui.py").read_text(encoding="utf-8").splitlines(), 1):
        if 'Popen(["open"' in line or 'Popen(["xdg-open"' in line:
            out.add(str(i))
    return out
