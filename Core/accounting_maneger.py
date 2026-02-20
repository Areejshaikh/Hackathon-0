#!/usr/bin/env python3
"""
Accounting Manager - Skill script for managing business accounting.

Functions:
- Log income/expense transactions
- Generate weekly summary
- Generate total income and expense report

Maintains: AI_Employee_vault/Accounting/Current_manth.md
"""

import sys
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal
import re

# Base directory (parent of Core/)
BASE_DIR = Path(__file__).resolve().parents[1]
ACCOUNTING_DIR = BASE_DIR / "AI_Employee_vault" / "Accounting"
CURRENT_MONTH_FILE = ACCOUNTING_DIR / "Current_manth.md"


def ensure_accounting_dir() -> None:
    """Ensure the accounting directory exists."""
    ACCOUNTING_DIR.mkdir(parents=True, exist_ok=True)


def get_current_month_header() -> str:
    """Get the current month/year header string."""
    now = datetime.now()
    return now.strftime("%Y-%m")


def parse_existing_entries(content: str) -> list[dict]:
    """Parse existing entries from the markdown file."""
    entries = []
    lines = content.split("\n")
    
    for line in lines:
        # Match pattern: | YYYY-MM-DD | income/expense | amount | description |
        match = re.match(
            r"\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(income|expense)\s*\|\s*([\d.]+)\s*\|\s*(.+?)\s*\|",
            line,
            re.IGNORECASE
        )
        if match:
            entries.append({
                "date": match.group(1),
                "type": match.group(2).lower(),
                "amount": float(match.group(3)),
                "description": match.group(4).strip()
            })
    
    return entries


def read_transactions() -> list[dict]:
    """Read all transactions from the current month file."""
    ensure_accounting_dir()
    
    if not CURRENT_MONTH_FILE.exists():
        return []
    
    with open(CURRENT_MONTH_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    
    return parse_existing_entries(content)


def write_transactions(entries: list[dict]) -> None:
    """Write all transactions to the current month file."""
    ensure_accounting_dir()
    
    current_month = get_current_month_header()
    
    # Build markdown content
    lines = [
        f"# Accounting Ledger - {current_month}",
        "",
        f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Transactions",
        "",
        "| Date | Type | Amount | Description |",
        "|------|------|--------|-------------|",
    ]
    
    # Sort entries by date
    sorted_entries = sorted(entries, key=lambda x: x["date"])
    
    for entry in sorted_entries:
        lines.append(
            f"| {entry['date']} | {entry['type']} | {entry['amount']:.2f} | {entry['description']} |"
        )
    
    lines.extend([
        "",
        "## Summary",
        "",
    ])
    
    # Calculate totals
    total_income = sum(e["amount"] for e in entries if e["type"] == "income")
    total_expense = sum(e["amount"] for e in entries if e["type"] == "expense")
    net = total_income - total_expense
    
    lines.extend([
        f"- **Total Income:** ${total_income:.2f}",
        f"- **Total Expense:** ${total_expense:.2f}",
        f"- **Net:** ${net:.2f}",
        f"- **Transaction Count:** {len(entries)}",
        "",
    ])
    
    with open(CURRENT_MONTH_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def log_transaction(
    amount: float,
    transaction_type: Literal["income", "expense"],
    description: str,
    date: str | None = None
) -> dict:
    """Log a new transaction."""
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    
    # Validate amount
    if amount <= 0:
        raise ValueError("Amount must be positive")
    
    # Validate type
    if transaction_type not in ["income", "expense"]:
        raise ValueError("Type must be 'income' or 'expense'")
    
    # Validate description
    if not description.strip():
        raise ValueError("Description is required")
    
    # Read existing entries
    entries = read_transactions()
    
    # Add new entry
    new_entry = {
        "date": date,
        "type": transaction_type.lower(),
        "amount": float(amount),
        "description": description.strip()
    }
    entries.append(new_entry)
    
    # Write back
    write_transactions(entries)
    
    return new_entry


def generate_weekly_summary(weeks: int = 1) -> dict:
    """Generate summary for the last N weeks."""
    entries = read_transactions()
    today = datetime.now()
    cutoff_date = today - timedelta(weeks=weeks)
    cutoff_str = cutoff_date.strftime("%Y-%m-%d")
    
    # Filter entries within the date range
    filtered = [e for e in entries if e["date"] >= cutoff_str]
    
    income_entries = [e for e in filtered if e["type"] == "income"]
    expense_entries = [e for e in filtered if e["type"] == "expense"]
    
    total_income = sum(e["amount"] for e in income_entries)
    total_expense = sum(e["amount"] for e in expense_entries)
    net = total_income - total_expense
    
    return {
        "period": f"Last {weeks} week(s) ({cutoff_str} to {today.strftime('%Y-%m-%d')})",
        "total_income": total_income,
        "total_expense": total_expense,
        "net": net,
        "income_count": len(income_entries),
        "expense_count": len(expense_entries),
        "income_transactions": income_entries,
        "expense_transactions": expense_entries,
    }


def generate_total_summary() -> dict:
    """Generate total income and expense summary."""
    entries = read_transactions()
    
    income_entries = [e for e in entries if e["type"] == "income"]
    expense_entries = [e for e in entries if e["type"] == "expense"]
    
    total_income = sum(e["amount"] for e in income_entries)
    total_expense = sum(e["amount"] for e in expense_entries)
    net = total_income - total_expense
    
    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "net": net,
        "income_count": len(income_entries),
        "expense_count": len(expense_entries),
        "transaction_count": len(entries),
        "current_month": get_current_month_header(),
    }


def format_summary(summary: dict, include_transactions: bool = False) -> str:
    """Format a summary dict as a readable string."""
    lines = [
        "## Accounting Summary",
        "",
        f"**Period:** {summary.get('period', 'All time')}",
        "",
        "### Totals",
        "",
        f"- **Total Income:** ${summary['total_income']:.2f} ({summary.get('income_count', 0)} transactions)",
        f"- **Total Expense:** ${summary['total_expense']:.2f} ({summary.get('expense_count', 0)} transactions)",
        f"- **Net:** ${summary['net']:.2f}",
        "",
    ]
    
    if include_transactions:
        if summary.get("income_transactions"):
            lines.append("### Income Transactions")
            lines.append("")
            lines.append("| Date | Amount | Description |")
            lines.append("|------|--------|-------------|")
            for t in summary["income_transactions"]:
                lines.append(f"| {t['date']} | ${t['amount']:.2f} | {t['description']} |")
            lines.append("")
        
        if summary.get("expense_transactions"):
            lines.append("### Expense Transactions")
            lines.append("")
            lines.append("| Date | Amount | Description |")
            lines.append("|------|--------|-------------|")
            for t in summary["expense_transactions"]:
                lines.append(f"| {t['date']} | ${t['amount']:.2f} | {t['description']} |")
            lines.append("")
    
    return "\n".join(lines)


def main():
    """Main entry point for CLI usage."""
    if len(sys.argv) < 2:
        print("Usage: python accounting_maneger.py <command> [args]")
        print("")
        print("Commands:")
        print("  log <type> <amount> <description>  - Log a transaction")
        print("  weekly [weeks]                     - Generate weekly summary")
        print("  total                              - Generate total summary")
        print("  list                               - List all transactions")
        sys.exit(1)
    
    command = sys.argv[1]
    
    try:
        if command == "log":
            if len(sys.argv) < 5:
                print("Usage: python accounting_maneger.py log <type> <amount> <description>")
                sys.exit(1)
            t_type = sys.argv[2]
            amount = float(sys.argv[3])
            description = " ".join(sys.argv[4:])
            entry = log_transaction(amount, t_type, description)
            print(f"Logged: {entry['date']} | {entry['type']} | ${entry['amount']:.2f} | {entry['description']}")
        
        elif command == "weekly":
            weeks = int(sys.argv[2]) if len(sys.argv) > 2 else 1
            summary = generate_weekly_summary(weeks)
            print(format_summary(summary, include_transactions=True))
        
        elif command == "total":
            summary = generate_total_summary()
            summary["period"] = f"All time ({summary['current_month']})"
            print(format_summary(summary))
        
        elif command == "list":
            entries = read_transactions()
            if not entries:
                print("No transactions found.")
            else:
                print("| Date | Type | Amount | Description |")
                print("|------|------|--------|-------------|")
                for e in sorted(entries, key=lambda x: x["date"], reverse=True):
                    print(f"| {e['date']} | {e['type']} | ${e['amount']:.2f} | {e['description']} |")
        
        else:
            print(f"Unknown command: {command}")
            sys.exit(1)
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
