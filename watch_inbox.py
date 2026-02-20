#!/usr/bin/env python3
"""
Vault Watcher - AI Employee Vault Inbox Monitor

This script continuously monitors the AI Employee vault's Inbox folder
for new .md files and triggers the AI processing workflow.

Features:
- Checks every 10-30 minutes (randomized interval)
- Prevents duplicate processing
- Logs all detections to Logs/action.log
- Triggers AI processing workflow automatically

Usage:
    python watch_inbox.py           # Run continuously
    python watch_inbox.py --once    # Process once and exit
"""

import os
import sys
import time
import random
import argparse
from datetime import datetime
from pathlib import Path
import subprocess

# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent
VAULT_DIR = BASE_DIR / "AI Employee vault"
INBOX_DIR = VAULT_DIR / "Inbox"
NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
LOGS_DIR = BASE_DIR / "Logs"
CORE_DIR = BASE_DIR / "Core"

# Check interval: 10-30 minutes (in seconds)
MIN_CHECK_INTERVAL = 10 * 60   # 10 minutes
MAX_CHECK_INTERVAL = 30 * 60   # 30 minutes

# File to track processed files
PROCESSED_TRACKER = CORE_DIR / ".vault_processed_files.txt"

# Action log file
ACTION_LOG = LOGS_DIR / "action.log"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """Create required directories if they don't exist."""
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    CORE_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOGGING
# =============================================================================

def log_action(message, level="INFO"):
    """
    Log an action to the action.log file.
    
    Args:
        message: The message to log
        level: Log level (INFO, ERROR, WARN)
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}\n"
    
    try:
        with open(ACTION_LOG, 'a') as f:
            f.write(log_entry)
        print(f"[{level}] {message}")
    except Exception as e:
        print(f"[ERROR] Failed to write to action log: {e}")


# =============================================================================
# FILE TRACKING
# =============================================================================

def load_processed_files():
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


def save_processed_file(filename):
    """
    Add a filename to the tracker to mark it as processed.
    
    Args:
        filename: The name of the file to mark as processed
    """
    try:
        with open(PROCESSED_TRACKER, 'a') as f:
            f.write(filename + '\n')
    except Exception as e:
        log_action(f"Failed to save processed file '{filename}': {e}", "ERROR")


# =============================================================================
# TASK CREATION
# =============================================================================

def create_task_file(original_filename):
    """
    Create a task file in Needs_Action folder for the detected file.
    
    Args:
        original_filename: The name of the file that triggered this task
    """
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = original_filename.replace(" ", "_").replace(".", "_")
        task_filename = f"vault_task_{timestamp}_{safe_name}.md"
        task_filepath = NEEDS_ACTION_DIR / task_filename
        
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        content = f"""---
type: vault_file_review
status: pending
priority: medium
created_at: {created_at}
source: vault_inbox
related_files:
  - {original_filename}
---

# Task: Review Vault File

A new .md file was added to the AI Employee vault Inbox.

**File:** `{original_filename}`

## Checklist

- [ ] Review the file content
- [ ] Determine required action
- [ ] Process or archive the file
- [ ] Update vault structure if needed

## Notes

File detected automatically by Vault Watcher.
Original location: `AI Employee vault/Inbox/{original_filename}`
"""
        
        with open(task_filepath, 'w') as f:
            f.write(content)
        
        log_action(f"Created task: {task_filename}")
        return True
        
    except Exception as e:
        log_action(f"Failed to create task for '{original_filename}': {e}", "ERROR")
        return False


# =============================================================================
# AI PROCESSING WORKFLOW
# =============================================================================

def trigger_ai_processing():
    """
    Trigger the AI processing workflow (same as task_processor.py).
    Processes all tasks in Needs_Action folder.
    """
    try:
        task_processor_path = CORE_DIR / "task_processor.py"
        
        if not task_processor_path.exists():
            log_action("task_processor.py not found, skipping auto-processing", "WARN")
            return False
        
        # Run the task processor
        result = subprocess.run(
            [sys.executable, str(task_processor_path)],
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        if result.returncode == 0:
            log_action("AI processing workflow completed successfully")
            return True
        else:
            log_action(f"AI processing workflow failed: {result.stderr}", "ERROR")
            return False
            
    except subprocess.TimeoutExpired:
        log_action("AI processing workflow timed out", "ERROR")
        return False
    except Exception as e:
        log_action(f"Failed to trigger AI processing: {e}", "ERROR")
        return False


# =============================================================================
# INBOX MONITORING
# =============================================================================

def get_inbox_files():
    """
    Get all .md filenames currently in the vault Inbox.
    
    Returns:
        A set of filenames, or empty set if folder doesn't exist
    """
    try:
        if not INBOX_DIR.exists():
            return set()
        
        return {
            f.name for f in INBOX_DIR.iterdir()
            if f.is_file() and f.suffix.lower() == '.md' and not f.name.startswith('.')
        }
    except Exception as e:
        log_action(f"Failed to read vault Inbox: {e}", "ERROR")
        return set()


def process_new_files(processed_files):
    """
    Find and process new files in the vault Inbox.
    
    Args:
        processed_files: Set of already processed filenames
        
    Returns:
        Number of new files processed
    """
    current_files = get_inbox_files()
    new_files = current_files - processed_files
    
    if not new_files:
        return 0
    
    log_action(f"Detected {len(new_files)} new .md file(s) in vault Inbox")
    
    processed_count = 0
    for filename in new_files:
        log_action(f"New file detected: {filename}")
        
        if create_task_file(filename):
            save_processed_file(filename)
            processed_files.add(filename)
            processed_count += 1
    
    return processed_count


# =============================================================================
# MAIN LOOP
# =============================================================================

def run_once():
    """
    Run a single check and processing cycle, then exit.
    """
    print("=" * 50)
    print("Vault Watcher - Single Run Mode")
    print("=" * 50)
    
    ensure_directories_exist()
    processed_files = load_processed_files()
    
    new_count = process_new_files(processed_files)
    
    if new_count > 0:
        log_action(f"Processed {new_count} new file(s), triggering AI workflow")
        trigger_ai_processing()
    else:
        log_action("No new files detected")
    
    print(f"\n[COMPLETE] Processed {new_count} file(s)")


def run_continuous():
    """
    Run the continuous monitoring loop.
    """
    print("=" * 50)
    print("Vault Watcher - Continuous Monitoring")
    print("=" * 50)
    print(f"Monitoring: {INBOX_DIR}")
    print(f"Tasks created in: {NEEDS_ACTION_DIR}")
    print(f"Check interval: {MIN_CHECK_INTERVAL//60}-{MAX_CHECK_INTERVAL//60} minutes (randomized)")
    print(f"Action log: {ACTION_LOG}")
    print("Press Ctrl+C to stop\n")
    
    ensure_directories_exist()
    processed_files = load_processed_files()
    
    log_action("Vault Watcher started")
    print(f"[READY] Watching for new .md files...\n")
    
    try:
        while True:
            try:
                # Process any new files
                new_count = process_new_files(processed_files)
                
                if new_count > 0:
                    log_action(f"Triggering AI processing workflow for {new_count} file(s)")
                    trigger_ai_processing()
                
                # Calculate randomized sleep interval
                sleep_interval = random.randint(MIN_CHECK_INTERVAL, MAX_CHECK_INTERVAL)
                next_check = datetime.now().strftime("%H:%M:%S")
                
                print(f"[WAIT] Next check in {sleep_interval//60} minutes...")
                time.sleep(sleep_interval)
                
            except Exception as inner_error:
                log_action(f"Error in monitoring loop: {inner_error}", "ERROR")
                print(f"[ERROR] {inner_error}")
                print("[INFO] Continuing to monitor...")
                time.sleep(60)  # Wait 1 minute before retrying
                
    except KeyboardInterrupt:
        log_action("Vault Watcher stopped by user")
        print("\n\n[INFO] Vault Watcher stopped by user.")
    except Exception as e:
        log_action(f"Critical error: {e}", "ERROR")
        print(f"\n[CRITICAL ERROR] {e}")
        raise


# =============================================================================
# ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Vault Watcher - Monitor AI Employee vault Inbox for new .md files"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run once and exit (don't start continuous monitoring)"
    )
    
    args = parser.parse_args()
    
    if args.once:
        run_once()
    else:
        run_continuous()


if __name__ == "__main__":
    main()
