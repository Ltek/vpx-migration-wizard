<h1 align="center">VPX Migration Wizard</h1>

<p align="center">
  <img src="docs/logo.png" alt="Visual Pinball Migration Wizard" width="260">
</p>

<p align="center">
  <strong>Move your Visual Pinball X 10.8 vPin to VPX 10.9, in a few mins, without breaking 10.8</strong><br>
  A browser wizard for Windows vPins (cabinet or desktop): install 10.9, migrate every table, set up **both front-ends** (VPX 10.9's own, and PinUP Popper if you use it), test every table, and know when 10.8 can go.
</p>

<p align="center">
  <a href="https://github.com/Ltek/vpx-migration-wizard/raw/release-files/vpx-migration-wizard-latest.zip"><strong>⬇️ Download the Windows portable ZIP</strong></a>
  · no Python needed · <a href="https://github.com/Ltek/vpx-migration-wizard/tree/release-files">all files</a>
</p>

<p align="center">
  <a href="docs/screenshots/wizard-overview.jpg"><img src="docs/screenshots/wizard-overview.jpg" width="100%" alt="The wizard: the 9 steps across the top, each with its Done, To do or MORE chip, and step 1 with the folders it found"></a>
</p>

---

### ✨ Highlights

- 🧭 **A 9-step wizard** across the top of the page: each step says what to do, ticks itself off when it's done, and remembers where you are for the days or weeks the move takes
- 🖥️ **Both front-ends, migrated and configured for you**: **VPX 10.9's own front-end** (every table in its own folder with its media, your Tables folder listed in `VPinballX.ini`, the backglass, DMD and topper windows placed on your monitors) and **PinUP Popper, if it is installed** (the 10.9 emulator added with the right launch script and paths, and your tables moved to it). No Popper? One tick skips its step
- 🛡️ **10.8 keeps working** the whole time: nothing in 10.8 is moved or changed, and Popper can launch both versions
- 📦 **Installs VPX 10.9 for you** from the official release ZIP (downloads it from GitHub and checks its SHA-256)
- 🩺 **Health Check** for your screen setup (1 to 4 screens, real DMD or not): places the backglass, DMD and topper windows on the right monitors, with fixes marked Recommended, Optional or Not needed, and a clean-up of old settings
- 🎞️ **FullDMD videos under the DMD, as in 10.8**: for tables with a PuP pack (the PuP plugin) and, through the [MediaLoop](https://github.com/Ltek/vpx-medialoop) plugin, for every other table with Popper FullDMD media. It installs MediaLoop for you and keeps any DMD position you set by hand
- 🟦 **ScoreView and DMD review**: finds `.nix` layouts VPX 10.9 would ignore and B2S DMDs that would be squeezed, repairs them after a backup, and shows what happened to every `DmdDevice.ini` position from 10.8 (exportable as CSV or HTML)
- 🎰 **Migrates every table into its own folder** the 10.9 way: ROMs, saves, high scores, backglass, PuP packs, colorization, DMD positions and Popper media
- 🔗 **Hardlinks** when 10.8 and 10.9 are on one NTFS drive: 176 tables take almost no extra space
- 🕹️ **PinUP Popper** step (only if you use Popper): the 10.9 emulator added for you after a backup, and the tables you tick moved to it with their media, playlists and play counts (no rescan, no duplicates). Tables with an Alt Launch EXE stay on 10.8, and the step shows **MORE** while tables are left to move
- ✅ **Test checklist** for every table: played in 10.9, Pass / Fail, problem boxes with hints, notes, VPX 10.9's own audit, and every audit log in one ZIP for an AI to analyze
- 🧹 **Ready to remove 10.8?** A read-only check that says what still depends on 10.8 and what is safe to delete

---

## 📚 Table of Contents

- [Screenshots](#-screenshots)
- [Quick install (5 minutes)](#-quick-install-5-minutes)
- [The 9 steps](#-the-9-steps)
- [It handles the hard parts](#-it-handles-the-hard-parts)
- [What you need](#-what-you-need)
- [Install layouts](#-install-layouts) and [hardlinks](#-hardlinks-what-to-know)
- [Testing in 10.9 and the audit](#-testing-in-109-and-the-audit)
- [Ready to remove 10.8?](#-ready-to-remove-108)
- [Running it from another PC](#-running-it-from-another-pc)
- [Reports](#-reports)
- [Command line](#-command-line)
- [Notes](#-notes)
- [Credits](#credits)

---

## 📸 Screenshots

The screenshots below show a made-up 12-table vPin.

<table>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="docs/screenshots/01-find-the-vpin.png"><img src="docs/screenshots/01-find-the-vpin.png" width="100%" alt="Step 1: where the wizard runs and the 10.8 folders it found by itself"></a><br><sub>Step 1: where the wizard runs and the 10.8 folders it found by itself</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="docs/screenshots/03-choose-layout.png"><img src="docs/screenshots/03-choose-layout.png" width="100%" alt="Step 3: Default or Unified layout, with the folder checked"></a><br><sub>Step 3: Default or Unified layout, with the folder checked</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="docs/screenshots/05-scan-results.png"><img src="docs/screenshots/05-scan-results.png" width="100%" alt="Step 5: scan results, one row per table, with what each one needs"></a><br><sub>Step 5: scan results, one row per table, with what each one needs</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="docs/screenshots/05-migrate-tables.png"><img src="docs/screenshots/05-migrate-tables.png" width="100%" alt="Step 5: after migrating, each table's notes: fixed by the app, or to check yourself"></a><br><sub>Step 5: after migrating, each table's notes: fixed by the app, or to check yourself</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="docs/screenshots/06-health-check.png"><img src="docs/screenshots/06-health-check.png" width="100%" alt="Step 6: Health Check: your screens (locked once set), ScoreView layouts and DMD positions"></a><br><sub>Step 6: Health Check: your screens (locked once set), ScoreView layouts and DMD positions</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="docs/screenshots/07-pinup-popper.png"><img src="docs/screenshots/07-pinup-popper.png" width="100%" alt="Step 7: PinUP Popper: tables moved to the 10.9 emulator, with MORE while some are left"></a><br><sub>Step 7: PinUP Popper: tables moved to the 10.9 emulator, with MORE while some are left</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="docs/screenshots/08-test-in-10.9.png"><img src="docs/screenshots/08-test-in-10.9.png" width="100%" alt="Step 8: Pass / Fail per table, problem boxes, and the audit sorted by what to check"></a><br><sub>Step 8: Pass / Fail per table, problem boxes, and the audit sorted by what to check</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="docs/screenshots/09-ready-to-remove.png"><img src="docs/screenshots/09-ready-to-remove.png" width="100%" alt="Step 9: the read-only check of what still depends on 10.8"></a><br><sub>Step 9: the read-only check of what still depends on 10.8</sub>
    </td>
  </tr>
</table>

---

## 🚀 Quick install (5 minutes)

1. **Make a full backup** of the vPin.
2. Download the [Windows portable ZIP](https://github.com/Ltek/vpx-migration-wizard/raw/release-files/vpx-migration-wizard-latest.zip) (always the newest build; every file is on the
   [release-files branch](https://github.com/Ltek/vpx-migration-wizard/tree/release-files)). It carries the official
   signed Python.org runtime, so nothing else has to be installed.
3. Extract it anywhere on the vPin (for example `C:\vPinball\vpxwiz`) and double-click **`run_wizard.bat`**. It runs
   without a window (messages go to `vpxwiz.log`); **Stop server** in the browser stops it. `run_wizard_console.bat`
   runs it in a window, to troubleshoot.
4. The wizard opens in your browser and finds your 10.8, VPinMAME and Popper folders by itself. Work through the
   steps from left to right.

Most of it is hands-off:

- **Your vPin** is found from Popper's `PUPDatabase.db`, the Windows registry and your drives.
- **Each step ticks itself off** when the wizard can see it's done. Anything you did another way can be marked done
  by hand, with a note.
- **Progress is saved** next to the wizard and in `%APPDATA%\VPinballX\VPX Migration Wizard`, so you can stop and
  carry on another day.
- **It stops by itself** when you close the browser page (unless a migration, install or audit is still running).
- **Updates:** *Check for wizard update* at the top downloads the newest build and, on Windows, installs it and restarts the wizard (the replaced files are kept in `_previous`).

---

## 🧭 The 9 steps

| # | Step | What it does |
|---|---|---|
| 1 | **Find the vPin** | Where the wizard runs (on the vPin, a remote PC, or a backup copy) and the 10.8 folders it found. No Popper? Tick one box and its folders are skipped. |
| 2 | **Before you start** | Backup reminder; checks that VPX and Popper are closed. |
| 3 | **Choose your layout** | **Default** (VPX's own) or **Unified** (program, settings and tables under one folder). |
| 4 | **Install VPX 10.9** | Unpacks the release ZIP into your layout; can download it from GitHub and checks its SHA-256. |
| 5 | **Migrate tables** | Scans every 10.8 table, shows what each needs, and migrates them (Hardlink, Copy or Move). |
| 6 | **Health Check** | Reads your screens from Windows (and from Popper, if installed), places the windows for VPX 10.9's own front-end and for Popper, checks `VPinballX.ini` for that setup and fixes it (with a backup), and reviews the ScoreView layouts and DMD positions. |
| 7 | **PinUP Popper** | Only if you use Popper (skipped with one tick if you don't). Everything Popper: checks that Popper can see VPX 10.9's keys, adds the 10.9 emulator and checks every path in it, moves the tables you tick to it, with their media, playlists and play counts, and adds the tables in 10.9 that Popper has no game for. |
| 8 | **Table Audit & Testing** | The checklist for each table, the after-migration checklist, the audit, and the audit report grouped by cause. |
| 9 | **Ready to remove 10.8?** | The read-only check of what still depends on 10.8. |

Each step shows **Done** (green), **To do** (yellow), **MORE** (yellow: done, with more that can be done) or **Needs review** (amber: it was done, and something changed since,
for example a folder moved). The **To do** list at the top of each step says what is left and what to decide.
"Your choices so far" under the steps shows the folders and choices you've made, and **Next up** names the next thing
to do; **Go there** opens that step at the right place.

If some tables are migrated and others aren't, a yellow notice at the top of every page says how many, and step 5
lists each missing table with the reason. A table you don't want in 10.9 can be **left out**.
**Export scan results** saves one JSON file with the reason for every table (hidden by Popper, a similar folder name, a failed scan, ...), the scan's findings and your options, to send to whoever helps you.

---

## 🔧 It handles the hard parts

- **ROMs:** finds the ROM each table really uses (including `Select Case` / `If` choices in the script), copies the
  others it mentions too, and adds split-set parent ROMs (`tz_94ch` needs `tz_92`).
- **Saves and high scores:** `nvram`, `cfg`, aliases (`VPMAlias.txt`), and each table's own part of 10.8's shared
  `VPReg.stg`, split into the table's own file.
- **Backglasses:** restores parked backglasses (`.directb2s.bak`, `.BG`, ...) and spots self-contained 3-screen B2S
  tables.
- **PuP packs, colorization and sound:** PuP packs (with `displays.pup` for FullDMD packs), Serum and VNI
  colorization (warns about old `.cRZ` / `.cROM` that 10.9 can't use), AltSound, music, UltraDMD and FlexDMD folders.
- **DMD positions:** carries your 10.8 `DmdDevice.ini` positions over into each table's 10.9 settings, and the Health
  Check lists each table's result and the reason when one was not carried over.
- **Favorites, ratings and playlists:** with Popper, each table's `.info` gets your favorites, ratings, your own playlists
  (as tags), notes and Virtual Pinball Spreadsheet id for VPX 10.9's own front-end. An `.info` that is already there is
  only completed.
- **Popper media:** kept working for both Popper and VPX 10.9's own frontend. Move never moves Popper media or PuP
  packs.
- **Tables Popper hides** (its `IgnoreFileScan` list) are migrated too, unless you choose otherwise.
- **Notes per table** say what you must do yourself (**USER ACTION NEEDED**, red) and what the wizard already fixed
  (**FIXED BY APP**, green). A missing backglass is only reported when the table has no PuP pack either.
- **Settings clean-up:** removes settings written twice or no longer used by VPX 10.9, and fixes folders in
  `VPinballX.ini` that point to the wrong place.
- **DirectOutput (DOF):** checks the DOF folder and config before you play.
- **Migrate again any time:** tables already in 10.9 are recognised, and only new files are copied.

---

## 🧩 What you need

| Part | Used for |
|---|---|
| A **Windows** vPin (cabinet or desktop) with **VPX 10.8** (or older) | the tables to migrate |
| The **VPX 10.9** release ZIP (`VPinballX-10.9.*-windows-x64-Release.zip`, BGFX x64) | step 4 can download it for you |
| optional: **PinUP Popper** | the PinUP Popper step, Popper media, and the tables Popper hides. Without Popper, VPX 10.9's own front-end is migrated and configured the same way |
| optional: **DirectOutput** | checked, never changed |
| Space on the drive | almost none with Hardlink; a second copy of every table with Copy |

On macOS or Linux (for example working from a backup drive), run it with Python 3.9 or newer:
`python3 migrate_vpx109.py --web`. It needs nothing outside Python's standard library.

---

## 📦 Install layouts

VPX 10.9 for Windows is a ZIP, not an installer. Step 3 asks which layout you want and suggests folders from what
it finds. Any folder works; a different drive just means Copy instead of Hardlink.

- **Default:** VPX's own layout. The program in a folder of its own, settings in `%APPDATA%\VPinballX\10.9`, tables
  in a folder you pick.
- **Unified:** everything under one folder, started with `-PrefPath`. One folder to back up. Every table still gets
  its own folder, so this is not the old shared layout VPX discourages.

```
C:\vPinball\VPinballX\
├── VPinballX_BGFX64.exe, *.dll, plugins\, ...   (the release ZIP, unchanged)
├── VPinballX.cmd                                (starts VPX with -PrefPath)
├── Settings\10.9\VPinballX.ini
├── Tables\<Table>\...                           (one folder per table)
├── Audit\<Table>.log                            (audit logs)
└── _previous\<version>\                         (program files replaced by the last update)
```

- **Updating 10.9** works the same way: the old program files go to `_previous\<version>\`. Settings and tables are
  never touched.
- **Never put a `VPinballX.ini` next to the exe.** VPX then uses one shared folder for every table. The Health Check
  warns if one is there.

---

## 🔗 Hardlinks: what to know

Step 7's **Migration type** is Hardlink, Copy or Move.

- **Hardlinks break nothing.** While both versions are installed, the table, script, backglass, ROMs, PuP videos,
  music and Popper media are one file with a name in each version.
- **Editing a shared file changes it for 10.8 too**, and the change may not work there (for example a script edited
  for 10.9). Saving a table from VPX 10.9, or replacing a file with a new download, gives 10.9 its own copy.
- **Files VPX changes are always separate copies:** table settings, high scores, `nvram`, `cfg`, `.ini`, `.nix`,
  `.info`.
- Deleting a file through either name only removes that name.
- **A new version of a table in the 10.8 folder** breaks the link for that file: 10.9 keeps the old one. Step 5's **Update changed tables** lists such tables after a scan and links the new file again (Copy mode copies it). A file saved later in 10.9 is left alone.
- Backup tools that don't know hardlinks store linked files twice.
- Hardlinks need both folders on one NTFS drive.

**Copy** keeps 10.8 completely untouched and uses the most space. **Move** moves files only one table uses; shared
files, Popper media and PuP packs are copied.

---

## ✅ Testing in 10.9 and the audit

Step 8 has one row per migrated table:

- **Played in 10.9**, read from what VPX 10.9 writes after a game.
- **Pass / Fail**, problem boxes (won't load, ROM, DMD, backglass, PuP pack, colorization, sound, DOF, controls,
  graphics, high scores, Popper launch, other), each with a hint on where to look, and a note.
- Filters by result, problem, audit result and notes, and a **CSV export** of the list.
- The **after-migration checklist** (screen priorities, DOF, Popper) for your vPin.

**Audit** runs VPX 10.9's own `-Audit` on a table without playing it, in a separate settings folder, and shows the
errors and warnings it finds in scripts, sounds and settings. It can't see ROM, backglass, PuP, DOF or screen
problems: those need a real game. Audit one table first, then all of them. New tables can be audited automatically
after each migration.

**Download audit logs (ZIP)** puts every table's log, a `summary.csv` (status, errors, warnings, your result and the
findings per table) and a `README.txt` explaining the files into one ZIP. Upload it to an AI and ask it to group the
problems and suggest fixes.

---

## 🧹 Ready to remove 10.8?

Step 9 (or `python migrate_vpx109.py --check-10.8-removal`) only reads. It sorts every file in the 10.8 folders into
**linked** (also in 10.9, deleting loses nothing), **copied** and **only in 10.8**, lists tables not migrated yet, and
finds what still points into 10.8: `VPinballX.ini`, table settings, Popper emulators and DirectOutput. It also lists
what must **not** be deleted with it (`PinUPSystem`, `POPMedia`, `PUPVideos`, `DirectOutput`).

You delete the folder yourself: rename it first, play for a while, then delete it.

---

## 🌐 Running it from another PC

- **Control the vPin from a laptop or tablet:** start it on the vPin with `--lan` and open the address it
  shows. Other devices need the 6-digit PIN it prints.
- **Work on a mapped drive or a backup copy:** choose that in step 1. The wizard can then scan, report and stage tables
  (with Copy). The steps that change the vPin (install, `VPinballX.ini` fixes, Popper, audit) are switched off:
  do those on the vPin, or mark them done.

---

## 📄 Reports

Step 5 downloads the scan as an **HTML** or **CSV** report matching the table on the page: every table, its notes, and
every file it copies, links or creates. Step 6 exports the ScoreView and DMD report, and step 8 the audit report and
the table checklist.

[![Video demo of the original migrator](docs/video-thumbnail.jpg)](https://www.youtube.com/watch?v=UATYtVv6d40)

---

## 🛠️ Command line

Everything the wizard does is also on the command line (run `python migrate_vpx109.py --help` for all flags):

```bash
python migrate_vpx109.py --web            # the wizard in the browser (run_wizard.bat does this)
python migrate_vpx109.py --lan            # the same, reachable from other devices (PIN protected)
python migrate_vpx109.py --guide          # the steps and where you are, as text
python migrate_vpx109.py --init           # find the vPin and write migrate_vpx109.ini
python migrate_vpx109.py --dry-run        # preview the migration and write the reports
python migrate_vpx109.py --execute --hardlink           # migrate (or --move, or neither for Copy)
python migrate_vpx109.py --execute --only "Attack from Mars (Bally 1995)"   # just one table
python migrate_vpx109.py --install-vpx109 C:\vPinball\VPinballX --vpx109-zip <zip>   # add --execute
python migrate_vpx109.py --check-10.8-removal
```

<details>
<summary><strong>More flags</strong></summary>

| Flag | What it does |
|---|---|
| `--keep-running` | Don't stop when the browser page closes. |
| `--host IP` / `--port N` / `--pin CODE` / `--no-browser` | Web address, port, PIN, and whether to open the browser. |
| `--scan-root DIR` | Find the vPin on a backup drive or a mapped drive. |
| `--config FILE` / `--no-config` | Use another config file, or none. |
| `--migrate-dmd-positions` / `--force-dmd-ini` | Carry DMD positions over (the wizard's default); also into tables already in 10.9. |
| `--generate-nix` | Make Nixie DMD layouts (`.nix`) from Popper's DMD media (videos need ffmpeg). |
| `--no-media` / `--media-only` / `--skip-menu-media` | Skip Popper media, copy only media, or skip Popper's menu media. |
| `--recursive` / `--include-ignored` | Scan subfolders of Tables; include the tables Popper hides. |
| `--empty-vpreg` / `--no-split-parents` | Start high scores fresh; skip parent ROM zips. |
| `--vpx109-ini FILE` / `--fix-vpx109-ini` | Check a `VPinballX.ini` and apply the recommended fixes (with a backup). |
| `--popper-emulator manual\|auto` / `--restore-popper-db FILE` | Show the Popper values or add the emulator; put a database backup back. |
| `--verify-all-copies` | Compare every copied file by SHA-256. |
| `--self-test` / `--version` | Run the built-in tests; print the version. |

</details>

---

## 📝 Notes

- **Safe by default:** scanning only reads, nothing is written until you migrate, and 10.8, DirectOutput and (unless
  you let step 7 do it) `PUPDatabase.db` are never changed. `VPinballX.ini` and Popper's database get a backup before every change.
- **Close VPX and Popper** before installing, changing settings, the Popper step or the audit. The wizard checks.
- **Not verified on every vPin yet:** the audit's timing per table, and the Popper emulator update and the table move
  against every Popper version. Move one table first and launch it from Popper. Do not run Popper's **Scan for new
  games** on the 10.9 emulator after moving tables: they are already in it, and a scan adds them a second time.
- VPX 10.9 creates `%APPDATA%\VPinballX\10.9` at every start, even with `-PrefPath`. That's harmless.

## Credits

<a href="https://github.com/Ltek"><img src="docs/ltek-logo.png" alt="LTek" width="72" align="left" style="margin-right:12px"></a>

**VPX Migration Wizard** is written and maintained by **[LTek](https://github.com/Ltek)**: the guided wizard, the
install of VPX 10.9, the Health Check, the PinUP Popper step, the table audit and testing, the Ready to remove 10.8
check, and the [VPX MediaLoop](https://github.com/Ltek/vpx-medialoop) plugin.
<br clear="left">

The scanner, the per-table migration, the reports and the command line are
[sharkusk/vpx109-migrator](https://github.com/sharkusk/vpx109-migrator) (MIT), whose history is kept here.

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.
