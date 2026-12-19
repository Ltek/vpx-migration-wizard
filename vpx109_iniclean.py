#!/usr/bin/env python3
"""VPX Migration Wizard: clean up VPinballX.ini (repeated and no-longer-used settings).

A settings file carried over from 10.8 (and from the Windows registry before that) can hold the
same setting twice, spelled with different capitals (``DOFDroptargets`` and ``DOFDropTargets``).
VPX reads setting names without regard to case and, for a repeated name, uses the last one
(mINI, VPX 10.9.0), so the earlier lines do nothing.  The clean-up keeps the line VPX uses and
drops the others; it also drops settings VPX 10.9 no longer reads.  Nothing changes in how VPX
behaves.  A dated backup is made first.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import hashlib
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

# Settings VPX 10.9.0 no longer reads (checked in its source), as (section, key) in lower case
OBSOLETE: dict[tuple[str, str], str] = {
    ("player", "pbwrotationvalue"): "VPX 10.9 no longer reads it (its source says it used to be a Player setting).",
    ("player", "bamheadtracking"): "VPX 10.9 no longer reads it: BAM head tracking is now a plugin with its own settings.",
}

_SECTION = re.compile(r"^\s*\[(?P<name>[^\]]*)\]\s*$")
_KEY = re.compile(r"^\s*(?P<key>[^;#=\s][^=]*?)\s*=(?P<val>.*)$")


def _split(text: str) -> tuple[list[str], str]:
    nl = "\r\n" if "\r\n" in text else "\n"
    return text.split(nl), nl


def scan(text: str) -> list[dict[str, Any]]:
    """Each finding: ``id``, ``kind`` (duplicate / section / obsolete), ``section``, ``key``,
    ``lines`` (``[line number, text]`` shown to the user), ``drop`` (line numbers removed),
    ``keep`` (the line kept, or ``""``) and ``why``."""

    lines, _nl = _split(text)
    headers: list[tuple[int, str]] = []  # (line, name)
    keys: list[tuple[int, str, str, str, int]] = []  # (line, text, section cf, key, header index)
    for i, line in enumerate(lines, start=1):
        m = _SECTION.match(line)
        if m:
            headers.append((i, m.group("name").strip()))
            continue
        m = _KEY.match(line)
        if m and headers:
            keys.append((i, line, headers[-1][1].casefold(), m.group("key").strip(), len(headers) - 1))
    by_sec: dict[str, list[int]] = {}
    for idx, (_ln, name) in enumerate(headers):
        by_sec.setdefault(name.casefold(), []).append(idx)
    groups: dict[tuple[str, str], list[tuple[int, str, str, str, int]]] = {}
    for k in keys:
        groups.setdefault((k[2], k[3].casefold()), []).append(k)

    def fid(*parts: str) -> str:
        return hashlib.sha1("/".join(parts).encode()).hexdigest()[:10]

    out: list[dict[str, Any]] = []
    sec_drops: dict[str, list[int]] = {}
    sec_keys: dict[str, list[str]] = {}
    for (s_cf, k_cf), hits in groups.items():
        last = hits[-1]
        sec_name = headers[last[4]][1]
        if (s_cf, k_cf) in OBSOLETE:
            out.append({"id": fid(s_cf, k_cf), "kind": "obsolete", "section": sec_name, "key": last[3],
                        "lines": [[n, t] for n, t, *_r in hits], "drop": [n for n, *_r in hits], "keep": "",
                        "why": OBSOLETE[(s_cf, k_cf)]})
        elif len(hits) > 1 and len(by_sec.get(s_cf, [])) > 1 and len({h[4] for h in hits}) > 1:
            sec_drops.setdefault(s_cf, []).extend(n for n, *_r in hits[:-1])  # the section is written twice
            sec_keys.setdefault(s_cf, []).append(last[3])
        elif len(hits) > 1:
            values = {_KEY.match(t).group("val").strip() for _n, t, *_r in hits}  # type: ignore[union-attr]
            why = f"The same setting is written {len(hits)} times. VPX uses the last one, so the others do nothing."
            if len(values) > 1:
                why += " The values differ: the one kept is the one VPX uses today."
            out.append({"id": fid(s_cf, k_cf), "kind": "duplicate", "section": sec_name, "key": last[3],
                        "lines": [[n, t] for n, t, *_r in hits], "drop": [n for n, *_r in hits[:-1]],
                        "keep": last[1].strip(), "why": why})
    for s_cf, drop in sec_drops.items():
        idxs = by_sec[s_cf]
        drop_set = set(drop)
        # a repeated section header goes too once nothing but blank lines and comments is left under it
        for idx in idxs[:-1]:
            start = headers[idx][0]
            end = headers[idx + 1][0] if idx + 1 < len(headers) else len(lines) + 1
            body = [k for k in keys if start < k[0] < end]
            if all(k[0] in drop_set for k in body):
                drop_set.add(start)
        names = [headers[i][1] for i in idxs]
        out.append({
            "id": fid("section", s_cf), "kind": "section", "section": headers[idxs[-1]][1], "key": f"[{headers[idxs[-1]][1]}] section",
            "lines": [[headers[i][0], f"[{headers[i][1]}]"] for i in idxs],
            "drop": sorted(drop_set), "keep": f"[{headers[idxs[-1]][1]}] with its {len(sec_keys[s_cf])} settings",
            "why": (f"The section is written {len(idxs)} times ({', '.join('[' + n + ']' for n in names)}). VPX reads section names without "
                    f"regard to capitals, so they are one section and the later lines win: {len(sec_keys[s_cf])} settings in the earlier copy "
                    f"({', '.join(sec_keys[s_cf][:6])}{', ...' if len(sec_keys[s_cf]) > 6 else ''}) do nothing."),
        })
    out.sort(key=lambda f: f["lines"][0][0])
    return out


def apply(text: str, ids: list[str] | None = None) -> tuple[str, int]:
    """The cleaned text and the number of lines removed.  ``ids`` limits it to those findings."""

    lines, nl = _split(text)
    drop: set[int] = set()
    for f in scan(text):
        if ids is None or f["id"] in ids:
            drop.update(f["drop"])
    kept = [line for i, line in enumerate(lines, start=1) if i not in drop]
    return nl.join(kept), len(drop)


def clean_file(core: Any, ini: Path, ids: list[str] | None = None) -> dict[str, Any]:
    """Back up ``ini`` as ``VPinballX.ini.bak-<stamp>`` and write the cleaned file."""

    raw = ini.read_bytes()
    text = raw.decode("utf-8", errors="surrogateescape")
    new, removed = apply(text, ids)
    if not removed:
        return {"removed": 0, "backup": "", "message": "Nothing to clean."}
    bak = ini.with_name(f"{ini.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(ini, bak)
    core._atomic_write_bytes(ini, new.encode("utf-8", errors="surrogateescape"))
    return {"removed": removed, "backup": str(bak), "message": f"Removed {removed} line(s). Backup: {bak.name}"}


# --------------------------------------------------------------------------- self test


def self_test(core: Any) -> None:
    import tempfile

    text = "\r\n".join([
        "; comment = not a setting",
        "[Player]",
        "PBWRotationvalue = 0",
        "Sound = 1",
        "BAMHeadTracking = 0",
        "BAMheadTracking = 0",
        "PBWRotationValue = 0",
        "[Controller]",
        "DOFDroptargets = 2",
        "DOFDropTargets = 2",
        "[Editor]",
        "BackgroundColor = 9276813",
        "BackGroundColor =",
        "[CVEdit]",
        "BackGroundColor = 1",  # same name in another section is not a duplicate
        "",
    ])
    f = scan(text)
    kinds = {(x["section"], x["key"].casefold()): x for x in f}
    assert kinds[("Player", "pbwrotationvalue")]["kind"] == "obsolete" and len(kinds[("Player", "pbwrotationvalue")]["lines"]) == 2
    assert kinds[("Controller", "dofdroptargets")]["keep"] == "DOFDropTargets = 2"
    ed = kinds[("Editor", "backgroundcolor")]
    assert ed["keep"] == "BackGroundColor =" and "differ" in ed["why"]
    assert ("CVEdit", "backgroundcolor") not in kinds and len(f) == 4
    new, removed = apply(text)
    assert removed == 6 and "\r\n" in new and "PBWRotation" not in new and "BAM" not in new
    assert new.count("DOFDropTargets = 2") == 1 and "DOFDroptargets" not in new and "BackgroundColor = 9276813" not in new
    assert "Sound = 1" in new and "; comment = not a setting" in new and new.endswith("\r\n")
    assert scan(new) == []
    only, n1 = apply(text, [kinds[("Controller", "dofdroptargets")]["id"]])
    assert n1 == 1 and "PBWRotationvalue" in only
    # a section written twice with different capitals: one finding, the empty earlier header goes too
    two = "\n".join(["[DefaultProps\\TextBox]", "Width =", "Height =", "", "[Other]", "A = 1", "[DefaultProps\\Textbox]", "Height = 5", "Width =", "Font = x", ""])
    sf = scan(two)
    assert len(sf) == 1 and sf[0]["kind"] == "section" and sf[0]["drop"] == [1, 2, 3], sf
    cleaned, n2 = apply(two)
    assert n2 == 3 and cleaned.startswith("\n[Other]") and "[DefaultProps\\Textbox]\nHeight = 5\nWidth =" in cleaned and scan(cleaned) == []
    keep_hdr = two.replace("Height =\n", "Height =\nOnlyHere = 1\n", 1)
    assert 1 not in scan(keep_hdr)[0]["drop"], "a header that still has its own settings stays"

    with tempfile.TemporaryDirectory() as td:
        ini = Path(td) / "VPinballX.ini"
        ini.write_bytes(text.encode("ascii"))
        r = clean_file(core, ini)
        assert r["removed"] == 6 and Path(r["backup"]).read_bytes() == text.encode("ascii") and scan(ini.read_text()) == []
        assert clean_file(core, ini)["removed"] == 0
    print("vpx109_iniclean self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
