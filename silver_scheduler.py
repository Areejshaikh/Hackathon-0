#!/usr/bin/env python3
"""
Silver Scheduler - AI Employee Workflow Orchestrator

This script orchestrates the AI Employee workflow by running the vault watcher
and task planner on a scheduled interval.

Features:
- Scheduled execution of workflow components
- Duplicate instance prevention via lock file
- Automatic log rotation
- Status reporting
- Multiple run modes (continuous, once, status)

Usage:
    python silver_scheduler.py              # Run continuously (5 min interval)
    python silver_scheduler.py --interval 10  # Run every 10 minutes
    python silver_scheduler.py --once       # Single execution
    python silver_scheduler.py --status     # Show status
"""

import os
import sys
import time
import argparse
import fcntl
import signal
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Any
import json


# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent
CORE_DIR = BASE_DIR / "Core"
VAULT_DIR = BASE_DIR / "AI Employee vault"
INBOX_DIR = VAULT_DIR / "Inbox"
NEEDS_ACTION_DIR = VAULT_DIR / "Needs_Action"
DONE_DIR = VAULT_DIR / "Done"
LOGS_DIR = BASE_DIR / "Logs"

# Log files
SCHEDULER_LOG = LOGS_DIR / "ai_employee.log"
ACTION_LOG = LOGS_DIR / "action.log"

# Lock file for preventing duplicate instances
LOCK_FILE = LOGS_DIR / ".scheduler.lock"
PID_FILE = LOGS_DIR / ".scheduler.pid"

# Default interval: 5 minutes
DEFAULT_INTERVAL = 5 * 60  # seconds

# Log rotation size: 1 MB
MAX_LOG_SIZE = 1024 * 1024

# Component scripts
WATCH_INBOX_SCRIPT = BASE_DIR / "watch_inbox.py"
TASK_PLANNER_SCRIPT = BASE_DIR / "task_planner.py"
TASK_PROCESSOR_SCRIPT = CORE_DIR / "task_processor.py"
LOG_MANAGER_SCRIPT = CORE_DIR / "log_manager.py"
HUMAN_APPROVAL_SCRIPT = BASE_DIR / "human_approval.py"
CEO_BRIEFING_SCRIPT = CORE_DIR / "ceo_briefing.py"
ERROR_RECOVERY_SCRIPT = CORE_DIR / "error_recovery.py"
RALPH_WIGGUM_SCRIPT = CORE_DIR / "ralph_wiggum.py"
SOCIAL_SUMMARY_SCRIPT = CORE_DIR / "social_summary.py"

# Gold Tier Components
PERSONAL_TASK_SCRIPT = CORE_DIR / "personal_task_handler.py"
TWITTER_AGENT_SCRIPT = CORE_DIR / "twitter_agent.py"
META_SOCIAL_AGENT_SCRIPT = CORE_DIR / "meta_social_agent.py"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """Create required directories if they don't exist."""
    for directory in [LOGS_DIR, CORE_DIR, INBOX_DIR, NEEDS_ACTION_DIR, DONE_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOGGING
# =============================================================================

def log_message(message: str, level: str = "INFO", log_file: Path = SCHEDULER_LOG):
    """
    Log a message to the log file.
    
    Args:
        message: The message to log
        level: Log level (INFO, ERROR, WARN, SUCCESS)
        log_file: Path to log file
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}\n"
    
    try:
        ensure_directories_exist()
        with open(log_file, 'a') as f:
            f.write(log_entry)
        print(f"[{level}] {message}")
    except Exception as e:
        print(f"[ERROR] Failed to write to log: {e}")


def rotate_log_if_needed(log_file: Path, max_size: int = MAX_LOG_SIZE):
    """
    Rotate log file if it exceeds maximum size.
    
    Args:
        log_file: Path to log file
        max_size: Maximum file size in bytes
    """
    try:
        if not log_file.exists():
            return
        
        file_size = log_file.stat().st_size
        if file_size > max_size:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            rotated_name = f"{log_file.name}.{timestamp}"
            rotated_path = log_file.parent / rotated_name
            
            # Rename current log
            log_file.rename(rotated_path)
            
            # Create new empty log
            log_file.touch()
            
            log_message(f"Log rotated: {log_file.name} -> {rotated_name}", "INFO")
            
    except Exception as e:
        log_message(f"Failed to rotate log: {e}", "ERROR")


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
        
        # Write PID and start time
        pid_info = f"{os.getpid()}\n{datetime.now().isoformat()}\n"
        os.write(lock_fd, pid_info.encode())
        
        # Also write to PID file for easier checking
        with open(PID_FILE, 'w') as f:
            f.write(pid_info)
        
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
        
        # Remove lock files
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()
        if PID_FILE.exists():
            PID_FILE.unlink()
            
    except Exception:
        pass


def is_scheduler_running() -> bool:
    """
    Check if another scheduler instance is running.
    
    Returns:
        True if running, False otherwise
    """
    if not PID_FILE.exists():
        return False
    
    try:
        with open(PID_FILE, 'r') as f:
            pid = int(f.readline().strip())
        
        # Check if process exists
        os.kill(pid, 0)
        return True
        
    except (ProcessLookupError, ValueError, FileNotFoundError):
        # Process not running, clean up stale files
        if PID_FILE.exists():
            PID_FILE.unlink()
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()
        return False


def get_running_pid() -> Optional[int]:
    """
    Get the PID of the running scheduler.
    
    Returns:
        PID if running, None otherwise
    """
    if not PID_FILE.exists():
        return None
    
    try:
        with open(PID_FILE, 'r') as f:
            return int(f.readline().strip())
    except (ValueError, FileNotFoundError):
        return None


# =============================================================================
# COMPONENT EXECUTION
# =============================================================================

def run_component(name: str, script_path: Path, args: list = None, 
                  timeout: int = 300) -> Dict:
    """
    Run a component script.
    
    Args:
        name: Component name for logging
        script_path: Path to script
        args: Additional command line arguments
        timeout: Timeout in seconds
        
    Returns:
        Result dictionary with status and output
    """
    if not script_path.exists():
        log_message(f"Component script not found: {script_path}", "WARN")
        return {
            'name': name,
            'status': 'not_found',
            'error': f'Script not found: {script_path}'
        }
    
    try:
        cmd = [sys.executable, str(script_path)]
        if args:
            cmd.extend(args)
        
        log_message(f"Running {name}...")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        success = result.returncode == 0
        
        log_message(
            f"{name} completed: {'success' if success else 'failed'}",
            "SUCCESS" if success else "ERROR"
        )
        
        return {
            'name': name,
            'status': 'success' if success else 'error',
            'returncode': result.returncode,
            'stdout': result.stdout[:500] if result.stdout else '',
            'stderr': result.stderr[:500] if result.stderr else ''
        }
        
    except subprocess.TimeoutExpired:
        log_message(f"{name} timed out after {timeout}s", "ERROR")
        return {
            'name': name,
            'status': 'timeout',
            'error': f'Timeout after {timeout}s'
        }
        
    except Exception as e:
        log_message(f"{name} failed: {e}", "ERROR")
        return {
            'name': name,
            'status': 'error',
            'error': str(e)
        }


def run_vault_watcher() -> Dict:
    """Run the vault watcher component."""
    return run_component("Vault Watcher", WATCH_INBOX_SCRIPT, ["--once"])


def run_task_planner() -> Dict:
    """Run the task planner component."""
    return run_component("Task Planner", TASK_PLANNER_SCRIPT, ["--once"])


def run_task_processor() -> Dict:
    """Run the task processor component."""
    if not TASK_PROCESSOR_SCRIPT.exists():
        return {
            'name': 'Task Processor',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("Task Processor", TASK_PROCESSOR_SCRIPT)


def run_log_manager() -> Dict:
    """Run the log manager component."""
    if not LOG_MANAGER_SCRIPT.exists():
        return {
            'name': 'Log Manager',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("Log Manager", LOG_MANAGER_SCRIPT)


def run_ceo_briefing() -> Dict:
    """Run the CEO briefing generator (weekly)."""
    if not CEO_BRIEFING_SCRIPT.exists():
        return {
            'name': 'CEO Briefing',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("CEO Briefing", CEO_BRIEFING_SCRIPT, ["--once"])


def run_error_recovery() -> Dict:
    """Run the error recovery processor."""
    if not ERROR_RECOVERY_SCRIPT.exists():
        return {
            'name': 'Error Recovery',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("Error Recovery", ERROR_RECOVERY_SCRIPT, ["--once"])


def run_ralph_wiggum() -> Dict:
    """Run the Ralph Wiggum Autonomous Loop."""
    if not RALPH_WIGGUM_SCRIPT.exists():
        return {
            'name': 'Ralph Wiggum Loop',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("Ralph Wiggum Loop", RALPH_WIGGUM_SCRIPT, ["--once"])


def run_social_summary() -> Dict:
    """Run the Social Summary processor."""
    if not SOCIAL_SUMMARY_SCRIPT.exists():
        return {
            'name': 'Social Summary',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("Social Summary", SOCIAL_SUMMARY_SCRIPT, ["--process-approvals"])


def run_personal_tasks() -> Dict:
    """Run the Personal Task Handler."""
    if not PERSONAL_TASK_SCRIPT.exists():
        return {
            'name': 'Personal Tasks',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("Personal Tasks", PERSONAL_TASK_SCRIPT, ["--process"])


def run_twitter_agent() -> Dict:
    """Run the Twitter Agent for scheduled tweets."""
    if not TWITTER_AGENT_SCRIPT.exists():
        return {
            'name': 'Twitter Agent',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("Twitter Agent", TWITTER_AGENT_SCRIPT, ["--stats"])


def run_meta_social_agent() -> Dict:
    """Run the Meta (Facebook/Instagram) Social Agent."""
    if not META_SOCIAL_AGENT_SCRIPT.exists():
        return {
            'name': 'Meta Social Agent',
            'status': 'not_found',
            'error': 'Script not found'
        }
    return run_component("Meta Social Agent", META_SOCIAL_AGENT_SCRIPT, ["--stats"])


# =============================================================================
# STATUS REPORTING
# =============================================================================

def count_files_in_directory(directory: Path, pattern: str = "*.md") -> int:
    """
    Count files matching pattern in directory.
    
    Args:
        directory: Directory to search
        pattern: Glob pattern
        
    Returns:
        Number of matching files
    """
    if not directory.exists():
        return 0
    return len(list(directory.glob(pattern)))


def get_status() -> Dict[str, Any]:
    """
    Get current scheduler and workflow status.

    Returns:
        Status dictionary
    """
    # Count files in various directories
    inbox_count = count_files_in_directory(INBOX_DIR, "*.md")
    pending_tasks = count_files_in_directory(NEEDS_ACTION_DIR, "*.md")
    done_count = count_files_in_directory(DONE_DIR, "*.md")

    # Count approval requests
    needs_approval_dir = BASE_DIR / "Needs_Approval"
    pending_approvals = count_files_in_directory(needs_approval_dir, "*.md")

    # Gold Tier: Count personal tasks
    personal_dir = VAULT_DIR / "Personal"
    personal_tasks = count_files_in_directory(personal_dir, "*.md")

    # Gold Tier: Count social media reports
    reports_dir = VAULT_DIR / "Reports"
    twitter_history = 1 if (reports_dir / "twitter_history.md").exists() else 0
    facebook_history = 1 if (reports_dir / "facebook_history.md").exists() else 0
    instagram_history = 1 if (reports_dir / "instagram_history.md").exists() else 0

    # Get last log entry
    last_run = None
    if SCHEDULER_LOG.exists():
        try:
            with open(SCHEDULER_LOG, 'r') as f:
                lines = f.readlines()
                for line in reversed(lines):
                    if 'Scheduler cycle' in line or 'Running' in line:
                        # Extract timestamp
                        match = line.split(']')[0].strip('[') if ']' in line else None
                        if match:
                            last_run = match
                            break
        except Exception:
            pass

    # Check if scheduler is running
    running = is_scheduler_running()
    pid = get_running_pid() if running else None

    return {
        'inbox_count': inbox_count,
        'pending_tasks': pending_tasks,
        'completed_tasks': done_count,
        'pending_approvals': pending_approvals,
        'personal_tasks': personal_tasks,
        'twitter_history': twitter_history,
        'facebook_history': facebook_history,
        'instagram_history': instagram_history,
        'last_run': last_run,
        'scheduler_running': running,
        'scheduler_pid': pid,
        'log_file_size': SCHEDULER_LOG.stat().st_size if SCHEDULER_LOG.exists() else 0,
        'gold_tier_enabled': True
    }


def print_status():
    """Print formatted status to console."""
    status = get_status()

    print("\n" + "=" * 60)
    print("AI Employee Scheduler Status (Gold Tier)")
    print("=" * 60)
    print(f"Inbox Files:        {status['inbox_count']}")
    print(f"Pending Tasks:      {status['pending_tasks']}")
    print(f"Completed Tasks:    {status['completed_tasks']}")
    print(f"Pending Approvals:  {status['pending_approvals']}")
    print(f"Personal Tasks:     {status['personal_tasks']}")
    print("-" * 60)
    print("Social Media Integration:")
    print(f"  Twitter History:  {'✅' if status['twitter_history'] else '❌'}")
    print(f"  Facebook History: {'✅' if status['facebook_history'] else '❌'}")
    print(f"  Instagram History: {'✅' if status['instagram_history'] else '❌'}")
    print("-" * 60)
    print(f"Last Run:           {status['last_run'] or 'Never'}")
    print(f"Scheduler Status:   {'Running' if status['scheduler_running'] else 'Stopped'}")
    if status['scheduler_running']:
        print(f"Scheduler PID:        {status['scheduler_pid']}")
    print(f"Log File Size:      {status['log_file_size']} bytes")
    print(f"Gold Tier:          {'✅ Enabled' if status.get('gold_tier_enabled') else '❌ Disabled'}")
    print("=" * 60 + "\n")


# =============================================================================
# SCHEDULER MAIN LOOP
# =============================================================================

def run_cycle() -> Dict:
    """
    Run a complete workflow cycle.

    Returns:
        Cycle results dictionary
    """
    log_message("Starting workflow cycle", "INFO")

    results = {
        'timestamp': datetime.now().isoformat(),
        'components': []
    }

    # Run core components in order
    components = [
        ("vault_watcher", run_vault_watcher),
        ("task_planner", run_task_planner),
        ("task_processor", run_task_processor),
        ("log_manager", run_log_manager),
    ]

    success_count = 0
    error_count = 0

    for name, func in components:
        result = func()
        results['components'].append(result)

        if result['status'] == 'success':
            success_count += 1
        else:
            error_count += 1

    # Run weekly CEO briefing (only on Mondays)
    today = datetime.now()
    if today.weekday() == 0:  # Monday
        log_message("Running weekly CEO briefing (Monday)", "INFO")
        briefing_result = run_ceo_briefing()
        results['components'].append(briefing_result)
        if briefing_result['status'] == 'success':
            success_count += 1
        else:
            error_count += 1

    # Run error recovery (every cycle)
    recovery_result = run_error_recovery()
    results['components'].append(recovery_result)
    if recovery_result['status'] == 'success':
        success_count += 1
    else:
        error_count += 1

    # Run Ralph Wiggum Autonomous Loop (every cycle)
    ralph_result = run_ralph_wiggum()
    results['components'].append(ralph_result)
    if ralph_result['status'] == 'success':
        success_count += 1
    else:
        error_count += 1

    # Run Social Summary (process approved LinkedIn posts)
    social_result = run_social_summary()
    results['components'].append(social_result)
    if social_result['status'] == 'success':
        success_count += 1
    else:
        error_count += 1

    # Gold Tier: Run Personal Task Handler
    personal_result = run_personal_tasks()
    results['components'].append(personal_result)
    if personal_result['status'] == 'success':
        success_count += 1
    else:
        error_count += 1

    # Gold Tier: Run Twitter Agent (check for scheduled tweets)
    twitter_result = run_twitter_agent()
    results['components'].append(twitter_result)
    if twitter_result['status'] == 'success':
        success_count += 1
    else:
        error_count += 1

    # Gold Tier: Run Meta Social Agent (Facebook/Instagram)
    meta_result = run_meta_social_agent()
    results['components'].append(meta_result)
    if meta_result['status'] == 'success':
        success_count += 1
    else:
        error_count += 1

    # Log summary
    log_message(
        f"Cycle complete: {success_count} success, {error_count} errors",
        "SUCCESS" if error_count == 0 else "WARN"
    )

    results['success_count'] = success_count
    results['error_count'] = error_count

    return results


def run_scheduler(interval_seconds: int = DEFAULT_INTERVAL):
    """
    Run the scheduler in continuous mode.
    
    Args:
        interval_seconds: Time between cycles in seconds
    """
    log_message(f"Scheduler started (interval: {interval_seconds}s)", "INFO")
    print(f"[INFO] Scheduler started")
    print(f"[INFO] Interval: {interval_seconds // 60} minutes")
    print(f"[INFO] Log file: {SCHEDULER_LOG}")
    print("[INFO] Press Ctrl+C to stop\n")
    
    cycle_count = 0
    start_time = datetime.now()
    
    try:
        while True:
            cycle_count += 1
            log_message(f"=== Cycle {cycle_count} ===", "INFO")
            
            # Run workflow cycle
            results = run_cycle()
            
            # Rotate logs if needed
            rotate_log_if_needed(SCHEDULER_LOG)
            rotate_log_if_needed(ACTION_LOG)
            
            # Calculate next run time
            next_run = datetime.now() + timedelta(seconds=interval_seconds)
            log_message(f"Next cycle at {next_run.strftime('%Y-%m-%d %H:%M:%S')}")
            
            print(f"[INFO] Cycle {cycle_count} complete. Next run in {interval_seconds // 60} minutes...\n")
            
            # Wait for next interval
            time.sleep(interval_seconds)
            
    except KeyboardInterrupt:
        elapsed = datetime.now() - start_time
        log_message(f"Scheduler stopped after {elapsed.total_seconds():.0f}s ({cycle_count} cycles)", "INFO")
        print(f"\n[INFO] Scheduler stopped after {cycle_count} cycles")


def run_once() -> Dict:
    """
    Run a single workflow cycle.
    
    Returns:
        Cycle results
    """
    log_message("Single execution mode", "INFO")
    return run_cycle()


# =============================================================================
# DAEMON MODE
# =============================================================================

def start_daemon(interval_seconds: int = DEFAULT_INTERVAL):
    """
    Start scheduler as background daemon.
    
    Args:
        interval_seconds: Time between cycles
    """
    if is_scheduler_running():
        pid = get_running_pid()
        print(f"[ERROR] Scheduler already running (PID: {pid})")
        return False
    
    # Fork to background
    try:
        pid = os.fork()
        if pid > 0:
            # Parent process
            print(f"[INFO] Scheduler started as daemon (PID: {pid})")
            print(f"[INFO] Interval: {interval_seconds // 60} minutes")
            print(f"[INFO] Log file: {SCHEDULER_LOG}")
            return True
            
        # Child process continues as daemon
        os.setsid()
        
        # Second fork to prevent zombie
        pid = os.fork()
        if pid > 0:
            sys.exit(0)
        
        # Redirect standard file descriptors
        sys.stdout.flush()
        sys.stderr.flush()
        
        # Run scheduler
        run_scheduler(interval_seconds)
        
    except Exception as e:
        print(f"[ERROR] Failed to start daemon: {e}")
        return False
    
    return True


def stop_daemon() -> bool:
    """
    Stop the running daemon.
    
    Returns:
        True if stopped, False if not running
    """
    pid = get_running_pid()
    if pid is None:
        print("[INFO] Scheduler is not running")
        return False
    
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"[INFO] Scheduler stopped (PID: {pid})")
        
        # Clean up lock files
        time.sleep(1)
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()
        if PID_FILE.exists():
            PID_FILE.unlink()
        
        return True
        
    except ProcessLookupError:
        print("[INFO] Scheduler process not found (may have already stopped)")
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()
        if PID_FILE.exists():
            PID_FILE.unlink()
        return True
    except Exception as e:
        print(f"[ERROR] Failed to stop scheduler: {e}")
        return False


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Silver Scheduler - AI Employee Workflow Orchestrator"
    )
    
    # Run mode options
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--once",
        action="store_true",
        help="Run single execution and exit"
    )
    mode_group.add_argument(
        "--status",
        action="store_true",
        help="Show current status"
    )
    mode_group.add_argument(
        "--daemon",
        action="store_true",
        help="Run as background daemon"
    )
    mode_group.add_argument(
        "--stop",
        action="store_true",
        help="Stop running daemon"
    )
    
    # Configuration options
    parser.add_argument(
        "--interval",
        type=int,
        default=5,
        help="Check interval in minutes (default: 5)"
    )
    parser.add_argument(
        "--no-lock",
        action="store_true",
        help="Skip lock file check (allow multiple instances)"
    )
    
    args = parser.parse_args()
    
    ensure_directories_exist()
    interval_seconds = args.interval * 60
    
    # Handle status command
    if args.status:
        print_status()
        sys.exit(0)
    
    # Handle stop command
    if args.stop:
        success = stop_daemon()
        sys.exit(0 if success else 1)
    
    # Check for existing instance
    if not args.no_lock:
        if is_scheduler_running():
            pid = get_running_pid()
            print(f"[ERROR] Scheduler already running (PID: {pid})")
            print("[INFO] Use --stop to stop or --no-lock to allow multiple instances")
            sys.exit(1)
    
    # Handle single execution
    if args.once:
        log_message("Single execution requested", "INFO")
        results = run_once()
        
        print("\n" + "=" * 50)
        print("Execution Summary")
        print("=" * 50)
        for component in results.get('components', []):
            status_icon = "✓" if component['status'] == 'success' else "✗"
            print(f"  {status_icon} {component['name']}: {component['status']}")
        print("=" * 50)
        
        sys.exit(0 if results.get('error_count', 0) == 0 else 1)
    
    # Handle daemon mode
    if args.daemon:
        success = start_daemon(interval_seconds)
        sys.exit(0 if success else 1)
    
    # Default: continuous mode with lock
    lock_fd = acquire_lock()
    if lock_fd is None:
        print("[ERROR] Failed to acquire lock. Another instance may be running.")
        sys.exit(1)
    
    try:
        run_scheduler(interval_seconds)
    finally:
        release_lock(lock_fd)


if __name__ == "__main__":
    main()
