# Error Recovery Skill

## Overview

Handles task failures automatically by logging errors, moving failed files to the Errors directory, and retrying failed tasks after a 5-minute delay.

## Configuration

| Setting | Value |
|---------|-------|
| **Errors Directory** | `AI_Employee_vault/Errors/` |
| **Error Log** | `Logs/errors.log` |
| **Retry Tracker** | `Core/.error_retry_tracker.json` |
| **Retry Delay** | 5 minutes |
| **Max Retries** | 1 |

## Features

- **Centralized Error Logging**: All errors logged to `Logs/errors.log`
- **Automatic File Management**: Failed files moved to `AI_Employee_vault/Errors/`
- **Retry Mechanism**: Automatic retry after 5-minute delay
- **Error Tracking**: JSON-based tracker for retry attempts
- **Idempotent Processing**: Each error handled only once
- **Decorator Support**: `@handle_errors` decorator for automatic error handling

## Usage

### Run as Script

```bash
# Show error status
python Core/error_recovery.py

# Process pending retries once
python Core/error_recovery.py --once

# Run continuous monitoring
python Core/error_recovery.py monitor

# Log an error message
python Core/error_recovery.py log "Something went wrong" --severity ERROR --source my_function

# Retry a specific file
python Core/error_recovery.py retry /path/to/error_file.md

# Show status
python Core/error_recovery.py status
```

### Call from Python Code

```python
from error_recovery import (
    handle_task_error,
    log_error,
    process_retries,
    handle_errors,
    ErrorSeverity
)

# Handle a task error
result = handle_task_error(
    filepath=Path("failed_task.md"),
    error_message="Processing failed",
    original_location="Needs_Action",
    auto_retry=True
)

# Log an error
log_error("Database connection failed", ErrorSeverity.ERROR, "database_module")

# Process pending retries
results = process_retries()

# Use decorator for automatic error handling
@handle_errors
def process_file(filepath):
    # Your processing logic
    pass
```

### Call from Scheduler

The skill integrates with the Silver Scheduler:

```python
# In silver_scheduler.py
from Core.error_recovery import process_retries, handle_task_error

# Process retries during scheduler cycle
retry_results = process_retries()
```

## Workflow

### Error Handling Flow

1. **Detect**: Error occurs during task processing
2. **Log**: Error logged to `Logs/errors.log` with timestamp and severity
3. **Move**: Failed file moved to `AI_Employee_vault/Errors/`
4. **Track**: Entry created in retry tracker
5. **Retry**: After 5 minutes, file restored to original location
6. **Complete**: Retry entry cleared on success

### Retry Flow

1. **Check**: Scheduler checks retry tracker
2. **Validate**: Verify retry delay elapsed and max retries not exceeded
3. **Restore**: Move file from Errors back to original location
4. **Clear**: Remove from retry tracker
5. **Log**: Recovery action logged

## Error Log Structure

```log
[2026-02-17 15:00:00] [ERROR] [task_processor.py] Task processing failed
  Exception: ValueError: Invalid format
  Traceback:
  File "task_processor.py", line 42, in process
    ...
```

## Error File Structure

Files moved to Errors directory include error metadata:

```markdown
---
error_type: task_failure
original_file: task.md
original_location: Needs_Action
error_message: Processing failed
moved_at: 2026-02-17 15:00:00
status: failed
---

# ERROR: Task Failed

**Original File:** task.md
**Error:** Processing failed
**Moved to Errors:** 2026-02-17 15:00:00

---

[Original file content follows]
```

## Retry Tracker Structure

```json
{
  "/path/to/error_file.md": {
    "original_location": "Needs_Action",
    "error_message": "Processing failed",
    "retry_count": 0,
    "max_retries": 1,
    "marked_at": "2026-02-17T15:00:00",
    "next_retry_at": "2026-02-17T15:05:00",
    "status": "pending"
  }
}
```

## Error Severity Levels

| Level | Description |
|-------|-------------|
| **INFO** | Informational messages |
| **WARN** | Warning conditions |
| **ERROR** | Error conditions |
| **CRITICAL** | Critical failures |

## Integration Points

| Component | Integration |
|-----------|-------------|
| **Scheduler** | Processes retries during cycles |
| **Task Processor** | Calls handle_task_error on failures |
| **Vault Watcher** | Reports file processing errors |
| **MCP Executor** | Logs action execution errors |
| **Human Approval** | Handles approval workflow errors |

## Files

| File | Purpose |
|------|---------|
| `Core/error_recovery.py` | Main error recovery script |
| `SKILL.md` | This documentation |
| `Logs/errors.log` | Error log file |
| `Core/.error_retry_tracker.json` | Retry tracking data |
| `AI_Employee_vault/Errors/` | Failed files storage |

## Error Handling Best Practices

1. **Always Log Errors**: Use `log_error()` for consistent logging
2. **Include Context**: Add source and exception details
3. **Enable Auto-Retry**: Set `auto_retry=True` for recoverable errors
4. **Check Status**: Regularly run `status` command to monitor errors
5. **Review Error Files**: Check `AI_Employee_vault/Errors/` for failed tasks

## Recovery Status Values

| Status | Description |
|--------|-------------|
| **pending** | Waiting for retry delay |
| **retrying** | Currently being retried |
| **recovered** | Successfully recovered |
| **failed** | Max retries exceeded |

## Output Locations

| Output | Location |
|--------|----------|
| Error logs | `Logs/errors.log` |
| Error files | `AI_Employee_vault/Errors/error_*.md` |
| Retry tracker | `Core/.error_retry_tracker.json` |
| Recovery logs | `Logs/errors.log` (with [RECOVERY] tag) |

## Automatic Scheduler Integration

The error recovery system runs automatically:

- **Every scheduler cycle**: Checks for pending retries
- **Retry delay**: 5 minutes after error
- **Max retries**: 1 attempt per error

To disable automatic retries, set `auto_retry=False` when calling `handle_task_error()`.
