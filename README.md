# VPX 10.9 Cabinet Migrator (`migrate_vpx109.py`)

Migrate a legacy **Visual Pinball X (< 10.8)** and **PinUP Popper** cabinet into the modern, self-contained **per-table folder layout** introduced for **VPX 10.9** — safely, non-destructively, and with zero third-party dependencies.

## Purpose

In Visual Pinball 10.8 and earlier, every table's files were scattered across a dozen global directories (`Tables/`, `Music/`, `POV/`, `Scripts/`, `User/VPReg.stg`, `VPinMAME/roms/`, `nvram/`, `cfg/`, `altsound/`, `altcolor/`, `PUPVideos/`, and `POPMedia/`).

VPX 10.9 moves to a clean **folder-per-table** layout where each table and all of its companions live together. Migrating a 200+ table cabinet by hand is tedious and error-prone — missing split-set parent ROMs, broken `VPMAlias` entries, forgotten FlexDMD/UltraDMD asset folders, parked `.BG` backglasses, or misplaced colorizations are easy to overlook.

`migrate_vpx109.py` inspects every `.vpx` table script, your VPinMAME setup, and (optionally) your PinUP Popper database to assemble complete VPX 10.9 table folders automatically while leaving your existing 10.8 installation untouched (unless you explicitly choose `--move`). It never modifies `PUPDatabase.db` or DOF.

---

## High-Level Features

- **Zero dependencies (Python 3.9+ stdlib only):** Built-in pure-Python MS-CFB v3/v4 reader and writer reads `.vpx` scripts directly and splits `VPReg.stg` with no `pip install` or virtual environment required.
- **Local & Remote LAN Web UI (`--web` / `--lan` / `run_migrator_ui.bat`):** Launch a dark-mode browser interface on `127.0.0.1` (or pass `--lan` to control your cabinet remotely from a laptop or tablet on your home Wi-Fi, protected by a 6-digit session PIN) with **Auto-Discover**, a built-in **Cabinet Folder Browser**, Copy / Hardlink / Move and media toggles, live-progress scanning, real-time disk space estimates, per-table checkboxes to migrate any subset, remote HTML/CSV report viewing, and an interactive Post-Migration Checklist.
- **Auto-discovery & editable config (`--init`):** Automatically finds your legacy cabinet from `PUPDatabase.db` (classic `C:\PinUPSystem` or Baller Installer `C:\vPinball\PinUPSystem`), Windows drives `C:\`–`Z:\`, Windows Registry (for PinballY / PinballX / standalone installs), or a backup drive (`--scan-root`), then writes a commented `migrate_vpx109.ini` you can review and override.
- **Guided interactive terminal wizard:** Run `python migrate_vpx109.py` (or double-click `run_migrator.bat`) with no arguments to inspect detected folders, tweak any path, choose Copy / Hardlink / Move, and preview or test-migrate a single table before running the full cabinet.
- **Complete ROM migration (active + all alternates + split-set parents):**
  - Evaluates `RomSet` conditionals (`Select Case` / `If ... Then`) to identify the active ROM accurately while still copying **all** conditional and commented-out alternate ROMs so you can switch versions later.
  - Resolves split-set PinMAME parent ROMs (e.g., `tz_94ch` → `tz_92`, `mm_109c` → `mm_10`, `blkhole7` → `blckhole`) using `PinMAME -listclones`, `VPinMAME/gamelist.txt` family matching, or a prefix/size fallback.
  - Follows `VPMAlias.txt` plus any sibling `VPMAlias.*.txt` / `VPMAlias_*.txt` files automatically, generates per-table `pinmame/alias.txt`, seeds aliased NVRAM/CFG from the base ROM when needed, and copies PinMAME `samples/`.
- **Per-table `VPReg.stg` splitting:** Isolates each table's own `SaveValue`/`LoadValue` registry keys from the shared `User/VPReg.stg` into a dedicated per-table `user/VPReg.stg` (falling back to copying the shared registry if a key cannot be isolated, or writing a valid empty registry with `--empty-vpreg`).
- **Colorizations, AltSound, PuP-Packs, Music, and DMDs:**
  - Splits `altcolor/` into `serum/<rom>/` (`.cRZ`/`.cROM`) and `vni/<rom>/` (`.vni`/`.pal`), renaming `pin2dmd.*` and aliased ROM files to match the active ROM.
  - Preserves `Music/` subfolders, handles dynamic `PlayMusic` folders/prefixes (e.g. `Music/TNA/`), and ignores PuP-Pack audio references.
  - Copies both **UltraDMD** (`SetProjectFolder`) and **FlexDMD** (`.ProjectFolder =`) asset directories, external non-core `.vbs` scripts, sidecar `.ini`/`.pov`/`.directb2s`, and automatically detects & restores parked backglasses (`.directb2s.bak`, `.directb2s.disabled`, `.BG`, etc.) via XML header inspection.
- **Popper media & `.info` metadata:** Copies per-table media (matching both `.vpx` stem and Popper `GameName`, plus `(1)` multi-file suffixes) into `medias/(Type) <Table>.ext` and writes VPX 10.9 `<Table>.info` JSON files with metadata and play stats.
- **Safe transfer modes & atomic writes:** Dry-run by default. Choose `--execute` (copy), `--execute --hardlink` (save gigabytes on the same drive while still copying mutable saves), or `--execute --move` (moves single-table assets, always copies shared assets, and automatically downgrades to copy if any table failed to scan).
- **Offline HTML + CSV reports, Action vs Info separation & Post-Migration Checklist:** Writes both `migration_report.csv` and a filterable, dark-mode `migration_report.html` (with sortable per-table sizes, mode-aware disk space estimates, separate **Action Needed** vs **Info Notes** columns, and an interactive collapsible **Post-Migration Checklist** with one-click filter jump buttons) flagging encrypted `.pac` colorizations (unsupported natively in 10.9 `vni`), legacy `VPinSPA.Controller` tables, dynamic `PlayMusic` calls, and legacy per-table config overrides (`DmdDevice.ini`, `B2STableSettings.xml`, Popper `AltRunMode`/`ALTEXE`/`LaunchCustomVar`, legacy `.res` files, and Windows VPinMAME registry overrides).

---

## Video Demo

Watch a quick walkthrough of the Local Web UI, cabinet scanning, and migration workflow on YouTube:

[![VPX 10.8 to 10.9 Cabinet Migrator Demo Video](docs/video-thumbnail.jpg)](https://www.youtube.com/watch?v=UATYtVv6d40)

---

## Screenshots (Offline HTML Report)

Every dry-run and migration generates a self-contained `migration_report.html` with summary cards, instant search, category filter pills, and expandable per-table file lists:

![VPX 10.9 Migration Report Overview](docs/report-overview.png)

Expanding any table shows every planned or completed `COPY`, `LINK`, `MOVE`, and `CREATE` action:

![Expanded Per-Table Transfer Details](docs/report-details.jpg)

---

## Before & After Examples

### Before: Legacy VPX < 10.8 Global Layout

```text
C:\
├── Visual Pinball\
│   ├── Tables\
│   │   ├── Attack from Mars (Bally 1995).vpx
│   │   ├── Attack from Mars (Bally 1995).BG          <-- parked backglass (PuP active)
│   │   ├── Wizard of OZ (Original 2015).vpx
│   │   ├── Wizard of OZ (Original 2015).directb2s
│   │   └── WoZ.UltraDMD\                             <-- UltraDMD assets
│   ├── POV\
│   │   └── Attack from Mars (Bally 1995).pov
│   ├── User\
│   │   └── VPReg.stg                                 <-- one shared registry for all tables
│   └── VPinMAME\
│       ├── roms\
│       │   ├── afm_113b.zip                          <-- 326 KB split clone
│       │   └── afm_113.zip                           <-- 3.4 MB split-set parent
│       ├── nvram\afm_113b.nv
│       ├── cfg\afm_113b.cfg
│       ├── altsound\afm_113b\
│       └── altcolor\afm_113b\
│           ├── pin2dmd.pal
│           └── pin2dmd.vni
└── PinUPSystem\
    ├── PUPDatabase.db
    ├── PUPVideos\
    │   ├── afm_113b\
    │   └── woz_original\
    └── POPMedia\Visual Pinball X\
        ├── BackGlass\Attack from Mars (Bally 1995).mp4
        ├── PlayField\Attack from Mars (Bally 1995).mp4
        ├── Wheel\Attack from Mars (Bally 1995).png
        └── ...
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
    │   ├── pinmame\
    │   │   ├── roms\
    │   │   │   ├── afm_113b.zip                      <-- active ROM
    │   │   │   └── afm_113.zip                       <-- auto-detected split-set parent
    │   │   ├── nvram\afm_113b.nv
    │   │   └── cfg\afm_113b.cfg
    │   ├── altsound\afm_113b\
    │   ├── vni\afm_113b\
    │   │   ├── afm_113b.pal                          <-- renamed from pin2dmd.pal
    │   │   └── afm_113b.vni                          <-- renamed from pin2dmd.vni
    │   ├── pupvideos\afm_113b\
    │   ├── medias\
    │   │   ├── (Backglass) Attack from Mars (Bally 1995).mp4
    │   │   ├── (Playfield) Attack from Mars (Bally 1995).mp4
    │   │   ├── (Wheel) Attack from Mars (Bally 1995).png
    │   │   └── ...
    │   └── user\
    │       └── VPReg.stg                             <-- isolated per-table registry
    └── Wizard of OZ (Original 2015)\
        ├── Wizard of OZ (Original 2015).vpx
        ├── Wizard of OZ (Original 2015).directb2s
        ├── Wizard of OZ (Original 2015).info
        ├── WoZ.UltraDMD\                             <-- matched from script SetProjectFolder
        ├── pupvideos\woz_original\
        ├── medias\...
        └── user\
            └── VPReg.stg                             <-- split with only WoZ high scores
```

---

## Quick Start

### Option 1: Local / Remote LAN Web UI (Recommended — Easiest)

**Windows (No Python installation required):**
1. Download **`vpx109-migrator-*-win64-portable.zip`** from the [Releases page](https://github.com/sharkusk/vpx109-migrator/releases/latest) (bundles the official Python.org Windows embeddable runtime).
2. Extract it anywhere and double-click **`run_migrator_ui.bat`**.

**macOS / Linux / Python 3.9+ already installed:**
Download the scripts ZIP (or clone this repo) and launch from a terminal:

```bash
# Local-only (default: binds to 127.0.0.1)
python migrate_vpx109.py --web

# Control your cabinet remotely from a laptop or tablet on your home network
# (prints your cabinet's LAN URL + a 6-digit session PIN)
python migrate_vpx109.py --lan

# Optional: pre-load a backup root
python migrate_vpx109.py --web --scan-root "E:\Pinball Backup"
```

This opens a dark-mode UI in your browser where you can click **Auto-Discover**, browse folders directly on the cabinet, toggle Copy / Hardlink / Move and media options, **Scan Cabinet**, inspect Action Needed vs Info Notes, check the exact tables you want, open/download reports in your browser, and click **Migrate Selected Tables**. When running `--lan` on your cabinet, localhost needs no PIN while remote devices unlock with the 6-digit PIN shown in the cabinet console.

### Option 2: Interactive Terminal Wizard

On Windows, double-click **`run_migrator.bat`**, or run with no arguments from a terminal:

```bash
python migrate_vpx109.py
```

The wizard auto-detects your cabinet, shows item counts for every folder, lets you override any path, saves `migrate_vpx109.ini`, and offers a dry-run preview or a 1-table test before migrating everything.

### Option 3: Editable Config File (`migrate_vpx109.ini`)

```bash
# 1. Auto-discover paths and generate a commented config file
python migrate_vpx109.py --init

# (Optional: scan a backup drive or custom root instead)
python migrate_vpx109.py --init --scan-root "E:\Pinball Backup"

# 2. Review/edit migrate_vpx109.ini, then preview everything safely
python migrate_vpx109.py --dry-run

# 3. Open migration_report.html in your browser, then apply
python migrate_vpx109.py --execute
```

`migrate_vpx109.ini` is auto-loaded whenever it sits in the current folder (use `--config <path>` for another location or `--no-config` to ignore it). It also supports optional `[exclude]`, `[rom_overrides]`, and `[pup_overrides]` sections for edge-case tables. CLI flags always override values in the INI file.

### Option 4: Test a Small Subset First (`--only`)

Before migrating your entire cabinet, test 1–3 representative tables (for example, a ROM/PuP table and an Original/UltraDMD table) by repeating `--only`. Share detection still scans the whole cabinet so shared ROMs, PuP-Packs, and scripts are handled safely:

```bash
# 1. Dry-run just 3 tables and inspect migration_report.html
python migrate_vpx109.py --dry-run \
  --only "Attack from Mars (Bally 1995)" \
  --only "Medieval Madness (Williams 1997)" \
  --only "Wizard of OZ (Original 2015)"

# 2. Copy only those 3 tables into your VPX 10.9 Tables folder and test them in VPX 10.9
python migrate_vpx109.py --execute \
  --only "Attack from Mars (Bally 1995)" \
  --only "Medieval Madness (Williams 1997)" \
  --only "Wizard of OZ (Original 2015)"
```

*(Pass the exact table name without `.vpx`. You can also pick a single table interactively from the wizard.)*

### Option 5: Full Migration Transfer Modes

```bash
python migrate_vpx109.py --execute             # Copy everything (safest; leaves 10.8 untouched)
python migrate_vpx109.py --execute --hardlink  # Hardlink immutable files on the same drive to save space
python migrate_vpx109.py --execute --move      # Move single-table files; shared files are copied & kept in 10.8
```

---

## Migrating Offline from a Backup Drive

Yes — you can stage the entire VPX 10.9 `Tables` folder offline from a full cabinet backup (even on a Mac or Linux laptop) and copy the finished folder onto your pinball cabinet later. Everything the script generates (`.info`, `pinmame/alias.txt`, split `user/VPReg.stg`, `medias/`, etc.) is completely self-contained and uses no hardcoded absolute paths.

1. **Scan the backup root** (a copy of your cabinet's `C:\` containing `Visual Pinball` and `PinUPSystem`, or a Baller Installer `vPinball` folder). Windows paths inside `PUPDatabase.db` are automatically remapped under `--scan-root`:

   ```bash
   python3 migrate_vpx109.py --init \
     --scan-root "/Volumes/Backup Plus/Pinball Backup" \
     --dest-tables "/Volumes/Backup Plus/VisualPinball109/Tables"
   ```

   *(On Windows, use the backup drive path, e.g. `--scan-root "E:\Pinball Backup" --dest-tables "E:\VisualPinball109\Tables"`.)*

2. **Preview and inspect the report** (leaves the backup untouched):

   ```bash
   python3 migrate_vpx109.py --dry-run
   # Or test one table first:
   python3 migrate_vpx109.py --dry-run --only "Attack from Mars (Bally 1995)"
   ```

   Open the generated `migration_report.html` next to your destination `Tables` folder to review any warnings or missing items.

3. **Build the 10.9 folder on the backup/staging drive** using standard copy mode (`--execute`, not `--move` or `--hardlink`, so your backup stays intact and portable across drives):

   ```bash
   python3 migrate_vpx109.py --execute
   ```

4. **Copy to your pinball cabinet:** Copy the finished `VisualPinball109\Tables` folder onto your cabinet PC (e.g., `C:\VisualPinball109\Tables`), install VPX 10.9 x64, and point VPX 10.9 and PinUP Popper at that `Tables` folder. *(If staging on macOS, you can optionally remove Finder `.DS_Store` files before copying: `find /path/to/VisualPinball109/Tables -name .DS_Store -delete`.)*

---

## Common Options

| Flag | Description |
| --- | --- |
| `--web` | Launch the zero-dependency Local Web UI (`127.0.0.1`) in your browser. |
| `--lan` | Enable remote Web UI access over your local network (implies `--web`; protected by a 6-digit session PIN). |
| `--host IP` / `--port N` / `--pin CODE` | Customize the Web UI bind address, port (default `8090` with `--lan`), or session PIN. |
| `--no-browser` | Start the Web UI without automatically opening a local browser tab. |
| `--init [FILE]` | Auto-discover cabinet paths and write an editable INI config (default `migrate_vpx109.ini`). |
| `--scan-root DIR` | Scan a specific backup folder or drive root during `--init`, `--interactive`, or `--web`. |
| `--config FILE` / `--no-config` | Load a specific INI file or ignore `./migrate_vpx109.ini`. |
| `--interactive` | Launch the guided interactive terminal wizard. |
| `--dry-run` / `--execute` | Preview only (default) vs apply transfers. |
| `--hardlink` / `--move` | Hardlink immutable assets on the same volume, or move single-table assets (shared files stay copied in 10.8). |
| `--only "Table Name"` | Apply to one table (repeatable). Share detection still scans the full cabinet. |
| `--recursive` | Also scan subfolders under `--source-tables` for `.vpx` files. |
| `--empty-vpreg` | Write an empty `user/VPReg.stg` in every table instead of splitting/copying `User/VPReg.stg`. |
| `--no-split-parents` | Skip copying split-set parent ROM zips. |
| `--parked-b2s MODE` | Restore parked backglasses as `.directb2s`: `auto` (default, XML-sniffs any parked backglass like `.directb2s.bak`, `.directb2s.disabled`, `.BG`), `none` to disable, or comma-separated extensions. |
| `--include-tests` | Also migrate tables listed in Popper's `IgnoreFileScan`. |
| `--no-media` | Skip copying Popper media into each table's `medias/` folder (useful if Popper will keep reading your existing `POPMedia` folder). |
| `--media-only` | Sync only Popper media into already-migrated folders under `--dest-tables` (fast; works even if you originally used `--move` or `--no-media`). |
| `--skip-menu-media` | Skip Popper's `Menu` folder instead of copying per-table `(Menu)` media. |
| `--no-html` | Skip generating `migration_report.html` (write CSV only). |
| `--self-test` | Run built-in parser, CFB reader/writer, config, and planning checks. |
| `--version` | Print the migrator version and exit. |

Any `--source-*` flag overrides both the INI file and Popper DB. Setting `--source-vpx` or `--source-vpinmame` carries unset child folders along with it. Run `python migrate_vpx109.py --help` for the full list of path overrides.

## After Migrating (PinUP Popper Notes)

This tool intentionally leaves `PUPDatabase.db` untouched so your 10.8 cabinet stays playable during the transition:

1. Install VPX 10.9 x64 alongside your 10.8 install and run `VPinballX_BGFX64.exe` once to set your Tables folder and display layout (`ScreenRes.txt` is not used by 10.9).
2. Add a new **VPX 10.9** emulator in PinUP Popper launching `VPinballX_BGFX64.exe -play "[GAMEFULLNAME]"` with **subfolder scanning** enabled. You can point its media directory (`DirMedia`) straight at your existing `POPMedia\Visual Pinball X` folder to avoid duplicate media (and pass `--no-media`, or use `--hardlink` on the same drive if you also want self-contained `medias/` folders for VPX 10.9's built-in browser). If you migrate with `--no-media` today and want `medias/` later, run `python migrate_vpx109.py --media-only --execute` (works even after `--move`).
3. Test individual tables directly in VPX 10.9 first, review any warnings in `migration_report.html` (such as `.pac` colorizations or `B2STableSettings.xml` overrides), and widen your Popper playlist SQL to include both emulators while transitioning.
