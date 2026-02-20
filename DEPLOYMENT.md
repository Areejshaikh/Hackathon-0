# AI Employee - Production Deployment Guide

**24/7 Cloud VM Deployment on Ubuntu with PM2**

---

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Step-by-Step Deployment](#step-by-step-deployment)
4. [PM2 Configuration](#pm2-configuration)
5. [Managing Services](#managing-services)
6. [Health Check & Monitoring](#health-check--monitoring)
7. [Troubleshooting](#troubleshooting)
8. [Security Considerations](#security-considerations)

---

## Overview

This guide deploys the AI Employee system for 24/7 operation on an Ubuntu cloud VM using PM2 process manager.

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Ubuntu Cloud VM                          │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                    PM2 Process Manager                 │  │
│  │  ┌──────────────────┐  ┌──────────────────┐           │  │
│  │  │ ae-orchestrator  │  │ ae-file-watcher  │           │  │
│  │  │ (every 5 min)    │  │ (continuous)     │           │  │
│  │  └──────────────────┘  └──────────────────┘           │  │
│  │  ┌──────────────────┐  ┌──────────────────┐           │  │
│  │  │ ae-ralph-wiggum  │  │ ae-human-approval│           │  │
│  │  │ (autonomous)     │  │ (continuous)     │           │  │
│  │  └──────────────────┘  └──────────────────┘           │  │
│  │  ┌──────────────────┐  ┌──────────────────┐           │  │
│  │  │ ae-twitter-agent │  │ ae-meta-social   │           │  │
│  │  └──────────────────┘  └──────────────────┘           │  │
│  │  ┌──────────────────┐  ┌──────────────────┐           │  │
│  │  │ ae-mcp-business  │  │ ae-mcp-odoo      │           │  │
│  │  └──────────────────┘  └──────────────────┘           │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Systemd (Auto-start on boot)                         │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Services Deployed

| Service | Purpose | Restart Policy |
|---------|---------|----------------|
| ae-orchestrator | Main scheduler (5-min intervals) | Always |
| ae-file-watcher | Monitor Inbox folder | Always |
| ae-task-planner | Create Plan.md files | Always |
| ae-ralph-wiggum | Autonomous task execution | Always |
| ae-human-approval | Approval workflow | Always |
| ae-error-recovery | Handle failed tasks | Always |
| ae-ceo-briefing | Weekly reports (Mondays 9 AM) | Cron |
| ae-personal-tasks | Personal domain tasks | Always |
| ae-twitter-agent | Twitter/X integration | Always |
| ae-meta-social | Facebook/Instagram integration | Always |
| ae-mcp-business | Email + LinkedIn MCP server | Always |
| ae-mcp-odoo | Odoo accounting MCP server | Always |

---

## Prerequisites

### VM Requirements

- **OS:** Ubuntu 20.04 LTS or 22.04 LTS
- **RAM:** Minimum 2GB (4GB recommended)
- **Storage:** Minimum 20GB
- **Python:** 3.10+
- **Network:** Outbound internet access (for APIs)

### Required Access

- SSH access to VM
- Sudo privileges
- API credentials for configured services

---

## Step-by-Step Deployment

### Step 1: Connect to VM

```bash
# SSH into your VM
ssh username@your-vm-ip

# Navigate to home directory
cd ~
```

### Step 2: Clone/Upload Project

```bash
# If using Git
git clone <your-repo-url> ai-employee
cd ai-employee

# Or upload files
# (Use SCP, SFTP, or your preferred method)
```

### Step 3: Run Deployment Script

```bash
# Make script executable
chmod +x deploy_setup.sh

# Run full deployment (installs everything)
./deploy_setup.sh
```

This single command will:
1. Install Python 3.10+ and dependencies
2. Install Node.js and PM2
3. Create Python virtual environment
4. Install Python packages
5. Create directory structure
6. Configure environment
7. Start all PM2 services

### Step 4: Configure Environment

```bash
# Edit .env file with your credentials
nano .env

# Add your API credentials:
# - Email credentials
# - Twitter API keys
# - Meta/Facebook credentials
# - Odoo connection details
```

### Step 5: Verify Deployment

```bash
# Run health check
./deploy_setup.sh --health

# Or use health check script
python3 health_check.py
```

---

## PM2 Configuration

### Ecosystem File

The `ecosystem.config.js` file configures all services:

```javascript
module.exports = {
  apps: [
    {
      name: 'ae-orchestrator',
      script: 'silver_scheduler.py',
      args: '--daemon',
      interpreter: 'python3',
      autorestart: true,
      max_memory_restart: '500M'
    },
    // ... more services
  ]
};
```

### Key Configuration Options

| Option | Description | Default |
|--------|-------------|---------|
| `autorestart` | Auto-restart on crash | `true` |
| `max_memory_restart` | Restart if memory exceeds | `500M` |
| `cron_restart` | Restart on cron schedule | - |
| `error_file` | Error log path | `./Logs/` |
| `out_file` | Output log path | `./Logs/` |
| `merge_logs` | Merge log files | `true` |

---

## Managing Services

### Start Services

```bash
# Start all services
pm2 start ecosystem.config.js

# Start specific service
pm2 start ae-orchestrator

# Start with deployment script
./deploy_setup.sh --start
```

### Stop Services

```bash
# Stop all services
pm2 stop ecosystem.config.js

# Stop specific service
pm2 stop ae-orchestrator

# Stop with deployment script
./deploy_setup.sh --stop
```

### Restart Services

```bash
# Restart all services
pm2 restart ecosystem.config.js

# Restart specific service
pm2 restart ae-orchestrator

# Restart with deployment script
./deploy_setup.sh --restart
```

### View Status

```bash
# List all processes
pm2 status

# Detailed process info
pm2 describe ae-orchestrator

# Real-time monitoring
pm2 monit

# With deployment script
./deploy_setup.sh --status
```

### View Logs

```bash
# All logs
pm2 logs

# Specific service logs
pm2 logs ae-orchestrator

# Error logs only
pm2 logs --err

# With timestamp
pm2 logs --timestamp

# With deployment script
./deploy_setup.sh --logs
```

### Delete Services

```bash
# Delete all services
pm2 delete ecosystem.config.js

# Delete specific service
pm2 delete ae-orchestrator

# With deployment script
./deploy_setup.sh --delete
```

---

## Health Check & Monitoring

### Run Health Check

```bash
# Full health check
python3 health_check.py

# Quick check
python3 health_check.py --quick

# JSON output
python3 health_check.py --json

# With alerting
python3 health_check.py --alert
```

### Health Check Output

```
============================================================
AI Employee Health Check Report
============================================================
Timestamp: 2026-02-18T15:30:00
Overall Status: HEALTHY
============================================================

📦 PM2 Services (healthy)
----------------------------------------
  ✅ ae-orchestrator: online
     Restarts: 2 | Memory: 45.2MB | CPU: 0.5%
  ✅ ae-file-watcher: online
     Restarts: 0 | Memory: 23.1MB | CPU: 0.1%
  ...

💾 Disk Space (healthy)
----------------------------------------
  Total: 50GB | Used: 12GB | Available: 38GB
  Usage: 24%

🧠 Memory (healthy)
----------------------------------------
  Total: 4096MB | Used: 1536MB
  Usage: 37.5%

✅ No issues found
============================================================
```

### Enable Auto-Start on Boot

```bash
# PM2 will generate the command
pm2 startup

# Run the generated command (example)
sudo env PATH=$PATH:/usr/bin pm2 startup systemd -u username --hp /home/username

# Save current process list
pm2 save
```

### Setup Log Rotation

```bash
# Install pm2-logrotate
pm2 install pm2-logrotate

# Configure rotation
pm2 set pm2-logrotate:max_size 10M
pm2 set pm2-logrotate:retain 7
pm2 set pm2-logrotate:compress true
```

---

## Troubleshooting

### Service Won't Start

```bash
# Check PM2 logs
pm2 logs ae-orchestrator --err

# Check Python syntax
python3 -m py_compile silver_scheduler.py

# Check environment
pm2 describe ae-orchestrator
```

### High Memory Usage

```bash
# Monitor memory
pm2 monit

# Restart service
pm2 restart ae-orchestrator

# Adjust max_memory_restart in ecosystem.config.js
```

### Service Crashes Frequently

```bash
# Check restart count
pm2 describe ae-orchestrator | grep restart

# View error logs
pm2 logs ae-orchestrator --lines 100 --err

# Check system resources
free -h
df -h
```

### Logs Growing Too Large

```bash
# Flush logs
pm2 flush

# Setup log rotation
pm2 install pm2-logrotate
```

### Check Python Environment

```bash
# Verify virtual environment
source venv/bin/activate
python3 --version
pip list

# Check dependencies
pip install -r requirements.txt
```

---

## Security Considerations

### Environment Variables

```bash
# NEVER commit .env to git
echo ".env" >> .gitignore

# Set restrictive permissions
chmod 600 .env
```

### Firewall Configuration

```bash
# Allow only necessary ports
sudo ufw allow 22/tcp    # SSH
sudo ufw enable
```

### Regular Updates

```bash
# Update system packages
sudo apt-get update && sudo apt-get upgrade -y

# Update Python packages
source venv/bin/activate
pip install --upgrade -r requirements.txt
```

### Backup Strategy

```bash
# Backup vault data
tar -czf ai-employee-backup-$(date +%Y%m%d).tar.gz \
    AI_Employee_vault/ Logs/ .env

# Store backups securely (S3, external storage, etc.)
```

---

## Quick Reference

### Common Commands

```bash
# Start everything
./deploy_setup.sh --start

# Check health
./deploy_setup.sh --health

# View status
pm2 status

# View logs
pm2 logs --lines 50

# Restart all
pm2 restart all

# Stop all
pm2 stop all

# Health check
python3 health_check.py
```

### File Locations

| File/Directory | Purpose |
|----------------|---------|
| `ecosystem.config.js` | PM2 configuration |
| `deploy_setup.sh` | Deployment script |
| `health_check.py` | Health monitoring |
| `.env` | Environment variables |
| `Logs/` | All log files |
| `AI_Employee_vault/` | Data storage |

---

## Support

For issues:
1. Check health: `./deploy_setup.sh --health`
2. View logs: `pm2 logs --err`
3. Restart services: `pm2 restart all`
4. Review documentation: `PROJECT_ASSESSMENT.md`

---

*Last Updated: 2026-02-18*
*Version: 1.0.0*
