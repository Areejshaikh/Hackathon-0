# CEO Weekly Briefing - Setup Guide

## Overview

Automated weekly briefing system that generates executive summaries every Sunday.

**Reads from:**
- `/Done` folder - Completed tasks
- `AI_Employee_vault/Accounting/` - Revenue and expense data
- `Needs_Approval/` - Pending approvals
- `Inbox/` and `Logs/` - Issues detection

**Writes to:**
- `/Vault/Briefings/YYYY-MM-DD_CEO_Briefing.md`

---

## Quick Setup

```bash
# 1. Make script executable
chmod +x ceo_briefing_generator.py

# 2. Test run (preview)
python3 ceo_briefing_generator.py --preview

# 3. Generate actual briefing
python3 ceo_briefing_generator.py

# 4. Set up cron (Sunday 6 AM)
(crontab -l 2>/dev/null; echo "0 6 * * 0 cd $(pwd) && python3 ceo_briefing_generator.py >> Logs/ceo_briefing.log 2>&1") | crontab -

# 5. Verify cron
crontab -l
```

---

## Briefing Contents

### Executive Summary
- Key metrics table (tasks, revenue, net, pending)
- Attention flags (low revenue, backlog, etc.)

### 💰 Revenue
- Income/expense transactions from accounting files
- Weekly totals

### ✅ Completed Tasks
- All files from `/Done` folder
- Task descriptions and summaries

### ⏳ Pending Approvals
- Items awaiting approval decision
- Categorized by type (email, social, general)

### 🚨 Issues
- Old pending approvals (>7 days)
- Inbox backlog warnings
- Error log alerts

### 📊 Statistics
- Tasks by category breakdown
- Profit margin calculation
- Average tasks per day

---

## Cron Schedule

| Schedule | Cron Expression | Description |
|----------|-----------------|-------------|
| Sunday 6 AM | `0 6 * * 0` | Recommended |
| Sunday 8 AM | `0 8 * * 0` | Alternative |
| Monday 9 AM | `0 9 * * 1` | Weekly start |

---

## Command Line Options

```bash
# Generate for last week (default)
python3 ceo_briefing_generator.py

# Generate for last 2 weeks
python3 ceo_briefing_generator.py --weeks 2

# Preview to stdout (don't save)
python3 ceo_briefing_generator.py --preview

# Custom output directory
python3 ceo_briefing_generator.py --output /custom/path/
```

---

## Data Sources

### Completed Tasks
Reads all `.md` and `.txt` files from `/Done` folder.

**Filename format:** `task_YYYYMMDD_HHMMSS_description.md`

### Accounting Data
Reads from `AI_Employee_vault/Accounting/Current_manth.md`

**Format:**
```markdown
| Date | Type | Amount | Description |
|------|------|--------|-------------|
| 2026-02-17 | income | 5000.00 | Client payment |
```

### Pending Approvals
Reads from `Needs_Approval/{email,social,general}/` folders.

Excludes files ending in `.approved` or `.rejected`.

---

## Example Output

```markdown
# CEO Weekly Briefing

**Period:** 2026-02-12 to 2026-02-19
**Generated:** 2026-02-23 06:00:00

## Executive Summary

### Key Metrics
| Metric | Value |
|--------|-------|
| Tasks Completed | 15 |
| Revenue | $12,500.00 |
| Expenses | $3,200.00 |
| **Net** | **$9,300.00** |
| Pending Approvals | 3 |
| Issues | 1 |

## 💰 Revenue
[Transaction table]

## ✅ Completed Tasks
[List of completed tasks]

## ⏳ Pending Approvals
[Items needing decision]

## 🚨 Issues
[Identified problems]

## 📊 Statistics
[Performance metrics]
```

---

## Troubleshooting

### No revenue showing
1. Check accounting file exists: `AI_Employee_vault/Accounting/Current_manth.md`
2. Verify format matches expected table structure
3. Check date range (default: last 7 days)

### No tasks showing
1. Verify `/Done` folder has `.md` or `.txt` files
2. Check file dates are within range

### Cron not running
```bash
# Check cron daemon
sudo systemctl status cron

# Check logs
grep CRON /var/log/syslog | grep ceo_briefing

# Test manually
python3 ceo_briefing_generator.py
```

### Permission errors
```bash
chmod +x ceo_briefing_generator.py
chmod 755 Vault/Briefings/
```

---

## Files Created

| File | Purpose |
|------|---------|
| `ceo_briefing_generator.py` | Main briefing generator script |
| `ceo_briefing_cron.sh` | Cron setup documentation |
| `Vault/Briefings/` | Output directory |
| `Logs/ceo_briefing.log` | Execution logs |

---

## Integration with Work Zones

The CEO Briefing integrates with the work-zone architecture:

- **Cloud zone:** Completed tasks synced via Git
- **Local zone:** Financial data stays local
- **Briefings:** Stored locally (sensitive financial data)

---

## Security Notes

- Briefings contain financial data - kept local only
- Added to `.gitignore` to prevent accidental commits
- Consider encrypting briefings if storing long-term
