#!/usr/bin/env python3
"""
Human Approval - Human-in-the-Loop for Sensitive Actions

Creates approval requests and waits for human decision.
Files stored in AI_Employee_Vault/Needs_Approval/

Usage:
    python request_approval.py --action send_email --reason "Sending email"
    python request_approval.py --list
    python request_approval.py --approve req_001 --by username
"""

import os
import sys
import time
import argparse
import json
import re
from pathlib import Path
from datetime import datetime, timedelta


# Base directory (parent of .claude)
BASE_DIR = Path(__file__).parent.parent.parent.parent
VAULT_DIR = BASE_DIR / 'AI_Employee_Vault'
NEEDS_APPROVAL_DIR = VAULT_DIR / 'Needs_Approval'

# Default timeout: 1 hour (60 minutes)
DEFAULT_TIMEOUT = 60
CHECK_INTERVAL = 5  # seconds


def ensure_directories():
    """Create approval directory if it doesn't exist."""
    NEEDS_APPROVAL_DIR.mkdir(parents=True, exist_ok=True)


def generate_request_id() -> str:
    """Generate unique request ID."""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    return f"req_{timestamp}_{os.urandom(3).hex()}"


def create_approval_request(action: str, reason: str, 
                            params: dict = None) -> dict:
    """
    Create an approval request file.
    
    Args:
        action: Action requiring approval
        reason: Reason for approval request
        params: Optional parameters to include
    
    Returns:
        dict with request info
    """
    ensure_directories()
    
    request_id = generate_request_id()
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    filename = f"{request_id}.md"
    filepath = NEEDS_APPROVAL_DIR / filename
    
    # Build params section
    params_text = ""
    if params:
        params_text = f"\n## Parameters\n\n```json\n{json.dumps(params, indent=2)}\n```\n"
    
    content = f"""---
request_id: {request_id}
action: {action}
reason: {reason}
status: pending
created_at: {timestamp}
---

# Approval Request

**Action:** {action}

**Reason:** {reason}
{params_text}
## Instructions

Edit this file and change `status: pending` to:
- `status: approved` and add `approved_by: username` to approve
- `status: rejected` and add `rejected_by: username` to reject

Or add **APPROVED** or **REJECTED** anywhere in the content.

---
*Created: {timestamp}*
"""
    
    filepath.write_text(content)
    
    return {
        'status': 'pending',
        'request_id': request_id,
        'filename': filename,
        'path': str(filepath),
        'action': action,
        'reason': reason,
        'created_at': timestamp
    }


def read_request(filepath: Path) -> dict:
    """Read and parse an approval request file."""
    content = filepath.read_text()
    
    # Parse frontmatter
    frontmatter = {}
    match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if match:
        for line in match.group(1).split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                frontmatter[key.strip()] = value.strip()
    
    return {
        'frontmatter': frontmatter,
        'content': content,
        'content_lower': content.lower()
    }


def check_approval_status(filepath: Path, timeout_minutes: int = DEFAULT_TIMEOUT) -> str:
    """
    Check approval status of a request file.
    
    Returns: 'approved', 'rejected', 'timeout', or 'pending'
    """
    if not filepath.exists():
        return 'not_found'
    
    request = read_request(filepath)
    fm = request['frontmatter']
    content_lower = request['content_lower']
    
    # Check frontmatter status
    status = fm.get('status', '').lower()
    if status == 'approved':
        return 'approved'
    if status == 'rejected':
        return 'rejected'
    
    # Check content for APPROVED/REJECTED keywords
    if '**approved**' in content_lower or '# approved' in content_lower:
        return 'approved'
    if '**rejected**' in content_lower or '# rejected' in content_lower:
        return 'rejected'
    
    # Check timeout
    created_at = fm.get('created_at', '')
    if created_at:
        try:
            created_time = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S')
            elapsed = datetime.now() - created_time
            if elapsed > timedelta(minutes=timeout_minutes):
                return 'timeout'
        except ValueError:
            pass
    
    return 'pending'


def wait_for_approval(request_id: str, timeout_minutes: int = DEFAULT_TIMEOUT,
                      check_interval: int = CHECK_INTERVAL) -> dict:
    """
    Wait for approval decision.
    
    Args:
        request_id: Request ID to wait for
        timeout_minutes: Timeout in minutes
        check_interval: Check interval in seconds
    
    Returns:
        dict with final status
    """
    # Find the file
    filepath = NEEDS_APPROVAL_DIR / f"{request_id}.md"
    
    if not filepath.exists():
        return {
            'status': 'error',
            'error': f'Request not found: {request_id}'
        }
    
    start_time = datetime.now()
    timeout_delta = timedelta(minutes=timeout_minutes)
    
    while True:
        status = check_approval_status(filepath, timeout_minutes)
        
        if status == 'approved':
            request = read_request(filepath)
            fm = request['frontmatter']
            return {
                'status': 'approved',
                'request_id': request_id,
                'approved_by': fm.get('approved_by', 'unknown'),
                'approved_at': fm.get('approved_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            }
        
        elif status == 'rejected':
            request = read_request(filepath)
            fm = request['frontmatter']
            return {
                'status': 'rejected',
                'request_id': request_id,
                'rejected_by': fm.get('rejected_by', 'unknown'),
                'rejected_at': fm.get('rejected_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
                'reason': fm.get('rejection_reason', 'No reason provided')
            }
        
        elif status == 'timeout':
            # Update file to mark as timeout
            request = read_request(filepath)
            fm = request['frontmatter']
            fm['status'] = 'timeout'
            fm['timeout_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Rename file
            new_path = filepath.parent / f"{filepath.stem}.timeout{filepath.suffix}"
            filepath.rename(new_path)
            
            return {
                'status': 'timeout',
                'request_id': request_id,
                'timeout_at': fm['timeout_at']
            }
        
        # Check if we've exceeded timeout
        elapsed = datetime.now() - start_time
        if elapsed > timeout_delta:
            # Mark as timeout
            request = read_request(filepath)
            fm = request['frontmatter']
            fm['status'] = 'timeout'
            fm['timeout_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            new_path = filepath.parent / f"{filepath.stem}.timeout{filepath.suffix}"
            filepath.rename(new_path)
            
            return {
                'status': 'timeout',
                'request_id': request_id,
                'timeout_at': fm['timeout_at']
            }
        
        # Wait before next check
        time.sleep(check_interval)


def list_pending_requests() -> dict:
    """List all pending approval requests."""
    ensure_directories()
    
    if not NEEDS_APPROVAL_DIR.exists():
        return {'status': 'success', 'requests': [], 'count': 0}
    
    requests = []
    for filepath in NEEDS_APPROVAL_DIR.iterdir():
        if not filepath.is_file():
            continue
        if filepath.suffix not in ['.md']:
            continue
        
        status = check_approval_status(filepath)
        if status == 'pending':
            request = read_request(filepath)
            fm = request['frontmatter']
            requests.append({
                'request_id': fm.get('request_id', filepath.stem),
                'action': fm.get('action', 'unknown'),
                'reason': fm.get('reason', 'No reason'),
                'created_at': fm.get('created_at', 'unknown'),
                'filename': filepath.name
            })
    
    return {
        'status': 'success',
        'requests': sorted(requests, key=lambda x: x.get('created_at', '')),
        'count': len(requests)
    }


def approve_request(request_id: str, approved_by: str) -> dict:
    """Manually approve a request."""
    filepath = NEEDS_APPROVAL_DIR / f"{request_id}.md"
    
    if not filepath.exists():
        # Try to find by partial match
        for f in NEEDS_APPROVAL_DIR.iterdir():
            if request_id in f.name and f.suffix == '.md':
                filepath = f
                break
        else:
            return {
                'status': 'error',
                'error': f'Request not found: {request_id}'
            }
    
    request = read_request(filepath)
    fm = request['frontmatter']
    
    # Update frontmatter
    fm['status'] = 'approved'
    fm['approved_by'] = approved_by
    fm['approved_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # Rebuild content
    frontmatter_text = '---\n'
    for k, v in fm.items():
        frontmatter_text += f'{k}: {v}\n'
    frontmatter_text += '---\n'
    
    # Remove old frontmatter from content
    content_body = re.sub(r'^---\n.*?\n---\n', '', request['content'], flags=re.DOTALL)
    
    # Add approval note
    approval_note = f"\n\n---\n\n**APPROVED** by {approved_by} at {fm['approved_at']}\n"
    
    new_content = frontmatter_text + content_body + approval_note
    filepath.write_text(new_content)
    
    # Rename file
    new_path = filepath.parent / f"{filepath.stem}.approved{filepath.suffix}"
    filepath.rename(new_path)
    
    return {
        'status': 'approved',
        'request_id': request_id,
        'approved_by': approved_by,
        'approved_at': fm['approved_at']
    }


def reject_request(request_id: str, rejected_by: str, reason: str) -> dict:
    """Manually reject a request."""
    filepath = NEEDS_APPROVAL_DIR / f"{request_id}.md"
    
    if not filepath.exists():
        # Try to find by partial match
        for f in NEEDS_APPROVAL_DIR.iterdir():
            if request_id in f.name and f.suffix == '.md':
                filepath = f
                break
        else:
            return {
                'status': 'error',
                'error': f'Request not found: {request_id}'
            }
    
    request = read_request(filepath)
    fm = request['frontmatter']
    
    # Update frontmatter
    fm['status'] = 'rejected'
    fm['rejected_by'] = rejected_by
    fm['rejected_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    fm['rejection_reason'] = reason
    
    # Rebuild content
    frontmatter_text = '---\n'
    for k, v in fm.items():
        frontmatter_text += f'{k}: {v}\n'
    frontmatter_text += '---\n'
    
    content_body = re.sub(r'^---\n.*?\n---\n', '', request['content'], flags=re.DOTALL)
    
    rejection_note = f"\n\n---\n\n**REJECTED** by {rejected_by} at {fm['rejected_at']}\n\n**Reason:** {reason}\n"
    
    new_content = frontmatter_text + content_body + rejection_note
    filepath.write_text(new_content)
    
    # Rename file
    new_path = filepath.parent / f"{filepath.stem}.rejected{filepath.suffix}"
    filepath.rename(new_path)
    
    return {
        'status': 'rejected',
        'request_id': request_id,
        'rejected_by': rejected_by,
        'rejected_at': fm['rejected_at'],
        'reason': reason
    }


def main():
    parser = argparse.ArgumentParser(description='Human approval for sensitive actions')
    
    # Action options
    action_group = parser.add_mutually_exclusive_group(required=True)
    action_group.add_argument('--action', help='Action requiring approval')
    action_group.add_argument('--list', action='store_true', help='List pending requests')
    action_group.add_argument('--approve', metavar='REQ_ID', help='Approve a request')
    action_group.add_argument('--reject', metavar='REQ_ID', help='Reject a request')
    action_group.add_argument('--check', metavar='REQ_ID', help='Check request status')
    
    # Options
    parser.add_argument('--reason', help='Reason for approval request')
    parser.add_argument('--by', default='human_user', help='Username for approve/reject')
    parser.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT,
                        help=f'Timeout in minutes (default: {DEFAULT_TIMEOUT})')
    parser.add_argument('--no-wait', action='store_true', help="Don't wait for decision")
    parser.add_argument('--json', action='store_true', help='Output JSON only')
    
    args = parser.parse_args()
    
    ensure_directories()
    result = None
    
    if args.list:
        result = list_pending_requests()
        
    elif args.approve:
        result = approve_request(args.approve, args.by)
        
    elif args.reject:
        if not args.reason:
            args.reason = 'No reason provided'
        result = reject_request(args.reject, args.by, args.reason)
        
    elif args.check:
        filepath = NEEDS_APPROVAL_DIR / f"{args.check}.md"
        if not filepath.exists():
            result = {'status': 'error', 'error': 'Request not found'}
        else:
            status = check_approval_status(filepath, args.timeout)
            result = {'status': status, 'request_id': args.check}
        
    elif args.action:
        reason = args.reason or f"Approval required for: {args.action}"
        result = create_approval_request(args.action, reason)
        
        if not args.no_wait:
            print(f"Waiting for approval (timeout: {args.timeout} minutes)...")
            print(f"Request ID: {result['request_id']}")
            print(f"File: {result['filename']}")
            print("Edit the file and add APPROVED or REJECTED to decide.\n")
            
            result = wait_for_approval(result['request_id'], args.timeout)
    
    # Output
    if args.json:
        print(json.dumps(result, indent=2, default=str))
    else:
        if result['status'] in ['success', 'approved']:
            if 'requests' in result:
                # List output
                if result['count'] == 0:
                    print("No pending approval requests.")
                else:
                    print(f"Pending Requests ({result['count']}):")
                    for req in result['requests']:
                        print(f"  - {req['request_id']}: {req['action']} ({req['reason']})")
            elif 'approved_by' in result:
                print(f"Approved by {result['approved_by']} at {result['approved_at']}")
            elif 'request_id' in result and 'filename' in result:
                print(f"Approval request created: {result['request_id']}")
            else:
                print(f"Success: {result}")
        elif result['status'] == 'rejected':
            print(f"Rejected by {result.get('rejected_by', 'unknown')}")
            print(f"Reason: {result.get('reason', 'No reason')}")
        elif result['status'] == 'timeout':
            print(f"Request timed out at {result.get('timeout_at', 'unknown')}")
        elif result['status'] == 'pending':
            print(f"Status: Pending")
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")
    
    sys.exit(0 if result['status'] not in ['error', 'rejected', 'timeout'] else 1)


if __name__ == '__main__':
    main()
