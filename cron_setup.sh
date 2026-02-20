# ==================================================
# Git Vault Sync - Cron Job Setup
# ==================================================
# This file contains cron job configurations for automated vault sync
#
# Architecture:
#   - Cloud Server: Pulls every 2 minutes (auto-sync from remote)
#   - Local Machine: Manual push only (user-triggered)
# ==================================================

# ==================================================
# CLOUD SERVER SETUP (Auto-Pull Every 2 Minutes)
# ==================================================
# Run these commands on your cloud/server machine:

# 1. First, ensure the sync script is executable
chmod +x /path/to/bronze-ai-employee/sync.sh

# 2. Edit crontab
crontab -e

# 3. Add this line to pull vault changes every 2 minutes:
*/2 * * * * cd /path/to/bronze-ai-employee && ./sync.sh pull >> Logs/cron_sync.log 2>&1

# ==================================================
# ALTERNATIVE: Systemd Timer (More Reliable)
# ==================================================
# For systems using systemd, create a timer unit:

# Create service file: /etc/systemd/system/vault-sync.service
# -----------------------------------------------------------
# [Unit]
# Description=Git Vault Sync - Pull Changes
# After=network.target
#
# [Service]
# Type=oneshot
# User=your_username
# WorkingDirectory=/path/to/bronze-ai-employee
# ExecStart=/path/to/bronze-ai-employee/sync.sh pull
# StandardOutput=append:/path/to/bronze-ai-employee/Logs/cron_sync.log
# StandardError=append:/path/to/bronze-ai-employee/Logs/cron_sync.log

# Create timer file: /etc/systemd/system/vault-sync.timer
# -----------------------------------------------------------
# [Unit]
# Description=Run Vault Sync Every 2 Minutes
#
# [Timer]
# OnBootSec=1min
# OnUnitActiveSec=2min
# Unit=vault-sync.service
#
# [Install]
# WantedBy=timers.target

# Enable and start:
# sudo systemctl daemon-reload
# sudo systemctl enable vault-sync.timer
# sudo systemctl start vault-sync.timer
# sudo systemctl status vault-sync.timer

# ==================================================
# LOCAL MACHINE (Manual Push Only)
# ==================================================
# DO NOT set up cron jobs on local machine.
# Local machine should only push when user explicitly runs:
#
#   ./sync.sh push
#
# This prevents accidental overwrites and gives user control.

# ==================================================
# CRON JOB BEST PRACTICES
# ==================================================

# 1. Set PATH in crontab (cron has limited PATH)
# Add this at the top of your crontab:
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# 2. Ensure Git credentials are available
# Option A: Use SSH keys (recommended)
#   - Generate: ssh-keygen -t ed25519 -C "your@email.com"
#   - Add to GitHub/GitLab: Settings > SSH Keys
#   - Test: ssh -T git@github.com

# Option B: Use credential helper
#   git config --global credential.helper store
#   (Will cache credentials after first pull)

# Option C: Use deploy keys for cloud server
#   - Generate dedicated key for cloud: ssh-keygen -t ed25519 -C "cloud-deploy"
#   - Add as deploy key to repository (read-only for cloud)

# 3. Log rotation (prevent logs from growing indefinitely)
# Add to /etc/logrotate.d/vault-sync:
# /path/to/bronze-ai-employee/Logs/cron_sync.log {
#     weekly
#     rotate 4
#     compress
#     delaycompress
#     missingok
#     notifempty
# }

# ==================================================
# VERIFICATION COMMANDS
# ==================================================

# Check if cron job is running:
# crontab -l | grep sync

# Check cron logs:
# grep CRON /var/log/syslog | grep sync

# Check systemd timer status:
# systemctl list-timers | grep vault-sync

# Check last sync time:
# cat .sync_state

# ==================================================
# TROUBLESHOOTING
# ==================================================

# If cron job fails:
# 1. Check cron daemon: sudo systemctl status cron
# 2. Check logs: tail -f /var/log/syslog | grep CRON
# 3. Test script manually: ./sync.sh pull
# 4. Verify Git access: git fetch

# Common issues:
# - Permission denied: chmod +x sync.sh
# - Git not found: Use full path to git or set PATH
# - Auth failed: Check SSH keys or credentials
# - Lock file exists: rm .sync_lock (if no sync running)
