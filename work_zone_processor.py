#!/usr/bin/env python3
"""
Work-Zone Processor - Cloud vs Local Architecture

This script manages the flow of tasks between cloud and local work zones
following the claim-by-move and single-writer rules.

Cloud Responsibilities:
  - Email Triggers
  - Draft replies
  - Draft social posts
  - Write approval files only

Local Responsibilities:
  - Final send/post action
  - WhatsApp sessions
  - Payments
  - Approval decisions
"""

import os
import json
import shutil
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict
import fcntl

# ==================================================
# Configuration
# ==================================================
BASE_DIR = Path(__file__).parent.absolute()

# Work Zone Directories
WORK_ZONES = {
    'cloud': BASE_DIR / 'Work_Zones' / 'cloud',
    'local': BASE_DIR / 'Work_Zones' / 'local',
}

# Task Flow Directories
NEEDS_ACTION = BASE_DIR / 'Needs_Action'
NEEDS_APPROVAL = BASE_DIR / 'Needs_Approval'
APPROVED = BASE_DIR / 'Approved'
IN_PROGRESS = BASE_DIR / 'In_Progress'

# State files
ZONE_STATE_FILE = BASE_DIR / '.work_zone_state.json'
DASHBOARD_FILE = BASE_DIR / 'Dashboard.md'
LOCK_FILE = BASE_DIR / '.work_zone.lock'

# Task categories
CATEGORIES = ['email', 'social', 'general']

# ==================================================
# Data Classes
# ==================================================
@dataclass
class Task:
    id: str
    category: str
    zone: str  # 'cloud' or 'local'
    status: str  # 'pending', 'in_progress', 'awaiting_approval', 'approved', 'completed'
    created_at: str
    updated_at: str
    owner: str  # 'cloud' or 'local'
    file_path: str
    metadata: Dict[str, Any] = None

    def to_dict(self) -> Dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> 'Task':
        return cls(**data)


# ==================================================
# Lock Management (Single-Writer Rule)
# ==================================================
class ZoneLock:
    """File-based lock to enforce single-writer rule per zone."""
    
    def __init__(self, zone: str):
        self.zone = zone
        self.lock_file = LOCK_FILE
        self.fd = None
    
    def __enter__(self):
        self.fd = open(self.lock_file, 'w')
        fcntl.flock(self.fd.fileno(), fcntl.LOCK_EX)
        self.fd.write(f"{self.zone}:{os.getpid()}:{datetime.now().isoformat()}\n")
        self.fd.flush()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        fcntl.flock(self.fd.fileno(), fcntl.LOCK_UN)
        self.fd.close()


# ==================================================
# State Management
# ==================================================
class ZoneState:
    """Manages work zone state with claim-by-move tracking."""
    
    def __init__(self):
        self.state_file = ZONE_STATE_FILE
        self.state = self._load()
    
    def _load(self) -> Dict:
        if self.state_file.exists():
            with open(self.state_file, 'r') as f:
                return json.load(f)
        return {
            'tasks': {},
            'zone_ownership': {},  # task_id -> zone
            'history': []
        }
    
    def _save(self):
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)
    
    def claim_task(self, task_id: str, zone: str, file_path: str) -> bool:
        """
        Claim a task by moving it to zone.
        Implements claim-by-move rule: first zone to move file owns the task.
        """
        if task_id in self.state['zone_ownership']:
            current_owner = self.state['zone_ownership'][task_id]
            if current_owner != zone:
                return False  # Already claimed by other zone
        
        self.state['zone_ownership'][task_id] = zone
        self.state['tasks'][task_id] = {
            'zone': zone,
            'file_path': file_path,
            'claimed_at': datetime.now().isoformat(),
            'status': 'in_progress'
        }
        self.state['history'].append({
            'action': 'claim',
            'task_id': task_id,
            'zone': zone,
            'timestamp': datetime.now().isoformat()
        })
        self._save()
        return True
    
    def release_task(self, task_id: str, new_status: str = 'completed'):
        """Release task after completion."""
        if task_id in self.state['tasks']:
            self.state['tasks'][task_id]['status'] = new_status
            self.state['tasks'][task_id]['released_at'] = datetime.now().isoformat()
        if task_id in self.state['zone_ownership']:
            del self.state['zone_ownership'][task_id]
        self.state['history'].append({
            'action': 'release',
            'task_id': task_id,
            'status': new_status,
            'timestamp': datetime.now().isoformat()
        })
        self._save()
    
    def get_task_owner(self, task_id: str) -> Optional[str]:
        return self.state['zone_ownership'].get(task_id)
    
    def get_zone_tasks(self, zone: str) -> List[Dict]:
        return [
            {'id': tid, **data} 
            for tid, data in self.state['tasks'].items()
            if data.get('zone') == zone and data.get('status') == 'in_progress'
        ]


# ==================================================
# File Operations
# ==================================================
def generate_task_id(content: str = "") -> str:
    """Generate unique task ID based on timestamp and content hash."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    content_hash = hashlib.md5(f"{timestamp}{content}".encode()).hexdigest()[:8]
    return f"task_{timestamp}_{content_hash}"


def move_to_zone(source: Path, zone: str, category: str = None) -> Optional[Task]:
    """
    Move file to work zone. Implements claim-by-move rule.
    """
    if not source.exists():
        return None
    
    zone_dir = WORK_ZONES[zone]
    zone_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate destination path
    task_id = generate_task_id(source.read_text())
    dest = zone_dir / f"{task_id}_{source.name}"
    
    # Claim and move
    state = ZoneState()
    if not state.claim_task(task_id, zone, str(source)):
        return None  # Already claimed
    
    # Move file
    shutil.move(str(source), str(dest))
    
    # Create task record
    task = Task(
        id=task_id,
        category=category or 'general',
        zone=zone,
        status='in_progress',
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat(),
        owner=zone,
        file_path=str(dest)
    )
    
    return task


def move_to_approval(source: Path, category: str = 'general') -> Path:
    """Move completed draft to approval folder."""
    approval_dir = NEEDS_APPROVAL / category
    approval_dir.mkdir(parents=True, exist_ok=True)
    
    dest = approval_dir / source.name
    shutil.move(str(source), str(dest))
    return dest


def move_to_approved(source: Path, category: str = 'general') -> Path:
    """Move approved file to approved folder."""
    approved_dir = APPROVED / category
    approved_dir.mkdir(parents=True, exist_ok=True)
    
    dest = approved_dir / source.name
    shutil.move(str(source), str(dest))
    return dest


# ==================================================
# Cloud Processor
# ==================================================
class CloudProcessor:
    """
    Cloud work zone processor.
    
    Responsibilities:
    - Process email triggers
    - Draft email replies
    - Draft social media posts
    - Create approval request files
    """
    
    def __init__(self):
        self.zone = 'cloud'
        self.state = ZoneState()
    
    def process_needs_action(self, category: str = None):
        """Process items from Needs_Action folder."""
        categories = [category] if category else CATEGORIES
        
        for cat in categories:
            action_dir = NEEDS_ACTION / cat
            if not action_dir.exists():
                continue
            
            for file in action_dir.iterdir():
                if file.is_file() and not file.name.startswith('.'):
                    self._process_file(file, cat)
    
    def _process_file(self, file: Path, category: str):
        """Process a single file based on category."""
        content = file.read_text()
        
        if category == 'email':
            self._process_email(file, content)
        elif category == 'social':
            self._process_social(file, content)
        else:
            self._process_general(file, content)
    
    def _process_email(self, file: Path, content: str):
        """Draft email reply."""
        task = move_to_zone(file, 'cloud', 'email')
        if not task:
            return
        
        # Generate draft reply
        draft = self._generate_email_draft(content)
        draft_file = WORK_ZONES['cloud'] / f"{task.id}_reply_draft.md"
        draft_file.write_text(draft)
        
        # Create approval request
        approval = self._create_approval_request(task.id, 'email', draft)
        move_to_approval(approval, 'email')
    
    def _process_social(self, file: Path, content: str):
        """Draft social media post."""
        task = move_to_zone(file, 'cloud', 'social')
        if not task:
            return
        
        # Generate draft post
        draft = self._generate_social_draft(content)
        draft_file = WORK_ZONES['cloud'] / f"{task.id}_post_draft.md"
        draft_file.write_text(draft)
        
        # Create approval request
        approval = self._create_approval_request(task.id, 'social', draft)
        move_to_approval(approval, 'social')
    
    def _process_general(self, file: Path, content: str):
        """Process general task."""
        task = move_to_zone(file, 'cloud', 'general')
        if not task:
            return
        
        # Create approval request for general tasks
        approval = self._create_approval_request(task.id, 'general', content)
        move_to_approval(approval, 'general')
    
    def _generate_email_draft(self, content: str) -> str:
        """Generate email reply draft."""
        return f"""# Email Draft
Generated: {datetime.now().isoformat()}

## Original Message
{content}

## Draft Reply
[AI-generated reply content here]

---
Status: Awaiting Approval
"""
    
    def _generate_social_draft(self, content: str) -> str:
        """Generate social media post draft."""
        return f"""# Social Media Post Draft
Generated: {datetime.now().isoformat()}

## Topic
{content}

## Draft Post
[AI-generated social media post here]

## Suggested Hashtags
#AI #Automation

---
Status: Awaiting Approval
"""
    
    def _create_approval_request(self, task_id: str, category: str, content: str) -> Path:
        """Create approval request file."""
        approval_file = WORK_ZONES['cloud'] / f"approval_{task_id}.md"
        approval_file.write_text(f"""# Approval Request
Task ID: {task_id}
Category: {category}
Created: {datetime.now().isoformat()}
Zone: cloud

## Content for Approval
{content}

---
Action Required: Local approval needed before proceeding
""")
        return approval_file


# ==================================================
# Local Processor
# ==================================================
class LocalProcessor:
    """
    Local work zone processor.
    
    Responsibilities:
    - Final send/post actions
    - WhatsApp sessions
    - Payment processing
    - Approval decisions
    """
    
    def __init__(self):
        self.zone = 'local'
        self.state = ZoneState()
    
    def process_approvals(self, category: str = None):
        """Process approval requests."""
        categories = [category] if category else CATEGORIES
        
        for cat in categories:
            approval_dir = NEEDS_APPROVAL / cat
            if not approval_dir.exists():
                continue
            
            for file in approval_dir.iterdir():
                if file.is_file() and not file.name.startswith('.') and not file.name.endswith(('.approved', '.rejected')):
                    self._process_approval(file, cat)
    
    def _process_approval(self, file: Path, category: str):
        """Process approval request (requires human decision)."""
        content = file.read_text()
        
        # In real implementation, this would present to user
        # For now, mark as pending local action
        move_to_zone(file, 'local', category)
        
        # Create action file in local work zone
        action_file = WORK_ZONES['local'] / f"action_{file.name}"
        action_file.write_text(f"""# Action Required
Original: {file.name}
Category: {category}
Timestamp: {datetime.now().isoformat()}

## Approval Decision Required
[ ] Approve and Execute
[ ] Reject
[ ] Request Changes

## Content to Review
{content}
""")
    
    def execute_approved(self, file: Path, category: str):
        """Execute approved action (send email, post social, etc.)."""
        if category == 'email':
            self._send_email(file)
        elif category == 'social':
            self._post_social(file)
        elif category == 'payment':
            self._process_payment(file)
        elif category == 'whatsapp':
            self._send_whatsapp(file)
        
        # Move to approved folder
        move_to_approved(file, category)
    
    def _send_email(self, file: Path):
        """Send email (placeholder for actual email sending)."""
        print(f"Sending email: {file.name}")
        # Actual email sending logic here
    
    def _post_social(self, file: Path):
        """Post to social media (placeholder)."""
        print(f"Posting to social: {file.name}")
        # Actual social media posting logic here
    
    def _process_payment(self, file: Path):
        """Process payment (placeholder)."""
        print(f"Processing payment: {file.name}")
        # Actual payment processing logic here
    
    def _send_whatsapp(self, file: Path):
        """Send WhatsApp message (placeholder)."""
        print(f"Sending WhatsApp: {file.name}")
        # Actual WhatsApp sending logic here


# ==================================================
# Dashboard Updates
# ==================================================
def update_dashboard():
    """Update Dashboard.md with current work zone status."""
    state = ZoneState()
    
    cloud_tasks = state.get_zone_tasks('cloud')
    local_tasks = state.get_zone_tasks('local')
    
    dashboard = f"""# Dashboard

## Work Zone Status
| Zone | Active Tasks | Last Update |
|------|-------------|-------------|
| Cloud | {len(cloud_tasks)} | {datetime.now().strftime('%Y-%m-%d %H:%M')} |
| Local | {len(local_tasks)} | {datetime.now().strftime('%Y-%m-%d %H:%M')} |

## Pending Tasks
"""
    
    # Cloud tasks
    if cloud_tasks:
        dashboard += "\n### Cloud (Drafting & Preparation)\n"
        for task in cloud_tasks:
            dashboard += f"- [ ] {task['id']} ({task.get('file_path', 'unknown')})\n"
    
    # Local tasks
    if local_tasks:
        dashboard += "\n### Local (Approval & Execution)\n"
        for task in local_tasks:
            dashboard += f"- [ ] {task['id']} ({task.get('file_path', 'unknown')})\n"
    
    if not cloud_tasks and not local_tasks:
        dashboard += "- [ ] No active tasks\n"
    
    # Recent history
    dashboard += "\n## Recent Activity\n"
    for event in state.state.get('history', [])[-10:]:
        dashboard += f"- {event['timestamp']}: {event['action']} - {event['task_id']} ({event['zone']})\n"
    
    # System notes
    dashboard += f"""
## System Notes
- Cloud: Email triggers, Draft replies, Draft social posts, Approval files
- Local: Final send/post, WhatsApp sessions, Payments, Approvals
- Claim-by-move rule: First zone to move file owns the task
- Single-writer rule: Only one zone writes to a task at a time
"""
    
    DASHBOARD_FILE.write_text(dashboard)


# ==================================================
# Main Entry Point
# ==================================================
def main():
    """Main processor loop."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Work Zone Processor')
    parser.add_argument('--zone', choices=['cloud', 'local', 'both'], default='both',
                        help='Which zone to process')
    parser.add_argument('--category', choices=CATEGORIES, default=None,
                        help='Category to process')
    parser.add_argument('--once', action='store_true',
                        help='Run once and exit')
    
    args = parser.parse_args()
    
    cloud = CloudProcessor() if args.zone in ['cloud', 'both'] else None
    local = LocalProcessor() if args.zone in ['local', 'both'] else None
    
    try:
        while True:
            with ZoneLock('processor'):
                if cloud:
                    cloud.process_needs_action(args.category)
                
                if local:
                    local.process_approvals(args.category)
                
                update_dashboard()
            
            if args.once:
                break
            
            # Sleep between cycles (configurable)
            import time
            time.sleep(30)  # Check every 30 seconds
    
    except KeyboardInterrupt:
        print("\nProcessor stopped.")


if __name__ == '__main__':
    main()
