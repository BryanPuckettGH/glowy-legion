#!/usr/bin/env bash
# Builds what Decky installs, once under each name the app ever had: download/GlowyLights.zip for
# everybody, and download/GlowyLegion.zip, because a copy that is still called Glowy Legion only
# takes an update with that name. The two differ in nothing but the folder and the name in plugin.json.
set -euo pipefail
cd "$(dirname "$0")/.."
pnpm run build
rm -rf out && mkdir -p out download
for name in "Glowy Lights" "Glowy Legion"; do
  mkdir -p "out/$name/dist" "out/$name/py_modules/glowy"
  cp main.py package.json LICENSE README.md "out/$name/"
  sed "s/\"name\": \"Glowy Lights\"/\"name\": \"$name\"/" plugin.json > "out/$name/plugin.json"
  cp dist/index.js "out/$name/dist/"
  cp py_modules/glowy/*.py "out/$name/py_modules/glowy/"
  cp -r movies "out/$name/"
  (cd out && python3 -m zipfile -c "${name// /}.zip" "$name")
  cp "out/${name// /}.zip" download/
  echo "download/${name// /}.zip"
done
