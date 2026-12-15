# VPX 10.9 Table Importer & Update Notifier — Product & Technical Specification

> **Status:** Draft / Saved for future companion project (e.g., `vpx109-manager`)  
> **Companion to:** [`vpx109-migrator`](../README.md)

---

## 1. Vision & Problem Statement

Installing or updating a single Visual Pinball X table today often requires visiting 3–6 different download pages (the `.vpx` table, `.directb2s` backglass, PinMAME ROM + split-set parent, AltColor Serum/VNI, AltSound, PuP-Pack, FlexDMD assets, and frontend media), manually unzipping nested `.zip`/`.7z`/`.rar` archives, renaming files like `pin2dmd.pal` to match the ROM, and placing every piece into the right subfolder.

VPX 10.9's **per-table folder layout** (`<Tables>/<TableName>/`) makes self-contained table management dramatically cleaner — and the **Virtual Pinball Spreadsheet (VPS)** already publishes an open, crowdsourced JSON catalog (`vpsdb.json`) linking every table release to its version, authors, `VPSId`, and companion asset download pages.

### Goals
1. **Monitor installed VPX 10.9 tables for updates** against `vpsdb.json` (both `.vpx` table updates and companion asset updates like backglasses, Serum/VNI colorizations, AltSound, and PuP-Packs).
2. **Guide users through downloading new tables or updates** with a per-table checklist and one-click links to the official community download pages (VPU, VPF, GitHub, etc.).
3. **Automatically assemble downloaded files** by watching the user's `Downloads/` folder (or drag-and-drop), inspecting/extracting archives, routing every asset into the correct VPX 10.9 per-table directory, and writing/updating `<TableName>.info` with `VPSId` and version metadata.
4. **Stay lightweight & VPX 10.9-native**: Local Web UI (`127.0.0.1`), Python 3.9+ stdlib core (reusing the zero-dependency `.vpx` CFB script extractor from `vpx109-migrator`), no Java runtime or heavy database server required.

### Non-Goals & Community Etiquette
- **No automated scraping or login/CAPTCHA bypass.** Sites like VPUniverse and VPForums require member accounts and rely on community participation. The tool opens the official download page in the user's own browser; the user clicks Download, and the local app handles all file extraction, renaming, and assembly.
- **No PinUP Popper database writes in MVP.** Reads/writes strictly inside the VPX 10.9 `Tables/` directory (optional Popper sync can be a later add-on).

---

## 2. Core User Workflows

### Workflow A: Library Scan & Update Notifier
1. User configures their VPX 10.9 `Tables/` root folder (and optionally their `Downloads/` folder).
2. App fetches/refreshes `vpsdb.json` (cached locally with `ETag` / `If-Modified-Since` conditional HTTP requests for fast startup and offline use).
3. App scans every table folder under `<Tables>/`:
   - Reads `<TableName>.info` (JSON) if present, checking `Info.VPSId`, `Info.Version`, `Info.Title`, `Info.ROM`, and `Info.Authors`.
   - Extracts the embedded VBScript (using the built-in CFB reader) to confirm the active `cGameName` ROM, `PuPPack`, FlexDMD/UltraDMD folder, and whether the table is an Original/EM or ROM-based table.
   - **VPS Matching:**
     - **Exact match:** `Info.VPSId` matches a `vpsdb.json` game/table-file ID.
     - **Suggested match:** Fuzzy match on table title, year, manufacturer, ROM name, and authors. Presented in a **"Match Unlinked Tables"** queue where the user confirms with one click (persisting `VPSId` into `<TableName>.info`).
4. **Update Detection:**
   - Compares installed `.info` version + `.vpx` file hash/timestamp against the latest `version` and `updatedAt` in `vpsdb.json` for:
     - The matched `.vpx` release (same author/table family) as well as notable newer releases of the same game (e.g., a new VPW rebuild).
     - Installed companion assets (`.directb2s`, Serum/VNI colorization, AltSound, PuP-Pack).
   - Displays an **"Updates Available"** dashboard card and filter pill with version diff (`v1.2 -> v1.4`), release date, authors, and a **"Start Guided Update"** button.

### Workflow B: New Table Guided Import (Checklist + Downloads Watcher)
1. User searches the local `vpsdb.json` catalog by title, manufacturer, year, author, or feature tags (`VPW`, `SSF`, `VR`, `4K`, `PuP-Pack`, `Serum`, `AltSound`).
2. User picks a table release (`.vpx`) and toggles which optional companion packs they want from VPS:
   - [x] Table (`.vpx`) — *required*
   - [x] Backglass (`.directb2s`)
   - [x] PinMAME ROM (auto-checked if the table uses VPinMAME; checks if already present in another table folder or local ROM cache!)
   - [ ] AltColor (Serum `.cRZ` or VNI `.pal`/`.vni` — flags `.pac` as unsupported in 10.9 native VNI)
   - [ ] AltSound
   - [ ] PuP-Pack
   - [ ] POV / Media (Wheel, Playfield, Backglass videos/images)
3. App opens a **Guided Download & Assembly Checklist** panel and activates the **`Downloads/` Watcher** (plus a drag-and-drop dropzone):
   - Each checklist item shows its status (`Waiting` / `Detected` / `Extracted & Staged` / `Already Local` / `Skipped`) and an **"Open Download Page ↗"** button.
   - As the user downloads each file in their browser:
     1. Watcher ignores incomplete browser temp files (`.crdownload`, `.part`, `.tmp`, `.download`) and waits until file size stabilizes.
     2. App inspects the file or archive contents (`.zip`, `.7z`, `.rar`, or raw `.vpx`/`.directb2s`/`.pov`/`.cRZ`).
     3. Auto-classifies every file inside using the **Routing Matrix** (Section 3), shows a live preview of where each file will go, and checks off the corresponding checklist item automatically.
     4. If an archive contains multiple `.vpx` or `.directb2s` variants (e.g., `Desktop` vs `Cabinet`, `VR` vs `FS`, `4K` vs `2K`), prompts the user inline to choose which variant(s) to keep.
4. Once required items are staged, the user clicks **"Install into VPX 10.9"**:
   - Copies/moves staged files into `<Tables>/<TableName>/` atomically.
   - Parses the newly installed `.vpx` script to verify `cGameName`, split-set parent ROMs, `pin2dmd.*` renames, and dynamic music / FlexDMD paths.
   - Writes `<TableName>.info` with `Title`, `Year`, `Manufacturer`, `Authors`, `Version`, `ROM`, `IPDB`, and `VPSId`.
   - Optionally cleans up or archives the downloaded source zip/7z/rar into a user-configured `_downloads_archive/` folder.

### Workflow C: Safe In-Place Table Update
When updating an already-installed table folder:
1. **Always preserves user state:**
   - `user/VPReg.stg` (high scores & script preferences)
   - `pinmame/nvram/` (ROM high scores & dip switches)
   - `pinmame/cfg/` (PinMAME per-table config)
   - `<TableName>.pov` and `<TableName>.ini` (user camera/lighting/BGFX tweaks)
   - `medias/` (unless user explicitly opts to update media)
   - User play stats in `<TableName>.info` (`User.StartCount`, `User.RunTime`, `User.LastRun`, `User.Tags`)
2. **Optional rollback backup:** Moves the replaced `.vpx` (and/or `.directb2s`) into `<TableName>/_previous/<filename>.<version>.bak` or system Trash before writing the new file.
3. **Script diff sanity check:** Compares the old `.vpx` script against the new `.vpx` script:
   - Alerts if `cGameName` changed (e.g., `mm_109` → `mm_109c`) and automatically adds the new ROM to the checklist.
   - Alerts if new external `.vbs` scripts, FlexDMD folders, or `PlayMusic` files are now required.
4. Updates `Info.Version` and `Info.VPSId` in `<TableName>.info`.

---

## 3. Asset Classification & VPX 10.9 Routing Matrix

Every downloaded file (raw or extracted from `.zip` / `.7z` / `.rar`) is inspected by extension, header signature, and internal structure — never just by filename:

| Detected Asset | Detection Heuristic | Destination Inside `<Tables>/<TableName>/` | Post-Processing / Rules |
|---|---|---|---|
| **Table** | `.vpx` (MS-CFB signature) | `<TableName>.vpx` | Extract VBScript via built-in CFB reader to determine `cGameName`, `PuPPack`, FlexDMD, music, and `uses_vpinmame`. |
| **Backglass** | `.directb2s` (or XML starting with `<DirectB2SData`) | `<TableName>.directb2s` | Rename stem to match `.vpx` so VPX 10.9 auto-loads it. |
| **Camera / POV** | `.pov` (XML `<POV>`) | `<TableName>.pov` | Rename stem to match `.vpx`; never overwrite on update without confirmation. |
| **PinMAME ROM** | `.zip` matching `cGameName` / `gamelist.txt` / split-set parent (contains binary ROM dumps, no `.vpx`/`.directb2s`/`.pup`) | `pinmame/roms/<rom>.zip` | Keep original ROM zip name (do NOT unzip). Check if split-set parent ROM is also needed and offer to copy from local ROM cache/other tables. |
| **Serum Colorization** | `.cRZ` or `.cROM` | `serum/<rom>/<rom>.cRZ` | Auto-rename to match active `<rom>` if needed. |
| **VNI Colorization** | `.vni`, `.pal` | `vni/<rom>/<rom>.vni` & `<rom>.pal` | Auto-rename `pin2dmd.vni`/`pin2dmd.pal` to `<rom>.vni`/`<rom>.pal`. |
| **Encrypted `.pac`** | `.pac` without `.vni`/`.pal`/`.cRZ` | *(Warn user)* | Flag as incompatible with VPX 10.9 native VNI plugin; suggest Serum `.cRZ` or unencrypted `.pal`/`.vni`. |
| **AltSound** | Folder/archive containing `altsound.csv`, `g-sound.csv`, or `sfx/`+`music/`+`voice/`+`jingle/` | `altsound/<rom>/...` | Strip redundant top-level wrapper folder; preserve internal AltSound layout. |
| **PuP-Pack** | Folder/archive containing `playlists.pup`, `triggers.pup`, or `screens.pup` | `pupvideos/<pup_name>/...` | Match `<pup_name>` to script `PuPPack` / ROM; detect option `.bat` scripts inside pack and surface them as an info note. |
| **FlexDMD / UltraDMD** | Folder ending in `.UltraDMD` or `.FlexDMD`, or referenced by `SetProjectFolder` | `<FolderName>/...` | Preserve exact folder name referenced by the script. |
| **External Music** | `.mp3`, `.ogg`, `.wav`, `.flac` (outside AltSound/PuP) | `music/<subpath>` | Match subfolder/filename to `PlayMusic` references in the table script. |
| **External Scripts** | Non-core `.vbs` referenced by `GetTextFile(...)` | `scripts/<name>.vbs` | Ignore built-in core scripts (`core.vbs`, `controller.vbs`, `wpc.vbs`, etc.). |
| **Table Rules / Info** | `.txt`, `.pdf`, `.md` (optional) | `docs/` or skip | Optional toggle; don't clutter root folder. |
| **Media** | Wheel `.png`/`.webp`, Playfield/Backglass/DMD `.mp4`/`.png` | `medias/(<Type>) <TableName>.<ext>` | Follows VPX 10.9 `medias/` naming convention (`(Wheel)`, `(Playfield)`, `(Backglass)`, `(DMD)`, etc.). |

### Local Asset Reuse (Zero Re-Downloading)
Before asking the user to download a ROM (or split-set parent ROM), the app checks:
1. A configured optional **Local ROM Cache** folder (e.g., legacy `VPinMAME\roms`), and
2. Existing `pinmame/roms/` folders across already-installed VPX 10.9 tables.

If found locally, the checklist marks the ROM as **`Found Locally — Ready to Copy`** with one click!

---

## 4. Data Model & Metadata (`vpsdb.json` & `.info`)

### `vpsdb.json` Source & Caching
- **Upstream:** Virtual Pinball Spreadsheet GitHub database (`https://raw.githubusercontent.com/VirtualPinballSpreadsheet/vps-db/main/db/vpsdb.json` — configurable in settings).
- **Local Cache:** Stored in app data / config dir alongside `vpsdb.meta.json` (`etag`, `last_modified`, `fetched_at`, `game_count`).
- **Refresh Policy:** Automatic background check on startup if older than 24 hours, plus manual **"Refresh VPS Catalog"** button. Full offline mode if no internet is available.

### `<TableName>.info` Schema Compatibility
VPX 10.9's `.info` JSON format supports `Info`, `User`, and `VPX` sections. The importer strictly merges fields without deleting unknown keys:

```json
{
  "Info": {
    "Title": "Medieval Madness (Williams 1997)",
    "Manufacturer": "Williams",
    "Year": 1997,
    "Authors": ["VPW"],
    "Version": "1.2",
    "ROM": "mm_109c",
    "IPDB": "4032",
    "VPSId": "abc123def",
    "VPSFileId": "xyz789uvw"
  },
  "User": {
    "StartCount": 42,
    "RunTime": 5120,
    "Tags": ["VPW", "SSF"]
  }
}
```

- `VPSId`: Game-level VPS entry ID (standard VPX 10.9 `.info` field).
- `VPSFileId` *(or nested VPS tracking in a companion `.vps-manifest.json` inside the table folder)*: Tracks the exact installed `.vpx` file ID, backglass ID, colorization ID, AltSound ID, and PuP-Pack ID plus installed versions/SHA-256 hashes so companion asset updates can be detected accurately without polluting `.info`.

---

## 5. Architecture & Technical Stack

### Runtime & Dependencies
- **Core:** Python 3.9+ standard library (`http.server`, `urllib.request`, `zipfile`, `json`, `hashlib`, `pathlib`, `threading`, `webbrowser`, plus optional `tkinter` for native OS folder picker dialogs).
- **Shared Core Module:** Reuse `CompoundFileReader`, `parse_script()`, `load_gamelist()`, `find_split_set_parents()`, and `is_directb2s_file()` from `migrate_vpx109.py`.
- **Archive Extraction:**
  - `.zip`: Built-in Python `zipfile` (zero dependencies).
  - `.7z` / `.rar`: Auto-detect system `7z.exe` / `7za` / `7zz` (commonly installed on Windows cabinets via 7-Zip or Baller Installer) or `unrar`. If a user downloads a `.7z`/`.rar` and 7-Zip isn't installed, show a clear one-line banner with a link to install 7-Zip (or let them extract manually and drop the folder).
- **Security:**
  - Local web server binds strictly to `127.0.0.1` on an ephemeral or configurable localhost port with a per-session CSRF token for state-mutating `POST` endpoints.
  - Archive extraction enforces **Zip-Slip / path-traversal protection** (rejecting `..` or absolute paths inside archives) and temp-directory staging before atomic install.

### Local Web UI Views
Single dark-mode web application matching `vpx109-migrator`'s design language:
1. **Library & Updates Tab:** Table grid showing installed tables, VPS match badge, installed vs. latest version, asset completeness badges (`VPX`, `B2S`, `ROM`, `Color`, `AltSound`, `PuP`), and filters (`All`, `Updates Available`, `Unmatched`, `Missing Assets`, `.pac Warnings`).
2. **Browse VPS Catalog Tab:** Fast client-side search across `vpsdb.json` with filters (`Manufacturer`, `Year`, `Author`, `Has PuP`, `Has Serum`, `VR`, `VPW`), showing available releases and a **"Start Import"** button.
3. **Active Import / Update Workspace:** Split view with:
   - **Left:** Interactive Download Checklist with **"Open Download Page ↗"** links, live status pills, and local ROM reuse detection.
   - **Right:** Live `Downloads/` Watcher feed + Drag-and-Drop staging zone + proposed `<TableName>/` file tree preview + **"Install / Update Table"** button.
4. **Settings Tab:** Paths (`VPX 10.9 Tables`, `Downloads` folder, optional `Local ROM Cache`, `7-Zip` path), naming convention (`<Title> (<Manufacturer> <Year>)` vs original `.vpx` filename), post-import archive handling (`Keep`, `Move to _imported/`, `Delete`), and `vpsdb.json` cache status.

---

## 6. Phased Implementation Roadmap

### Phase 1 — Library Scanner, VPS Matcher & Update Notifier (MVP)
- [ ] Sync & cache `vpsdb.json` with conditional HTTP requests.
- [ ] Scan VPX 10.9 `Tables/` directory, read `.info` files, and extract `.vpx` script metadata.
- [ ] Implement exact (`VPSId`) + fuzzy matching UI to link existing tables to VPS entries.
- [ ] Compute and display **Updates Available** for installed `.vpx` tables and companion assets.
- [ ] Persist confirmed `VPSId` + version into `<TableName>.info` (non-destructive merge).

### Phase 2 — Guided Download Checklist & Auto-Assembler
- [ ] VPS Catalog browser & release picker.
- [ ] Interactive Download Checklist with one-click official download links.
- [ ] `Downloads/` directory poller/watcher (ignoring partial downloads) + drag-and-drop upload/path drop.
- [ ] Archive inspector & extractor (`.zip` native + `.7z`/`.rar` via 7-Zip) with Zip-Slip protection.
- [ ] Asset Classifier & VPX 10.9 Folder Assembler (including `pin2dmd.*` rename, local ROM reuse, split-set parent check, and `.pac` warning).

### Phase 3 — Safe In-Place Updater & Polish
- [ ] Non-destructive in-place update preserving `VPReg.stg`, `nvram`, `cfg`, `.pov`, `.ini`, `medias/`, and `.info` play stats.
- [ ] Old vs. new `.vpx` script diffing (ROM change detection, new music/FlexDMD detection).
- [ ] Rollback backup of replaced `.vpx`/`.directb2s`.
- [ ] Optional PinUP Popper table/media refresh helper.

---

## 7. Open Design Decisions to Confirm Before Building

1. **Folder Naming Convention for New Imports:** Use standardized `<Title> (<Manufacturer> <Year>)` from VPS, or preserve the downloaded `.vpx` filename (with an editable text field before installing)?
2. **Post-Import Archive Cleanup:** After assembling a table from `Downloads/`, default to **Leave in Downloads**, **Move to `Downloads/_VPX_Imported/`**, or **Delete**?
3. **Multi-Variant `.vpx` Archives:** When an archive includes both Desktop and VR/Cabinet `.vpx` files, default to prompting the user to pick one, or allow installing multiple `.vpx` files into the same table folder?
4. **Repository Structure:** Create a dedicated companion repo (e.g., `sharkusk/vpx109-manager`) sharing a small common library or vendoring the CFB/parser helpers from `vpx109-migrator`.
