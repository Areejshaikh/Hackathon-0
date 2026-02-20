# Vault Watcher Skill

## Overview

Continuously monitors the AI Employee vault's Inbox folder for new `.md` files and triggers the AI processing workflow automatically.

## Configuration

| Setting | Value |
|---------|-------|
| **Monitored Directory** | `AI Employee vault/Inbox/` |
| **Check Interval** | 10-30 minutes (randomized) |
| **Log File** | `Logs/action.log` |
| **Processed Tracker** | `Core/.vault_processed_files.txt` |

## Features

- **Continuous Monitoring**: Watches for new `.md` files in the vault Inbox
- **Duplicate Prevention**: Tracks processed files to avoid re-processing
- **Automatic Logging**: Records all detections in `Logs/action.log`
- **AI Workflow Trigger**: Automatically processes new files through the task processor
- **Randomized Intervals**: Checks every 10-30 minutes to avoid predictable patterns

## Usage

### Start the Watcher

```bash
python watch_inbox.py
```

### Run Once (Manual Trigger)

```bash
python watch_inbox.py --once
```

### Stop the Watcher

Press `Ctrl+C` to gracefully stop the monitoring loop.

## Workflow

1. **Detect**: Scans `AI Employee vault/Inbox/` for new `.md` files
2. **Log**: Records detection in `Logs/action.log`
3. **Process**: Triggers the AI processing workflow (moves to `Needs_Action/`, then processes)
4. **Track**: Marks file as processed to prevent duplicates
5. **Wait**: Sleeps for randomized interval (10-30 minutes)
6. **Repeat**: Continues monitoring

## Files

| File | Purpose |
|------|---------|
| `watch_inbox.py` | Main watcher script |
| `SKILL.md` | This documentation |
| `Logs/action.log` | Detection and action log |
| `Core/.vault_processed_files.txt` | Tracks processed files |

## Integration

This skill integrates with the existing AI Employee workflow:

- **task_processor.py**: Processes tasks from `Needs_Action/`
- **file_watcher.py**: Monitors main `Inbox/` folder (separate from vault)
- **Dashboard.md**: Updated when tasks complete
- **Logs/System_logs.md**: System-wide activity logging

## Error Handling

- All errors are logged to `Logs/action.log`
- Script continues running even if individual file processing fails
- Graceful shutdown on `Ctrl+C`
