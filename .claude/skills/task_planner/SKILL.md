# Task Planner Skill

## Overview

Analyzes new `.md` files in the AI Employee Vault Inbox, creates step-by-step execution plans, and manages the task workflow from Inbox to Done.

## Configuration

| Setting | Value |
|---------|-------|
| **Input Directory** | `AI Employee vault/Inbox/` |
| **Plans Directory** | `AI Employee vault/Needs_Action/` |
| **Done Directory** | `AI Employee vault/Done/` |
| **Log File** | `Logs/action.log` |
| **Processed Tracker** | `Core/.vault_task_planner_processed.txt` |

## Features

- **Content Analysis**: Reads and analyzes `.md` file content to extract tasks
- **Plan Generation**: Creates structured `plan.md` with step-by-step instructions
- **Idempotent Processing**: Each file is processed only once
- **Workflow Integration**: Moves processed files to Done folder
- **Comprehensive Logging**: All actions logged to `Logs/action.log`
- **Callable Interface**: Can be triggered by watcher or scheduler

## Usage

### Run as Script

```bash
# Process all pending files (continuous mode)
python task_planner.py

# Process once and exit
python task_planner.py --once

# Process a specific file
python task_planner.py --file "filename.md"

# Show help
python task_planner.py --help
```

### Call from Python Code

```python
from task_planner import process_inbox_files, analyze_and_plan

# Process all new files in inbox
process_inbox_files()

# Analyze a specific file and create plan
analyze_and_plan("filename.md")
```

### Call from Watcher/Scheduler

The skill exposes callable functions for integration:

```python
# Import the planner module
import sys
sys.path.insert(0, '/path/to/bronze-ai-employee')
from task_planner import process_inbox_files

# Trigger from watcher
result = process_inbox_files(once=True)
```

## Workflow

1. **Detect**: Scan `AI Employee vault/Inbox/` for new `.md` files
2. **Verify**: Check if file was already processed (idempotency)
3. **Analyze**: Read file content and extract key information
4. **Plan**: Generate `plan.md` with structured steps
5. **Move**: Transfer original file to `Needs_Action/` with plan
6. **Log**: Record all actions in `Logs/action.log`
7. **Complete**: Mark file as processed

## Plan Structure

Generated `plan.md` files include:

```markdown
---
type: task_plan
status: pending
created_at: YYYY-MM-DD HH:MM:SS
source_file: original_filename.md
priority: auto-detected
---

# Task Plan: [Title from content]

## Summary
[Brief description extracted from content]

## Steps

1. [Step 1 extracted from analysis]
2. [Step 2 extracted from analysis]
3. ...

## Required Actions
- [ ] Action item 1
- [ ] Action item 2

## Notes
[Additional context from content analysis]
```

## Content Analysis

The planner analyzes content for:

| Element | Detection |
|---------|-----------|
| **Title** | First H1 heading or filename |
| **Tasks** | Checkboxes (`- [ ]`), numbered lists |
| **Actions** | Imperative verbs, action keywords |
| **Priority** | Keywords: urgent, important, ASAP |
| **Dependencies** | References to other files/links |
| **Deadlines** | Date patterns in content |

## Integration Points

| Component | Integration |
|-----------|-------------|
| **Vault Watcher** | Triggered when new files detected |
| **Scheduler** | Can run on timed intervals |
| **File Manager** | Moves files between folders |
| **Action Log** | Records all processing events |

## Files

| File | Purpose |
|------|---------|
| `task_planner.py` | Main planner script |
| `SKILL.md` | This documentation |
| `Logs/action.log` | Action and event log |
| `Core/.vault_task_planner_processed.txt` | Processed files tracker |

## Error Handling

- **File Not Found**: Logged and skipped
- **Parse Errors**: Creates minimal plan with error note
- **Move Failures**: Logs error, retries on next run
- **Permission Errors**: Logged with full details

## Idempotency

The skill ensures files are processed only once:

1. Processed filenames stored in tracker file
2. Before processing, checks if filename exists in tracker
3. Skips already-processed files silently
4. Tracker persists across restarts

## Output Locations

| Output | Location |
|--------|----------|
| Plan files | `AI Employee vault/Needs_Action/plan_*.md` |
| Processed originals | `AI Employee vault/Needs_Action/` (with plan) |
| Completed files | `AI Employee vault/Done/` (after task completion) |
| Logs | `Logs/action.log` |
