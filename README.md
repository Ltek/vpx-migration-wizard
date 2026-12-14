# migrate_vpx109.py

Copy a Visual Pinball 10.8 cabinet, with PinUP Popper media, into the per-table folders VPX 10.9 expects.

The script reads tables, ROMs, music, PuP packs, and Popper media. It does not modify the Popper database or DOF. It leaves the 10.8 install in place unless you pass `--execute --move`.

## Quick start (guided wizard or editable config)

Run with no arguments on a terminal (or pass `--interactive`) to launch the guided setup wizard:

```
python migrate_vpx109.py
```

Or auto-discover your cabinet paths and generate an editable `migrate_vpx109.ini` first:

```
python migrate_vpx109.py --init
# (Or scan a specific backup drive / root folder:)
python migrate_vpx109.py --init --scan-root "E:\Pinball Backup"
```

Edit `migrate_vpx109.ini` if any path or option needs adjustment (it also supports `[exclude]`, `[rom_overrides]`, and `[pup_overrides]`). Subsequent runs automatically load `./migrate_vpx109.ini` (use `--config <file>` for another file, or `--no-config` to ignore it). CLI flags always override the config file.

## Preview first

```
python migrate_vpx109.py --dry-run
```

That writes both `migration_report.csv` and a filterable, offline `migration_report.html` next to the destination Tables folder (pass `--no-html` to skip the HTML report) and changes nothing else. The default destination is `C:\VisualPinball109\Tables`.

## Apply

```
python migrate_vpx109.py --execute
python migrate_vpx109.py --execute --move
python migrate_vpx109.py --execute --hardlink
```

`--execute` copies. `--move` moves a file only when one table uses it (shared ROMs, music, scripts, PuP packs, and `VPReg.stg` are still copied, and `--move` automatically downgrades to `COPY` if any table fails to scan). `--hardlink` hardlinks immutable files on the same drive to save disk space while still copying mutable state (`.nv`, `.cfg`, `.ini`, `VPReg.stg`, `.info`, `alias.txt`).

## Paths

With no flags, the script reads the Visual Pinball emulator row in `C:\PinUPSystem\PUPDatabase.db` and uses `EmuLaunchDir`, `DirGames`, `DirRoms`, and `DirMedia` when those folders exist. A row whose name contains `10.9` is not used as the source. Music, POV, Scripts, and User sit next to `DirGames`. VPinMAME is the parent of `DirRoms`. `PUPVideos` sits next to `POPMedia`. On Windows without a Popper database, the script falls back to the VPX/VPinMAME registry keys before using the built-in paths (`C:\Visual Pinball`, `C:\PinUPSystem`, and `C:\VisualPinball109\Tables`).

Any `--source-*` flag overrides the database. If you set `--source-vpx` or `--source-vpinmame` and leave a child flag unset, that child follows the parent you set. Pass `--source-popper-db` when the database is not in the default location.

## Options that change the copy

- `--empty-vpreg` writes an empty `user/VPReg.stg` for every table. By default, tables whose scripts call `SaveValue` or `LoadValue` receive a per-table split of `User/VPReg.stg` containing only their own registry entries when the table's key can be isolated, falling back to a copy of the shared registry otherwise. Tables that never call those functions get an empty registry either way.
- `--no-split-parents` copies only the ROM zips named by the script (including conditional and commented-out alternate ROMs). By default, split PinMAME sets also copy their parent zip using `PinMAME -listclones` (on Windows), `VPinMAME/gamelist.txt` game-family matching, or a prefix/size heuristic fallback.
- `--parked-b2s .BG` restores an exact-stem parked backglass to `<TableName>.directb2s`. The default extension is `.BG`. A real `.directb2s` is left in place.
- `--include-tests` also migrates tables listed in the emulator `IgnoreFileScan` field. Those names are skipped otherwise.
- `--recursive` also scans subfolders under `--source-tables` for `.vpx` files.
- `--skip-menu-media` skips Popper's `Menu` folder instead of copying per-table `Menu` media.
- `--only "Table Name"` limits the copy to one table. Repeat the flag for several. The share scan still covers the whole cabinet.

Popper media folders other than `System` (and `Menu` if `--skip-menu-media` is passed) are copied, matching both the `.vpx` filename stem and Popper's `GameName` (plus multi-file `(1)` suffixes). Known types keep the VPX 10.9 names (`(Backglass) Table Name.ext`). Any other folder keeps its own name.

Install `olefile` (`pip install -r requirements.txt`) to read table scripts directly and split `VPReg.stg` per table. `vpxtool` is optional (pass `--vpxtool` to prefer it).
