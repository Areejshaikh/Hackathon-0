# Personal Task Handler Skill

Manage personal domain tasks separately from business tasks with full integration into the AI Employee workflow.

## Overview

This skill enables the AI Employee to:
- Create and manage personal tasks
- Track personal goals and productivity
- Generate weekly personal reports
- Separate personal from business domains
- Integration with main scheduler

## Directory Structure

```
AI_Employee_vault/
└── Personal/
    ├── task_*.md           # Personal task files
    ├── goals.md            # Personal goals tracker
    └── statistics.md       # Personal productivity stats
```

## Usage

### Create a Personal Task

```python
from Core.personal_task_handler import create_personal_task

# Simple task
filepath = create_personal_task(
    title="Go to gym",
    content="Workout session - cardio and weights",
    category="fitness",
    priority="medium"
)

# Task with due date and tags
filepath = create_personal_task(
    title="Pay electricity bill",
    content="Monthly electricity payment",
    category="finance",
    priority="high",
    due_date="2026-02-25",
    tags=["bills", "monthly", "urgent"]
)
```

### List Personal Tasks

```python
from Core.personal_task_handler import get_personal_tasks

# All pending tasks
pending = get_personal_tasks(status="pending")

# Filter by category
health_tasks = get_personal_tasks(category="health")

# All completed tasks
completed = get_personal_tasks(status="completed")
```

### Complete a Task

```python
from Core.personal_task_handler import complete_task

complete_task(
    filepath=Path("AI_Employee_vault/Personal/task_20260218_gym.md"),
    notes="Completed 30 min cardio + weights"
)
```

### Generate Reports

```python
from Core.personal_task_handler import (
    generate_personal_statistics,
    generate_weekly_report,
    save_statistics
)

# Save statistics to file
stats_path = save_statistics()

# Generate weekly report
weekly_path = generate_weekly_report()

# Get statistics dict
stats = generate_personal_statistics()
print(f"Completion rate: {stats['completion_rate']:.1f}%")
```

### CLI Usage

```bash
# List all personal tasks
python Core/personal_task_handler.py list

# List pending tasks only
python Core/personal_task_handler.py list pending

# Create a new task
python Core/personal_task_handler.py create "Go to gym" fitness medium

# Mark task as complete
python Core/personal_task_handler.py complete task_20260218_gym.md

# View statistics
python Core/personal_task_handler.py stats

# Generate weekly report
python Core/personal_task_handler.py weekly

# Get summary
python Core/personal_task_handler.py summary

# Process pending tasks
python Core/personal_task_handler.py process
```

## Task Categories

| Category | Description |
|----------|-------------|
| health | Medical appointments, health checkups |
| finance | Bills, investments, budgeting |
| learning | Courses, reading, skill development |
| family | Family events, calls, gatherings |
| fitness | Gym, sports, exercise |
| hobbies | Personal projects, creative pursuits |
| errands | Shopping, appointments, chores |
| other | Miscellaneous tasks |

## Task File Format

```markdown
---
type: personal_task
category: fitness
priority: high
status: pending
created_at: 2026-02-18 10:00:00
due_date: 2026-02-25
tags: [health, monthly]
---

# Annual Health Checkup

Schedule and attend annual medical checkup.

## Action Items

- [ ] Call clinic to schedule appointment
- [ ] Fast for 12 hours before
- [ ] Bring insurance card
- [ ] Review results with doctor

---

## Progress

- [ ] Task started
- [ ] In progress
- [ ] Completed

---

## Completed

**Completed at:** 2026-02-20 14:30:00
**Notes:** All results normal, next checkup in 2027
```

## Integration

### With Silver Scheduler

The personal task handler integrates with the main scheduler:

```python
# In silver_scheduler.py
def run_personal_task_handler() -> Dict:
    return run_component("Personal Tasks", PERSONAL_TASK_SCRIPT)
```

### With Ralph Wiggum Loop

Personal tasks can be processed autonomously:

```markdown
# Task: Plan Weekend

- [ ] Review personal goals
- [ ] Check pending personal tasks
- [ ] Schedule fitness sessions
- [ ] Plan family time
```

### With CEO Briefing

Personal productivity can be included in weekly reports (optional):

```python
# Include personal stats in CEO briefing
personal_stats = generate_personal_statistics()
briefing_content += f"\n## Personal Productivity\n"
briefing_content += f"- Tasks completed: {personal_stats['completed']}\n"
```

## Goals Tracking

Initialize and maintain personal goals:

```python
from Core.personal_task_handler import initialize_goals_file

# Create goals file if it doesn't exist
goals_path = initialize_goals_file()
```

### Goals File Structure

```markdown
# Personal Goals

## Long-term Goals (1+ years)

- [ ] Complete marathon
- [ ] Save $50,000

## Medium-term Goals (3-12 months)

- [ ] Learn Python advanced concepts
- [ ] Take family vacation

## Short-term Goals (1-3 months)

- [ ] Read 5 books
- [ ] Exercise 3x per week

## Current Focus

- Health and fitness improvement
```

## Output Files

### Statistics File

Location: `AI_Employee_vault/Personal/statistics.md`

Contains:
- Task completion rate
- Category breakdown
- Priority distribution
- Overdue tasks

### Weekly Report

Location: `AI_Employee_vault/Reports/personal_weekly.md`

Contains:
- Tasks created this week
- Tasks completed this week
- Focus areas for next week

### Activity Log

Location: `Logs/personal_tasks.log`

JSON-formatted log entries for all actions.

## Best Practices

1. **Separate domains**: Keep personal tasks in Personal/ folder
2. **Use categories**: Always categorize tasks for better tracking
3. **Set priorities**: Mark important tasks as high/critical
4. **Review weekly**: Generate weekly reports for self-reflection
5. **Update goals**: Keep goals file current
6. **Track completion**: Mark tasks complete with notes

## Privacy Note

Personal tasks are stored separately from business tasks. Consider:
- Using encryption for sensitive personal data
- Regular cleanup of old task files
- Not sharing personal task files in business contexts

## Troubleshooting

### "Directory not found"

Run `ensure_directories()` or create the Personal folder manually.

### "No tasks found"

Check that task files have `.md` extension and are in the correct folder.

### Statistics not updating

Ensure the task files have proper frontmatter with status field.
