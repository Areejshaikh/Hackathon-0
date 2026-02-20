#!/usr/bin/env python3
"""
Task Planner - AI Employee Vault Task Analysis and Planning

This script analyzes .md files in the AI Employee Vault Inbox,
creates step-by-step plans, and manages the task workflow.

Features:
- Content analysis and plan generation
- Idempotent processing (same file processed once)
- Integration with vault file manager
- Comprehensive action logging
- Callable interface for watchers/schedulers

Usage:
    python task_planner.py              # Process all pending files
    python task_planner.py --once       # Single run and exit
    python task_planner.py --file X.md  # Process specific file
"""

import os
import sys
import re
import shutil
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent
VAULT_DIR = BASE_DIR / "AI Employee vault"
INBOX_DIR = VAULT_DIR / "Inbox"
NEEDS_ACTION_DIR = VAULT_DIR / "Needs_Action"
DONE_DIR = VAULT_DIR / "Done"
LOGS_DIR = BASE_DIR / "Logs"
CORE_DIR = BASE_DIR / "Core"

# Processed files tracker
PROCESSED_TRACKER = CORE_DIR / ".vault_task_planner_processed.txt"

# Action log file
ACTION_LOG = LOGS_DIR / "action.log"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """Create required directories if they don't exist."""
    for directory in [INBOX_DIR, NEEDS_ACTION_DIR, DONE_DIR, LOGS_DIR, CORE_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOGGING
# =============================================================================

def log_action(message: str, level: str = "INFO"):
    """
    Log an action to the action.log file.
    
    Args:
        message: The message to log
        level: Log level (INFO, ERROR, WARN, SUCCESS)
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}\n"
    
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        with open(ACTION_LOG, 'a') as f:
            f.write(log_entry)
        print(f"[{level}] {message}")
    except Exception as e:
        print(f"[ERROR] Failed to write to action log: {e}")


# =============================================================================
# FILE TRACKING (IDEMPOTENCY)
# =============================================================================

def load_processed_files() -> set:
    """
    Load the set of already processed filenames.
    Returns an empty set if tracker doesn't exist.
    """
    try:
        if not PROCESSED_TRACKER.exists():
            return set()
        
        with open(PROCESSED_TRACKER, 'r') as f:
            return {line.strip() for line in f if line.strip()}
    except Exception as e:
        log_action(f"Failed to load processed files tracker: {e}", "ERROR")
        return set()


def save_processed_file(filename: str):
    """
    Add a filename to the tracker to mark it as processed.
    
    Args:
        filename: The name of the file to mark as processed
    """
    try:
        with open(PROCESSED_TRACKER, 'a') as f:
            f.write(filename + '\n')
        log_action(f"Marked '{filename}' as processed")
    except Exception as e:
        log_action(f"Failed to save processed file '{filename}': {e}", "ERROR")


def is_file_processed(filename: str, processed_files: set) -> bool:
    """
    Check if a file has already been processed.
    
    Args:
        filename: The filename to check
        processed_files: Set of processed filenames
        
    Returns:
        True if file was already processed, False otherwise
    """
    return filename in processed_files


# =============================================================================
# CONTENT ANALYSIS
# =============================================================================

def extract_title(content: str, filename: str) -> str:
    """
    Extract title from content or use filename.
    
    Args:
        content: File content
        filename: Original filename
        
    Returns:
        Extracted or derived title
    """
    # Try to find first H1 heading
    h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if h1_match:
        return h1_match.group(1).strip()
    
    # Try to find first H2 heading
    h2_match = re.search(r'^##\s+(.+)$', content, re.MULTILINE)
    if h2_match:
        return h2_match.group(1).strip()
    
    # Fall back to filename without extension
    name = Path(filename).stem
    return name.replace('_', ' ').replace('-', ' ').title()


def detect_priority(content: str) -> str:
    """
    Detect priority level from content keywords.
    
    Args:
        content: File content
        
    Returns:
        Priority level: 'high', 'medium', or 'low'
    """
    content_lower = content.lower()
    
    # High priority indicators
    high_keywords = ['urgent', 'asap', 'critical', 'immediate', 'emergency', 
                     'high priority', 'must do', 'deadline']
    for keyword in high_keywords:
        if keyword in content_lower:
            return 'high'
    
    # Low priority indicators
    low_keywords = ['low priority', 'when possible', 'optional', 'nice to have',
                    'someday', 'backlog']
    for keyword in low_keywords:
        if keyword in content_lower:
            return 'low'
    
    return 'medium'


def extract_tasks(content: str) -> List[str]:
    """
    Extract task items from content.
    
    Args:
        content: File content
        
    Returns:
        List of extracted tasks
    """
    tasks = []
    
    # Find checkbox items
    checkbox_pattern = r'-\s*\[.\]\s*(.+)$'
    for match in re.finditer(checkbox_pattern, content, re.MULTILINE):
        tasks.append(match.group(1).strip())
    
    # Find numbered list items (potential tasks)
    numbered_pattern = r'^\d+\.\s+(.+)$'
    for match in re.finditer(numbered_pattern, content, re.MULTILINE):
        task = match.group(1).strip()
        if task not in tasks:
            tasks.append(task)
    
    # Find action-oriented lines
    action_keywords = ['create', 'update', 'fix', 'implement', 'review', 
                       'check', 'verify', 'test', 'deploy', 'document']
    for line in content.split('\n'):
        line = line.strip()
        if line and not line.startswith('#') and not line.startswith('-'):
            for keyword in action_keywords:
                if line.lower().startswith(keyword):
                    if line not in tasks and len(line) < 200:
                        tasks.append(line)
                    break
    
    return tasks[:10]  # Limit to 10 tasks


def extract_summary(content: str, max_length: int = 300) -> str:
    """
    Extract a brief summary from content.
    
    Args:
        content: File content
        max_length: Maximum summary length
        
    Returns:
        Extracted summary text
    """
    # Remove frontmatter
    content_no_frontmatter = re.sub(r'^---\n.*?\n---\n', '', content, flags=re.DOTALL)
    
    # Remove headings and get first paragraph
    lines = content_no_frontmatter.split('\n')
    summary_lines = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith('#'):
            continue
        if line.startswith('-') or re.match(r'^\d+\.', line):
            continue
        summary_lines.append(line)
        if len(' '.join(summary_lines)) >= max_length:
            break
    
    summary = ' '.join(summary_lines)
    if len(summary) > max_length:
        summary = summary[:max_length-3] + '...'
    
    return summary if summary else "No summary available. Review the file content for details."


def extract_links_and_references(content: str) -> List[str]:
    """
    Extract wiki links and references from content.
    
    Args:
        content: File content
        
    Returns:
        List of extracted links/references
    """
    refs = []
    
    # Wiki links [[name]]
    wiki_pattern = r'\[\[([^\]]+)\]\]'
    for match in re.finditer(wiki_pattern, content):
        refs.append(match.group(1))
    
    # Markdown links [text](url)
    md_pattern = r'\[([^\]]+)\]\(([^)]+)\)'
    for match in re.finditer(md_pattern, content):
        refs.append(f"{match.group(1)}: {match.group(2)}")
    
    return refs


def detect_deadlines(content: str) -> List[str]:
    """
    Detect potential deadlines or dates in content.
    
    Args:
        content: File content
        
    Returns:
        List of detected dates/deadlines
    """
    dates = []
    
    # Common date patterns
    patterns = [
        r'\b(\d{1,2}/\d{1,2}/\d{2,4})\b',  # MM/DD/YYYY
        r'\b(\d{4}-\d{2}-\d{2})\b',         # YYYY-MM-DD
        r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b',
        r'\b(due\s+(by|on)?\s+[\w\s\d,]+)',
        r'\b(deadline[:\s]+[\w\s\d,]+)',
    ]
    
    for pattern in patterns:
        for match in re.finditer(pattern, content, re.IGNORECASE):
            dates.append(match.group(0).strip())
    
    return list(set(dates))[:5]  # Limit to 5 unique dates


def analyze_content(content: str, filename: str) -> Dict:
    """
    Perform comprehensive content analysis.
    
    Args:
        content: File content
        filename: Original filename
        
    Returns:
        Dictionary with analysis results
    """
    return {
        'title': extract_title(content, filename),
        'priority': detect_priority(content),
        'summary': extract_summary(content),
        'tasks': extract_tasks(content),
        'references': extract_links_and_references(content),
        'deadlines': detect_deadlines(content),
        'word_count': len(content.split()),
        'line_count': len(content.split('\n')),
    }


# =============================================================================
# PLAN GENERATION
# =============================================================================

def generate_plan(analysis: Dict, original_filename: str, content: str) -> str:
    """
    Generate a structured plan markdown file.
    
    Args:
        analysis: Content analysis results
        original_filename: Original file name
        content: Original file content
        
    Returns:
        Formatted plan markdown content
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Build steps from tasks
    steps = ""
    if analysis['tasks']:
        for i, task in enumerate(analysis['tasks'], 1):
            steps += f"{i}. {task}\n"
    else:
        steps = "1. Review the file content thoroughly\n2. Identify required actions\n3. Execute necessary tasks\n"
    
    # Build checklist
    checklist = ""
    if analysis['tasks']:
        for task in analysis['tasks'][:5]:
            checklist += f"- [ ] {task}\n"
    else:
        checklist = "- [ ] Review file content\n- [ ] Identify action items\n- [ ] Complete required tasks\n"
    
    # Build references section
    refs_section = ""
    if analysis['references']:
        refs_section = "\n## References\n\n"
        for ref in analysis['references']:
            refs_section += f"- {ref}\n"
    
    # Build deadlines section
    deadlines_section = ""
    if analysis['deadlines']:
        deadlines_section = "\n## Deadlines\n\n"
        for deadline in analysis['deadlines']:
            deadlines_section += f"- {deadline}\n"
    
    plan = f"""---
type: task_plan
status: pending
created_at: {timestamp}
source_file: {original_filename}
priority: {analysis['priority']}
---

# Task Plan: {analysis['title']}

**Generated:** {timestamp}
**Source:** `{original_filename}`
**Priority:** {analysis['priority'].upper()}

---

## Summary

{analysis['summary']}

---

## Steps

{steps}
## Required Actions

{checklist}
## File Statistics

- **Word Count:** {analysis['word_count']}
- **Line Count:** {analysis['line_count']}
{refs_section}{deadlines_section}
## Notes

This plan was automatically generated from the inbox file.
Review and adjust steps as needed before execution.

---

*Plan generated by Task Planner Skill*
"""
    
    return plan


# =============================================================================
# FILE OPERATIONS
# =============================================================================

def read_file(filepath: Path) -> str:
    """
    Read file content.
    
    Args:
        filepath: Path to file
        
    Returns:
        File content as string
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()


def write_file(filepath: Path, content: str):
    """
    Write content to file.
    
    Args:
        filepath: Path to file
        content: Content to write
    """
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)


def move_file_to_needs_action(source: Path, plan_content: str, original_filename: str) -> Tuple[Path, Path]:
    """
    Move original file to Needs_Action along with its plan.
    
    Args:
        source: Source file path
        plan_content: Generated plan content
        original_filename: Original filename
        
    Returns:
        Tuple of (plan_path, original_path) in Needs_Action
    """
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    
    # Generate plan filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = Path(original_filename).stem.replace(' ', '_').replace('.', '_')
    plan_filename = f"plan_{timestamp}_{safe_name}.md"
    plan_path = NEEDS_ACTION_DIR / plan_filename
    
    # Write plan file
    write_file(plan_path, plan_content)
    log_action(f"Created plan: {plan_filename}", "SUCCESS")
    
    # Move original file to Needs_Action
    dest_path = NEEDS_ACTION_DIR / original_filename
    if dest_path.exists():
        # Handle name collision
        base = Path(original_filename).stem
        suffix = Path(original_filename).suffix
        counter = 1
        while dest_path.exists():
            dest_path = NEEDS_ACTION_DIR / f"{base}_{counter}{suffix}"
            counter += 1
    
    shutil.move(str(source), str(dest_path))
    log_action(f"Moved '{original_filename}' to Needs_Action")
    
    return plan_path, dest_path


def move_file_to_done(source: Path) -> Path:
    """
    Move a file from Needs_Action to Done.
    
    Args:
        source: Source file path (should be in Needs_Action)
        
    Returns:
        Destination path in Done folder
    """
    DONE_DIR.mkdir(parents=True, exist_ok=True)
    
    dest_path = DONE_DIR / source.name
    if dest_path.exists():
        # Handle name collision
        base = source.stem
        suffix = source.suffix
        counter = 1
        while dest_path.exists():
            dest_path = DONE_DIR / f"{base}_{counter}{suffix}"
            counter += 1
    
    shutil.move(str(source), str(dest_path))
    log_action(f"Moved '{source.name}' to Done", "SUCCESS")
    
    return dest_path


# =============================================================================
# MAIN PROCESSING
# =============================================================================

def get_inbox_files() -> List[Path]:
    """
    Get all .md files in the Inbox directory.
    
    Returns:
        List of file paths
    """
    if not INBOX_DIR.exists():
        return []
    
    return [
        f for f in INBOX_DIR.iterdir()
        if f.is_file() and f.suffix.lower() == '.md' and not f.name.startswith('.')
    ]


def analyze_and_plan(filename: str) -> Optional[Dict]:
    """
    Analyze a file and create a plan. Main callable function for watchers/schedulers.
    
    Args:
        filename: Name of file in Inbox to process
        
    Returns:
        Dict with processing results, or None if failed/skipped
    """
    ensure_directories_exist()
    
    source_path = INBOX_DIR / filename
    
    # Check if file exists
    if not source_path.exists():
        log_action(f"File not found in Inbox: {filename}", "ERROR")
        return None
    
    # Check if already processed (idempotency)
    processed_files = load_processed_files()
    if is_file_processed(filename, processed_files):
        log_action(f"File already processed, skipping: {filename}")
        return {'status': 'skipped', 'reason': 'already_processed', 'filename': filename}
    
    try:
        # Read file content
        log_action(f"Analyzing: {filename}")
        content = read_file(source_path)
        
        # Analyze content
        analysis = analyze_content(content, filename)
        log_action(f"Analysis complete: {analysis['word_count']} words, {len(analysis['tasks'])} tasks found")
        
        # Generate plan
        plan_content = generate_plan(analysis, filename, content)
        
        # Move file and create plan in Needs_Action
        plan_path, original_path = move_file_to_needs_action(source_path, plan_content, filename)
        
        # Mark as processed
        save_processed_file(filename)
        
        log_action(f"Plan created successfully for '{filename}'", "SUCCESS")
        
        return {
            'status': 'success',
            'filename': filename,
            'plan_path': str(plan_path),
            'original_path': str(original_path),
            'analysis': analysis
        }
        
    except Exception as e:
        log_action(f"Failed to process '{filename}': {e}", "ERROR")
        return {'status': 'error', 'reason': str(e), 'filename': filename}


def process_inbox_files(once: bool = False) -> Dict:
    """
    Process all new files in the Inbox. Main entry point for watchers/schedulers.
    
    Args:
        once: If True, process once and return. If False, run continuously.
        
    Returns:
        Dict with processing summary
    """
    ensure_directories_exist()
    
    processed_files = load_processed_files()
    inbox_files = get_inbox_files()
    
    # Filter out already processed files
    new_files = [f for f in inbox_files if not is_file_processed(f.name, processed_files)]
    
    if not new_files:
        log_action("No new files to process in Inbox")
        return {'processed': 0, 'skipped': len(inbox_files), 'errors': 0}
    
    log_action(f"Found {len(new_files)} new file(s) to process")
    
    results = {'processed': 0, 'skipped': 0, 'errors': 0, 'files': []}
    
    for file_path in new_files:
        result = analyze_and_plan(file_path.name)
        results['files'].append(result)
        
        if result:
            if result['status'] == 'success':
                results['processed'] += 1
            elif result['status'] == 'skipped':
                results['skipped'] += 1
            else:
                results['errors'] += 1
    
    log_action(f"Processing complete: {results['processed']} processed, {results['errors']} errors")
    
    return results


def run_continuous():
    """Run the planner in continuous monitoring mode."""
    import time
    
    print("=" * 50)
    print("Task Planner - Continuous Monitoring")
    print("=" * 50)
    print(f"Monitoring: {INBOX_DIR}")
    print(f"Plans created in: {NEEDS_ACTION_DIR}")
    print(f"Action log: {ACTION_LOG}")
    print("Press Ctrl+C to stop\n")
    
    log_action("Task Planner started (continuous mode)")
    
    try:
        while True:
            process_inbox_files(once=True)
            time.sleep(60)  # Check every minute in continuous mode
    except KeyboardInterrupt:
        log_action("Task Planner stopped by user")
        print("\n\n[INFO] Task Planner stopped by user.")


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Task Planner - Analyze inbox files and create execution plans"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Process once and exit (don't run continuously)"
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run in continuous monitoring mode"
    )
    parser.add_argument(
        "--file",
        type=str,
        help="Process a specific file by name"
    )
    parser.add_argument(
        "--move-to-done",
        type=str,
        help="Move a file from Needs_Action to Done"
    )
    
    args = parser.parse_args()
    
    ensure_directories_exist()
    
    if args.move_to_done:
        # Move specific file to Done
        source = NEEDS_ACTION_DIR / args.move_to_done
        if source.exists():
            move_file_to_done(source)
        else:
            log_action(f"File not found in Needs_Action: {args.move_to_done}", "ERROR")
            sys.exit(1)
    
    elif args.file:
        # Process specific file
        result = analyze_and_plan(args.file)
        if result and result['status'] == 'success':
            print(f"\n[SUCCESS] Plan created: {result['plan_path']}")
            sys.exit(0)
        else:
            print(f"\n[FAILED] {result}")
            sys.exit(1)
    
    elif args.once:
        # Single run
        print("=" * 50)
        print("Task Planner - Single Run")
        print("=" * 50)
        results = process_inbox_files(once=True)
        print(f"\n[COMPLETE] Processed: {results['processed']}, Errors: {results['errors']}")
    
    elif args.continuous:
        # Continuous mode
        run_continuous()
    
    else:
        # Default: single run
        results = process_inbox_files(once=True)
        print(f"\n[COMPLETE] Processed: {results['processed']}, Errors: {results['errors']}")


if __name__ == "__main__":
    main()
