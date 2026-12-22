#!/usr/bin/env bash
# Builds download/GlowyLegion.zip, the file Decky installs.
set -euo pipefail
cd "$(dirname "$0")/.."
pnpm run build
rm -rf out && mkdir -p "out/Glowy Legion/dist"
cp main.py plugin.json package.json LICENSE README.md "out/Glowy Legion/"
cp dist/index.js "out/Glowy Legion/dist/"
mkdir -p "out/Glowy Legion/py_modules/glowy"
cp py_modules/glowy/*.py "out/Glowy Legion/py_modules/glowy/"
cp -r movies "out/Glowy Legion/"
(cd out && python3 -m zipfile -c GlowyLegion.zip "Glowy Legion")
mkdir -p download && cp out/GlowyLegion.zip download/
echo "download/GlowyLegion.zip"
