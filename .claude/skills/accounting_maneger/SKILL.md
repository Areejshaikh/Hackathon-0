# accounting_maneger

Accounting Manager skill for managing business finances, logging transactions, and generating financial reports.

## Capabilities

- **Log Transactions**: Record income and expense entries with date, amount, and description
- **Weekly Summary**: Generate financial summaries for the last N weeks
- **Total Summary**: Calculate total income, expenses, and net balance
- **List Transactions**: View all recorded transactions

## Files Maintained

| File | Purpose |
|------|---------|
| `AI_Employee_vault/Accounting/Current_manth.md` | Main ledger with all transactions and running totals |

## Usage

### Log a Transaction

```bash
# Log income
python Core/accounting_maneger.py log income 5000 "Client payment - Project Alpha"

# Log expense
python Core/accounting_maneger.py log expense 150.00 "Office supplies"

# Log with specific date
python Core/accounting_maneger.py log income 1000 "Refund"  # Uses today's date
```

### Generate Weekly Summary

```bash
# Last 1 week (default)
python Core/accounting_maneger.py weekly

# Last 4 weeks
python Core/accounting_maneger.py weekly 4
```

**Output:**
```
## Accounting Summary

**Period:** Last 4 week(s) (2026-01-20 to 2026-02-17)

### Totals

- **Total Income:** $5000.00 (1 transactions)
- **Total Expense:** $150.00 (1 transactions)
- **Net:** $4850.00

### Income Transactions
...
```

### Generate Total Summary

```bash
python Core/accounting_maneger.py total
```

**Output:**
```
## Accounting Summary

**Period:** All time (2026-02)

### Totals

- **Total Income:** $5000.00 (1 transactions)
- **Total Expense:** $150.00 (1 transactions)
- **Net:** $4850.00
```

### List All Transactions

```bash
python Core/accounting_maneger.py list
```

## Programmatic Usage

```python
from Core.accounting_maneger import (
    log_transaction,
    generate_weekly_summary,
    generate_total_summary,
    format_summary
)

# Log a transaction
entry = log_transaction(
    amount=5000.00,
    transaction_type="income",
    description="Client payment - Project Alpha",
    date="2026-02-17"  # Optional, defaults to today
)

# Generate weekly summary
summary = generate_weekly_summary(weeks=4)
print(format_summary(summary, include_transactions=True))

# Generate total summary
total = generate_total_summary()
print(f"Net balance: ${total['net']:.2f}")
```

## Data Format

Transactions are stored in markdown table format:

```markdown
| Date | Type | Amount | Description |
|------|------|--------|-------------|
| 2026-02-17 | income | 5000.00 | Client payment - Project Alpha |
| 2026-02-17 | expense | 150.00 | Office supplies |
```

## Summary Fields

| Field | Description |
|-------|-------------|
| `total_income` | Sum of all income transactions |
| `total_expense` | Sum of all expense transactions |
| `net` | Total income minus total expenses |
| `income_count` | Number of income transactions |
| `expense_count` | Number of expense transactions |
| `transaction_count` | Total number of transactions |

## Error Handling

The skill validates:
- Amount must be positive
- Type must be "income" or "expense"
- Description is required
- Date format must be YYYY-MM-DD (if provided)

## Best Practices

1. **Log promptly**: Record transactions as soon as they occur
2. **Be descriptive**: Use clear descriptions for easy identification
3. **Review weekly**: Generate weekly summaries to track cash flow
4. **Backup regularly**: The ledger file is plain text - include in backups
