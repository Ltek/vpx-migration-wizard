# VPX 10.9 Cabinet Migrator

Safely migrate a legacy **Visual Pinball X (≤ 10.8) + PinUP Popper** cabinet into **VPX 10.9's self-contained per-table folder layout** — non-destructively, with a browser UI and zero dependencies.

[Quick Start](#-quick-start) · [New & Improved](#-new--improved) · [Video Demo](#-video-demo) · [Features](#-features) · [CLI Options](#-cli-reference) · [Post-Migration](#-after-migrating)

---

## ⚡ Quick Start

### Windows (Recommended — No Python Required)
1. Download a Windows portable ZIP from the [Releases page](https://github.com/sharkusk/vpx109-migrator/releases) (bundles the official signed Python.org embeddable runtime):
   - **`vpx109-migrator-*-win64-portable.zip`** (~11 MB — slim; auto-uses `PinUPSystem\Recordings\ffmpeg.exe` if present).
   - **`vpx109-migrator-*-win64-portable-ffmpeg.zip`** (bundles LGPL `tools\ffmpeg.exe` for `.mp4` → `.png` Nixie frame extraction on PCs without Popper's `ffmpeg.exe`).
2. Extract anywhere and double-click **`run_migrator_ui.bat`**.
3. Click **Auto-Discover** → **Scan Cabinet** → review the plan → **Migrate Selected Tables**.

### macOS / Linux / Existing Python 3.9+
```bash
# Local Web UI (http://127.0.0.1)
python3 migrate_vpx109.py --web

# Remote LAN Web UI (control your cabinet from a laptop/tablet; 6-digit PIN protected)
python3 migrate_vpx109.py --lan

# Guided terminal wizard (or double-click run_migrator.bat on Windows)
python3 migrate_vpx109.py
```

> **Safe by default:** Scanning is read-only, nothing is written until you execute, and your legacy 10.8 install, `PUPDatabase.db`, and DirectOutput files are never modified (unless you explicitly choose **Move**).

---

## ✨ New & Improved

- **Windows Portable ZIP (`win64-portable.zip`):** Ready-to-run bundle with no Python installation needed.
- **`DmdDevice.ini` → VPX 10.9 `[ScoreView]` Migration (`--migrate-dmd-positions`):** Converts disabled DMDs (`ScoreViewOutput = 0`) and custom positions/sizes into exact monitor-relative `<TableName>.ini` settings, cross-checking live Windows monitors with `PinUpPlayer.ini` roles (`Playfield`, `Backglass`, `FullDMD`).
- **Safe In-Place Updates for Already-Migrated Cabinets (`--force-dmd-ini`):** Merges `[ScoreView]` into existing 10.9 `.ini` files without overwriting POV, LUT, or other 10.9 settings.
- **Dual-Mode Nixie `.nix` FullDMD Layouts (`--generate-nix`):** Uses Popper DMD media (auto-extracting static PNG frames from `.mp4` via bundled `PinUPSystem\Recordings\ffmpeg.exe`) to generate `<TableName>.nix` layouts that show **static FullDMD backgrounds on direct VPX launch** and **DMD-only over Popper's animated `.mp4`** when launched from Popper.
- **3-Screen B2S DMD Auto-Detection:** Detects `.directb2s` files with 3rd-screen DMD art (e.g. *Taxi*, *FunHouse*, *BK2K*) and sets `Priority.B2S = 20` instead of disabling ScoreView.
- **DirectOutput (DOF) Pre-Flight Check:** Auto-inspects `DirectOutput`, flags `Config` vs `directoutputconfig` mismatches and empty `<IniFilesPath />` in `GlobalConfig_B2SServer.xml`, and provides a non-breaking `mklink /J` fix plus exact affected files (`DOFLinx.ini`, etc.).
- **Incremental Re-Scans & Accurate New Space Estimates:** Already-migrated tables lock automatically; partially updated tables show **`in 10.9 (+N new)`**, sort **`NEW`** files to the top of the expanded list, and exclude already-migrated files from `Est. New Space`.

---

## 🎬 Video Demo

[![VPX 10.8 to 10.9 Cabinet Migrator Demo Video](docs/video-thumbnail.jpg)](https://www.youtube.com/watch?v=UATYtVv6d40)

<details>
<summary><strong>Screenshots (Offline HTML Report)</strong></summary>

Every scan and migration writes a searchable, filterable dark-mode `migration_report.html` alongside `migration_report.csv` (archiving prior reports with timestamps instead of overwriting):

![VPX 10.9 Migration Report Overview](docs/report-overview.png)

Expanding any table shows every planned or completed transfer (`COPY`, `LINK`, `MOVE`, `CREATE`, `UPDATE`, `EXTRACT`), highlighting `NEW` files at the top on incremental runs:

![Expanded Per-Table Transfer Details](docs/report-details.jpg)

</details>

---

## 🧩 Features

At a glance, the migrator handles every piece of a legacy cabinet — click any section below for details:

- **Web UI, Remote LAN & Terminal Wizard** — zero third-party dependencies (Python 3.9+ stdlib only)
- **Complete ROM, Alias, Colorization, PuP-Pack, DMD & `VPReg.stg` Migration**
- **DMD Overrides (`DmdDevice.ini`), 3-Screen B2S & Dual-Mode Nixie `.nix` Layouts**
- **DirectOutput (DOF) & Global Display Pre-Flight Checks**
- **Copy, Same-Drive Hardlink (NTFS), Move & Incremental Re-Scans**

<details>
<summary><strong>1. Local & Remote LAN Web UI + Auto-Discovery</strong></summary>

- **Browser UI (`--web` / `--lan` / `run_migrator_ui.bat`):** 3-stage workflow (Paths → Scan Options → Post-Scan Migration) with instant Copy / Hardlink / Move switching, live 2-phase progress, per-table checkboxes, remote report viewing, and an interactive Post-Migration Checklist.
- **Remote LAN Control (`--lan`):** Manage your cabinet from a laptop or tablet on your home Wi-Fi (localhost needs no PIN; remote devices unlock with a 6-digit console PIN + CSRF-protected cookie) with a built-in **Cabinet Folder Browser**.
- **Auto-Discovery (`--init`):** Finds your cabinet via `PUPDatabase.db` (classic `C:\PinUPSystem` or Baller Installer `C:\vPinball\PinUPSystem`), Windows drives `C:\`–`Z:\`, Windows Registry, or a backup drive (`--scan-root`), and writes an editable `migrate_vpx109.ini` (with optional `[exclude]`, `[rom_overrides]`, and `[pup_overrides]`).

</details>

<details>
<summary><strong>2. ROMs, Aliases, VPReg.stg, Colorizations, Media & Assets</strong></summary>

- **ROMs & Split-Set Parents:** Evaluates `RomSet` conditionals (`Select Case` / `If ... Then`) to identify the active ROM while copying all alternate/commented ROMs too. Resolves split-set parents (`tz_94ch` → `tz_92`, `mm_109c` → `mm_10`, etc.) via `PinMAME -listclones`, `gamelist.txt`, or heuristic fallback.
- **Aliases & Saves:** Follows `VPMAlias.txt` + `VPMAlias.*.txt`, generates per-table `pinmame/alias.txt`, copies `nvram/`, `cfg/`, and `samples/`, and seeds aliased saves from the base ROM when needed.
- **Per-Table `VPReg.stg` Splitting:** Pure-Python MS-CFB v3/v4 reader/writer isolates each table's `SaveValue`/`LoadValue` registry keys into its own `user/VPReg.stg` (or writes an empty registry with `--empty-vpreg`).
- **Colorizations, AltSound, PuP-Packs, Music & DMDs:** Splits `altcolor/` into `serum/<rom>/` and `vni/<rom>/` (renaming `pin2dmd.*` to match the active ROM), preserves `Music/` subfolders and dynamic `PlayMusic` folders, copies **UltraDMD** (`SetProjectFolder`) and **FlexDMD** (`.ProjectFolder =`) folders, external non-core `.vbs` scripts, `.pov`/`.ini`/`.directb2s`, and XML-sniffs parked backglasses (`.directb2s.bak`, `.directb2s.disabled`, `.BG`, etc.) to restore them cleanly.
- **Popper Media & `.info`:** Copies per-table media into `medias/(Type) <Table>.ext` (or syncs media later with `--media-only`) and writes VPX 10.9 `<Table>.info` JSON metadata with play stats.
- **Action Needed vs Info Notes:** Separates items requiring attention (encrypted `.pac`, `VPinSPA.Controller`, missing ROMs, legacy overrides) from informational notes.

</details>

<details>
<summary><strong>3. DMD Position Overrides, 3-Screen B2S & Dual-Mode Nixie <code>.nix</code></strong></summary>

- **`DmdDevice.ini` → `[ScoreView]` (`--migrate-dmd-positions`):**
  - Reads `VPinMAME/DmdDevice.ini` per-ROM, base-ROM, PuP-Pack, and table-stem sections.
  - Cross-checks live Windows `EnumDisplayMonitors` rectangles with `PinUPSystem\PinUpPlayer.ini` roles (`Playfield`, `Backglass`, `FullDMD`, `Topper`) — and falls back to `PinUpPlayer.ini` automatically when scanning a backup off-cabinet (or accepts `--dmd-origin X,Y`).
  - Converts custom virtual-desktop coordinates into monitor-relative `ScoreViewWndX/Y/Width/Height` in `<TableName>.ini` (merging safely with any legacy `.ini`).
  - Pass **`--force-dmd-ini`** to safely merge `[ScoreView]` into already-migrated 10.9 `.ini` files without clobbering other 10.9 table settings.
- **3-Screen B2S Protection:** Inspects each table's `.directb2s` for `<DMDImage>` / `Parent="DMD"` art. On 3-screen B2S tables (e.g. *Taxi*, *FunHouse*, *BK2K*), writes `Priority.B2S = 20` instead of `ScoreViewOutput = 0` so the 3rd screen stays active.
- **Dual-Mode Nixie `.nix` FullDMD Layouts (`--generate-nix`):**
  - Uses static Popper `DMD`/`FullDMD` images directly, or extracts a PNG frame from `.mp4` videos into `medias/(ScoreView) <Table>.png` using `PinUPSystem\Recordings\ffmpeg.exe` (or `ffmpeg` on `PATH`).
  - Writes `<TableName>.nix` containing **both** a 16:9 FullDMD section (static PNG + DMD cutout) and 4:1/8:1/3:1 DMD-only sections, and puts per-table windowed cutouts into `<TableName>_Popper.ini`.
  - **Direct launch** (ScoreView = Borderless Fullscreen `1920×1080`) displays the static PNG behind your DMD; **Popper launch** (`-Ini "...\VPinballX_Popper.ini"` with `[Global] ProfileName = _Popper` and Windowed ScoreView) displays DMD-only over Popper's animated `.mp4`.

</details>

<details>
<summary><strong>4. DirectOutput (DOF) & Display Pre-Flight Checks</strong></summary>

- **DirectOutput (DOF) Diagnostics:** Automatically locates `DirectOutput`, checks whether a `directoutputconfig` subfolder exists (required by current VPX 10.9 `libdof` builds), parses `GlobalConfig_B2SServer.xml` to flag empty/broken `<IniFilesPath>` or `<CabinetConfigFilePattern>`, and prints both a non-breaking `mklink /J` junction command and the exact files (`GlobalConfig_B2SServer.xml`, `DOFLinx.ini`, etc.) that would need updating if you rename `Config`.
- **Legacy Display Reference:** Summarizes legacy `ScreenRes.txt` (including modern `B2SServer\ScreenRes.txt`) and `DmdDevice.ini [virtualdmd]` coordinates right inside the Post-Migration Checklist for easy F12 reference.

</details>

<details>
<summary><strong>5. Transfer Modes, Safety & Incremental Re-Scans</strong></summary>

- **Copy (default):** Safest — leaves your 10.8 install completely untouched.
- **Hardlink (`--hardlink`):** Near-zero extra disk space on the same Windows NTFS drive while still copying mutable files (`nvram`, `cfg`, `ini`, `VPReg.stg`, `.info`, `alias.txt`). Dry-run preview works everywhere; execution is enforced to same-drive Windows NTFS.
- **Move (`--move`):** Moves single-table files; shared files (ROMs, PuP-Packs, scripts, music) are always copied and left in 10.8 for safety (automatically downgrades to Copy if any table fails to scan).
- **Incremental Detection:** Fresh scans detect already-migrated tables (locking them against accidental re-runs) and partial tables (`in 10.9 (+N new)`), sorting new items to the top and counting only new bytes in `Est. New Space`.

</details>

---

## 📁 Before & After Folder Layout

<details>
<summary><strong>Expand Before (Legacy 10.8) vs After (VPX 10.9 Per-Table) Tree</strong></summary>

### Before: Legacy VPX ≤ 10.8 Global Layout
```text
C:\
├── Visual Pinball\
│   ├── Tables\
│   │   ├── Attack from Mars (Bally 1995).vpx
│   │   ├── Attack from Mars (Bally 1995).BG          <-- parked backglass (PuP active)
│   │   ├── Wizard of OZ (Original 2015).vpx
│   │   └── WoZ.UltraDMD\                             <-- UltraDMD assets
│   ├── POV\Attack from Mars (Bally 1995).pov
│   ├── User\VPReg.stg                                <-- one shared registry for all tables
│   └── VPinMAME\
│       ├── roms\afm_113b.zip + afm_113.zip           <-- clone + split-set parent
│       ├── nvram\afm_113b.nv
│       ├── cfg\afm_113b.cfg
│       ├── altsound\afm_113b\
│       └── altcolor\afm_113b\pin2dmd.{pal,vni}
└── PinUPSystem\
    ├── PUPDatabase.db
    ├── PUPVideos\afm_113b\
    └── POPMedia\Visual Pinball X\{BackGlass,PlayField,Wheel,DMD}\...
```

### After: VPX 10.9 Per-Table Folders
```text
C:\VisualPinball109\
├── migration_report.csv
├── migration_report.html                             <-- searchable, filterable offline report
└── Tables\
    ├── Attack from Mars (Bally 1995)\
    │   ├── Attack from Mars (Bally 1995).vpx
    │   ├── Attack from Mars (Bally 1995).directb2s   <-- restored from .BG
    │   ├── Attack from Mars (Bally 1995).pov
    │   ├── Attack from Mars (Bally 1995).info        <-- generated from Popper metadata/stats
    │   ├── Attack from Mars (Bally 1995).nix         <-- optional dual-mode FullDMD layout
    │   ├── Attack from Mars (Bally 1995)_Popper.ini  <-- optional Popper windowed cutout
    │   ├── pinmame\{roms,nvram,cfg}\...              <-- active + parent ROMs + saves
    │   ├── altsound\afm_113b\
    │   ├── vni\afm_113b\afm_113b.{pal,vni}           <-- renamed from pin2dmd.*
    │   ├── pupvideos\afm_113b\
    │   ├── medias\(Backglass|Playfield|Wheel|DMD|ScoreView) ...
    │   └── user\VPReg.stg                            <-- isolated per-table registry
    └── Wizard of OZ (Original 2015)\
        ├── Wizard of OZ (Original 2015).vpx
        ├── WoZ.UltraDMD\
        └── user\VPReg.stg                            <-- split with only WoZ high scores
```

</details>

---

## 🛠️ Other Ways to Run (CLI, Subsets & Offline Backups)

<details>
<summary><strong>Config File (<code>--init</code>), Subset Testing (<code>--only</code>) & Transfer Modes</strong></summary>

```bash
# 1. Auto-discover paths and generate migrate_vpx109.ini
python migrate_vpx109.py --init

# 2. Preview everything safely (writes CSV + HTML report)
python migrate_vpx109.py --dry-run

# 3. Test 1–2 representative tables first (share detection still scans the full cabinet)
python migrate_vpx109.py --execute \
  --only "Attack from Mars (Bally 1995)" \
  --only "Wizard of OZ (Original 2015)"

# 4. Run full migration (choose one transfer mode)
python migrate_vpx109.py --execute             # Copy (safest; leaves 10.8 untouched)
python migrate_vpx109.py --execute --hardlink  # Hardlink on same NTFS drive
python migrate_vpx109.py --execute --move      # Move unique files; keep shared files in 10.8

# Optional: include DMD overrides + dual-mode .nix FullDMD layouts
python migrate_vpx109.py --execute --migrate-dmd-positions --generate-nix
```

</details>

<details>
<summary><strong>Migrating Offline from a Backup Drive (Windows / macOS / Linux)</strong></summary>

You can stage an entire VPX 10.9 `Tables` folder offline from a full cabinet backup and copy it onto your cabinet later. Windows paths inside `PUPDatabase.db`, `PinUpPlayer.ini`, `DmdDevice.ini`, and `DirectOutput` are remapped automatically under `--scan-root`:

```bash
python3 migrate_vpx109.py --init \
  --scan-root "/Volumes/Backup Plus/Pinball Backup" \
  --dest-tables "/Volumes/Backup Plus/VisualPinball109/Tables"

python3 migrate_vpx109.py --dry-run
python3 migrate_vpx109.py --execute
```

Then copy `VisualPinball109\Tables` onto your cabinet PC (on macOS, you can strip Finder metadata first: `find /path/to/Tables -name .DS_Store -delete`).

</details>

---

## 📋 CLI Reference

<details>
<summary><strong>Show All Common CLI Flags</strong></summary>

| Flag | Description |
| --- | --- |
| `--web` / `--lan` | Launch the Web UI locally (`127.0.0.1`) or over LAN (6-digit PIN protected). |
| `--host IP` / `--port N` / `--pin CODE` / `--no-browser` | Customize Web UI bind address, port (default `8090` with `--lan`), PIN, or auto-open behavior. |
| `--init [FILE]` | Auto-discover cabinet paths and write an editable `migrate_vpx109.ini`. |
| `--scan-root DIR` | Scan a specific backup folder or drive root during `--init`, `--interactive`, or `--web`. |
| `--config FILE` / `--no-config` | Load a specific INI file or ignore `./migrate_vpx109.ini`. |
| `--interactive` | Launch the guided terminal wizard. |
| `--dry-run` / `--execute` | Preview only (default) vs apply transfers. |
| `--hardlink` / `--move` | Hardlink immutable files on the same NTFS volume, or move single-table files (shared files stay copied). |
| `--only "Table Name"` | Apply to specific table(s) (repeatable; exact stem without `.vpx`). |
| `--migrate-dmd-positions` | Convert `VPinMAME/DmdDevice.ini` overrides into per-table `[ScoreView]` `.ini` settings (and set `Priority.B2S = 20` on 3-screen B2S tables). |
| `--force-dmd-ini` | Also merge `[ScoreView]` into already-existing 10.9 `.ini` files and refresh `.nix` layouts (preserves other 10.9 settings). |
| `--generate-nix` | Generate dual-mode `<TableName>.nix` FullDMD layouts from Popper DMD media (uses `ffmpeg` / `PinUPSystem\Recordings\ffmpeg.exe` for `.mp4` frame extraction). |
| `--dmd-origin X,Y` | Optional DMD monitor origin override (e.g. `6400,0`) when scanning off-cabinet without `PinUpPlayer.ini`. |
| `--no-media` / `--media-only` / `--skip-menu-media` | Skip copying Popper media, sync media later into existing 10.9 folders, or skip Popper's `Menu` folder. |
| `--recursive` / `--include-tests` | Scan subfolders under Tables, or include Popper `IgnoreFileScan` tables. |
| `--empty-vpreg` / `--no-split-parents` | Write empty `user/VPReg.stg` files, or skip split-set parent ROM zips. |
| `--parked-b2s MODE` | Restore parked backglasses: `auto` (XML-sniff, default), `none`, or comma-separated suffixes. |
| `--no-html` / `--self-test` / `--version` | Skip HTML report, run built-in tests, or print version. |

Run `python migrate_vpx109.py --help` for the full list of `--source-*` path overrides.

</details>

---

## ✅ After Migrating

This tool leaves `PUPDatabase.db`, DirectOutput, and your 10.8 install intact so you can transition gradually:

1. **Install VPX 10.9 x64 (BGFX)** alongside 10.8. VPX 10.9 automatically isolates its settings in `%APPDATA%\VPinballX\10.9\VPinballX.ini` (pass `-PrefPath "<folder>"` if you want a custom local settings folder; do not drop an empty `VPinballX.ini` next to the exe).
2. **Configure ScoreView (DMD) once globally:** Launch a B2S table, press **F12 → Display Settings → ScoreView Display**, set display/position/size/style and **Renderer priority**:
   - `PinUp Player = 30` · `B2S Backglass & FullDMD = 20` · `Nixie = 10` · `Frontend = 0`
   - *(Opening F12 while a B2S table is running makes `B2S Backglass & FullDMD` appear in the list.)* **Save globally.**
3. **Check DirectOutput (DOF):** Point VPX 10.9's **DOF Folder (`DOFPath`)** at `C:\DirectOutput` and review any DOF Pre-Flight warnings in your migration report (`directoutputconfig` junction & `<IniFilesPath>`).
4. **Add a VPX 10.9 emulator in PinUP Popper** launching `VPinballX_BGFX64.exe -play "[GAMEFULLNAME]"` with **subfolder scanning** enabled (or `-Ini "%APPDATA%\VPinballX\10.9\VPinballX_Popper.ini"` if using dual-mode `.nix` + Popper `.mp4` backgrounds), and widen your playlist SQL to include both 10.8 and 10.9 while testing.
