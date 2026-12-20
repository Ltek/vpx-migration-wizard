![VPX 10.9 Cabinet Migrator](docs/github-social-preview.jpg)

# VPX Migration Wizard

Move a legacy **Visual Pinball X (≤ 10.8) + PinUP Popper** cabinet to **VPX 10.9** step by step, without breaking the old install: one folder for VPX 10.9, tables migrated with hardlinks, a saved checklist for testing them, and a read-only check that tells you when it is safe to delete 10.8.

> Based on [sharkusk/vpx109-migrator](https://github.com/sharkusk/vpx109-migrator) (MIT). The scanner, the per-table migration and the reports are his work and his history is kept in this repository. This version adds the single-folder install, the Migration guide, the table checklist and audit, an optional Popper emulator step and the "safe to delete 10.8?" check. What changed is in [CHANGELOG.md](CHANGELOG.md).

[Quick Start](#-quick-start) · [Migration guide](#-the-migration-guide) · [Single-folder install](#-single-folder-install) · [Safe to delete 10.8?](#-safe-to-delete-108) · [Features](#-features) · [CLI Options](#-cli-reference) · [Post-Migration](#-after-migrating)

---

## ⚡ Quick Start

### Windows (Recommended — No Python Required)
1. Download a Windows portable ZIP from the [Releases page](https://github.com/Ltek/vpx-migration-wizard/releases) (bundles the official signed Python.org embeddable runtime):
   - **`vpxwiz-*-portable.zip`** (slim; auto-uses `PinUPSystem\Recordings\ffmpeg.exe` if present).
   - **`vpxwiz-*-portable-ffmpeg.zip`** (bundles LGPL `tools\ffmpeg.exe` for `.mp4` → `.png` Nixie frame extraction on PCs without Popper's `ffmpeg.exe`).
2. Extract anywhere and double-click **`run_migrator_ui.bat`**. The wizard opens in your browser; it stops by itself (and its window closes) when you close the browser page, unless a scan, migration, install or audit is still running. Start it with `--keep-running` to keep it running.
3. The first page is the wizard: the nine steps run across the top. Click a step to see what to do, what to gather and what to decide. (Auto-Discover is step 1; **Scan Cabinet → Migrate Selected Tables** is step 7.)

### macOS / Linux / Existing Python 3.9+
```bash
# Local Web UI (http://127.0.0.1): the first page is the wizard
python3 migrate_vpx109.py --web

# Remote LAN Web UI (control your cabinet from a laptop/tablet; 6-digit PIN protected)
python3 migrate_vpx109.py --lan

# Where am I? The same steps and saved status as text
python3 migrate_vpx109.py --guide
```

> **Safe by default:** Scanning is read-only, nothing is written until you execute, and your legacy 10.8 install, `DirectOutput` and (unless you choose the automatic Popper step) `PUPDatabase.db` are never modified. Make a full backup first.

---

## 🧭 The Migration Guide

The move takes days or weeks, so the first page is a wizard: the steps run across the top and show which are done. Click a step and the panel below lists **To do** (items that tick themselves, each saying what to do or decide), then the controls for that step; background is under **Advanced details**. It remembers where you are in `migration-status.json`, kept in two places (next to the wizard and in `%APPDATA%\VPinballX\VPX Migration Wizard`; the newest copy is used). A step that was done and no longer is (a folder moved, a file is gone) shows **Changed** in red, with what changed and how to fix it. Any step can be marked done by hand, with a note, when you did it another way. The original three-stage page is still at `/legacy`.

| # | Step | What it does |
| --- | --- | --- |
| 1 | Find the cabinet | Where the wizard runs (on the cabinet, remote, or a backup copy) and Auto-Discover. |
| 2 | Before you start | Backup reminder; checks that VPX and Popper are closed. |
| 3 | Choose your layout | **Default** (VPX's own: program folder, settings in `%APPDATA%\VPinballX\10.9`, tables in a folder you pick) or **Unified** (program, `Settings\10.9` and `Tables` under one top-level folder). Folders start from what the wizard finds and can be any folder. |
| 4 | Install VPX 10.9 | Unpacks the release zip into your layout (VPX 10.9 for Windows is a ZIP, not an installer). Can download it from GitHub and checks the SHA-256 against GitHub's. |
| 5 | VPX Health Check | First-start notes for VPX 10.9, then your screens: the wizard reads them from Windows and Popper, you confirm the setup (1 to 4 screens, real DMD or not), and the Health Check marks each fix Recommended, Optional or Not needed for that setup. It also cleans up settings written twice or no longer used by VPX 10.9 (with a backup). Also lists display outputs in `VPinballX.ini` that do not match your screens. |
| 6 | Popper emulator | Shows the values to enter, or adds the emulator itself after a backup. |
| 7 | Migrate tables | The original scan and migration; hardlinks when both folders are on one NTFS drive. Notes any `.vpx` in subfolders the scan skips and names that would collide. |
| 8 | Test in 10.9 | Table checklist: played, Pass / Fail, problem boxes, notes, audit, CSV export. |
| 9 | Ready to remove 10.8? | The read-only check below. |

Each step shows **Done**, **To do** or **Needs attention** with a one-line summary and a **Re-check** button (a table added to 10.8 turns step 7 back to *To do*). Long lists are collapsible and filterable.

**Running it from another PC.** In step 1 choose *On this PC* (cabinet on a mapped drive or share) or *On a backup copy*. The wizard can then scan, report and stage tables (use Copy; hardlinks need one local NTFS drive), but the steps that change the cabinet are switched off and refused by the server: install, `VPinballX.ini` fixes, the Popper emulator and the audit. Do those on the cabinet, or mark them done by hand. Enter the drive as the *Scan root*, and the drive letter and the cabinet's own path (for example `Z:\` and `C:\`) so the Popper values it shows use the cabinet's paths. A mapped network drive or `\\server\share` path now counts as off-cabinet in the Health Check. This mode is not verified on a real cabinet; for a full run, start the wizard on the cabinet with `--lan` and use it from your PC's browser.

**Table checklist.** One row per migrated table: *Played in 10.9* (from the `VPX` block 10.9 writes into the table's `.info`), **Pass** / **Fail**, thirteen problem boxes each with a "where to look" hint (won't load, ROM, DMD, backglass, PuP pack, colorization, sound, DOF, controls, graphics, high scores, Popper launch, other), a note, and a marker when a linked file in 10.8 and 10.9 has quietly separated. Filter by result, problem, audit result or notes; export to CSV to share a list of problem tables.

**Audit.** *Audit* runs VPX 10.9's own `-Audit` on a table without playing it (scripts, sounds, settings) in a separate settings folder, and shows the errors and warnings. It cannot see ROM, backglass, PuP, DOF or display problems; those need a real play. Close VPX and Popper first and try one table before you audit all of them.

---

## 📦 Install layouts

VPX 10.9 for Windows is a **ZIP**, not an installer. Step 3 asks which folder structure you want; the wizard suggests folders from what it finds on the PC and you can type any folder (a different drive is allowed: the table step then uses Copy instead of Hardlink; nothing in 10.8 is ever moved).

- **Default:** VPX's own layout. The program sits in a folder of its choice, settings are in `%APPDATA%\VPinballX\10.9`, tables are in a folder you pick. VPX starts without `-PrefPath`.
- **Unified:** the program, `Settings\10.9` and `Tables` all under one top-level folder, started with `-PrefPath` (below). One folder to back up. This is not the "legacy" layout VPX discourages (that one mixes every table's music, user, cache and scripts in the program folder): in both layouts every table gets its own folder.

### Unified layout

Everything for VPX 10.9 lives under one folder (default `C:\vPinball`), next to your untouched 10.8 install:

```
C:\vPinball\
├── VPinballX_BGFX64.exe, *.dll, plugins\, scripts\, assets\, docs\   (the release zip, unchanged)
├── VPinballX.cmd                      (launcher: adds -PrefPath)
├── Settings\10.9\VPinballX.ini        (+ VPinballX_Popper.ini, plugins\ if any)
├── Tables\<Table>\...                 (migrated tables)
├── Audit\<Table>.log                  (VPX -Audit output)
├── migration_report.html / .csv, removal_check.html
└── _previous\<version>\               (program files replaced by the last update)
```

- Download `VPinballX-10.9.*-windows-x64-Release.zip` (BGFX x64) from the VPX 10.9 release page. Other builds (Legacy, GL, x86) are refused with a message naming the right file. The wizard shows the zip's SHA-256 so you can compare it with the one GitHub lists.
- Update the same way: the old program files move to `_previous\<version>\`; `Settings\` and `Tables\` are never touched.
- Start VPX with `VPinballX.cmd` (or with `-PrefPath "C:\vPinball\Settings\10.9"`). **Never put a `VPinballX.ini` next to the exe:** VPX then keeps every table in one shared `user` folder and ignores each table's own `VPReg.stg`. The Health Check warns if one is there.
- VPX still creates `%APPDATA%\VPinballX\10.9` at every start, even with `-PrefPath`. That is harmless.
- CLI: `python migrate_vpx109.py --install-vpx109 C:\vPinball --vpx109-zip <zip>` (dry run; add `--execute`).
- **Popper:** `--popper-emulator manual` (default) prints the emulator values to enter yourself. `--popper-emulator auto` backs up `PUPDatabase.db`, clones your 10.8 emulator row, shows the full before/after and writes one row only after you confirm; the row is checked afterwards and the backup is put back on any failure. `--restore-popper-db FILE` puts a backup back. Popper must be closed.

### Hardlinks: what to watch for

- Hardlinks move and break nothing: while 10.8 and 10.9 are both installed, the table, script, backglass, ROMs, PuP videos, music and Popper media are **one file** with a name in each version. Changing such a file (for example editing a `.vbs` or a `.directb2s` for 10.9) changes it for 10.8 too, and the change may not work in 10.8. Saving a table from VPX 10.9, or replacing a file with a new download, gives 10.9 its own copy and 10.8 keeps the old one. Table settings, high scores and other files VPX changes (`nvram`, `cfg`, `.ini`, `.nix`, `VPReg.stg`, `.info`, `alias.txt`) are always separate copies.
- Deleting a file through either name deletes only that name; the data goes when the last name goes.
- Backup tools that don't know hardlinks store each linked file twice, and a restore brings them back as separate copies (twice the disk space).
- Hardlinks need one NTFS drive. Have a full backup before the first hardlink run and before deleting 10.8.

---

## 🧹 Safe to Delete 10.8?

`python migrate_vpx109.py --check-10.8-removal` (or step 8) is read-only. It sorts every file in the 10.8 folders into **linked** (the same file exists in 10.9, deleting loses nothing), **copied** (an identical or out-of-date copy exists) and **only in 10.8**; lists tables not migrated yet; and finds what still points into 10.8: the 10.9 `VPinballX.ini`, per-table `.ini` files, Popper emulators, the DirectOutput `GlobalConfig_B2SServer.xml` and links under the install folder. It also lists what must **not** be deleted with it (`PinUPSystem`, `POPMedia`, `PUPVideos`, `DirectOutput`) and, in the Baller-installer layout, the one subfolder that is safe. You delete the folder yourself; rename it first, play for a while, then delete it.

---

## ✨ New & Improved

- **Windows Portable ZIPs:** Ready-to-run builds (slim `11 MB` or bundled with `ffmpeg.exe`) — no Python install needed.
- **`VPinballX.ini` Health Check & Fixer:** Checks `%APPDATA%\VPinballX\10.9\VPinballX.ini` (`[ScoreView]`, `[Backglass]`, and `[Topper]` rendering priorities, Windowed ScoreView, `DOFPath`, Frontend folder) and applies selected fixes with a timestamped backup — or warns if run off-cabinet / before 10.9 has been launched.
- **`DmdDevice.ini`, `B2STableSettings.xml` & PinMAME Overrides:** Auto-migrates `[ScoreView]`, `[Plugin.B2S]`, and `[Plugin.PinMAME] Cheat=1` into per-table `.ini` files (preserving existing 10.9 tweaks), and auto-fixes off-DMD-screen `DmdDevice.ini` overrides on 3-screen B2S tables (like *Diner*).
- **Frontend `(ScoreView)` Videos & Dual-Mode `.nix` Layouts:** Maps Popper's full-screen `FullDMD`/`Menu` videos to `(ScoreView)` for VPX 10.9's Mini Frontend while keeping `.nix` in-game static frames separate as `(Nixie)`.
- **3-Screen B2S, PuP FullDMD (`displays.pup`), Empty PuP Cleanup & Serum `.cROMc` Checks:** Sets `Priority.B2S = 40` on self-contained 3-screen B2S tables, sets `Priority.PUP = 40` + generates VPX 10.9 `displays.pup` DMD overlays for PuP-Pack FullDMD tables, warns on `screens.pup` `CustomPos` cycles, skips/cleans empty `PUPVideos` folders, warns on legacy Serum `.cRZ`/`.cROM` packs (10.9 requires `.cROMc`), and checks DirectOutput before you launch.
- **Smarter Incremental Re-Scans:** Highlights `NEW` / `CLEANUP` items at the top, labels untouched tables `Already Migrated`, and excludes existing 10.9 files from `Est. New Space`.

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
- **3-Screen B2S Protection:** Distinguishes self-contained 3-screen `.directb2s` tables (with `<Score Parent="DMD">` digits like *Taxi*, *FunHouse*, *BK2K*, or `virtualdmd enabled = false` like *Centaur*) from frame-only 3-screen B2S speaker panels (like *Fish Tales*, *Big Bang Bar*, *Popeye* that expect PinMAME's DMD on top). Writes per-table `Priority.B2S = 40` only on self-contained 3-screen B2S tables, leaving frame-only tables on global `Nixie`.
- **Dual-Mode Nixie `.nix` FullDMD Layouts (`--generate-nix`):**
  - Reads Popper's `Emulators.KeepDisplays` & `Games.GKeepDisplays` (e.g. screen `5` → `Menu`, skipping browsing-only `DMD` attract videos and `GKeepDisplays = NONE`), and extracts a static PNG frame from `.mp4` into `medias/(ScoreView) <Table>.png` via `tools\ffmpeg.exe`, `PATH`, or `PinUPSystem\Recordings\ffmpeg.exe`.
  - Writes `<TableName>.nix` containing **both** a 16:9 FullDMD section (static PNG + DMD cutout) and 4:1/8:1/3:1 DMD-only sections, and puts per-table windowed cutouts into `<TableName>_Popper.ini`.
  - **Direct launch** (Windowed ScoreView sized to full 3rd screen, e.g. `1920×1080`) displays the static PNG behind your DMD; **Popper launch** (`-Ini "...\VPinballX_Popper.ini"` with `[Global] ProfileName = _Popper` and Windowed 4:1 cutout) displays DMD-only over Popper's animated `KeepDisplays` video.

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
| `--migrate-dmd-positions` | Convert `VPinMAME/DmdDevice.ini` overrides into per-table `[ScoreView]` `.ini` settings (and set `Priority.B2S = 40` on self-contained 3-screen B2S tables). |
| `--force-dmd-ini` | Also merge `[ScoreView]`/`[Plugin.B2S]`/`[Plugin.PinMAME]` into already-existing 10.9 `.ini` files and refresh `.nix` layouts (preserves other 10.9 settings). |
| `--generate-nix` | Generate dual-mode `<TableName>.nix` FullDMD layouts from Popper `KeepDisplays` media (saves static PNG as `(Nixie)` via `ffmpeg`). |
| `--vpx109-ini FILE` / `--fix-vpx109-ini` | Inspect a specific `VPinballX.ini` (auto-detected on Windows) and apply recommended Tier 1 fixes with a timestamped `.bak-*` backup. |
| `--dmd-origin X,Y` | Optional DMD monitor origin override (e.g. `6400,0`) when scanning off-cabinet without `PinUpPlayer.ini`. |
| `--no-media` / `--media-only` / `--skip-menu-media` | Skip copying Popper media, sync media later into existing 10.9 folders, or skip Popper's `Menu` folder. |
| `--recursive` / `--include-ignored` | Scan subfolders under Tables, or also include tables on Popper's `IgnoreFileScan` list (`--include-tests` is the old name and still works). |
| `--empty-vpreg` / `--no-split-parents` | Write empty `user/VPReg.stg` files, or skip split-set parent ROM zips. |
| `--parked-b2s MODE` | Restore parked backglasses: `auto` (XML-sniff, default), `none`, or comma-separated suffixes. |
| `--guide` | Show every migration step and where you are (the saved status of the web page `/guide`). |
| `--vpx109-root DIR` / `--vpx109-pref-path DIR` | Single-folder install and settings folder (`[vpx109] root / pref_path` in the config). A root alone means `<root>\Settings\10.9`. |
| `--install-vpx109 ROOT` / `--vpx109-zip FILE` | Install or update VPX 10.9 from the release zip (dry run; add `--execute`). |
| `--popper-emulator manual\|auto` / `--yes` / `--restore-popper-db FILE` | Popper emulator values, or back up and add / update the emulator row; put a backup back. |
| `--check-10.8-removal` | Read-only check: is it safe to delete the 10.8 folder? |
| `--verify-all-copies` | Compare every copied file by SHA-256 (play-state files are always compared). |
| `--no-html` / `--self-test` / `--version` | Skip HTML report, run built-in tests, or print version. |

Run `python migrate_vpx109.py --help` for the full list of `--source-*` path overrides.

</details>

---

## ✅ After Migrating

This tool leaves `PUPDatabase.db`, DirectOutput, and your 10.8 install intact so you can transition gradually:

1. **Verify `VPinballX.ini` & Display / Renderer Priorities (Windowed ScoreView):** Use the migrator's built-in **`VPinballX.ini` Health Check** (or open **F12 → Display Settings** in VPX 10.9 while a B2S table is running and **Save globally**) to keep ScoreView in **Windowed** mode and set global **Renderer priorities**:
   - **ScoreView:** `Nixie = 30` · `B2S = 20` · `PUP = 10` · `Frontend = 0` *(self-contained 3-screen B2S tables like Taxi/Diner get per-table `Priority.B2S = 40`)*
   - **Backglass:** `PUP = 30` · `B2S = 20` · `Nixie = 10` · `Frontend = 0` *(prevents static Frontend images from covering live animated `.directb2s` / PUP backglasses)*
   - **Topper:** `PUP = 20` · `Nixie = 10` · `Frontend = 0`
2. **Check DirectOutput (DOF):** Point VPX 10.9's **DOF Folder (`DOFPath`)** at `C:\DirectOutput` and review any DOF Pre-Flight warnings in your migration report (`directoutputconfig` junction & `<IniFilesPath>`).
3. **Add a VPX 10.9 emulator in PinUP Popper** (step 5 of the guide shows the values or adds it for you) launching `VPinballX_BGFX64.exe -PrefPath "<settings folder>" -play "[GAMEFULLNAME]"` with **subfolder scanning** enabled (add `-Ini "<settings folder>\VPinballX_Popper.ini"` if using dual-mode `.nix` + Popper `.mp4` backgrounds), and widen your playlist SQL to include both 10.8 and 10.9 while testing.
