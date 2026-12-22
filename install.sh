#!/usr/bin/env bash
# Installs or updates Glowy Legion on the Legion Go (Desktop Mode, Konsole).
#   bash install.sh                 downloads the latest zip
#   bash install.sh GlowyLegion.zip   uses a zip you already have
set -euo pipefail
URL="https://github.com/BryanPuckettGH/glowy-legion/raw/main/download/GlowyLegion.zip"
PLUGINS="$HOME/homebrew/plugins"
[ "$EUID" -ne 0 ] || { echo "Run this without sudo. It asks for your password itself."; exit 1; }
[ -d "$PLUGINS" ] || { echo "Decky Loader is not installed: $PLUGINS is missing."; exit 1; }
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if [ $# -gt 0 ]; then cp "$1" "$TMP/p.zip"; else curl -fL "$URL" -o "$TMP/p.zip"; fi
python3 -m zipfile -e "$TMP/p.zip" "$TMP/x"
[ -f "$TMP/x/Glowy Legion/main.py" ] || { echo "That zip is not Glowy Legion."; exit 1; }
sudo -v
# Stop first, so a running copy gives the lights back before it is replaced.
sudo systemctl stop plugin_loader.service
trap 'sudo systemctl start plugin_loader.service; rm -rf "$TMP"' EXIT
sudo rm -rf "$PLUGINS/Glowy Legion"
sudo cp -r "$TMP/x/Glowy Legion" "$PLUGINS/"
sudo chown -R root:root "$PLUGINS/Glowy Legion"
echo "Installed. Go back to Game Mode, press the ... button and open Decky."
