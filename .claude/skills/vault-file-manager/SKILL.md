# Vault File Manager Skill

Manage task files in AI Employee Vault workflow.

## Folders

- `AI_Employee_Vault/Inbox/` - New files
- `AI_Employee_Vault/Needs_Action/` - Pending tasks
- `AI_Employee_Vault/Done/` - Completed tasks

## Usage

```bash
# Move file to Needs_Action
python scripts/move_task.py --file myfile.md --to needs_action

# Move file to Done
python scripts/move_task.py --file task.md --to done

# Move file to Inbox
python scripts/move_task.py --file task.md --to inbox

# List files in folder
python scripts/move_task.py --list needs_action
```

## Output

JSON: `{"status": "success"|"error", "source": "...", "destination": "..."}`
