# Ralph Wiggum Autonomous Loop Skill

## Overview

"I'm gonna do it! I'm gonna do the thing!"

An autonomous task execution loop that automatically processes tasks from start to finish with built-in safety controls. When a task appears, the Ralph Wiggum Loop:

1. **Analyzes** the task content
2. **Creates** a Plan.md
3. **Executes** the first step
4. **Checks** the result
5. **Continues** to the next step
6. **Repeats** until completed
7. **Moves** task to Done

## Configuration

| Setting | Value |
|---------|-------|
| **Max Iterations** | 5 per task |
| **Check Interval** | 60 seconds (continuous mode) |
| **Task Directory** | `AI Employee vault/Needs_Action/` |
| **Plan Directory** | `AI Employee vault/Needs_Action/` |
| **Done Directory** | `AI Employee vault/Done/` |
| **Approval Directory** | `Needs_Approval/` |
| **Log File** | `Logs/ralph_wiggum.log` |
| **State File** | `Core/.ralph_loop_state.json` |

## Features

- **Autonomous Execution**: Tasks processed automatically without manual intervention
- **Safety Controls**: Max 5 iterations per cycle prevents runaway execution
- **Risk Detection**: Identifies risky actions requiring human approval
- **Human-in-the-Loop**: Approval workflow for sensitive operations
- **State Tracking**: Persistent state for recovery across restarts
- **Comprehensive Logging**: All actions logged to `Logs/ralph_wiggum.log`
- **Error Recovery**: Integration with error recovery system

## Usage

### Run as Script

```bash
# Show loop status
python Core/ralph_wiggum.py --status

# Run single execution cycle
python Core/ralph_wiggum.py --once

# Process specific task
python Core/ralph_wiggum.py --task "task_file.md"

# Run continuous monitoring
python Core/ralph_wiggum.py --continuous

# Custom check interval
python Core/ralph_wiggum.py --continuous --interval 30
```

### Call from Python Code

```python
from Core.ralph_wiggum import (
    run_loop_cycle,
    process_task,
    run_autonomous_loop,
    get_loop_status
)

# Run one cycle
results = run_loop_cycle()

# Process specific task
from pathlib import Path
result = process_task(Path("Needs_Action/my_task.md"))

# Get status
status = get_loop_status()
```

### Call from Scheduler

The skill integrates with the Silver Scheduler:

```python
# In silver_scheduler.py
from Core.ralph_wiggum import run_loop_cycle

# Run Ralph Wiggum Loop during scheduler cycle
ralph_results = run_loop_cycle()
```

## Workflow

### Autonomous Loop Flow

```
┌─────────────────────────────────────────────────────────────┐
│  📥 Task Appears in Needs_Action                            │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  1. 📊 ANALYZE: Extract steps, detect priority & risks      │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  2. ⚠️ RISK CHECK: Is approval required?                    │
│     - Yes → Create approval request → Wait for human        │
│     - No → Continue                                         │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  3. 📝 CREATE PLAN: Generate Plan.md with steps             │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  4. 🔄 EXECUTE LOOP (max 5 iterations)                      │
│     ┌─────────────────────────────────────────────────┐     │
│     │ For each step:                                  │     │
│     │   a. Execute step                               │     │
│     │   b. Check result                               │     │
│     │   c. Continue to next step                      │     │
│     └─────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  5. ✅ COMPLETE: Move task to Done folder                   │
└─────────────────────────────────────────────────────────────┘
```

### Risk Detection

The loop automatically detects risky actions that require human approval:

**Risky Keywords:**
- delete, remove, drop, destroy, erase, wipe
- format, reset, overwrite, replace, modify config
- sudo, admin, permission, credential, password
- api key, secret, token, private, encrypt, decrypt

**Risky File Patterns:**
- `.env`, `.key`, `.pem`, `.crt`
- Files containing: password, secret, credential, config

**Destructive Operations:**
- `rm -rf`, `del /`, `drop table`, `format`

## Loop States

| State | Description |
|-------|-------------|
| **idle** | Task waiting to be processed |
| **analyzing** | Analyzing task content |
| **planning** | Creating execution plan |
| **executing** | Running step execution |
| **checking** | Verifying step result |
| **waiting_approval** | Awaiting human approval |
| **completed** | Task finished successfully |
| **error** | Error occurred during execution |
| **max_iterations** | Max iterations reached |

## Approval Request Format

When a risky task is detected, an approval request is created:

```markdown
---
request_id: ralph_20260217_150000
action_type: ralph_wiggum_autonomous
status: pending
created_at: 2026-02-17 15:00:00
task_name: task_file.md
---

# Ralph Wiggum Approval Request

**Task:** task_file.md
**Request ID:** ralph_20260217_150000

## Risk Assessment

- ⚠️ Contains risky keyword: delete
- ⚠️ Risky filename pattern: .env

## Proposed Steps

1. Read configuration file
2. Delete old backup files
3. Create new backup

---

*To approve: Change status to 'approved' and add 'approved_by' field*
```

## Plan Format

Generated plans include:

```markdown
---
type: ralph_wiggum_plan
status: in_progress
created_at: 2026-02-17 15:00:00
source_task: task_file.md
priority: medium
loop_version: 1.0
---

# Ralph Wiggum Autonomous Plan: task_file.md

**Generated:** 2026-02-17 15:00:00
**Priority:** MEDIUM
**Max Iterations:** 5

---

## "I'm Gonna Do The Thing!"

This plan is being executed autonomously by the Ralph Wiggum Loop.

## Steps

1. Review task content
2. Identify required actions
3. Execute tasks

## Execution State

- **Current Iteration:** 0/5
- **Status:** Starting autonomous execution
```

## State Tracking

The loop maintains state in `Core/.ralph_loop_state.json`:

```json
{
  "task_file.md": {
    "status": "executing",
    "iteration": 2,
    "steps_completed": ["Step 1", "Step 2"],
    "steps_remaining": ["Step 3"],
    "created_at": "2026-02-17T15:00:00",
    "updated_at": "2026-02-17T15:02:00",
    "approval_pending": false
  }
}
```

## Integration Points

| Component | Integration |
|-----------|-------------|
| **Silver Scheduler** | Runs every scheduler cycle |
| **Task Planner** | Processes created plans |
| **Human Approval** | Requests approval for risky tasks |
| **Error Recovery** | Handles execution errors |
| **CEO Briefing** | Reports task completion metrics |

## Files

| File | Purpose |
|------|---------|
| `Core/ralph_wiggum.py` | Main loop script |
| `SKILL.md` | This documentation |
| `Logs/ralph_wiggum.log` | Loop execution log |
| `Core/.ralph_loop_state.json` | State tracker |
| `Needs_Approval/approval_ralph_*.md` | Approval requests |

## Safety Features

### Max Iterations
- Limits execution to 5 iterations per cycle
- Prevents runaway loops
- Remaining steps processed in next cycle

### Risk Detection
- Scans content for risky keywords
- Checks filename patterns
- Detects destructive operations
- Creates approval requests automatically

### Human Approval
- Risky tasks require explicit approval
- Approval status checked before execution
- Rejected tasks are not processed

### State Persistence
- State saved after each step
- Recovery from interruptions
- No duplicate processing

## Output Locations

| Output | Location |
|--------|----------|
| Plans | `AI Employee vault/Needs_Action/ralph_plan_*.md` |
| Completed tasks | `AI Employee vault/Done/` |
| Approval requests | `Needs_Approval/approval_ralph_*.md` |
| Logs | `Logs/ralph_wiggum.log` |
| State | `Core/.ralph_loop_state.json` |

## Example Session

```
$ python Core/ralph_wiggum.py --once

[RALPH] [INFO] 🦷 Starting Ralph Wiggum Loop cycle
[RALPH] [INFO] Found 1 pending task(s)
[RALPH] [INFO] 📋 Processing task: review_report.md
[RALPH] [INFO] 🦷 Starting Ralph Wiggum Loop for: review_report.md
[RALPH] [INFO] 📊 Step 1: Analyzing task...
[RALPH] [INFO] Analysis complete: 3 steps, priority=medium, risky=False
[RALPH] [INFO] 📝 Step 2: Creating plan...
[RALPH] [INFO] Plan created: ralph_plan_20260217_150000_review_report.md
[RALPH] [INFO] 🔄 Step 3-6: Starting execution loop (max 5 iterations)
[RALPH] [INFO] 🔁 Iteration 1/5
[RALPH] [INFO] ✅ Step completed: Review report content
[RALPH] [INFO] 🔁 Iteration 2/5
[RALPH] [INFO] ✅ Step completed: Identify key findings
[RALPH] [INFO] 🔁 Iteration 3/5
[RALPH] [INFO] ✅ Step completed: Summarize results
[RALPH] [INFO] 🎉 All steps completed!
[RALPH] [SUCCESS] Moved task to Done: review_report.md
[RALPH] [INFO] 📊 Loop finished: 3 completed, 0 failed

============================================================
Ralph Wiggum Loop Cycle Results
============================================================
Tasks Processed:     1
Tasks Completed:     1
Pending Approval:    0
Tasks with Errors:   0
============================================================
```

## Troubleshooting

### Task stuck in waiting_approval
- Check `Needs_Approval/` for approval request
- Update status to 'approved' or 'rejected'

### Max iterations reached
- Task has more than 5 steps
- Remaining steps will be processed in next cycle
- Consider breaking complex tasks into smaller units

### Task in error state
- Check `Logs/ralph_wiggum.log` for details
- Review error message in state file
- Use error recovery system if needed

## Best Practices

1. **Review risky tasks**: Check approval requests promptly
2. **Monitor logs**: Review `ralph_wiggum.log` regularly
3. **Break complex tasks**: Keep tasks under 5 steps for single-cycle completion
4. **Clear naming**: Use descriptive task filenames
5. **Status updates**: Update task status in files for tracking
