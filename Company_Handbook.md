# Company Handbook

## Rules

1. **Never take destructive actions without confirmation**
   - Always verify before deleting, modifying, or removing files/data

2. **Move complete tasks to Done**
   - Once a task is finished, move it from `Needs_Action` to `Done` folder

3. **Keep task files structured**
   - Use consistent naming conventions
   - Include timestamps and status in task files

4. **If unsure, ask for clarification**
   - When requirements are ambiguous, request clarification before proceeding

## Agent Skills

### "Make a Plan for Tasks" Workflow

When the user says **"Make a plan for tasks"**, execute this workflow:

1. Read all files in `Needs_Action/` folder
2. Analyze what types of tasks are pending (type, priority, complexity)
3. Identify risks and unclear items
4. Create a new file inside `Plans/` named: `Plan_<timestamp>.md`

**The Plan file includes:**
- Summary of pending tasks (table format)
- Suggested order of execution (phased by priority)
- Risks or unclear items
- A short strategy paragraph

**Important:** This is only a planning document. Do NOT complete tasks yet.

**Command:** `python Core/task_planner.py`

### "Process Tasks" Workflow

When the user says **"Process Tasks"**, execute this workflow:

1. Open the `Needs_Action/` folder
2. Read each task file
3. Understand the task from its content
4. Mark its status as `completed` inside the file
5. Move the file to the `Done/` folder
6. Update `Dashboard.md`:
   - Add the task under "Completed Tasks"
   - Remove it from "Pending Tasks" if present
7. Append a short entry to `Logs/System_logs.md`

**Command:** `python Core/task_processor.py`

## Project Structure

```
bronze-ai-employee/
├── Inbox/          # New incoming items
├── Needs_Action/   # Tasks requiring attention
├── Core/           # Core system modules
├── Logs/           # System logs
├── Plans/          # Planning documents
└── Done/           # Completed tasks
```
