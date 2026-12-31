#!/usr/bin/env python3
"""VPX Migration Wizard: copy long paths and files another program holds for a moment (Windows).

- ``ext(path)``: an absolute path of 240 characters or more, written the way Windows takes paths over its 260-character
  limit (``\\\\?\\C:\\...``, or ``\\\\?\\UNC\\server\\share\\...`` for a network path).  Other paths come back unchanged,
  and so does every path off Windows.
- ``extended(transfer)``: the same for a ``Transfer``'s source and destination.
- ``retry(fn)``: run ``fn``; when Windows says the file is in use (antivirus, the indexer, a preview) wait a moment and
  try again, a few times, before the error is let through.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import dataclasses
import os
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

T = TypeVar("T")
THRESHOLD = 240  # a path this long, plus the temporary name a copy uses, can pass 260
TRIES = 5
PAUSE = 0.5
IN_USE = {5, 32, 33}  # access denied, sharing violation, lock violation


def ext_text(raw: str, *, windows: bool | None = None) -> str:
    """``raw`` as an extended-length path when it is long, else unchanged."""

    on_windows = os.name == "nt" if windows is None else windows
    if not on_windows or len(raw) < THRESHOLD or raw.startswith("\\\\?\\"):
        return raw
    norm = os.path.normpath(raw) if windows is None else raw.replace("/", "\\")
    if norm.startswith("\\\\"):
        return "\\\\?\\UNC\\" + norm.lstrip("\\")
    if len(norm) > 1 and norm[1] == ":":
        return "\\\\?\\" + norm
    return raw


def ext(path: Path | str) -> Path:
    """``path`` ready for a long copy (a ``Path``)."""

    text = ext_text(os.path.abspath(str(path)) if os.name == "nt" else str(path))
    return Path(text)


def extended(transfer: Any) -> Any:
    """The transfer with its paths made long-path safe; the same object when none is long."""

    changes: dict[str, Any] = {}
    for name in ("source", "dest"):
        p = getattr(transfer, name, None)
        if p is not None:
            e = ext(p)
            if str(e) != str(p):
                changes[name] = e
    return dataclasses.replace(transfer, **changes) if changes else transfer


def in_use(exc: BaseException) -> bool:
    """The error is Windows saying another program has the file open."""

    return isinstance(exc, PermissionError) or getattr(exc, "winerror", None) in IN_USE


def retry(fn: Callable[[], T], *, tries: int = TRIES, pause: float = PAUSE, sleep: Callable[[float], None] = time.sleep) -> T:
    """``fn()``, tried again after a pause while the file is in use; the last error is raised."""

    for attempt in range(1, tries + 1):
        try:
            return fn()
        except OSError as exc:
            if attempt >= tries or not in_use(exc):
                raise
            sleep(pause * attempt)
    raise AssertionError("unreachable")


def self_test() -> None:
    import types

    deep = "C:\\" + "\\".join(["folder" * 6] * 8) + "\\table.vpx"
    assert len(deep) >= THRESHOLD
    assert ext_text(deep, windows=True) == "\\\\?\\" + deep
    assert ext_text("\\\\nas\\share\\" + "x" * 250, windows=True).startswith("\\\\?\\UNC\\nas\\share\\")
    assert ext_text("C:\\short\\a.vpx", windows=True) == "C:\\short\\a.vpx"
    assert ext_text("\\\\?\\C:\\already", windows=True) == "\\\\?\\C:\\already"
    assert ext_text(deep, windows=False) == deep
    short = types.SimpleNamespace(source=Path("a"), dest=Path("b"))
    assert extended(short) is short

    @dataclasses.dataclass
    class Tr:
        source: Path | None
        dest: Path

    t = Tr(Path("/x/a"), Path("/x/b"))
    assert extended(t) is t  # off Windows nothing changes

    calls: list[int] = []
    waits: list[float] = []

    def flaky() -> str:
        calls.append(1)
        if len(calls) < 3:
            raise PermissionError("in use")
        return "ok"

    assert retry(flaky, sleep=waits.append) == "ok" and len(calls) == 3 and waits == [0.5, 1.0]
    try:
        retry(lambda: (_ for _ in ()).throw(PermissionError("always")), tries=2, sleep=lambda s: None)
        raise AssertionError("a permanent lock was swallowed")
    except PermissionError:
        pass
    boom = [0]

    def missing() -> None:
        boom[0] += 1
        raise FileNotFoundError("gone")

    try:
        retry(missing, sleep=lambda s: None)
        raise AssertionError
    except FileNotFoundError:
        assert boom[0] == 1  # an error that is not a lock is not retried
    print("  fsops self-test passed")
