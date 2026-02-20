#!/usr/bin/env python3
"""
CEO Briefing Skill - Weekly Executive Report Generator

This script generates a weekly CEO briefing report containing:
- Tasks Completed
- Emails Sent
- LinkedIn Posts
- Pending Approvals
- Income/Expense Summary
- System Health

Generates: AI_Employee_vault/Reports/CEO_weekly.md

Usage:
    python Core/ceo_briefing.py              # Generate weekly report
    python Core/ceo_briefing.py --once       # Single execution
    python Core/ceo_briefing.py --preview    # Preview without saving
"""

import os
import sys
import json
import re
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum


# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent.parent
VAULT_DIR = BASE_DIR / "AI_Employee_vault"
REPORTS_DIR = VAULT_DIR / "Reports"
DONE_DIR = BASE_DIR / "Done"
NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
NEEDS_APPROVAL_DIR = BASE_DIR / "Needs_Approval"
LOGS_DIR = BASE_DIR / "Logs"
ACCOUNTING_DIR = VAULT_DIR / "Accounting"

# Output file
CEO_WEEKLY_REPORT = REPORTS_DIR / "CEO_weekly.md"

# Log file
SCHEDULER_LOG = LOGS_DIR / "ai_employee.log"
ACTION_LOG = LOGS_DIR / "action.log"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """Create required directories if they don't exist."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOGGING
# =============================================================================

def log_message(message: str, level: str = "INFO"):
    """
    Log a message to the scheduler log.

    Args:
        message: The message to log
        level: Log level (INFO, ERROR, WARN, SUCCESS)
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}\n"

    try:
        ensure_directories_exist()
        with open(SCHEDULER_LOG, 'a') as f:
            f.write(log_entry)
        print(f"[{level}] {message}")
    except Exception as e:
        print(f"[ERROR] Failed to write to log: {e}")


# =============================================================================
# DATA COLLECTION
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

    frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if frontmatter_match:
        frontmatter_text = frontmatter_match.group(1)
        for line in frontmatter_text.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                frontmatter[key.strip()] = value.strip()

    return frontmatter


def get_week_range() -> Tuple[datetime, datetime]:
    """
    Get the start and end dates of the current week (Monday to Sunday).

    Returns:
        Tuple of (week_start, week_end) datetime objects
    """
    today = datetime.now()
    # Monday is weekday 0
    week_start = today - timedelta(days=today.weekday())
    week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
    week_end = week_start + timedelta(days=7)
    return week_start, week_end


def count_completed_tasks() -> Tuple[int, List[Dict]]:
    """
    Count and list completed tasks from Done folder.

    Returns:
        Tuple of (count, list of task info dicts)
    """
    tasks = []

    if not DONE_DIR.exists():
        return 0, []

    week_start, week_end = get_week_range()

    for filepath in DONE_DIR.glob("*.md"):
        try:
            content = filepath.read_text(encoding='utf-8')
            frontmatter = parse_frontmatter(content)

            # Try to get created_at or use file modification time
            created_str = frontmatter.get('created_at', '')
            if created_str:
                try:
                    created_at = datetime.strptime(created_str, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    created_at = datetime.fromtimestamp(filepath.stat().st_mtime)
            else:
                created_at = datetime.fromtimestamp(filepath.stat().st_mtime)

            # Check if within week range
            if week_start <= created_at <= week_end:
                task_info = {
                    'name': filepath.stem,
                    'type': frontmatter.get('type', 'general'),
                    'priority': frontmatter.get('priority', 'medium'),
                    'created_at': created_at.strftime("%Y-%m-%d %H:%M"),
                    'date': created_at.strftime("%Y-%m-%d %H:%M")  # Add date key for template
                }
                tasks.append(task_info)
        except Exception as e:
            log_message(f"Error reading task file {filepath.name}: {e}", "WARN")

    # Sort by date (newest first)
    tasks.sort(key=lambda x: x['created_at'], reverse=True)

    return len(tasks), tasks


def count_emails_sent() -> Tuple[int, List[Dict]]:
    """
    Count emails sent by checking approval files and action logs.

    Returns:
        Tuple of (count, list of email info dicts)
    """
    emails = []

    # Check approved approval requests
    if NEEDS_APPROVAL_DIR.exists():
        for filepath in NEEDS_APPROVAL_DIR.glob("*.approved"):
            try:
                content = filepath.read_text(encoding='utf-8')
                frontmatter = parse_frontmatter(content)

                if frontmatter.get('action_type') == 'send_email':
                    approved_at = frontmatter.get('approved_at', '')
                    if approved_at:
                        try:
                            approved_date = datetime.strptime(approved_at, "%Y-%m-%d %H:%M:%S")
                        except ValueError:
                            approved_date = datetime.now()
                    else:
                        approved_date = datetime.fromtimestamp(filepath.stat().st_mtime)

                    # Extract email info from content
                    to_match = re.search(r'"to":\s*"([^"]+)"', content)
                    subject_match = re.search(r'"subject":\s*"([^"]+)"', content)

                    email_info = {
                        'to': to_match.group(1) if to_match else 'Unknown',
                        'subject': subject_match.group(1) if subject_match else 'No subject',
                        'date': approved_date.strftime("%Y-%m-%d %H:%M")
                    }
                    emails.append(email_info)
            except Exception as e:
                log_message(f"Error reading approval file {filepath.name}: {e}", "WARN")

    # Also check action log for email sends
    if ACTION_LOG.exists():
        try:
            with open(ACTION_LOG, 'r') as f:
                for line in f:
                    if 'Sending email to:' in line:
                        # Extract timestamp from log
                        ts_match = re.search(r'\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]', line)
                        to_match = re.search(r'Sending email to: (.+)$', line)

                        if ts_match and to_match:
                            email_date = datetime.strptime(ts_match.group(1), "%Y-%m-%d %H:%M:%S")
                            week_start, week_end = get_week_range()

                            if week_start <= email_date <= week_end:
                                email_info = {
                                    'to': to_match.group(1).strip(),
                                    'subject': 'Logged in action.log',
                                    'date': email_date.strftime("%Y-%m-%d %H:%M")
                                }
                                # Avoid duplicates
                                if not any(e['to'] == email_info['to'] and e['date'] == email_info['date'] for e in emails):
                                    emails.append(email_info)
        except Exception as e:
            log_message(f"Error reading action log: {e}", "WARN")

    # Sort by date (newest first)
    emails.sort(key=lambda x: x['date'], reverse=True)

    return len(emails), emails


def count_linkedin_posts() -> Tuple[int, List[Dict]]:
    """
    Count LinkedIn posts by checking approval files and action logs.

    Returns:
        Tuple of (count, list of post info dicts)
    """
    posts = []

    # Check approved approval requests
    if NEEDS_APPROVAL_DIR.exists():
        for filepath in NEEDS_APPROVAL_DIR.glob("*.approved"):
            try:
                content = filepath.read_text(encoding='utf-8')
                frontmatter = parse_frontmatter(content)

                if frontmatter.get('action_type') == 'post_linkedin':
                    approved_at = frontmatter.get('approved_at', '')
                    if approved_at:
                        try:
                            approved_date = datetime.strptime(approved_at, "%Y-%m-%d %H:%M:%S")
                        except ValueError:
                            approved_date = datetime.fromtimestamp(filepath.stat().st_mtime)
                    else:
                        approved_date = datetime.fromtimestamp(filepath.stat().st_mtime)

                        # Extract content preview from content
                    content_match = re.search(r'"content":\s*"([^"]+)"', content)
                    visibility_match = re.search(r'"visibility":\s*"([^"]+)"', content)

                    post_info = {
                        'content': content_match.group(1)[:50] + "..." if content_match and len(content_match.group(1)) > 50 else (content_match.group(1) if content_match else 'No content'),
                        'visibility': visibility_match.group(1) if visibility_match else 'public',
                        'date': approved_date.strftime("%Y-%m-%d %H:%M")
                    }
                    posts.append(post_info)
            except Exception as e:
                log_message(f"Error reading approval file {filepath.name}: {e}", "WARN")

    # Also check action log for LinkedIn posts
    if ACTION_LOG.exists():
        try:
            with open(ACTION_LOG, 'r') as f:
                for line in f:
                    if 'Posting to LinkedIn' in line:
                        ts_match = re.search(r'\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]', line)

                        if ts_match:
                            post_date = datetime.strptime(ts_match.group(1), "%Y-%m-%d %H:%M:%S")
                            week_start, week_end = get_week_range()

                            if week_start <= post_date <= week_end:
                                post_info = {
                                    'content': 'Logged in action.log',
                                    'visibility': 'public',
                                    'date': post_date.strftime("%Y-%m-%d %H:%M")
                                }
                                if not any(p['date'] == post_info['date'] for p in posts):
                                    posts.append(post_info)
        except Exception as e:
            log_message(f"Error reading action log: {e}", "WARN")

    # Sort by date (newest first)
    posts.sort(key=lambda x: x['date'], reverse=True)

    return len(posts), posts


def count_pending_approvals() -> Tuple[int, List[Dict]]:
    """
    Count pending approval requests.

    Returns:
        Tuple of (count, list of approval info dicts)
    """
    approvals = []

    if not NEEDS_APPROVAL_DIR.exists():
        return 0, []

    for filepath in NEEDS_APPROVAL_DIR.glob("*.md"):
        # Skip already processed files
        if any(str(filepath).endswith(ext) for ext in ['.approved', '.rejected', '.timeout']):
            continue

        try:
            content = filepath.read_text(encoding='utf-8')
            frontmatter = parse_frontmatter(content)

            created_at = frontmatter.get('created_at', '')
            if created_at:
                try:
                    created_date = datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    created_date = datetime.fromtimestamp(filepath.stat().st_ctime)
            else:
                created_date = datetime.fromtimestamp(filepath.stat().st_ctime)

            approval_info = {
                'request_id': frontmatter.get('request_id', 'unknown'),
                'action_type': frontmatter.get('action_type', 'unknown'),
                'date': created_date.strftime("%Y-%m-%d %H:%M")
            }
            approvals.append(approval_info)
        except Exception as e:
            log_message(f"Error reading approval file {filepath.name}: {e}", "WARN")

    # Sort by date (oldest first - priority)
    approvals.sort(key=lambda x: x['date'])

    return len(approvals), approvals


def get_accounting_summary() -> Dict[str, Any]:
    """
    Get income/expense summary from accounting files.

    Returns:
        Dictionary with accounting summary
    """
    summary = {
        'total_income': 0.0,
        'total_expense': 0.0,
        'net': 0.0,
        'transaction_count': 0,
        'transactions': []
    }

    if not ACCOUNTING_DIR.exists():
        return summary

    # Read current month accounting file
    current_month_file = ACCOUNTING_DIR / "Current_manth.md"
    if not current_month_file.exists():
        # Try alternate spelling
        current_month_file = ACCOUNTING_DIR / "Current_month.md"

    if current_month_file.exists():
        try:
            content = current_month_file.read_text(encoding='utf-8')

            # Parse transactions table
            table_match = re.search(r'\| Date \| Type \| Amount \| Description \|(.*?)\n##', content, re.DOTALL)
            if table_match:
                table_content = table_match.group(1)
                for line in table_content.strip().split('\n'):
                    if line.strip().startswith('|'):
                        parts = line.split('|')
                        if len(parts) >= 5:
                            date = parts[1].strip()
                            tx_type = parts[2].strip()
                            amount_str = parts[3].strip()
                            description = parts[4].strip()

                            try:
                                amount = float(amount_str)
                                if tx_type.lower() == 'income':
                                    summary['total_income'] += amount
                                elif tx_type.lower() == 'expense':
                                    summary['total_expense'] += amount

                                summary['transaction_count'] += 1
                                summary['transactions'].append({
                                    'date': date,
                                    'type': tx_type,
                                    'amount': amount,
                                    'description': description
                                })
                            except ValueError:
                                pass

            # Also try to extract summary section
            net_match = re.search(r'\*\*Net:\*\*\s*\$?([\d,]+\.?\d*)', content)
            if net_match and summary['net'] == 0:
                summary['net'] = float(net_match.group(1).replace(',', ''))
            else:
                summary['net'] = summary['total_income'] - summary['total_expense']

        except Exception as e:
            log_message(f"Error reading accounting file: {e}", "WARN")

    return summary


def get_system_health() -> Dict[str, Any]:
    """
    Get system health metrics.

    Returns:
        Dictionary with system health metrics
    """
    health = {
        'inbox_count': 0,
        'pending_tasks': 0,
        'completed_tasks': 0,
        'pending_approvals': 0,
        'log_file_size': 0,
        'last_scheduler_run': None,
        'status': 'healthy'
    }

    # Count files in directories
    if BASE_DIR.joinpath('Inbox').exists():
        health['inbox_count'] = len(list(BASE_DIR.joinpath('Inbox').glob('*.md')))

    if NEEDS_ACTION_DIR.exists():
        health['pending_tasks'] = len(list(NEEDS_ACTION_DIR.glob('*.md')))

    if DONE_DIR.exists():
        health['completed_tasks'] = len(list(DONE_DIR.glob('*.md')))

    if NEEDS_APPROVAL_DIR.exists():
        health['pending_approvals'] = len([
            f for f in NEEDS_APPROVAL_DIR.iterdir()
            if f.is_file() and f.suffix.lower() == '.md'
            and not any(str(f).endswith(ext) for ext in ['.approved', '.rejected', '.timeout'])
        ])

    # Check log file
    if SCHEDULER_LOG.exists():
        health['log_file_size'] = SCHEDULER_LOG.stat().st_size

        # Get last scheduler run
        try:
            with open(SCHEDULER_LOG, 'r') as f:
                lines = f.readlines()
                for line in reversed(lines):
                    if 'Scheduler cycle' in line or 'Starting workflow cycle' in line:
                        ts_match = re.search(r'\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]', line)
                        if ts_match:
                            health['last_scheduler_run'] = ts_match.group(1)
                            break
        except Exception:
            pass

    # Determine health status
    issues = []
    if health['pending_approvals'] > 10:
        issues.append("High pending approvals")
    if health['inbox_count'] > 20:
        issues.append("Inbox backlog")
    if health['log_file_size'] > 10 * 1024 * 1024:  # 10MB
        issues.append("Large log file")

    health['issues'] = issues
    health['status'] = 'warning' if issues else 'healthy'

    return health


# =============================================================================
# REPORT GENERATION
# =============================================================================

def generate_ceo_briefing() -> str:
    """
    Generate the CEO weekly briefing report.

    Returns:
        Markdown content for the report
    """
    week_start, week_end = get_week_range()

    # Collect all data
    task_count, tasks = count_completed_tasks()
    email_count, emails = count_emails_sent()
    post_count, posts = count_linkedin_posts()
    approval_count, approvals = count_pending_approvals()
    accounting = get_accounting_summary()
    health = get_system_health()

    # Generate report
    report_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    week_range = f"{week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}"

    report = f"""# CEO Weekly Briefing

**Generated:** {report_date}
**Reporting Period:** {week_range}

---

## 📋 Task Completed

**Total:** {task_count} tasks

"""

    if tasks:
        report += "| Date | Task | Type | Priority |\n"
        report += "|------|------|------|----------|\n"
        for task in tasks:
            report += f"| {task['date']} | {task['name']} | {task['type']} | {task['priority']} |\n"
    else:
        report += "*No tasks completed this week.*\n"

    report += f"""
---

## 📧 Emails Sent

**Total:** {email_count} emails

"""

    if emails:
        report += "| Date | To | Subject |\n"
        report += "|------|-----|---------|\n"
        for email in emails:
            report += f"| {email['date']} | {email['to']} | {email['subject']} |\n"
    else:
        report += "*No emails sent this week.*\n"

    report += f"""
---

## 💼 LinkedIn Posts

**Total:** {post_count} posts

"""

    if posts:
        report += "| Date | Content Preview | Visibility |\n"
        report += "|------|-----------------|------------|\n"
        for post in posts:
            report += f"| {post['date']} | {post['content']} | {post['visibility']} |\n"
    else:
        report += "*No LinkedIn posts this week.*\n"

    report += f"""
---

## ⏳ Pending Approvals

**Total:** {approval_count} approvals required

"""

    if approvals:
        report += "| Request ID | Action Type | Date |\n"
        report += "|------------|-------------|------|\n"
        for approval in approvals:
            report += f"| {approval['request_id']} | {approval['action_type']} | {approval['date']} |\n"
        report += "\n**⚠️ Action Required:** Please review pending approvals in the `Needs_Approval` folder.\n"
    else:
        report += "*No pending approvals.*\n"

    report += f"""
---

## 💰 Income/Expense Summary

**Reporting Period:** Current Month

| Metric | Amount |
|--------|--------|
| **Total Income** | ${accounting['total_income']:,.2f} |
| **Total Expense** | ${accounting['total_expense']:,.2f} |
| **Net** | ${accounting['net']:,.2f} |
| **Transactions** | {accounting['transaction_count']} |

"""

    if accounting['transactions']:
        report += "### Recent Transactions\n\n"
        report += "| Date | Type | Amount | Description |\n"
        report += "|------|------|--------|-------------|\n"
        for tx in accounting['transactions'][-5:]:  # Last 5 transactions
            report += f"| {tx['date']} | {tx['type']} | ${tx['amount']:,.2f} | {tx['description']} |\n"

    report += f"""
---

## 🏥 System Health

**Status:** {'✅ Healthy' if health['status'] == 'healthy' else '⚠️ Warning'}

| Metric | Value |
|--------|-------|
| Inbox Files | {health['inbox_count']} |
| Pending Tasks | {health['pending_tasks']} |
| Completed Tasks | {health['completed_tasks']} |
| Pending Approvals | {health['pending_approvals']} |
| Log File Size | {health['log_file_size'] / 1024:.1f} KB |
| Last Scheduler Run | {health['last_scheduler_run'] or 'Never'} |

"""

    if health.get('issues'):
        report += "### ⚠️ Issues Detected\n\n"
        for issue in health['issues']:
            report += f"- {issue}\n"

    report += f"""
---

## 📊 Weekly Summary

| Category | Count |
|----------|-------|
| Tasks Completed | {task_count} |
| Emails Sent | {email_count} |
| LinkedIn Posts | {post_count} |
| Pending Approvals | {approval_count} |
| Net Income | ${accounting['net']:,.2f} |

---

*Report generated automatically by AI Employee CEO Briefing Skill*
"""

    return report


def save_report(content: str, output_path: Path = CEO_WEEKLY_REPORT) -> Path:
    """
    Save the report to a file.

    Args:
        content: Report content
        output_path: Path to save the report

    Returns:
        Path to saved report
    """
    ensure_directories_exist()
    output_path.write_text(content, encoding='utf-8')
    log_message(f"CEO weekly report saved: {output_path.name}", "SUCCESS")
    return output_path


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="CEO Briefing Skill - Weekly Executive Report Generator"
    )

    parser.add_argument(
        "--once",
        action="store_true",
        help="Run single execution and exit"
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Preview report without saving"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Custom output path for the report"
    )

    args = parser.parse_args()

    ensure_directories_exist()

    log_message("Generating CEO weekly briefing...", "INFO")

    # Generate report
    report_content = generate_ceo_briefing()

    if args.preview:
        print("\n" + "=" * 60)
        print("CEO WEEKLY BRIEFING PREVIEW")
        print("=" * 60 + "\n")
        print(report_content)
        print("\n" + "=" * 60)
    else:
        # Save report
        output_path = Path(args.output) if args.output else CEO_WEEKLY_REPORT
        saved_path = save_report(report_content, output_path)

        print(f"\n{'=' * 60}")
        print("CEO Weekly Briefing Generated")
        print(f"{'=' * 60}")
        print(f"Report saved to: {saved_path}")
        print(f"{'=' * 60}\n")

    log_message("CEO weekly briefing generation complete", "SUCCESS")


if __name__ == "__main__":
    main()
