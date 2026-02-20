#!/usr/bin/env python3
"""
CEO Weekly Briefing Generator

Generates automated weekly CEO briefing every Sunday with:
- Completed tasks from /Done folder
- Revenue data from accounting
- Pending approvals
- Issues/flags

Output: /Vault/Briefings/YYYY-MM-DD_CEO_Briefing.md
"""

import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

# Base directory
BASE_DIR = Path(__file__).parent.absolute()

# Directories
DONE_DIR = BASE_DIR / "Done"
NEEDS_APPROVAL_DIR = BASE_DIR / "Needs_Approval"
INBOX_DIR = BASE_DIR / "Inbox"
LOGS_DIR = BASE_DIR / "Logs"
VAULT_DIR = BASE_DIR / "Vault"
BRIEFINGS_DIR = VAULT_DIR / "Briefings"
ACCOUNTING_DIR = BASE_DIR / "AI_Employee_vault" / "Accounting"

# Odoo MCP server for accounting data
ODOO_MCP_SERVER = BASE_DIR / "mcp" / "odoo_mcp" / "server.py"


@dataclass
class BriefingData:
    """Structure for briefing data."""
    week_start: str
    week_end: str
    generated_at: str
    
    # Completed tasks
    completed_tasks: List[Dict[str, Any]]
    total_completed: int
    
    # Financial
    revenue: float
    expenses: float
    net: float
    transactions: List[Dict[str, Any]]
    
    # Pending
    pending_approvals: List[Dict[str, Any]]
    total_pending: int
    
    # Issues
    issues: List[str]
    flags: List[str]
    
    # Summary stats
    stats: Dict[str, Any]


class CEOBriefingGenerator:
    """Generates weekly CEO briefing reports."""
    
    def __init__(self):
        self.briefing_date = datetime.now()
        self.week_end = self.briefing_date
        self.week_start = self.briefing_date - timedelta(days=7)
    
    def generate_briefing(self, weeks_back: int = 1) -> BriefingData:
        """Generate complete briefing data."""
        self.week_start = self.briefing_date - timedelta(weeks=weeks_back)
        
        return BriefingData(
            week_start=self.week_start.strftime("%Y-%m-%d"),
            week_end=self.week_end.strftime("%Y-%m-%d"),
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            completed_tasks=self._get_completed_tasks(),
            total_completed=0,  # Set after getting tasks
            revenue=self._get_revenue(),
            expenses=self._get_expenses(),
            net=0.0,  # Calculated
            transactions=self._get_transactions(),
            pending_approvals=self._get_pending_approvals(),
            total_pending=0,  # Set after getting approvals
            issues=self._identify_issues(),
            flags=self._identify_flags(),
            stats={}
        )
    
    def _get_completed_tasks(self) -> List[Dict[str, Any]]:
        """Read completed tasks from /Done folder."""
        tasks = []
        
        if not DONE_DIR.exists():
            return tasks
        
        for file in DONE_DIR.iterdir():
            if file.is_file() and file.suffix in ['.md', '.txt']:
                # Parse task from filename
                task_info = self._parse_task_filename(file.name)
                task_info['file'] = str(file)
                task_info['content'] = self._extract_task_summary(file)
                
                # Check if within date range
                if task_info.get('date'):
                    task_date = datetime.strptime(task_info['date'], "%Y%m%d")
                    if self.week_start <= task_date <= self.week_end:
                        tasks.append(task_info)
                else:
                    tasks.append(task_info)
        
        # Sort by date (newest first)
        tasks.sort(key=lambda x: x.get('date', ''), reverse=True)
        return tasks
    
    def _parse_task_filename(self, filename: str) -> Dict[str, str]:
        """Parse task metadata from filename."""
        # Expected format: task_YYYYMMDD_HHMMSS_description.md
        parts = filename.replace('.md', '').replace('.txt', '').split('_')
        
        info = {
            'id': filename,
            'date': None,
            'time': None,
            'description': filename,
            'category': 'general'
        }
        
        if len(parts) >= 4 and parts[0] == 'task':
            info['date'] = parts[1]
            info['time'] = parts[2]
            info['description'] = '_'.join(parts[3:])
            
            # Infer category from description
            desc_lower = info['description'].lower()
            if 'email' in desc_lower:
                info['category'] = 'email'
            elif 'social' in desc_lower or 'post' in desc_lower:
                info['category'] = 'social'
            elif 'approval' in desc_lower:
                info['category'] = 'approval'
            elif 'payment' in desc_lower or 'invoice' in desc_lower:
                info['category'] = 'finance'
        
        return info
    
    def _extract_task_summary(self, file: Path) -> str:
        """Extract brief summary from task file content."""
        try:
            content = file.read_text(encoding='utf-8')
            lines = content.strip().split('\n')
            
            # Get first non-empty line or first 100 chars
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):
                    return line[:200]
            
            return content[:200] if content else "No content"
        except Exception:
            return "Could not read file"
    
    def _get_revenue(self) -> float:
        """Get revenue from accounting data."""
        transactions = self._get_transactions()
        return sum(t.get('amount', 0) for t in transactions if t.get('type') == 'income')
    
    def _get_expenses(self) -> float:
        """Get expenses from accounting data."""
        transactions = self._get_transactions()
        return sum(t.get('amount', 0) for t in transactions if t.get('type') == 'expense')
    
    def _get_transactions(self) -> List[Dict[str, Any]]:
        """Read transactions from accounting files."""
        transactions = []
        
        # Try to read from Current_month.md
        current_month_file = ACCOUNTING_DIR / "Current_manth.md"
        if current_month_file.exists():
            transactions.extend(self._parse_accounting_file(current_month_file))
        
        # Also check for other accounting files
        if ACCOUNTING_DIR.exists():
            for file in ACCOUNTING_DIR.glob("*.md"):
                if file != current_month_file:
                    transactions.extend(self._parse_accounting_file(file))
        
        # Filter by date range
        filtered = []
        for t in transactions:
            if t.get('date'):
                try:
                    task_date = datetime.strptime(t['date'], "%Y-%m-%d")
                    if self.week_start <= task_date <= self.week_end:
                        filtered.append(t)
                except ValueError:
                    filtered.append(t)
            else:
                filtered.append(t)
        
        return filtered
    
    def _parse_accounting_file(self, file: Path) -> List[Dict[str, Any]]:
        """Parse transactions from accounting markdown file."""
        transactions = []
        
        try:
            content = file.read_text(encoding='utf-8')
            lines = content.split('\n')
            
            for line in lines:
                # Match table row: | YYYY-MM-DD | type | amount | description |
                if line.strip().startswith('|') and '|' in line[1:]:
                    parts = [p.strip() for p in line.split('|')[1:-1]]
                    if len(parts) >= 4:
                        date_part = parts[0]
                        type_part = parts[1].lower()
                        amount_part = parts[2].replace('$', '').replace(',', '')
                        desc_part = parts[3]
                        
                        # Validate date format
                        try:
                            datetime.strptime(date_part, "%Y-%m-%d")
                            transactions.append({
                                'date': date_part,
                                'type': 'income' if type_part == 'income' else 'expense',
                                'amount': float(amount_part) if amount_part.replace('.', '').isdigit() else 0,
                                'description': desc_part,
                                'source': file.name
                            })
                        except ValueError:
                            continue
        except Exception as e:
            print(f"Warning: Could not parse {file}: {e}", file=sys.stderr)
        
        return transactions
    
    def _get_pending_approvals(self) -> List[Dict[str, Any]]:
        """Get pending approvals from Needs_Approval folder."""
        approvals = []
        
        if not NEEDS_APPROVAL_DIR.exists():
            return approvals
        
        for category_dir in NEEDS_APPROVAL_DIR.iterdir():
            if category_dir.is_dir():
                for file in category_dir.iterdir():
                    # Skip .gitkeep and hidden files
                    if file.is_file() and not file.name.startswith('.') and not file.name.endswith(('.approved', '.rejected')):
                        approval = {
                            'id': file.stem,
                            'file': str(file),
                            'category': category_dir.name,
                            'created': self._get_file_date(file),
                            'summary': self._extract_approval_summary(file)
                        }
                        approvals.append(approval)
        
        # Sort by date (oldest first - priority)
        approvals.sort(key=lambda x: x.get('created', ''))
        return approvals
    
    def _extract_approval_summary(self, file: Path) -> str:
        """Extract summary from approval file."""
        try:
            content = file.read_text(encoding='utf-8')
            lines = content.strip().split('\n')
            
            # Look for content section
            for i, line in enumerate(lines):
                if '##' in line or 'Content' in line:
                    # Get next few lines
                    return '\n'.join(lines[i+1:i+4])[:200]
            
            return lines[0][:200] if lines else "No content"
        except Exception:
            return "Could not read file"
    
    def _get_file_date(self, file: Path) -> str:
        """Get date from filename or file modification time."""
        # Try to parse from filename
        name = file.stem
        parts = name.split('_')
        for part in parts:
            if len(part) == 8 and part.isdigit():  # YYYYMMDD
                try:
                    datetime.strptime(part, "%Y%m%d")
                    return part
                except ValueError:
                    continue
        
        # Fall back to modification time
        mtime = datetime.fromtimestamp(file.stat().st_mtime)
        return mtime.strftime("%Y%m%d")
    
    def _identify_issues(self) -> List[str]:
        """Identify issues from logs and inbox."""
        issues = []
        
        # Check for old pending approvals (> 7 days)
        for approval in self._get_pending_approvals():
            try:
                created = datetime.strptime(approval.get('created', ''), "%Y%m%d")
                age = (datetime.now() - created).days
                if age > 7:
                    issues.append(f"Approval pending > 7 days: {approval['id']}")
            except ValueError:
                pass
        
        # Check inbox for unprocessed items
        if INBOX_DIR.exists():
            inbox_count = len(list(INBOX_DIR.iterdir()))
            if inbox_count > 10:
                issues.append(f"Inbox backlog: {inbox_count} unprocessed items")
        
        # Check for failed log entries
        error_log = LOGS_DIR / "errors.log"
        if error_log.exists():
            try:
                content = error_log.read_text()
                recent_errors = [l for l in content.split('\n') 
                               if self.week_start.strftime("%Y-%m-%d") in l]
                if len(recent_errors) > 5:
                    issues.append(f"Multiple errors logged: {len(recent_errors)} this week")
            except Exception:
                pass
        
        return issues
    
    def _identify_flags(self) -> List[str]:
        """Identify flags/attention items."""
        flags = []
        
        # Revenue flag
        revenue = self._get_revenue()
        if revenue == 0:
            flags.append("⚠️ No revenue recorded this week")
        elif revenue < 1000:
            flags.append("📉 Low revenue this week")
        
        # Task completion flag
        completed = len(self._get_completed_tasks())
        if completed == 0:
            flags.append("⚠️ No tasks completed this week")
        
        # Pending approval flag
        pending = len(self._get_pending_approvals())
        if pending > 5:
            flags.append(f"📋 High pending approvals: {pending}")
        
        return flags
    
    def _calculate_stats(self, data: BriefingData) -> Dict[str, Any]:
        """Calculate summary statistics."""
        tasks = data.completed_tasks
        
        # Category breakdown
        categories = {}
        for task in tasks:
            cat = task.get('category', 'general')
            categories[cat] = categories.get(cat, 0) + 1
        
        return {
            'tasks_by_category': categories,
            'approval_rate': f"{data.total_completed - data.total_pending}/{data.total_completed}" if data.total_completed > 0 else "N/A",
            'profit_margin': f"{((data.net / data.revenue) * 100):.1f}%" if data.revenue > 0 else "N/A",
            'avg_tasks_per_day': f"{data.total_completed / 7:.1f}" if data.total_completed > 0 else "0"
        }
    
    def format_briefing(self, data: BriefingData) -> str:
        """Format briefing data as markdown."""
        # Calculate derived values
        data.total_completed = len(data.completed_tasks)
        data.total_pending = len(data.pending_approvals)
        data.net = data.revenue - data.expenses
        data.stats = self._calculate_stats(data)
        
        # Build markdown
        lines = [
            f"# CEO Weekly Briefing",
            f"",
            f"**Period:** {data.week_start} to {data.week_end}",
            f"**Generated:** {data.generated_at}",
            f"",
            f"---",
            f"",
            f"## Executive Summary",
            f"",
        ]
        
        # Add flags
        if data.flags:
            lines.append("### ⚠️ Attention Items")
            lines.append("")
            for flag in data.flags:
                lines.append(f"- {flag}")
            lines.append("")
        
        # Key metrics
        lines.extend([
            "### Key Metrics",
            "",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Tasks Completed | {data.total_completed} |",
            f"| Revenue | ${data.revenue:.2f} |",
            f"| Expenses | ${data.expenses:.2f} |",
            f"| **Net** | **${data.net:.2f}** |",
            f"| Pending Approvals | {data.total_pending} |",
            f"| Issues | {len(data.issues)} |",
            f"",
        ])
        
        # Revenue section
        lines.extend([
            "---",
            "",
            "## 💰 Revenue",
            "",
        ])
        
        if data.transactions:
            lines.extend([
                "| Date | Type | Amount | Description |",
                "|------|------|--------|-------------|",
            ])
            for t in data.transactions:
                icon = "📈" if t.get('type') == 'income' else "📉"
                lines.append(
                    f"| {t.get('date', 'N/A')} | {icon} {t.get('type', 'N/A')} | "
                    f"${t.get('amount', 0):.2f} | {t.get('description', 'N/A')[:50]} |"
                )
            lines.append("")
        else:
            lines.append("*No transactions recorded this week.*")
            lines.append("")
        
        # Completed tasks section
        lines.extend([
            "---",
            "",
            "## ✅ Completed Tasks",
            "",
        ])
        
        if data.completed_tasks:
            for task in data.completed_tasks:
                lines.append(f"- [x] **{task.get('description', task.get('id', 'Unknown'))}**")
                if task.get('content'):
                    lines.append(f"  > {task['content'][:150]}...")
            lines.append("")
        else:
            lines.append("*No tasks completed this week.*")
            lines.append("")
        
        # Pending approvals section
        lines.extend([
            "---",
            "",
            "## ⏳ Pending Approvals",
            "",
        ])
        
        if data.pending_approvals:
            for approval in data.pending_approvals:
                lines.append(f"- [ ] **[{approval['category']}]** {approval['id']}")
                if approval.get('summary'):
                    lines.append(f"  > {approval['summary'][:150]}...")
                lines.append(f"  > Created: {approval.get('created', 'Unknown')}")
            lines.append("")
        else:
            lines.append("*No pending approvals.*")
            lines.append("")
        
        # Issues section
        lines.extend([
            "---",
            "",
            "## 🚨 Issues",
            "",
        ])
        
        if data.issues:
            for issue in data.issues:
                lines.append(f"- {issue}")
            lines.append("")
        else:
            lines.append("*No issues identified.*")
            lines.append("")
        
        # Statistics section
        lines.extend([
            "---",
            "",
            "## 📊 Statistics",
            "",
        ])
        
        if data.stats.get('tasks_by_category'):
            lines.append("### Tasks by Category")
            lines.append("")
            for cat, count in data.stats['tasks_by_category'].items():
                lines.append(f"- {cat.title()}: {count}")
            lines.append("")
        
        lines.extend([
            "### Performance",
            "",
            f"- **Profit Margin:** {data.stats.get('profit_margin', 'N/A')}",
            f"- **Avg Tasks/Day:** {data.stats.get('avg_tasks_per_day', '0')}",
            f"",
        ])
        
        # Footer
        lines.extend([
            "---",
            "",
            "*Generated automatically by CEO Briefing Generator*",
            "",
        ])
        
        return '\n'.join(lines)
    
    def save_briefing(self, content: str, output_dir: Path = None) -> Path:
        """Save briefing to file."""
        if output_dir is None:
            output_dir = BRIEFINGS_DIR
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename: YYYY-MM-DD_CEO_Briefing.md
        filename = f"{self.briefing_date.strftime('%Y-%m-%d')}_CEO_Briefing.md"
        output_file = output_dir / filename
        
        output_file.write_text(content, encoding='utf-8')
        return output_file
    
    def run(self, weeks_back: int = 1, output_dir: Path = None) -> Path:
        """Generate and save complete briefing."""
        print(f"Generating CEO Briefing...", file=sys.stderr)
        print(f"  Period: {self.week_start.strftime('%Y-%m-%d')} to {self.week_end.strftime('%Y-%m-%d')}", file=sys.stderr)
        
        # Generate data
        data = self.generate_briefing(weeks_back)
        
        # Format
        content = self.format_briefing(data)
        
        # Save
        output_file = self.save_briefing(content, output_dir)
        
        print(f"  Briefing saved to: {output_file}", file=sys.stderr)
        return output_file


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate CEO Weekly Briefing')
    parser.add_argument('--weeks', type=int, default=1,
                        help='Number of weeks to include (default: 1)')
    parser.add_argument('--output', type=str, default=None,
                        help='Output directory (default: Vault/Briefings/)')
    parser.add_argument('--preview', action='store_true',
                        help='Print briefing to stdout instead of saving')
    
    args = parser.parse_args()
    
    generator = CEOBriefingGenerator()
    
    if args.preview:
        data = generator.generate_briefing(args.weeks)
        content = generator.format_briefing(data)
        print(content)
    else:
        output_dir = Path(args.output) if args.output else None
        output_file = generator.run(args.weeks, output_dir)
        print(f"Briefing generated: {output_file}")


if __name__ == "__main__":
    main()
