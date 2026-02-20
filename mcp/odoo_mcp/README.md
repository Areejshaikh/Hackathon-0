# Odoo MCP Server

Odoo accounting integration via JSON-RPC API for Odoo 19+ Community Edition.

## Features

- **create_invoice**: Create customer invoices in Odoo
- **list_invoices**: Retrieve invoices with filters (partner, state, date range)
- **record_payment**: Record payments against invoices

## Configuration

Set the following environment variables:

```bash
# Odoo server URL (e.g., http://localhost:8069)
export ODOO_URL="http://localhost:8069"

# Odoo database name
export ODOO_DB="odoo_db"

# Odoo username/email
export ODOO_USERNAME="admin"

# Odoo API key or password
export ODOO_API_KEY="your_api_key"
```

## Usage

### Start the MCP Server

```bash
python3 mcp/odoo_mcp/server.py
```

### Configure in Claude Desktop

```json
{
  "mcpServers": {
    "odoo-mcp": {
      "command": "python3",
      "args": ["/mnt/d/h-0/bronze-ai-employee/mcp/odoo_mcp/server.py"],
      "cwd": "/mnt/d/h-0/bronze-ai-employee",
      "env": {
        "ODOO_URL": "http://localhost:8069",
        "ODOO_DB": "odoo_db",
        "ODOO_USERNAME": "admin",
        "ODOO_API_KEY": "your_api_key"
      }
    }
  }
}
```

## API Reference

### create_invoice

Create a new customer invoice.

**Parameters:**
- `partner_id` (required): Customer/partner ID in Odoo
- `invoice_type`: Type of invoice (default: "out_invoice")
  - "out_invoice": Customer invoice
  - "in_invoice": Vendor bill
  - "out_refund": Customer credit note
  - "in_refund": Vendor credit note
- `lines`: Array of line items
  - `product_id`: Product ID
  - `quantity`: Quantity (default: 1)
  - `price_unit`: Unit price (default: 0)
  - `name`: Product name/description
- `payment_term_id`: Payment term ID
- `invoice_date`: Invoice date (YYYY-MM-DD)
- `narrative`: Invoice description

**Example:**
```json
{
  "partner_id": 12,
  "invoice_type": "out_invoice",
  "lines": [
    {
      "product_id": 5,
      "quantity": 2,
      "price_unit": 100.00,
      "name": "Consulting Services"
    }
  ],
  "invoice_date": "2026-02-18",
  "narrative": "Q1 Consulting Services"
}
```

### list_invoices

Retrieve invoices with optional filters.

**Parameters:**
- `partner_id`: Filter by customer/partner ID
- `state`: Filter by state ("draft", "posted", "cancel")
- `invoice_type`: Filter by type
- `date_from`: Filter from date (YYYY-MM-DD)
- `date_to`: Filter to date (YYYY-MM-DD)
- `limit`: Maximum records (default: 50)

**Example:**
```json
{
  "state": "posted",
  "date_from": "2026-01-01",
  "date_to": "2026-02-18",
  "limit": 20
}
```

### record_payment

Record a payment against an invoice.

**Parameters:**
- `invoice_id` (required): Invoice ID to pay
- `amount` (required): Payment amount
- `payment_date`: Payment date (YYYY-MM-DD)
- `payment_method`: Payment method ("manual", "check", "transfer")
- `payment_reference`: Payment reference/narration
- `journal_id`: Journal ID for payment

**Example:**
```json
{
  "invoice_id": 45,
  "amount": 500.00,
  "payment_date": "2026-02-18",
  "payment_method": "transfer",
  "payment_reference": "Bank Transfer #12345"
}
```

## Logging

All Odoo operations are logged to `Logs/odoo_accounting.log` in JSON format:

```json
{"timestamp": "2026-02-18T10:30:00", "action": "create_invoice", "details": {"invoice_id": 123, "partner_id": 12}}
```

## Error Handling

The server returns structured error responses:

```json
{
  "success": false,
  "error": "Error message details",
  "message": "Human-readable error message"
}
```

## Integration with AI Employee

The Odoo MCP server integrates with:
- `accounting_maneger.py`: Enhanced accounting operations
- `ceo_briefing.py`: Weekly financial reports
- `ralph_wiggum.py`: Autonomous invoice processing

## Requirements

- Python 3.10+
- `requests` library
- `mcp` library
- Odoo 19+ (self-hosted Community Edition)
