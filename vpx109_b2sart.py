#!/usr/bin/env python3
"""VPX Migration Wizard: show a backglass's own FullDMD art on the DMD screen (VPX 10.9 B2S plugin).

A ``.directb2s`` can carry a full-DMD picture (``<DMDImage>``) with an empty DMD window drawn in it
(a "frame": speaker panel, cabinet art).  In VPX 10.9 the B2S plugin draws that picture on the ScoreView,
and puts the live DMD in it only where the backglass has a ``<Displays><DMD Target="ScoreView" X Y W H/>``
entry (read by the B2S plugin from build 7447 on).  Without that entry, a ScoreView where B2S wins shows the
picture with an empty, black DMD window.

This module
- finds those frames, and the tables where B2S already wins the ScoreView without an entry (empty DMD);
- for the tables the user picks, writes the entry (from the table's 10.8 ``DmdDevice.ini`` position, scaled
  from the DMD screen onto the picture) and makes the table's ScoreView full screen with B2S first.

The ``.directb2s`` is backed up into ``vpxwiz-backup/`` in the table folder and written through a temporary
file, so a hardlinked 10.8 copy keeps its original.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import base64
import csv
import re
import shutil
import struct
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

BACKUP_DIR = "vpxwiz-backup"
MIN_BUILD = 7447
B2S_FIRST = "40"  # above the wizard's Nixie = 30, as for self-contained 3-screen B2S tables
_SV_DMD = re.compile(rb'<DMD\b[^>]*\bTarget\s*=\s*["\']ScoreView["\'][^>]*/?>', re.IGNORECASE)
_DISPLAYS = re.compile(rb"<Displays\b[^>]*>(.*?)</Displays>|<Displays\b[^>]*/>", re.IGNORECASE | re.DOTALL)
_DMD_IMG = re.compile(rb'<DMDImage\b[^>]*\bValue\s*=\s*"', re.IGNORECASE)
_SCORE_DMD = re.compile(rb'<Score\b[^>]*\bParent\s*=\s*["\']DMD["\']', re.IGNORECASE)
_END = re.compile(rb"</DirectB2SData\s*>", re.IGNORECASE)
_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}


# --------------------------------------------------------------------------- reading a .directb2s


def image_size(data: bytes) -> tuple[int, int] | None:
    """Width and height of a PNG or JPEG from its first bytes."""

    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            m = data[i + 1]
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            ln = struct.unpack(">H", data[i + 2:i + 4])[0]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + ln
    return None


def inspect(path: Path) -> dict[str, Any]:
    """``{frame, self_contained, has_entry, size}`` of a ``.directb2s`` (cached on size and time).

    ``frame``: a full-DMD picture with nothing of its own in the DMD window (it expects the live DMD);
    ``self_contained``: it draws its own scores there (``<Score Parent="DMD">``); ``has_entry``: it already has a
    ScoreView DMD entry; ``size``: the picture's (width, height)."""

    out: dict[str, Any] = {"frame": False, "self_contained": False, "has_entry": False, "size": None}
    try:
        st = path.stat()
    except OSError:
        return out
    key = (str(path), st.st_size, st.st_mtime_ns)
    if key in _CACHE:
        return _CACHE[key]
    try:
        data = path.read_bytes()
    except OSError:
        return out
    m = _DMD_IMG.search(data)
    if m:
        end = data.find(b'"', m.end())
        b64 = data[m.end():end if end > 0 else m.end()]
        if b64:
            chunk = re.sub(rb"[^A-Za-z0-9+/=]", b"", b64[:700000])
            chunk = chunk[: len(chunk) - len(chunk) % 4]
            try:
                out["size"] = image_size(base64.b64decode(chunk))
            except (ValueError, struct.error):
                out["size"] = None
    out["self_contained"] = bool(_SCORE_DMD.search(data))
    out["has_entry"] = bool(_SV_DMD.search(data))
    out["frame"] = bool(out["size"]) and not out["self_contained"]
    _CACHE.clear()
    _CACHE[key] = out
    return out


def entry_xml(rect: tuple[int, int, int, int]) -> bytes:
    x, y, w, h = rect
    return f'<DMD Target="ScoreView" X="{x}" Y="{y}" W="{w}" H="{h}" GlassRoughness="0.1"/>'.encode()


def with_entry(data: bytes, rect: tuple[int, int, int, int]) -> bytes:
    """``data`` with one ScoreView DMD entry at ``rect``: an existing ScoreView DMD is replaced, other
    ``<Displays>`` elements (a DMD on the backglass) are kept; the rest of the file stays byte for byte."""

    nl = b"\r\n" if b"\r\n" in data[:4096] else b"\n"
    new = entry_xml(rect)
    m = _DISPLAYS.search(data)
    if m:
        block = m.group(0)
        if _SV_DMD.search(block):
            first = [True]

            def one(_m: Any) -> bytes:  # the first ScoreView DMD becomes the new one, any others go
                if first[0]:
                    first[0] = False
                    return new
                return b""

            block2 = _SV_DMD.sub(one, block)
        elif block.rstrip().endswith(b"/>"):
            block2 = b"<Displays>" + nl + b"    " + new + nl + b"  </Displays>"
        else:
            i = block.lower().rfind(b"</displays>")
            block2 = block[:i] + b"  " + new + nl + b"  " + block[i:]
        return data[: m.start()] + block2 + data[m.end():]
    e = _END.search(data)
    if not e:
        raise ValueError("not a .directb2s file (no </DirectB2SData>)")
    ins = b"  <Displays>" + nl + b"    " + new + nl + b"  </Displays>" + nl
    return data[: e.start()] + ins + data[e.start():]


# --------------------------------------------------------------------------- where the DMD goes


def scaled_rect(pos: tuple[int, int, int, int], monitor: dict[str, int], size: tuple[int, int]) -> tuple[int, int, int, int] | None:
    """The 10.8 DMD window (desktop pixels) on the DMD screen, as a rectangle on the full-DMD picture
    (which the ScoreView stretches over that whole screen)."""

    left, top, w, h = pos
    mx, my, mw, mh = monitor["left"], monitor["top"], monitor["width"], monitor["height"]
    if mw <= 0 or mh <= 0 or not (mx <= left < mx + mw and my <= top < my + mh):
        return None
    iw, ih = size
    sx, sy = iw / mw, ih / mh
    x, y = round((left - mx) * sx), round((top - my) * sy)
    ww, hh = round(w * sx), round(h * sy)
    ww, hh = min(ww, iw - x), min(hh, ih - y)
    return (x, y, ww, hh) if ww > 8 and hh > 4 else None


PUP_SCREEN_NAMES = {0: "Topper", 1: "DMD", 2: "Backglass", 3: "Playfield", 5: "FullDMD"}


def pup_screens_used(pup_dir: Path) -> list[str] | None:
    """The screens a PuP pack shows something on, from its ``screens.pup`` (a screen placed on another one
    with CustomPos counts as that one); ``None`` when the pack has no ``screens.pup``."""

    try:
        f = next((x for x in pup_dir.iterdir() if x.is_file() and x.name.casefold() == "screens.pup"), None)
    except OSError:
        return None
    if f is None:
        return None
    try:
        text = f.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    screens: dict[int, tuple[str, int | None]] = {}
    for row in list(csv.reader(text.splitlines()))[1:]:
        if len(row) < 6 or not row[0].strip().isdigit():
            continue
        sn = int(row[0].strip())
        tok = (row[7].strip().split(",", 1)[0].strip() if len(row) > 7 else "")
        parent = int(tok) if tok.isdigit() and int(tok) != sn else None
        screens[sn] = (row[5].strip().casefold(), parent)
    used: set[int] = set()
    for sn, (act, _parent) in screens.items():
        if act in {"", "off", "musiconly"}:
            continue
        cur, seen = sn, set()
        while screens.get(cur, ("", None))[1] is not None and cur not in seen:
            seen.add(cur)
            cur = screens[cur][1]  # type: ignore[assignment]
        if cur != 4:  # 4 is Music
            used.add(cur)
    return [PUP_SCREEN_NAMES.get(n, f"screen {n}") for n in sorted(used)]


def _find(folder: Path, names: list[str], suffix: str) -> Path | None:
    want = [f"{n}{suffix}".casefold() for n in names]
    try:
        files = {f.name.casefold(): f for f in folder.iterdir() if f.is_file()}
    except OSError:
        return None
    return next((files[w] for w in want if w in files), None)


def review(tables: Path, plans: list[Any], overrides: dict[str, Any], global_ov: Any, monitors: list[dict[str, Any]],
           ini_values: Callable[[Path], dict[str, dict[str, str]]], app_prio: dict[str, int], pup_screens: Callable[[Any], dict[str, Any]]) -> dict[str, Any]:
    """``{offer: [...], empty: [...], applied: [...], skipped: [...]}``.

    ``offer``: tables that can get the backglass art (frame, a DMD position, no PuP pack on the ScoreView, no
    own .nix), each with ``screens`` (what else draws: B2S only, or the PuP pack and its screens);
    ``empty``: tables where B2S wins the ScoreView with a frame and no DMD entry (empty DMD window);
    ``applied``: tables the wizard gave an entry (a backup exists); ``skipped``: tables whose backglass has a
    full-DMD picture but are not offered, each with ``why``.

    ``pup_screens(plan)`` is ``{pack, on_dmd, uses}``: the table's PuP pack name (empty: none found), whether
    it draws on the DMD screen, and the screens it uses (``None``: no screens.pup)."""

    offer: list[dict[str, Any]] = []
    empty: list[dict[str, Any]] = []
    applied: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for plan in plans:
        folder = tables / Path(getattr(plan, "dest_dir", "")).name if getattr(plan, "dest_dir", None) else None
        if folder is None or not folder.is_dir():
            continue
        names = [plan.stem, folder.name]
        b2s = _find(folder, names, ".directb2s")
        if b2s is None:
            continue
        info = inspect(b2s)
        if not info["frame"]:
            if info["self_contained"] and info["size"]:
                skipped.append({"table": folder.name, "why": "its backglass draws its own scores in the DMD window"})
            continue
        row: dict[str, Any] = {"table": folder.name, "stem": plan.stem, "b2s": str(b2s), "size": info["size"], "has_entry": info["has_entry"]}
        bak = folder / BACKUP_DIR
        if info["has_entry"] and bak.is_dir() and any(bak.glob(f"{b2s.name}.*")):
            applied.append(row)
            continue
        ini = _find(folder, names, ".ini")
        tv = ini_values(ini) if ini is not None else {}
        sv = tv.get("scoreview", {})

        def prio(r: str) -> int:
            v = sv.get(f"priority.{r}".casefold())
            try:
                return int(float(v)) if v not in (None, "") else app_prio.get(r, 0)
            except ValueError:
                return app_prio.get(r, 0)

        if not info["has_entry"] and prio("b2s") > prio("nixie"):
            empty.append({**row, "why": f"B2S {prio('b2s')} is above Nixie {prio('nixie')} on the ScoreView"})
        if _find(folder, names, ".nix") is not None:
            skipped.append({"table": folder.name, "why": "it has its own .nix layout, which places the DMD"})
            continue
        pup = pup_screens(plan) or {}
        if pup.get("on_dmd"):
            skipped.append({"table": folder.name, "why": f"its PuP pack{' ' + pup['pack'] if pup.get('pack') else ''} uses the DMD screen"})
            continue
        if pup.get("pack"):
            uses = pup.get("uses")
            row["screens"] = f"PuP pack {pup['pack']}: " + (", ".join(uses) if uses else "no screens.pup" if uses is None else "nothing on screen")
        else:
            row["screens"] = "B2S only"
        ov = None
        for c in (getattr(plan, "rom", None), getattr(plan, "base_rom", None), getattr(plan, "pup_pack", None), plan.stem):
            if c and c.casefold() in overrides:
                ov = overrides[c.casefold()]
                break
        src = ov if ov is not None and ov.left is not None else global_ov
        nopos = {"table": folder.name, "why": "DmdDevice.ini (10.8) has no DMD position for it, of its own or a global one"}
        if src is None or src.left is None or src.top is None:
            skipped.append(nopos)
            continue
        w = (ov.width if ov is not None and ov.width else None) or (global_ov.width if global_ov is not None else None)
        h = (ov.height if ov is not None and ov.height else None) or (global_ov.height if global_ov is not None else None)
        if not w or not h:
            skipped.append(nopos)
            continue
        pos = (int(src.left), int(src.top), int(w), int(h))
        mon = next((m for m in monitors if m["left"] <= pos[0] < m["left"] + m["width"] and m["top"] <= pos[1] < m["top"] + m["height"]), None)
        if mon is None:
            skipped.append({"table": folder.name, "why": f"its DmdDevice.ini position ({pos[0]}, {pos[1]}) is not on any of your screens"})
            continue
        rect = scaled_rect(pos, mon, info["size"])
        if rect is None:
            skipped.append({"table": folder.name, "why": "its DmdDevice.ini DMD window does not fit on the backglass picture"})
            continue
        offer.append({**row, "rect": list(rect), "from": "its own DmdDevice.ini position" if ov is not None and ov.left is not None else "the global DmdDevice.ini position"})
    return {"offer": offer, "empty": empty, "applied": applied, "skipped": skipped}


# --------------------------------------------------------------------------- writing


def apply(rows: list[dict[str, Any]], merge_ini_section: Callable[..., str], delete_key: str) -> dict[str, Any]:
    """Give each table its DMD entry, B2S first and a full-screen ScoreView in its own ini."""

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    done: list[str] = []
    for r in rows:
        b2s = Path(r["b2s"])
        folder = b2s.parent
        data = b2s.read_bytes()
        new = with_entry(data, tuple(r["rect"]))  # type: ignore[arg-type]
        bak = folder / BACKUP_DIR
        bak.mkdir(exist_ok=True)
        shutil.copy2(b2s, bak / f"{b2s.name}.{stamp}")
        tmp = b2s.with_name(b2s.name + ".tmp")
        tmp.write_bytes(new)
        tmp.replace(b2s)  # a new file: a hardlinked 10.8 copy keeps the original
        ini = _find(folder, [r["stem"], folder.name], ".ini") or folder / f"{r['stem']}.ini"
        text = ini.read_bytes().decode("utf-8", errors="surrogateescape") if ini.is_file() else ""
        if ini.is_file():
            shutil.copy2(ini, bak / f"{ini.name}.{stamp}")
        text = merge_ini_section(text, "ScoreView", {"Priority.B2S": B2S_FIRST, "ScoreViewFullScreen": "1"},
                                 header_comment="Backglass FullDMD art with the DMD inside it (VPX Migration Wizard)")
        ini.write_bytes(text.encode("utf-8", errors="surrogateescape"))
        done.append(r["table"])
    return {"done": done, "message": (f"Backglass art set for {len(done)} table(s). Start one to check the DMD sits in its window; "
                                      "fine-tune it in F12 > B2S if needed." if done else "Nothing was changed.")}


def undo(rows: list[dict[str, Any]], merge_ini_section: Callable[..., str], delete_key: str) -> dict[str, Any]:
    """Put each table's ``.directb2s`` (and ini) back as it was before the wizard changed it."""

    done: list[str] = []
    for r in rows:
        b2s = Path(r["b2s"])
        folder = b2s.parent
        bak = folder / BACKUP_DIR
        olds = sorted(bak.glob(f"{b2s.name}.*")) if bak.is_dir() else []
        if not olds:
            continue
        tmp = b2s.with_name(b2s.name + ".tmp")
        shutil.copy2(olds[0], tmp)  # the oldest backup is the original
        tmp.replace(b2s)
        olds[0].unlink()
        for extra in olds[1:]:
            extra.unlink()
        ini = _find(folder, [r["stem"], folder.name], ".ini")
        if ini is not None:
            ib = sorted(bak.glob(f"{ini.name}.*"))
            if ib:
                shutil.copy2(ib[0], ini)
                for x in ib:
                    x.unlink()
            else:
                text = ini.read_bytes().decode("utf-8", errors="surrogateescape")
                ini.write_bytes(merge_ini_section(text, "ScoreView", {"Priority.B2S": delete_key, "ScoreViewFullScreen": delete_key}).encode("utf-8", errors="surrogateescape"))
        done.append(r["table"])
    return {"done": done, "message": f"Put back as before for {len(done)} table(s)." if done else "Nothing to put back."}


# --------------------------------------------------------------------------- self test


def self_test(core: Any) -> None:
    import tempfile

    png = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR" + struct.pack(">II", 1920, 1080) + b"\x08\x02\x00\x00\x00" + b"\x00" * 64
    assert image_size(png) == (1920, 1080)
    jpg = b"\xff\xd8\xff\xe0\x00\x10" + b"J" * 14 + b"\xff\xc0\x00\x11\x08" + struct.pack(">HH", 720, 1280) + b"\x00" * 20
    assert image_size(jpg) == (1280, 720)
    mon = {"left": 4480, "top": 0, "width": 1280, "height": 720}
    assert scaled_rect((4625, 333, 1008, 331), mon, (1920, 1080)) == (218, 500, 1512, 496)
    assert scaled_rect((100, 100, 50, 50), mon, (1920, 1080)) is None  # not on the DMD screen
    xml = ("<DirectB2SData>\r\n  <Images>\r\n    <DMDImage Value=\"" + base64.b64encode(png).decode() + "\" />\r\n  </Images>\r\n</DirectB2SData>\r\n").encode()
    with tempfile.TemporaryDirectory() as td:
        base = Path(td); tables = base / "Tables"; d = tables / "FT"; d.mkdir(parents=True)
        (d / "FT.vpx").write_bytes(b"x"); (d / "FT.directb2s").write_bytes(xml)
        (d / "FT.ini").write_text("[Player]\r\nDayNight = 40\r\n[ScoreView]\r\nPriority.B2S = 50\r\n", encoding="utf-8")
        info = inspect(d / "FT.directb2s")
        assert info["frame"] and info["size"] == (1920, 1080) and not info["has_entry"], info

        class Ov:
            def __init__(self, l, t, w, h): self.left, self.top, self.width, self.height = l, t, w, h
        class P:
            stem, rom, base_rom, pup_pack, dest_dir = "FT", "ft_l5", None, None, d
        def vals(p):
            return core.read_ini_values(p) if p is not None and p.is_file() else {}
        nopup = lambda p: {"pack": "", "on_dmd": False, "uses": None}
        rv = review(tables, [P()], {"ft_l5": Ov(4625, 333, 1008, 331)}, None, [mon], vals, {"nixie": 30, "b2s": 20}, nopup)
        assert len(rv["offer"]) == 1 and rv["offer"][0]["rect"] == [218, 500, 1512, 496] and rv["offer"][0]["screens"] == "B2S only", rv
        assert not rv["skipped"], rv
        bgpup = review(tables, [P()], {"ft_l5": Ov(4625, 333, 1008, 331)}, None, [mon], vals, {}, lambda p: {"pack": "ft_pup", "on_dmd": False, "uses": ["Topper", "Backglass"]})
        assert bgpup["offer"][0]["screens"] == "PuP pack ft_pup: Topper, Backglass", bgpup
        nopos = review(tables, [P()], {}, None, [mon], vals, {}, nopup)
        assert not nopos["offer"] and "no DMD position" in nopos["skipped"][0]["why"], nopos
        offscr = review(tables, [P()], {"ft_l5": Ov(100, 100, 50, 50)}, None, [mon], vals, {}, nopup)
        assert not offscr["offer"] and "not on any of your screens" in offscr["skipped"][0]["why"], offscr
        assert len(rv["empty"]) == 1, rv  # its own ini puts B2S (50) above Nixie (30): an empty DMD window today
        link = base / "linked.directb2s"
        try:
            import os
            os.link(d / "FT.directb2s", link)
        except OSError:
            link = None
        out = apply(rv["offer"], core.merge_ini_section, core.INI_DELETE_KEY)
        new = (d / "FT.directb2s").read_bytes()
        assert out["done"] == ["FT"] and b'<DMD Target="ScoreView" X="218" Y="500" W="1512" H="496"' in new and new.startswith(xml[:40]), new[-300:]
        if link is not None:
            assert link.read_bytes() == xml  # the hardlinked 10.8 copy is untouched
        ini = (d / "FT.ini").read_bytes().decode()
        assert "ScoreViewFullScreen = 1" in ini and "Priority.B2S = 40" in ini and "DayNight = 40" in ini, ini
        rv2 = review(tables, [P()], {"ft_l5": Ov(4625, 333, 1008, 331)}, None, [mon], vals, {"nixie": 30, "b2s": 20}, nopup)
        assert not rv2["offer"] and not rv2["empty"] and len(rv2["applied"]) == 1, rv2
        again = with_entry(new, (1, 2, 30, 8))  # replaced, not added twice
        assert again.count(b'Target="ScoreView"') == 1 and b'X="1"' in again
        u = undo(rv2["applied"], core.merge_ini_section, core.INI_DELETE_KEY)
        assert u["done"] == ["FT"] and (d / "FT.directb2s").read_bytes() == xml and "Priority.B2S = 50" in (d / "FT.ini").read_bytes().decode()
        # a PuP pack on the ScoreView, or the table's own .nix: not offered
        onpup = review(tables, [P()], {"ft_l5": Ov(4625, 333, 1008, 331)}, None, [mon], vals, {}, lambda p: {"pack": "ft_pup", "on_dmd": True, "uses": ["DMD"]})
        assert not onpup["offer"] and onpup["skipped"][0]["why"] == "its PuP pack ft_pup uses the DMD screen", onpup
        (d / "FT.nix").write_text("x", encoding="utf-8")
        nx = review(tables, [P()], {"ft_l5": Ov(4625, 333, 1008, 331)}, None, [mon], vals, {}, nopup)
        assert not nx["offer"] and ".nix" in nx["skipped"][0]["why"], nx
        (d / "FT.nix").unlink()
        pd = base / "pup"; pd.mkdir()
        assert pup_screens_used(pd) is None
        (pd / "Screens.pup").write_text("ScreenNum,ScreenDes,PlayList,PlayFile,Loopit,Active,Priority,CustomPos\n"
                                        "0,Topper,,,,show,,\n1,DMD,,,,off,,\n2,Backglass,,,,show,,\n4,Music,,,,musiconly,,\n"
                                        "11,Overlay,,,,show,,\"2,0,0,100,100\"\n", encoding="utf-8")
        assert pup_screens_used(pd) == ["Topper", "Backglass"], pup_screens_used(pd)
    print("vpx109_b2sart self-test passed")
