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
 --add-data 'app/*.npz:.' --add-data 'app/models.json:.' --add-data 'app/icon.ico:.' app/main.py
APP=dist/FischAI.app
codesign --verify --deep --strict "$APP"
"$APP/Contents/MacOS/FischAI" --self-test
"$APP/Contents/MacOS/FischAI" --ui-test
mkdir -p disk
ditto "$APP" disk/FischAI.app
ln -s /Applications disk/Applications
cp MAC.md KOZOSSEG.md disk/
hdiutil create -ov -format UDZO -volname 'Fisch AI' -srcfolder disk "dist/FischAI-$(python -c 'from version import VERSION;print(VERSION)')-$(uname -m).dmg"
