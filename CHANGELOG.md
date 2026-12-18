# Changelog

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
