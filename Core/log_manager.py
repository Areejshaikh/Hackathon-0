#!/usr/bin/env python3
"""
Bronze Tier AI Employee - Log Manager

This script prevents log files from growing too large.
It checks log files and rotates them when they exceed a size limit.

Behavior:
- Checks System_logs.md and Logs/watcher_errors.log
- If any file is larger than 1 KB, it is renamed with a timestamp
- A fresh empty log file is created with the original name

No external dependencies required - uses only Python standard library.
"""

import os
import shutil
from datetime import datetime
from pathlib import Path


# =============================================================================
# CONFIGURATION
# =============================================================================
# Base directory is the parent of this script's directory (Core)
BASE_DIR = Path(__file__).parent.parent
LOGS_DIR = BASE_DIR / "Logs"

# Maximum file size in bytes (1 KB = 1024 bytes)
MAX_FILE_SIZE = 1024

# List of log files to manage (relative to BASE_DIR)
LOG_FILES = [
    BASE_DIR / "Logs" / "System_logs.md",
    BASE_DIR / "Logs" / "watcher_errors.log",
]


# =============================================================================
# LOG ROTATION
# =============================================================================

def get_file_size(filepath):
    """
    Get the size of a file in bytes.
    
    Args:
        filepath: Path to the file
        
    Returns:
        File size in bytes, or 0 if file doesn't exist
    """
    if not filepath.exists():
        return 0
    return filepath.stat().st_size


def rotate_log_file(filepath):
    """
    Rotate a log file by renaming it with a timestamp and creating a new empty file.
    
    Steps:
    1. Generate a timestamped backup filename
    2. Rename the original file to the backup name
    3. Create a new empty file with the original name
    
    Args:
        filepath: Path to the log file to rotate
    """
    # Get current timestamp for the backup filename
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    
    # Create backup filename by inserting timestamp before the extension
    # Example: System_logs.md -> System_logs_2026-02-17_103000.md
    stem = filepath.stem  # filename without extension
    suffix = filepath.suffix  # extension (e.g., .md)
    parent = filepath.parent  # directory
    
    backup_filename = f"{stem}_{timestamp}{suffix}"
    backup_path = parent / backup_filename
    
    try:
        # Step 1: Rename the original file to the backup name
        shutil.move(str(filepath), str(backup_path))
        print(f"[ROTATED] {filepath.name} -> {backup_filename}")
        
        # Step 2: Create a new empty file with the original name
        # For .md files, add a simple header to indicate it's a fresh log
        if filepath.suffix == ".md":
            timestamp_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(filepath, 'w') as f:
                f.write(f"# System Logs\n\n")
                f.write(f"## Activity Log\n\n")
                f.write(f"| Timestamp | Activity | Status | Notes |\n")
                f.write(f"|-----------|----------|--------|-------|\n")
                f.write(f"\n---\n")
                f.write(f"*Log file rotated at {timestamp_now}*\n")
                f.write(f"*Previous log: {backup_filename}*\n")
        else:
            # For other files (like .log), just create an empty file
            filepath.touch()
        
        print(f"[NEW] Created fresh {filepath.name}")
        
    except Exception as e:
        print(f"[ERROR] Failed to rotate {filepath.name}: {e}")


def check_and_rotate_logs():
    """
    Check all configured log files and rotate any that are too large.
    
    This function:
    1. Iterates through each log file in LOG_FILES
    2. Checks if the file exists and its size
    3. Rotates the file if it exceeds MAX_FILE_SIZE
    """
    print("=" * 50)
    print("Bronze Tier AI Employee - Log Manager")
    print("=" * 50)
    print(f"Checking logs in: {LOGS_DIR}")
    print(f"Max file size: {MAX_FILE_SIZE} bytes (1 KB)\n")
    
    # Ensure the Logs directory exists
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    rotated_count = 0
    checked_count = 0
    
    for log_file in LOG_FILES:
        checked_count += 1
        file_size = get_file_size(log_file)
        
        # Check if file exists and is larger than the limit
        if log_file.exists() and file_size > MAX_FILE_SIZE:
            print(f"[LARGE] {log_file.name}: {file_size} bytes (exceeds {MAX_FILE_SIZE})")
            rotate_log_file(log_file)
            rotated_count += 1
        else:
            status = "skipped (not found)" if not log_file.exists() else f"OK ({file_size} bytes)"
            print(f"[OK] {log_file.name}: {status}")
    
    print()
    print("=" * 50)
    print(f"Summary: Checked {checked_count} file(s), rotated {rotated_count} file(s)")
    print("=" * 50)


# =============================================================================
# MAIN
# =============================================================================

def main():
    """
    Main function - runs the log rotation check.
    """
    check_and_rotate_logs()


if __name__ == "__main__":
    main()
