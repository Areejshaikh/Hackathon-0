# How to Test & Run This Project

## Quick Start (5 minutes)

```bash
# 1. Navigate to project directory
cd /mnt/d/h-0/bronze-ai-employee

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the start script (checks everything)
bash start.sh

# 4. Start the scheduler (runs continuously)
python3 silver_scheduler.py --daemon
```

---

## Step-by-Step Setup

### 1. Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt

# Verify installation
python3 -c "import mcp; print('MCP installed:', mcp.__version__)"
```

### 2. Configure Environment (Optional)

```bash
# Copy example env file
cp .env.example .env

# Edit with your credentials (for full functionality)
nano .env
```

**Required for specific features:**
- Email: `EMAIL_ADDRESS`, `EMAIL_PASSWORD`
- Twitter: API keys from developer.twitter.com
- Odoo: `ODOO_URL`, `ODOO_DB`, `ODOO_USERNAME`, `ODOO_API_KEY`

### 3. Verify Installation

```bash
# Run system check
bash start.sh
```

Expected output:
```
✅ Python 3.x.x
✅ Inbox/
✅ Needs_Action/
✅ Done/
✅ watch_inbox.py
✅ task_planner.py
✅ silver_scheduler.py
```

---

## Running the System

### Option 1: Full System (Recommended)

```bash
# Runs continuously, checking every 5 minutes
python3 silver_scheduler.py --daemon

# In another terminal, view logs
tail -f Logs/ai_employee.log
```

### Option 2: Single Cycle (Testing)

```bash
# Run one complete workflow cycle
python3 silver_scheduler.py --once

# Check what was processed
cat Logs/ai_employee.log
```

### Option 3: Check Status

```bash
# View system status
python3 silver_scheduler.py --status
```

---

## Testing Individual Components

### Test Inbox Watcher

```bash
# Create a test task
echo "Send email to client about project update" > Inbox/test_task.md

# Run watcher manually
python3 watch_inbox.py

# Check result
ls -la Needs_Action/
cat Needs_Action/test_task.md
```

### Test Task Planner

```bash
# Ensure there's a task in Needs_Action
ls Needs_Action/

# Run planner
python3 task_planner.py

# Check generated plan
ls Plans/
cat Plans/plan_*.md
```

### Test CEO Briefing

```bash
# Preview briefing (to screen)
python3 ceo_briefing_generator.py --preview

# Generate actual briefing
python3 ceo_briefing_generator.py

# View output
cat Vault/Briefings/*_CEO_Briefing.md
```

### Test Work Zone Processor

```bash
# Process cloud work zone
python3 work_zone_processor.py --zone cloud --once

# Process local work zone
python3 work_zone_processor.py --zone local --once

# Check status
python3 work_zone_processor.py --zone both --once
```

### Test Sync Script

```bash
# Initialize git repo (first time only)
./sync.sh init

# Check sync status
./sync.sh status

# Test pull (if remote configured)
./sync.sh pull
```

---

## Adding Tasks

### Method 1: Direct File

```bash
# Create task file
echo "Review Q1 budget report" > Inbox/budget_review.md

# System will auto-process on next cycle
```

### Method 2: Email (if configured)

Emails are automatically fetched and added to Inbox.

### Method 3: Manual Placement

```bash
# Skip Inbox, place directly in Needs_Action
echo "Urgent: Call client at 3pm" > Needs_Action/urgent_call.md
```

---

## Monitoring & Logs

### View Live Logs

```bash
# Main system log
tail -f Logs/ai_employee.log

# Action log
tail -f Logs/action.log

# CEO briefing log
tail -f Logs/ceo_briefing.log

# All logs
ls -la Logs/
```

### Check Processed Tasks

```bash
# Completed tasks
ls -la Done/

# Pending approvals
ls -la Needs_Approval/

# Current plans
ls -la Plans/
```

---

## Testing Specific Features

### Git Vault Sync

```bash
# 1. Initialize (first time)
./sync.sh init

# 2. Add remote
git remote add origin <your-repo-url>

# 3. Initial push
./sync.sh push

# 4. Set cloud cron (on server)
crontab -e
# Add: */2 * * * * cd /path && ./sync.sh pull >> Logs/cron_sync.log 2>&1
```

### Weekly CEO Briefing (Automated)

```bash
# Set up cron
crontab -e
# Add: 0 6 * * 0 python3 ceo_briefing_generator.py >> Logs/ceo_briefing.log 2>&1

# Test manually
python3 ceo_briefing_generator.py --weeks 1
```

### Work Zone Architecture

```bash
# 1. Create task
echo "Draft email to investors" > Needs_Action/email/investor_update.md

# 2. Process cloud (drafts content)
python3 work_zone_processor.py --zone cloud --once

# 3. Check approval folder
ls Needs_Approval/email/

# 4. Process local (approve/execute)
python3 work_zone_processor.py --zone local --once
```

---

## Troubleshooting

### "Module not found"

```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

### "Permission denied"

```bash
# Make scripts executable
chmod +x *.py *.sh
```

### "Lock file exists"

```bash
# Another instance is running - check processes
ps aux | grep silver_scheduler

# If stuck, remove lock
rm .scheduler.lock
```

### "No tasks processed"

```bash
# Check Inbox has files
ls Inbox/

# Check logs for errors
cat Logs/ai_employee.log | tail -50

# Run with verbose output
python3 silver_scheduler.py --once --verbose
```

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `bash start.sh` | System check & start |
| `python3 silver_scheduler.py --daemon` | Run continuously |
| `python3 silver_scheduler.py --once` | Single cycle |
| `python3 silver_scheduler.py --status` | Show status |
| `echo "task" > Inbox/task.md` | Add new task |
| `tail -f Logs/ai_employee.log` | View live logs |
| `ls Done/` | View completed tasks |
| `python3 ceo_briefing_generator.py --preview` | Test briefing |

---

## Expected Workflow

```
1. Task added to Inbox/
        ↓
2. watch_inbox.py moves to Needs_Action/
        ↓
3. task_planner.py creates plan in Plans/
        ↓
4. System processes task
        ↓
5. If needs approval → Needs_Approval/
   If complete → Done/
        ↓
6. CEO Briefing summarizes weekly
```

---

## Full System Test

```bash
# Complete end-to-end test

# 1. Add task
echo "Test: Send welcome email to new client" > Inbox/test_email.md

# 2. Run one cycle
python3 silver_scheduler.py --once

# 3. Check processing
cat Logs/ai_employee.log | grep test_email

# 4. View result
ls Done/
ls Needs_Approval/

# 5. Generate briefing
python3 ceo_briefing_generator.py

# 6. View briefing
cat Vault/Briefings/*CEO*.md
```

---

## Next Steps

1. **Configure credentials** in `.env` for full functionality
2. **Set up cron jobs** for automated scheduling
3. **Configure Git remote** for cloud sync
4. **Review documentation**:
   - `PROJECT_ASSESSMENT.md` - Full project overview
   - `CEO_BRIEFING_SETUP.md` - Briefing configuration
   - `WORK_ZONE_WORKFLOWS.md` - Work zone examples
   - `VAULT_SYNC_CONFLICTS.md` - Git sync guide
