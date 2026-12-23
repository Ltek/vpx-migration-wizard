#!/usr/bin/env python3
"""VPX Migration Wizard: is there a newer wizard on GitHub, and download it.

Looks at the releases of ``Ltek/vpx-migration-wizard``, and at the ZIPs posted on its
``release-files`` branch.  A release is newer when its version
(``v1.0.7-ltek.11`` -> ``(1, 0, 7, 11)``) is higher than the running one.  The portable build
(the folder has an embedded ``python``) downloads the ``-win64-portable.zip`` asset, otherwise the
scripts ZIP.  The download goes to the Downloads folder and is checked against GitHub's SHA-256
(a release) or the file's git hash (the release-files branch).

Install & restart (Windows): the new ZIP is unpacked into ``_update`` in the wizard's folder, every file
it replaces is copied to ``_previous\\<old version>`` first, and a small helper (a ``.bat`` in TEMP) waits
for the wizard to close, copies the new files over the old ones (robocopy, with retries), puts the old
ones back if that fails, and starts the wizard again on the same port, without a new browser tab: the
open page reloads by itself.  Your settings, progress and tables are not in the wizard's folder, and
files the ZIP does not carry (``migrate_vpx109.ini``) are left alone.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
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
                   url=branch["url"], sha256="", git_sha=branch.get("git_sha", ""), text=f"Version {branch['version']} is available.")
        return out
    if newest_tag and version_key(newest_tag) > cur:
        out.update(status="no_download", latest=newest_tag.lstrip("v"),
                   text=f"Version {newest_tag.lstrip('v')} exists on GitHub, but has no release with a ZIP yet. Installed: {current}.")
        return out
    out.update(status="current", latest=str((best or {}).get("tag_name", "")).lstrip("v") or current,
               text=f"The newest version is installed ({current}).")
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
        cand = {"name": name, "version": m.group("v"), "size": int(f.get("size") or 0), "url": url, "git_sha": str(f.get("sha") or "")}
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
    want_git = str(info.get("git_sha") or "").lower()
    g = hashlib.sha1(f"blob {int(info.get('size') or 0)}\0".encode())  # noqa: S324 - git's own file hash, compared with GitHub's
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
                g.update(chunk)
                done += len(chunk)
                if progress is not None:
                    progress(done, total, f"Downloading {name}: {done // (1024 * 1024)} of {max(total // (1024 * 1024), 1)} MB")
        want = str(info.get("sha256") or "")
        if want and h.hexdigest() != want:
            raise OSError("The download does not match the SHA-256 GitHub lists; it was deleted. Try again.")
        if not want and info.get("size") and done != int(info["size"]):
            raise OSError("The download is incomplete; it was deleted. Try again.")
        if not want and want_git and g.hexdigest() != want_git:
            raise OSError("The download does not match the file on GitHub (its git hash); it was deleted. Try again.")
        os.replace(part, final)
    except Exception:
        try:
            part.unlink()
        except OSError:
            pass
        raise
    return final


# --------------------------------------------------------------------------- install & restart

UPDATE_DIR = "_update"
PREVIOUS_DIR = "_previous"
LOG_NAME = "vpxwiz-update.log"
_NEEDED = ("migrate_vpx109.py", "migrate_vpx109_ui.py", "vpx109_version.py", "run_migrator_ui.bat")


def install_blocker(app_dir: Path, windows: bool | None = None) -> str:
    """Why the wizard cannot install an update by itself here (then it only downloads), or ``""``."""

    if not (os.name == "nt" if windows is None else windows):
        return "Install & restart works on Windows only: unzip the download over this folder by hand."
    s = str(app_dir)
    if re.search(r"\.zip[\\/]", s, re.I) or re.search(r"[\\/]Temp\d*_[^\\/]*\.zip", s, re.I):
        return "The wizard is running from inside a ZIP file: unzip it to a folder first, then start it from there."
    if not (app_dir / "run_migrator_ui.bat").is_file():
        return "run_migrator_ui.bat is not in the wizard's folder, so it cannot start itself again: unzip the download over this folder by hand."
    try:
        (app_dir / UPDATE_DIR).mkdir(exist_ok=True)
        t = app_dir / UPDATE_DIR / "write-test"
        t.write_bytes(b"x")
        t.unlink()
    except OSError:
        return f"Windows does not let the wizard write to its own folder ({app_dir}): move it to another folder (for example C:\\vPinball\\vpxwiz)."
    return ""


def _members(zf: zipfile.ZipFile) -> list[tuple[zipfile.ZipInfo, str]]:
    """The ZIP's files with the one top folder (``vpxwiz-<version>-portable/``) taken off; refuses unsafe names."""

    names = [i for i in zf.infolist() if not i.is_dir()]
    tops = {i.filename.replace("\\", "/").split("/", 1)[0] for i in names}
    strip = len(tops) == 1 and all("/" in i.filename.replace("\\", "/") for i in names)
    out: list[tuple[zipfile.ZipInfo, str]] = []
    for i in names:
        rel = i.filename.replace("\\", "/")
        if strip:
            rel = rel.split("/", 1)[1]
        parts = rel.split("/")
        if not rel or rel.startswith("/") or ".." in parts or ":" in parts[0]:
            raise OSError(f"The ZIP has an unsafe file name ({i.filename}); nothing was installed.")
        out.append((i, rel))
    return out


def prepare(zip_path: Path, app_dir: Path, old_version: str, new_version: str) -> dict[str, Any]:
    """Unpack the update into ``_update\\new`` and back up the files it replaces into
    ``_previous\\<old version>``.  ``{new_dir, backup_dir, files, replaced}``."""

    base = app_dir / UPDATE_DIR
    new_dir = base / "new"
    if new_dir.exists():
        shutil.rmtree(new_dir)
    new_dir.mkdir(parents=True)
    try:
        with zipfile.ZipFile(zip_path) as zf:
            members = _members(zf)
            have = {rel for _i, rel in members}
            missing = [n for n in _NEEDED if n not in have]
            if missing:
                raise OSError("This ZIP is not a VPX Migration Wizard build (" + ", ".join(missing) + " missing); nothing was installed.")
            if is_portable(app_dir) and not any(r.startswith("python/") for r in have):
                raise OSError("This wizard is the portable build, but the ZIP has no python folder; nothing was installed.")
            for info, rel in members:
                dst = new_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, open(dst, "wb") as fh:
                    shutil.copyfileobj(src, fh)
        bak = app_dir / PREVIOUS_DIR / re.sub(r"[^0-9A-Za-z.\-]", "_", old_version or "old")
        if bak.exists():
            shutil.rmtree(bak)
        replaced = 0
        for _info, rel in members:
            cur = app_dir / rel
            if cur.is_file():
                (bak / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(cur, bak / rel)
                replaced += 1
    except Exception:
        shutil.rmtree(base, ignore_errors=True)
        raise
    return {"new_dir": str(new_dir), "backup_dir": str(bak), "files": len(members), "replaced": replaced, "version": new_version}


def restart_args(argv: list[str], port: int) -> list[str]:
    """The running wizard's arguments for the restart: same options, the same port, no new browser tab
    (``run_migrator_ui.bat`` adds ``--web`` itself)."""

    out: list[str] = []
    skip = False
    for a in argv:
        if skip:
            skip = False
            continue
        if a in ("--port",):
            skip = True
            continue
        if a.startswith("--port=") or a in ("--no-browser", "--web"):
            continue
        out.append(a)
    return out + ["--port", str(int(port)), "--no-browser"]


def _bat_arg(a: str) -> str:
    a = a.replace("%", "%%").replace('"', "")
    return f'"{a}"' if (not a or re.search(r"[\s&|<>^()]", a)) else a


def helper_script(app_dir: Path, prep: dict[str, Any], pid: int, args: list[str], console_pid: int = 0) -> str:
    """The ``.bat`` that waits for this wizard to close, swaps the files and starts it again.

    ``console_pid``: the ``cmd.exe`` running ``run_migrator_ui.bat`` for this wizard (Python's parent).  The helper
    waits for that window to close too (and closes it after 15 s if it is still there), so the ``.bat`` is never
    replaced while ``cmd`` is still reading it.  The new wizard starts with ``cmd /c`` in a minimised window
    (``start`` on a ``.bat`` itself would leave a ``cmd /k`` window with an empty prompt).
    """

    app, new, bak = str(app_dir), prep["new_dir"], prep["backup_dir"]
    pid = int(pid)
    cpid = int(console_pid or 0)
    ver = re.sub(r"[^0-9A-Za-z.\-]", "", str(prep.get("version") or ""))
    lines = [
        "@echo off",
        "setlocal",
        "title VPX Migration Wizard update",
        f'set "APP={app}"',
        f'set "NEW={new}"',
        f'set "BAK={bak}"',
        'set "LOG=%APP%\\' + LOG_NAME + '"',
        f'echo [%date% %time%] Installing VPX Migration Wizard {ver}. Waiting for the wizard to close... >> "%LOG%"',
        "echo Installing VPX Migration Wizard " + ver + ". Please wait...",
        "set /a WAITED=0",
        ":wait",
        f'tasklist /FI "PID eq {pid}" 2>nul | find " {pid} " >nul',
        "if errorlevel 1 goto closed",
        "set /a WAITED+=1",
        "if %WAITED% GEQ 120 goto timeout",
        "ping -n 2 127.0.0.1 >nul",
        "goto wait",
        ":timeout",
        'echo [%date% %time%] The wizard did not close within 2 minutes: nothing was installed. >> "%LOG%"',
        "goto start",
        ":closed",
    ] + ([
        "set /a WAITED=0",
        ":waitcon",
        f'tasklist /FI "PID eq {cpid}" /FI "IMAGENAME eq cmd.exe" 2>nul | find " {cpid} " >nul',
        "if errorlevel 1 goto concl",
        "set /a WAITED+=1",
        f"if %WAITED% GEQ 15 taskkill /PID {cpid} >nul 2>&1",
        "if %WAITED% GEQ 20 goto concl",
        "ping -n 2 127.0.0.1 >nul",
        "goto waitcon",
        ":concl",
    ] if cpid else []) + [
        "ping -n 3 127.0.0.1 >nul",
        'robocopy "%NEW%" "%APP%" /E /R:10 /W:3 /NFL /NDL /NJH /NJS /NP >> "%LOG%" 2>&1',
        "if errorlevel 8 goto failed",
        f'echo [%date% %time%] Installed {ver}. >> "%LOG%"',
        'rmdir /s /q "%APP%\\' + UPDATE_DIR + '" >nul 2>&1',
        "goto start",
        ":failed",
        'echo [%date% %time%] Copying the new files failed (a file may be in use, or blocked by antivirus). Putting the old version back. >> "%LOG%"',
        'robocopy "%BAK%" "%APP%" /E /R:10 /W:3 /NFL /NDL /NJH /NJS /NP >> "%LOG%" 2>&1',
        ":start",
        'set "VPXWIZ_MIN=1"',
        'start "VPX Migration Wizard" /min /D "%APP%" cmd /c ""%APP%\\run_migrator_ui.bat" ' + " ".join(_bat_arg(a) for a in args) + '"',
        "endlocal",
        'del "%~f0" >nul 2>&1 & exit',  # one line: cmd has read it before the file goes
    ]
    return "\r\n".join(lines) + "\r\n"


def launch_helper(script: str, temp_dir: Path | None = None, popen: Callable[..., Any] | None = None) -> Path:
    """Write the helper into TEMP and start it in its own (minimised) window, detached from this one."""

    import tempfile

    d = temp_dir or Path(tempfile.gettempdir())
    f = d / f"vpxwiz-update-{os.getpid()}.bat"
    f.write_bytes(script.encode("mbcs" if os.name == "nt" else "utf-8", errors="replace"))
    flags = 0x00000008 | 0x00000200 if os.name == "nt" else 0  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    (popen or subprocess.Popen)(["cmd", "/c", "start", "VPX Migration Wizard update", "/min", "cmd", "/c", str(f)],
                                creationflags=flags, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return f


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
        # git hash check for release-files downloads
        gsha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()  # noqa: S324
        assert download(dict(b2, git_sha=gsha), base / "dl5", opener=lambda u: _Resp(data)).read_bytes() == data
        try:
            download(dict(b2, git_sha="0" * 40), base / "dl6", opener=lambda u: _Resp(data))
            raise AssertionError("wrong git hash accepted")
        except OSError as exc:
            assert "git hash" in str(exc)
        # install & restart
        app = base / "app"
        for n in _NEEDED:
            (app / n).write_text("old " + n, encoding="utf-8")
        (app / "migrate_vpx109.ini").write_text("mine", encoding="utf-8")
        (app / "python" / "python.exe").write_bytes(b"old-py")
        assert install_blocker(app, windows=False).startswith("Install & restart works on Windows only")
        assert install_blocker(app, windows=True) == ""
        assert "inside a ZIP" in install_blocker(Path("C:/Users/x/AppData/Local/Temp/Temp1_vpxwiz.zip/vpxwiz"), windows=True)
        zp = base / "new.zip"
        with zipfile.ZipFile(zp, "w") as zf:
            for n in _NEEDED:
                zf.writestr(f"vpxwiz-9.9-portable/{n}", "new " + n)
            zf.writestr("vpxwiz-9.9-portable/python/python.exe", b"new-py")
            zf.writestr("vpxwiz-9.9-portable/vpx109_extra.py", "added")
        pr = prepare(zp, app, "2026.12.23.75", "9.9")
        nd, bk = Path(pr["new_dir"]), Path(pr["backup_dir"])
        assert (nd / "migrate_vpx109.py").read_text() == "new migrate_vpx109.py" and (nd / "python" / "python.exe").read_bytes() == b"new-py"
        assert (bk / "migrate_vpx109.py").read_text() == "old migrate_vpx109.py" and (bk / "python" / "python.exe").read_bytes() == b"old-py"
        assert pr["files"] == 6 and pr["replaced"] == 5 and not (bk / "migrate_vpx109.ini").exists() and bk.name == "2026.12.23.75", pr
        assert (app / "migrate_vpx109.py").read_text() == "old migrate_vpx109.py"  # nothing replaced until the wizard has closed
        bad = base / "bad.zip"
        with zipfile.ZipFile(bad, "w") as zf:
            zf.writestr("x/../../evil.py", "x")
        for z in (bad,):
            try:
                prepare(z, app, "a", "b")
                raise AssertionError("bad ZIP accepted")
            except OSError:
                assert not (app / UPDATE_DIR).exists()
        notwiz = base / "notwiz.zip"
        with zipfile.ZipFile(notwiz, "w") as zf:
            zf.writestr("top/readme.txt", "x")
        try:
            prepare(notwiz, app, "a", "b")
            raise AssertionError("a ZIP that is not the wizard was accepted")
        except OSError as exc:
            assert "not a VPX Migration Wizard build" in str(exc)
        ra = restart_args(["--web", "--port", "51234", "--config", "C:/my dir/x.ini", "--no-browser"], 8123)
        assert ra == ["--config", "C:/my dir/x.ini", "--port", "8123", "--no-browser"], ra
        pr = prepare(zp, app, "2026.12.23.75", "9.9")
        bat = helper_script(app, pr, 4321, ra)
        assert 'find " 4321 "' in bat and 'robocopy "%NEW%" "%APP%"' in bat and "if errorlevel 8 goto failed" in bat and bat.count("\r\n") > 20
        assert '"C:/my dir/x.ini" --port 8123 --no-browser"' in bat and 'start "VPX Migration Wizard" /min /D "%APP%" cmd /c ""%APP%' in bat, bat
        assert ":waitcon" not in bat and bat.rstrip().endswith("& exit")
        bat2 = helper_script(app, pr, 4321, ra, console_pid=999)
        assert 'find " 999 "' in bat2 and "taskkill /PID 999" in bat2 and "IMAGENAME eq cmd.exe" in bat2, bat2
        calls: list[Any] = []
        hf = launch_helper(bat, temp_dir=base, popen=lambda *a, **k: calls.append((a, k)))
        assert hf.is_file() and calls and calls[0][0][0][:3] == ["cmd", "/c", "start"] and str(hf) in calls[0][0][0], calls
    print("vpx109_selfupdate self-test passed")


if __name__ == "__main__":
    print("run: python migrate_vpx109.py --self-test")
