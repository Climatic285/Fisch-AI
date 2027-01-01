#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/app" OPENBLAS_NUM_THREADS=1
python -m pip install -r app/requirements.txt pyobjc-framework-Quartz==11.1 pyinstaller==6.15.0
python -m unittest discover -s app
python -m unittest discover -s tests
python app/main.py --self-test
python app/main.py --ui-test
python - <<'PY'
from PIL import Image
im=Image.open('app/icon.ico').convert('RGBA')
im.resize((1024,1024),Image.Resampling.LANCZOS).save('app.icns')
PY
python -m PyInstaller --noconfirm --clean --onedir --windowed --name FischAI --icon app.icns \
 --osx-bundle-identifier hu.climatic285.fischai --collect-all mss --hidden-import mss.darwin \
 --exclude-module pystray --exclude-module torch --exclude-module ultralytics \
 --add-data 'app/*.npz:.' --add-data 'app/models.json:.' --add-data 'app/rod_catalog.json:.' --add-data 'app/icon.ico:.' app/main.py
APP=dist/FischAI.app
codesign --verify --deep --strict "$APP"
version=$(python -c 'from version import VERSION;print(VERSION)')
"$APP/Contents/MacOS/FischAI" --verify-version "$version"
"$APP/Contents/MacOS/FischAI" --ui-test
base="dist/FischAI-${version}-$(uname -m)"
# A macOS-compatible ZIP preserves the app bundle, symlinks and signatures.
ditto -c -k --sequesterRsrc --keepParent "$APP" "$base.zip"
unzip -tq "$base.zip"
python -c 'import auto_update,sys;auto_update.check_archive(sys.argv[1])' "$base.zip"
# DMG creation can hit transient DiskImages resource contention on CI.
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
ditto "$APP" "$stage/FischAI.app"
ln -s /Applications "$stage/Applications"
cp MAC.md KOZOSSEG.md "$stage/"
for attempt in 1 2 3; do
    if hdiutil create -ov -format UDZO -volname 'Fisch AI' -srcfolder "$stage" "$base.dmg" && hdiutil verify "$base.dmg"; then
        exit 0
    fi
    rm -f "$base.dmg"
    sleep $((attempt * 5))
done
echo "::warning::DMG creation failed after three attempts; verified app ZIP is available."
