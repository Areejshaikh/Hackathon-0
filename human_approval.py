#!/usr/bin/env python3
"""
Human Approval - Approval Monitoring for AI Employee

This script monitors the AI Employee Vault's Needs_Approval folder for
pending approval requests, blocks execution until human decision, and
manages the approval lifecycle including timeouts and file renaming.

Features:
- Continuous monitoring of approval requests
- Blocking execution until human decision
- Automatic timeout handling
- File renaming based on approval status
- Comprehensive logging

Usage:
    python human_approval.py                  # Run continuous monitoring
    python human_approval.py --check FILE     # Check specific file status
    python human_approval.py --approve FILE   # Approve a request
    python human_approval.py --reject FILE    # Reject a request
    python human_approval.py --timeout MINS   # Set custom timeout
"""

import os
import sys
import re
import time
import argparse
import fcntl
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
import json


# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent
VAULT_DIR = BASE_DIR / "AI Employee vault"
# Use base-level Needs_Approval for consistency with MCP executor
NEEDS_APPROVAL_DIR = BASE_DIR / "Needs_Approval"
LOGS_DIR = BASE_DIR / "Logs"

# Action log file
ACTION_LOG = LOGS_DIR / "action.log"

# Default timeout: 1 hour (3600 seconds)
DEFAULT_TIMEOUT = 3600

# Check interval: 10 seconds
CHECK_INTERVAL = 10

# Lock file for preventing duplicate instances
LOCK_FILE = LOGS_DIR / ".human_approval.lock"


# =============================================================================
# ENUMS
# =============================================================================

class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """Create required directories if they don't exist."""
    NEEDS_APPROVAL_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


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
# LOCK FILE MANAGEMENT
# =============================================================================

def acquire_lock() -> Optional[int]:
    """
    Acquire a lock file to prevent duplicate instances.
    
    Returns:
        File descriptor if lock acquired, None if failed
    """
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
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
    except Exception:
        pass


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


def rename_file(filepath: Path, new_extension: str) -> Path:
    """
    Rename a file with a new extension.
    
    Args:
        filepath: Original file path
        new_extension: New extension (e.g., '.approved')
        
    Returns:
        New file path
    """
    new_path = Path(str(filepath) + new_extension)
    filepath.rename(new_path)
    return new_path


# =============================================================================
# FRONTMATTER PARSING
# =============================================================================

def parse_frontmatter(content: str) -> Dict[str, str]:
    """
    Parse YAML-like frontmatter from file content.
    
    Args:
        content: File content
        
    Returns:
        Dictionary of frontmatter key-value pairs
    """
    frontmatter = {}
    
    # Find frontmatter between --- markers
    frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if frontmatter_match:
        frontmatter_text = frontmatter_match.group(1)
        for line in frontmatter_text.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                frontmatter[key.strip()] = value.strip()
    
    return frontmatter


def update_frontmatter(content: str, updates: Dict[str, str]) -> str:
    """
    Update frontmatter in file content.
    
    Args:
        content: Original file content
        updates: Dictionary of key-value pairs to update/add
        
    Returns:
        Updated file content
    """
    frontmatter = parse_frontmatter(content)
    frontmatter.update(updates)
    
    # Build new frontmatter
    new_frontmatter = '---\n'
    for key, value in frontmatter.items():
        new_frontmatter += f'{key}: {value}\n'
    new_frontmatter += '---\n'
    
    # Replace old frontmatter
    content_no_frontmatter = re.sub(r'^---\n.*?\n---\n', '', content, flags=re.DOTALL)
    
    return new_frontmatter + content_no_frontmatter


# =============================================================================
# APPROVAL STATUS DETECTION
# =============================================================================

def detect_approval_status(content: str, file_age_seconds: float, timeout_seconds: int) -> Tuple[ApprovalStatus, Dict]:
    """
    Detect approval status from file content.
    
    Args:
        content: File content
        file_age_seconds: Age of file in seconds
        timeout_seconds: Timeout threshold
        
    Returns:
        Tuple of (ApprovalStatus, info_dict)
    """
    frontmatter = parse_frontmatter(content)
    content_lower = content.lower()
    
    info = {
        'request_id': frontmatter.get('request_id', 'unknown'),
        'action_type': frontmatter.get('action_type', 'unknown'),
        'created_at': frontmatter.get('created_at', 'unknown'),
    }
    
    # Check for timeout first
    if file_age_seconds > timeout_seconds:
        info['timeout_seconds'] = file_age_seconds
        return ApprovalStatus.TIMEOUT, info
    
    # Check frontmatter status
    status = frontmatter.get('status', '').lower()
    
    if status == 'approved':
        info['approved_by'] = frontmatter.get('approved_by', 'unknown')
        info['approved_at'] = frontmatter.get('approved_at', 'unknown')
        return ApprovalStatus.APPROVED, info
    
    if status == 'rejected':
        info['rejected_by'] = frontmatter.get('rejected_by', 'unknown')
        info['rejected_at'] = frontmatter.get('rejected_at', 'unknown')
        info['rejection_reason'] = frontmatter.get('rejection_reason', 'unknown')
        return ApprovalStatus.REJECTED, info
    
    # Check content for APPROVED keyword
    if 'approved' in content_lower and ('**approved**' in content_lower or '# approved' in content_lower):
        # Try to extract who approved
        approved_by_match = re.search(r'approved_by:\s*(\S+)', content, re.IGNORECASE)
        if approved_by_match:
            info['approved_by'] = approved_by_match.group(1)
        info['approved_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return ApprovalStatus.APPROVED, info
    
    # Check content for REJECTED keyword
    if 'rejected' in content_lower and ('**rejected**' in content_lower or '# rejected' in content_lower):
        # Try to extract who rejected and why
        rejected_by_match = re.search(r'rejected_by:\s*(\S+)', content, re.IGNORECASE)
        if rejected_by_match:
            info['rejected_by'] = rejected_by_match.group(1)
        reason_match = re.search(r'rejection_reason:\s*(.+?)(?:\n|$)', content, re.IGNORECASE)
        if reason_match:
            info['rejection_reason'] = reason_match.group(1).strip()
        info['rejected_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return ApprovalStatus.REJECTED, info
    
    return ApprovalStatus.PENDING, info


def check_approval_status(filepath: Path, timeout_seconds: int = DEFAULT_TIMEOUT) -> Tuple[ApprovalStatus, Dict]:
    """
    Check the approval status of a file.
    
    Args:
        filepath: Path to approval file
        timeout_seconds: Timeout threshold
        
    Returns:
        Tuple of (ApprovalStatus, info_dict)
    """
    try:
        if not filepath.exists():
            return ApprovalStatus.UNKNOWN, {'error': 'File not found'}
        
        content = read_file(filepath)
        
        # Calculate file age
        file_stat = filepath.stat()
        file_age = (datetime.now() - datetime.fromtimestamp(file_stat.st_ctime)).total_seconds()
        
        return detect_approval_status(content, file_age, timeout_seconds)
        
    except Exception as e:
        log_action(f"Error checking status of {filepath.name}: {e}", "ERROR")
        return ApprovalStatus.UNKNOWN, {'error': str(e)}


# =============================================================================
# APPROVAL ACTIONS
# =============================================================================

def approve_request(filepath: Path, approved_by: str = "human_user") -> Tuple[bool, str]:
    """
    Approve an approval request.
    
    Args:
        filepath: Path to approval file
        approved_by: Name of the person approving
        
    Returns:
        Tuple of (success, message)
    """
    try:
        if not filepath.exists():
            return False, f"File not found: {filepath.name}"
        
        content = read_file(filepath)
        frontmatter = parse_frontmatter(content)
        
        # Update frontmatter
        approved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        updates = {
            'status': 'approved',
            'approved_by': approved_by,
            'approved_at': approved_at
        }
        
        new_content = update_frontmatter(content, updates)
        
        # Add approval note to content
        approval_note = f"\n\n---\n\n## Decision\n\n**APPROVED** by {approved_by} at {approved_at}\n"
        new_content += approval_note
        
        write_file(filepath, new_content)
        
        # Rename file
        new_path = rename_file(filepath, '.approved')
        
        log_action(f"Approved: {filepath.name} -> {new_path.name} (by {approved_by})", "SUCCESS")
        
        return True, f"Approved: {new_path.name}"
        
    except Exception as e:
        log_action(f"Error approving {filepath.name}: {e}", "ERROR")
        return False, str(e)


def reject_request(filepath: Path, rejected_by: str = "human_user", 
                   reason: str = "No reason provided") -> Tuple[bool, str]:
    """
    Reject an approval request.
    
    Args:
        filepath: Path to approval file
        rejected_by: Name of the person rejecting
        reason: Reason for rejection
        
    Returns:
        Tuple of (success, message)
    """
    try:
        if not filepath.exists():
            return False, f"File not found: {filepath.name}"
        
        content = read_file(filepath)
        
        # Update frontmatter
        rejected_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        updates = {
            'status': 'rejected',
            'rejected_by': rejected_by,
            'rejected_at': rejected_at,
            'rejection_reason': reason
        }
        
        new_content = update_frontmatter(content, updates)
        
        # Add rejection note to content
        rejection_note = f"\n\n---\n\n## Decision\n\n**REJECTED** by {rejected_by} at {rejected_at}\n\n**Reason:** {reason}\n"
        new_content += rejection_note
        
        write_file(filepath, new_content)
        
        # Rename file
        new_path = rename_file(filepath, '.rejected')
        
        log_action(f"Rejected: {filepath.name} -> {new_path.name} (by {rejected_by}, reason: {reason})", "WARN")
        
        return True, f"Rejected: {new_path.name}"
        
    except Exception as e:
        log_action(f"Error rejecting {filepath.name}: {e}", "ERROR")
        return False, str(e)


def handle_timeout(filepath: Path) -> Tuple[bool, str]:
    """
    Handle a timed-out approval request.
    
    Args:
        filepath: Path to approval file
        
    Returns:
        Tuple of (success, message)
    """
    try:
        if not filepath.exists():
            return False, f"File not found: {filepath.name}"
        
        content = read_file(filepath)
        frontmatter = parse_frontmatter(content)
        
        # Update frontmatter
        timeout_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        updates = {
            'status': 'timeout',
            'timeout_at': timeout_at
        }
        
        new_content = update_frontmatter(content, updates)
        
        # Add timeout note to content
        timeout_note = f"\n\n---\n\n## Decision\n\n**TIMEOUT** - No response received by {timeout_at}\n\nThis request was automatically rejected due to timeout.\n"
        new_content += timeout_note
        
        write_file(filepath, new_content)
        
        # Rename file
        new_path = rename_file(filepath, '.timeout')
        
        request_id = frontmatter.get('request_id', 'unknown')
        log_action(f"Timeout: {filepath.name} -> {new_path.name} (request: {request_id})", "WARN")
        
        return True, f"Timeout: {new_path.name}"
        
    except Exception as e:
        log_action(f"Error handling timeout for {filepath.name}: {e}", "ERROR")
        return False, str(e)


# =============================================================================
# MONITORING
# =============================================================================

def get_pending_requests() -> List[Path]:
    """
    Get all pending approval requests.
    
    Returns:
        List of pending approval file paths
    """
    if not NEEDS_APPROVAL_DIR.exists():
        return []
    
    pending = []
    for filepath in NEEDS_APPROVAL_DIR.iterdir():
        if filepath.is_file() and filepath.suffix.lower() == '.md':
            # Quick check - skip already processed files
            if not any(str(filepath).endswith(ext) for ext in ['.approved', '.rejected', '.timeout']):
                pending.append(filepath)
    
    return pending


def wait_for_approval(filepath: Path, timeout_seconds: int = DEFAULT_TIMEOUT, 
                      check_interval: int = CHECK_INTERVAL) -> Dict:
    """
    Wait for approval decision on a file (blocking).
    
    Args:
        filepath: Path to approval file
        timeout_seconds: Maximum time to wait
        check_interval: How often to check for updates
        
    Returns:
        Result dictionary with status and info
    """
    start_time = datetime.now()
    timeout_delta = timedelta(seconds=timeout_seconds)
    
    log_action(f"Waiting for approval: {filepath.name} (timeout: {timeout_seconds}s)")
    
    while True:
        # Check if file still exists
        if not filepath.exists():
            return {
                'status': ApprovalStatus.UNKNOWN.value,
                'error': 'File no longer exists',
                'filepath': str(filepath)
            }
        
        # Check current status
        status, info = check_approval_status(filepath, timeout_seconds)
        
        if status == ApprovalStatus.APPROVED:
            log_action(f"Approval granted: {filepath.name}", "SUCCESS")
            return {
                'status': ApprovalStatus.APPROVED.value,
                'filepath': str(filepath),
                **info
            }
        
        elif status == ApprovalStatus.REJECTED:
            log_action(f"Approval rejected: {filepath.name}", "WARN")
            return {
                'status': ApprovalStatus.REJECTED.value,
                'filepath': str(filepath),
                **info
            }
        
        elif status == ApprovalStatus.TIMEOUT:
            handle_timeout(filepath)
            return {
                'status': ApprovalStatus.TIMEOUT.value,
                'filepath': str(filepath),
                **info
            }
        
        # Check if we've exceeded timeout
        elapsed = datetime.now() - start_time
        if elapsed > timeout_delta:
            handle_timeout(filepath)
            return {
                'status': ApprovalStatus.TIMEOUT.value,
                'filepath': str(filepath),
                'timeout_seconds': elapsed.total_seconds(),
                **info
            }
        
        # Wait before next check
        time.sleep(check_interval)


class ApprovalMonitor:
    """
    Continuous approval monitor with callback support.
    """
    
    def __init__(self, timeout_seconds: int = DEFAULT_TIMEOUT, 
                 check_interval: int = CHECK_INTERVAL):
        self.timeout_seconds = timeout_seconds
        self.check_interval = check_interval
        self.running = False
        self.tracked_files: Dict[str, datetime] = {}
        
        # Callbacks
        self.on_approved = None
        self.on_rejected = None
        self.on_timeout = None
    
    def start(self):
        """Start the monitoring loop."""
        self.running = True
        log_action(f"Approval monitor started (timeout: {self.timeout_seconds}s)", "INFO")
        print(f"[INFO] Monitoring: {NEEDS_APPROVAL_DIR}")
        print(f"[INFO] Timeout: {self.timeout_seconds} seconds")
        print(f"[INFO] Check interval: {self.check_interval} seconds")
        print("[INFO] Press Ctrl+C to stop\n")
        
        try:
            while self.running:
                self._check_all_pending()
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            self.stop()
    
    def stop(self):
        """Stop the monitoring loop."""
        self.running = False
        log_action("Approval monitor stopped", "INFO")
        print("\n[INFO] Approval monitor stopped")
    
    def _check_all_pending(self):
        """Check all pending approval files."""
        pending = get_pending_requests()
        
        for filepath in pending:
            # Track first seen time
            if str(filepath) not in self.tracked_files:
                self.tracked_files[str(filepath)] = datetime.now()
            
            # Calculate file age
            first_seen = self.tracked_files[str(filepath)]
            file_age = (datetime.now() - first_seen).total_seconds()
            
            # Check status
            status, info = check_approval_status(filepath, self.timeout_seconds)
            
            if status == ApprovalStatus.APPROVED:
                approve_request(filepath, info.get('approved_by', 'unknown'))
                if self.on_approved:
                    self.on_approved(filepath, info)
                # Remove from tracking
                del self.tracked_files[str(filepath)]
            
            elif status == ApprovalStatus.REJECTED:
                reject_request(filepath, info.get('rejected_by', 'unknown'),
                              info.get('rejection_reason', 'unknown'))
                if self.on_rejected:
                    self.on_rejected(filepath, info)
                del self.tracked_files[str(filepath)]
            
            elif file_age > self.timeout_seconds:
                handle_timeout(filepath)
                if self.on_timeout:
                    self.on_timeout(filepath, info)
                del self.tracked_files[str(filepath)]


# =============================================================================
# CLI COMMANDS
# =============================================================================

def cmd_check(args):
    """Check status of a specific file."""
    filepath = Path(args.file)
    if not filepath.is_absolute():
        filepath = NEEDS_APPROVAL_DIR / filepath
    
    status, info = check_approval_status(filepath, args.timeout * 60)
    
    print(f"\n{'=' * 50}")
    print(f"Approval Status: {filepath.name}")
    print(f"{'=' * 50}")
    print(f"Status: {status.value}")
    print(f"Request ID: {info.get('request_id', 'unknown')}")
    print(f"Action Type: {info.get('action_type', 'unknown')}")
    
    if status == ApprovalStatus.APPROVED:
        print(f"Approved By: {info.get('approved_by', 'unknown')}")
        print(f"Approved At: {info.get('approved_at', 'unknown')}")
    elif status == ApprovalStatus.REJECTED:
        print(f"Rejected By: {info.get('rejected_by', 'unknown')}")
        print(f"Rejected At: {info.get('rejected_at', 'unknown')}")
        print(f"Reason: {info.get('rejection_reason', 'unknown')}")
    elif status == ApprovalStatus.TIMEOUT:
        print(f"Timeout After: {info.get('timeout_seconds', 'unknown')} seconds")
    
    print()


def cmd_approve(args):
    """Approve a request."""
    filepath = Path(args.file)
    if not filepath.is_absolute():
        filepath = NEEDS_APPROVAL_DIR / filepath
    
    success, message = approve_request(filepath, args.by)
    print(f"\n{message}")
    return 0 if success else 1


def cmd_reject(args):
    """Reject a request."""
    filepath = Path(args.file)
    if not filepath.is_absolute():
        filepath = NEEDS_APPROVAL_DIR / filepath
    
    success, message = reject_request(filepath, args.by, args.reason)
    print(f"\n{message}")
    return 0 if success else 1


def cmd_wait(args):
    """Wait for approval on a specific file."""
    filepath = Path(args.file)
    if not filepath.is_absolute():
        filepath = NEEDS_APPROVAL_DIR / filepath
    
    result = wait_for_approval(filepath, args.timeout * 60)
    
    print(f"\n{'=' * 50}")
    print("Approval Result")
    print(f"{'=' * 50}")
    print(json.dumps(result, indent=2, default=str))
    
    return 0 if result['status'] == 'approved' else 1


def cmd_list(args):
    """List all pending requests."""
    pending = get_pending_requests()
    
    if not pending:
        print("\nNo pending approval requests.")
        return
    
    print(f"\n{'=' * 50}")
    print(f"Pending Approval Requests ({len(pending)} found)")
    print(f"{'=' * 50}\n")
    
    for filepath in pending:
        content = read_file(filepath)
        frontmatter = parse_frontmatter(content)
        
        request_id = frontmatter.get('request_id', 'unknown')
        action_type = frontmatter.get('action_type', 'unknown')
        created_at = frontmatter.get('created_at', 'unknown')
        
        print(f"File: {filepath.name}")
        print(f"  Request ID: {request_id}")
        print(f"  Action: {action_type}")
        print(f"  Created: {created_at}")
        
        # Calculate age
        file_stat = filepath.stat()
        age = (datetime.now() - datetime.fromtimestamp(file_stat.st_ctime)).total_seconds()
        print(f"  Age: {age:.0f} seconds")
        print()


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Human Approval - Monitor and manage approval requests"
    )
    
    # Global options
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="Timeout in minutes (default: 60)"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Check command
    check_parser = subparsers.add_parser("check", help="Check status of a file")
    check_parser.add_argument("file", type=str, help="Approval file to check")
    
    # Approve command
    approve_parser = subparsers.add_parser("approve", help="Approve a request")
    approve_parser.add_argument("file", type=str, help="Approval file to approve")
    approve_parser.add_argument("--by", type=str, default="human_user", 
                                help="Name of person approving")
    
    # Reject command
    reject_parser = subparsers.add_parser("reject", help="Reject a request")
    reject_parser.add_argument("file", type=str, help="Approval file to reject")
    reject_parser.add_argument("--by", type=str, default="human_user",
                               help="Name of person rejecting")
    reject_parser.add_argument("--reason", type=str, default="No reason provided",
                               help="Reason for rejection")
    
    # Wait command
    wait_parser = subparsers.add_parser("wait", help="Wait for approval")
    wait_parser.add_argument("file", type=str, help="Approval file to wait for")
    
    # List command
    subparsers.add_parser("list", help="List pending requests")
    
    # Continuous monitoring (default)
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run in continuous monitoring mode"
    )
    
    args = parser.parse_args()
    
    ensure_directories_exist()
    
    timeout_seconds = args.timeout * 60
    
    if args.command == "check":
        cmd_check(args)
        
    elif args.command == "approve":
        sys.exit(cmd_approve(args))
        
    elif args.command == "reject":
        sys.exit(cmd_reject(args))
        
    elif args.command == "wait":
        sys.exit(cmd_wait(args))
        
    elif args.command == "list":
        cmd_list(args)
        
    elif args.continuous:
        # Try to acquire lock
        lock_fd = acquire_lock()
        if lock_fd is None:
            log_action("Another instance is already running", "ERROR")
            print("[ERROR] Another instance is already running")
            sys.exit(1)
        
        try:
            monitor = ApprovalMonitor(timeout_seconds=timeout_seconds)
            monitor.start()
        finally:
            release_lock(lock_fd)
        
    else:
        # Default: continuous monitoring
        lock_fd = acquire_lock()
        if lock_fd is None:
            log_action("Another instance is already running", "ERROR")
            print("[ERROR] Another instance is already running")
            sys.exit(1)
        
        try:
            monitor = ApprovalMonitor(timeout_seconds=timeout_seconds)
            monitor.start()
        finally:
            release_lock(lock_fd)


if __name__ == "__main__":
    main()
