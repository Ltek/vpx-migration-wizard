#!/usr/bin/env bash
# Build the release ZIPs into release/ (git-ignored).  Replaces upstream's GitHub Actions workflow.
#
#   tools/package.sh            scripts-only ZIP (needs Python 3.9+ on the PC)
#   tools/package.sh --portable also the Windows portable ZIPs (downloads the Python.org embeddable
#                               runtime and the LGPL FFmpeg build; needs curl and unzip)
#
# The version comes from VERSION in vpx109_version.py (Ltek scheme YYYY.MM.DD.BUILD).
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_EMBED_URL="https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
FFMPEG_LGPL_URL="https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-lgpl.zip"

VERSION="$(python3 -c "import re;print(re.search(r'^VERSION = \"([^\"]+)\"', open('vpx109_version.py').read(), re.M).group(1))")"
FILES=(migrate_vpx109.py migrate_vpx109_ui.py vpx109_layout.py vpx109_install.py vpx109_popper.py
       vpx109_finish.py vpx109_wizard.py vpx109_guide_page.py vpx109_audit.py vpx109_choose.py vpx109_displays.py vpx109_selfupdate.py vpx109_autostop.py vpx109_iniclean.py vpx109_version.py vpx109_notes.py vpx109_report.py vpx109_audit_report.py vpx109_popper_move.py vpx109_nix.py vpx109_tableini.py vpx109_b2sart.py vpx109_pupdmd.py vpx109_medialoop.py vpx109_winlog.py vpx109_history.py vpx109_recheck.py vpx109_refresh.py vpx109_popper_add.py vpx109_fsops.py vpx109_space.py vpx109_dbbackup.py vpx109_diag.py vpx109_proc.py vpx109_info.py
       run_wizard.bat run_wizard_console.bat run_wizard_cli.bat run_migrator_ui.bat README.md CHANGELOG.md LICENSE)

for f in vpx109_*.py; do
  case " ${FILES[*]} " in *" $f "*) ;; *) echo "$f is not in FILES: the ZIP would miss it" >&2; exit 1;; esac
done
for f in "${FILES[@]}"; do [ -f "$f" ] || { echo "missing $f" >&2; exit 1; }; done
python3 migrate_vpx109.py --self-test >/dev/null
python3 migrate_vpx109_ui.py --self-test >/dev/null 2>&1

rm -rf build release
mkdir -p build release
NAME="vpxwiz-$VERSION"

mkdir -p "build/$NAME"
cp "${FILES[@]}" "build/$NAME/"
(cd build && python3 -c "import shutil,sys;shutil.make_archive('../release/$NAME-scripts','zip','.','$NAME')")
echo "built release/$NAME-scripts.zip"

if [ "${1:-}" = "--portable" ]; then
  command -v curl >/dev/null && command -v unzip >/dev/null || { echo "--portable needs curl and unzip" >&2; exit 1; }
  curl -fsSL -o build/python-embed.zip "$PYTHON_EMBED_URL"
  curl -fsSL -o build/ffmpeg-lgpl.zip "$FFMPEG_LGPL_URL"
  PORT="$NAME-portable"
  mkdir -p "build/$PORT/python"
  cp "${FILES[@]}" "build/$PORT/"
  unzip -q build/python-embed.zip -d "build/$PORT/python"
  # let the embedded Python import the sibling modules in the parent folder
  for pth in build/"$PORT"/python/python*._pth; do printf '..\r\n' >> "$pth"; done
  cp -r "build/$PORT" "build/$PORT-ffmpeg"
  mkdir -p "build/$PORT-ffmpeg/tools"
  unzip -q build/ffmpeg-lgpl.zip -d build/ffmpeg-extract
  cp "$(find build/ffmpeg-extract -name ffmpeg.exe | head -1)" "build/$PORT-ffmpeg/tools/ffmpeg.exe"
  LIC="$(find build/ffmpeg-extract -name LICENSE.txt | head -1 || true)"
  [ -n "$LIC" ] && cp "$LIC" "build/$PORT-ffmpeg/tools/FFMPEG_LICENSE.txt"
  printf '%s\r\n' "This bundle includes an unmodified LGPL build of FFmpeg (tools\\ffmpeg.exe)" \
    "used solely as an external CLI tool for optional MP4->PNG frame extraction." \
    "Source & build scripts: https://github.com/BtbN/FFmpeg-Builds" \
    "Upstream FFmpeg source: https://ffmpeg.org/download.html" > "build/$PORT-ffmpeg/tools/FFMPEG_NOTICE.txt"
  for d in "$PORT" "$PORT-ffmpeg"; do
    (cd build && python3 -c "import shutil;shutil.make_archive('../release/$d','zip','.','$d')")
    echo "built release/$d.zip"
  done
fi
rm -rf build
