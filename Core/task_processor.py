#!/usr/bin/env python3
"""
Bronze Tier AI Employee - Task Processor

This script processes all tasks in the Needs_Action folder.
It completes each task, moves it to Done, and updates Dashboard.md and System_logs.md.

Usage:
    python Core/task_processor.py
"""

import os
import shutil
from datetime import datetime
from pathlib import Path
import re


# Configuration
BASE_DIR = Path(__file__).parent.parent
NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
DONE_DIR = BASE_DIR / "Done"
DASHBOARD_FILE = BASE_DIR / "Dashboard.md"
SYSTEM_LOGS_FILE = BASE_DIR / "Logs" / "System_logs.md"


def ensure_directories_exist():
    """Make sure required directories exist."""
    DONE_DIR.mkdir(parents=True, exist_ok=True)


def read_task_file(filepath):
    """
    Read a task file and return its content and metadata.
    """
    with open(filepath, 'r') as f:
        content = f.read()
    return content


def parse_task_metadata(content):
    """
    Extract metadata from task file frontmatter.
    Returns a dictionary with type, status, source, filename, created_at.
    """
    metadata = {}
    
    # Find frontmatter between --- markers
    frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if frontmatter_match:
        frontmatter = frontmatter_match.group(1)
        for line in frontmatter.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                metadata[key.strip()] = value.strip()
    
    return metadata


def complete_task_content(content):
    """
    Update task content to mark it as completed.
    Changes status to completed and checks off all checkboxes.
    """
    # Update status in frontmatter
    content = re.sub(r'status:\s*\w+', 'status: completed', content)
    
    # Check off all checkboxes (both "- [ ]" and "- [x]" formats)
    content = re.sub(r'- \[ \]', '- [x]', content)
    
    # Add completion timestamp
    completed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Add completion note if not already present
    if "Completed at:" not in content and "**Completed at:**" not in content:
        content += f"\n\n---\n**Completed at:** {completed_at}\n"
    
    return content


def move_task_to_done(filepath, content):
    """
    Move a task file from Needs_Action to Done folder.
    """
    filename = filepath.name
    dest_path = DONE_DIR / filename
    
    # Write updated content to Done folder
    with open(dest_path, 'w') as f:
        f.write(content)
    
    # Remove original file
    filepath.unlink()
    
    return dest_path


def update_dashboard(task_filename, task_type):
    """
    Update Dashboard.md:
    - Add task to Completed Tasks section
    - Remove from Pending Tasks if present
    """
    if not DASHBOARD_FILE.exists():
        print(f"[WARN] Dashboard.md not found")
        return
    
    with open(DASHBOARD_FILE, 'r') as f:
        content = f.read()
    
    completed_at = datetime.now().strftime("%Y-%m-%d")
    
    # Add to Completed Tasks section
    completed_entry = f"- [x] {task_filename} ({task_type}) - {completed_at}\n"
    
    # Find Completed Tasks section and add entry
    if "## Completed Tasks" in content:
        # Insert after the heading
        content = re.sub(
            r'(## Completed Tasks\n)',
            f'\\1{completed_entry}',
            content
        )
    else:
        # Add section if it doesn't exist
        content += f"\n## Completed Tasks\n{completed_entry}"
    
    # Remove from Pending Tasks if present (mark as completed)
    # Find the task filename in pending section and mark it
    content = re.sub(
        rf'(- \[ \] .*){re.escape(task_filename)}',
        lambda m: m.group(1).replace('[ ]', '[x]'),
        content
    )
    
    with open(DASHBOARD_FILE, 'w') as f:
        f.write(content)
    
    print(f"[DASHBOARD] Updated with completed task: {task_filename}")


def update_system_logs(task_filename, task_type):
    """
    Append an entry to System_logs.md describing the processed task.
    """
    if not SYSTEM_LOGS_FILE.exists():
        print(f"[WARN] System_logs.md not found")
        return
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_only = datetime.now().strftime("%Y-%m-%d")
    
    log_entry = f"| {timestamp} | Task processed | ✓ | {task_filename} ({task_type}) |\n"
    
    with open(SYSTEM_LOGS_FILE, 'r') as f:
        content = f.read()
    
    # Find Activity Log table and add entry
    if "| Timestamp |" in content:
        # Insert after the header row (find the separator row and insert after)
        lines = content.split('\n')
        new_lines = []
        header_found = False
        separator_found = False
        
        for i, line in enumerate(lines):
            new_lines.append(line)
            if "| Timestamp |" in line:
                header_found = True
            if header_found and not separator_found and '|---' in line:
                separator_found = True
                # Insert log entry after separator
                new_lines.append(log_entry.rstrip())
        content = '\n'.join(new_lines)
    else:
        # Add Activity Log section if it doesn't exist
        content += f"\n\n## Activity Log\n\n| Timestamp | Activity | Status | Notes |\n|-----------|----------|--------|-------|\n{log_entry}"
    
    # Also add to Log Entries section
    log_detail = f"""
### {date_only} - Task Processed
- Completed task: {task_filename}
- Type: {task_type}
- Moved to Done folder
"""
    
    if "### " not in content:
        content += f"\n{log_detail}"
    else:
        # Add before the last section or at the end
        content += f"\n{log_detail}"
    
    with open(SYSTEM_LOGS_FILE, 'w') as f:
        f.write(content)
    
    print(f"[LOGS] Appended entry for: {task_filename}")


def process_all_tasks():
    """
    Main function to process all tasks in Needs_Action folder.
    """
    print("=" * 50)
    print("Bronze Tier AI Employee - Task Processor")
    print("=" * 50)
    print(f"Processing tasks from: {NEEDS_ACTION_DIR}")
    print()
    
    ensure_directories_exist()
    
    # Get all .md files in Needs_Action
    task_files = list(NEEDS_ACTION_DIR.glob("*.md"))
    
    if not task_files:
        print("[INFO] No tasks to process in Needs_Action folder.")
        return
    
    print(f"[INFO] Found {len(task_files)} task(s) to process\n")
    
    processed_count = 0
    
    for task_file in task_files:
        print(f"[PROCESSING] {task_file.name}")
        
        try:
            # Read task file
            content = read_task_file(task_file)
            
            # Parse metadata
            metadata = parse_task_metadata(content)
            task_type = metadata.get('type', 'unknown')
            
            # Mark as completed
            completed_content = complete_task_content(content)
            
            # Move to Done folder
            dest_path = move_task_to_done(task_file, completed_content)
            print(f"  → Moved to: {dest_path}")
            
            # Update Dashboard
            update_dashboard(task_file.name, task_type)
            
            # Update System Logs
            update_system_logs(task_file.name, task_type)
            
            processed_count += 1
            print(f"  ✓ Completed\n")
            
        except Exception as e:
            print(f"  ✗ Error: {e}\n")
    
    print("=" * 50)
    print(f"[COMPLETE] Processed {processed_count}/{len(task_files)} task(s)")
    print("=" * 50)


if __name__ == "__main__":
    process_all_tasks()
