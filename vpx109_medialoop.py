#!/usr/bin/env python3
"""VPX Migration Wizard: DMD & FullDMD for tables without a PuP pack, through the MediaLoop plugin (step 6).

The gap it fills: in 10.8, Popper showed a table's FullDMD media on the DMD screen under the DMD; VPX 10.9 draws
that screen itself, so only tables with a PuP pack (or B2S art) get it.  MediaLoop (Ltek/vpx-medialoop) loops the table's
``medias\\(ScoreView) *`` video on the DMD screen and draws the live DMD on it at ``[Plugin.MediaLoop]
ScoreView.DMD`` from the table's ``.ini``.  It reads that section itself, so the VPX bug that ignores a
table's renderer priorities when it is started from VPX's table menu does not affect it.

For each migrated table that has no PuP pack drawing the DMD screen:

- with a ``(ScoreView)`` video: the table's ``.ini`` makes the DMD screen whole (a window over the whole screen,
  so a DMD-sized window in ``VPinballX.ini`` or the table's ``.ini`` does not squeeze the video) and gets
  ``ScoreView.DMD`` from its ``DmdDevice.ini`` section (else ``[virtualdmd]``).  A ``ScoreView.DMD`` the user set
  (not the 10.8 one and not the one the wizard wrote) is kept and listed;
- whose DMD screen belongs to another renderer (backglass art or a self-contained B2S DMD: ``Priority.B2S``
  40 or more in its ``.ini``; or its own ``.nix`` layout): ``ScoreView = none``, so MediaLoop steps aside;
- without a ``(ScoreView)`` video: listed, not changed (they keep their DMD window for Popper-style play).

Globally: ``[Plugin.MediaLoop] Enable = 1`` and ``[ScoreView] Priority.MediaLoop = 35`` (above Nixie 30,
below PuP).  Every file is backed up into ``vpxwiz-backup`` first.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import io
import json
import re
import shutil
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import vpx109_pupdmd as pupdmd

BACKUP_DIR = "vpxwiz-backup"
BACKUP_TAG = "medialoop"
SECTION = "Plugin.MediaLoop"
PRIORITY = "35"
_MEDIA_EXT = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".mpg", ".mpeg", ".m4v", ".f4v", ".wmv", ".flv", ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}


def plugin_info(vpx_root: Path | None) -> dict[str, Any]:
    """``{installed, version, folder}`` of MediaLoop in VPX's plugins folder."""

    out: dict[str, Any] = {"installed": False, "version": "", "folder": "", "cfg_version": "", "dll_version": "", "mismatch": False}
    if vpx_root is None:
        return out
    plugins = pupdmd._find_ci(vpx_root, "plugins", want_dir=True)
    folder = pupdmd._find_ci(plugins, "medialoop", want_dir=True) if plugins else None
    cfg = pupdmd._find_ci(folder, "plugin.cfg", want_dir=False) if folder else None
    if cfg is None:
        return out
    out["folder"] = str(folder)
    out["installed"] = pupdmd._find_ci(folder, "plugin-medialoop64.dll", want_dir=False) is not None
    m = re.search(r'^\s*version\s*=\s*"?([^"\r\n]+)"?', cfg.read_text(encoding="utf-8", errors="replace"), re.M)
    out["cfg_version"] = m.group(1).strip() if m else ""
    dll = pupdmd._find_ci(folder, "plugin-medialoop64.dll", want_dir=False)
    out["dll_version"] = dll_version(dll) if dll is not None else ""
    # the DLL is what VPX loads: its version wins; plugin.cfg saying something else is a broken install
    out["version"] = out["dll_version"] or out["cfg_version"]
    out["mismatch"] = bool(out["dll_version"] and out["cfg_version"] and out["dll_version"] != out["cfg_version"])
    return out


_DLL_VER = re.compile(rb"VPX MediaLoop (\d{4}\.\d{2}\.\d{2}\.\d+) loaded")


def dll_version(path: Path) -> str:
    """The version built into ``plugin-medialoop64.dll`` (its ``VPX MediaLoop <version> loaded`` log line)."""

    try:
        m = _DLL_VER.search(path.read_bytes())
    except OSError:
        return ""
    return m.group(1).decode() if m else ""


def scoreview_media(folder: Path) -> list[str]:
    medias = pupdmd._find_ci(folder, "medias", want_dir=True)
    if medias is None:
        return []
    try:
        return sorted(f.name for f in medias.iterdir() if f.is_file() and f.name.casefold().startswith("(scoreview)") and f.suffix.casefold() in _MEDIA_EXT)
    except OSError:
        return []


def _rect_str(r: list[int]) -> str:
    return ",".join(str(v) for v in r)


def review(tables: Path, plans: list[Any], per_rom: dict[str, Any], global_ov: Any, screen: tuple[tuple[int, int], tuple[int, int]] | None,
           ini_values: Callable[[Path], dict[str, dict[str, str]]], pup_uses_dmd: Callable[[Path], bool],
           app_sv: dict[str, str] | None = None) -> dict[str, Any]:
    """``{fix, good, other, applied, custom}``: ``fix`` rows have ``issues`` and ``plan``; ``other`` rows a ``why``;
    ``custom`` rows a DMD position the user set (``have``), put back to the 10.8 one (``plan``) only when ticked."""

    out: dict[str, list[dict[str, Any]]] = {"fix": [], "good": [], "other": [], "applied": [], "custom": [], "restore": []}
    app_sv = app_sv or {}
    seen: set[str] = set()
    for plan in plans:
        dest = getattr(plan, "dest_dir", None)
        if not dest:
            continue
        folder = tables / Path(dest).name
        if not folder.is_dir() or folder.name.casefold() in seen:
            continue
        seen.add(folder.name.casefold())
        names = [str(n) for n in (getattr(plan, "pup_dir", None) and Path(plan.pup_dir).name, getattr(plan, "rom", None), getattr(plan, "base_rom", None), getattr(plan, "pup_pack", None)) if n]
        pack, _empty = pupdmd.find_pack(folder, names)
        if pack is not None and pup_uses_dmd(pack):
            continue  # the PuP repair handles these
        ini = pupdmd._find_ci(folder, f"{plan.stem}.ini", want_dir=False) or pupdmd._find_ci(folder, f"{folder.name}.ini", want_dir=False) or folder / f"{plan.stem}.ini"
        vals = ini_values(ini) if ini.is_file() else {}
        sv, ml = vals.get("scoreview", {}), vals.get(SECTION.casefold(), {})
        row: dict[str, Any] = {"table": folder.name, "stem": plan.stem, "ini": str(ini), "issues": [], "plan": {}}
        media = scoreview_media(folder)
        b2s = pupdmd._num(sv.get("priority.b2s")) or 0
        nix = pupdmd._find_ci(folder, f"{plan.stem}.nix", want_dir=False) or pupdmd._find_ci(folder, f"{folder.name}.nix", want_dir=False)
        owner = (f"B2S draws its DMD screen (Priority.B2S = {b2s} in its .ini: backglass art or a self-contained B2S DMD)" if b2s >= 40
                 else f"its own Nixie layout {nix.name} draws its DMD screen" if nix is not None else "")
        if owner:
            row["why"] = owner
            if ml.get("scoreview", None) is None or ml.get("scoreview", "").casefold() not in {"", "none", "off"}:
                row["issues"].append(owner + ": MediaLoop must step aside")
                row["plan"]["none"] = True
        elif not media:
            out["other"].append({"table": folder.name, "why": "no (ScoreView) video in its medias folder: keeps its DMD window"})
            continue
        else:
            row["media"] = media[0] + (f" +{len(media) - 1}" if len(media) > 1 else "")
            why, upd = pupdmd.whole_screen(sv, app_sv, screen, vals.get("backglass", {}))
            if upd:
                row["issues"].append(why)
                row["plan"]["window"] = upd
            ov = None
            for c in (getattr(plan, "rom", None), getattr(plan, "base_rom", None), plan.stem):
                if c and str(c).casefold() in per_rom:
                    ov = per_rom[str(c).casefold()]
                    break
            want, src = pupdmd.expected_rect(ov, global_ov, screen[0], screen[1]) if screen else (None, "the DMD screen's position is unknown")
            row["want"], row["from"] = want, src
            have = (ml.get("scoreview.dmd") or ml.get("dmd") or "").replace(" ", "")
            row["have"] = have or "auto"
            if have and pupdmd.read_record(folder).get("ScoreView.DMD") == have:
                mine = own_backup(ini, have)
                if mine:  # the wizard replaced a position set by hand: offer it back
                    out["restore"].append({"table": folder.name, "ini": str(ini), "now": have, "mine": mine["dmd"], "at": mine["at"]})
            if want is not None and have != _rect_str(want):
                if pupdmd.set_by_user(folder, "ScoreView.DMD", have) and have.casefold() not in {"auto", "none", "off", "0"}:
                    row["custom"] = True
                    out["custom"].append({"table": folder.name, "stem": plan.stem, "ini": str(ini), "have": have, "want": want, "from": src,
                                          "issues": [], "plan": {"dmd": _rect_str(want)}})
                else:
                    row["issues"].append(f"live DMD at {have or 'auto (centered)'}; {src} says {_rect_str(want)}")
                    row["plan"]["dmd"] = _rect_str(want)
            elif want is None:
                row["note"] = f"DMD position not set: {src}; MediaLoop centers it"
            if ml.get("dmdbackground", "") == "0":
                row["note"] = (row.get("note", "") + "; " if row.get("note") else "") + (
                    "no black box behind the DMD (DMDBackground = 0). MediaLoop 2026.12.23.6 draws the box in the right place, so the line can go")
        bak = folder / BACKUP_DIR
        if bak.is_dir() and any(bak.glob(f"*.{BACKUP_TAG}-*")):
            out["applied"].append(row)
        (out["fix"] if row["plan"] else out["good"]).append(row)
    return out


def own_backup(ini: Path, now: str) -> dict[str, str] | None:
    """The newest backup of the table's ``.ini`` with another ``ScoreView.DMD`` than ``now`` (not auto / none)."""

    bak = ini.parent / BACKUP_DIR
    if not bak.is_dir():
        return None
    for f in sorted(bak.glob(f"{ini.name}.{BACKUP_TAG}-*"), reverse=True):
        if f.name.endswith(".none"):
            continue
        try:
            txt = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        sec = re.search(r"(?ims)^\[Plugin\.MediaLoop\][^\n]*\n(.*?)(?=^\[|\Z)", txt)
        m = re.search(r"(?im)^\s*(?:ScoreView\.DMD|DMD)\s*=\s*(.+?)\s*$", sec.group(1)) if sec else None
        v = m.group(1).replace(" ", "") if m else ""
        if v and v != now and v.casefold() not in {"auto", "none", "off", "0"}:
            t = re.search(r"(\d{8})-(\d{6})", f.name)
            return {"dmd": v, "at": f"{t.group(1)[:4]}-{t.group(1)[4:6]}-{t.group(1)[6:]} {t.group(2)[:2]}:{t.group(2)[2:4]}" if t else ""}
    return None


def restore_own(rows: list[dict[str, Any]], merge_ini_section: Callable[..., str]) -> dict[str, Any]:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    done = []
    for r in rows:
        ini = Path(r["ini"])
        bak = ini.parent / BACKUP_DIR
        bak.mkdir(exist_ok=True)
        shutil.copy2(ini, pupdmd.unique(bak / f"{ini.name}.{BACKUP_TAG}-{stamp}"))
        text = ini.read_bytes().decode("utf-8", errors="surrogateescape")
        ini.write_bytes(merge_ini_section(text, SECTION, {"ScoreView.DMD": r["mine"]}).encode("utf-8", errors="surrogateescape"))
        rec = pupdmd.read_record(ini.parent)
        rec.pop("ScoreView.DMD", None)
        (bak / pupdmd.RECORD).write_text(json.dumps(rec, indent=1), encoding="utf-8")
        done.append(r["table"])
    return {"done": done, "message": f"Put back the DMD position set by hand for {len(done)} table(s)." if done else "Nothing to put back."}


def global_plan(app_vals: dict[str, dict[str, str]]) -> dict[str, Any]:
    sv, ml = app_vals.get("scoreview", {}), app_vals.get(SECTION.casefold(), {})
    upd: dict[str, dict[str, str]] = {}
    if ml.get("enable", "") != "1":
        upd[SECTION] = {"Enable": "1"}
    if (pupdmd._num(sv.get("priority.medialoop")) or 0) != int(PRIORITY):
        upd["ScoreView"] = {"Priority.MediaLoop": PRIORITY}
    pup = pupdmd._num(sv.get("priority.pup")) or 0
    return {"updates": upd, "needs": bool(upd), "pup_below": pup <= int(PRIORITY), "pup": pup,
            "enable": ml.get("enable", ""), "priority": sv.get("priority.medialoop", "")}


def apply_global(app_ini: Path, updates: dict[str, dict[str, str]], merge_ini_section: Callable[..., str]) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(app_ini, app_ini.with_name(f"{app_ini.name}.bak-{stamp}"))
    text = app_ini.read_bytes().decode("utf-8", errors="surrogateescape")
    for sec, kv in updates.items():
        text = merge_ini_section(text, sec, kv)
    app_ini.write_bytes(text.encode("utf-8", errors="surrogateescape"))
    return "Set " + "; ".join(f"[{s}] " + ", ".join(f"{k} = {v}" for k, v in kv.items()) for s, kv in updates.items()) + f" in {app_ini.name} (backup {app_ini.name}.bak-{stamp})."


def apply(rows: list[dict[str, Any]], merge_ini_section: Callable[..., str], delete_key: str) -> dict[str, Any]:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    done: list[str] = []
    for r in rows:
        p, ini = r["plan"], Path(r["ini"])
        bak = ini.parent / BACKUP_DIR
        bak.mkdir(exist_ok=True)
        if ini.is_file():
            shutil.copy2(ini, pupdmd.unique(bak / f"{ini.name}.{BACKUP_TAG}-{stamp}"))
        else:
            (bak / f"{ini.name}.{BACKUP_TAG}-{stamp}.none").write_text(str(ini), encoding="utf-8")
        text = ini.read_bytes().decode("utf-8", errors="surrogateescape") if ini.is_file() else ""
        if p.get("window"):
            text = merge_ini_section(text, "ScoreView", pupdmd.window_updates(p["window"], delete_key),
                                     header_comment="The FullDMD video on the whole DMD screen (VPX Migration Wizard)")
        ml: dict[str, str] = {}
        if p.get("none"):
            ml["ScoreView"] = "none"
        if p.get("dmd"):
            ml["ScoreView.DMD"] = p["dmd"]
        if ml:
            text = merge_ini_section(text, SECTION, ml, header_comment="MediaLoop: the DMD screen's video and the live DMD's place (VPX Migration Wizard)")
        ini.write_bytes(text.encode("utf-8", errors="surrogateescape"))
        if p.get("dmd"):
            pupdmd.write_record(ini.parent, "ScoreView.DMD", p["dmd"])
        done.append(r["table"])
    return {"done": done, "message": f"Changed {len(done)} table(s). Start one to check the FullDMD video and the DMD's place." if done else "Nothing was changed."}


def undo(rows: list[dict[str, Any]]) -> dict[str, Any]:
    done: list[str] = []
    for r in rows:
        ini = Path(r["ini"])
        bak = ini.parent / BACKUP_DIR
        if not bak.is_dir():
            continue
        olds = sorted(f for f in bak.iterdir() if re.match(rf"^{re.escape(ini.name)}\.{BACKUP_TAG}-\d{{8}}-\d{{6}}(-\d+)?(\.none)?$", f.name, re.I))
        if not olds:
            continue
        first = olds[0]
        if first.name.endswith(".none"):
            if ini.is_file():
                ini.unlink()
        else:
            shutil.copy2(first, ini)
        for f in olds:
            f.unlink()
        rec = pupdmd.read_record(ini.parent)
        if rec.pop("ScoreView.DMD", None) is not None:
            (bak / pupdmd.RECORD).write_text(json.dumps(rec, indent=1), encoding="utf-8")
        done.append(r["table"])
    return {"done": done, "message": f"Put back as before for {len(done)} table(s)." if done else "Nothing to put back."}


# --------------------------------------------------------------------------- install (test builds)

REPO = "Ltek/vpx-medialoop"
FILES_API = f"https://api.github.com/repos/{REPO}/contents/?ref=release-files"
RAW = f"https://raw.githubusercontent.com/{REPO}/release-files/"
_ZIP_RE = re.compile(r"^vpx-medialoop-(\d{4}\.\d{2}\.\d{2}\.\d+)\.zip$", re.I)


def _get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "vpx-migration-wizard"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https GitHub URLs
        return resp.read()


def newest_online(get: Callable[[str], bytes] = _get) -> dict[str, Any]:
    """``{name, version, url}`` of the newest plugin ZIP on the repo's release-files branch."""

    items = json.loads(get(FILES_API).decode("utf-8"))
    zips = [(m.group(1), it["name"]) for it in items if isinstance(it, dict) and (m := _ZIP_RE.match(str(it.get("name", ""))))]
    if not zips:
        raise ValueError(f"No MediaLoop ZIP found on {REPO} (release-files).")
    version, name = max(zips, key=lambda z: [int(x) for x in z[0].split(".")])
    return {"name": name, "version": version, "url": RAW + name}


def read_zip(data: bytes) -> dict[str, Any]:
    """Check a plugin ZIP: ``{files: {relative name: bytes}, version}`` of its ``medialoop`` folder."""

    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("Not a ZIP file.") from exc
    files: dict[str, bytes] = {}
    for info in zf.infolist():
        name = info.filename.replace("\\", "/")
        if info.is_dir() or ".." in name.split("/"):
            continue
        parts = name.split("/")
        if len(parts) == 2 and parts[0].casefold() == "medialoop":
            files[parts[1]] = zf.read(info)
    cfg = next((v for k, v in files.items() if k.casefold() == "plugin.cfg"), None)
    dll = next((v for k, v in files.items() if k.casefold() == "plugin-medialoop64.dll"), None)
    if cfg is None or dll is None or b'id = "MediaLoop"' not in cfg:
        raise ValueError("This ZIP is not a MediaLoop plugin (it needs medialoop\\plugin.cfg and medialoop\\plugin-medialoop64.dll).")
    if dll[:2] != b"MZ":
        raise ValueError("plugin-medialoop64.dll in the ZIP is not a Windows DLL.")
    m = re.search(rb'^\s*version\s*=\s*"?([^"\r\n]+)', cfg, re.M)
    return {"files": files, "version": m.group(1).decode().strip() if m else ""}


def install(vpx_root: Path, data: bytes) -> dict[str, Any]:
    """Install a plugin ZIP into ``<vpx_root>\\plugins\\medialoop``; an existing copy is moved to
    ``<vpx_root>\\_previous\\medialoop-<stamp>`` (not inside plugins, where VPX would load it a second time)."""

    z = read_zip(data)
    plugins = pupdmd._find_ci(vpx_root, "plugins", want_dir=True)
    if plugins is None:
        raise ValueError(f"No plugins folder in {vpx_root}: is VPX 10.9 installed there?")
    dest = pupdmd._find_ci(plugins, "medialoop", want_dir=True) or plugins / "medialoop"
    moved = ""
    if dest.exists():
        prev = vpx_root / "_previous"
        prev.mkdir(exist_ok=True)
        target = prev / f"medialoop-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        shutil.move(str(dest), str(target))
        moved = str(target)
    dest.mkdir(parents=True)
    for name, blob in z["files"].items():
        (dest / name).write_bytes(blob)
    check = plugin_info(vpx_root)  # read it back: the DLL VPX will load must be the version just downloaded
    if check.get("version") != z["version"] or check.get("mismatch"):
        raise ValueError(f"MediaLoop {z['version']} was written to {dest}, but the DLL there reports {check.get('dll_version') or 'no version'}"
                         f" (plugin.cfg {check.get('cfg_version') or '-'}): close VPX and Popper and install again.")
    return {"version": z["version"], "folder": str(dest), "previous": moved,
            "message": f"MediaLoop {z['version']} installed in {dest}." + (f" The old copy is in {moved}." if moved else "")
                       + " It runs once [Plugin.MediaLoop] Enable = 1 (the settings button below)."}


def self_test(core: Any) -> None:
    import tempfile

    class Ov:
        def __init__(self, l, t, w, h):
            self.left, self.top, self.width, self.height = l, t, w, h

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        tables = base / "Tables"

        def table(name: str, rom: str, ini: str, media: bool = True, screens: str | None = None, nix: bool = False) -> Any:
            d = tables / name
            (d / "medias").mkdir(parents=True)
            (d / f"{name}.vpx").write_bytes(b"x")
            if ini:
                (d / f"{name}.ini").write_text(ini, encoding="utf-8")
            if media:
                (d / "medias" / f"(ScoreView) {name}.mp4").write_bytes(b"v")
            (d / "pupvideos" / rom).mkdir(parents=True)
            if screens:
                (d / "pupvideos" / rom / "screens.pup").write_text("ScreenNum,ScreenDes,PlayList,PlayFile,Loopit,Active,Priority,CustomPos\n" + screens, encoding="utf-8")
            if nix:
                (d / f"{name}.nix").write_text("x", encoding="utf-8")

            class P:
                pass
            p = P()
            p.stem, p.rom, p.base_rom, p.pup_pack, p.pup_dir, p.dest_dir = name, rom, None, None, None, d
            return p

        cc = table("Cactus", "cc_13", "[ScoreView]\r\nScoreViewWndX = 19\r\nScoreViewWndY = 314\r\nScoreViewWidth = 985\r\nScoreViewHeight = 265\r\nScoreViewFullScreen = 0\r\n",
                   screens="1,DMD,,,0,off,,\n2,Backglass,,,0,ForceBack,,\n")
        bat = table("Batman", "bdk_294", "", screens="5,FullDMD,FullDMD,a.mp4,0,ForceBack,0,\n")
        art = table("Art", "art_1", "[ScoreView]\r\nPriority.B2S = 40\r\nScoreViewFullScreen = 1\r\n")
        nom = table("NoMedia", "nm_1", "", media=False)
        nx = table("Nixed", "nx_1", "", nix=True)
        per_rom = {"cc_13": Ov(4499, 314, 985, 265)}
        g = Ov(4625, 333, 1008, 331)
        scr = ((4480, 0), (1280, 720))
        vals = lambda p: core.read_ini_values(p) if p.is_file() else {}
        uses = lambda pk: bool(core.inspect_pup_screens(pk).has_active_scoreview)
        rv = review(tables, [cc, bat, art, nom, nx], per_rom, g, scr, vals, uses)
        fix = {r["table"]: r for r in rv["fix"]}
        assert set(fix) == {"Cactus", "Art", "Nixed"}, rv
        assert fix["Cactus"]["plan"]["dmd"] == "19,314,985,265" and fix["Cactus"]["plan"]["window"]["ScoreViewWidth"] == "1280", fix["Cactus"]
        assert fix["Art"]["plan"] == {"none": True} and fix["Nixed"]["plan"] == {"none": True}, fix
        assert [r["table"] for r in rv["other"]] == ["NoMedia"], rv["other"]
        out = apply(list(fix.values()), core.merge_ini_section, core.INI_DELETE_KEY)
        assert len(out["done"]) == 3
        t = (tables / "Cactus" / "Cactus.ini").read_text(encoding="utf-8")
        assert "ScoreViewWndX = 0" in t and "ScoreViewHeight = 720" in t and "ScoreView.DMD = 19,314,985,265" in t and "[Plugin.MediaLoop]" in t, t
        assert pupdmd.read_record(tables / "Cactus") == {"ScoreView.DMD": "19,314,985,265"}
        assert "ScoreView = none" in (tables / "Nixed" / "Nixed.ini").read_text(encoding="utf-8")
        assert core.medialoop_places_dmd(tables / "Cactus" / "Cactus.ini") == "19,314,985,265"  # migration and the DMD report treat it as placed
        assert core.medialoop_places_dmd(tables / "Nixed" / "Nixed.ini") == ""
        rv2 = review(tables, [cc, bat, art, nom, nx], per_rom, g, scr, vals, uses)
        assert not rv2["fix"] and len(rv2["applied"]) == 3, rv2
        # a ScoreView.DMD the user set is kept and listed; DMDBackground = 0 is noted
        ci = tables / "Cactus" / "Cactus.ini"
        ci.write_text(ci.read_text(encoding="utf-8").replace("ScoreView.DMD = 19,314,985,265", "ScoreView.DMD = 44, 388, 1188, 297\r\nDMDBackground = 0"), encoding="utf-8")
        rv3 = review(tables, [cc], per_rom, g, scr, vals, uses)
        assert not rv3["fix"] and rv3["custom"][0]["have"] == "44,388,1188,297" and rv3["custom"][0]["plan"] == {"dmd": "19,314,985,265"}, rv3
        assert "DMDBackground = 0" in rv3["good"][0]["note"], rv3
        apply(rv3["custom"], core.merge_ini_section, core.INI_DELETE_KEY)  # "Use the 10.8 position" on it
        rv3b = review(tables, [cc], per_rom, g, scr, vals, uses)
        assert rv3b["restore"] and rv3b["restore"][0]["mine"] == "44,388,1188,297", rv3b
        restore_own(rv3b["restore"], core.merge_ini_section)
        rv3c = review(tables, [cc], per_rom, g, scr, vals, uses)
        assert not rv3c["restore"] and rv3c["custom"][0]["have"] == "44,388,1188,297", rv3c
        # the DMD screen must be whole: a DMD-sized VPinballX.ini window is fixed in the table's .ini
        small = {"scoreviewwndx": "145", "scoreviewwndy": "333", "scoreviewwidth": "1008", "scoreviewheight": "331", "scoreviewfullscreen": "0"}
        assert not review(tables, [cc], per_rom, g, scr, vals, uses, small)["fix"]  # its own .ini is whole
        undo(rv2["applied"])
        assert "ScoreViewWndX = 19" in (tables / "Cactus" / "Cactus.ini").read_text(encoding="utf-8")
        assert "ScoreView.DMD" not in pupdmd.read_record(tables / "Cactus")
        bat2 = table("NoLines", "nl_1", "")
        rs = review(tables, [bat2], per_rom, g, scr, vals, uses, small)["fix"]
        assert rs and "VPinballX.ini makes the DMD screen a window" in rs[0]["issues"][0] and rs[0]["plan"]["dmd"] == "145,333,1008,331", rs
        assert not (tables / "Nixed" / "Nixed.ini").exists()  # there was none before
        gp = global_plan({"scoreview": {"priority.pup": "45", "priority.nixie": "30"}})
        assert gp["needs"] and gp["updates"] == {"Plugin.MediaLoop": {"Enable": "1"}, "ScoreView": {"Priority.MediaLoop": "35"}} and not gp["pup_below"], gp
        app = base / "VPinballX.ini"
        app.write_text("[ScoreView]\r\nPriority.PUP = 45\r\n[Plugin.MediaLoop]\r\nEnable = 0\r\n", encoding="utf-8")
        apply_global(app, gp["updates"], core.merge_ini_section)
        a = app.read_text(encoding="utf-8")
        assert "Enable = 1" in a and "Priority.MediaLoop = 35" in a and not global_plan(core.read_ini_values(app))["needs"], a
        vr = base / "VPinballX"
        (vr / "plugins" / "medialoop").mkdir(parents=True)
        (vr / "plugins" / "medialoop" / "plugin.cfg").write_text('[configuration]\nid = "MediaLoop"\nversion = "2026.12.22.4"\n', encoding="utf-8")
        (vr / "plugins" / "medialoop" / "plugin-medialoop64.dll").write_bytes(b"MZ ======== VPX MediaLoop 2026.12.22.4 loaded")
        pi = plugin_info(vr)
        assert pi["installed"] and pi["version"] == "2026.12.22.4", pi
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("medialoop/plugin.cfg", '[configuration]\nid = "MediaLoop"\nversion = "2026.12.22.9"\n')
            zf.writestr("medialoop/plugin-medialoop64.dll", b"MZ" + b"0" * 10 + b" VPX MediaLoop 2026.12.22.9 loaded")
            zf.writestr("medialoop/README.md", "r")
        res = install(vr, buf.getvalue())
        assert res["version"] == "2026.12.22.9" and res["previous"] and plugin_info(vr)["version"] == "2026.12.22.9", res
        # a DLL that is not the one in plugin.cfg (an old copy put back): seen, and an install that leaves one is refused
        (vr / "plugins" / "medialoop" / "plugin-medialoop64.dll").write_bytes(b"MZ VPX MediaLoop 2026.12.22.5 loaded")
        pm = plugin_info(vr)
        assert pm["version"] == "2026.12.22.5" and pm["mismatch"] and pm["cfg_version"] == "2026.12.22.9", pm
        bad = io.BytesIO()
        with zipfile.ZipFile(bad, "w") as zf:
            zf.writestr("medialoop/plugin.cfg", '[configuration]\nid = "MediaLoop"\nversion = "2026.12.23.7"\n')
            zf.writestr("medialoop/plugin-medialoop64.dll", b"MZ VPX MediaLoop 2026.12.22.5 loaded")
        try:
            install(vr, bad.getvalue())
            raise AssertionError("an install whose DLL is not its version was accepted")
        except ValueError as exc:
            assert "reports 2026.12.22.5" in str(exc)
        assert not any(p.name.startswith("medialoop-") for p in (vr / "plugins").iterdir())  # the old copy is not left in plugins
        try:
            read_zip(b"nope")
            raise AssertionError("a bad ZIP was accepted")
        except ValueError:
            pass
        listing = json.dumps([{"name": "vpx-medialoop-2026.12.22.4.zip"}, {"name": "vpx-medialoop-2026.12.22.10.zip"}, {"name": "README.md"}]).encode()
        assert newest_online(lambda u: listing)["version"] == "2026.12.22.10"
    print("vpx109_medialoop self-test passed")
