#!/usr/bin/env bash
# Installs or updates Glowy Lights (Desktop Mode, Konsole).
#   bash install.sh                 downloads the latest zip
#   bash install.sh GlowyLights.zip   uses a zip you already have
set -euo pipefail
# The file of the latest release, because GitHub counts those downloads. The same zip is on main, in case that one is not there.
URL="https://github.com/BryanPuckettGH/glowy-lights/releases/latest/download/GlowyLights.zip"
SPARE="https://github.com/BryanPuckettGH/glowy-lights/raw/main/download/GlowyLights.zip"
PLUGINS="$HOME/homebrew/plugins"
[ "$EUID" -ne 0 ] || { echo "Run this without sudo. It asks for your password itself."; exit 1; }
[ -d "$PLUGINS" ] || { echo "Decky Loader is not installed: $PLUGINS is missing."; exit 1; }
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if [ $# -gt 0 ]; then cp "$1" "$TMP/p.zip"; else curl -fL "$URL" -o "$TMP/p.zip" || curl -fL "$SPARE" -o "$TMP/p.zip"; fi
python3 -m zipfile -e "$TMP/p.zip" "$TMP/x"
[ -f "$TMP/x/Glowy Lights/main.py" ] || { echo "That zip is not Glowy Lights."; exit 1; }
sudo -v
# Stop first, so a running copy gives the lights back before it is replaced.
sudo systemctl stop plugin_loader.service
trap 'sudo systemctl start plugin_loader.service; rm -rf "$TMP"' EXIT
sudo rm -rf "$PLUGINS/Glowy Lights" "$PLUGINS/Glowy Legion"      # its name until December 2026; the settings are elsewhere
sudo cp -r "$TMP/x/Glowy Lights" "$PLUGINS/"
sudo chown -R root:root "$PLUGINS/Glowy Lights"
echo "Installed. Go back to Game Mode, press the ... button and open Decky."
