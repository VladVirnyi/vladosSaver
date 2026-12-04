#!/usr/bin/env bash
# Installs systemd timers for auto-update. Run once on the server: sudo ./deploy/install.sh
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Run with sudo"; exit 1; }

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
chmod +x "$REPO_DIR/deploy/auto-update.sh"

for unit in vladossaver-update.service vladossaver-update.timer \
            vladossaver-rebuild.service vladossaver-rebuild.timer; do
    sed "s#__REPO_DIR__#$REPO_DIR#g" "$REPO_DIR/deploy/systemd/$unit" > "/etc/systemd/system/$unit"
done

systemctl daemon-reload
systemctl enable --now vladossaver-update.timer vladossaver-rebuild.timer
systemctl list-timers 'vladossaver-*'
