#!/usr/bin/env python3
"""VPX Migration Wizard: stop the web server when the browser page is closed.

Every open wizard page sends a heartbeat (``/api/guide/heartbeat?tab=<id>``) and, when it is
closed, a goodbye (``/api/guide/bye?tab=<id>``).  The server stops when no page is open:

* a few seconds after the last page said goodbye (a reload says goodbye and comes straight back, so
  there is a grace period), or
* when no page has sent a heartbeat for a while (the browser crashed or the PC slept).  Browsers slow
  timers in background tabs to about once a minute, so this wait is longer than that.

It never stops while a scan, migration, install, download or audit is running, and never before the
first page has opened.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable

HEARTBEAT_SECONDS = 15  # what the page sends (the browser may slow it to about 60 s in a background tab)
IDLE_SECONDS = 180  # no heartbeat from any page for this long: stop
GRACE_SECONDS = 15  # after the last page said goodbye: wait this long for a reload


class AutoStop:
    def __init__(
        self,
        stop: Callable[[], None],
        busy: Callable[[], bool] = lambda: False,
        *,
        idle: float = IDLE_SECONDS,
        grace: float = GRACE_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        say: Callable[[str], None] = print,
    ) -> None:
        self.stop, self.busy, self.idle, self.grace, self.clock, self.say = stop, busy, idle, grace, clock, say
        self.lock = threading.Lock()
        self.tabs: dict[str, float] = {}  # tab id -> last heartbeat
        self.seen = False  # a page has opened at least once
        self.last_bye: float | None = None
        self.stopped = False

    def beat(self, tab: str) -> None:
        with self.lock:
            self.tabs[str(tab or "?")[:64]] = self.clock()
            self.seen = True
            self.last_bye = None

    def bye(self, tab: str) -> None:
        with self.lock:
            self.tabs.pop(str(tab or "?")[:64], None)
            if not self.tabs:
                self.last_bye = self.clock()

    def should_stop(self) -> str:
        """The reason to stop now, or ``""``."""

        with self.lock:
            if self.stopped or not self.seen:
                return ""
            now = self.clock()
            for t, at in list(self.tabs.items()):
                if now - at > self.idle:
                    del self.tabs[t]
            if self.tabs:
                return ""
            if self.last_bye is not None and now - self.last_bye < self.grace:
                return ""
        if self.busy():
            return ""
        return "the browser page was closed" if self.last_bye is not None else "no browser page has been open for a while"

    def tick(self) -> bool:
        why = self.should_stop()
        if not why:
            return False
        with self.lock:
            if self.stopped:
                return False
            self.stopped = True
        self.say(f"Stopping the wizard: {why}. Start it again with run_migrator_ui.bat; your progress is saved.")
        self.stop()
        return True

    def run(self, every: float = 2.0) -> threading.Thread:
        def loop() -> None:
            while not self.stopped:
                time.sleep(every)
                try:
                    self.tick()
                except Exception:  # noqa: BLE001 - never take the server down by accident
                    pass

        t = threading.Thread(target=loop, daemon=True, name="wizard-autostop")
        t.start()
        return t


def state_busy(state: Any) -> bool:
    """A scan / migration (original page) or a wizard job (install, download, audit, check) is running."""

    try:
        if (getattr(state, "job", None) or {}).get("status") == "running":
            return True
        job = getattr(state, "_guide_job", None)
        return bool(job is not None and job.snapshot().get("status") == "running")
    except Exception:  # noqa: BLE001
        return True  # when unsure, keep running


HEARTBEAT_JS = r"""<script id="wizard-heartbeat">
(function () {
  const tab = Math.random().toString(36).slice(2) + Date.now().toString(36);
  const beat = () => fetch('/api/guide/heartbeat?tab=' + tab, {cache:'no-store'}).catch(() => {});
  beat(); setInterval(beat, __EVERY__ * 1000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) beat(); });
  window.addEventListener('pagehide', () => { try { fetch('/api/guide/bye?tab=' + tab, {keepalive:true, cache:'no-store'}); } catch (e) {} });
})();
</script>""".replace("__EVERY__", str(HEARTBEAT_SECONDS))


def with_heartbeat(page: str) -> str:
    return page.replace("</body>", HEARTBEAT_JS + "</body>", 1) if "</body>" in page else page + HEARTBEAT_JS


# --------------------------------------------------------------------------- self test


def self_test(core: Any = None) -> None:
    now = [1000.0]
    stopped: list[str] = []
    busy = [False]
    a = AutoStop(lambda: stopped.append("x"), lambda: busy[0], idle=180, grace=15, clock=lambda: now[0], say=lambda m: None)
    assert a.should_stop() == "", "never before a page opened"
    now[0] += 1000
    assert not a.tick()
    a.beat("t1")
    now[0] += 100
    assert not a.tick()
    # a reload: goodbye, then a new tab within the grace period
    a.bye("t1")
    now[0] += 5
    assert not a.tick()
    a.beat("t2")
    now[0] += 30
    assert not a.tick()
    # two tabs: closing one keeps running
    a.beat("t3")
    a.bye("t2")
    now[0] += 60
    assert not a.tick()
    # last tab closed: stops after the grace period, but not while a job runs
    a.bye("t3")
    now[0] += 20
    busy[0] = True
    assert not a.tick()
    busy[0] = False
    assert a.tick() and stopped == ["x"] and not a.tick(), "stops once"
    # the browser vanished without a goodbye: stops after the idle time
    b = AutoStop(lambda: stopped.append("y"), clock=lambda: now[0], say=lambda m: None)
    b.beat("z")
    now[0] += 179
    assert not b.tick()
    now[0] += 2
    assert b.should_stop() == "no browser page has been open for a while" and b.tick()
    assert "wizard-heartbeat" in with_heartbeat("<html><body></body></html>") and "/api/guide/bye" in HEARTBEAT_JS

    class _J:
        def __init__(self, st: str) -> None:
            self.st = st

        def snapshot(self) -> dict[str, str]:
            return {"status": self.st}

    class _S:
        job = {"status": "idle"}
        _guide_job = _J("idle")

    s = _S()
    assert not state_busy(s)
    s._guide_job = _J("running")
    assert state_busy(s)
    s._guide_job, s.job = _J("done"), {"status": "running"}
    assert state_busy(s)
    print("vpx109_autostop self-test passed")


if __name__ == "__main__":
    self_test()
