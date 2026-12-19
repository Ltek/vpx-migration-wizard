#!/usr/bin/env python3
"""VPX Migration Wizard: what each scan note means for the user.

The scanner writes one free-text note per finding.  This module sorts every note into

* ``fixed``: the wizard already handled it during the migration (nothing for you to do),
* ``user``:  you have to do something (download a file, check a setting, replace a table),
* ``info``:  for your information only,

and gives each a short text (the full note stays available).  It also decides what counts as
"missing": a table without a backglass but with a PuP pack (or the other way round) is normal, so
only a table missing BOTH is reported.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import re
from typing import Any

# (regex, kind, short text); the first match wins.  Short texts are what the table shows.
RULES: list[tuple[str, str, str]] = [
    # ---- you have to do something
    (r"VPinSPA", "user", "Uses VPinSPA, which VPX 10.9 does not support: the table needs an updated version."),
    (r"requires a \.cROMc", "user", "Colorization is in an old Serum format: VPX 10.9 needs a .cROMc file (download an updated pack)."),
    (r"encrypted \.pac", "user", "Colorization is an encrypted .pac file, which VPX 10.9 cannot read: get a .pal/.vni or .cROMc pack."),
    (r"no \.cROMc/\.cRZ/\.vni/\.pal/\.pac files|no \.cRZ/\.vni/\.pal/\.pac files", "user", "Colorization folder is empty: add the colorization files or delete the folder."),
    (r"screens\.pup", "user", "The PuP pack's screen layout (screens.pup) needs checking in VPX 10.9."),
    (r"DmdDevice\.ini override needs display check", "user", "DMD position was copied, but check where the DMD shows in VPX 10.9 (it was on another screen in 10.8)."),
    (r"DmdDevice\.ini has per-ROM override", "user", "This table had its own DMD settings in 10.8: check the DMD in VPX 10.9."),
    (r"B2STableSettings\.xml; review", "user", "This table had its own backglass settings in 10.8: check the backglass in VPX 10.9."),
    (r"VPinMAME registry has per-ROM override", "user", "This table had its own PinMAME settings in 10.8 (sound, DIP switches ...): check them in VPX 10.9."),
    (r"legacy B2S \.res", "user", "Old backglass screen file (.res) is not used by VPX 10.9: set the backglass position in VPX 10.9."),
    (r"Popper AltRunMode", "user", "Popper starts this table in a special mode: check the backglass, PuP and AltSound settings in VPX 10.9."),
    (r"Popper custom launch", "user", "Popper has a custom launch line for this table: check it still works with VPX 10.9."),
    (r"no music file was copied", "user", "The table builds its music file names in code and no music was found: copy its music folder by hand."),
    (r"is a video; install ffmpeg", "user", "Popper's DMD picture is a video: install ffmpeg so the wizard can make the .nix background, or skip it."),
    (r"script ROM .* differs from Popper ROM", "user", "The table script and Popper name different ROMs: the script's ROM was used. Check the table runs."),
    (r"cfb reader failed|no script found", "user", "The wizard could not read this table's script: check the table in VPX 10.9."),
    (r"Paths too long", "user", "A file path is too long for Windows: shorten the table or folder name."),
    (r"scan failed|transfer failed", "user", "Scanning or copying failed: see the details and migrate this table again."),
    # ---- done by the wizard
    (r"^migrated DmdDevice\.ini", "fixed", "DMD position from 10.8 copied into the table's 10.9 settings."),
    (r"^migrated B2STableSettings\.xml", "fixed", "Backglass settings from 10.8 copied into the table's 10.9 settings."),
    (r"^migrated VPinMAME registry", "fixed", "PinMAME settings from 10.8 copied into the table's 10.9 settings."),
    (r"Priority\.B2S=40", "fixed", "Backglass scores kept on the DMD screen (set for this table)."),
    (r"Priority\.PUP=40", "fixed", "PuP pack set to show on the DMD screen (set for this table)."),
    (r"^generated .*\.nix", "fixed", "DMD background layout (.nix) made from Popper's picture."),
    (r"parked backglass .* was restored", "fixed", "A renamed backglass file was found and restored."),
    (r"found both \.directb2s and parked backglass", "fixed", "Two backglass files found: both kept."),
    (r"^copied \d+ matching audio", "fixed", "Music files the table builds in code were found and copied."),
    (r"all potential ROMs copied", "fixed", "The table can use several ROMs: all of them were copied."),
    (r"ROM taken from Popper", "fixed", "The table script names no ROM: Popper's ROM was used."),
    (r"skipped empty PUPVideos", "fixed", "Empty PuP video folder skipped."),
    (r"^skipped .* because .* is already in the pack", "fixed", "Duplicate file in the pack skipped."),
    (r"copied the shared", "fixed", "High scores: the shared save file was copied (it holds every table's scores)."),
    (r"VPReg\.stg is created empty|is created empty", "info", "High scores start fresh: this table's saved scores could not be separated."),
    # ---- information
    (r"matches global \[virtualdmd\]", "info", "DMD settings are the same as everywhere else: nothing to copy."),
]


def classify(message: str) -> dict[str, str]:
    for pat, kind, short in RULES:
        if re.search(pat, message, re.IGNORECASE):
            return {"kind": kind, "short": short, "full": message}
    return {"kind": "info", "short": message if len(message) <= 120 else message[:117].rstrip() + "...", "full": message}


def notes_for(warnings: list[str], error: str = "") -> list[dict[str, str]]:
    out = [classify(w) for w in warnings]
    if error:
        out.insert(0, {"kind": "user", "short": "Scanning failed: see the details and scan again.", "full": error})
    seen: set[tuple[str, str]] = set()
    uniq = []
    for n in out:  # the same short text twice says nothing new
        key = (n["kind"], n["short"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(n)
    return uniq


def missing_view(missing: list[str], pup_pack: str, warn_one_of: bool = False) -> list[str]:
    """Missing items to show.  Without ``warn_one_of``, a missing backglass is only reported when the
    table also has no PuP pack (most tables have one or the other, rarely both)."""

    if warn_one_of:
        return list(missing)
    out = [m for m in missing if m != "directb2s"]
    has_pup = bool(pup_pack) and not any(m.startswith("PuP pack") for m in missing)
    if "directb2s" in missing and not has_pup:
        out.insert(0, "backglass and PuP pack (the table has neither)")
    return out


def self_test(core: Any = None) -> None:
    assert classify("script uses legacy VPinSPA.Controller (not supported ...)")["kind"] == "user"
    assert classify("migrated DmdDevice.ini [afm] override to X.ini [ScoreView] (pos)")["kind"] == "fixed"
    assert classify("DmdDevice.ini override needs display check: wrote X.ini ...")["kind"] == "user"
    assert classify("detected 3-screen B2S DMD: set Priority.B2S=40 in X.ini [ScoreView]")["kind"] == "fixed"
    assert classify("script calls SaveValue/LoadValue; user/VPReg.stg is created empty")["kind"] == "info"
    other = classify("x" * 200)
    assert other["kind"] == "info" and len(other["short"]) <= 120 and other["full"] == "x" * 200
    n = notes_for(["generated A.nix FullDMD layout (x)", "generated A.nix FullDMD layout (y)"], "boom")
    assert [x["kind"] for x in n] == ["user", "fixed"], n
    assert missing_view(["directb2s"], "afm") == []
    assert missing_view(["directb2s"], "") == ["backglass and PuP pack (the table has neither)"]
    assert missing_view(["directb2s", "PuP pack afm"], "afm")[0].startswith("backglass and PuP pack")
    assert missing_view(["directb2s", "ROM zip x"], "afm") == ["ROM zip x"]
    assert missing_view(["directb2s"], "afm", warn_one_of=True) == ["directb2s"]
    print("vpx109_notes self-test passed")


if __name__ == "__main__":
    self_test()
