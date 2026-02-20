# Silver Scheduler Skill

## Overview

Orchestrates the AI Employee workflow by running the vault watcher and task planner on a scheduled interval. Provides continuous monitoring, single execution mode, and status reporting with duplicate instance prevention.

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| **Run Interval** | 5 minutes (300 seconds) | Time between execution cycles |
| **Log File** | `Logs/ai_employee.log` | Main scheduler log |
| **Lock File** | `Logs/.scheduler.lock` | Prevents duplicate instances |
| **Log Rotation** | 1 MB | Maximum log file size |

## Features

- **Scheduled Execution**: Runs vault watcher and task planner in a loop
- **Configurable Interval**: Default 5 minutes, customizable via CLI
- **Duplicate Prevention**: Lock file prevents multiple instances
- **Log Rotation**: Automatic log rotation at 1MB
- **Status Reporting**: Shows active tasks and inbox counts
- **Multiple Modes**: Continuous, single-run, and status-only modes

## Usage

### Run as Script

```bash
# Run continuously (default)
python silver_scheduler.py

# Run continuously with custom interval
python silver_scheduler.py --interval 10

# Single execution
python silver_scheduler.py --once

# Show status
python silver_scheduler.py --status

# Show help
python silver_scheduler.py --help
```

### Command-Line Options

| Option | Description |
|--------|-------------|
| `--interval MINUTES` | Set check interval in minutes (default: 5) |
| `--once` | Run single execution and exit |
| `--status` | Show active tasks and inbox count |
| `--daemon` | Run as background daemon |
| `--stop` | Stop running daemon |

### Call from Python Code

```python
from silver_scheduler import (
    run_scheduler,
    run_once,
    get_status,
    is_running
)

# Run single cycle
run_once()

# Get current status
status = get_status()
print(f"Inbox: {status['inbox_count']} files")
print(f"Pending: {status['pending_tasks']} tasks")

# Check if scheduler is running
if is_running():
    print("Scheduler already running")
else:
    run_scheduler(interval_minutes=5)
```

## Workflow

1. **Acquire Lock**: Check for existing instance via lock file
2. **Initialize**: Set up logging and directories
3. **Execute Cycle**:
   - Run vault watcher (check for new files)
   - Run task planner (analyze and create plans)
   - Run task processor (complete pending tasks)
   - Run log manager (rotate logs if needed)
4. **Log Results**: Record execution summary
5. **Wait**: Sleep for configured interval
6. **Repeat**: Continue until stopped

## Execution Cycle

```
┌─────────────────────────────────────────────────────────┐
│                    Scheduler Loop                        │
├─────────────────────────────────────────────────────────┤
│  1. Vault Watcher    → Detect new .md files            │
│  2. Task Planner     → Create plans for new files      │
│  3. Task Processor   → Process pending tasks           │
│  4. Log Manager      → Rotate logs if needed           │
│  5. Status Update    → Log summary                     │
│  6. Wait Interval    → Sleep for N minutes             │
└─────────────────────────────────────────────────────────┘
```

## Status Output

```
==================================================
Silver Scheduler Status
==================================================
Inbox Files:        3
Pending Tasks:      5
Active Plans:       2
Completed Today:    12
Last Run:           2026-02-17 10:00:00
Next Run:           2026-02-17 10:05:00
Scheduler Status:   Running
==================================================
```

## Integration Points

| Component | Integration |
|-----------|-------------|
| **Vault Watcher** | Triggered each cycle to detect new files |
| **Task Planner** | Creates plans for detected files |
| **Task Processor** | Processes pending tasks |
| **Log Manager** | Rotates logs to prevent growth |
| **Human Approval** | Monitors approval requests |
| **MCP Executor** | Executes approved actions |

## Files

| File | Purpose |
|------|---------|
| `silver_scheduler.py` | Main scheduler script |
| `SKILL.md` | This documentation |
| `Logs/ai_employee.log` | Scheduler and workflow log |
| `Logs/.scheduler.lock` | Lock file for instance prevention |

## Log Rotation

The scheduler automatically rotates logs when they exceed 1MB:

1. Current log renamed with timestamp: `ai_employee.log.2026-02-17_100000`
2. New empty log created: `ai_employee.log`
3. Old logs compressed (optional)
4. Logs older than 7 days deleted

## Daemon Mode

Run as background daemon:

```bash
# Start daemon
python silver_scheduler.py --daemon

# Stop daemon
python silver_scheduler.py --stop

# Check daemon status
python silver_scheduler.py --status
```

## Error Handling

| Error | Handling |
|-------|----------|
| Lock file exists | Exit with error (instance running) |
| Component failure | Log error, continue with next component |
| Log rotation failure | Log error, continue execution |
| KeyboardInterrupt | Graceful shutdown, release lock |

## Environment Variables

| Variable | Description |
|----------|-------------|
| `SCHEDULER_INTERVAL` | Default interval in minutes |
| `SCHEDULER_LOG_LEVEL` | Log level (DEBUG, INFO, WARN, ERROR) |
| `SCHEDULER_LOCK_FILE` | Custom lock file path |

## Scheduling Examples

### Every 5 minutes (default)
```bash
python silver_scheduler.py
```

### Every 15 minutes
```bash
python silver_scheduler.py --interval 15
```

### Single execution (for cron)
```bash
# Add to crontab for every 5 minutes
*/5 * * * * cd /path/to/bronze-ai-employee && python silver_scheduler.py --once
```

### Continuous with custom log
```bash
python silver_scheduler.py --interval 3 --log-file custom.log
```

## Health Check

Monitor scheduler health:

```python
from silver_scheduler import get_status, is_healthy

status = get_status()
if is_healthy(status):
    print("Scheduler healthy")
else:
    print(f"Issues: {status.get('issues', [])}")
```

## Security Notes

- Lock file prevents resource conflicts
- Log files contain execution history for audit
- Graceful shutdown preserves state
- Component failures logged but don't stop scheduler
