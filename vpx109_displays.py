#!/usr/bin/env python3
"""VPX Migration Wizard: the cabinet's screens, and which display settings fit them.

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
        why1 = "You have one screen: VPX shows no separate backglass, DMD or topper window."
        for fid in ("scoreview_priorities", "backglass_priorities", "topper_priorities", "scoreview_windowed"):
            put(fid, "not_needed", why1)
    else:
        put("backglass_priorities", "recommended", "Decides what the backglass screen shows when B2S, PinUp Player and the frontend all have something.")
        if lcd_dmd:
            put("scoreview_priorities", "recommended", "Your DMD is drawn by VPX on a screen, so this decides whether it shows the DMD, a B2S score area, PinUp Player or the frontend picture.")
            put("scoreview_windowed", "recommended",
                "The DMD window sits on its own screen." if n >= 3 else
                "With two screens the DMD is a window placed over the DMD area of the backglass screen.")
        else:
            put("scoreview_priorities", "optional", "Your DMD is a real DMD (driven by the DMDUtil plugin), not a VPX window. Only needed if you also show a DMD window.")
            put("scoreview_windowed", "optional", "Your DMD is a real DMD, so VPX does not need a DMD window.")
        if n >= 4:
            put("topper_priorities", "recommended", "Decides what the topper screen shows (PinUp Player, Nixie or the frontend).")
        else:
            put("topper_priorities", "not_needed", "You have no topper screen.")

    problems: list[dict[str, str]] = []
    outs = (vpx or {}).get("outputs") or {}

    def mode(sec: str) -> int | None:
        return (outs.get(sec) or {}).get("mode")

    if vpx and vpx.get("exists"):
        if n >= 2 and mode("Backglass") in (None, 0):
            problems.append({"what": "The Backglass output is switched off in VPinballX.ini.",
                             "fix": "Start VPX 10.9, press F12, Display settings > Backglass: set Output Mode to Floating on your backglass screen (or run VPX's setup wizard again)."})
        if lcd_dmd and mode("ScoreView") in (None, 0):
            problems.append({"what": "The ScoreView (DMD) output is switched off in VPinballX.ini, so the DMD has nowhere to show.",
                             "fix": ("F12 > Display settings > ScoreView: Output Mode Floating on your DMD screen." if n >= 3 else
                                     "F12 > Display settings > ScoreView: Output Mode Floating on the backglass screen, Windowed, sized over the DMD area of the backglass.")})
        if n >= 4 and mode("Topper") in (None, 0):
            problems.append({"what": "The Topper output is switched off in VPinballX.ini.",
                             "fix": "F12 > Display settings > Topper: Output Mode Floating on your topper screen."})
        if n < 4 and mode("Topper") == 1:
            problems.append({"what": "A Topper window is switched on, but you said you have no topper.",
                             "fix": "F12 > Display settings > Topper: set Output Mode to Disabled, unless you do use a topper."})
        if real and not vpx.get("real_dmd"):
            problems.append({"what": "You have a real DMD, but no real DMD is switched on in VPX 10.9's DMDUtil plugin.",
                             "fix": "F12 > Plugins > DMDUtil: switch on your DMD type (ZeDMD, PIN2DMD, PinDMD3 or Pixelcade)."})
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
    print("vpx109_displays self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
