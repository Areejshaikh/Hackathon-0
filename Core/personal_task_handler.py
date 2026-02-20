#!/usr/bin/env python3
"""
Personal Task Handler - Manage personal domain tasks

Capabilities:
- Process personal tasks from AI_Employee_vault/Personal
- Separate personal from business task tracking
- Generate personal productivity reports
- Integration with main scheduler workflow

Environment Variables (Optional):
- PERSONAL_GOAL_TRACKING: Enable goal tracking (true/false)
- PERSONAL_WEEKLY_REVIEW: Enable weekly review generation (true/false)
"""

import os
import sys
import json
import re
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("personal-task-handler")

# Base directories
BASE_DIR = Path(__file__).resolve().parents[2]
VAULT_DIR = BASE_DIR / "AI_Employee_vault"
PERSONAL_DIR = VAULT_DIR / "Personal"
REPORTS_DIR = VAULT_DIR / "Reports"
LOGS_DIR = BASE_DIR / "Logs"

# File paths
PERSONAL_LOG = LOGS_DIR / "personal_tasks.log"
PERSONAL_WEEKLY_REPORT = REPORTS_DIR / "personal_weekly.md"
PERSONAL_GOALS_FILE = PERSONAL_DIR / "goals.md"
PERSONAL_STATS_FILE = PERSONAL_DIR / "statistics.md"


# =============================================================================
# ENUMS AND CONFIGURATION
# =============================================================================

class TaskCategory(Enum):
    HEALTH = "health"
    FINANCE = "finance"
    LEARNING = "learning"
    FAMILY = "family"
    FITNESS = "fitness"
    HOBBIES = "hobbies"
    ERRANDS = "errands"
    OTHER = "other"


class TaskPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories():
    """Ensure required directories exist."""
    PERSONAL_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOGGING
# =============================================================================

def log_activity(action: str, details: Dict) -> None:
    """Log personal task activity."""
    ensure_directories()
    timestamp = datetime.now().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "action": action,
        "details": details
    }

    with open(PERSONAL_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")


# =============================================================================
# TASK PARSING
# =============================================================================

def parse_task_file(filepath: Path) -> Dict:
    """
    Parse a personal task file.

    Args:
        filepath: Path to task file

    Returns:
        Task dictionary with metadata
    """
    content = filepath.read_text(encoding="utf-8")

    task = {
        "filename": filepath.name,
        "title": filepath.stem.replace("_", " ").title(),
        "content": content,
        "category": TaskCategory.OTHER.value,
        "priority": TaskPriority.MEDIUM.value,
        "status": "pending",
        "created_at": None,
        "due_date": None,
        "tags": [],
        "steps": []
    }

    # Parse frontmatter
    frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if frontmatter_match:
        frontmatter = frontmatter_match.group(1)

        # Extract category
        category_match = re.search(r'category:\s*(\w+)', frontmatter)
        if category_match:
            task["category"] = category_match.group(1).lower()

        # Extract priority
        priority_match = re.search(r'priority:\s*(\w+)', frontmatter)
        if priority_match:
            task["priority"] = priority_match.group(1).lower()

        # Extract status
        status_match = re.search(r'status:\s*(\w+)', frontmatter)
        if status_match:
            task["status"] = status_match.group(1).lower()

        # Extract created_at
        created_match = re.search(r'created_at:\s*([\d\-]+)', frontmatter)
        if created_match:
            task["created_at"] = created_match.group(1)

        # Extract due_date
        due_match = re.search(r'due_date:\s*([\d\-]+)', frontmatter)
        if due_match:
            task["due_date"] = due_match.group(1)

        # Extract tags
        tags_match = re.search(r'tags:\s*\[(.*?)\]', frontmatter)
        if tags_match:
            task["tags"] = [t.strip() for t in tags_match.group(1).split(",")]

    # Extract title from content
    h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if h1_match:
        task["title"] = h1_match.group(1).strip()

    # Extract steps
    for match in re.finditer(r'-\s*\[.\]\s*(.+)$', content, re.MULTILINE):
        task["steps"].append(match.group(1).strip())

    return task


def get_personal_tasks(status: str = None, category: str = None) -> List[Dict]:
    """
    Get all personal tasks with optional filters.

    Args:
        status: Filter by status (pending, completed)
        category: Filter by category

    Returns:
        List of task dictionaries
    """
    ensure_directories()

    if not PERSONAL_DIR.exists():
        return []

    tasks = []
    for filepath in PERSONAL_DIR.glob("*.md"):
        # Skip non-task files
        if filepath.name in ["goals.md", "statistics.md"]:
            continue

        try:
            task = parse_task_file(filepath)

            # Apply filters
            if status and task["status"] != status:
                continue
            if category and task["category"] != category:
                continue

            tasks.append(task)

        except Exception as e:
            logger.error(f"Failed to parse task {filepath.name}: {e}")

    # Sort by priority and due date
    priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    tasks.sort(key=lambda t: (priority_order.get(t["priority"], 2), t.get("due_date") or "9999"))

    return tasks


# =============================================================================
# TASK OPERATIONS
# =============================================================================

def create_personal_task(
    title: str,
    content: str,
    category: str = "other",
    priority: str = "medium",
    due_date: str = None,
    tags: List[str] = None
) -> Path:
    """
    Create a new personal task file.

    Args:
        title: Task title
        content: Task content/description
        category: Task category
        priority: Task priority
        due_date: Due date (YYYY-MM-DD)
        tags: List of tags

    Returns:
        Path to created task file
    """
    ensure_directories()

    timestamp = datetime.now()
    filename = f"task_{timestamp.strftime('%Y%m%d_%H%M%S')}_{title.lower().replace(' ', '_')[:30]}.md"
    filepath = PERSONAL_DIR / filename

    task_content = f"""---
type: personal_task
category: {category}
priority: {priority}
status: pending
created_at: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}
{"due_date: " + due_date if due_date else ""}
{"tags: [" + ", ".join(tags) + "]" if tags else ""}
---

# {title}

{content}

---

## Progress

- [ ] Task started
- [ ] In progress
- [ ] Completed

---

*Created by AI Employee Personal Task Handler*
"""

    filepath.write_text(task_content, encoding="utf-8")

    log_activity("create_task", {
        "filename": filename,
        "category": category,
        "priority": priority
    })

    logger.info(f"Created personal task: {filename}")
    return filepath


def complete_task(filepath: Path, notes: str = None) -> bool:
    """
    Mark a personal task as completed.

    Args:
        filepath: Path to task file
        notes: Optional completion notes

    Returns:
        True if successful
    """
    try:
        content = filepath.read_text(encoding="utf-8")

        # Update frontmatter status
        if 'status: pending' in content:
            content = content.replace('status: pending', 'status: completed')
        elif 'status: in_progress' in content:
            content = content.replace('status: in_progress', 'status: completed')

        # Add completion timestamp
        completion_section = f"""
---

## Completed

**Completed at:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        if notes:
            completion_section += f"\n**Notes:** {notes}\n"

        content += completion_section

        filepath.write_text(content, encoding="utf-8")

        log_activity("complete_task", {
            "filename": filepath.name,
            "notes": notes
        })

        logger.info(f"Completed personal task: {filepath.name}")
        return True

    except Exception as e:
        logger.error(f"Failed to complete task: {e}")
        return False


def update_task_status(filepath: Path, status: str) -> bool:
    """
    Update task status.

    Args:
        filepath: Path to task file
        status: New status (pending, in_progress, completed, cancelled)

    Returns:
        True if successful
    """
    try:
        content = filepath.read_text(encoding="utf-8")

        # Update status in frontmatter
        content = re.sub(r'status:\s*\w+', f'status: {status}', content)

        filepath.write_text(content, encoding="utf-8")

        log_activity("update_status", {
            "filename": filepath.name,
            "status": status
        })

        return True

    except Exception as e:
        logger.error(f"Failed to update status: {e}")
        return False


# =============================================================================
# REPORTS AND STATISTICS
# =============================================================================

def generate_personal_statistics() -> Dict:
    """Generate personal task statistics."""
    ensure_directories()

    all_tasks = get_personal_tasks()
    completed_tasks = get_personal_tasks(status="completed")
    pending_tasks = get_personal_tasks(status="pending")

    # Category breakdown
    categories = {}
    for task in all_tasks:
        cat = task["category"]
        if cat not in categories:
            categories[cat] = {"total": 0, "completed": 0, "pending": 0}
        categories[cat]["total"] += 1
        if task["status"] == "completed":
            categories[cat]["completed"] += 1
        else:
            categories[cat]["pending"] += 1

    # Priority breakdown
    priorities = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for task in pending_tasks:
        priorities[task["priority"]] = priorities.get(task["priority"], 0) + 1

    # Overdue tasks
    today = datetime.now().strftime("%Y-%m-%d")
    overdue = [t for t in pending_tasks if t.get("due_date") and t["due_date"] < today]

    stats = {
        "total_tasks": len(all_tasks),
        "completed": len(completed_tasks),
        "pending": len(pending_tasks),
        "completion_rate": len(completed_tasks) / len(all_tasks) * 100 if all_tasks else 0,
        "categories": categories,
        "priorities": priorities,
        "overdue": len(overdue),
        "overdue_tasks": [t["title"] for t in overdue[:5]]
    }

    return stats


def save_statistics() -> Path:
    """Save statistics to file."""
    ensure_directories()
    stats = generate_personal_statistics()

    content = f"""# Personal Task Statistics

**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## Overview

| Metric | Value |
|--------|-------|
| Total Tasks | {stats['total_tasks']} |
| Completed | {stats['completed']} |
| Pending | {stats['pending']} |
| Completion Rate | {stats['completion_rate']:.1f}% |
| Overdue | {stats['overdue']} |

---

## By Category

| Category | Total | Completed | Pending |
|----------|-------|-----------|---------|
"""

    for cat, data in stats["categories"].items():
        content += f"| {cat.title()} | {data['total']} | {data['completed']} | {data['pending']} |\n"

    content += f"""
## By Priority (Pending Tasks)

| Priority | Count |
|----------|-------|
| Critical | {stats['priorities']['critical']} |
| High | {stats['priorities']['high']} |
| Medium | {stats['priorities']['medium']} |
| Low | {stats['priorities']['low']} |

---

## Overdue Tasks

"""

    if stats["overdue_tasks"]:
        for task in stats["overdue_tasks"]:
            content += f"- ⚠️ {task}\n"
    else:
        content += "- ✅ No overdue tasks!\n"

    content += f"""

---

*Generated by AI Employee Personal Task Handler*
"""

    PERSONAL_STATS_FILE.write_text(content, encoding="utf-8")
    return PERSONAL_STATS_FILE


def generate_weekly_report() -> Path:
    """Generate weekly personal productivity report."""
    ensure_directories()

    # Get tasks from last 7 days
    week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    all_tasks = get_personal_tasks()

    # Filter to this week's tasks
    this_week_tasks = []
    for task in all_tasks:
        if task.get("created_at") and task["created_at"] >= week_ago:
            this_week_tasks.append(task)

    completed_this_week = [t for t in this_week_tasks if t["status"] == "completed"]

    content = f"""# Personal Weekly Report

**Week of:** {week_ago} to {datetime.now().strftime('%Y-%m-%d')}
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## Summary

- **New Tasks Created:** {len(this_week_tasks)}
- **Tasks Completed:** {len(completed_this_week)}
- **Completion Rate:** {len(completed_this_week) / len(this_week_tasks) * 100 if this_week_tasks else 0:.1f}%

---

## Completed This Week

"""

    if completed_this_week:
        for task in completed_this_week:
            content += f"- ✅ **{task['title']}** ({task['category']})\n"
    else:
        content += "- No tasks completed this week\n"

    content += f"""

## In Progress

"""

    in_progress = [t for t in this_week_tasks if t["status"] == "in_progress"]
    if in_progress:
        for task in in_progress:
            content += f"- 🔄 **{task['title']}** ({task['priority']})\n"
    else:
        content += "- No tasks in progress\n"

    content += f"""

## Focus Areas Next Week

"""

    # Get pending tasks sorted by priority
    pending = [t for t in all_tasks if t["status"] == "pending"][:5]
    if pending:
        for task in pending:
            content += f"- [ ] {task['title']}\n"
    else:
        content += "- All caught up! 🎉\n"

    content += f"""

---

*Generated by AI Employee Personal Task Handler*
"""

    PERSONAL_WEEKLY_REPORT.write_text(content, encoding="utf-8")

    log_activity("generate_weekly_report", {
        "tasks_created": len(this_week_tasks),
        "tasks_completed": len(completed_this_week)
    })

    return PERSONAL_WEEKLY_REPORT


# =============================================================================
# GOAL TRACKING
# =============================================================================

def initialize_goals_file() -> Path:
    """Initialize or update goals file."""
    ensure_directories()

    if not PERSONAL_GOALS_FILE.exists():
        content = f"""# Personal Goals

**Created:** {datetime.now().strftime('%Y-%m-%d')}
**Last Review:** {datetime.now().strftime('%Y-%m-%d')}

---

## Long-term Goals (1+ years)

- [ ] 

---

## Medium-term Goals (3-12 months)

- [ ] 

---

## Short-term Goals (1-3 months)

- [ ] 

---

## Current Focus

- 

---

*Review and update regularly*
"""
        PERSONAL_GOALS_FILE.write_text(content, encoding="utf-8")

    return PERSONAL_GOALS_FILE


# =============================================================================
# MAIN FUNCTIONS
# =============================================================================

def process_personal_tasks() -> Dict:
    """
    Process all pending personal tasks.

    Returns:
        Processing results
    """
    ensure_directories()

    pending = get_personal_tasks(status="pending")
    results = {
        "processed": 0,
        "completed": 0,
        "errors": 0,
        "tasks": []
    }

    for task in pending:
        try:
            # Check if task has steps and all are complete
            if task["steps"]:
                # In a real implementation, check step completion
                pass

            results["processed"] += 1
            results["tasks"].append({
                "filename": task["filename"],
                "title": task["title"],
                "status": "reviewed"
            })

        except Exception as e:
            logger.error(f"Error processing {task['filename']}: {e}")
            results["errors"] += 1

    # Update statistics
    save_statistics()

    log_activity("process_tasks", results)

    return results


def get_personal_summary() -> str:
    """Get a text summary of personal task status."""
    stats = generate_personal_statistics()
    pending = get_personal_tasks(status="pending")[:5]

    summary = f"""=== Personal Task Summary ===

Total Tasks: {stats['total_tasks']}
Completed: {stats['completed']} ({stats['completion_rate']:.1f}%)
Pending: {stats['pending']}
Overdue: {stats['overdue']}

Pending Tasks (Top 5):
"""

    for task in pending:
        summary += f"  - [{task['priority']}] {task['title']} ({task['category']})\n"

    return summary


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def main():
    """Main entry point for CLI usage."""
    if len(sys.argv) < 2:
        print("Usage: python personal_task_handler.py <command> [args]")
        print("")
        print("Commands:")
        print("  list [pending|completed]  - List personal tasks")
        print("  create <title>            - Create new task")
        print("  complete <file>           - Mark task as complete")
        print("  stats                     - Show statistics")
        print("  weekly                    - Generate weekly report")
        print("  summary                   - Show task summary")
        print("  process                   - Process pending tasks")
        sys.exit(1)

    command = sys.argv[1]

    try:
        if command == "list":
            status_filter = sys.argv[2] if len(sys.argv) > 2 else None
            tasks = get_personal_tasks(status=status_filter)

            print(f"\n=== Personal Tasks ({len(tasks)} found) ===\n")
            for task in tasks[:20]:
                status_icon = "✅" if task["status"] == "completed" else "⏳"
                print(f"{status_icon} [{task['priority']}] {task['title']} ({task['category']})")
                if task.get("due_date"):
                    print(f"    Due: {task['due_date']}")

        elif command == "create":
            if len(sys.argv) < 3:
                print("Usage: python personal_task_handler.py create <title> [category] [priority]")
                sys.exit(1)

            title = sys.argv[2]
            category = sys.argv[3] if len(sys.argv) > 3 else "other"
            priority = sys.argv[4] if len(sys.argv) > 4 else "medium"

            filepath = create_personal_task(title, f"Task: {title}", category, priority)
            print(f"Created task: {filepath}")

        elif command == "complete":
            if len(sys.argv) < 3:
                print("Usage: python personal_task_handler.py complete <filename>")
                sys.exit(1)

            filename = sys.argv[2]
            filepath = PERSONAL_DIR / filename

            if not filepath.exists():
                print(f"Task not found: {filename}")
                sys.exit(1)

            success = complete_task(filepath)
            print(f"Task completed: {success}")

        elif command == "stats":
            save_statistics()
            print(PERSONAL_STATS_FILE.read_text(encoding="utf-8"))

        elif command == "weekly":
            report_path = generate_weekly_report()
            print(f"Weekly report generated: {report_path}")
            print(report_path.read_text(encoding="utf-8"))

        elif command == "summary":
            print(get_personal_summary())

        elif command == "process":
            results = process_personal_tasks()
            print(f"\n=== Processing Results ===")
            print(f"Processed: {results['processed']}")
            print(f"Completed: {results['completed']}")
            print(f"Errors: {results['errors']}")

        else:
            print(f"Unknown command: {command}")
            sys.exit(1)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
