#!/usr/bin/env python3
"""VPX Migration Wizard: the vPin's screens, and which display settings fit them.

VPX 10.9 has three extra outputs next to the playfield: Backglass, ScoreView (the DMD / score
display) and Topper.  Each is Disabled, Floating (its own window) or Embedded in the playfield
(``[ScoreView] ScoreViewOutput = 0 / 1 / 2``, and the same for Backglass and Topper).  Several
plugins can draw on each output (Nixie for DMDs and score displays, B2S, PinUp Player, and VPX's
own frontend).  VPX tries them from the highest ``Priority.<id>`` down and shows the first one
that has something to draw (``Player::OnAuxRendererChanged`` / ``Renderer::RenderAncillaryWindow``
in VPX 10.9.0).  A real DMD (ZeDMD, PIN2DMD, PinDMD3, Pixelcade) is driven by the DMDUtil plugin
and is not a Windows monitor.  VPX's own setup wizard gives the extra monitors, in order, to
Backglass, ScoreView and Topper.

This module detects the screens (Windows, PinUP Popper's screen roles, VPinballX.ini, the real
DMD settings), lets the user confirm the setup, and says per Health Check fix whether it is
recommended, optional or not needed for that setup.  It only reads files.
Standard library only (Python 3.9+).
"""

from __future__ import annotations

import configparser
import re
import sys
from pathlib import Path
from typing import Any

import vpx109_layout as lay

SETUPS = {
    1: "One screen (playfield only)",
    2: "Two screens: playfield and backglass",
    3: "Three screens: playfield, backglass and DMD",
    4: "Four screens: playfield, backglass, DMD and topper",
}
OUTPUT_NAMES = {0: "Disabled", 1: "Floating (own window)", 2: "Embedded in the playfield"}
REAL_DMD_KEYS = ("ZeDMD", "PIN2DMD", "PinDMD3", "Pixelcade")
LEGACY_DMD_SECTIONS = {"zedmd": "ZeDMD", "pin2dmd": "PIN2DMD", "pindmd3": "PinDMD3", "pixelcade": "Pixelcade", "pindmd2": "PinDMD2"}


def _read_ini(path: Path | None) -> configparser.ConfigParser | None:
    if path is None or not path.is_file():
        return None
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    cp.optionxform = str  # keep the key case
    try:
        cp.read_string(path.read_text(encoding="utf-8", errors="replace"))
    except (configparser.Error, OSError):
        return None
    return cp


def _get(cp: configparser.ConfigParser | None, sec: str, key: str) -> str:
    if cp is None:
        return ""
    for s in cp.sections():
        if s.casefold() == sec.casefold():
            for k, v in cp.items(s):
                if k.casefold() == key.casefold():
                    return str(v).strip()
    return ""


def _true(v: str) -> bool:
    return v.strip().casefold() in {"1", "true", "yes", "on"}


def _int(v: str) -> int | None:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def vpx_outputs(ini: Path | None) -> dict[str, Any]:
    """What VPinballX.ini says: each extra output's mode and display, and the real DMDs switched on."""

    cp = _read_ini(ini)
    out: dict[str, Any] = {"ini": str(ini) if ini else "", "exists": cp is not None, "outputs": {}, "real_dmd": []}
    for sec in ("Backglass", "ScoreView", "Topper"):
        mode = _int(_get(cp, sec, f"{sec}Output"))
        out["outputs"][sec] = {
            "mode": mode,
            "mode_name": OUTPUT_NAMES.get(mode, "not set") if mode is not None else "not set",
            "display": _get(cp, sec, f"{sec}Display"),
        }
    out["real_dmd"] = [k for k in REAL_DMD_KEYS if _true(_get(cp, "Plugin.DMDUtil", k))]
    return out


def legacy_real_dmd(vpinmame_dir: str) -> list[str]:
    """Real DMDs switched on in the 10.8 DmdDevice.ini (freezy dmd-extensions)."""

    if not vpinmame_dir:
        return []
    base = Path(vpinmame_dir)
    ini = None
    try:
        for c in base.iterdir():
            if c.name.casefold() == "dmddevice.ini":
                ini = c
                break
    except OSError:
        return []
    cp = _read_ini(ini)
    if cp is None:
        return []
    found = []
    for s in cp.sections():
        name = LEGACY_DMD_SECTIONS.get(s.casefold())
        if name and _true(_get(cp, s, "enabled")):
            found.append(name)
    return found


# --------------------------------------------------------------------------- VPX 10.9's display names

ID_RE = re.compile(r"^(.*\S)\s*\[(-?\d+),\s*(-?\d+)\]$")
LOG_ID_RE = re.compile(r'(?:Using display "|created on display )(.+? \[-?\d+, -?\d+\])')  # displays VPX used
LOG_MISSING_RE = re.compile(r'The selected display "(.+?)" is not available\. Using display "(.+?)" instead')


def windows_display_ids() -> dict[tuple[int, int], str]:
    """``{(left, top): "<name> [left, top]"}`` for each monitor, named the way VPX 10.9 names it.

    VPX 10.9 (``Window::GetDisplays``) uses SDL3's display name and the monitor's top-left corner.
    On Windows SDL3 takes the name from the display configuration (the monitor's EDID friendly
    name), or the monitor device string when there is none.  This does the same.  Windows only.
    """

    if sys.platform != "win32":
        return {}
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        try:
            user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # physical pixels, like VPX
        except Exception:  # noqa: BLE001
            pass

        class LUID(ctypes.Structure):
            _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]

        class SOURCE(ctypes.Structure):
            _fields_ = [("adapterId", LUID), ("id", ctypes.c_uint32), ("modeInfoIdx", ctypes.c_uint32), ("statusFlags", ctypes.c_uint32)]

        class TARGET(ctypes.Structure):
            _fields_ = [("adapterId", LUID), ("id", ctypes.c_uint32), ("modeInfoIdx", ctypes.c_uint32), ("outputTechnology", ctypes.c_uint32),
                        ("rotation", ctypes.c_uint32), ("scaling", ctypes.c_uint32), ("refreshNum", ctypes.c_uint32), ("refreshDen", ctypes.c_uint32),
                        ("scanLineOrdering", ctypes.c_uint32), ("targetAvailable", wintypes.BOOL), ("statusFlags", ctypes.c_uint32)]

        class PATH(ctypes.Structure):
            _fields_ = [("sourceInfo", SOURCE), ("targetInfo", TARGET), ("flags", ctypes.c_uint32)]

        class MODE(ctypes.Structure):
            _fields_ = [("infoType", ctypes.c_uint32), ("id", ctypes.c_uint32), ("adapterId", LUID), ("data", ctypes.c_uint64 * 6)]

        class HEADER(ctypes.Structure):
            _fields_ = [("type", ctypes.c_uint32), ("size", ctypes.c_uint32), ("adapterId", LUID), ("id", ctypes.c_uint32)]

        class SOURCE_NAME(ctypes.Structure):
            _fields_ = [("header", HEADER), ("viewGdiDeviceName", wintypes.WCHAR * 32)]

        class TARGET_NAME(ctypes.Structure):
            _fields_ = [("header", HEADER), ("flags", ctypes.c_uint32), ("outputTechnology", ctypes.c_uint32), ("edidManufactureId", ctypes.c_uint16),
                        ("edidProductCodeId", ctypes.c_uint16), ("connectorInstance", ctypes.c_uint32),
                        ("monitorFriendlyDeviceName", wintypes.WCHAR * 64), ("monitorDevicePath", wintypes.WCHAR * 128)]

        friendly: dict[str, str] = {}  # \\.\DISPLAY1 -> friendly name
        n_paths, n_modes = ctypes.c_uint32(0), ctypes.c_uint32(0)
        if user32.GetDisplayConfigBufferSizes(2, ctypes.byref(n_paths), ctypes.byref(n_modes)) == 0:  # QDC_ONLY_ACTIVE_PATHS
            paths = (PATH * n_paths.value)()
            modes = (MODE * n_modes.value)()
            if user32.QueryDisplayConfig(2, ctypes.byref(n_paths), paths, ctypes.byref(n_modes), modes, None) == 0:
                for i in range(n_paths.value):
                    pth = paths[i]
                    src = SOURCE_NAME()
                    src.header.type, src.header.size = 1, ctypes.sizeof(SOURCE_NAME)
                    src.header.adapterId, src.header.id = pth.sourceInfo.adapterId, pth.sourceInfo.id
                    tgt = TARGET_NAME()
                    tgt.header.type, tgt.header.size = 2, ctypes.sizeof(TARGET_NAME)
                    tgt.header.adapterId, tgt.header.id = pth.targetInfo.adapterId, pth.targetInfo.id
                    if user32.DisplayConfigGetDeviceInfo(ctypes.byref(src)) == 0 and user32.DisplayConfigGetDeviceInfo(ctypes.byref(tgt)) == 0:
                        if tgt.monitorFriendlyDeviceName:
                            friendly.setdefault(src.viewGdiDeviceName, tgt.monitorFriendlyDeviceName)

        class DISPLAY_DEVICEW(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32), ("DeviceString", wintypes.WCHAR * 128),
                        ("StateFlags", wintypes.DWORD), ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128)]

        class RECT(ctypes.Structure):
            _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG), ("right", wintypes.LONG), ("bottom", wintypes.LONG)]

        class MONITORINFOEXW(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]

        out: dict[tuple[int, int], str] = {}
        proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(RECT), wintypes.LPARAM)

        def cb(hmon: Any, _hdc: Any, _r: Any, _l: Any) -> bool:
            info = MONITORINFOEXW()
            info.cbSize = ctypes.sizeof(MONITORINFOEXW)
            if user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
                name = friendly.get(info.szDevice, "")
                if not name:
                    dd = DISPLAY_DEVICEW()
                    dd.cb = ctypes.sizeof(DISPLAY_DEVICEW)
                    if user32.EnumDisplayDevicesW(info.szDevice, 0, ctypes.byref(dd), 0):
                        name = dd.DeviceString
                if name:
                    r = info.rcMonitor
                    out[(int(r.left), int(r.top))] = f"{name} [{int(r.left)}, {int(r.top)}]"
            return True

        user32.EnumDisplayMonitors(None, None, proc(cb), 0)
        return out
    except Exception:  # noqa: BLE001 - best effort; the log and the ini are the other sources
        return {}


def log_display_ids(log_text: str) -> tuple[dict[tuple[int, int], str], list[tuple[str, str]]]:
    """Display ids VPX 10.9 wrote in its log (exact, from VPX itself) and ``(configured, used instead)`` pairs."""

    ids: dict[tuple[int, int], str] = {}
    for m in LOG_ID_RE.finditer(log_text or ""):
        mm = ID_RE.match(m.group(1).strip())
        if mm:
            ids[(int(mm.group(2)), int(mm.group(3)))] = m.group(1).strip()
    return ids, [(a, b) for a, b in LOG_MISSING_RE.findall(log_text or "")]


def _log_text(sdir: Path | None) -> str:
    log = sdir / "vpinball.log" if sdir is not None else None
    try:
        if log is not None and log.is_file():
            with log.open("rb") as fh:
                fh.seek(max(0, log.stat().st_size - 400_000))
                return fh.read().decode("utf-8", errors="replace")
    except OSError:
        pass
    return ""


# Popper's screen roles -> VPX 10.9 output
ROLE_OUTPUT = {"Backglass": "Backglass", "DMD": "ScoreView", "FullDMD": "ScoreView", "Topper": "Topper"}


def _origin(display_id: str) -> tuple[int, int] | None:
    m = ID_RE.match(str(display_id or "").strip())
    return (int(m.group(2)), int(m.group(3))) if m else None


FULLDMD_MAX_ASPECT = 3.0  # a 16:9 or 16:10 DMD screen; a DMD panel is about 4:1


def dmd_cutout(mon: dict[str, Any], rects: dict[str, Any] | None) -> tuple[list[int], str] | None:
    """``([x, y, w, h] on the monitor, source)`` where the DMD sits on a FullDMD monitor, or None.

    From dmddevice.ini's global [virtualdmd] position, else Popper's DMD screen, when it lies on this
    monitor and is smaller than it.  None for a DMD panel (wider than 3:1) or without such a position."""

    if not mon or mon.get("height", 0) <= 0 or mon["width"] / mon["height"] > FULLDMD_MAX_ASPECT:
        return None
    for src, label in (("dmddevice", "dmddevice.ini [virtualdmd]"), ("popper", "Popper's DMD screen")):
        r = (rects or {}).get(src)
        if not r:
            continue
        x, y, w, h = (int(v) for v in r)
        rx, ry = x - mon["left"], y - mon["top"]
        if 0 <= rx < mon["width"] and 0 <= ry < mon["height"] and w > 0 and h > 0:
            w, h = min(w, mon["width"] - rx), min(h, mon["height"] - ry)
            if w < mon["width"] or h < mon["height"]:
                return [rx, ry, w, h], label
    return None


def place_plan(det: dict[str, Any], setup: dict[str, Any] | None, cp: configparser.ConfigParser | None) -> dict[str, Any]:
    """The [Backglass] / [ScoreView] / [Topper] (and playfield display) lines that put each output, Floating
    and borderless fullscreen, on its own monitor.  ``{ok, reason, assign, updates, lines}``.

    Monitors are matched to outputs by Popper's screen roles; without roles, the extra monitors go in
    order to Backglass, ScoreView and Topper, as VPX's own setup wizard does.

    A FullDMD screen gets the DMD-sized window of 10.8 (Popper's FullDMD media around it), unless MediaLoop is
    switched on (``[Plugin.MediaLoop] Enable = 1``): MediaLoop then draws the FullDMD media itself, so the
    ScoreView is a window over the whole screen (``medialoop`` in the result).
    """

    out: dict[str, Any] = {"ok": False, "reason": "", "assign": [], "updates": {}, "lines": ""}
    n = int((setup or {}).get("screens") or 0)
    if n < 2:
        out["reason"] = "Confirm the screens above first (two or more)." if not n else "One screen: nothing to place."
        return out
    mons = list(det.get("monitors") or [])
    pf = next((m for m in mons if m.get("role") == "Playfield"), None) or next((m for m in mons if m.get("primary")), None)
    if pf is None or len(mons) < 2:
        out["reason"] = "The wizard could not read the monitors here; it reads them from Windows on the vPin."
        return out
    want = ["Backglass"] + (["ScoreView"] if n >= 3 else []) + (["Topper"] if n >= 4 else [])
    if (setup or {}).get("real_dmd") and n == 3:
        pass  # three monitors and a real DMD as well: the third monitor is still the DMD/score screen
    by_out: dict[str, dict[str, Any]] = {}
    for m in mons:
        o = ROLE_OUTPUT.get(m.get("role") or "")
        if o and o not in by_out and m is not pf:
            by_out[o] = m
    rest = [m for m in mons if m is not pf and m not in by_out.values()]
    for o in want:
        if o not in by_out and rest:
            by_out[o] = rest.pop(0)
    missing = [o for o in want if o not in by_out]
    if missing:
        out["reason"] = f"Not enough monitors were found for {', '.join(missing)}."
        return out
    no_id = [o for o in want if not by_out[o].get("vpx_id")] + ([] if pf.get("vpx_id") else ["playfield"])
    if no_id:
        out["reason"] = ("The wizard could not read the monitor names VPX 10.9 uses (it reads them from Windows on the vPin). "
                         "Set the outputs in VPX: press F12, Display settings.")
        return out
    ups: dict[str, dict[str, str]] = {"Player": {"PlayfieldDisplay": pf["vpx_id"]}}
    out["fulldmd"] = None
    # MediaLoop switched on, or installed (the wizard keeps it on): the DMD screen is then never the small window
    out["medialoop"] = _get(cp, "Plugin.MediaLoop", "Enable") == "1" or bool((det or {}).get("medialoop_installed"))
    for o in want:
        m = by_out[o]
        ups[o] = {f"{o}Output": "1", f"{o}Display": m["vpx_id"], f"{o}FullScreen": "1",
                  f"{o}WndX": "", f"{o}WndY": "", f"{o}Width": "", f"{o}Height": ""}
        size = f"{m['width']} x {m['height']}"
        cut = dmd_cutout(m, det.get("dmd_rects")) if o == "ScoreView" and not out["medialoop"] else None
        if o == "ScoreView" and out["medialoop"]:
            ups[o].update({"ScoreViewFullScreen": "0", "ScoreViewWndX": "0", "ScoreViewWndY": "0",
                           "ScoreViewWidth": str(m["width"]), "ScoreViewHeight": str(m["height"])})
            size = f"window over the whole {m['width']} x {m['height']} screen (MediaLoop draws the FullDMD media)"
        if cut:
            (cx, cy, cw, ch), src = cut
            ups[o].update({"ScoreViewFullScreen": "0", "ScoreViewWndX": str(cx), "ScoreViewWndY": str(cy),
                           "ScoreViewWidth": str(cw), "ScoreViewHeight": str(ch)})
            size = f"window {cw} x {ch} at {cx}, {cy} on a {m['width']} x {m['height']} FullDMD screen"
            out["fulldmd"] = {"rect": [cx, cy, cw, ch], "source": src, "monitor": f"{m['width']} x {m['height']}"}
        out["assign"].append({"output": o, "monitor": m["vpx_id"], "size": size, "role": m.get("role") or ""})
    out["assign"].insert(0, {"output": "Playfield", "monitor": pf["vpx_id"], "size": f"{pf['width']} x {pf['height']}", "role": pf.get("role") or ""})
    changed = {sec: {k: v for k, v in kv.items() if _get(cp, sec, k) != v} for sec, kv in ups.items()}
    out["updates"] = {sec: kv for sec, kv in changed.items() if kv}
    out["current"] = {sec: {k: _get(cp, sec, k) for k in kv} for sec, kv in out["updates"].items()}
    out["lines"] = "\n".join(f"[{sec}]\n" + "\n".join(f"{k} = {v}" for k, v in kv.items()) for sec, kv in ups.items())
    out["ok"] = True
    return out


def detect(core: Any, state: Any) -> dict[str, Any]:
    """Monitors (Windows + Popper roles), VPinballX.ini outputs, real DMDs, and a suggested setup."""

    paths = state.paths
    win = []
    try:
        win = core.detect_windows_monitors()
    except Exception:  # noqa: BLE001 - best effort
        win = []
    pinup: list[Any] = []
    dmd_rect = None
    db = (paths.get("source_popper_db") or "").strip()
    if db:
        try:
            pinup, dmd_rect = core.load_pinup_monitors(pup_root=Path(db).parent)
        except Exception:  # noqa: BLE001
            pinup, dmd_rect = [], None
    monitors: list[Any] = []
    try:
        monitors, _dmd_mon = core.resolve_cabinet_monitors(win, pinup, dmd_rect)
    except Exception:  # noqa: BLE001
        monitors = list(win or pinup)
    mons = [
        {"name": m.name, "left": m.left, "top": m.top, "width": m.width, "height": m.height, "primary": bool(m.is_primary), "role": m.role or ""}
        for m in monitors
    ]
    source = "Windows" if win else ("Popper's PinUpPlayer.ini" if pinup else "")

    layout = lay.layout_from_paths(paths)
    sdir = layout.settings_dir
    ini = sdir / lay.INI_NAME if (sdir is not None and layout.configured) else None
    vpx = vpx_outputs(ini)
    # VPX 10.9's own name for each monitor: from VPX's log (exact), Windows, or the ini
    log_ids, missing = log_display_ids(_log_text(sdir))
    ids = {**{_origin(o.get("display", "")): o["display"] for o in vpx["outputs"].values() if _origin(o.get("display", ""))},
           **windows_display_ids(), **log_ids}
    for m in mons:
        m["vpx_id"] = ids.get((m["left"], m["top"]), "")
    vpx["missing_displays"] = missing
    # where the 10.8 DMD sat (dmddevice.ini [virtualdmd], then Popper's DMD screen): on a FullDMD screen
    # the ScoreView window takes that place, so Popper's FullDMD media stays visible around it
    gdmd = None
    try:
        gov, _per_rom = core.load_dmddevice_overrides(Path(paths.get("source_vpinmame") or "")) if paths.get("source_vpinmame") else (None, {})
        if gov is not None and None not in (gov.left, gov.top, gov.width, gov.height) and gov.width > 0 and gov.height > 0:
            gdmd = [int(gov.left), int(gov.top), int(gov.width), int(gov.height)]
    except Exception:  # noqa: BLE001 - best effort
        gdmd = None
    real = sorted(set(vpx["real_dmd"]) | set(legacy_real_dmd(paths.get("source_vpinmame", ""))))

    roles = {m["role"] for m in mons}
    n = len(mons)
    if n >= 4 or "Topper" in roles:
        suggested = 4 if n >= 4 else max(3, n)
    elif n == 3:
        suggested = 3
    elif n == 2:
        suggested = 2
    elif n == 1:
        suggested = 1
    else:
        suggested = 0  # nothing detected: the user says
    return {
        "monitors": mons,
        "source": source,
        "vpx": vpx,
        "real_dmd": real,
        "suggested": suggested,
        "suggested_real_dmd": bool(real),
        "setups": {str(k): v for k, v in SETUPS.items()},
        "dmd_rects": {"dmddevice": gdmd, "popper": list(dmd_rect) if dmd_rect else None},
    }


# --------------------------------------------------------------------------- advice


def advice(setup: dict[str, Any] | None, vpx: dict[str, Any] | None = None) -> dict[str, Any]:
    """For a confirmed setup: per Health Check fix ``{verdict, why}`` and a list of display problems.

    ``verdict`` is ``recommended``, ``optional`` or ``not_needed``.
    """

    if not setup or int(setup.get("screens") or 0) not in SETUPS:
        return {"fixes": {}, "problems": [], "summary": ""}
    n = int(setup["screens"])
    real = bool(setup.get("real_dmd"))
    lcd_dmd = n >= 3 or (n == 2 and not real)  # a DMD drawn by VPX on a monitor
    fx: dict[str, dict[str, str]] = {}

    def put(fid: str, verdict: str, why: str) -> None:
        fx[fid] = {"verdict": verdict, "why": why}

    if n == 1:
        why1 = "One screen: VPX shows no separate backglass, DMD or topper window."
        for fid in ("scoreview_priorities", "backglass_priorities", "topper_priorities", "scoreview_windowed"):
            put(fid, "not_needed", why1)
    else:
        put("backglass_priorities", "recommended", "Decides what the backglass screen shows when B2S, PinUp Player and the frontend all have something.")
        if lcd_dmd:
            put("scoreview_priorities", "recommended", "The DMD is drawn by VPX on a screen, so this decides whether it shows the DMD, a B2S score area, PinUp Player or the frontend picture.")
            put("scoreview_windowed", "recommended",
                "The DMD window sits on its own screen." if n >= 3 else
                "With two screens the DMD is a window placed over the DMD area of the backglass screen.")
        else:
            put("scoreview_priorities", "optional", "The DMD is a real DMD (driven by the DMDUtil plugin), not a VPX window. Only needed when a DMD window is shown too.")
            put("scoreview_windowed", "optional", "The DMD is a real DMD, so VPX does not need a DMD window.")
        if n >= 4:
            put("topper_priorities", "recommended", "Decides what the topper screen shows (PinUp Player, Nixie or the frontend).")
        else:
            put("topper_priorities", "not_needed", "No topper screen.")

    problems: list[dict[str, str]] = []
    outs = (vpx or {}).get("outputs") or {}

    def mode(sec: str) -> int | None:
        return (outs.get(sec) or {}).get("mode")

    if vpx and vpx.get("exists"):
        if n >= 2 and mode("Backglass") in (None, 0):
            problems.append({"what": "The Backglass output is switched off in VPinballX.ini.",
                             "fix": "Start VPX 10.9, press F12, Display settings > Backglass: set Output Mode to Floating on the backglass screen (or run VPX's setup wizard again)."})
        if lcd_dmd and mode("ScoreView") in (None, 0):
            problems.append({"what": "The ScoreView (DMD) output is switched off in VPinballX.ini, so the DMD has nowhere to show.",
                             "fix": ("F12 > Display settings > ScoreView: Output Mode Floating on the DMD screen." if n >= 3 else
                                     "F12 > Display settings > ScoreView: Output Mode Floating on the backglass screen, Windowed, sized over the DMD area of the backglass.")})
        if n >= 4 and mode("Topper") in (None, 0):
            problems.append({"what": "The Topper output is switched off in VPinballX.ini.",
                             "fix": "F12 > Display settings > Topper: Output Mode Floating on the topper screen."})
        for sec, needed in (("Backglass", n >= 2), ("ScoreView", lcd_dmd and n >= 3), ("Topper", n >= 4)):
            o = outs.get(sec) or {}
            if needed and o.get("mode") == 1 and not o.get("display"):
                problems.append({"what": f"The {sec} window is on (Floating), but no display is chosen for it, so VPX opens it on the playfield screen, behind the table.",
                                 "fix": "Click Place the windows below, or press F12 > Display settings > " + sec + " and pick its monitor."})
        for conf, used in (vpx.get("missing_displays") or [])[:3]:
            problems.append({"what": f"VPX could not find the display \"{conf}\" the last time it ran and used \"{used}\" instead.",
                             "fix": "Click Place the windows below to use the monitor names VPX reports, or pick the monitor again with F12 > Display settings."})
        if n < 4 and mode("Topper") == 1:
            problems.append({"what": "A Topper window is switched on, but the setup has no topper.",
                             "fix": "F12 > Display settings > Topper: set Output Mode to Disabled, unless a topper is used."})
        if real and not vpx.get("real_dmd"):
            problems.append({"what": "The setup has a real DMD, but no real DMD is switched on in VPX 10.9's DMDUtil plugin.",
                             "fix": "F12 > Plugins > DMDUtil: switch on the DMD type (ZeDMD, PIN2DMD, PinDMD3 or Pixelcade)."})
    summary = SETUPS[n] + (", with a real DMD" if real else "")
    return {"fixes": fx, "problems": problems, "summary": summary}


# --------------------------------------------------------------------------- self test


def self_test(core: Any) -> None:
    import tempfile
    import threading

    a1 = advice({"screens": 1})
    assert all(v["verdict"] == "not_needed" for v in a1["fixes"].values()) and len(a1["fixes"]) == 4
    a2 = advice({"screens": 2})
    assert a2["fixes"]["scoreview_priorities"]["verdict"] == "recommended" and a2["fixes"]["topper_priorities"]["verdict"] == "not_needed"
    assert "backglass screen" in a2["fixes"]["scoreview_windowed"]["why"]
    a2r = advice({"screens": 2, "real_dmd": True})
    assert a2r["fixes"]["scoreview_priorities"]["verdict"] == "optional" and a2r["fixes"]["scoreview_windowed"]["verdict"] == "optional"
    a3 = advice({"screens": 3})
    assert a3["fixes"]["topper_priorities"]["verdict"] == "not_needed" and a3["fixes"]["scoreview_windowed"]["verdict"] == "recommended"
    a4 = advice({"screens": 4})
    assert a4["fixes"]["topper_priorities"]["verdict"] == "recommended"
    assert advice(None)["fixes"] == {} and advice({"screens": 9})["fixes"] == {}

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        pref = base / "vPinball" / "Settings" / "10.9"
        pref.mkdir(parents=True)
        (pref / lay.INI_NAME).write_text(
            "[Backglass]\nBackglassOutput = 1\nBackglassDisplay = Display 2\n[ScoreView]\nScoreViewOutput = 0\n"
            "[Topper]\nTopperOutput = 1\n[Plugin.DMDUtil]\nZeDMD = 0\n",
            encoding="utf-8",
        )
        v = vpx_outputs(pref / lay.INI_NAME)
        assert v["outputs"]["Backglass"]["mode"] == 1 and v["outputs"]["ScoreView"]["mode_name"] == "Disabled" and v["real_dmd"] == []
        p3 = advice({"screens": 3}, v)["problems"]
        assert any("ScoreView (DMD) output is switched off" in p["what"] for p in p3) and any("no topper" in p["what"] for p in p3), p3
        p3r = advice({"screens": 3, "real_dmd": True}, v)["problems"]
        assert any("DMDUtil" in p["what"] for p in p3r)
        assert vpx_outputs(None)["exists"] is False

        vpm = base / "VPinMAME"
        vpm.mkdir()
        (vpm / "DmdDevice.ini").write_text("[zedmd]\nenabled = true\n[pin2dmd]\nenabled = false\n[virtualdmd]\nenabled = true\n", encoding="utf-8")
        assert legacy_real_dmd(str(vpm)) == ["ZeDMD"] and legacy_real_dmd("") == []

        class _S:
            def __init__(self) -> None:
                self.paths = {"vpx109_root": str(base / "vPinball"), "vpx109_pref_path": "", "source_vpinmame": str(vpm), "source_popper_db": ""}
                self.lock = threading.RLock()

        class _Core:
            @staticmethod
            def detect_windows_monitors() -> list[Any]:
                return [core.DisplayMonitor("1", 0, 0, 2560, 1440, True), core.DisplayMonitor("2", 2560, 0, 1920, 1080), core.DisplayMonitor("3", 4480, 0, 1280, 720)]

            load_pinup_monitors = staticmethod(core.load_pinup_monitors)
            resolve_cabinet_monitors = staticmethod(core.resolve_cabinet_monitors)

        d = detect(_Core, _S())
        assert len(d["monitors"]) == 3 and d["suggested"] == 3 and d["source"] == "Windows", d
        assert d["real_dmd"] == ["ZeDMD"] and d["suggested_real_dmd"] and d["vpx"]["exists"]
        # VPX's own display names, from its log; the placement plan
        ids, miss = log_display_ids('PLOGI No display configured. Using display "LG TV [0, 0]".\n'
                                    'Window #1 (1920x1080) was created on display Dell U2419H [2560, 0] [1920x1080 60Hz SDR]\n'
                                    'The selected display "Old [9, 9]" is not available. Using display "LG TV [0, 0]" instead.')
        assert ids == {(0, 0): "LG TV [0, 0]", (2560, 0): "Dell U2419H [2560, 0]"}, ids
        assert miss == [("Old [9, 9]", "LG TV [0, 0]")]
        det = {"monitors": [
            {"left": 0, "top": 0, "width": 2560, "height": 1440, "primary": True, "role": "Playfield", "vpx_id": "LG TV [0, 0]"},
            {"left": 2560, "top": 0, "width": 1920, "height": 1080, "primary": False, "role": "Backglass", "vpx_id": "Dell [2560, 0]"},
            {"left": 4480, "top": 0, "width": 1280, "height": 390, "primary": False, "role": "DMD", "vpx_id": "Small [4480, 0]"}]}
        cp = _read_ini(None)
        pl = place_plan(det, {"screens": 3}, cp)
        assert pl["ok"] and pl["updates"]["Backglass"] == {"BackglassOutput": "1", "BackglassDisplay": "Dell [2560, 0]", "BackglassFullScreen": "1"}, pl
        assert pl["updates"]["ScoreView"]["ScoreViewDisplay"] == "Small [4480, 0]" and pl["updates"]["Player"] == {"PlayfieldDisplay": "LG TV [0, 0]"}
        assert "Topper" not in pl["updates"] and "[ScoreView]\nScoreViewOutput = 1" in pl["lines"]
        det["monitors"][1]["role"] = det["monitors"][2]["role"] = ""  # no roles: in order, like VPX's own setup
        assert place_plan(det, {"screens": 3}, cp)["updates"]["ScoreView"]["ScoreViewDisplay"] == "Small [4480, 0]"
        assert not place_plan(det, {"screens": 1}, cp)["ok"] and not place_plan(det, None, cp)["ok"]
        # a 16:10 FullDMD screen with the DMD placed in dmddevice.ini: ScoreView is a window there
        fd = {"monitors": [dict(det["monitors"][0]), dict(det["monitors"][1]),
                           {"left": 4480, "top": 0, "width": 1920, "height": 1200, "primary": False, "role": "DMD", "vpx_id": "Big [4480, 0]"}],
              "dmd_rects": {"dmddevice": [4480 + 64, 700, 1792, 448], "popper": None}}
        pf = place_plan(fd, {"screens": 3}, cp)
        sv = pf["updates"]["ScoreView"]
        assert sv["ScoreViewFullScreen"] == "0" and (sv["ScoreViewWndX"], sv["ScoreViewWndY"], sv["ScoreViewWidth"], sv["ScoreViewHeight"]) == ("64", "700", "1792", "448"), sv
        assert pf["fulldmd"]["source"].startswith("dmddevice") and "FullDMD" in pf["assign"][2]["size"]
        import configparser as _cp
        cpm = _cp.ConfigParser(interpolation=None)
        cpm.optionxform = str  # type: ignore[assignment]
        cpm.read_string("[Plugin.MediaLoop]\nEnable = 1\n")
        pm = place_plan(fd, {"screens": 3}, cpm)  # MediaLoop on: the ScoreView covers the whole FullDMD screen
        svm = pm["updates"]["ScoreView"]
        assert pm["medialoop"] and not pm["fulldmd"] and (svm["ScoreViewFullScreen"], svm["ScoreViewWndX"], svm["ScoreViewWndY"], svm["ScoreViewWidth"], svm["ScoreViewHeight"]) == ("0", "0", "0", "1920", "1200"), pm
        fd["dmd_rects"] = {"dmddevice": None, "popper": [4480, 800, 1920, 400]}
        assert place_plan(fd, {"screens": 3}, cp)["fulldmd"]["source"] == "Popper's DMD screen"
        fd["dmd_rects"] = {"dmddevice": None, "popper": None}
        assert place_plan(fd, {"screens": 3}, cp)["updates"]["ScoreView"]["ScoreViewFullScreen"] == "1"  # no position: the whole screen
        assert dmd_cutout({"left": 0, "top": 0, "width": 1280, "height": 320}, {"dmddevice": [0, 0, 640, 160]}) is None  # a 4:1 panel
        det["monitors"][1]["vpx_id"] = ""
        assert "F12" in place_plan(det, {"screens": 3}, cp)["reason"]
        # Floating with no display is a problem
        (pref / lay.INI_NAME).write_text("[Backglass]\nBackglassOutput = 1\nBackglassDisplay = \n[ScoreView]\nScoreViewOutput = 1\n", encoding="utf-8")
        p_nod = advice({"screens": 3}, vpx_outputs(pref / lay.INI_NAME))["problems"]
        assert sum("no display is chosen" in p["what"] for p in p_nod) == 2, p_nod
    print("vpx109_displays self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
