"""The fields VPX 10.9's FileLayout.md documents for a table's ``.info`` that come from PinUP Popper.

``Info.Description`` (Popper's notes), ``Info.VPSId``, ``User.Favorite``, ``User.Rating`` (Popper's
1-5 doubled to 0-10) and ``User.Tags`` (Popper's tags plus the hand-made playlists).  An ``.info`` that
is already there is only completed, never overwritten.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Callable

MANUAL_PLAYLIST = 0  # PlayLists.PlayListType; other types are database queries ("Just Added", ...)


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _unique(values: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for value in values:
        if value:
            seen.setdefault(value.casefold(), value)
    return list(seen.values())


def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {str(r[1]).casefold() for r in connection.execute(f"PRAGMA table_info({table})")}


def add_extras(connection: sqlite3.Connection, found: dict[str, Any], record: Callable[..., Any]) -> None:
    """Set ``.extras`` on the records of ``found`` (keyed by case-folded table file name).

    Every Visual Pinball emulator is read, so a table already moved to a 10.9 emulator keeps its
    favorite, rating and playlists; such a table gets a new ``record(display=...)``.
    """

    games_cols = _columns(connection, "Games")
    if not games_cols:
        return
    col = lambda name: f"g.{name}" if name.casefold() in games_cols else "''"
    emulators = "SELECT EMUID FROM Emulators WHERE EmuName LIKE '%Visual Pinball%'"
    favorites: set[int] = set()
    playlists: dict[int, list[str]] = {}
    details = _columns(connection, "PlayListDetails")
    if details and "isfav" in details:
        favorites = {r[0] for r in connection.execute("SELECT GameID FROM PlayListDetails WHERE isFav = 1")}
    if details and {"playlisttype", "playname"} <= _columns(connection, "PlayLists"):
        for game, name in connection.execute(
            "SELECT d.GameID, p.PlayName FROM PlayListDetails d JOIN PlayLists p ON p.PlayListID = d.PlayListID "
            "WHERE p.PlayListType = ? ORDER BY p.PlayName", (MANUAL_PLAYLIST,),
        ):
            playlists.setdefault(game, []).append(_text(name))

    merged: dict[str, dict[str, Any]] = {}
    for game, filename, display, rating, vps, notes, tags in connection.execute(
        f"SELECT g.GameID, g.GameFileName, {col('GameDisplay')}, {col('GameRating')}, {col('WEBGameID')}, "
        f"{col('Notes')}, {col('TAGS')} FROM Games g WHERE g.EMUID IN ({emulators}) ORDER BY g.GameID"
    ):
        filename = _text(filename)
        if not filename:
            continue
        key = filename.casefold()
        entry = merged.setdefault(key, {"display": _text(display), "favorite": False, "rating": 0,
                                        "vps_id": "", "description": "", "tags": [], "playlists": []})
        entry["favorite"] = entry["favorite"] or game in favorites
        try:
            entry["rating"] = max(entry["rating"], min(10, max(0, int(rating or 0)) * 2))
        except (TypeError, ValueError):
            pass
        entry["vps_id"] = entry["vps_id"] or _text(vps)
        entry["description"] = entry["description"] or _text(notes)
        entry["tags"] = _unique(entry["tags"] + [t.strip() for t in _text(tags).split(",")])
        entry["playlists"] = _unique(entry["playlists"] + playlists.get(game, []))

    for key, entry in merged.items():
        base = Path(key.replace("\\", "/")).name
        existing = found.get(key)
        if existing is None:
            existing = found[key] = record(display=entry["display"])
        existing.extras = entry
        other = found.setdefault(base, existing)
        if not other.extras:
            other.extras = entry


def enrich(document: str, extras: dict[str, Any] | None) -> str:
    """The generated ``.info`` with the Popper extras added."""

    data = json.loads(document)
    if extras:
        info = data.setdefault("Info", {})
        if extras.get("description"):
            info["Description"] = extras["description"]
        if extras.get("vps_id"):
            info["VPSId"] = extras["vps_id"]
        user = data.get("User", {})
        if extras.get("rating"):
            user["Rating"] = extras["rating"]
        if extras.get("favorite"):
            user["Favorite"] = 1
        tags = _unique(list(user.get("Tags", [])) + extras.get("tags", []) + extras.get("playlists", []))
        if tags:
            user["Tags"] = tags
        if user:
            data["User"] = user
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def fill(existing: str, generated: str) -> str | None:
    """``existing`` completed from ``generated``; None when there is nothing to add or it isn't readable.

    ``Info`` fields are filled when missing or empty.  ``User`` fields are only added when the key is
    missing: VPX writes Rating, Favorite and Tags together when the user edits a table, and what is
    there then stays, including an empty value.  Until then, missing tags are merged in.  ``VPX`` is
    never touched.
    """

    try:
        data = json.loads(existing.lstrip("\ufeff"))
        new = json.loads(generated)
        info, user = data.get("Info", {}), data.get("User", {})
        if not isinstance(info, dict) or not isinstance(user, dict):
            return None
    except (ValueError, AttributeError):
        return None
    changed = False
    for key, value in new.get("Info", {}).items():
        if info.get(key) in (None, "", 0, []):
            info[key] = value
            changed = True
    edited_in_vpx = "Rating" in user or "Favorite" in user
    for key, value in new.get("User", {}).items():
        if key not in user:
            user[key] = value
            changed = True
        elif key == "Tags" and not edited_in_vpx and isinstance(user[key], list):
            tags = _unique([str(t) for t in user[key]] + value)
            if len(tags) > len(_unique([str(t) for t in user[key]])):
                user[key] = tags
                changed = True
    if not changed:
        return None
    if info:
        data["Info"] = info
    if user:
        data["User"] = user
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def self_test(core: Any) -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "PUPDatabase.db"
        con = sqlite3.connect(db)
        con.executescript(
            "CREATE TABLE Emulators(EMUID, EmuName);"
            "CREATE TABLE Games(GameID, EMUID, GameName, GameFileName, GameDisplay, ROM, GameYear, Manufact, Author,"
            " IPDBNum, TAGS, DesignedBy, CUSTOM2, NumPlayers, GameType, GameTheme, GAMEVER, GameRating, WEBGameID, Notes);"
            "CREATE TABLE GamesStats(GameID, LastPlayed, NumberPlays, TimePlayedSecs);"
            "CREATE TABLE PlayLists(PlayListID, PlayName, PlayListType);"
            "CREATE TABLE PlayListDetails(PlayListID, GameID, isFav);"
            "INSERT INTO Emulators VALUES (1,'Visual Pinball X'),(2,'Visual Pinball X 10.9');"
            "INSERT INTO Games(GameID,EMUID,GameFileName,GameDisplay,TAGS,GameRating,WEBGameID,Notes) VALUES"
            " (1,1,'A.vpx','A',', VR, VR',4,'abc','Note'), (2,2,'Moved.vpx','Moved',NULL,0,NULL,NULL);"
            "INSERT INTO PlayLists VALUES (1,'Kids',0),(2,'Just Added',1);"
            "INSERT INTO PlayListDetails VALUES (1,1,NULL),(2,1,1),(1,2,NULL);"
        )
        con.commit()
        con.close()
        games = core.load_popper_games(db)
        record = games["a.vpx"]
        document = enrich(core.build_table_info(record, "A", None), record.extras)
        data = json.loads(document)
        assert data["Info"]["VPSId"] == "abc" and data["Info"]["Description"] == "Note", data
        assert data["User"] == {"Tags": ["VR", "Kids"], "Rating": 8, "Favorite": 1}, data
        assert games["moved.vpx"].extras["playlists"] == ["Kids"]

        old = '{"Info": {"Title": "Mine"}, "User": {"Tags": ["VR"]}, "VPX": {"RunCount": 3}}'
        filled = json.loads(fill(old, document) or "{}")
        assert filled["Info"]["Title"] == "Mine" and filled["VPX"] == {"RunCount": 3}
        assert filled["User"] == {"Tags": ["VR", "Kids"], "Rating": 8, "Favorite": 1}, filled
        edited = '{"Info": {"VPSId": ""}, "User": {"Rating": 0, "Favorite": false, "Tags": []}}'
        kept = json.loads(fill(edited, document) or "{}")
        assert kept["User"] == {"Rating": 0, "Favorite": False, "Tags": []} and kept["Info"]["VPSId"] == "abc"
        assert fill(document, document) is None and fill("not json", document) is None

        # planning: a new file, completing one already in 10.9, completing a shipped one, nothing to do
        root = Path(tmp) / "T"
        root.mkdir()

        def plan_for(shipped: Path | None = None) -> list:
            plan = core.TablePlan(stem="A", vpx=root / "A.vpx", dest_dir=root)
            if shipped:
                plan.transfers.append(core.Transfer("COPY", shipped, root / "A.info", "info"))
            core._plan_info(plan, record)
            return plan.transfers

        assert [t.action for t in plan_for()] == ["CREATE"]
        source = Path(tmp) / "shipped.info"
        source.write_text(old, encoding="utf-8")
        (only,) = plan_for(source)
        assert only.action == "CREATE" and json.loads(only.note)["User"]["Favorite"] == 1
        (root / "A.info").write_text(old, encoding="utf-8")
        (only,) = plan_for(source)
        assert only.action == "UPDATE" and core.execute_transfer(only, False) == "updated"
        assert json.loads((root / "A.info").read_text(encoding="utf-8"))["VPX"] == {"RunCount": 3}
        assert plan_for() == [], "a second run changes nothing"
    print("vpx109_info self-test passed")
