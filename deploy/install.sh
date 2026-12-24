#!/usr/bin/env bash
# Sets up the timer that runs deploy.sh every five minutes. Run once on the server, as your own user.
set -euo pipefail
dir=$(cd "$(dirname "$0")/.." && pwd)
[ -f "$dir/.env" ] || { echo "Create $dir/.env first (see DEPLOY.md)." >&2; exit 1; }

sudo tee /etc/systemd/system/fairvision-deploy.service >/dev/null <<UNIT
[Unit]
Description=Deploy FairVision
Wants=network-online.target
After=network-online.target docker.service

[Service]
Type=oneshot
User=$(id -un)
ExecStart=/usr/bin/env bash "$dir/deploy/deploy.sh"
TimeoutStartSec=30min
UNIT
sudo tee /etc/systemd/system/fairvision-deploy.timer >/dev/null <<'UNIT'
[Unit]
Description=Check for a new FairVision version

[Timer]
OnBootSec=2min
OnUnitInactiveSec=5min

[Install]
WantedBy=timers.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now fairvision-deploy.timer
echo "Installed. Watch it with: journalctl -u fairvision-deploy -f"
