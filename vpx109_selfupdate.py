#!/usr/bin/env python3
"""VPX Migration Wizard: is there a newer wizard on GitHub, and download it.

Looks at the releases of ``Ltek/vpx-migration-wizard``, and at the ZIPs posted on its
``release-files`` branch.  A release is newer when its version
(``v1.0.7-ltek.11`` -> ``(1, 0, 7, 11)``) is higher than the running one.  The portable build
(the folder has an embedded ``python``) downloads the ``-win64-portable.zip`` asset, otherwise the
scripts ZIP.  The download goes to the Downloads folder and is checked against GitHub's SHA-256;
the running wizard is never replaced: you unzip the new one yourself (your settings, progress and
tables are not in the wizard's folder).  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Callable

REPO = "Ltek/vpx-migration-wizard"
API = f"https://api.github.com/repos/{REPO}"
PAGE = f"https://github.com/{REPO}/releases"
DOWNLOAD_PREFIX = f"https://github.com/{REPO}/releases/download/"
FILES_BRANCH = "release-files"  # where new ZIPs are posted before (or instead of) a GitHub release
FILES_PREFIX = f"https://raw.githubusercontent.com/{REPO}/{FILES_BRANCH}/"
ALLOWED_PREFIXES = (DOWNLOAD_PREFIX, FILES_PREFIX)


def version_key(v: str) -> tuple[int, ...]:
    """``1.0.7-ltek.11`` / ``v1.0.7-ltek.11`` -> ``(1, 0, 7, 11)``; upstream's number first, then ours."""

    nums = re.findall(r"\d+", str(v or ""))
    return tuple(int(n) for n in nums) or (0,)


def _http_json(url: str, timeout: int = 15) -> Any:
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "vpx-migration-wizard", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https GitHub URLs
        return json.loads(resp.read().decode("utf-8"))


def is_portable(app_dir: Path) -> bool:
    """The portable build carries the Python.org embeddable runtime in ``python\\``."""

    return (app_dir / "python").is_dir()


def _pick_asset(assets: list[dict[str, Any]], portable: bool) -> dict[str, Any] | None:
    zips = [a for a in assets if str(a.get("name", "")).casefold().endswith(".zip")
            and str(a.get("browser_download_url", "")).startswith(DOWNLOAD_PREFIX)]
    def kind(a: dict[str, Any]) -> str:
        n = str(a.get("name", "")).casefold()
        return "ffmpeg" if "ffmpeg" in n else "portable" if "portable" in n else "scripts"
    want = "portable" if portable else "scripts"
    for a in zips:
        if kind(a) == want:
            return a
    return zips[0] if zips else None


def check(current: str, portable: bool, http: Callable[[str], Any] | None = None) -> dict[str, Any]:
    """``{status, current, latest, ...}``; status is ``newer``, ``current``, ``no_download`` or ``error``."""

    get = http or _http_json
    out: dict[str, Any] = {"current": current, "page": PAGE, "portable": portable}
    try:
        rels = [r for r in get(f"{API}/releases?per_page=30") if not r.get("draft")]
    except Exception as exc:  # noqa: BLE001 - offline, rate limit: only "could not check"
        out.update(status="error", text=f"Could not reach GitHub ({exc}). See {PAGE}.")
        return out
    best = max(rels, key=lambda r: version_key(r.get("tag_name", "")), default=None)
    newest_tag = ""
    try:
        tags = get(f"{API}/tags?per_page=30")
        newest_tag = max((t.get("name", "") for t in tags), key=version_key, default="")
    except Exception:  # noqa: BLE001 - tags are only a hint
        newest_tag = ""
    cur = version_key(current)
    if best is not None and version_key(best.get("tag_name", "")) > cur:
        asset = _pick_asset(best.get("assets") or [], portable)
        digest = str((asset or {}).get("digest") or "")
        out.update(
            status="newer" if asset else "no_download",
            latest=str(best.get("tag_name", "")).lstrip("v"),
            name=str(best.get("name") or best.get("tag_name") or ""),
            published=str(best.get("published_at") or "")[:10],
            release_page=str(best.get("html_url") or PAGE),
            asset=str((asset or {}).get("name") or ""),
            size=int((asset or {}).get("size") or 0),
            url=str((asset or {}).get("browser_download_url") or ""),
            sha256=digest.split(":", 1)[1].lower() if digest.lower().startswith("sha256:") else "",
            text=(f"Version {str(best.get('tag_name', '')).lstrip('v')} is available." if asset
                  else f"Version {str(best.get('tag_name', '')).lstrip('v')} is out, but it has no ZIP to download yet."),
        )
        return out
    branch = _branch_zip(get, portable)
    if branch is not None and version_key(branch["version"]) > cur:
        out.update(status="newer", latest=branch["version"], name=f"VPX Migration Wizard {branch['version']}", published="",
                   release_page=f"https://github.com/{REPO}/tree/{FILES_BRANCH}", asset=branch["name"], size=branch["size"],
                   url=branch["url"], sha256="", text=f"Version {branch['version']} is available.")
        return out
    if newest_tag and version_key(newest_tag) > cur:
        out.update(status="no_download", latest=newest_tag.lstrip("v"),
                   text=f"Version {newest_tag.lstrip('v')} exists on GitHub, but has no release with a ZIP yet. You have {current}.")
        return out
    out.update(status="current", latest=str((best or {}).get("tag_name", "")).lstrip("v") or current,
               text=f"You have the newest version ({current}).")
    return out


def _branch_zip(get: Callable[[str], Any], portable: bool) -> dict[str, Any] | None:
    """The newest wizard ZIP on the release-files branch (``vpx-migration-wizard-v<version>-...zip``)."""

    try:
        files = get(f"{API}/contents/?ref={FILES_BRANCH}")
    except Exception:  # noqa: BLE001 - the branch may not exist
        return None
    best: dict[str, Any] | None = None
    for f in files if isinstance(files, list) else []:
        name = str(f.get("name") or "")
        m = re.match(r"^vpx-migration-wizard-v(?P<v>[0-9][0-9A-Za-z.\-]*?)(?P<kind>-win64-portable-ffmpeg|-win64-portable)?\.zip$", name)
        url = str(f.get("download_url") or "")
        if not m or not url.startswith(FILES_PREFIX):
            continue
        kind = (m.group("kind") or "").strip("-")
        if kind == "win64-portable-ffmpeg" or (kind == "win64-portable") != portable:
            continue
        cand = {"name": name, "version": m.group("v"), "size": int(f.get("size") or 0), "url": url}
        if best is None or version_key(cand["version"]) > version_key(best["version"]):
            best = cand
    return best


def download(info: dict[str, Any], dest_dir: Path,
             progress: Callable[[int, int, str], None] | None = None,
             cancelled: Callable[[], bool] | None = None,
             opener: Callable[[str], Any] | None = None) -> Path:
    """Download the ZIP in ``info`` (from ``check``) and check its SHA-256; returns the file."""

    import urllib.request

    url, name = str(info.get("url") or ""), str(info.get("asset") or "")
    if not url.startswith(ALLOWED_PREFIXES) or not name.casefold().endswith(".zip") or "/" in name or "\\" in name:
        raise OSError("Not a VPX Migration Wizard release download.")
    dest_dir.mkdir(parents=True, exist_ok=True)
    final, part = dest_dir / name, dest_dir / (name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "vpx-migration-wizard"})
    h = hashlib.sha256()
    try:
        with (opener or (lambda u: urllib.request.urlopen(req, timeout=60)))(url) as resp, open(part, "wb") as fh:  # noqa: S310
            total = int(resp.headers.get("Content-Length") or info.get("size") or 0)
            done = 0
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                if cancelled is not None and cancelled():
                    raise OSError("Download cancelled.")
                fh.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if progress is not None:
                    progress(done, total, f"Downloading {name}: {done // (1024 * 1024)} of {max(total // (1024 * 1024), 1)} MB")
        want = str(info.get("sha256") or "")
        if want and h.hexdigest() != want:
            raise OSError("The download does not match the SHA-256 GitHub lists; it was deleted. Try again.")
        if not want and info.get("size") and done != int(info["size"]):
            raise OSError("The download is incomplete; it was deleted. Try again.")
        os.replace(part, final)
    except Exception:
        try:
            part.unlink()
        except OSError:
            pass
        raise
    return final


# --------------------------------------------------------------------------- self test


def self_test(core: Any) -> None:
    import tempfile

    assert version_key("v1.0.7-ltek.11") == (1, 0, 7, 11) > version_key("1.0.7-ltek.9") and version_key("1.0.8-ltek.1") > version_key("1.0.7-ltek.20")
    data = b"PK-new-wizard"
    sha = hashlib.sha256(data).hexdigest()

    def rel(tag: str, assets: list[str], draft: bool = False) -> dict[str, Any]:
        return {"tag_name": tag, "name": tag, "draft": draft, "published_at": "2026-12-20T00:00:00Z", "html_url": PAGE + "/tag/" + tag,
                "assets": [{"name": n, "size": len(data), "digest": "sha256:" + sha.upper(), "browser_download_url": DOWNLOAD_PREFIX + tag + "/" + n} for n in assets]}

    names = ["vpx-migration-wizard-v1.0.7-ltek.12.zip", "vpx-migration-wizard-v1.0.7-ltek.12-win64-portable.zip", "vpx-migration-wizard-v1.0.7-ltek.12-win64-portable-ffmpeg.zip"]
    feeds = {"releases": [rel("v1.0.7-ltek.13", names, draft=True), rel("v1.0.7-ltek.12", names), rel("v1.0.7-ltek.5", [])], "tags": [{"name": "v1.0.7-ltek.12"}]}

    def fake(url: str) -> Any:
        return feeds["releases"] if "/releases" in url else feeds["tags"]

    r = check("1.0.7-ltek.11", True, http=fake)
    assert r["status"] == "newer" and r["latest"] == "1.0.7-ltek.12" and r["asset"].endswith("-win64-portable.zip") and r["sha256"] == sha, r
    assert check("1.0.7-ltek.11", False, http=fake)["asset"] == names[0]
    assert check("1.0.7-ltek.12", True, http=fake)["status"] == "current"
    feeds["tags"] = [{"name": "v1.0.7-ltek.14"}]
    assert check("1.0.7-ltek.12", True, http=fake)["status"] == "no_download"
    feeds["releases"] = [rel("v1.0.7-ltek.15", ["notes.txt"])]
    assert check("1.0.7-ltek.12", True, http=fake)["status"] == "no_download"

    def offline(url: str) -> Any:
        raise OSError("offline")

    assert check("1.0.7-ltek.12", True, http=offline)["status"] == "error"

    # no newer release: the release-files branch is used
    branch_files = [
        {"name": "vpx-migration-wizard-v1.0.7-ltek.20-win64-portable.zip", "size": len(data), "download_url": FILES_PREFIX + "vpx-migration-wizard-v1.0.7-ltek.20-win64-portable.zip"},
        {"name": "vpx-migration-wizard-v1.0.7-ltek.20-win64-portable-ffmpeg.zip", "size": 9, "download_url": FILES_PREFIX + "x.zip"},
        {"name": "vpx-migration-wizard-v1.0.7-ltek.19.zip", "size": len(data), "download_url": FILES_PREFIX + "vpx-migration-wizard-v1.0.7-ltek.19.zip"},
        {"name": "vpx-migration-wizard-v1.0.7-ltek.30-win64-portable.zip", "size": 1, "download_url": "https://evil.example/x.zip"},
    ]

    def fake2(url: str) -> Any:
        return [] if "/releases" in url else branch_files if "/contents/" in url else [{"name": "v1.0.7-ltek.20"}]

    b2 = check("1.0.7-ltek.11", True, http=fake2)
    assert b2["status"] == "newer" and b2["latest"] == "1.0.7-ltek.20" and b2["url"].startswith(FILES_PREFIX) and b2["asset"].endswith("-win64-portable.zip"), b2
    assert check("1.0.7-ltek.11", False, http=fake2)["asset"] == "vpx-migration-wizard-v1.0.7-ltek.19.zip"
    assert check("1.0.7-ltek.20", True, http=fake2)["status"] == "current"

    class _Resp:
        def __init__(self, d: bytes) -> None:
            self.d, self.i, self.headers = d, 0, {"Content-Length": str(len(d))}

        def __enter__(self) -> "_Resp":
            return self

        def __exit__(self, *a: Any) -> bool:
            return False

        def read(self, n: int) -> bytes:
            c = self.d[self.i:self.i + n]
            self.i += n
            return c

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        feeds["releases"] = [rel("v1.0.7-ltek.12", names)]
        info = check("1.0.7-ltek.11", True, http=fake)
        got = download(info, base / "dl", opener=lambda u: _Resp(data))
        assert got.read_bytes() == data and not list((base / "dl").glob("*.part"))
        got2 = download(b2, base / "dl3", opener=lambda u: _Resp(data))  # no SHA-256 on the branch: size is checked
        assert got2.read_bytes() == data
        try:
            download(dict(b2, size=len(data) + 5), base / "dl4", opener=lambda u: _Resp(data))
            raise AssertionError("short download accepted")
        except OSError as exc:
            assert "incomplete" in str(exc)
        for bad in (dict(info, sha256="0" * 64), dict(info, url="https://evil.example/x.zip"), dict(info, asset="../x.zip")):
            try:
                download(bad, base / "dl2", opener=lambda u: _Resp(data))
                raise AssertionError("bad download accepted")
            except OSError:
                pass
        assert not list((base / "dl2").glob("*")) if (base / "dl2").exists() else True
        (base / "app" / "python").mkdir(parents=True)
        assert is_portable(base / "app") and not is_portable(base)
    print("vpx109_selfupdate self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
