# MCP Executor Skill

## Overview

Executes external actions on behalf of the AI workflow, including sending Gmail emails and posting LinkedIn messages. Respects human-in-the-loop approvals and provides comprehensive error handling with retry capabilities.

## Configuration

| Setting | Value |
|---------|-------|
| **Approval Directory** | `Needs_Approval/` |
| **Log File** | `Logs/action.log` |
| **Max Retries** | 3 |
| **Retry Delay** | 5 seconds |
| **Timeout** | 30 seconds per action |

## Features

- **External Action Execution**: Send emails and post messages via MCP servers
- **Human-in-the-Loop**: Checks approval folder before executing sensitive actions
- **Retry Logic**: Automatic retry with exponential backoff on failures
- **Comprehensive Logging**: All actions logged to `Logs/action.log`
- **Error Handling**: Graceful error handling with detailed error reports
- **Callable Interface**: Can be triggered by watchers, schedulers, or AI workflow

## Supported Actions

| Action | MCP Server | Description |
|--------|------------|-------------|
| `send_email` | `gmail-send` | Send Gmail email |
| `post_linkedin` | `linkedin-post` | Post LinkedIn message |

## Usage

### Run as Script

```bash
# Execute actions from a request file
python mcp_execute.py --request request.json

# Execute a specific action type
python mcp_execute.py --action send_email --to user@example.com --subject "Hello" --body "Message"

# Check pending approvals
python mcp_execute.py --check-approvals

# Show help
python mcp_execute.py --help
```

### Call from Python Code

```python
from mcp_execute import execute_action, check_approval, execute_with_approval

# Execute an action directly (for non-sensitive actions)
result = execute_action(
    action_type="send_email",
    params={"to": "user@example.com", "subject": "Hello", "body": "Message"}
)

# Check if action requires approval
requires_approval = check_approval("send_email", params)

# Execute with approval check
result = execute_with_approval(
    action_type="send_email",
    params={"to": "user@example.com", "subject": "Hello", "body": "Message"},
    require_approval=True
)
```

### Request File Format

Create a JSON request file for batch execution:

```json
{
  "request_id": "req_20260217_001",
  "actions": [
    {
      "type": "send_email",
      "params": {
        "to": "user@example.com",
        "subject": "Meeting Reminder",
        "body": "This is a reminder for our meeting tomorrow."
      },
      "requires_approval": true
    },
    {
      "type": "post_linkedin",
      "params": {
        "content": "Excited to share our latest project update!",
        "visibility": "public"
      },
      "requires_approval": true
    }
  ]
}
```

## Workflow

1. **Receive Request**: Accept action request from AI workflow
2. **Check Approval**: Verify if action requires human approval
3. **Validate**: Check `Needs_Approval/` folder for approval files
4. **Execute**: Call appropriate MCP server tool
5. **Retry**: On failure, retry with exponential backoff (max 3 times)
6. **Log**: Record action result in `Logs/action.log`
7. **Report**: Return execution status

## Approval System

### Actions Requiring Approval

| Action Type | Approval Required |
|-------------|-------------------|
| `send_email` | Yes (external communication) |
| `post_linkedin` | Yes (public posting) |

### Approval File Format

Place approval files in `Needs_Approval/`:

```markdown
---
request_id: req_20260217_001
action_type: send_email
approved_by: human_user
approved_at: 2026-02-17 10:00:00
---

# Approval Granted

**Action:** Send Email
**Recipient:** user@example.com
**Subject:** Meeting Reminder

Approved for execution.
```

### Check Approval

```python
from mcp_execute import has_approval

# Check if request has approval
if has_approval("req_20260217_001"):
    execute_action(...)
else:
    log_action("Pending approval", "WARN")
```

## Error Handling

### Retry Strategy

| Attempt | Delay |
|---------|-------|
| 1 | Immediate |
| 2 | 5 seconds |
| 3 | 10 seconds |

### Error Types

| Error | Handling |
|-------|----------|
| `MCPConnectionError` | Retry with backoff |
| `MCPTimeoutError` | Retry with backoff |
| `ApprovalRequiredError` | Log and wait for approval |
| `ValidationError` | Log and skip (no retry) |
| `UnknownActionError` | Log and skip (no retry) |

## Integration Points

| Component | Integration |
|-----------|-------------|
| **Vault Watcher** | Triggers action execution on file events |
| **Task Planner** | Requests external actions for task completion |
| **Scheduler** | Runs periodic action execution |
| **Action Log** | Records all execution events |

## Files

| File | Purpose |
|------|---------|
| `mcp_execute.py` | Main executor script |
| `SKILL.md` | This documentation |
| `Logs/action.log` | Action execution log |
| `Needs_Approval/` | Pending approval requests |

## MCP Server Configuration

### Gmail Send

```python
# MCP Server: gmail-send
# Tool: send_email
params = {
    "to": "recipient@example.com",
    "subject": "Email Subject",
    "body": "Email body content",
    "cc": "optional@example.com",  # Optional
    "bcc": "optional@example.com"  # Optional
}
```

### LinkedIn Post

```python
# MCP Server: linkedin-post
# Tool: create_post
params = {
    "content": "Post content here",
    "visibility": "public"  # or "connections", "private"
}
```

## Logging Format

```
[YYYY-MM-DD HH:MM:SS] [LEVEL] Message
```

### Log Levels

| Level | Description |
|-------|-------------|
| `INFO` | Normal operation |
| `SUCCESS` | Action completed successfully |
| `WARN` | Warning (e.g., pending approval) |
| `ERROR` | Action failed |
| `RETRY` | Retry attempt |

## Output

### Success Response

```json
{
  "status": "success",
  "action_id": "act_20260217_001",
  "action_type": "send_email",
  "result": {
    "message_id": "msg_12345",
    "sent_at": "2026-02-17T10:00:00Z"
  },
  "retries": 0
}
```

### Error Response

```json
{
  "status": "error",
  "action_id": "act_20260217_001",
  "action_type": "send_email",
  "error": "MCP connection timeout",
  "retries": 3,
  "last_error": "Connection refused"
}
```

## Security Notes

- All external actions are logged for audit purposes
- Approval files must be created by authorized humans
- Sensitive credentials handled by MCP servers (not stored locally)
- Request files should not contain sensitive data
