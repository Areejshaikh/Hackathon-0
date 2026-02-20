# Human Approval Skill

## Overview

Monitors the AI Employee Vault's Needs_Approval folder for pending approval requests, blocks execution until a human writes APPROVED or REJECTED, and manages the approval lifecycle including timeouts and file renaming.

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| **Approval Directory** | `Needs_Approval/` | Folder to monitor |
| **Timeout Duration** | 1 hour (3600 seconds) | Time before auto-reject |
| **Check Interval** | 10 seconds | How often to check for updates |
| **Log File** | `Logs/action.log` | Action log location |

## Features

- **Continuous Monitoring**: Watches Needs_Approval folder for pending requests
- **Blocking Execution**: Waits for human decision before proceeding
- **Approval/Rejection**: Recognizes APPROVED and REJECTED keywords in files
- **Timeout Handling**: Auto-rejects after configurable duration
- **File Renaming**: Renames files to `.approved`, `.rejected`, or `.timeout`
- **Comprehensive Logging**: All actions logged to `Logs/action.log`
- **Callable Interface**: Can be triggered by other skills or run standalone

## Usage

### Run as Script

```bash
# Run continuous monitoring
python human_approval.py

# Check a specific file for approval status
python human_approval.py --check approval_req_001.md

# Approve a request manually
python human_approval.py --approve approval_req_001.md

# Reject a request manually
python human_approval.py --reject approval_req_001.md

# Set custom timeout (in minutes)
python human_approval.py --timeout 120

# Show help
python human_approval.py --help
```

### Call from Python Code

```python
from human_approval import (
    check_approval_status,
    wait_for_approval,
    approve_request,
    reject_request,
    get_pending_requests
)

# Check status of a specific request
status = check_approval_status("approval_req_001.md")
# Returns: 'pending', 'approved', 'rejected', 'timeout', 'unknown'

# Wait for approval (blocking, with timeout)
result = wait_for_approval("approval_req_001.md", timeout_seconds=3600)
# Returns: {'status': 'approved', 'approved_by': 'user', 'approved_at': '...'}

# Get all pending requests
pending = get_pending_requests()
# Returns: list of pending approval file paths

# Approve a request
approve_request("approval_req_001.md", approved_by="human_user")

# Reject a request
reject_request("approval_req_001.md", rejected_by="human_user", reason="Not authorized")
```

## Approval File Format

### Pending Request (created by MCP Executor)

```markdown
---
request_id: req_20260217_001
action_type: send_email
status: pending
created_at: 2026-02-17 10:00:00
---

# Approval Request

**Request ID:** req_20260217_001
**Action Type:** send_email

## Parameters

```json
{
  "to": "user@example.com",
  "subject": "Meeting Reminder"
}
```

## Status

⏳ Pending human approval
```

### Approved Response (human edits file)

```markdown
---
request_id: req_20260217_001
action_type: send_email
status: approved
created_at: 2026-02-17 10:00:00
approved_by: human_user
approved_at: 2026-02-17 10:30:00
---

# Approval Request

**APPROVED**

Approved for execution.
```

### Rejected Response (human edits file)

```markdown
---
request_id: req_20260217_001
action_type: send_email
status: rejected
created_at: 2026-02-17 10:00:00
rejected_by: human_user
rejected_at: 2026-02-17 10:30:00
rejection_reason: Unauthorized recipient
---

# Approval Request

**REJECTED**

Reason: Unauthorized recipient
```

## Workflow

1. **Monitor**: Continuously watch `Needs_Approval/` folder
2. **Detect**: Find new `.md` files with `status: pending`
3. **Track**: Record creation time for timeout calculation
4. **Wait**: Block until human modifies file or timeout occurs
5. **Parse**: Read file content for APPROVED/REJECTED keywords
6. **Rename**: 
   - `filename.md.approved` if approved
   - `filename.md.rejected` if rejected
   - `filename.md.timeout` if timed out
7. **Log**: Record decision in `Logs/action.log`
8. **Notify**: Return result to calling process

## Status Detection

The skill detects approval status by checking:

| Indicator | Status |
|-----------|--------|
| `status: approved` in frontmatter | Approved |
| `APPROVED` keyword in content | Approved |
| `status: rejected` in frontmatter | Rejected |
| `REJECTED` keyword in content | Rejected |
| File age > timeout | Timeout |
| None of the above | Pending |

## File Naming Convention

| Status | File Extension |
|--------|----------------|
| Pending | `.md` |
| Approved | `.md.approved` |
| Rejected | `.md.rejected` |
| Timeout | `.md.timeout` |

## Integration Points

| Component | Integration |
|-----------|-------------|
| **MCP Executor** | Creates approval requests, checks status |
| **Vault Watcher** | Can trigger approval monitoring |
| **Task Planner** | Waits for approval before executing actions |
| **Action Log** | Records all approval events |

## Files

| File | Purpose |
|------|---------|
| `human_approval.py` | Main approval monitoring script |
| `SKILL.md` | This documentation |
| `Logs/action.log` | Approval action log |
| `Needs_Approval/` | Pending approval requests |

## Timeout Configuration

### Command Line

```bash
# Set timeout to 2 hours (120 minutes)
python human_approval.py --timeout 120
```

### Python API

```python
from human_approval import wait_for_approval

# Wait with 2-hour timeout
result = wait_for_approval("request.md", timeout_seconds=7200)
```

### Environment Variable

```bash
export APPROVAL_TIMEOUT=7200
python human_approval.py
```

## Callback Support

Register callbacks for approval events:

```python
from human_approval import ApprovalMonitor

monitor = ApprovalMonitor()

def on_approved(filepath, info):
    print(f"Approved: {filepath}")
    # Trigger next action

def on_rejected(filepath, info):
    print(f"Rejected: {filepath}")
    # Notify user

def on_timeout(filepath, info):
    print(f"Timeout: {filepath}")
    # Log and cleanup

monitor.on_approved = on_approved
monitor.on_rejected = on_rejected
monitor.on_timeout = on_timeout

monitor.start()
```

## Error Handling

| Error | Handling |
|-------|----------|
| File not found | Log and skip |
| Permission denied | Log error, retry on next check |
| Invalid file format | Mark as rejected with error note |
| Timeout during check | Continue monitoring, log warning |

## Security Notes

- Only humans with file system access can approve/reject
- All approval decisions are logged with timestamps
- Original request content preserved in renamed files
- Timeout prevents indefinite blocking
