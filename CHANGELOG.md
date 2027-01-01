# Changelog

VPX Migration Wizard by [LTek](https://github.com/Ltek), built on [sharkusk/vpx109-migrator](https://github.com/sharkusk/vpx109-migrator) (MIT).

## v2027.01.01.109

- **The `.nix` check knows VPX's newer DMD styles.** `Style: Auto` (the default) and `Style: Colorized` on a DMD were
  reported as a file VPX drops. VPX 10.9 reads both since build 7447 (commit ed18c2d4d, 2026-12-19). A Screen still
  takes only `LCD` or `CRT`.

## v2026.12.31.108

- **Free-space check before migrating.** The Scan results show how much room the destination drive has next to the space the ticked tables need (the whole size when 10.8 and 10.9 are on different drives, since a link cannot cross drives). Short of space: a red line, and Migrate asks first (the wizard also refuses to start unless you confirm). Less than 256 MB left afterwards: a yellow line. With Hardlink the need is small.
- **Long paths and locked files.** A path of 260 characters or more is now copied with Windows' extended-length form, so the copy no longer stops part-way with a raw Windows error. (Such tables still start unticked, with a note: VPX and Popper may not open files that deep unless Windows long paths are on.) A file that antivirus or the indexer holds for a moment is tried again, five times with short pauses, before the error is shown.
- **Popper database backups in one folder.** Backups of `PUPDatabase.db` go to `_vpx109_db_backups` next to it, not beside it. No new backup is made while the newest one is identical to the database, the 10 newest are kept plus the newest of each of the last 14 days, and backups an older wizard left beside the database are moved there. The restore box takes a file from that folder.
- **Tables added to Popper show their media.** A game added by **Add tables to Popper** now gets an empty (not missing) `MediaSearch`, a `DateFileUpdated` and a `GamesStats` row, which Popper's Media Manager needs to show the media it downloads for the game.
- `vpx109_fsops.py`, `vpx109_space.py` and `vpx109_dbbackup.py` are in the packaging lists of `tools/package.sh` and `tools/package.ps1`.

## v2026.12.31.107

- **The count of migrated tables no longer passes the total** ("188 of 173 tables migrated"). It counted every folder in the 10.9 Tables folder, including the tables that were never in 10.8 (VPMU, VR and others). It now counts only the 10.8 tables that have a folder in 10.9.
- **Step 5 is shorter to read.** The scan statistics and the scan buttons are at the top of the page, with the buttons under the four boxes and the **Migrate** button under them. **Advanced Options** sits under the buttons, indented, with no border of its own. Every other section is closed until you open it, and its header shows its numbers: Migration type (the mode), Not migrated yet, Update changed tables, DMD positions to migrate again, FullDMD media to set up, Found in the 10.8 Tables folder, and the **Tables** list. Clicking one of the four boxes opens the Tables list filtered to those tables. Which sections are open is remembered.

## v2026.12.31.106

- **Add tables to Popper (step 7).** A new part under "Set Tables to launch with 10.9" looks in the 10.9 Tables folder for tables Popper has no game for, and adds the ones you tick to the **Visual Pinball X 10.9** emulator. The game's name is the file name and its ROM is the one the scan found (empty if none). A table Popper already has under the 10.8 emulator is not added again (move it instead), and one whose name another 10.9 game uses is listed with the reason. Nothing is added unless the emulator's Games Folder is your 10.9 Tables folder. Popper must be closed; a backup of `PUPDatabase.db` is made first, the write is one transaction that is checked afterwards, and the backup is put back on any problem.
- `vpx109_popper_add.py` is in the packaging lists of `tools/package.sh` and `tools/package.ps1`.

## v2026.12.31.105

- **Step 5's scan results are easier to read.** The scan buttons (Scan again, Clear the scan, Export scan results, HTML report, CSV report) are together at the top of **Scan results**. The seven count cards are replaced by four boxes you can click to filter the list: **Not in 10.9 yet**, **In 10.9, files to add**, **Up to date** and **Needs you** (user action, missing ROM, errors). The Migrate button and the number of ticked tables stay in a bar at the bottom of the results while you scroll.
- **"Not migrated" no longer counts tables that are already in 10.9.** A table that is in 10.9 but still has files the scan wants to add (for example the `.info` with favorites and ratings, or a settings file) is now **In 10.9, files to add**, and its row says "N files to add" instead of "+N new". These tables start **unticked**: click **Tick all that need files** (or tick some) and Migrate to add only the missing files. Tables not in 10.9 yet are still ticked by default.

## v2026.12.31.104

- **Export scan results (step 5).** One JSON file with every table in the 10.8 folder and the reason it counts as migrated or not: left out by hand, a duplicate name, hidden by Popper's IgnoreFileScan list, the scan failed, copying failed, a 10.9 folder with a similar name exists (name mismatch), a 10.9 folder without a `.vpx`, not ticked, not in the scan, or not scanned yet. It also holds each scanned table's warnings, missing files and transfer counts, the 10.9 folders that match no 10.8 table, the scan notes, your mode and options, the tables **Update changed tables** would change, free disk space on both drives, and each step's status. No file contents are read; the paths are those the pages show. Works before a scan too, with less detail.
- `vpx109_diag.py` is in the packaging lists of `tools/package.sh` and `tools/package.ps1`.

## v2026.12.31.103

- **Update changed tables (step 5).** A new version of a table put in the 10.8 folder after it was migrated used to stay unseen: with Hardlink the 10.9 name kept the old file, and a complete table is skipped by the migration. After a scan, step 5 now lists the migrated tables with files that are newer or different in 10.8 and replaces only those files in 10.9, with a new hardlink (Hardlink mode, no extra space) or a copy (Copy mode). Identical separate copies are linked again in Hardlink mode to free space. A file saved later in 10.9 than in 10.8 is left alone and listed. Settings, high scores, `nvram`, `.ini`, `.info` and `.nix` are never touched. Each file is written under a temporary name first, so a failure keeps the old one.
- The Health Check (step 6) shows a notice, with a link to step 5, when tables changed in 10.8 since they were migrated.
- `vpx109_refresh.py` is in the packaging lists of `tools/package.sh` and `tools/package.ps1`.

## v2026.12.30.102

- **The wizard no longer fails on Windows set to some regional settings.** The running-program check read `tasklist`'s output as UTF-8, but `tasklist` writes in the console's code page, and in many locales its memory column holds a non-breaking space that is not valid UTF-8. The page then stayed empty and the console showed `UnicodeDecodeError`. The output is now decoded safely, and the other helper programs the wizard starts are read the same way.
- Two sample paths in the page's text no longer cause a Python `SyntaxWarning` at start.

## v2026.12.29.101

- **Favorites, ratings and playlists come over to VPX 10.9's own front-end.** Each table's `.info` now also gets, from PinUP Popper: your favorites, your ratings (Popper's 1 to 5 stars become 2 to 10), your own playlists as tags (automatic lists such as "Just Added" are left out), Popper's notes as the description, and the Virtual Pinball Spreadsheet id.
- **An `.info` that is already there is completed, never overwritten.** Tables you have already migrated show these as something left to add: scan and migrate them again. Whatever you set in VPX stays.

## v2026.12.27.100

- **A table's FullDMD no longer stays on the wrong monitor.** When a 10.8 `DmdDevice.ini` position sat on the backglass monitor, the migration wrote that monitor into the table's `.ini`, and the DMD & FullDMD repair then widened the window there to your DMD screen's size, leaving the video and DMD on the backglass. The repair now lists such a table and puts it back on your DMD screen. A backglass you moved onto the DMD screen on purpose is left alone. **If you have already run the repair, open the Health Check (step 6) and apply it again.**

## v2026.12.27.99

- **No more flashing command windows on Windows.** The wizard runs without a console, so each helper program it started (`tasklist` for the running-program checks, `vpxtool` per table, VPX's `-listclones` and `-Audit`, the folder picker, the shortcut step) opened its own black window for a moment. They now start hidden. A self-test fails if a new helper call is added without this.

## v2026.12.26.98

- **The table scan no longer runs by itself when the wizard starts.** A first start on a large library could leave the page stuck on "Failed to fetch" while the scan ran. The scan is now off by default. Press **Scan tables** when you want it, or tick **Scan when the wizard starts** to bring the automatic scan back (the choice is remembered).

## v2026.12.24.97

- **The portable and scripts ZIPs carry every module.** The packaging scripts list the modules by name, and `vpx109_recheck.py` (the path check, since .94) was not in the list, so a ZIP built from .94 to .96 would have failed to start. Both `tools/package.sh` and `tools/package.ps1` now include it and stop with a clear message when a `vpx109_*.py` file is missing from the list.

## v2026.12.24.96

- **Done sections fold.** A section that is Done (such as **DMD positions from dmddevice.ini (10.8)**, **Place the windows**, the DMD & FullDMD and ScoreView sections) now shows its heading, the Done chip and its headline line, and keeps the lists, tables and buttons under **Show details**. A section with anything to do, a notice, or a lock stays as it was. The wizard remembers which ones you opened until the page is reloaded.

## v2026.12.24.95

- **The path check runs by itself, lightly.** On every refresh the wizard now does the cheap, read-only part of the path recheck (the saved install folder, another VPX 10.9 copy, the Tables folder, `VPinballX.cmd`, the 10.8 folders). When something is off, the **Current status** bar shows **Paths: N to look at** with a **Show** button that opens Step 3 with the list. Popper's database, network shares, drives and free space are still only checked by the **Recheck all drive paths and path settings** button.
- **Step 3 stays short:** the list is one folded line, "Path check: N things to look at", open when something needs a look.
- Findings are written to the history log once, and again when they clear.

## v2026.12.24.94

- **Step 3: Recheck all drive paths and path settings.** A button at the top of Step 3, there even while the layout is locked. It only reads, then lists what no longer fits, one item each, and every item has its own button (and **Keep it as it is**):
  - **Another VPX 10.9 in another folder** (for example the saved folder is `C:\vPinball` but the tables, settings and a second copy are in `C:\vPinball\VPinballX`): shows each copy's build, table folders and settings file, with **Use <folder>**.
  - **A Unified Tables folder that is not `<install folder>\Tables`**, with the same fix when the tables sit under another copy.
  - **`VPinballX.cmd` missing or pointing elsewhere** in the install folder: **Write VPinballX.cmd** (a launcher you wrote yourself is left alone).
  - **The 10.8 folders and Popper's database** (drive letters change after a remount), the drive of the 10.8 and 10.9 tables, and the free space.
  - **Popper's 10.9 emulator** against the layout (the launch script's program and `-PrefPath`, Launch EXE Folder, Games Folder): **Review the Popper fix** shows the before and after, and changes the database (backup first) only when you confirm.
- Checks run on the vPin only; from a remote or backup run the button says so.

## v2026.12.24.93

- **Step 3 says where VPX goes, and can create the folder.** The **Top-level folder** field is now **Path to install Visual Pinball into** (the Default layout's **Program folder** too). Under it, a **Create a new folder in this path** checkbox opens **Name of the folder to create** (the suggestion is `VPinballX`). A line under the fields states the result: "Visual Pinball 10.9 will be installed in `C:\vPinball\VPinballX` (the wizard creates this folder)." With the box off, VPX goes into the path itself. A layout saved earlier shows its saved folder as the path with the box off, so nothing changes for it.

## v2026.12.23.92

- **Positions set by hand are explained, and can be put back.** The **Positions set by hand** part (PuP and MediaLoop sections) now says plainly that these are kept and that there is nothing to do, and to leave them unless one is wrong on screen. Its button is now **Replace ticked with the 10.8 position**, and it asks again, naming the tables.
- **New: Put back the position set by hand.** When a position set by hand was replaced with the 10.8 one (by that button, or by an earlier build), the wizard finds it in the table's `vpxwiz-backup` and offers it back, ticked, in yellow; the section counts it as to do and the history log records it.
- Backups made in the same second no longer replace each other (`-2`, `-3` ... are added).

## v2026.12.23.91

- **MediaLoop's version is read from the DLL VPX loads**, not only from `plugin.cfg`. A copy whose DLL is not the version its `plugin.cfg` says is shown in red in the status bar (**Reinstall MediaLoop**), and counts as needing an update.
- **Every MediaLoop install is checked** right after it is written: when the DLL in VPX's `plugins\medialoop` is not the version just downloaded, the install fails with a clear message instead of reporting success.
- **While Popper or VPX is running, the status bar says MediaLoop is waiting** ("2026.12.23.7 waits: close PinUpMenu.exe") and the wizard looks again every minute, installing it by itself once they are closed. Before, it skipped without a word.
- **Sync VPX settings** no longer turns yellow after every VPX update. A new build renames the buttons' and axes' labels in the settings file it starts with (`518;A;Axis #6` becomes `518;A;Axis #7`), which changes nothing in what they do: those are ignored (and counted). What is left is shown as a count with the list folded away, and it is only **To do** when the default-location file was saved last (the setup was most likely made there); otherwise it is **Optional**, since Popper and `VPinballX.cmd` use the custom location.
- **VPX updates install the newest MediaLoop directly** instead of copying the old one back first. Only when that fails is the previous MediaLoop put back (from `_previous`), with a yellow note to use Update MediaLoop.

## v2026.12.23.90

- **Updating VPX 10.9 keeps MediaLoop (and any other plugin the release does not ship).** The update moved VPX's whole `plugins` folder to `_previous`, MediaLoop with it, so after an update MediaLoop was gone and the checks turned yellow. Plugins the new release does not carry are now copied back into the new `plugins` folder (the install log names them).
- **Place the windows never brings back the small DMD window while MediaLoop is installed.** It went by `[Plugin.MediaLoop] Enable = 1` only, so with MediaLoop missing or switched off it wrote the 10.8 DMD-sized window again, which squeezes every FullDMD video. Installed now counts too.
- When the wizard installs or updates MediaLoop by itself, it also switches it on (`Enable = 1`, `Priority.MediaLoop = 35`).
- History log: many items with the same finding (one VPinballX.ini setting behind 100 tables) are one line naming them all.

## v2026.12.23.89

- **The wizard keeps MediaLoop installed and current by itself**, not only when it installs VPX: VPX 10.9 may have been installed before the wizard. Once per session, on the vPin, when VPX 10.9 is there and not running and GitHub has a newer MediaLoop (or it is missing), the wizard installs it (the old copy moves to `_previous`), says so at the top and records it in the history. While VPX is running, or on a remote or backup run, the status bar keeps its **Install / Update MediaLoop** button instead.

## v2026.12.23.88

- **The wizard finds VPX 10.9 itself when its install folder is set wrong.** When the install folder in the settings has no `VPinballX_BGFX64.exe` but the folder VPX 10.9 really runs from does (the install of its settings folder `<folder>\Settings\10.9`, `<install folder>\VPinballX`, or the 10.9 Tables folder's parent), the wizard switches to that folder everywhere (status bar, PinUP Popper emulator, launcher, checks), says so at the top and records it in the history. On a cabinet set to `C:\vPinball` with VPX in `C:\vPinball\VPinballX`, the PinUP Popper step then offers to fix the 10.9 emulator's Launch EXE Folder and Games Folder together.

## v2026.12.23.87

- **Current status bar** (was "Choices so far"): the 10.9 layout and folders, **Migrated: N of N**, **Audited: N of N**, and the installed **VPX** build and **MediaLoop** version. When either has a newer build on GitHub (looked up at most every 6 hours), it turns yellow with **Update VPX** or **Install / Update MediaLoop**. The separate VPX update notice is folded into it.
- **Installing or updating VPX 10.9 installs the newest MediaLoop too**, every time (if GitHub can't be reached, VPX is installed and the log says to install MediaLoop from the Health Check).
- The MediaLoop section and the status bar show the same installed and newest version; installing or checking in one updates the other.

- **PinUP Popper: the 10.9 emulator's Games Folder follows the real 10.9 Tables folder.** With the unified layout, the wizard wrote Popper's Games Folder (and checked it) as `<install folder>\Tables`, even when the 10.9 Tables folder was set elsewhere (step 3 or step 5), so Popper's emulator could point at a folder that does not exist ("Games Folder ... is not on this PC: change it in Popper's setup", which never went away). The wizard now uses the 10.9 Tables folder that is set, and since the emulator is the wizard's own, the PinUP Popper step offers to fix it (Fix the 10.9 emulator, with a backup of Popper's database first).

- **History of every check:** each time a step or a Health Check section finds something new, finds it changed or finds it fixed, the wizard records what and why, for example `Place the windows: NEEDS ATTENTION: [Backglass] BackglassDisplay: is 'HDMI-1 [2560, 0]', wanted 'K3A8F HDMI [2560, 0]'  [VPX build 7468 -> 7477 at 18:02; VPinballX.ini was written at 18:03:10]`. It covers every step's state and To do list, and the Health Check's sections (Place the windows, VPinballX.ini settings, clean-up, settings sync, table settings, DMD & FullDMD with PuP and with MediaLoop, ScoreView layouts, backglass art, DMD positions). Where the wizard can see it, the cause is added: a new VPX build, or VPinballX.ini written since the last check. **History of this step's checks** at the bottom of each step lists that step's entries; the full list is in `wizard-history.log` next to the progress file (started over past 1 MB).

## v2026.12.23.86

- **The LTek logo** sits left of the title in the wizard's header; clicking it opens [github.com/Ltek](https://github.com/Ltek). The README's Credits name LTek as the wizard's author, and `LICENSE` carries LTek's copyright next to the original one.
- **The start files are renamed** to match the wizard: `run_wizard.bat` (was `run_migrator_ui.bat`), `run_wizard_console.bat` (was `run_migrator_console.bat`) and `run_wizard_cli.bat` (was `run_migrator.bat`). The README, the messages and Install & restart use the new names. A small `run_migrator_ui.bat` that starts `run_wizard.bat` stays in the ZIP, only so builds before this one can still update themselves; after updating, the old `run_migrator*.bat` files in the wizard's folder can be deleted.

## v2026.12.23.85

- **No console window:** `run_migrator_ui.bat` starts the wizard with `pythonw` (in the portable ZIP, and with an installed Python that has it), so there is no window to close by accident. What the window used to show goes to `vpxwiz.log` in the wizard's folder (started over past 1 MB), and a start that fails (a port in use, an error) shows a message box. **Stop server** in the browser stops it, and it stops by itself when the page is closed. **run_migrator_console.bat** runs it in a window as before, to troubleshoot.
- **The page notices when the wizard has stopped** (its program closed, the PC slept, an error): a red notice at the top says to start `run_migrator_ui.bat` again, the buttons are greyed out, and the page reloads by itself once the wizard answers again. Before, a closed window left a page whose buttons, Cancel included, did nothing.
- **Smaller top area:** the Next up box is gone. The next step's box has a blue **NEXT UP** chip on a third row (its tooltip says what to do; clicking it opens the step at that item), and the legend is one line directly under the step boxes.
- **Scan progress is easier to see:** the status bar at the top has an amber pulsing border while a scan or migration runs (off when Windows is set to reduce animations), and "re-checking..." on the step boxes is amber.

## v2026.12.23.84

- **Migrate tables, when more tables can be migrated:** once some tables are migrated the step is **Done** (green border) with a yellow **MORE** chip, like the PinUP Popper step; its status reads "21 table(s) can be migrated, not migrated yet: ...". Before, it turned back to To do whenever a table was added to 10.8.
- **Scan results:** a yellow left border while tables are not migrated yet. The boxes are colour coded: yellow when they need attention or action and are not 0 (**Ready to migrate (ticked)**, User action needed, Missing ROM, the new **Not migrated yet**), blue text and border on a clear background for information (Tables, New disk space for the ticked, Already migrated). "Selected" is now "Ready to migrate (ticked)".

## v2026.12.23.83

- Buttons that act on ticked items are greyed out while nothing is ticked in their section: backglass art (use / put back), DMD & FullDMD with a PuP pack and with MediaLoop (fix / change, put back, use the 10.8 position), ScoreView layouts repair, settings file clean-up and VPinballX.ini fixes. Migrate in step 5 already worked this way.

## v2026.12.23.82

- Health Check: once this session has a table scan (the scan on start, **Scan tables** or step 5), the page runs its read-only checks as it opens. **Run Checks (needed)** in yellow now only shows while there is no scan; before, it stayed yellow after the scan on start although every part was done.

## v2026.12.23.81

- **Install & restart leaves one window.** The update helper waits for the old wizard's console window to close as well (and closes it after 15 seconds), so `run_migrator_ui.bat` is never replaced while that window still reads it. The new wizard starts minimised with `cmd /c`; before, `start` on the `.bat` left a window with an empty prompt in front of the browser. The helper's own window closes and deletes its file when done. This applies to updates started from this version on: after the update to this version, close any window left over by hand.

## v2026.12.23.80

- **The table scan runs by itself when the wizard starts** (reads only; its progress is in the status bar at the top), once the vPin and the layout are set. **Scan when the wizard starts** in the status area switches it off.
- **One scan line in the status area** while there is no table scan this session: "Table scan: not run since the wizard started", with **Scan tables**. It replaces the yellow chip and hint on each section.
- **Parts that cannot report yet are grey (Not checked yet), not yellow.** Yellow means "needs attention" only. The DMD positions part no longer has a yellow border before a scan, and ScoreView layouts shows Not checked yet until it is reviewed.
- **Step chips match their page:** a step saved as Done shows **Check** when a part on its page needs attention this session, "optional left" when only optional parts are open, and "re-checking..." while a scan runs. Optional parts get a blue **Optional** chip (for example DMD screen: backglass art when it only offers a choice).
- The wizard's console window starts minimised (it only shows the server's messages; `set VPXWIZ_NOMIN=1` before starting keeps it open).
- App text no longer says "you" / "your": for example "Choose the layout", "Before starting", "Screens confirmed", "Done (by hand)", "Positions set by hand".

## v2026.12.23.79

- **Status after a run says whether action is needed**, yellow when something does and green when nothing does: after **Run Checks** ("Checks complete: 3 sections need attention. Marked yellow below; work down from the top." / "Checks complete: nothing needs attention."), a scan and a migration in step 5 (counting the tables with USER ACTION NEEDED, errors or Missing), **Auto-Discover** (folders not found), and **Re-check everything** / **Check again**. A section counts when it has a yellow border or a To do, Needs a table scan or Check chip.
- **Run Checks** is yellow with a soft glow and reads **Run Checks (needed)** while the checks have not run this session (or there is no table scan); green outline once they have. The glow is off when Windows is set to reduce animations.
- The wizard installs MediaLoop 2026.12.23.7 from the MediaLoop section (its message at game start is now off by default).

## v2026.12.23.78

- **Missing ROM** is no longer reported for original / custom tables whose `cGameName` PinMAME happens to know (in `gamelist.txt` or `VPMAlias.txt`) but whose script never starts PinMAME: no `LoadVPM`, no `VPinMAME`, no `Controller.GameName`, no PinMAME hardware script (for example Rambo, which only uses `core.vbs` / `controller.vbs` for B2S, FlexDMD and its high scores). Comments are ignored for this check.
- Scan results: long table notes are shown in full and wrap in their cell (they were cut off with "..."), in the HTML report too.

## v2026.12.23.77

- **DMD positions from dmddevice.ini (10.8)** no longer asks to migrate again the tables whose DMD sits on their FullDMD video (a PuP pack on the DMD screen, or a `(ScoreView)` file with MediaLoop installed). Migrating them again would write the DMD-sized window that squeezes the video. They are listed as **on its FullDMD video** (a filter of their own) and set up in the DMD & FullDMD sections instead.
- **No scanning twice in a row.** **Prepare in step 5** and **Run Checks** scan only when this session has no scan yet or the last scan used other options; otherwise they use the scan you have. A scan is never started while another scan or migration runs (you get "already running" and its progress instead of an error). **Scan** in step 5 and **Scan the tables again** still always scan.
- **Scan and migration progress is in the status bar at the top** on every step, with Cancel, not at the bottom of the window. It shows again after a page reload while the job is still running, and Run Checks, Scan the tables again and Scan are greyed out until it is done.

## v2026.12.23.76

- **Check for wizard update** offers **Download, install & restart** (Windows). The wizard downloads the new ZIP and checks it (GitHub's SHA-256 for a release, the file's git hash for the release-files branch), unpacks it, and copies every file it replaces to `_previous\<your version>` in the wizard's folder. Then it closes, a small helper copies the new files in (with retries) and starts the wizard again on the same port, and the open page reloads by itself. If the copy fails (a file in use, antivirus), the old files are put back. What happened is in `vpxwiz-update.log` in the wizard's folder. Your progress, settings (`migrate_vpx109.ini`) and tables are kept.
- It falls back to **Download only** (and says why) when the wizard runs from inside a ZIP, from a folder Windows does not let it write to, or not on Windows.

## v2026.12.23.75

- Every Health Check part that needs a table scan shows **Click Run Checks at the top** in bold next to its **Needs a table scan** chip, so it is easy to see what to do.
- **Run Checks** is solid green while the checks have not run this session (or there is no table scan yet), and green outline on a clear background once they have: you can still run them again.

## v2026.12.23.74

- Health Check: the table scan that **Run Checks** starts shows its progress right under the Run Checks button (with Cancel), not in the bar at the bottom of the window. **Run Checks** and **Scan the tables again** are greyed out until the checks are done.
- **DMD positions from dmddevice.ini (10.8)** and **DMD & FullDMD: tables without a PuP pack (MediaLoop)** show the **Needs a table scan** chip when there is no scan yet, like the other parts that need one.

## v2026.12.23.73

- **Migrate tables (step 5)** says when migrated tables have FullDMD media to set up: how many have a PuP pack on the DMD screen, and how many have Popper FullDMD media and no PuP pack (MediaLoop), with a link to the Health Check's DMD & FullDMD sections.

## v2026.12.23.72

- **MediaLoop is released**: the Health Check section **DMD & FullDMD: tables without a PuP pack (MediaLoop)** is always shown (no more Ctrl+Alt+L). It says what gap it fills (in 10.8 Popper showed each table's FullDMD media under the DMD; VPX 10.9 draws that screen itself, so only tables with a PuP pack or B2S art get it) and which tables do not need it. Until MediaLoop is installed, the section offers **Install MediaLoop** (it looks up the newest build by itself) and lists the tables only after that.
- The README's download button gets the newest portable ZIP straight away (a fixed-name copy on the release-files branch, `vpx-migration-wizard-latest.zip`), so the link no longer breaks with each build.

## v2026.12.23.71

- **DMD & FullDMD (PuP and MediaLoop): the DMD screen is made whole in each table's own `.ini`.** The repairs used to remove the table's window lines, so the table fell back to `VPinballX.ini` `[ScoreView]`. When that was the DMD-sized window of Popper-style play (written by Place the windows), every FullDMD video and DMD was squeezed into it. Now the table's `.ini` gets a ScoreView window over the whole DMD screen (`ScoreViewWndX/Y = 0`, the screen's width and height, `ScoreViewFullScreen = 0`), and the check looks at the window the table really gets: its own `.ini` over `VPinballX.ini`. A table that inherits a DMD-sized `VPinballX.ini` window is listed ("VPinballX.ini makes the DMD screen a window smaller than the screen").
- **Positions you set are kept.** The wizard now records each DMD position it writes (`vpxwiz-backup\dmd-positions.json` in the table folder). A `displays.pup` or `[Plugin.MediaLoop] ScoreView.DMD` that differs from the 10.8 position and is not the one the wizard wrote (set in F12 > PUP > Displays, or by hand) is no longer "to fix": it is marked "set by you" and listed under **Positions you set**, with **Use the 10.8 position for ticked** to put chosen ones back. Running the checks again re-checks every table's DMD position, video and window this way.
- MediaLoop section: a table with `DMDBackground = 0` gets a note that MediaLoop 2026.12.23.6 draws the black box behind the DMD in the right place, so the line can go.
- **Place the windows**: with MediaLoop switched on (`[Plugin.MediaLoop] Enable = 1`), the DMD screen gets a window over the whole screen instead of the DMD-sized window, since MediaLoop (or a PuP pack) draws the FullDMD video and places the DMD per table.

## v2026.12.22.70

- Migrate tables (step 5): the reminder "N table(s) should be migrated again for their 10.8 DMD position" is read fresh each time the step opens. Before, it showed the list from the last time step 6 ran its checks, so a table you had just migrated stayed listed until you went to step 6.
- A table whose DMD is placed by MediaLoop (`[Plugin.MediaLoop] ScoreView.DMD` in its `.ini`, set in step 6) counts as done in the DMD positions report, not "migrate again". Migrating it again no longer writes its DMD-sized ScoreView window back, which would have squeezed MediaLoop's full-screen video.

## v2026.12.22.69

- **On start, the wizard checks GitHub for a newer VPX 10.9 build** than the installed one. If there is one, a notice at the top names it (for example RC2, build 7468) with **Download & Install**, **Show me** (step 4) and **What's new**.
- **Download & Install** (in that notice and in Install VPX 10.9, next to the version info): after one confirmation, it downloads the release from GitHub, checks it (the SHA-256 against GitHub's) and its install plan, and installs it. Settings and tables are kept; replaced program files move to `_previous`. A plan with a problem stops there and opens step 4. **Download only** keeps the old way (you review the plan and install it yourself).
- VPinballX.ini settings to fix, **ScoreView Renderer Priorities** now sets `Priority.PUP = 45` (was 10), above Nixie (30) and B2S (20). PuP only takes the DMD screen when the table's PuP pack uses it, and VPX 10.9 RC1 ignores a table's own priorities when it is started from VPX's table menu. Before, this fix and the PuP repair's global priority undid each other, which reopened the Health Check.
- The Health Check's status says which VPinballX.ini fixes are open (for example "VPinballX.ini needs 1 recommended fix: ScoreView Renderer Priorities"), and so does its To do item. The **Needs review** box reads more plainly: what changed, the items open again, and Check again.

## v2026.12.22.68

- Health Check, hidden test section **DMD & FullDMD: tables without a PuP pack (MediaLoop)**, shown and hidden with **Ctrl+Alt+L** on the guide page (remembered in the status file; its buttons are refused while it is hidden). For the MediaLoop plugin (Ltek/vpx-medialoop, not released yet):
  - **Install / Update MediaLoop** from the release-files branch of Ltek/vpx-medialoop into VPX's `plugins\medialoop` (the ZIP is checked first; an existing copy moves to `_previous`, not inside `plugins`, where VPX would load it twice). **Check GitHub** shows the newest version.
  - **Backup & Switch MediaLoop on**: `[Plugin.MediaLoop] Enable = 1` and `[ScoreView] Priority.MediaLoop = 35`; a warning when `Priority.PUP` is not above it.
  - Per table without a PuP pack on the DMD screen, with a `(ScoreView)` video: the DMD-window lines are removed from its `.ini` and `[Plugin.MediaLoop] ScoreView.DMD` is set from its `DmdDevice.ini` section (else `[virtualdmd]`). Tables whose DMD screen belongs to B2S (`Priority.B2S` 40 or more) or to their own `.nix` get `ScoreView = none`. Tables without a `(ScoreView)` video are listed and keep their DMD window. Backups in `vpxwiz-backup`; **Put ticked back as before** undoes it.

## v2026.12.22.67

- Health Check, new section **DMD & FullDMD: tables with a PuP pack**. For each migrated table whose PuP pack draws the DMD screen (an active FullDMD screen 5 or DMD screen 1), it checks and, after a backup, fixes:
  - **the DMD's place**: the pack's `displays.pup` holds the table's own `DmdDevice.ini` (10.8) position, else `[virtualdmd]`, measured from the DMD screen's top left. A `displays.pup` the pack's author made is left alone and only reported;
  - **the whole screen**: DMD-window lines (`ScoreViewWndX/Y`, `ScoreViewWidth/Height`, `ScoreViewFullScreen = 0`) in the table's `.ini`, which squeeze the PuP video into a DMD-sized window, are removed;
  - **PuP wins the screen**: `Priority.PUP = 40` in the table's `.ini`, and **Backup & Set Priority.PUP** for the global `[ScoreView]` value when it is not above the other renderers: VPX ignores a table's own priorities when the table is started from VPX's table menu;
  - **the video**: the background video the pack's `screens.pup` names is in the table's copy of the pack, copied (hardlinked) from `PinUPSystem` when missing.
  - Tables whose pack does not use the DMD screen, and empty `pupvideos\<ROM>` folders (PinUP makes one for every ROM table), are listed with the reason and not changed. `PinUPSystem` is never changed. **Put ticked back as before** restores each table's `.ini` and `displays.pup` from `vpxwiz-backup`.

## v2026.12.22.66

- Migrate tables (step 5), **Migration type** locks like your layout: once you have picked a type, it locks when you leave the step (or click 🔒 Lock) and shows as one line, with the Hardlink note folded under it. **Unlock to change** asks first when tables are already migrated: a new type applies only to files migrated from now on, because files already there are not copied again; the removal check (step 9) looks at each file, so a mix works.
- Migration type also shows the drive's file system (hardlinks need NTFS) and its free space.
- Choose your layout (step 3): **What the wizard found on this PC** is now **Why Unified (or Default) is suggested**, always shown under the layout choice instead of folded in Details. It starts with the reason, then what led to it (one folder holding 10.8 and Popper, an existing 10.9 install or settings, the drive's file system and free space). The 10.8 install and Popper database lines are gone: step 1 shows them.

## v2026.12.22.65

- Step 6 is now called **Health Check** (was VPX Health Check): it checks more than VPinballX.ini (table settings, PinMAME's default.cfg, DOF, `.nix` layouts, DMD positions and backglasses), all of it what VPX 10.9 reads when a table starts.
- **First start of VPX 10.9** moved from the Health Check to **Install VPX 10.9** (step 4), where VPX is first started: a folded card under the install, open until VPX 10.9's settings file exists. It says which file to start for your layout and what to do with VPX's own setup wizard. The Health Check shows a one-line reminder with a link to it only while there is no settings file yet, and Table Audit & Testing (step 8) says which file to start tables with.
- **DMD screen: backglass art**, **More info**: now a card like the step's Details, and it lists what to know before you tick a table (Popper's FullDMD video no longer shows, the DMD may not line up with a global position, the picture is stretched to the screen, B2S then wins that DMD screen, a newly downloaded backglass loses the DMD's place, and how to undo it).

## v2026.12.22.64

- **DMD screen: backglass art**: a shorter description. These tables have a DMD picture in their backglass that is not shown now; with Popper, the DMD screen shows Popper's FullDMD media when the table has some. Ticking a table shows the backglass's DMD picture instead, with the live DMD in it, and Popper's media no longer shows for that table, without changing Popper's settings.

## v2026.12.22.63

- VPX Health Check, **Run Checks** scans your tables first when there is no table scan since the wizard started (the scan is kept only while the wizard runs), as step 5 does, with your step 5 options. It only reads and shows the usual progress bar, then runs the checks. Without it, the DMD positions and the backglass art had nothing to look at after a restart. Once scanned, Run Checks uses that scan; **Scan the tables again**, next to it, scans again for tables added or changed outside the wizard. If you had tables ticked in step 5, the banner says the scan cleared them.
- **DMD screen: backglass art** now shows **Needs a table scan** instead of staying hidden when there is no scan.

## v2026.12.22.62

- VPX Health Check (step 6), page order: **Run Checks** (was Run the VPX Health Check, in the middle of the page) is now at the top, under the step's header, and runs every check on the page: VPinballX.ini, your screens and windows, the table settings, the ScoreView layouts and the backglasses. Once clicked, the checks run again after every fix, so each part stays current. It only reads.
- The parts are in the order to work through them: Folders in VPinballX.ini, Sync VPX settings, Settings file clean-up, Your vPin's screens, **VPinballX.ini settings to fix** (the Run Checks result, now in its own box with a chip, before the parts that depend on it), Display settings that do not match your screens, Place the windows, DMD brightness, Table settings carried over from 10.8, ScoreView layouts (.nix) and DMD positions, DMD screen: backglass art. The To do list follows the same order, so Next up points at the first one.
- **DMD screen: backglass art**:
  - A **Screens** column says what else each listed table shows: **B2S only**, or its PuP pack and the screens that pack uses (for example Topper, Backglass, read from its `screens.pup`).
  - **More info** (folded under the title) lists exactly when a table is listed, what ticking it changes (only its DMD screen), and that a PuP pack the scan did not match to the table is not seen.
  - **N tables left out** (folded) lists the tables whose backglass has the picture but are not offered, with the reason: its PuP pack uses the DMD screen, it has its own `.nix`, its backglass draws its own scores in the DMD window, DmdDevice.ini has no position for it, or the position is not on any of your screens.

## v2026.12.22.61

- VPX Health Check, new box **DMD screen: backglass art** (three or four screens, no real DMD, VPX 10.9 build 7447 or newer). Some backglasses bring their own picture for the DMD screen with an empty DMD window drawn in it; the B2S plugin of VPX 10.9 puts the live DMD in it only where the `.directb2s` has a ScoreView DMD entry.
  - **Empty DMD windows**: lists the tables where B2S wins the ScoreView (its priority above Nixie's, in VPinballX.ini or the table's own `.ini`) with such a backglass and no entry, so the DMD screen shows the picture with a black DMD window.
  - **Use the backglass art for ticked**: offered for tables whose backglass has that picture, with a 10.8 DMD position in `DmdDevice.ini`, no PuP pack that draws on the ScoreView and no `.nix` layout of their own. What a ticked table then shows on the DMD screen: the backglass picture over the whole screen with the live DMD in its window, instead of Popper's FullDMD video around a DMD window. The DMD's place is the table's 10.8 position scaled from the DMD screen onto the picture; the table's `.ini` gets `Priority.B2S = 40` and a full-screen ScoreView. The original backglass and `.ini` are copied to `vpxwiz-backup` in the table folder, and the backglass is written as a new file, so a hardlinked 10.8 copy keeps the original. Off by default when Popper is used (it keeps showing its FullDMD video there), all ticked otherwise.
  - **Put ticked back as before** restores the backglass and the table settings from `vpxwiz-backup`.

## v2026.12.22.60

- The **Next** button is gone: **Next up** at the top already says what to do and takes you there, and the two could point at different steps. A step's border turns green when it is done; the Next up bar says so.
- A step that was done and is no longer (something changed since) shows an amber **Needs review** chip and border, instead of a red **Changed** one.
- **Sync VPX settings: default location → your custom location** (VPX Health Check; named more accurately: it compares VPX's default `%APPDATA%\VPinballX\10.9\VPinballX.ini` with your Unified `Settings\10.9\VPinballX.ini`, which `VPinballX.cmd`, the Desktop shortcut and Popper use) shows whenever their plunger, nudge or button settings differ, not only when the AppData file was saved last (2026.12.22.59 hid it once anything wrote to the Unified file afterwards, for example a Health Check fix). When the AppData file is the newer one it is **To do**, otherwise **Check**; **Keep the custom location as it is** closes it until the settings differ in another way.

## v2026.12.22.59

- VPX Health Check, Unified layout: **Input set up in the wrong settings file**. Starting `VPinballX_BGFX64.exe` (instead of `VPinballX.cmd`) makes VPX read and save `%APPDATA%\VPinballX\10.9\VPinballX.ini`, so a plunger, nudge or button setup made there never reaches the Unified file Popper launches with: the plunger works when you start VPX yourself, but not from Popper. When the AppData file is the newer one and its input settings differ, the step lists them side by side (Popper's file now, your setup) and **Backup & Copy the input settings** copies only those (`[Input]`, and the lockbar, nudge, tilt and plunger settings of `[Player]`) into the Unified file; its windows, DMD and other settings stay. A new To do item keeps the step open until they match.

## v2026.12.21.58

- **Next up**, under the steps at the top of every page: the first thing still to do (the first unfinished step and its first open To do item, with its hint) and **Go there**, which opens that step and scrolls to the part to work on. Every open To do item can be clicked the same way. When a step is done, its **Next** button turns green and names the next step (**Next: Before you start →**).
- Migrate tables (step 5), from what VPin Studio 6.1 learned about VPX 10.9:
  - A table `.ini` written by VPX 10.8 can name a window's display by number (`PlayfieldDisplay = 1`) with desktop positions. VPX 10.9 does not find that display and puts the window on the main screen, whatever VPinballX.ini says. Those lines (`<Window>Display`, `<Window>WndX`, `<Window>WndY`) are left out of the 10.9 copy; the table's other settings stay.
  - VPinMAME's `cfg\default.cfg` (its defaults for every ROM) is copied into each table's `pinmame\cfg`, where VPX 10.9's PinMAME plugin reads it.
- VPX Health Check (step 6), new box **Table settings carried over from 10.8**: tables already migrated with 10.8 window settings (**Backup & Remove them**), tables without `default.cfg` (**Copy default.cfg into them**), tied renderer priorities in VPinballX.ini or in a table's own `.ini` (with a tie, the plugin load order decides what shows), and DOF that may fire twice (DirectOutput as a B2S Server plugin with B2S plugins on, while VPX 10.9's own DOF plugin is enabled).

## v2026.12.21.57

- VPX Health Check, **DMD positions from dmddevice.ini (10.8)** now recommends what to do with each table:
  - A **Recommendation** column: **Migrate again** (the position was never written because the table's 10.9 `.ini` already existed, or Migrate DMD positions was off), **Leave it** (its PuP pack draws on the ScoreView, its position is off all your screens, or its own `.nix` places the DMD), or **Check on screen**.
  - A line at the top says how many tables to migrate again, and the box's chip is **To do** only while there are some. New filter chips **To migrate** and **Leave it**.
  - **Prepare these in step 5** switches on Migrate DMD positions and Update existing 10.9 .ini / .nix files, scans, and ticks exactly those tables; you review them and click Migrate. Step 5 says how many tables are waiting, too.
  - The CSV / HTML export has the Recommendation column, and the HTML report lists the tables to migrate again.

## v2026.12.21.56

- The installed VPX 10.9 build is read from `VPinballX_BGFX64.exe` itself (its file version, `10.9.0.7447`), so it is right after an update made by hand or outside the wizard. 2026.12.21.55 read the wizard's install record first, then `vpinball.log`, which still named the old build (for example 7328) after such an update. The install marker and the log are only used when the exe has no version. Install VPX 10.9 shows it as **10.9.0 build 7447**, and New version available / No newer version compares those build numbers.
- Install VPX 10.9: **Refresh version info** reads the installed exe and GitHub's newest release again, and updates the step's To do list, so an update made outside the wizard shows without restarting it.

## v2026.12.21.55

- VPX 10.9 build 7447 (the 10.9.0 Release Candidate, 2026-12-21) is the minimum the wizard now asks for:
  - **Install VPX 10.9** has a new To do item, **VPX 10.9 is build 7447 (Release Candidate) or newer**: older builds (Beta 1 / 2) keep the step on To do, with what the update fixes. The build is read from the wizard's install marker, or from VPX's own `vpinball.log`.
  - The release box is easier to read: **Installed version** and **Latest on GitHub** (each with its build number) on their own lines, then **New version available** with a green **Download it for me**, or **No newer version** with a grey one.
  - **Update Popper Install** (PinUP Popper step): build 7447 removed VPX's low-level keyboard mode, so Popper sees the keys with an older `PinUpMenu.exe` too. On 7447 or newer the item is done and the section shows **Recommended** while `PinUpMenu.exe` is older than v2.0.0.24. The `RawKeyboard = 0` advice is gone (7447 no longer has that setting); on older builds the other way out is now updating VPX.
  - VPX Health Check: the **Disable Raw Keyboard Input** fix is no longer offered on 7447 or newer. New box **DMD brightness from an earlier beta**: 7447 reworked DMD and segment brightness, so values saved by Beta 1 / 2 may look far too bright; it lists them and **Backup & Clear them** lets VPX use its new defaults.

## v2026.12.21.54

- Set-once choices lock and fold up, like the screens and windows in the Health Check: **Where is the wizard running?** and **vPin folders** (step 1) and **Your layout** (step 3). They stay open while you work on them and lock when you leave the step, or when you click **Lock**. Folded, each shows the choice (where it runs; how many folders were found and the 10.8 Tables folder; the layout and its folder). **Unlock to change** opens one again; unlocking the layout after VPX 10.9 is installed asks first, since a new layout points the wizard at a different VPX folder.

## v2026.12.21.53

- VPX Health Check:
  - **Your vPin's screens** locks and folds up once your setup is saved, showing only the choice (for example **3 screens:** playfield, backglass and DMD). **Unlock to change** opens it again; **Lock** folds it back. The real DMD box is now above the setups, so it is set before the choice locks.
  - **Place the windows** does the same once every window is on its monitor, and shows each output's monitor when folded. Placing the windows locks it.
  - **DMD positions from dmddevice.ini (10.8)** has its own **Export CSV** / **Export HTML** buttons (the same report as under ScoreView layouts).
- README: new screenshots of every step.

## v2026.12.21.52

- VPX Health Check, **DMD positions from dmddevice.ini (10.8)**: filter chips (All, Migrated, Check on screen, Global position, 3-screen B2S, Not migrated, each with its count; empty ones are hidden).
- **ScoreView layouts (.nix): Review & repair**: **Export CSV** and **Export HTML** download one report with both lists, the `.nix` / B2S findings and every table's DMD position result, with the details and reasons.

## v2026.12.21.51

- **DMD positions from dmddevice.ini (10.8)** showed 0 for everything once tables were migrated: it only counted tables still ticked for migration, and the scan unticks tables already in the 10.9 folder. It now counts every scanned table, and checks each table's 10.9 `.ini` on disk: a position the scan planned but never wrote (the `.ini` was already there) shows as **not migrated**, with what to switch on in step 5 to write it. A table that has a dmddevice.ini section but got no note (its PuP pack draws on the ScoreView, or it makes its own `.nix` layout) is listed with that reason.
- PinUP Popper, **Set tables to launch with 10.9**: the status line (in 10.9, ready to move, Alt Launch EXE, not migrated yet) is larger, bold and amber, so it stands out. While tables are still ready to move, the section has an amber border and chip, and the step's chip shows an amber **MORE** once some tables play in 10.9 (the step counts as done, so Next works).

## v2026.12.21.50

- VPX Health Check, **ScoreView layouts (.nix): Review & repair**:
  - The summary line counts `.nix` files and B2S tables separately (the B2S tables used to be added into the "show only part" count). With no `.nix` files it says so.
  - New box **DMD positions from dmddevice.ini (10.8)**: how many per-table positions the file holds, and for each table whether its position was migrated into the table's `.ini` / `_Popper.ini`, needs a look on screen, is covered by the global position, is a 3-screen B2S table, or was not migrated, with the reason (for example **Migrate DMD positions** being off in step 5). It reads the notes from the last scan, so scan in step 5 first.

## v2026.12.21.49

- Wording: the machine that runs VPX is now the **vPin** (the community's word for a virtual pinball machine), so desktop and mini builds fit as well as cabinets. Step 1 is **Find the vPin**; where the wizard runs is **On the vPin**, **On a remote PC** (the vPin on a mapped drive) or **On a backup copy**. Saved settings and step ids keep their old names, so your saved progress still loads.
- Step 1: **I don't use PinUP Popper** moved into the **vPin folders** section. Ticking it greys out the Popper folders (database, media, PuP videos) instead of leaving them to be filled in.
- VPX Health Check:
  - The **Details** box is always shown, with no header, and holds **IMPORTANT: FIRST START OF VPX 10.9**: which file to start for the Unified and Default layouts, to finish or dismiss VPX's own setup wizard, and not to import settings from 10.8.
  - **Your vPin's screens**, **Place the windows** and **ScoreView layouts (.nix)** each have a **To do** or **Done** chip. The text about the three outputs and the plugin priorities moved under **Your vPin's screens**.

## v2026.12.21.48

- FullDMD cabinets (a 16:9 or 16:10 DMD screen): **Place the windows** puts the ScoreView in a window where the DMD sat in 10.8 (dmddevice.ini's global `[virtualdmd]` position, or Popper's DMD screen) instead of filling the screen, so Popper's FullDMD media stays visible around it, as in 10.8. It also switches on step 5's **Migrate DMD positions**, so tables with their own DMD position in dmddevice.ini get their own window. A DMD panel (wider than 3:1), or a FullDMD without a saved position, stays borderless fullscreen.
- Popper emulator: **Keep Displays On** is copied from the 10.8 emulator again (2026.12.20.42 left it blank). Popper needs it to keep showing the FullDMD media behind the DMD window. An emulator written blank by those builds shows it in its check, and **Backup & Fix the 10.9 emulator** puts the 10.8 value back.
- VPX Health Check: **ScoreView layouts (.nix): Review & repair**. Reads every table's `.nix` the way VPX 10.9 reads it (a port of its reader, checked against all of VPX's own layouts): files VPX drops (with the line and the reason), pictures or glass images that are not there, segment displays without a source, and layouts named after neither the table nor its folder (never loaded). On a FullDMD cabinet it also finds tables whose B2S backglass draws the DMD screen itself (their art would be squeezed into the DMD window). **Backup & Repair ticked** copies a misnamed layout under the right name (the original stays) and gives those B2S tables a full-screen ScoreView in their own settings file, after a backup.

## v2026.12.20.47

- PinUP Popper (step 7):
  - **Update Popper Install** is its own section, first on the page, with a **Done** chip once `PinUpMenu.exe` is v2.0.0.24 or later (or `RawKeyboard = 0` is set). It says what needs updating and why (VPX 10.9 reads the keyboard at a low level; older Popper misses key presses and does not come back after a table), and the three steps to do it.
  - **Add 10.9 Emulator** is locked once the emulator is in Popper: the title, Done chip and the Scan warning stay, the options are folded away. **Unlock to redo** shows them again.
  - **10.9 Emulator Paths** is one section you can fold, with a chip (Done, or how many to fix) and one table of every path, local and network. Fields to fix show what they should be; other fields with a problem (a launch script, Keep Displays) are added to the same table. The button is **Backup & Fix the 10.9 emulator**.

## v2026.12.20.46

- PinUP Popper (step 7), clearer:
  - **Add 10.9 Emulator** (was "How should the 10.9 emulator be added?") shows a **Done** chip once the emulator is in Popper.
  - The warning not to run **Scan for new games** is plain amber text, without a box.
  - **10.9 Emulator Paths** (was "10.9 emulator in Popper") also lists every path in the emulator, local folders and the Network tab's shares, in a list you can open, each marked as fine or to fix (and whether it opens from this PC after **Test the network shares**).
  - **Set Tables to launch with 10.9** (was "Tables in 10.9").
  - **Advanced** can be folded again, and remembers whether it was open.

## v2026.12.20.45

- VPX Health Check: **Place the windows**. VPX 10.9 draws the backglass and the DMD itself (the B2S and DMD programs of 10.8 are plugins now), each in its own window, and needs to know which monitor each goes on. The box shows each output with its monitor and the `VPinballX.ini` lines, and **Backup & Place the windows** sets Backglass, ScoreView (DMD) and Topper to Floating, borderless fullscreen, on their monitors (and the playfield's display), after a dated backup. Monitors are matched by Popper's screen roles, or in order like VPX's own setup.
- The screens table shows each monitor's name as VPX 10.9 uses it (`<name> [x, y]`), read from VPX's own log, from Windows the way VPX reads it, or from `VPinballX.ini`.
- New checks: an output switched on (Floating) with no display chosen, which VPX then opens on the playfield screen behind the table; and a display VPX could not find the last time it ran (from its log).

## v2026.12.20.44

- PinUP Popper: the warning not to run **Scan for new games** on the 10.9 emulator is at the top of "How should the 10.9 emulator be added?".
- A step is marked **changed** (red) only when something it had done is undone now, and the notice lists what is no longer done, with how to fix it, and a **Check again** button. To do items added by a newer wizard build (like the PinUP Popper step's keys and table move) no longer turn a finished step red; they are just still to do.
- Popper emulator: no more "tick 'subfolders' for the new emulator" note, and no "Subfolder scan" line in the manual values. Popper's emulator has no such setting (sub-folders are a Scan option), and the wizard moves the tables instead of scanning.

## v2026.12.20.43

- PinUP Popper: **I don't use Popper** sits under the step's title. Ticked, the rest of the page is greyed out, the step is Done and Next turns green.
- PinUP Popper, "How should the 10.9 emulator be added?": **Show** and **I added the emulator by hand** are inside the Manual box; **I reviewed the before/after** and **Back up and write** are inside the Automatic box, with the before/after below them. Picking Automatic shows its before/after straight away.
- PinUP Popper, Tables in 10.9: the button is now **Backup & Apply**, above the search box.

## v2026.12.20.42

- New step order: 5 Migrate tables, 6 VPX Health Check, 7 **PinUP Popper**. The Health Check comes after migrating (its folder check sees the real tables) and before Popper (a table launched from Popper only looks right once `VPinballX.ini` does). Your progress carries over.
- **PinUP Popper** (step 7) holds everything Popper:
  - **Popper sees VPX 10.9's keys:** the wizard reads `PinUpMenu.exe`'s version. VPX 10.9 reads the keyboard at a low level and Popper before v2.0.0.24 misses key presses (it does not come back after a table). The step links nailbuster's update, or `RawKeyboard = 0` in `VPinballX.ini` works too.
  - **The 10.9 emulator:** added automatically after a backup, or by hand (name it exactly `Visual Pinball X 10.9`). Its check (paths, Network shares, launch script) moved here from the Health Check, with its own **Test the network shares** button. Keep Displays On is now left blank, as nailbuster recommends for 10.9.
  - **Tables in 10.9:** tick the tables to play in VPX 10.9 and click Apply. Each moves to the 10.9 emulator by changing two fields of its Popper game entry (the emulator and the file name, `Table\Table.vpx`), so its media, playlists, favorites and play counts move with it. Untick a table to move it back to 10.8 with its old file name. Tables with an Alt Launch EXE (an older VPX) and tables not in 10.9 yet stay on 10.8. Playlists built from a query on the 10.8 emulator are widened to both (`(EMUID=1 OR EMUID=7)`) on the first move and put back when every table is back on 10.8. Popper must be closed; the database is backed up first and checked after.
  - **Move every table back to 10.8**, **Hide the old 10.8 emulator** and **Restore Popper database** are under Advanced.
  - No more advice to run **Scan for new games** on the 10.9 emulator: after moving the tables it would add every one a second time.
- Ready to remove 10.8? The 10.8 Popper emulator finding says how many tables still launch from it and opens the PinUP Popper step.
- The yellow notice about the 10.9 emulator opens the PinUP Popper step.

## v2026.12.20.41

- Popper emulator: the 10.9 launch script now works when the program is in a variable, as in Popper's usual script (`SET VPXEXE=VPinballX64.exe`, then `START "" %VPXEXE% ... -play "[GAMEFULLNAME]"`). Earlier builds turned the `SET` line into `SET "<exe>" -PrefPath "..."`, which sets nothing, so VPX did not start from Popper. Now the `SET` line gets the 10.9 program and the line that runs VPX gets `-PrefPath`.
- Popper emulator: a `-PrefPath` that points at another folder is replaced with your layout's settings folder (it was left alone before).
- Popper emulator: the options VPX 10.9 refuses are removed from the launch line: `-EnableTrueFullScreen`, `-DisableTrueFullScreen`, `-primary`, and `-%FSMODE%` when that variable holds one of them. VPX 10.9 stops with "Invalid Parameter" on them; fullscreen and the screen come from `VPinballX.ini`. The rest of your script (VPXSTARTER, the `[ALTEXE]` override, PopperKeepFocus, other commands) stays as it is.
- Popper emulator: a close script's `taskkill /im VPinballX64.exe` gets the 10.9 program name and nothing else.
- VPX Health Check: lists each of these in the 10.9 emulator's launch script, and **Fix the 10.9 emulator** writes the corrected script (shown in full). Launch scripts are named "Launch Setup tab" (one was wrongly called "Network tab").

## v2026.12.20.40

- Every step: the **Advanced details** section is now called **Details** and sits right under the step's header, in the same style.
  - Step 2: no Details section. The backup note is above the checkbox: back up all Visual Pinball folders; some backup software stores hardlinked files twice, which is normal.
  - Step 5 (Popper emulator): the section is called **Advanced** and is always open.
  - Step 8 (Table Audit & Testing): Details sits right under the after-migration checklist line.
  - Step 9 (Ready to remove 10.8?): Details sits right under **Run the check**.
  - Step 7's table-info section is called **Details** too.

## v2026.12.20.39

- Ready to remove 10.8? VPX's list of recently opened tables (`[RecentDir] TableFileName0`, `1`, …) is no longer a reason to wait: nothing loads it, so it is listed under **Breaks nothing, but points into 10.8**, with a **Fix them now** button.
- VPX Health Check: **Fix the folders** now also fixes that list. Each entry points at the migrated table (`Tables\<name>\<name>.vpx`), and entries whose table is not in 10.9 are dropped. The "Folders in VPinballX.ini" item lists the old entries until then.
- Ready to remove 10.8? The 10.8 Popper emulator has a **Hide the 10.8 emulator in Popper** button right there (a backup first; nothing is deleted).
- Ready to remove 10.8? VPinMAME registered inside the 10.8 folder now comes with the steps and your own folders: copy the VPinMAME folder next to the 10.8 folder (for example `C:\vPinball\VPinMAME`), run `Setup64.exe` there and click Install, then run the check again.

## v2026.12.20.38

- Step 8 is now called **Table Audit & Testing**.
- Step 8's buttons have colours: **Audit all tables** is blue, **View Audit** green, and the downloads (audit report, audit logs ZIP, CSV) have a blue outline.
- **View Audit** opens the audit report as a page of its own in a new tab, with a **Download report** button at the top. **Download audit report** saves the same page as an HTML file. The report in step 8 that opens after **Audit all tables** has both buttons too.
- The report page uses the wizard's dark look, and prints on white.

## v2026.12.20.37

- The **Popper emulator** step now comes before the **VPX Health Check** (steps 5 and 6 swapped), so the Health Check also reviews the emulator the Popper step just wrote.
- Choices are remembered after the wizard restarts:
  - the Popper step's **Manual / Automatic** choice, which also shows its values or before/after again;
  - the Popper step's **I added the emulator by hand** and **I don't use Popper** boxes;
  - step 7's **Migration type** and **Advanced Options**, chosen before a scan.
- Install VPX 10.9: **Download it for me** is grey when you already have the newest build (it still downloads it again), and green when there is a newer one. The wizard now also knows the installed build when VPX 10.9 was installed without it, from VPX's own log (for example `10.9.0 Beta Rev. 7328`).

## v2026.12.20.36

- Test in 10.9: **Audit report** sorts every table's audit findings by cause and names the tables in each group. **Check first** covers tables that loaded empty, errors while loading (a checksum mismatch), duplicate declarations in the script (with the names), sounds that can't be played, the old VideoCap API, lights with a negative intensity, VPinMAME without `vpmInit`, static primitives the script changes, a missing cabinet backdrop, and anything else VPX reports that the wizard doesn't know yet. **May stutter** covers `Execute` in the script, the tables with the most fast timers, and the largest GPU memory needs. **Safe to ignore on a cabinet** gives the counts for stereo sounds, storage formats, images that can't be GPU-compressed, VR-only looks and desktop backdrops. The report opens by itself when **Audit all tables** finishes, and **Download report** saves it as an HTML page.
- The audit-log ZIP has the same report as `audit-report.md`.

## v2026.12.20.35

- VPX Health Check: every path in the 10.9 emulator is also checked for how it is written: a folder repeated (`...\Visual Pinball X\Visual Pinball X`), not a full path, no `\` after the drive letter, a network path without a share name, quotes, spaces at the start or end, `/` instead of `\`, `\\` in the middle, a trailing `\`, characters Windows does not allow. A network share must end in the same folders as its local folder, and is flagged when its local folder is empty. The Games Folder must be inside the Launch EXE Folder in the unified layout. The launch script must start the 10.9 program, with `-PrefPath` when the layout needs it. Each problem says why.
- On the cabinet, the Health Check also looks for each local folder and the launch script's program on disk (not when the wizard runs remotely: `C:\` there is another PC's drive).
- An emulator added by hand under another name is checked too, when its Games Folder, Launch EXE Folder or launch script points into the 10.9 install. The Fix button only writes `Visual Pinball X 10.9`; the others are fixed in Popper's setup.
- A yellow notice at the top of every page says when the 10.9 emulator has paths to fix; click it to open the Health Check.
- The Network tab's fields are named as Popper names them (Games Folder UNC, Roms Folder UNC, Media Dir UNC).

## v2026.12.20.34

- VPX Health Check: checks the **Visual Pinball X 10.9** emulator in Popper. Every field that does not point at the 10.9 install is listed with what it is now and what it should be (Launch EXE Folder, Games, Roms and Media folders, launch and close scripts, the Network tab's shares), and so is any other field that still names a 10.8 folder. **Fix the 10.9 emulator** backs up `PUPDatabase.db` and writes the corrected values; the 10.8 emulator is not touched. Running the Health Check also tests that each network share opens from the PC the wizard runs on (5 seconds at most per share). The Popper step uses the same check.
- Popper emulator, Automatic: the **Media folder** no longer gets `Visual Pinball X` twice. 2026.12.20.32 fixed this for the command line and the install only, not for the wizard's own Popper step. The Health Check above finds and fixes an emulator written with the doubled folder.

## v2026.12.20.33

- Popper emulator: the **Network** tab's shares (Games, Roms and Media folder UNC) now follow the 10.9 folders. They were copied unchanged from the 10.8 emulator, so the Games share still pointed at the 10.8 tables (for example `\\arcade-pin\vPinball\VisualPinball\Tables` instead of `\\arcade-pin\vPinball\VPinballX\Tables`). The ROM share is left empty, like the 10.9 emulator's ROM folder, and a share the wizard can't work out is kept and named in the step's notes. Running the Popper step again corrects an emulator added by an earlier build.

## v2026.12.20.32

- Popper emulator: the **Media folder** value no longer has `Visual Pinball X` twice (`...\POPMedia\Visual Pinball X\Visual Pinball X`) when the cabinet folders already point at the emulator's media folder, which is what Auto-Discover finds. The command line's Popper step had the same fix.
- Choose your layout: a layout that comes from the saved settings (VPX 10.9 installed before the wizard) is now shown as chosen, with its folder.
- README: screenshots of the steps.

## v2026.12.20.31

- Audit: findings are now sorted into **to check** (may break or misbehave: script errors, sounds that can't be played, a table that loaded empty or failed its checksum), **may stutter** (very fast timers, `Execute` in the script, 4 GiB or more of GPU memory) and **notes** that are safe to ignore on a cabinet (stereo table sounds, storage formats, desktop and VR only). The step 8 filters are now "Audit: to check" and "Audit: may stutter", and each table's findings list the ones to check first. Tables audited before are sorted again from their logs. On a 176-table cabinet this went from 150 tables "with errors" to 48 to check.
- Audit: the VPX build that ran each audit (for example `10.9.0 Beta Rev. 7328`) is read from the log, so it shows even when the wizard did not install VPX 10.9 itself. The audit-log ZIP's `summary.csv` and the checklist CSV have the new columns.

## v2026.12.20.30

- Test in 10.9: **Download audit logs (ZIP)** puts every table's audit log, a `summary.csv` (status, errors, warnings, your result, findings per table) and a `README.txt` explaining the files into one ZIP, ready to upload to an AI for analysis.

## v2026.12.20.29

- Removed the original three-stage page (`/legacy`) and the code that showed it inside the wizard. Every step is the wizard's own page.

## v2026.12.20.28

- Steps 1 and 7 are now the wizard's own pages (tested on the cabinet), on main too. The old page inside step 7 is no longer used. Everything from 2026.12.20.27 is included.

## v2026.12.20.27

- Migrate tables: the step now says which 10.8 tables are not in 10.9 yet and why (not selected, not part of the last scan, scan or copy failed), in a **Not migrated yet** table. A table you do not want in 10.9 can be **left out**; the step is then Done (and can be put back). The step summary names the missing tables.
- When some tables are migrated and some are not, a yellow notice at the top of every page says how many (for example "175 of 176 tables migrated. 1 not migrated yet: …"); click it to open step 7.
- Every step: the **To do** list now sits in the header, between the title and Next, so the page starts higher.

## v2026.12.20.26 (branch native-steps, for testing)

- Same as 2026.12.20.25 on main, plus the native step 7: **Migration type** (Hardlink / Copy / Move) can now be chosen before a scan too (the choice was lost before), and the hardlink note sits under it as plain information.

## v2026.12.20.25

- Migrate tables: the To do list has **Scan the tables** before **All tables migrated**. The "Copy, hardlink or move" box is now **Migration type**, and the hardlink note is plain information text instead of a highlighted warning.
## v2026.12.20.24 (branch native-steps, for testing)

- Same as 2026.12.20.23 on main, plus the native steps: in step 7 the options are under a collapsible **Advanced Options** in two columns (**Exceptions**, **Extras**), and **Download HTML and CSV reports** saves both to your Downloads folder with the same table as the page.

## v2026.12.20.23

- The scan report downloads in the browser, like the checklist CSV: **Download HTML and CSV reports** saves `vpx-migration-report-<date>.html` and `.csv` to your Downloads folder. The HTML report has the same table as step 7 (summary cards, search, filters, Table, Size, ROM, PuP pack, Action with USER ACTION NEEDED / FIXED BY APP, Table info, Missing); the CSV has the same columns.
- Step 7: the options are under a collapsible **Advanced Options** (closed until you open it), in two columns: **Exceptions** and **Extras**.

## v2026.12.20.23-native (branch native-steps, first test build)

- Steps 1 and 7 are now the wizard's own pages instead of the original page shown in a frame. Step 1: cabinet folders as cards (status, Browse with a folder browser that also works from another PC, Auto-Discover with an optional backup drive, more folders folded). Step 7: Migration options (exceptions and extras), Copy / Hardlink / Move as three cards, Scan, then the scan results in the wizard's own table (summary cards, search, sort, filters, select shown / clean only, Action / Table info / Missing columns, the files of each table folded) and Migrate selected / Save reports. Both call the migrator's own scan and migrate code, so the results are the same.
- The original page is no longer linked from the wizard (it stays at `/legacy` for now, as a fallback while this is tested).

## v2026.12.20.22

- Move never takes Popper's files away: Popper media (PinUPSystem\POPMedia) and PuP packs (PinUPSystem\PUPVideos) are copied, not moved, so Popper keeps working and VPX 10.9's own frontend also has the media. With Hardlink they are linked as before (no extra space). The Move card and the "Skip Popper media" text say so.

## v2026.12.20.21

- Headings follow the Ltek design guide: step titles larger and bold with the step number in the accent colour; the step summary on its own line under the title; section headings (To do, Where is the wizard running?, Cabinet folders, Migration options, Advanced details ...) in the accent colour, UPPERCASE and letter-spaced; group subtitles (Migration Option Exceptions, Extras) in the accent colour, mixed case, with a thin divider; each section box has an accent bar on the left.

## v2026.12.20.20

- Migrate tables: the scan options are now **Migration options**, in two groups. **Migration Option Exceptions**: unticked means everything is migrated the VPX 10.9 way; tick one only to keep something out (Skip Popper media, Skip Popper Menu media, Skip tables Popper hides, Skip parent ROM zips, Skip DMD positions from 10.8, Start high scores and table saves fresh). **Extras**: off unless you want them (Also scan subfolders, Check every copied file, Make Nixie DMD layouts, Update DMD settings in tables already in 10.9). Each says what it does in plain words.
- New defaults in the wizard: tables Popper hides (IgnoreFileScan) are migrated too, and DMD positions from 10.8's DmdDevice.ini are carried over. The command line keeps its old defaults.

## v2026.12.19.19

- Migrate tables, scan results: the "Action Needed" column is now **Action**, and each line is marked **USER ACTION NEEDED** (red: you have to do or check something) or **FIXED BY APP** (green: the wizard handles it during the migration). "Info Notes" is now **Table info** (for your information only). Every note has a short, plain text; hover for the full note.
- Missing: a missing backglass is only reported when the table also has no PuP pack ("backglass and PuP pack (the table has neither)"); most tables have one or the other. The filter is now "No Backglass or PuP".
- Migrate tables: the hardlink note is at the top and says what it really means: hardlinks move and break nothing; the shared files (table, script, backglass, ROMs, PuP videos, music, media) are one file in both versions, so changing one of them for 10.9 changes it for 10.8 too and may not work there. Table settings, high scores and other files VPX changes (.ini, .nix, nvram, cfg, .info) are always separate copies. The step's details section is now **TABLE INFO DETAILS** and explains the columns.
- The Post-Migration Checklist moved from Migrate tables to **Test in 10.9** ("After migrating: check these"), without the items steps 4 to 6 already cover (install, settings, DOF, Popper emulator). Ticks are saved with your progress.

## v2026.12.19.18

- Fix: VPX Health Check said "[RecentDir] LoadDir points at …\Tables, which does not exist" when LoadDir already was the 10.9 Tables folder, which simply does not exist until step 7 creates it, and **Fix the folders** then had nothing to change. The 10.9 Tables folder is no longer reported as missing.
- The "Folders in VPinballX.ini" box now sits directly under the To do list (it was below the Health Check).
- Popper emulator: when the 10.9 emulator row points at the old folders and has no wizard note (an older Popper database, or a row added by hand), Automatic now updates that one row instead of adding a second one with the same name.

## v2026.12.19.17

- Versions now follow the Ltek scheme `YYYY.MM.DD.BUILD` (the build number continues from 1.0.7-ltek.16). The version is in `vpx109_version.py` (upstream's `__version__` line is left as it is, so merges stay clean), shows next to the title at the top, and git tags carry no `v`. The update check compares both schemes correctly.
- Fix: a moved install was not found when its `vpx-wizard-install.json` was not moved with it. It is now found by the exe plus its `VPinballX.cmd` or `Settings\10.9` folder, and Install shows **Changed** (red) with **Use <folder>** even when the progress file has no history yet.
- Progress carried over from a moved install: the old progress file found next to the moved install (or in the old install folder) is merged in once, filling in what the newer copy does not have yet (the newer copy wins where both have something).
- Find the cabinet: when the 10.8 folders are not set, or are gone, Auto-Discover runs by itself once when the wizard starts, saves what it finds in the wizard's config, and step 1 says so.
- "Your choices so far" shows the layout also when it comes from the config.

## v1.0.7-ltek.16

- Progress file in two places: next to the wizard (beside its migrate_vpx109.ini) and in `%APPDATA%\VPinballX\VPX Migration Wizard`. Both are written on every save, with a save counter; on start the newest copy is used, so moving or renaming the install folder no longer loses progress. An older copy in the install folder (where it lived before) is still read once to carry progress over.
- Steps that were done and no longer are now show **Changed**: a red chip, a red border, and a note with what the step said before and what it finds now (Find the cabinet, Choose your layout, Install, VPX Health Check, Popper emulator). The wizard checks this every time the page opens.
- Moved install: if VPX 10.9 is no longer in the install folder, the wizard looks in the folders next to it and below it for its own install and offers **Use <folder>** (one click; nothing is moved or installed).
- VPX Health Check: a new To do item checks that `[Frontend] TableFolders` and `[RecentDir] LoadDir` in VPinballX.ini point at the 10.9 Tables folder, and **Fix the folders** sets them (other existing folders are kept, a dated backup is made first).
- Popper emulator: if the wizard's 10.9 emulator row still points at old folders, the step asks you to run Automatic again (which updates that row).
- Choose your layout now suggests a subfolder named `VPinballX` (like VPX's own `%APPDATA%\VPinballX`) inside the folder that holds your 10.8 install and Popper, instead of that folder itself (`VPinballX-10.9` when the name is taken). The Default layout suggests the same program folder and a `VPinballX Tables` folder next to it.

## v1.0.7-ltek.15

- VPX Health Check step: **Settings file clean-up**. Lists settings in VPinballX.ini that are written more than once (same name with different capitals, often carried over from 10.8 or the Windows registry), sections written twice the same way, and settings VPX 10.9 no longer reads (PBWRotationValue, BAMHeadTracking). VPX reads names without regard to capitals and uses the last line, so the clean-up keeps exactly that line: nothing changes in how VPX behaves. Each item shows the lines found and what stays; tick the ones to clean, a dated backup is made first, VPX must be closed. A new To do item in the step tracks it.

## v1.0.7-ltek.14

- Scan options: every option now also says when it is recommended. "Include Popper media" says what it really does per transfer mode: with Copy a second copy (disk space), with Hardlink the same file under a second name (no extra space), and with Move the files leave POPMedia so Popper loses them.

## v1.0.7-ltek.13

- The wizard stops by itself when you close its browser page, so the command window of `run_migrator_ui.bat` closes too. Every open page (the wizard and the original page) tells the server it is open; the server stops about 15 seconds after the last page is closed (a reload is fine), or after 3 minutes without any page (browser crashed, PC asleep). It never stops while a scan, migration, install, download or audit is running. `--keep-running` turns this off.

## v1.0.7-ltek.12

- New **Check for wizard update** button at the top: compares this wizard with the newest one on GitHub (GitHub releases of Ltek/vpx-migration-wizard, and the ZIPs posted on its `release-files` branch). If a newer one is there, **Download it** saves the matching ZIP (portable or scripts, whichever you run) to your Downloads folder, checked against GitHub's SHA-256 when GitHub lists one, else by size. The running wizard is not replaced: stop it, unzip the new one over its folder (that keeps `migrate_vpx109.ini`) and start it again. Progress and tables are not in the wizard's folder, so they are kept.

## v1.0.7-ltek.11

- Fix: Review Plan with VPX 10.9 already installed and no zip entered showed "Error: Choose the VPX 10.9 release zip". It now says which version is installed and that there is nothing to plan until you pick a newer zip; the button is not yellow then.
- Install step: the newest GitHub release is compared with the installed version ("You have this version" or "this is an update").
- The zip field is pre-filled with the last zip only while that file still exists. An empty plan no longer shows filter buttons and "0 plan rows".

## v1.0.7-ltek.10

- Advanced details cleaned up on every step: the repeated "About this step" list is gone (the To do list already says it), each step keeps only what is not shown elsewhere, in shorter text, and a step with nothing extra (Find the cabinet, when the wizard runs on the cabinet) has no Advanced section.

## v1.0.7-ltek.9

- Step 5 is now **VPX Health Check**. The first-start notes for VPX 10.9 are at the top of the step (no longer under Advanced details).
- Screens: step 5 shows the screens found (from Windows, or from Popper's PinUpPlayer.ini with what Popper uses each for) and whether a real DMD is switched on (VPX 10.9's DMDUtil plugin or the 10.8 DmdDevice.ini). You confirm the setup: one to four screens, and whether the DMD is a real DMD. The Health Check then marks each fix Recommended, Optional or Not needed for your screens, with the reason (for example, the topper priorities are not needed without a topper, and the ScoreView fixes are optional with a real DMD), and the step counts only the fixes recommended for your setup.
- Display outputs in VPinballX.ini that do not match the confirmed screens are listed with what to do (for example the ScoreView output switched off on a three-screen cabinet, or a topper window without a topper).
- Based on VPX 10.9.0's source: each extra output is Disabled, Floating or Embedded; the renderers on an output are tried from the highest Priority down and the first that draws something is shown; VPX's own setup wizard gives the extra screens in order to Backglass, ScoreView and Topper.
- The "n of 9 steps done" line and the "Original page" link are gone; "Your choices so far" sits directly under the step bar.

## v1.0.7-ltek.8

- Settings step: the Health Check results are a table: tick to fix, the setting (Recommended or Optional, and its section), why it matters, the values now, and the values after the fix. Recommended fixes are ticked; "Apply ticked fixes" asks for at least one.
- Install step: **Review Plan** (was Preview) is yellow until you tick **Plan Reviewed & Approved** (was "I reviewed the plan"), then green. The tick box only works once a plan without errors is shown, and changing the zip clears it.

## v1.0.7-ltek.7

- Step header: **Next** (row 1) and "I did this another way: mark it done" with its note (row 2) now sit at the far right of the step's title row. The Back and Re-check buttons are gone (click any step in the bar; every action re-checks the step, and "Re-check everything" stays at the top).
- Step 1, cabinet folders: one bordered card per folder in columns, each with its status; the install, settings and Tables folders (chosen in step 3) and the 10.9 tip are no longer repeated there; the backup-drive field is labelled.
- Step 7: what the wizard finds in the 10.8 Tables folder is a table: what was found, what it could cause, what to do, and the list of files (folded). .vpx files that only sit in FlexDMD / UltraDMD folders are called out as most likely DMD content.
- Scan options: one row per option, each with a sentence on what it does.
- Install preview: the "under the install folder (Baller layout)" lines are one information line naming the 10.8 folders, no longer a warning per subfolder.
- Duplicate headings removed: the embedded boxes keep one title each (Cabinet folders, Scan options, Copy, hardlink or move) without the old 1. / 2. / 3. numbers, and the wizard no longer adds its own heading above them.

## v1.0.7-ltek.6

- Wizard page reorganised: the title and step bar stay at the top while you scroll. Each step button shows a colour chip on its first row (green Done, yellow To do) and gets a green border when the step is done.
- Each step panel now reads top to bottom: the To do list, where every item says what to decide or do for it; the controls for that decision; then Back / Next. Larger results (folder boxes, plans, checklists) follow below, and background text, previews and "what the wizard found" are in a collapsed **Advanced details** section (its open/closed state is remembered per step). The separate "Information to gather" and "Decisions" boxes are gone.
- **Next** is green only when the step is finished; otherwise it has red text and a red border, and clicking it says what is still to do.
- Choose your layout: clicking Default or Unified saves the choice (the "Use this layout" button is gone). Folder changes are checked as you type and saved when you leave the field or press Enter, only if they pass the checks. The status line under the folders shows any problem, hardlink possibility and free space; the folder tree and launch line moved to Advanced details.

## v1.0.7-ltek.5

- Fix: a step showed **Done** while an item in its To do list was still open. A step is now Done only when its whole To do list is (or you marked it done by hand); otherwise the summary says what is left.
- Step 1 no longer pre-selects "On the cabinet": you choose where the wizard runs, and the step stays To do until you do (until then the wizard still behaves as if it runs on the cabinet). The summary strip shows "not set" until then.
- Step 1 has an "I don't use PinUP Popper" box, so the step can finish on a cabinet without Popper (the same setting as in the Popper step).
- The Popper step's first item now reads "Popper database found, or Popper not used".

## v1.0.7-ltek.4

- New step 3, **Choose your layout**: Default (VPX's own: program folder, settings in `%APPDATA%\VPinballX\10.9`, tables in a folder you pick, no `-PrefPath`) or Unified (program, `Settings\10.9` and `Tables` under one top-level folder). The wizard looks at the PC (your 10.8 install, Popper, an existing 10.9, drive and free space), suggests folders and says which layout fits; every folder can be edited, on any drive. A preview shows the folder tree, the launch line, whether hardlinks are possible and any problem before anything is saved. Choosing writes nothing and moves nothing; a different drive only switches the table step to Copy. The choice is saved in `migration-status.json` and the config (`[vpx109] pref_path = APPDATA` means Default).
- The install, settings, Popper, audit, migrate and "safe to delete 10.8?" steps follow the chosen layout (settings in AppData, audit logs and the status file in `%APPDATA%\VPinballX` for Default; no launcher for Default, a Desktop shortcut to the exe).
- Install step: explains that VPX 10.9 for Windows is a ZIP, looks up the newest 10.9 release on GitHub (name, beta flag, size, SHA-256), can download it to your Downloads folder, and checks any chosen zip's SHA-256 against GitHub's (a mismatch blocks the install; offline just means "could not check").
- Settings step explains VPX 10.9's own first-start setup wizard.
- "Safe to delete 10.8?" flags a VPinMAME that Windows has registered inside the 10.8 folder (the 10.9 PinMAME plugin falls back to it for tables without their own `pinmame` folder).
- The checklist hint for high scores mentions `user\VPReg.ini` (written by 10.9; `VPReg.stg` is still read).
- Migrate step notes `.vpx` files in subfolders the scan skips and table names that exist in more than one folder.
- The status file keeps its place when the install folder appears after the first steps were saved.
- 9 steps now; saved progress keeps working.

## v1.0.7-ltek.3

- The first page is now the wizard. The eight steps run across the top with Done / To do / Needs attention, a "n of 8 done" line, and a summary strip of the choices made so far. Click a step to see its panel: **To do** (items that tick themselves from what the tool can see), **Information to gather** and **Decisions**, then that step's controls and Back / Re-check / Next. It opens on the first step that is not done and remembers the last one.
- "Find the cabinet" is now step 1 and "Before you start" step 2 (step ids and saved progress are unchanged).
- Steps 1 and 6 show the original scan and migrate page inside the step, restyled for reading (larger text, higher contrast). The original page is at `/legacy`; `/guide` redirects to `/`.
- Any step can be marked done by hand, with a note ("Done (by you)").
- Step 1 asks where the wizard runs: on the cabinet, on this PC with the cabinet on a mapped drive or share, or on a backup copy. For the last two, the steps that change the cabinet (install, `VPinballX.ini` fixes, Popper changes, audit) are switched off in the page and refused by the server, and the Popper values are shown with the cabinet's own paths (a drive-letter map you enter). Not verified on a real cabinet.
- A mapped network drive or UNC path now counts as off-cabinet in the Health Check.
- Fixed the placeholder text in the original page (`C:\vPinball`, `\10.9`), which showed a stray character.

## v1.0.7-ltek.2

- Popper: "Hide the old 10.8 emulator" (guide step 5) sets only `Visible = 0` on your legacy Visual Pinball emulator rows after a backup, so you can delete 10.8 without Popper still listing it. Nothing is deleted; Popper must be closed.
- Audit after a migration (opt-in checkbox in the guide's checklist): when a migration finishes, the tables it added are audited in the background if VPX 10.9 is installed and VPX / Popper are closed.

## v1.0.7-ltek.1

- Copy of sharkusk/vpx109-migrator (upstream commit 9b0b445) published as VPX Migration Wizard.
- Removed `.github/` (the Windows ZIP is built locally with `tools/package.sh`).
- Single-folder layout: `[vpx109] root / pref_path` in `migrate_vpx109.ini`, `--vpx109-root`, `--vpx109-pref-path`, and two fields in the web page. A root alone means settings in `<root>\Settings\10.9`.
- `VPinballX.ini` is looked for in this order: the file you give, `<pref_path>\VPinballX.ini`, `%APPDATA%\VPinballX\10.9`. The old "next to the Tables folder" fallback is gone: a `VPinballX.ini` beside the exe switches VPX to the shared-folder layout.
- Health Check warns about a `VPinballX.ini` next to the exe and about VPX started without `-PrefPath`; a file you supply from somewhere else can be saved as the settings file VPX reads (existing file kept as `.bak-<stamp>`).
- Checklists, Popper notes and the Tables folder suggestion use the configured folders and launch line.
- Path-length check at scan time: a table with a destination path of 260 characters or more (the temporary name used while copying counts too) gets an "Action needed" note naming the longest path, is left unticked, and shows under a "Path too long" filter.
- Copy checks: copied play-state files (nvram, cfg, ini, VPReg.stg, .info, alias.txt) are compared by SHA-256 before they replace anything; other copies are compared by size, or by SHA-256 with `--verify-all-copies` / the "check every copied file" option. A failed check leaves nothing under the final name and counts as a failed transfer. After a hardlink the tool confirms both names are the same file.
- Install: `--install-vpx109 ROOT --vpx109-zip FILE` (dry run, `--execute` to apply). Accepts only `VPinballX-10.9.*-windows-x64-Release.zip` with `VPinballX_BGFX64.exe` at the top and shows its SHA-256. Unpacks safely (no entries outside the staging folder), keeps `Settings\` and `Tables\` on update and moves the replaced program files to `_previous\<version>\`, puts the old program back if the install fails, seeds `Settings\10.9\VPinballX.ini` (AppData 10.9, then an older AppData version, then the 10.8 file, else a minimal file), merges Tables / PUP / DOF folders with a backup, writes `VPinballX.cmd` (with `-PrefPath`) and a desktop shortcut, and saves `[vpx109]` in the config. Refuses while VPX or Popper run, and when the folder is inside a 10.8 folder or contains one (the Baller layout `VisualPinball` + `PinUPSystem` is allowed and never written).
- Popper emulator values (manual) are printed after the install.
- Popper emulator, your choice: `--popper-emulator manual` (default) prints the values to enter yourself; `--popper-emulator auto` backs up `PUPDatabase.db` (and any -wal/-shm), checks the copy, clones your 10.8 VPX emulator row, changes only the columns that must differ, shows the full before/after, and writes one row only after you confirm (`--execute`, `--yes` to skip the question). The row is re-read and the database integrity-checked afterwards; on any failure the backup is put back. A second run updates the row the wizard added, never another. Refuses while Popper runs, and falls back to manual when the launch script is not recognised. `--restore-popper-db FILE` puts a backup back.
- Safe to delete 10.8? `--check-10.8-removal` (read-only; writes only `<root>\removal_check.html`). Sorts every 10.8 file into linked (same file in 10.9), copied (identical copy, or play-state the migrator copied) and only-in-10.8; lists tables not migrated yet; finds what still points into the 10.8 folder (the 10.9 `VPinballX.ini`, per-table `.ini` files, Popper emulators, the DirectOutput `GlobalConfig_B2SServer.xml`, links under the install folder); lists what must not be deleted with it (PinUPSystem, POPMedia, PUPVideos, DirectOutput) and, in the Baller layout, the one subfolder that is safe. Answers yes / not yet and how much space deleting frees.
- DOF wording: the checklist no longer offers renaming `Config` to `directoutputconfig`; it recommends the junction, explains it is a second name for `Config`, and warns that renaming breaks DOF for 10.8.
- Migration guide: a new page `/guide` (button on the main page) and `--guide` in the terminal. Eight steps (before you start, find the cabinet, install, settings, Popper emulator, migrate tables, test in 10.9, ready to remove 10.8) each show Done / To do / Needs attention with a one-line summary and a Re-check button. Progress is saved in `migration-status.json` in the install folder (kept when the tool is updated). Large sections are collapsible and remember whether you left them open.
- Table checklist (step 7): one row per migrated table with "Played in 10.9" (read from the `VPX` block 10.9 writes into the table's `.info`, not from the copied Popper numbers), Pass / Fail, thirteen problem boxes (won't load, ROM, DMD, backglass, PuP pack, colorization, sound, DOF, controls, graphics, high scores, Popper launch, other) each with a "where to look" hint, a note, and a "10.8 and 10.9 differ" marker for linked files that quietly separated. Ticking a problem on a table that was not tested marks it Fail. Filters with counts (result, problem, audit, differs, notes), search, sort, and CSV export.
- The install, Health Check, Popper (manual or automatic, with before/after and confirmation) and "safe to delete 10.8?" steps run from the guide page, with a progress bar for long jobs.
- Automatic table audit: runs VPX 10.9's `-Audit` on a table (without playing it) from the guide's checklist ("Audit" per table, "Audit all tables"), one at a time with a two-minute timeout, using a separate settings folder `<root>\Settings\audit` (a copy of `VPinballX.ini` with logging on) so your real settings and log stay untouched. Findings are counted (errors / warnings), the full log is saved as `<root>\Audit\<Table>.log`, and the result shows in the checklist with filters. Unchanged tables are skipped. The audit only informs: Pass / Fail stays your verdict. How `-Audit` behaves on a real cabinet (exits by itself, no window, time per table, log format) is not verified yet, so try one table first.
- README rewritten for the wizard (Quick Start, the guide, single-folder install, hardlink cautions, "safe to delete 10.8?", new CLI flags); sharkusk's credit stays at the top.
- Release ZIPs are built locally: `tools/package.sh` (or `tools\package.ps1` on Windows), with `--portable` / `-Portable` for the Windows ZIPs that bundle the Python.org embeddable runtime (and an LGPL FFmpeg variant). Output goes to `release/`.
- `--version` reports `vpx-migration-wizard`.
