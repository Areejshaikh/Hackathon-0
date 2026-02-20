#!/usr/bin/env python3
"""
Bronze Tier AI Employee - File Watcher

This script monitors the Inbox folder for new files.
When a new file is detected, it creates a task in Needs_Action folder.

Features:
- Checks every 5 seconds
- Prevents duplicate task creation
- Automatic directory creation
- Comprehensive error handling with logging
- Beginner-friendly with clear comments
"""

import os
import time
import traceback
from datetime import datetime
from pathlib import Path


# =============================================================================
# CONFIGURATION
# =============================================================================
# Base directory is the parent of this script's directory (Core)
BASE_DIR = Path(__file__).parent.parent
INBOX_DIR = BASE_DIR / "Inbox"
NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
LOGS_DIR = BASE_DIR / "Logs"

# How often to check for new files (in seconds)
CHECK_INTERVAL = 5

# File to track which files have already been processed
PROCESSED_TRACKER = BASE_DIR / "Core" / ".processed_files.txt"

# Error log file for the watcher
ERROR_LOG_FILE = LOGS_DIR / "watcher_errors.log"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """
    Make sure all required directories exist.
    Creates them automatically if they don't.
    
    This prevents errors when the script runs on a fresh system.
    """
    try:
        # Create Inbox directory if it doesn't exist
        if not INBOX_DIR.exists():
            INBOX_DIR.mkdir(parents=True, exist_ok=True)
            print(f"[INFO] Created directory: {INBOX_DIR}")
        
        # Create Needs_Action directory if it doesn't exist
        if not NEEDS_ACTION_DIR.exists():
            NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
            print(f"[INFO] Created directory: {NEEDS_ACTION_DIR}")
        
        # Create Logs directory if it doesn't exist
        if not LOGS_DIR.exists():
            LOGS_DIR.mkdir(parents=True, exist_ok=True)
            print(f"[INFO] Created directory: {LOGS_DIR}")
            
    except OSError as e:
        # Handle directory creation errors
        log_error(f"Failed to create directories: {e}")
        raise


# =============================================================================
# ERROR HANDLING
# =============================================================================

def log_error(error_message):
    """
    Write an error message to the error log file.
    
    This ensures errors are recorded even if the script continues running.
    Each entry includes:
    - Timestamp of when the error occurred
    - The error message
    - Full stack trace for debugging
    
    Args:
        error_message: A string describing what went wrong
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Ensure the Logs directory exists before writing
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Format the log entry with timestamp and error details
    log_entry = f"""
{'=' * 60}
Timestamp: {timestamp}
Error: {error_message}
{'=' * 60}
"""
    
    try:
        # Append to error log file (use 'a' mode to not overwrite previous errors)
        with open(ERROR_LOG_FILE, 'a') as f:
            f.write(log_entry)
            f.write(f"\n{error_message}\n\n")
        
        print(f"[ERROR LOGGED] See {ERROR_LOG_FILE} for details")
        
    except Exception as write_error:
        # If we can't even write to the log, print to console
        print(f"[CRITICAL] Failed to write error log: {write_error}")


def handle_task_creation_error(filename, error):
    """
    Handle errors that occur when creating a task file.
    
    This function:
    1. Logs the error to the error log file
    2. Prints a user-friendly message
    3. Allows the script to continue running (doesn't crash)
    
    Args:
        filename: The name of the file that caused the error
        error: The exception that was raised
    """
    error_msg = f"Failed to create task for file '{filename}': {error}"
    log_error(error_msg)
    print(f"[ERROR] Could not process '{filename}': {error}")
    print("[INFO] Continuing to monitor other files...")


# =============================================================================
# FILE TRACKING
# =============================================================================

def load_processed_files():
    """
    Load the set of already processed filenames from the tracker file.
    Returns an empty set if the tracker file doesn't exist yet.
    
    This prevents creating duplicate tasks for files we've already seen.
    """
    try:
        if not PROCESSED_TRACKER.exists():
            return set()

        with open(PROCESSED_TRACKER, 'r') as f:
            # Read each line and strip whitespace to get filenames
            return {line.strip() for line in f if line.strip()}
            
    except Exception as e:
        # If we can't read the tracker, start fresh (safer than crashing)
        log_error(f"Failed to load processed files tracker: {e}")
        print("[WARN] Could not load processed files tracker. Starting fresh.")
        return set()


def save_processed_file(filename):
    """
    Add a filename to the tracker file to mark it as processed.
    This prevents creating duplicate tasks for the same file.
    
    Args:
        filename: The name of the file to mark as processed
    """
    try:
        with open(PROCESSED_TRACKER, 'a') as f:
            f.write(filename + '\n')
    except Exception as e:
        log_error(f"Failed to save processed file '{filename}': {e}")
        print(f"[WARN] Could not update processed files tracker: {e}")


# =============================================================================
# TASK CREATION
# =============================================================================

def create_task_file(original_filename):
    """
    Create a new task file in Needs_Action folder.

    Uses the improved structured task template with:
    - YAML frontmatter (type, status, priority, created_at, related_files)
    - Task title and description
    - Checklist section
    - Notes section for context
    
    Args:
        original_filename: The name of the file that triggered this task
    """
    try:
        # Generate a unique task filename based on timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        # Clean the original filename for use in task filename
        safe_name = original_filename.replace(" ", "_").replace(".", "_")
        task_filename = f"task_{timestamp}_{safe_name}.md"
        task_filepath = NEEDS_ACTION_DIR / task_filename

        # Get current timestamp for the metadata
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Create the task file content using the new structured template
        content = f"""---
type: file_review
status: pending
priority: medium
created_at: {created_at}
related_files:
  - {original_filename}
---

# Task: Review File

A new file was added to the Inbox folder.

**File:** `{original_filename}`

## Checklist

- [ ] Review the file content
- [ ] Decide what action is needed
- [ ] Move file to appropriate folder or archive

## Notes

File detected automatically by the File Watcher.
Original location: `Inbox/{original_filename}`
"""

        # Write the task file
        with open(task_filepath, 'w') as f:
            f.write(content)

        print(f"[{created_at}] Created task: {task_filename}")
        
    except Exception as e:
        # Handle any errors during task creation
        handle_task_creation_error(original_filename, e)
        raise  # Re-raise so the main loop knows something went wrong


# =============================================================================
# INBOX MONITORING
# =============================================================================

def get_inbox_files():
    """
    Get all filenames currently in the Inbox folder.
    Only returns actual files, not directories.
    
    Returns:
        A set of filenames (strings), or empty set if folder doesn't exist
    """
    try:
        if not INBOX_DIR.exists():
            return set()

        return {
            f.name for f in INBOX_DIR.iterdir()
            if f.is_file() and not f.name.startswith('.')
        }
    except Exception as e:
        log_error(f"Failed to read Inbox directory: {e}")
        return set()


# =============================================================================
# MAIN LOOP
# =============================================================================

def main():
    """
    Main function that runs the file watcher loop.
    
    This function:
    1. Sets up the required directories
    2. Loads the list of previously processed files
    3. Runs an infinite loop that checks for new files every 5 seconds
    4. Handles errors gracefully without crashing
    
    The entire loop is wrapped in try/except to catch any unexpected errors.
    Press Ctrl+C to stop the watcher.
    """
    print("=" * 50)
    print("Bronze Tier AI Employee - File Watcher")
    print("=" * 50)
    print(f"Monitoring: {INBOX_DIR}")
    print(f"Tasks created in: {NEEDS_ACTION_DIR}")
    print(f"Check interval: {CHECK_INTERVAL} seconds")
    print(f"Error log: {ERROR_LOG_FILE}")
    print("Press Ctrl+C to stop\n")

    # Ensure all required directories exist (creates them if needed)
    ensure_directories_exist()

    # Load previously processed files to avoid duplicates
    processed_files = load_processed_files()
    print(f"Previously processed files: {len(processed_files)}")
    print("[READY] Watching for new files...\n")

    # Main monitoring loop - wrapped in try/except for safety
    try:
        while True:
            try:
                # Get current files in Inbox
                current_files = get_inbox_files()

                # Find new files (files that haven't been processed yet)
                new_files = current_files - processed_files

                # Process each new file
                for filename in new_files:
                    print(f"\n[INFO] New file detected: {filename}")
                    try:
                        create_task_file(filename)
                        save_processed_file(filename)
                        processed_files.add(filename)
                    except Exception as e:
                        # Handle individual file processing errors
                        # This ensures one bad file doesn't crash the whole script
                        handle_task_creation_error(filename, e)
                        # Don't add to processed_files so we can retry later

                # Wait before next check
                time.sleep(CHECK_INTERVAL)
                
            except Exception as inner_error:
                # Handle errors within the loop without stopping the watcher
                log_error(f"Error in monitoring loop: {inner_error}")
                print(f"[ERROR] An error occurred: {inner_error}")
                print("[INFO] Continuing to monitor...")
                time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        # User pressed Ctrl+C - exit gracefully
        print("\n\n[INFO] File watcher stopped by user.")
    except Exception as e:
        # Catch any other unexpected to prevent script crash
        log_error(f"Critical error in main loop: {e}\n{traceback.format_exc()}")
        print(f"\n[CRITICAL ERROR] {e}")
        print("[INFO] See error log for details. Script will now exit.")
        raise


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    main()
