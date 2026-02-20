# Human Approval Skill

Human-in-the-loop approval for sensitive actions.

## Workflow

1. Create approval request in `AI_Employee_Vault/Needs_Approval/`
2. Human reviews and adds `APPROVED` or `REJECTED` to file
3. Script returns status

## Usage

```bash
# Request approval (blocks until decision)
python scripts/request_approval.py --action send_email --reason "Sending external email"

# Check pending requests
python scripts/request_approval.py --list

# Approve manually
python scripts/request_approval.py --approve req_001 --by username

# Reject manually
python scripts/request_approval.py --reject req_001 --by username --reason "Not authorized"
```

## Timeout

Default: 1 hour. Configurable via `--timeout` (minutes).

## Output

JSON: `{"status": "approved"|"rejected"|"timeout"|"pending", ...}`
