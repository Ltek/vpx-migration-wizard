#!/usr/bin/env python3
"""VPX Migration Wizard: running without a console window (``pythonw.exe``).

``run_migrator_ui.bat`` starts the wizard with ``pythonw`` so there is no window to close by accident.  ``pythonw``
has no console: ``setup()`` sends what the wizard prints to ``vpxwiz.log`` next to the wizard (started over once it
passes 1 MB), and shows a message box when the wizard stops on an error (a start that fails, for example a port in
use), so it never fails silently.  Does nothing in a normal console.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path
from typing import Any, TextIO

LOG_NAME = "vpxwiz.log"
MAX_BYTES = 1024 * 1024


def windowless() -> bool:
    exe = os.path.basename(sys.executable or "").casefold()
    return sys.stdout is None or exe in {"pythonw.exe", "pythonw"}


def log_path(app_dir: Path | None = None) -> Path:
    return (app_dir or Path(__file__).resolve().parent) / LOG_NAME


def _open(path: Path) -> TextIO:
    try:
        if path.is_file() and path.stat().st_size > MAX_BYTES:
            path.unlink()
    except OSError:
        pass
    return open(path, "a", encoding="utf-8", errors="replace", buffering=1)


def message_box(text: str, title: str = "VPX Migration Wizard") -> None:
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, text, title, 0x10)  # MB_ICONERROR
    except Exception:  # noqa: BLE001 - not on Windows: the log has it
        pass


def setup(force: bool = False, app_dir: Path | None = None) -> Path | None:
    """Redirect output to the log and report a fatal error in a message box, when running windowless."""

    if not (force or windowless()):
        return None
    path = log_path(app_dir)
    try:
        fh = _open(path)
    except OSError:
        return None
    sys.stdout = sys.stderr = fh
    from datetime import datetime

    print(f"\n==== VPX Migration Wizard started {datetime.now():%Y-%m-%d %H:%M:%S} (no console window) ====")

    def hook(kind: type[BaseException], exc: BaseException, tb: Any) -> None:
        if issubclass(kind, (KeyboardInterrupt, SystemExit)):
            return
        traceback.print_exception(kind, exc, tb, file=fh)
        message_box(f"The wizard stopped on an error:\n\n{exc}\n\nDetails are in {path}.\n"
                    "To see it in a window, start run_migrator_console.bat.")

    sys.excepthook = hook
    return path


def self_test(core: Any = None) -> None:
    import tempfile

    out, err, hook = sys.stdout, sys.stderr, sys.excepthook
    try:
        with tempfile.TemporaryDirectory() as td:
            p = setup(force=True, app_dir=Path(td))
            print("hello")
            sys.stdout.flush()
            sys.stdout.close()
            sys.stdout, sys.stderr = out, err
            assert p is not None and "hello" in p.read_text(encoding="utf-8") and "no console window" in p.read_text(encoding="utf-8")
            assert setup(app_dir=Path(td)) is None  # a normal console: nothing changes
    finally:
        sys.stdout, sys.stderr, sys.excepthook = out, err, hook
    print("vpx109_winlog self-test passed")
