#!/usr/bin/env python3
"""VPX Migration Wizard: history of what each check found, and why it changed.

Every check the wizard shows (each step's state and To do list, and each Health Check section) reports its open
items as ``{key: text}``: the key names the item (``[Backglass] BackglassDisplay``), the text says what is wrong
right now ("is 'HDMI-1 [2560, 0]', wanted 'K3A8F HDMI [2560, 0]'").  ``observe`` compares that with the last
time the same check ran and records what changed:

- ``needs`` an item that was not open before (with what is wrong),
- ``resolved`` an item that was open and is not any more,
- ``changed`` an open item whose details changed (old and new).

The changes go to ``wizard-history.log`` (one line each, next to the progress file, started over past 1 MB) and
to the last 400 entries kept for the page (``/api/guide/history``: each step shows its own).  The state of each
check is kept in ``wizard-history.json`` next to it, so a restart compares with the run before it.  The first
time a check runs nothing is recorded as new (there is nothing to compare with): its open items are listed once
as ``first`` entries.  Reads only; standard library only (Python 3.9+).
"""

from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

LOG_NAME = "wizard-history.log"
SNAP_NAME = "wizard-history.json"
MAX_LOG = 1024 * 1024
KEEP = 400
_LOCK = threading.Lock()

# section id -> (label, step id)
SECTIONS: dict[str, tuple[str, str]] = {
    "place": ("Place the windows", "settings"),
    "ini-fixes": ("VPinballX.ini settings to fix", "settings"),
    "ini-clean": ("Settings file clean-up", "settings"),
    "input-drift": ("Sync VPX settings", "settings"),
    "table-ini": ("Table settings carried over from 10.8", "settings"),
    "pupdmd": ("DMD & FullDMD: tables with a PuP pack", "settings"),
    "medialoop": ("DMD & FullDMD: tables without a PuP pack (MediaLoop)", "settings"),
    "nix": ("ScoreView layouts (.nix)", "settings"),
    "b2sart": ("DMD screen: backglass art", "settings"),
    "dmd-positions": ("DMD positions from dmddevice.ini (10.8)", "settings"),
}


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class History:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.log = folder / LOG_NAME
        self.snap_path = folder / SNAP_NAME
        try:
            data = json.loads(self.snap_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        self.snap: dict[str, dict[str, str]] = data.get("snap", {}) if isinstance(data, dict) else {}
        self.entries: list[dict[str, str]] = data.get("entries", []) if isinstance(data, dict) else []

    def _save(self) -> None:
        try:
            tmp = self.snap_path.with_name(self.snap_path.name + ".tmp")
            tmp.write_text(json.dumps({"snap": self.snap, "entries": self.entries[-KEEP:]}, indent=1), encoding="utf-8")
            tmp.replace(self.snap_path)
        except OSError:
            pass

    def _write(self, lines: list[str]) -> None:
        try:
            if self.log.is_file() and self.log.stat().st_size > MAX_LOG:
                self.log.unlink()
            with open(self.log, "a", encoding="utf-8") as fh:
                for line in lines:
                    fh.write(line + "\n")
        except OSError:
            pass

    def observe(self, section: str, label: str, step: str, items: dict[str, str], cause: str = "") -> list[dict[str, str]]:
        """Record what changed in ``section`` since it last ran.  Returns the new entries."""

        items = {str(k): str(v) for k, v in items.items()}
        with _LOCK:
            first = section not in self.snap
            old = self.snap.get(section, {})
            new: list[dict[str, str]] = []
            at = _now()

            def add(kind: str, key: str, text: str) -> None:
                new.append({"at": at, "section": section, "label": label, "step": step, "kind": kind, "key": key, "text": text,
                            **({"cause": cause} if cause else {})})

            if first:
                for k, v in items.items():
                    add("first", k, v)
            else:
                for k, v in items.items():
                    if k not in old:
                        add("needs", k, v)
                    elif old[k] != v:
                        add("changed", k, f"{v} (before: {old[k]})")
                for k, v in old.items():
                    if k not in items:
                        add("resolved", k, v)
            self.snap[section] = items
            if new or first:
                self.entries.extend(new)
                self.entries = self.entries[-KEEP:]
                self._save()
                word = {"first": "open (first check)", "needs": "NEEDS ATTENTION", "changed": "CHANGED", "resolved": "resolved"}
                # many items with the same finding (one setting behind 100 tables): one line naming them all
                groups: dict[tuple[str, str], list[dict[str, str]]] = {}
                for e in new:
                    groups.setdefault((e["kind"], e["text"]), []).append(e)
                lines = []
                for (kind, text), es in groups.items():
                    tail = f"  [{cause}]" if cause else ""
                    if len(es) > 5:
                        lines.append(f"{es[0]['at']}  {label}: {word[kind]}: {len(es)} items: {text}: " + ", ".join(x["key"] for x in es) + tail)
                    else:
                        lines += [f"{x['at']}  {label}: {word[kind]}: {x['key']}" + (f": {x['text']}" if x["text"] and x["text"] != x["key"] else "") + tail for x in es]
                self._write(lines)
            return new

    def recent(self, step: str | None = None, limit: int = 60) -> list[dict[str, str]]:
        with _LOCK:
            out = [e for e in self.entries if step is None or e.get("step") == step]
        return list(reversed(out[-limit:]))


def of(state: Any, folder: Callable[[Any], Path]) -> History:
    h = getattr(state, "_history", None)
    if h is None:
        h = History(folder(state))
        state._history = h
    return h


# --------------------------------------------------------------------------- what each check reports


def _rect(r: Any) -> str:
    return f"{r[0]}, {r[1]}, {r[2]} x {r[3]}" if isinstance(r, (list, tuple)) and len(r) == 4 else str(r or "-")


def items_for(path: str, res: Any) -> tuple[str, dict[str, str]] | None:
    """``(section, {key: text})`` for a check's result, or ``None`` when the path is not a check."""

    if not isinstance(res, dict):
        return None
    if path == "/api/guide/display-place-plan":
        if not res.get("ok"):
            return "place", ({"cannot place": str(res.get("reason") or "")} if res.get("reason") else {})
        cur = res.get("current") or {}
        return "place", {f"[{sec}] {k}": f"is '{(cur.get(sec) or {}).get(k, '') or '(unset)'}', wanted '{v or '(removed)'}'"
                         for sec, kv in (res.get("updates") or {}).items() for k, v in kv.items()}
    if path == "/api/check-vpx109-ini":
        chk = res.get("vpx109_ini_check") or {}
        out = {}
        for fx in chk.get("fixes") or []:
            if fx.get("needs_fix") and int(fx.get("tier") or 9) <= 2:
                cur = fx.get("current") or {}
                out[str(fx.get("title") or fx.get("id"))] = "; ".join(f"[{fx.get('section')}] {k} is '{cur.get(k, '(unset)')}', wanted '{v}'"
                                                                    for k, v in (fx.get("updates") or {}).items())
        if chk.get("error"):
            out["error"] = str(chk["error"])
        return "ini-fixes", out
    if path == "/api/guide/ini-clean-scan":
        return "ini-clean", {f"[{f.get('section')}] {f.get('key')} ({f.get('kind')})": str(f.get("why") or "") for f in res.get("findings") or []}
    if path == "/api/guide/input-drift":
        if not res.get("found") or res.get("kept"):
            return "input-drift", {}
        return "input-drift", {f"[{d.get('section')}] {d.get('key')}": f"default location '{d.get('appdata')}', custom location '{d.get('unified')}'"
                               for d in res.get("diffs") or []}
    if path == "/api/guide/table-ini-review":
        out = {f"{w.get('table')}: 10.8 window settings": ", ".join(w.get("keys") or []) for w in res.get("windows") or []}
        for t in (res.get("default_cfg") or {}).get("missing") or []:
            out[f"{t}: no PinMAME default.cfg"] = "pinmame\\cfg\\default.cfg is missing"
        for t in res.get("ties_tables") or []:
            out[f"{t.get('table')}: tied renderer priorities"] = json.dumps(t.get("ties"), sort_keys=True)
        for t in res.get("ties_global") or []:
            out[f"VPinballX.ini: tied renderer priorities ({t.get('window')})"] = json.dumps(t, sort_keys=True)
        return "table-ini", out
    if path in {"/api/guide/pupdmd-review", "/api/guide/medialoop-review"}:
        sec = "pupdmd" if "pupdmd" in path else "medialoop"
        if not res.get("ok"):
            return sec, {}
        out = {f"{r.get('table')}": "; ".join(r.get("issues") or []) for r in res.get("fix") or []}
        for r in res.get("restore") or []:
            out[f"{r.get('table')}: position set by hand replaced"] = f"now {r.get('now')}, set by hand {r.get('mine')} (backup {r.get('at', '')})"
        g = res.get("global") or {}
        if g.get("needs"):
            out["VPinballX.ini"] = (f"[ScoreView] Priority.PUP = {g.get('pup')}, needs {g.get('set_to')}" if sec == "pupdmd"
                                    else "; ".join(f"[{s}] " + ", ".join(f"{k} = {v}" for k, v in kv.items()) for s, kv in (g.get("updates") or {}).items()))
        pi = res.get("plugin") or {}
        if sec == "medialoop" and pi and not pi.get("installed"):
            out["MediaLoop plugin"] = "not installed"
        return sec, out
    if path == "/api/guide/nix-review":
        out = {f"{i.get('table') or i.get('file')}: {i.get('kind')}": f"{i.get('status')}: " + "; ".join(i.get("problems") or [])
               for i in res.get("items") or [] if i.get("status") != "ok"}
        return "nix", out
    if path == "/api/guide/b2sart-review":
        if not res.get("ok"):
            return "b2sart", {}
        return "b2sart", {f"{r.get('table')}: empty DMD window": str(r.get("why") or r.get("text") or "") for r in res.get("empty") or []}
    if path == "/api/guide/dmd-report":
        if not res.get("scanned"):
            return "dmd-positions", {}
        return "dmd-positions", {f"{r.get('table')}": str(r.get("text") or "") for r in res.get("rows") or [] if r.get("verdict") == "migrate"}
    return None


def observe_result(h: History, path: str, res: Any, cause: str = "") -> None:
    got = items_for(path, res)
    if got is None:
        return
    sec, items = got
    label, step = SECTIONS.get(sec, (sec, "settings"))
    h.observe(sec, label, step, items, cause)


def observe_steps(h: History, steps: list[dict[str, Any]], cause: str = "") -> None:
    """Each step's state and the To do items not done, as one check per step."""

    for s in steps:
        items = {f"step {s.get('id')} state": f"{s.get('state')}: {s.get('summary', '')}"} if s.get("state") != "done" else {}
        for it in s.get("items") or []:
            if not it.get("done"):
                items[str(it.get("text"))] = str(it.get("hint") or "")
        h.observe(f"step:{s.get('id')}", str(s.get("label") or s.get("id")), str(s.get("id")), items, cause)


# --------------------------------------------------------------------------- self test


def self_test(core: Any = None) -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        h = History(Path(td))
        plan = {"ok": True, "updates": {}, "current": {}}
        assert observe_result(h, "/api/guide/display-place-plan", plan) is None and not h.recent()
        plan2 = {"ok": True, "updates": {"Backglass": {"BackglassDisplay": "K3A8F HDMI [2560, 0]"}}, "current": {"Backglass": {"BackglassDisplay": "HDMI-1 [2560, 0]"}}}
        observe_result(h, "/api/guide/display-place-plan", plan2, cause="after VPX update")
        e = h.recent("settings")[0]
        assert e["kind"] == "needs" and e["key"] == "[Backglass] BackglassDisplay" and "HDMI-1" in e["text"] and "K3A8F" in e["text"], e
        log = (Path(td) / LOG_NAME).read_text(encoding="utf-8")
        assert "Place the windows: NEEDS ATTENTION: [Backglass] BackglassDisplay: is 'HDMI-1 [2560, 0]', wanted 'K3A8F HDMI [2560, 0]'" in log and "[after VPX update]" in log, log
        observe_result(h, "/api/guide/display-place-plan", plan)
        assert h.recent("settings")[0]["kind"] == "resolved"
        h2 = History(Path(td))  # a restart compares with the run before it
        assert h2.snap["place"] == {} and h2.recent("settings")[0]["kind"] == "resolved"
        observe_steps(h2, [{"id": "settings", "label": "Health Check", "state": "done", "summary": "ok", "items": [{"text": "A", "done": True}]}])
        observe_steps(h2, [{"id": "settings", "label": "Health Check", "state": "todo", "summary": "Still to do: A", "items": [{"text": "A", "done": False, "hint": "do A"}]}])
        kinds = [x["kind"] for x in h2.recent("settings")[:2]]
        assert kinds == ["needs", "needs"], h2.recent("settings")
        ini = {"vpx109_ini_check": {"fixes": [{"id": "sv", "title": "ScoreView", "tier": 1, "section": "ScoreView", "updates": {"Priority.PUP": "45"},
                                               "current": {"Priority.PUP": "10"}, "needs_fix": True}]}}
        assert items_for("/api/check-vpx109-ini", ini) == ("ini-fixes", {"ScoreView": "[ScoreView] Priority.PUP is '10', wanted '45'"})
        assert items_for("/api/guide/unknown", {}) is None
        many = {f"T{i}": "VPinballX.ini makes the DMD screen a window" for i in range(8)}
        h2.observe("medialoop", "MediaLoop", "settings", {})
        h2.observe("medialoop", "MediaLoop", "settings", many)
        assert "8 items: VPinballX.ini makes the DMD screen a window: T0, T1" in (Path(td) / LOG_NAME).read_text(encoding="utf-8")
    print("vpx109_history self-test passed")
