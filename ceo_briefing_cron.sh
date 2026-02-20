# CEO Briefing - Cron Job Setup

## Overview

Automated weekly CEO Briefing generated every Sunday at 6:00 AM.

**Output:** `/Vault/Briefings/YYYY-MM-DD_CEO_Briefing.md`

---

## Cron Schedule

### Option 1: Standard Cron (Recommended)

```bash
# Edit crontab
crontab -e

# Add this line for Sunday 6:00 AM execution
0 6 * * 0 cd /path/to/bronze-ai-employee && python3 ceo_briefing_generator.py >> Logs/ceo_briefing.log 2>&1
```

### Option 2: Systemd Timer (More Reliable)

Create service file: `/etc/systemd/system/ceo-briefing.service`

```ini
[Unit]
Description=Generate Weekly CEO Briefing
After=network.target

[Service]
Type=oneshot
User=your_username
WorkingDirectory=/path/to/bronze-ai-employee
ExecStart=/usr/bin/python3 /path/to/bronze-ai-employee/ceo_briefing_generator.py
StandardOutput=append:/path/to/bronze-ai-employee/Logs/ceo_briefing.log
StandardError=append:/path/to/bronze-ai-employee/Logs/ceo_briefing.log
```

Create timer file: `/etc/systemd/system/ceo-briefing.timer`

```ini
[Unit]
Description=Run CEO Briefing Weekly on Sunday
Requires=ceo-briefing.service

[Timer]
OnCalendar=Sun *-*-* 06:00:00
Persistent=true
Unit=ceo-briefing.service

[Install]
WantedBy=timers.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable ceo-briefing.timer
sudo systemctl start ceo-briefing.timer
sudo systemctl status ceo-briefing.timer
```

---

## Cron Schedule Explained

```
0 6 * * 0
│ │ │ │ │
│ │ │ │ └── Day of week: Sunday (0)
│ │ │ └──── Month: Every month
│ │ └────── Day of month: Every day
│ └──────── Hour: 6 AM
└────────── Minute: 0
```

---

## Manual Testing

```bash
# Test briefing generation
python3 ceo_briefing_generator.py

# Preview without saving
python3 ceo_briefing_generator.py --preview

# Generate for last 2 weeks
python3 ceo_briefing_generator.py --weeks 2

# Custom output directory
python3 ceo_briefing_generator.py --output /custom/path/
```

---

## Output Structure

Generated briefing includes:

```markdown
# CEO Weekly Briefing

**Period:** 2026-02-12 to 2026-02-19
**Generated:** 2026-02-23 06:00:00

## Executive Summary
- Key metrics table
- Attention flags

## 💰 Revenue
- Transaction table

## ✅ Completed Tasks
- List from /Done folder

## ⏳ Pending Approvals
- Items needing attention

## 🚨 Issues
- Identified problems

## 📊 Statistics
- Performance metrics
```

---

## Verification

### Check if cron job is set
```bash
crontab -l | grep ceo_briefing
```

### View generated briefings
```bash
ls -la Vault/Briefings/
```

### Check logs
```bash
tail -f Logs/ceo_briefing.log
```

### View latest briefing
```bash
cat Vault/Briefings/$(date +%Y-%m-%d)_CEO_Briefing.md
```

---

## Troubleshooting

### Briefing not generated
1. Check cron daemon: `sudo systemctl status cron`
2. Check logs: `cat Logs/ceo_briefing.log`
3. Test manually: `python3 ceo_briefing_generator.py`

### Permission denied
```bash
chmod +x ceo_briefing_generator.py
```

### No data in briefing
1. Verify /Done folder has files
2. Check accounting files exist: `AI_Employee_vault/Accounting/`
3. Check Needs_Approval folder

### Python not found
```bash
# Find python path
which python3

# Update cron with full path
0 6 * * 0 /usr/bin/python3 /path/to/ceo_briefing_generator.py
```

---

## Email Notification (Optional)

Add to crontab for email on completion:

```bash
0 6 * * 0 cd /path/to/bronze-ai-employee && \
    python3 ceo_briefing_generator.py && \
    echo "CEO Briefing generated" | mail -s "Weekly Briefing Ready" your@email.com
```

---

## Quick Setup Commands

```bash
# 1. Make script executable
chmod +x ceo_briefing_generator.py

# 2. Create output directory
mkdir -p Vault/Briefings

# 3. Test run
python3 ceo_briefing_generator.py --preview

# 4. Add cron job
(crontab -l 2>/dev/null; echo "0 6 * * 0 cd $(pwd) && python3 ceo_briefing_generator.py >> Logs/ceo_briefing.log 2>&1") | crontab -

# 5. Verify
crontab -l
```
