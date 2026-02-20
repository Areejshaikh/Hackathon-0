#!/usr/bin/env python3
"""
Error Recovery System - AI Employee Error Handling and Recovery

This script handles task failures by:
- Logging errors to Logs/errors.log
- Moving failed files to AI_Employee_vault/Errors/
- Retrying failed tasks once after 5 minutes

Features:
- Centralized error logging
- Automatic error file management
- Retry mechanism with delay
- Error tracking and deduplication
- Integration with scheduler

Usage:
    python Core/error_recovery.py              # Run continuous monitoring
    python Core/error_recovery.py --once       # Process pending errors once
    python Core/error_recovery.py --retry FILE # Retry specific file
    python Core/error_recovery.py --log MSG    # Log an error message
    python Core/error_recovery.py --status     # Show error status
"""

import os
import sys
import re
import time
import argparse
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import json
import fcntl


# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent.parent
VAULT_DIR = BASE_DIR / "AI_Employee_vault"
ERRORS_DIR = VAULT_DIR / "Errors"
LOGS_DIR = BASE_DIR / "Logs"
NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
DONE_DIR = BASE_DIR / "Done"
INBOX_DIR = BASE_DIR / "Inbox"

# Log files
ERROR_LOG = LOGS_DIR / "errors.log"
SCHEDULER_LOG = LOGS_DIR / "ai_employee.log"
ACTION_LOG = LOGS_DIR / "action.log"

# Retry configuration
RETRY_DELAY = 5 * 60  # 5 minutes in seconds
MAX_RETRIES = 1

# Tracker for retry attempts
RETRY_TRACKER = Path(__file__).parent / ".error_retry_tracker.json"

# Lock file for preventing duplicate instances
LOCK_FILE = LOGS_DIR / ".error_recovery.lock"


# =============================================================================
# ENUMS
# =============================================================================

class ErrorSeverity(Enum):
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class RecoveryStatus(Enum):
    PENDING = "pending"
    RETRYING = "retrying"
    RECOVERED = "recovered"
    FAILED = "failed"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """Create required directories if they don't exist."""
    ERRORS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOCK FILE MANAGEMENT
# =============================================================================

def acquire_lock() -> Optional[int]:
    """
    Acquire a lock file to prevent duplicate instances.

    Returns:
        File descriptor if lock acquired, None if failed
    """
    try:
        ensure_directories_exist()
        lock_fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_RDWR)
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.write(lock_fd, f"{os.getpid()}\n{datetime.now().isoformat()}".encode())
        return lock_fd
    except (OSError, BlockingIOError):
        return None


def release_lock(lock_fd: int):
    """
    Release the lock file.

    Args:
        lock_fd: File descriptor from acquire_lock
    """
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()
    except Exception:
        pass


# =============================================================================
# ERROR LOGGING
# =============================================================================

def log_error(message: str, severity: ErrorSeverity = ErrorSeverity.ERROR,
              source: Optional[str] = None, exception: Optional[Exception] = None):
    """
    Log an error to the errors.log file.

    Args:
        message: The error message
        severity: Error severity level
        source: Optional source of the error (file, function, etc.)
        exception: Optional exception object for stack trace
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Build log entry
    log_entry = f"[{timestamp}] [{severity.value}]"
    
    if source:
        log_entry += f" [{source}]"
    
    log_entry += f" {message}"
    
    # Add exception details if provided
    if exception:
        log_entry += f"\n  Exception: {type(exception).__name__}: {exception}"
        import traceback
        log_entry += f"\n  Traceback:\n{traceback.format_exc()}"
    
    log_entry += "\n"
    
    try:
        ensure_directories_exist()
        with open(ERROR_LOG, 'a') as f:
            f.write(log_entry)
        print(f"[{severity.value}] {message}")
    except Exception as e:
        print(f"[CRITICAL] Failed to write to error log: {e}")


def log_recovery(message: str, source: Optional[str] = None):
    """
    Log a recovery action.

    Args:
        message: Recovery message
        source: Optional source identifier
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [RECOVERY]"
    
    if source:
        log_entry += f" [{source}]"
    
    log_entry += f" {message}\n"
    
    try:
        with open(ERROR_LOG, 'a') as f:
            f.write(log_entry)
        print(f"[RECOVERY] {message}")
    except Exception as e:
        print(f"[ERROR] Failed to write recovery log: {e}")


# =============================================================================
# ERROR TRACKING
# =============================================================================

def load_retry_tracker() -> Dict:
    """
    Load the retry tracker JSON file.

    Returns:
        Dictionary with retry information
    """
    try:
        if not RETRY_TRACKER.exists():
            return {}
        
        with open(RETRY_TRACKER, 'r') as f:
            return json.load(f)
    except Exception as e:
        log_error(f"Failed to load retry tracker: {e}", ErrorSeverity.WARN)
        return {}


def save_retry_tracker(tracker: Dict):
    """
    Save the retry tracker JSON file.

    Args:
        tracker: Tracker dictionary to save
    """
    try:
        ensure_directories_exist()
        with open(RETRY_TRACKER, 'w') as f:
            json.dump(tracker, f, indent=2, default=str)
    except Exception as e:
        log_error(f"Failed to save retry tracker: {e}", ErrorSeverity.WARN)


def mark_for_retry(filepath: str, original_location: str, error_message: str):
    """
    Mark a file for retry.

    Args:
        filepath: Current path of the error file
        original_location: Original location before error
        error_message: Error that caused the failure
    """
    tracker = load_retry_tracker()
    
    tracker[filepath] = {
        'original_location': original_location,
        'error_message': error_message,
        'retry_count': 0,
        'max_retries': MAX_RETRIES,
        'marked_at': datetime.now().isoformat(),
        'next_retry_at': (datetime.now() + timedelta(seconds=RETRY_DELAY)).isoformat(),
        'status': RecoveryStatus.PENDING.value
    }
    
    save_retry_tracker(tracker)
    log_error(f"File marked for retry: {filepath}", ErrorSeverity.WARN, "error_recovery")


def can_retry(filepath: str) -> Tuple[bool, str]:
    """
    Check if a file can be retried.

    Args:
        filepath: Path to check

    Returns:
        Tuple of (can_retry, reason)
    """
    tracker = load_retry_tracker()
    
    if filepath not in tracker:
        return False, "Not in retry tracker"
    
    entry = tracker[filepath]
    
    if entry['retry_count'] >= entry['max_retries']:
        return False, "Max retries exceeded"
    
    next_retry = datetime.fromisoformat(entry['next_retry_at'])
    if datetime.now() < next_retry:
        remaining = (next_retry - datetime.now()).seconds
        return False, f"Retry delay not elapsed ({remaining}s remaining)"
    
    return True, "Ready for retry"


def update_retry_status(filepath: str, status: RecoveryStatus, increment_retry: bool = False):
    """
    Update retry status for a file.

    Args:
        filepath: Path to update
        status: New status
        increment_retry: Whether to increment retry count
    """
    tracker = load_retry_tracker()
    
    if filepath in tracker:
        tracker[filepath]['status'] = status.value
        tracker[filepath]['updated_at'] = datetime.now().isoformat()
        
        if increment_retry:
            tracker[filepath]['retry_count'] += 1
            tracker[filepath]['next_retry_at'] = (
                datetime.now() + timedelta(seconds=RETRY_DELAY)
            ).isoformat()
        
        save_retry_tracker(tracker)


def clear_retry_entry(filepath: str):
    """
    Remove a file from the retry tracker.

    Args:
        filepath: Path to remove
    """
    tracker = load_retry_tracker()
    
    if filepath in tracker:
        del tracker[filepath]
        save_retry_tracker(tracker)


# =============================================================================
# FILE OPERATIONS
# =============================================================================

def move_to_errors(filepath: Path, error_message: str, 
                   original_location: Optional[str] = None) -> Optional[Path]:
    """
    Move a failed file to the Errors directory.

    Args:
        filepath: Path to the failed file
        error_message: Error message to include
        original_location: Original location before error

    Returns:
        New path if successful, None otherwise
    """
    try:
        ensure_directories_exist()
        
        if not filepath.exists():
            log_error(f"File not found: {filepath}", ErrorSeverity.WARN)
            return None
        
        # Generate error file name with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        error_filename = f"error_{timestamp}_{filepath.name}"
        error_path = ERRORS_DIR / error_filename
        
        # Read original content
        content = filepath.read_text(encoding='utf-8')
        
        # Add error header to content
        error_header = f"""---
error_type: task_failure
original_file: {filepath.name}
original_location: {original_location or str(filepath.parent)}
error_message: {error_message}
moved_at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
status: failed
---

# ERROR: Task Failed

**Original File:** {filepath.name}
**Error:** {error_message}
**Moved to Errors:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

---

"""
        
        # Write error file
        error_path.write_text(error_header + content, encoding='utf-8')
        
        # Remove original file
        filepath.unlink()
        
        log_recovery(f"Moved failed file to Errors: {error_filename}")
        
        return error_path
        
    except Exception as e:
        log_error(f"Failed to move file to errors: {e}", ErrorSeverity.CRITICAL)
        return None


def restore_from_errors(error_filepath: Path, target_dir: Path) -> Optional[Path]:
    """
    Restore a file from the Errors directory.

    Args:
        error_filepath: Path to error file
        target_dir: Directory to restore to

    Returns:
        Restored path if successful, None otherwise
    """
    try:
        if not error_filepath.exists():
            log_error(f"Error file not found: {error_filepath}", ErrorSeverity.WARN)
            return None
        
        target_dir.mkdir(parents=True, exist_ok=True)
        
        # Extract original filename from error file frontmatter
        content = error_filepath.read_text(encoding='utf-8')
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        
        original_name = None
        if frontmatter_match:
            frontmatter = frontmatter_match.group(1)
            name_match = re.search(r'original_file:\s*(\S+)', frontmatter)
            if name_match:
                original_name = name_match.group(1)
        
        # Use original name or strip error_ prefix
        if original_name:
            restored_name = original_name
        else:
            restored_name = error_filepath.name.replace('error_', '').replace(
                re.search(r'^\d{8}_\d{6}_', error_filepath.name).group(0) if re.search(r'^\d{8}_\d{6}_', error_filepath.name) else '',
                ''
            )
        
        restored_path = target_dir / restored_name
        
        # Extract content without error header
        content_match = re.search(r'---\n.*?\n---\n.*?---\n', content, re.DOTALL)
        if content_match:
            # Find the actual content after error headers
            parts = content.split('---\n')
            if len(parts) >= 4:
                actual_content = '---\n'.join(parts[3:])
                restored_path.write_text(actual_content.strip() + '\n', encoding='utf-8')
            else:
                restored_path.write_text(content, encoding='utf-8')
        else:
            restored_path.write_text(content, encoding='utf-8')
        
        log_recovery(f"Restored file from Errors: {restored_name}")
        
        # Remove error file after successful restore
        try:
            error_filepath.unlink()
            log_recovery(f"Removed error file: {error_filepath.name}")
        except Exception as e:
            log_error(f"Failed to remove error file: {e}", ErrorSeverity.WARN)
        
        return restored_path
        
    except Exception as e:
        log_error(f"Failed to restore file from errors: {e}", ErrorSeverity.CRITICAL)
        return None


# =============================================================================
# ERROR RECOVERY
# =============================================================================

def handle_task_error(filepath: Path, error_message: str, 
                      original_location: Optional[str] = None,
                      auto_retry: bool = True) -> Dict:
    """
    Handle a task error with full recovery workflow.

    Args:
        filepath: Path to the failed file
        error_message: Error message
        original_location: Original location before error
        auto_retry: Whether to schedule automatic retry

    Returns:
        Result dictionary
    """
    result = {
        'filepath': str(filepath),
        'error': error_message,
        'moved_to_errors': False,
        'retry_scheduled': False,
        'status': 'failed'
    }
    
    # Log the error
    log_error(error_message, ErrorSeverity.ERROR, str(filepath))
    
    # Move to errors directory
    error_path = move_to_errors(filepath, error_message, original_location)
    if error_path:
        result['moved_to_errors'] = True
        result['error_path'] = str(error_path)
    
    # Schedule retry if enabled
    if auto_retry and error_path:
        mark_for_retry(
            str(error_path),
            original_location or str(filepath.parent),
            error_message
        )
        result['retry_scheduled'] = True
        result['retry_after'] = RETRY_DELAY
    
    result['status'] = 'error_handled'
    return result


def process_retries() -> Dict:
    """
    Process all pending retries.

    Returns:
        Dictionary with retry results
    """
    tracker = load_retry_tracker()
    results = {
        'processed': 0,
        'success': 0,
        'failed': 0,
        'skipped': 0,
        'details': []
    }
    
    for filepath_str, entry in list(tracker.items()):
        filepath = Path(filepath_str)
        
        # Check if can retry
        can_retry_flag, reason = can_retry(filepath_str)
        
        if not can_retry_flag:
            results['skipped'] += 1
            results['details'].append({
                'file': filepath_str,
                'reason': reason
            })
            continue
        
        # Check if error file still exists
        if not filepath.exists():
            log_error(f"Retry file not found: {filepath}", ErrorSeverity.WARN)
            clear_retry_entry(filepath_str)
            results['skipped'] += 1
            continue
        
        # Update status to retrying
        update_retry_status(filepath_str, RecoveryStatus.RETRYING, increment_retry=True)
        
        # Restore file to original location
        original_location = Path(entry['original_location'])
        restored_path = restore_from_errors(filepath, original_location)
        
        if restored_path:
            log_recovery(f"Retry successful: {restored_path.name}")
            clear_retry_entry(filepath_str)
            results['success'] += 1
            results['details'].append({
                'file': filepath_str,
                'status': 'restored',
                'restored_to': str(restored_path)
            })
        else:
            log_error(f"Retry failed: Could not restore {filepath}", ErrorSeverity.ERROR)
            update_retry_status(filepath_str, RecoveryStatus.FAILED)
            results['failed'] += 1
            results['details'].append({
                'file': filepath_str,
                'status': 'failed',
                'reason': 'Restore failed'
            })
        
        results['processed'] += 1
    
    return results


def retry_file(filepath: str) -> Dict:
    """
    Retry a specific file.

    Args:
        filepath: Path to error file

    Returns:
        Result dictionary
    """
    error_path = Path(filepath)
    
    if not error_path.exists():
        return {'success': False, 'error': 'File not found'}
    
    tracker = load_retry_tracker()
    entry = tracker.get(filepath, {})
    original_location = Path(entry.get('original_location', str(NEEDS_ACTION_DIR)))
    
    # Restore file
    restored_path = restore_from_errors(error_path, original_location)
    
    if restored_path:
        clear_retry_entry(filepath)
        log_recovery(f"Manual retry completed: {restored_path.name}")
        return {
            'success': True,
            'restored_to': str(restored_path)
        }
    
    return {'success': False, 'error': 'Restore failed'}


# =============================================================================
# STATUS AND REPORTING
# =============================================================================

def get_error_status() -> Dict:
    """
    Get current error system status.

    Returns:
        Status dictionary
    """
    tracker = load_retry_tracker()
    
    # Count files in errors directory
    error_count = len(list(ERRORS_DIR.glob("*.md"))) if ERRORS_DIR.exists() else 0
    
    # Count pending retries
    pending_retries = sum(
        1 for entry in tracker.values() 
        if entry.get('status') == RecoveryStatus.PENDING.value
    )
    
    # Count failed retries
    failed_retries = sum(
        1 for entry in tracker.values() 
        if entry.get('status') == RecoveryStatus.FAILED.value
    )
    
    # Get recent errors from log
    recent_errors = []
    if ERROR_LOG.exists():
        try:
            with open(ERROR_LOG, 'r') as f:
                lines = f.readlines()[-10:]  # Last 10 entries
                for line in lines:
                    if '[ERROR]' in line or '[CRITICAL]' in line:
                        recent_errors.append(line.strip())
        except Exception:
            pass
    
    return {
        'total_error_files': error_count,
        'pending_retries': pending_retries,
        'failed_retries': failed_retries,
        'recent_errors': recent_errors,
        'tracker_entries': len(tracker)
    }


def print_error_status():
    """Print formatted error status to console."""
    status = get_error_status()
    
    print("\n" + "=" * 50)
    print("Error Recovery System Status")
    print("=" * 50)
    print(f"Error Files:         {status['total_error_files']}")
    print(f"Pending Retries:     {status['pending_retries']}")
    print(f"Failed Retries:      {status['failed_retries']}")
    print(f"Tracker Entries:     {status['tracker_entries']}")
    
    if status['recent_errors']:
        print("\nRecent Errors:")
        for error in status['recent_errors'][-5:]:
            print(f"  {error}")
    
    print("=" * 50 + "\n")


# =============================================================================
# DECORATOR FOR ERROR HANDLING
# =============================================================================

def handle_errors(func):
    """
    Decorator to automatically handle errors in functions.
    
    Usage:
        @handle_errors
        def my_function(filepath, ...):
            # Function logic
            pass
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # Try to extract filepath from args
            filepath = None
            for arg in args:
                if isinstance(arg, Path):
                    filepath = arg
                    break
                elif isinstance(arg, str) and arg.endswith('.md'):
                    filepath = Path(arg)
                    break
            
            error_message = f"Error in {func.__name__}: {e}"
            
            if filepath:
                result = handle_task_error(filepath, error_message)
                return result
            
            log_error(error_message, ErrorSeverity.ERROR, func.__name__, e)
            return {'success': False, 'error': error_message}
    
    wrapper.__name__ = func.__name__
    return wrapper


# =============================================================================
# CLI COMMANDS
# =============================================================================

def cmd_log_error(args):
    """Log an error message."""
    severity = ErrorSeverity(args.severity) if hasattr(args, 'severity') else ErrorSeverity.ERROR
    log_error(args.message, severity, args.source if hasattr(args, 'source') else None)


def cmd_status(args):
    """Show error status."""
    print_error_status()


def cmd_retry(args):
    """Retry a specific file."""
    result = retry_file(args.file)
    print(f"\n{'=' * 50}")
    print("Retry Result")
    print(f"{'=' * 50}")
    print(json.dumps(result, indent=2))
    return 0 if result.get('success') else 1


def cmd_process(args):
    """Process pending retries."""
    results = process_retries()
    print(f"\n{'=' * 50}")
    print("Retry Processing Results")
    print(f"{'=' * 50}")
    print(f"Processed: {results['processed']}")
    print(f"Success:   {results['success']}")
    print(f"Failed:    {results['failed']}")
    print(f"Skipped:   {results['skipped']}")
    print(f"{'=' * 50}\n")
    return 0 if results['failed'] == 0 else 1


def cmd_monitor(args):
    """Run continuous monitoring mode."""
    log_recovery("Error recovery monitor started")
    print("[INFO] Error recovery monitor started")
    print(f"[INFO] Monitoring interval: {args.interval}s")
    print("[INFO] Press Ctrl+C to stop\n")
    
    lock_fd = acquire_lock()
    if lock_fd is None:
        print("[ERROR] Another instance is already running")
        return 1
    
    try:
        while True:
            results = process_retries()
            if results['processed'] > 0:
                log_recovery(f"Processed {results['processed']} retries: "
                           f"{results['success']} success, {results['failed']} failed")
            time.sleep(args.interval * 60)  # Convert to minutes
    except KeyboardInterrupt:
        log_recovery("Error recovery monitor stopped")
        print("\n[INFO] Error recovery monitor stopped")
    finally:
        release_lock(lock_fd)
    
    return 0


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Error Recovery System - Handle task failures and retries"
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Log error command
    log_parser = subparsers.add_parser("log", help="Log an error message")
    log_parser.add_argument("message", type=str, help="Error message to log")
    log_parser.add_argument("--severity", type=str, default="ERROR",
                           choices=["INFO", "WARN", "ERROR", "CRITICAL"],
                           help="Error severity level")
    log_parser.add_argument("--source", type=str, help="Source of the error")

    # Status command
    status_parser = subparsers.add_parser("status", help="Show error status")

    # Retry command
    retry_parser = subparsers.add_parser("retry", help="Retry a specific file")
    retry_parser.add_argument("file", type=str, help="Error file to retry")

    # Process command
    process_parser = subparsers.add_parser("process", help="Process pending retries")

    # Monitor command
    monitor_parser = subparsers.add_parser("monitor", help="Run continuous monitoring")
    monitor_parser.add_argument("--interval", type=int, default=5,
                               help="Check interval in minutes (default: 5)")

    # Once command (process once and exit)
    parser.add_argument("--once", action="store_true",
                       help="Process pending retries once and exit")

    args = parser.parse_args()

    ensure_directories_exist()

    if args.command == "log":
        cmd_log_error(args)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "retry":
        sys.exit(cmd_retry(args))
    elif args.command == "process":
        sys.exit(cmd_process(args))
    elif args.command == "monitor":
        sys.exit(cmd_monitor(args))
    elif args.once:
        results = process_retries()
        print(f"\nProcessed {results['processed']} retries: "
              f"{results['success']} success, {results['failed']} failed")
        sys.exit(0 if results['failed'] == 0 else 1)
    else:
        # Default: show status
        print_error_status()
        parser.print_help()


if __name__ == "__main__":
    main()
