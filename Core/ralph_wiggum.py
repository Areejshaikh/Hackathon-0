#!/usr/bin/env python3
"""
Ralph Wiggum Autonomous Loop - AI Employee Task Autopilot

"I'm gonna do it! I'm gonna do the thing!"

This script implements an autonomous task execution loop that:
1. Analyzes tasks when they appear
2. Creates Plan.md
3. Executes first step
4. Checks result
5. Continues to next step
6. Repeats until completed
7. Moves task to Done

Safety Features:
- Max 5 iterations per cycle
- Human approval required for risky actions
- Comprehensive logging
- Error recovery integration

Usage:
    python Core/ralph_wiggum.py              # Run autonomous loop
    python Core/ralph_wiggum.py --once       # Single execution cycle
    python Core/ralph_wiggum.py --task FILE  # Process specific task
    python Core/ralph_wiggum.py --status     # Show loop status
"""

import os
import sys
import re
import json
import shutil
import argparse
import fcntl
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
import time


# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent.parent
VAULT_DIR = BASE_DIR / "AI Employee vault"
INBOX_DIR = VAULT_DIR / "Inbox"
NEEDS_ACTION_DIR = VAULT_DIR / "Needs_Action"
DONE_DIR = VAULT_DIR / "Done"
LOGS_DIR = BASE_DIR / "Logs"
CORE_DIR = BASE_DIR / "Core"
NEEDS_APPROVAL_DIR = BASE_DIR / "Needs_Approval"
ERRORS_DIR = VAULT_DIR / "Errors"

# Loop state tracker
LOOP_STATE_FILE = CORE_DIR / ".ralph_loop_state.json"

# Max iterations per task
MAX_ITERATIONS = 5

# Log files
ACTION_LOG = LOGS_DIR / "action.log"
RALPH_LOG = LOGS_DIR / "ralph_wiggum.log"

# Lock file
LOCK_FILE = LOGS_DIR / ".ralph_wiggum.lock"

# Risky action keywords that require approval
RISKY_KEYWORDS = [
    'delete', 'remove', 'drop', 'destroy', 'erase', 'wipe',
    'format', 'reset', 'overwrite', 'replace', 'modify config',
    'sudo', 'admin', 'permission', 'credential', 'password',
    'api key', 'secret', 'token', 'private', 'encrypt', 'decrypt'
]

# File patterns that require approval
RISKY_PATTERNS = [
    r'\.env$', r'\.key$', r'\.pem$', r'\.crt$',
    r'password', r'secret', r'credential', r'config.*\.json$'
]


# =============================================================================
# ENUMS
# =============================================================================

class LoopStatus(Enum):
    IDLE = "idle"
    ANALYZING = "analyzing"
    PLANNING = "planning"
    EXECUTING = "executing"
    CHECKING = "checking"
    COMPLETED = "completed"
    WAITING_APPROVAL = "waiting_approval"
    ERROR = "error"
    MAX_ITERATIONS = "max_iterations"


class TaskPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """Create required directories if they don't exist."""
    for directory in [INBOX_DIR, NEEDS_ACTION_DIR, DONE_DIR, LOGS_DIR, 
                      CORE_DIR, NEEDS_APPROVAL_DIR, ERRORS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOCK FILE MANAGEMENT
# =============================================================================

def acquire_lock() -> Optional[int]:
    """Acquire lock to prevent duplicate instances."""
    try:
        ensure_directories_exist()
        lock_fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_RDWR)
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.write(lock_fd, f"{os.getpid()}\n{datetime.now().isoformat()}".encode())
        return lock_fd
    except (OSError, BlockingIOError):
        return None


def release_lock(lock_fd: int):
    """Release the lock file."""
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()
    except Exception:
        pass


# =============================================================================
# LOGGING
# =============================================================================

def log_action(message: str, level: str = "INFO"):
    """Log an action to both action.log and ralph_wiggum.log."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}\n"
    
    try:
        # Write to action log
        with open(ACTION_LOG, 'a') as f:
            f.write(log_entry)
        
        # Write to Ralph log
        with open(RALPH_LOG, 'a') as f:
            f.write(log_entry)
        
        print(f"[{level}] {message}")
    except Exception as e:
        print(f"[ERROR] Failed to write to log: {e}")


def log_loop(message: str, level: str = "INFO"):
    """Log specifically to Ralph Wiggum log."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [RALPH] [{level}] {message}\n"
    
    try:
        with open(RALPH_LOG, 'a') as f:
            f.write(log_entry)
        print(f"[RALPH] [{level}] {message}")
    except Exception as e:
        print(f"[ERROR] Failed to write to Ralph log: {e}")


# =============================================================================
# STATE MANAGEMENT
# =============================================================================

def load_loop_state() -> Dict:
    """Load the loop state from file."""
    try:
        if not LOOP_STATE_FILE.exists():
            return {}
        with open(LOOP_STATE_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        log_loop(f"Failed to load loop state: {e}", "ERROR")
        return {}


def save_loop_state(state: Dict):
    """Save the loop state to file."""
    try:
        ensure_directories_exist()
        with open(LOOP_STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2, default=str)
    except Exception as e:
        log_loop(f"Failed to save loop state: {e}", "ERROR")


def get_task_state(task_name: str) -> Dict:
    """Get state for a specific task."""
    state = load_loop_state()
    return state.get(task_name, {
        'status': LoopStatus.IDLE.value,
        'iteration': 0,
        'steps_completed': [],
        'steps_remaining': [],
        'created_at': None,
        'updated_at': None,
        'approval_pending': False
    })


def update_task_state(task_name: str, updates: Dict):
    """Update state for a specific task."""
    state = load_loop_state()
    
    if task_name not in state:
        state[task_name] = {
            'status': LoopStatus.IDLE.value,
            'iteration': 0,
            'steps_completed': [],
            'steps_remaining': [],
            'created_at': datetime.now().isoformat(),
            'updated_at': None,
            'approval_pending': False
        }
    
    state[task_name].update(updates)
    state[task_name]['updated_at'] = datetime.now().isoformat()
    
    save_loop_state(state)


def clear_task_state(task_name: str):
    """Clear state for a completed task."""
    state = load_loop_state()
    if task_name in state:
        del state[task_name]
        save_loop_state(state)


# =============================================================================
# CONTENT ANALYSIS
# =============================================================================

def extract_title(content: str, filename: str) -> str:
    """Extract title from content or use filename."""
    h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if h1_match:
        return h1_match.group(1).strip()
    
    name = Path(filename).stem
    return name.replace('_', ' ').replace('-', ' ').title()


def detect_priority(content: str) -> TaskPriority:
    """Detect priority level from content."""
    content_lower = content.lower()
    
    if any(kw in content_lower for kw in ['critical', 'emergency', 'asap']):
        return TaskPriority.CRITICAL
    if any(kw in content_lower for kw in ['urgent', 'high priority', 'must do']):
        return TaskPriority.HIGH
    if any(kw in content_lower for kw in ['low priority', 'optional', 'when possible']):
        return TaskPriority.LOW
    
    return TaskPriority.MEDIUM


def extract_steps(content: str) -> List[str]:
    """Extract executable steps from content."""
    steps = []
    
    # Find checkbox items
    for match in re.finditer(r'-\s*\[.\]\s*(.+)$', content, re.MULTILINE):
        steps.append(match.group(1).strip())
    
    # Find numbered list items
    for match in re.finditer(r'^\d+\.\s+(.+)$', content, re.MULTILINE):
        task = match.group(1).strip()
        if task not in steps:
            steps.append(task)
    
    # Find action-oriented lines
    action_verbs = ['create', 'update', 'fix', 'implement', 'review', 
                    'check', 'verify', 'test', 'deploy', 'document',
                    'read', 'write', 'move', 'copy', 'analyze', 'generate']
    
    for line in content.split('\n'):
        line = line.strip()
        if line and not line.startswith('#') and not line.startswith('-'):
            for verb in action_verbs:
                if line.lower().startswith(verb):
                    if line not in steps and len(line) < 200:
                        steps.append(line)
                    break
    
    return steps[:10]  # Limit to 10 steps


def is_risky_action(content: str, filename: str) -> Tuple[bool, List[str]]:
    """
    Check if the task contains risky actions requiring approval.
    
    Returns:
        Tuple of (is_risky, list of risk reasons)
    """
    risks = []
    content_lower = content.lower()
    filename_lower = filename.lower()
    
    # Check for risky keywords
    for keyword in RISKY_KEYWORDS:
        if keyword in content_lower:
            risks.append(f"Contains risky keyword: {keyword}")
    
    # Check for risky file patterns
    for pattern in RISKY_PATTERNS:
        if re.search(pattern, filename_lower, re.IGNORECASE):
            risks.append(f"Risky filename pattern: {pattern}")
        if re.search(pattern, content_lower, re.IGNORECASE):
            risks.append(f"Risky content pattern: {pattern}")
    
    # Check for destructive operations
    destructive_patterns = [
        r'delete\s+\w+', r'remove\s+\w+', r'drop\s+table',
        r'rm\s+-rf', r'del\s+/.*', r'format\s+\w+'
    ]
    
    for pattern in destructive_patterns:
        if re.search(pattern, content_lower):
            risks.append(f"Destructive operation detected: {pattern}")
    
    return len(risks) > 0, risks


# =============================================================================
# PLAN GENERATION
# =============================================================================

def generate_plan(task_name: str, content: str, steps: List[str], 
                  priority: TaskPriority) -> str:
    """Generate a structured plan for the task."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    steps_text = ""
    for i, step in enumerate(steps, 1):
        steps_text += f"{i}. {step}\n"
    
    if not steps:
        steps_text = "1. Review task content\n2. Identify required actions\n3. Execute tasks\n"
        steps = ["Review task content", "Identify required actions", "Execute tasks"]
    
    plan = f"""---
type: ralph_wiggum_plan
status: in_progress
created_at: {timestamp}
source_task: {task_name}
priority: {priority.value}
loop_version: 1.0
---

# Ralph Wiggum Autonomous Plan: {task_name}

**Generated:** {timestamp}
**Priority:** {priority.value.upper()}
**Max Iterations:** {MAX_ITERATIONS}

---

## "I'm Gonna Do The Thing!"

This plan is being executed autonomously by the Ralph Wiggum Loop.

## Steps

{steps_text}
## Execution State

- **Current Iteration:** 0/{MAX_ITERATIONS}
- **Status:** Starting autonomous execution
- **Approval Required:** Pending risk assessment

---

*Plan generated by Ralph Wiggum Autonomous Loop*
"""
    
    return plan, steps


# =============================================================================
# APPROVAL SYSTEM
# =============================================================================

def create_approval_request(task_name: str, steps: List[str], 
                            risks: List[str]) -> Path:
    """Create an approval request for risky tasks."""
    ensure_directories_exist()
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    request_id = f"ralph_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    filename = f"approval_{request_id}.md"
    filepath = NEEDS_APPROVAL_DIR / filename
    
    content = f"""---
request_id: {request_id}
action_type: ralph_wiggum_autonomous
status: pending
created_at: {timestamp}
task_name: {task_name}
---

# Ralph Wiggum Approval Request

**Task:** {task_name}
**Request ID:** {request_id}
**Created:** {timestamp}

## Risk Assessment

The following risks were detected:

"""
    
    for risk in risks:
        content += f"- ⚠️ {risk}\n"
    
    content += f"""
## Proposed Steps

"""
    for i, step in enumerate(steps[:5], 1):
        content += f"{i}. {step}\n"
    
    content += f"""
## Action Required

Please review the risks and approve or reject this autonomous execution.

---

*To approve: Change status to 'approved' and add 'approved_by' field*
*To reject: Change status to 'rejected' and add 'rejection_reason' field*
"""
    
    filepath.write_text(content, encoding='utf-8')
    log_loop(f"Created approval request: {filename}", "WARN")
    
    return filepath


def check_approval(task_name: str) -> Tuple[bool, Optional[str]]:
    """
    Check if a task has approval.
    
    Returns:
        Tuple of (has_approval, decision)
    """
    if not NEEDS_APPROVAL_DIR.exists():
        return True, None  # No approval system, assume approved
    
    for filepath in NEEDS_APPROVAL_DIR.glob("*.md"):
        content = filepath.read_text(encoding='utf-8')
        
        if task_name not in content:
            continue
        
        # Check for approval
        if 'status: approved' in content.lower():
            return True, 'approved'
        if 'status: rejected' in content.lower():
            return False, 'rejected'
    
    return False, None  # Pending


# =============================================================================
# STEP EXECUTION
# =============================================================================

def execute_step(step: str, task_name: str) -> Dict:
    """
    Execute a single step autonomously.
    
    This is a simulated execution. In production, this would
    integrate with actual task execution systems.
    """
    log_loop(f"Executing step: {step}", "INFO")
    
    result = {
        'step': step,
        'status': 'completed',
        'timestamp': datetime.now().isoformat(),
        'output': None,
        'error': None
    }
    
    try:
        # Simulate step execution
        # In production, this would parse the step and execute appropriate actions
        
        step_lower = step.lower()
        
        if 'create' in step_lower or 'write' in step_lower:
            result['output'] = f"Created/wrote content for: {step}"
        elif 'read' in step_lower or 'review' in step_lower:
            result['output'] = f"Reviewed: {step}"
        elif 'move' in step_lower:
            result['output'] = f"Moved content for: {step}"
        elif 'check' in step_lower or 'verify' in step_lower:
            result['output'] = f"Verified: {step}"
        elif 'delete' in step_lower or 'remove' in step_lower:
            # Risky operation - log but don't execute without approval
            result['status'] = 'pending_approval'
            result['output'] = f"Risky operation requires approval: {step}"
        else:
            result['output'] = f"Executed: {step}"
        
        log_loop(f"Step completed: {step}", "SUCCESS")
        
    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)
        log_loop(f"Step failed: {step} - {e}", "ERROR")
    
    return result


def check_step_result(result: Dict) -> bool:
    """Check if a step was successful."""
    return result.get('status') in ['completed', 'success']


# =============================================================================
# TASK COMPLETION
# =============================================================================

def move_task_to_done(task_name: str, source_dir: Path = NEEDS_ACTION_DIR) -> Optional[Path]:
    """Move a completed task to the Done folder."""
    try:
        DONE_DIR.mkdir(parents=True, exist_ok=True)
        
        # Find the task file
        task_file = source_dir / task_name
        if not task_file.exists():
            # Try with .md extension
            task_file = source_dir / f"{task_name}.md"
        
        if not task_file.exists():
            log_loop(f"Task file not found: {task_name}", "ERROR")
            return None
        
        # Update task status to completed
        content = task_file.read_text(encoding='utf-8')
        
        # Update frontmatter status
        if 'status:' in content:
            content = re.sub(r'status:\s*\w+', 'status: completed', content)
        else:
            # Add status to frontmatter
            content = re.sub(r'^(---\n)', f'\\1status: completed\n', content)
        
        # Add completion timestamp
        completion_note = f"\n\n---\n\n## Completed\n\n**Completed by Ralph Wiggum Loop:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        content += completion_note
        
        task_file.write_text(content, encoding='utf-8')
        
        # Move to Done
        dest_path = DONE_DIR / task_file.name
        if dest_path.exists():
            base = dest_path.stem
            suffix = dest_path.suffix
            counter = 1
            while dest_path.exists():
                dest_path = DONE_DIR / f"{base}_{counter}{suffix}"
                counter += 1
        
        shutil.move(str(task_file), str(dest_path))
        log_loop(f"Moved task to Done: {dest_path.name}", "SUCCESS")
        
        return dest_path
        
    except Exception as e:
        log_loop(f"Failed to move task to Done: {e}", "ERROR")
        return None


# =============================================================================
# RALPH WIGGUM LOOP
# =============================================================================

def run_autonomous_loop(task_name: str, task_content: str) -> Dict:
    """
    Run the Ralph Wiggum Autonomous Loop for a single task.
    
    "I'm gonna do it! I'm gonna do the thing!"
    """
    log_loop(f"🦷 Starting Ralph Wiggum Loop for: {task_name}")
    
    result = {
        'task': task_name,
        'status': LoopStatus.IDLE.value,
        'iterations': 0,
        'steps_completed': 0,
        'steps_failed': 0,
        'approval_required': False,
        'completion_time': None
    }
    
    try:
        # Step 1: Analyze task
        log_loop("📊 Step 1: Analyzing task...")
        update_task_state(task_name, {'status': LoopStatus.ANALYZING.value})
        
        priority = detect_priority(task_content)
        steps = extract_steps(task_content)
        is_risky, risks = is_risky_action(task_content, task_name)
        
        result['priority'] = priority.value
        result['steps'] = steps
        result['risks'] = risks
        
        log_loop(f"Analysis complete: {len(steps)} steps, priority={priority.value}, risky={is_risky}")
        
        # Step 2: Check if approval needed
        if is_risky:
            log_loop("⚠️ Risky task detected - requesting approval...", "WARN")
            result['approval_required'] = True
            
            create_approval_request(task_name, steps, risks)
            update_task_state(task_name, {
                'status': LoopStatus.WAITING_APPROVAL.value,
                'approval_pending': True,
                'risks': risks
            })
            
            # Check for existing approval
            has_approval, decision = check_approval(task_name)
            
            if not has_approval:
                log_loop("⏳ Waiting for human approval...", "WARN")
                result['status'] = LoopStatus.WAITING_APPROVAL.value
                return result
            
            if decision == 'rejected':
                log_loop("❌ Task rejected by human", "WARN")
                result['status'] = LoopStatus.ERROR.value
                result['error'] = 'Task rejected by human approval'
                return result
            
            log_loop("✅ Approval granted - proceeding with execution")
        
        # Step 3: Generate plan
        log_loop("📝 Step 2: Creating plan...")
        update_task_state(task_name, {'status': LoopStatus.PLANNING.value})
        
        plan_content, steps = generate_plan(task_name, task_content, steps, priority)
        
        # Save plan to Needs_Action
        plan_filename = f"ralph_plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{Path(task_name).stem}.md"
        plan_path = NEEDS_ACTION_DIR / plan_filename
        plan_path.write_text(plan_content, encoding='utf-8')
        
        log_loop(f"Plan created: {plan_filename}")
        
        # Step 4-6: Execute loop
        log_loop(f"🔄 Step 3-6: Starting execution loop (max {MAX_ITERATIONS} iterations)")
        update_task_state(task_name, {
            'status': LoopStatus.EXECUTING.value,
            'steps_remaining': steps,
            'steps_completed': []
        })
        
        iteration = 0
        completed_steps = []
        failed_steps = []
        
        while steps and iteration < MAX_ITERATIONS:
            iteration += 1
            log_loop(f"🔁 Iteration {iteration}/{MAX_ITERATIONS}")
            
            # Get next step
            current_step = steps.pop(0)
            
            # Execute step
            update_task_state(task_name, {'status': LoopStatus.EXECUTING.value})
            step_result = execute_step(current_step, task_name)
            
            # Check result
            update_task_state(task_name, {'status': LoopStatus.CHECKING.value})
            
            if check_step_result(step_result):
                completed_steps.append(current_step)
                log_loop(f"✅ Step completed: {current_step}", "SUCCESS")
            else:
                failed_steps.append(current_step)
                log_loop(f"❌ Step failed: {current_step}", "ERROR")
                
                # Check if we should continue
                if step_result.get('status') == 'pending_approval':
                    log_loop("⏸️ Pausing for approval", "WARN")
                    steps.insert(0, current_step)  # Put step back
                    break
            
            # Update state
            update_task_state(task_name, {
                'iteration': iteration,
                'steps_completed': completed_steps,
                'steps_remaining': steps
            })
        
        result['iterations'] = iteration
        result['steps_completed'] = len(completed_steps)
        result['steps_failed'] = len(failed_steps)
        
        # Step 7: Check completion
        if not steps and not failed_steps:
            log_loop("🎉 All steps completed!", "SUCCESS")
            result['status'] = LoopStatus.COMPLETED.value
            
            # Move to Done
            move_task_to_done(task_name)
            clear_task_state(task_name)
            
            result['completion_time'] = datetime.now().isoformat()
            
        elif iteration >= MAX_ITERATIONS and steps:
            log_loop(f"⚠️ Max iterations ({MAX_ITERATIONS}) reached", "WARN")
            result['status'] = LoopStatus.MAX_ITERATIONS.value
            result['remaining_steps'] = steps
            
        elif failed_steps:
            log_loop(f"⚠️ {len(failed_steps)} steps failed", "WARN")
            result['status'] = LoopStatus.ERROR.value
            result['failed_steps'] = failed_steps
        
        log_loop(f"📊 Loop finished: {result['steps_completed']} completed, {result['steps_failed']} failed")
        
    except Exception as e:
        log_loop(f"💥 Loop error: {e}", "CRITICAL")
        result['status'] = LoopStatus.ERROR.value
        result['error'] = str(e)
        update_task_state(task_name, {'status': LoopStatus.ERROR.value, 'error': str(e)})
    
    return result


# =============================================================================
# TASK PROCESSING
# =============================================================================

def get_pending_tasks() -> List[Path]:
    """Get all pending task files in Needs_Action."""
    if not NEEDS_ACTION_DIR.exists():
        return []
    
    pending = []
    for filepath in NEEDS_ACTION_DIR.glob("*.md"):
        # Skip plan files
        if 'ralph_plan' in filepath.name or filepath.name.startswith('plan_'):
            continue
        
        # Skip already completed
        content = filepath.read_text(encoding='utf-8')
        if 'status: completed' in content.lower():
            continue
        
        # Check if already being processed
        state = get_task_state(filepath.name)
        if state.get('status') == LoopStatus.COMPLETED.value:
            continue
        
        pending.append(filepath)
    
    return pending


def process_task(filepath: Path) -> Dict:
    """Process a single task through the Ralph Wiggum Loop."""
    task_name = filepath.name
    content = filepath.read_text(encoding='utf-8')
    
    log_loop(f"📋 Processing task: {task_name}")
    
    return run_autonomous_loop(task_name, content)


def run_loop_cycle() -> Dict:
    """Run one cycle of the Ralph Wiggum Loop."""
    log_loop("🦷 Starting Ralph Wiggum Loop cycle")
    
    results = {
        'timestamp': datetime.now().isoformat(),
        'tasks_processed': 0,
        'tasks_completed': 0,
        'tasks_pending_approval': 0,
        'tasks_error': 0,
        'details': []
    }
    
    pending_tasks = get_pending_tasks()
    
    if not pending_tasks:
        log_loop("No pending tasks found")
        return results
    
    log_loop(f"Found {len(pending_tasks)} pending task(s)")
    
    for task_path in pending_tasks:
        result = process_task(task_path)
        results['details'].append(result)
        results['tasks_processed'] += 1
        
        status = result.get('status')
        if status == LoopStatus.COMPLETED.value:
            results['tasks_completed'] += 1
        elif status == LoopStatus.WAITING_APPROVAL.value:
            results['tasks_pending_approval'] += 1
        else:
            results['tasks_error'] += 1
    
    log_loop(f"Cycle complete: {results['tasks_completed']} completed, "
             f"{results['tasks_pending_approval']} pending approval, "
             f"{results['tasks_error']} errors")
    
    return results


# =============================================================================
# STATUS AND REPORTING
# =============================================================================

def get_loop_status() -> Dict:
    """Get current loop status."""
    state = load_loop_state()
    pending_tasks = get_pending_tasks()
    
    active_tasks = [
        name for name, info in state.items()
        if info.get('status') not in [LoopStatus.COMPLETED.value, LoopStatus.IDLE.value]
    ]
    
    return {
        'active_tasks': len(active_tasks),
        'pending_tasks': len(pending_tasks),
        'task_states': state,
        'loop_version': '1.0',
        'max_iterations': MAX_ITERATIONS
    }


def print_status():
    """Print formatted status to console."""
    status = get_loop_status()
    
    print("\n" + "=" * 60)
    print("🦷 Ralph Wiggum Autonomous Loop Status")
    print("=" * 60)
    print(f"Active Tasks:        {status['active_tasks']}")
    print(f"Pending Tasks:       {status['pending_tasks']}")
    print(f"Max Iterations:      {status['max_iterations']}")
    print(f"Loop Version:        {status['loop_version']}")
    
    if status['task_states']:
        print("\nTask States:")
        for task_name, info in status['task_states'].items():
            status_icon = {
                LoopStatus.COMPLETED.value: '✅',
                LoopStatus.EXECUTING.value: '🔄',
                LoopStatus.WAITING_APPROVAL.value: '⏳',
                LoopStatus.ERROR.value: '❌',
            }.get(info.get('status', ''), '⏸️')
            
            print(f"  {status_icon} {task_name}: {info.get('status', 'unknown')} "
                  f"(iteration {info.get('iteration', 0)}/{MAX_ITERATIONS})")
    
    print("=" * 60 + "\n")


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Ralph Wiggum Autonomous Loop - AI Employee Task Autopilot"
    )
    
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run single cycle and exit"
    )
    parser.add_argument(
        "--task",
        type=str,
        help="Process specific task file"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show loop status"
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run in continuous monitoring mode"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Check interval in seconds (default: 60)"
    )
    
    args = parser.parse_args()
    
    ensure_directories_exist()
    
    if args.status:
        print_status()
        sys.exit(0)
    
    if args.task:
        # Process specific task
        task_path = NEEDS_ACTION_DIR / args.task
        if not task_path.exists():
            print(f"[ERROR] Task not found: {task_path}")
            sys.exit(1)
        
        result = process_task(task_path)
        print(f"\n{'=' * 60}")
        print("Ralph Wiggum Loop Result")
        print(f"{'=' * 60}")
        print(json.dumps(result, indent=2, default=str))
        sys.exit(0 if result['status'] == LoopStatus.COMPLETED.value else 1)
    
    if args.once:
        # Single cycle
        log_loop("Single execution mode")
        results = run_loop_cycle()
        
        print(f"\n{'=' * 60}")
        print("Ralph Wiggum Loop Cycle Results")
        print(f"{'=' * 60}")
        print(f"Tasks Processed:     {results['tasks_processed']}")
        print(f"Tasks Completed:     {results['tasks_completed']}")
        print(f"Pending Approval:    {results['tasks_pending_approval']}")
        print(f"Tasks with Errors:   {results['tasks_error']}")
        print(f"{'=' * 60}\n")
        
        sys.exit(0 if results['tasks_error'] == 0 else 1)
    
    if args.continuous:
        # Continuous mode
        lock_fd = acquire_lock()
        if lock_fd is None:
            print("[ERROR] Another instance is already running")
            sys.exit(1)
        
        try:
            log_loop(f"Starting continuous mode (interval: {args.interval}s)")
            print(f"[INFO] Ralph Wiggum Loop started (interval: {args.interval}s)")
            print("[INFO] Press Ctrl+C to stop\n")
            
            while True:
                run_loop_cycle()
                time.sleep(args.interval)
                
        except KeyboardInterrupt:
            log_loop("Stopped by user")
            print("\n[INFO] Ralph Wiggum Loop stopped by user")
        finally:
            release_lock(lock_fd)
        
        sys.exit(0)
    
    # Default: single cycle
    results = run_loop_cycle()
    print(f"\n[COMPLETE] Processed: {results['tasks_processed']}, "
          f"Completed: {results['tasks_completed']}, "
          f"Errors: {results['tasks_error']}")


if __name__ == "__main__":
    main()
