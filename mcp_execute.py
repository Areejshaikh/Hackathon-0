#!/usr/bin/env python3
"""
MCP Executor - External Action Executor for AI Employee

This script executes external actions via MCP servers, including:
- Sending Gmail emails
- Posting LinkedIn messages

Features:
- Human-in-the-loop approval system
- Automatic retry with exponential backoff
- Comprehensive error handling
- Action logging

Usage:
    python mcp_execute.py --request request.json    # Execute from request file
    python mcp_execute.py --action send_email ...   # Execute specific action
    python mcp_execute.py --check-approvals         # Check pending approvals
"""

import os
import sys
import json
import time
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import re


# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent
NEEDS_APPROVAL_DIR = BASE_DIR / "Needs_Approval"
LOGS_DIR = BASE_DIR / "Logs"

# Action log file
ACTION_LOG = LOGS_DIR / "action.log"

# Retry configuration
MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds
TIMEOUT = 30  # seconds per action

# Actions requiring approval
ACTIONS_REQUIRING_APPROVAL = {"send_email", "post_linkedin"}


# =============================================================================
# ENUMS AND TYPES
# =============================================================================

class ActionStatus(Enum):
    SUCCESS = "success"
    ERROR = "error"
    PENDING_APPROVAL = "pending_approval"
    SKIPPED = "skipped"
    RETRY = "retry"


class ActionType(Enum):
    SEND_EMAIL = "send_email"
    POST_LINKEDIN = "post_linkedin"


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
        level: Log level (INFO, ERROR, WARN, SUCCESS, RETRY)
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
# APPROVAL SYSTEM
# =============================================================================

def get_approval_files() -> List[Path]:
    """
    Get all approval files in the Needs_Approval directory.
    
    Returns:
        List of approval file paths
    """
    if not NEEDS_APPROVAL_DIR.exists():
        return []
    
    return [
        f for f in NEEDS_APPROVAL_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in ['.md', '.json', '.txt']
    ]


def parse_approval_file(filepath: Path) -> Optional[Dict]:
    """
    Parse an approval file and extract approval information.
    
    Args:
        filepath: Path to approval file
        
    Returns:
        Dict with approval info or None if parsing fails
    """
    try:
        content = filepath.read_text(encoding='utf-8')
        
        # Try to extract frontmatter (YAML-like)
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if frontmatter_match:
            frontmatter = frontmatter_match.group(1)
            approval_info = {}
            for line in frontmatter.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    approval_info[key.strip()] = value.strip()
            return approval_info
        
        # Try JSON format
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        return None
        
    except Exception as e:
        log_action(f"Failed to parse approval file {filepath.name}: {e}", "ERROR")
        return None


def has_approval(request_id: str) -> bool:
    """
    Check if a request has human approval.
    
    Args:
        request_id: The request ID to check
        
    Returns:
        True if approval found, False otherwise
    """
    approval_files = get_approval_files()
    
    for filepath in approval_files:
        info = parse_approval_file(filepath)
        if info:
            # Check various possible key names
            if info.get('request_id') == request_id:
                return True
            if info.get('requestId') == request_id:
                return True
            # Check if file contains the request ID
            if request_id in filepath.name:
                return True
    
    return False


def check_approval(action_type: str, params: Dict, request_id: Optional[str] = None) -> bool:
    """
    Check if an action requires and has approval.
    
    Args:
        action_type: Type of action
        params: Action parameters
        request_id: Optional request ID
        
    Returns:
        True if action can proceed, False if approval needed/missing
    """
    if action_type not in ACTIONS_REQUIRING_APPROVAL:
        return True  # No approval needed
    
    # Generate request ID if not provided
    if not request_id:
        request_id = f"req_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Check for approval
    if has_approval(request_id):
        log_action(f"Approval found for request: {request_id}")
        return True
    
    log_action(f"Approval required but not found for: {request_id}", "WARN")
    return False


def create_approval_request(request_id: str, action_type: str, params: Dict) -> Path:
    """
    Create an approval request file in Needs_Approval folder.
    
    Args:
        request_id: Unique request identifier
        action_type: Type of action requiring approval
        params: Action parameters
        
    Returns:
        Path to created approval request file
    """
    ensure_directories_exist()
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    filename = f"approval_{request_id}.md"
    filepath = NEEDS_APPROVAL_DIR / filename
    
    # Create sanitized params for display
    safe_params = {k: str(v)[:100] for k, v in params.items()}
    
    content = f"""---
request_id: {request_id}
action_type: {action_type}
status: pending
created_at: {timestamp}
---

# Approval Request

**Request ID:** {request_id}
**Action Type:** {action_type}
**Created:** {timestamp}

## Parameters

```json
{json.dumps(safe_params, indent=2)}
```

## Status

⏳ Pending human approval

---

*To approve, add 'approved_by' and 'approved_at' to frontmatter and change status to 'approved'*
"""
    
    filepath.write_text(content, encoding='utf-8')
    log_action(f"Created approval request: {filename}")
    
    return filepath


# =============================================================================
# ACTION EXECUTION
# =============================================================================

class MCPExecuteError(Exception):
    """Base exception for MCP execution errors."""
    pass


class MCPConnectionError(MCPExecuteError):
    """Connection error with MCP server."""
    pass


class MCPTimeoutError(MCPExecuteError):
    """Timeout error during MCP execution."""
    pass


class ApprovalRequiredError(MCPExecuteError):
    """Approval required but not obtained."""
    pass


class ValidationError(MCPExecuteError):
    """Validation error for action parameters."""
    pass


class UnknownActionError(MCPExecuteError):
    """Unknown action type."""
    pass


def validate_action_params(action_type: str, params: Dict) -> Tuple[bool, str]:
    """
    Validate action parameters.
    
    Args:
        action_type: Type of action
        params: Action parameters
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if action_type == "send_email":
        required = ["to", "subject", "body"]
        for field in required:
            if field not in params:
                return False, f"Missing required field: {field}"
            if not params[field]:
                return False, f"Empty required field: {field}"
        
        # Basic email validation
        if "@" not in str(params.get("to", "")):
            return False, "Invalid email address format"
            
    elif action_type == "post_linkedin":
        if "content" not in params:
            return False, "Missing required field: content"
        if not params["content"]:
            return False, "Empty content field"
            
    else:
        return False, f"Unknown action type: {action_type}"
    
    return True, ""


def execute_gmail_send(params: Dict) -> Dict:
    """
    Execute Gmail send action via MCP server.
    
    Args:
        params: Email parameters (to, subject, body, cc, bcc)
        
    Returns:
        Result dictionary with message_id and status
    """
    # Simulate MCP server call
    # In production, this would call the actual MCP server
    log_action(f"Sending email to: {params.get('to')}")
    
    # Validate parameters
    is_valid, error = validate_action_params("send_email", params)
    if not is_valid:
        raise ValidationError(error)
    
    # Simulate sending (replace with actual MCP call)
    # Example MCP call structure:
    # result = mcp_client.call_tool(
    #     server="gmail-send",
    #     tool="send_email",
    #     params=params,
    #     timeout=TIMEOUT
    # )
    
    # For demonstration, simulate success
    message_id = f"msg_{datetime.now().strftime('%Y%m%d%H%M%S')}_{os.urandom(4).hex()}"
    
    return {
        "message_id": message_id,
        "sent_at": datetime.now().isoformat(),
        "to": params["to"],
        "subject": params["subject"]
    }


def execute_linkedin_post(params: Dict) -> Dict:
    """
    Execute LinkedIn post action via MCP server.
    
    Args:
        params: Post parameters (content, visibility)
        
    Returns:
        Result dictionary with post_id and status
    """
    # Simulate MCP server call
    log_action(f"Posting to LinkedIn (visibility: {params.get('visibility', 'public')})")
    
    # Validate parameters
    is_valid, error = validate_action_params("post_linkedin", params)
    if not is_valid:
        raise ValidationError(error)
    
    # Simulate posting (replace with actual MCP call)
    post_id = f"post_{datetime.now().strftime('%Y%m%d%H%M%S')}_{os.urandom(4).hex()}"
    
    return {
        "post_id": post_id,
        "posted_at": datetime.now().isoformat(),
        "content": params["content"][:50] + "..." if len(params.get("content", "")) > 50 else params.get("content", ""),
        "visibility": params.get("visibility", "public")
    }


def execute_action(action_type: str, params: Dict, timeout: int = TIMEOUT) -> Dict:
    """
    Execute an action via MCP server.
    
    Args:
        action_type: Type of action to execute
        params: Action parameters
        timeout: Timeout in seconds
        
    Returns:
        Result dictionary with action results
        
    Raises:
        UnknownActionError: If action type is not recognized
        ValidationError: If parameters are invalid
        MCPConnectionError: If connection to MCP server fails
        MCPTimeoutError: If action times out
    """
    log_action(f"Executing action: {action_type}")
    
    try:
        if action_type == "send_email":
            result = execute_gmail_send(params)
        elif action_type == "post_linkedin":
            result = execute_linkedin_post(params)
        else:
            raise UnknownActionError(f"Unknown action type: {action_type}")
        
        return {
            "status": ActionStatus.SUCCESS.value,
            "action_type": action_type,
            "result": result,
            "executed_at": datetime.now().isoformat()
        }
        
    except ValidationError as e:
        raise e
    except Exception as e:
        # Wrap other exceptions as MCP errors
        if "connection" in str(e).lower():
            raise MCPConnectionError(str(e))
        elif "timeout" in str(e).lower():
            raise MCPTimeoutError(str(e))
        else:
            raise MCPExecuteError(str(e))


def execute_with_retry(action_type: str, params: Dict, max_retries: int = MAX_RETRIES) -> Dict:
    """
    Execute an action with automatic retry on failure.
    
    Args:
        action_type: Type of action to execute
        params: Action parameters
        max_retries: Maximum number of retry attempts
        
    Returns:
        Result dictionary with action results and retry count
    """
    last_error = None
    
    for attempt in range(max_retries + 1):
        try:
            if attempt > 0:
                delay = RETRY_DELAY * attempt  # Exponential backoff
                log_action(f"Retry attempt {attempt}/{max_retries} for {action_type} (waiting {delay}s)", "RETRY")
                time.sleep(delay)
            
            result = execute_action(action_type, params)
            result["retries"] = attempt
            
            if attempt > 0:
                log_action(f"Action succeeded after {attempt} retry(ies)", "SUCCESS")
            
            return result
            
        except (MCPConnectionError, MCPTimeoutError) as e:
            last_error = str(e)
            log_action(f"Attempt {attempt + 1} failed: {e}", "ERROR")
            continue
            
        except ValidationError as e:
            # Don't retry validation errors
            log_action(f"Validation error (no retry): {e}", "ERROR")
            return {
                "status": ActionStatus.ERROR.value,
                "action_type": action_type,
                "error": str(e),
                "retries": attempt,
                "retryable": False
            }
            
        except UnknownActionError as e:
            # Don't retry unknown actions
            log_action(f"Unknown action (no retry): {e}", "ERROR")
            return {
                "status": ActionStatus.ERROR.value,
                "action_type": action_type,
                "error": str(e),
                "retries": attempt,
                "retryable": False
            }
    
    # All retries exhausted
    log_action(f"All {max_retries} retries exhausted for {action_type}", "ERROR")
    return {
        "status": ActionStatus.ERROR.value,
        "action_type": action_type,
        "error": last_error,
        "retries": max_retries,
        "retryable": True
    }


def execute_with_approval(action_type: str, params: Dict, request_id: Optional[str] = None, 
                          require_approval: bool = True) -> Dict:
    """
    Execute an action with approval check.
    
    Args:
        action_type: Type of action to execute
        params: Action parameters
        request_id: Optional request ID for approval tracking
        require_approval: Whether to require approval
        
    Returns:
        Result dictionary with action results
    """
    # Generate request ID if not provided
    if not request_id:
        request_id = f"req_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Check approval if required
    if require_approval and action_type in ACTIONS_REQUIRING_APPROVAL:
        if not check_approval(action_type, params, request_id):
            # Create approval request
            create_approval_request(request_id, action_type, params)
            log_action(f"Action pending approval: {request_id}", "WARN")
            return {
                "status": ActionStatus.PENDING_APPROVAL.value,
                "action_type": action_type,
                "request_id": request_id,
                "message": "Approval request created. Waiting for human approval."
            }
    
    # Execute action
    log_action(f"Executing {action_type} (request: {request_id})")
    return execute_with_retry(action_type, params)


# =============================================================================
# REQUEST FILE PROCESSING
# =============================================================================

def load_request_file(filepath: Path) -> Optional[Dict]:
    """
    Load and parse a request file.
    
    Args:
        filepath: Path to request file
        
    Returns:
        Parsed request dictionary or None if failed
    """
    try:
        content = filepath.read_text(encoding='utf-8')
        
        # Try JSON format first
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # Try YAML frontmatter + JSON
        frontmatter_match = re.search(r'^---\n(.*?)\n---\n(.*)', content, re.DOTALL)
        if frontmatter_match:
            frontmatter = frontmatter_match.group(1)
            json_part = frontmatter_match.group(2)
            try:
                return json.loads(json_part)
            except json.JSONDecodeError:
                pass
        
        log_action(f"Failed to parse request file: {filepath.name}", "ERROR")
        return None
        
    except Exception as e:
        log_action(f"Error loading request file {filepath.name}: {e}", "ERROR")
        return None


def process_request_file(filepath: Path) -> Dict:
    """
    Process a request file and execute all actions.
    
    Args:
        filepath: Path to request file
        
    Returns:
        Summary of execution results
    """
    log_action(f"Processing request file: {filepath.name}")
    
    request = load_request_file(filepath)
    if not request:
        return {"error": "Failed to load request file", "actions_processed": 0}
    
    request_id = request.get("request_id", f"req_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    actions = request.get("actions", [])
    
    if not actions:
        log_action("No actions found in request file", "WARN")
        return {"error": "No actions in request", "actions_processed": 0}
    
    log_action(f"Request {request_id}: {len(actions)} action(s) to execute")
    
    results = {
        "request_id": request_id,
        "actions_processed": 0,
        "success": 0,
        "pending_approval": 0,
        "errors": 0,
        "action_results": []
    }
    
    for action in actions:
        action_type = action.get("type")
        params = action.get("params", {})
        requires_approval = action.get("requires_approval", True)
        
        if not action_type:
            log_action("Skipping action with no type", "WARN")
            results["errors"] += 1
            continue
        
        result = execute_with_approval(
            action_type=action_type,
            params=params,
            request_id=request_id,
            require_approval=requires_approval
        )
        
        results["action_results"].append(result)
        results["actions_processed"] += 1
        
        status = result.get("status")
        if status == ActionStatus.SUCCESS.value:
            results["success"] += 1
        elif status == ActionStatus.PENDING_APPROVAL.value:
            results["pending_approval"] += 1
        else:
            results["errors"] += 1
    
    log_action(f"Request {request_id} complete: {results['success']} success, "
               f"{results['pending_approval']} pending, {results['errors']} errors")
    
    return results


# =============================================================================
# CLI COMMANDS
# =============================================================================

def cmd_check_approvals():
    """Check and display pending approvals."""
    approval_files = get_approval_files()
    
    if not approval_files:
        print("\nNo pending approval requests.")
        return
    
    print(f"\n{'=' * 50}")
    print("Pending Approval Requests")
    print(f"{'=' * 50}\n")
    
    for filepath in approval_files:
        info = parse_approval_file(filepath)
        if info:
            status = info.get('status', 'unknown')
            request_id = info.get('request_id', filepath.stem)
            action_type = info.get('action_type', 'unknown')
            created = info.get('created_at', 'unknown')
            
            print(f"File: {filepath.name}")
            print(f"  Request ID: {request_id}")
            print(f"  Action: {action_type}")
            print(f"  Status: {status}")
            print(f"  Created: {created}")
            print()


def cmd_execute_action(args):
    """Execute a single action from command line."""
    # Build params from args
    params = {
        "to": args.to,
        "subject": args.subject,
        "body": args.body,
        "content": args.content,
        "visibility": args.visibility
    }
    # Remove None values
    params = {k: v for k, v in params.items() if v is not None}
    
    result = execute_with_approval(
        action_type=args.action,
        params=params,
        request_id=args.request_id,
        require_approval=not args.no_approval
    )
    
    print(f"\n{'=' * 50}")
    print("Execution Result")
    print(f"{'=' * 50}")
    print(json.dumps(result, indent=2))
    
    return 0 if result.get("status") == ActionStatus.SUCCESS.value else 1


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="MCP Executor - Execute external actions via MCP servers"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Request file command
    parser.add_argument(
        "--request",
        type=str,
        help="Path to request JSON file"
    )
    
    # Single action command
    parser.add_argument(
        "--action",
        type=str,
        choices=["send_email", "post_linkedin"],
        help="Action type to execute"
    )
    parser.add_argument("--to", type=str, help="Email recipient")
    parser.add_argument("--subject", type=str, help="Email subject")
    parser.add_argument("--body", type=str, help="Email body")
    parser.add_argument("--content", type=str, help="LinkedIn post content")
    parser.add_argument("--visibility", type=str, default="public", help="LinkedIn visibility")
    parser.add_argument("--request-id", type=str, help="Request ID for approval tracking")
    parser.add_argument(
        "--no-approval",
        action="store_true",
        help="Skip approval check"
    )
    
    # Check approvals command
    parser.add_argument(
        "--check-approvals",
        action="store_true",
        help="Check pending approval requests"
    )
    
    args = parser.parse_args()
    
    ensure_directories_exist()
    
    if args.check_approvals:
        cmd_check_approvals()
        
    elif args.request:
        request_path = Path(args.request)
        if not request_path.exists():
            log_action(f"Request file not found: {args.request}", "ERROR")
            sys.exit(1)
        results = process_request_file(request_path)
        print(f"\n{'=' * 50}")
        print("Execution Summary")
        print(f"{'=' * 50}")
        print(json.dumps(results, indent=2))
        sys.exit(0 if results.get("errors", 0) == 0 else 1)
        
    elif args.action:
        sys.exit(cmd_execute_action(args))
        
    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
