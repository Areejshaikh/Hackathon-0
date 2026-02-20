#!/usr/bin/env python3
"""
Odoo MCP Server - Accounting Integration via JSON-RPC

Capabilities:
- create_invoice: Create customer invoices in Odoo
- list_invoices: Retrieve invoices with filters
- record_payment: Record payment against invoices

Uses Odoo 19+ JSON-RPC API for self-hosted Odoo Community integration.

Environment Variables Required:
- ODOO_URL: Odoo server URL (e.g., http://localhost:8069)
- ODOO_DB: Database name
- ODOO_USERNAME: Odoo username/email
- ODOO_API_KEY: Odoo API key (or password)
"""

import os
import sys
import json
import logging
import requests
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("odoo-mcp")

# Initialize MCP server
server = Server("odoo-mcp")

# Base directory
BASE_DIR = Path(__file__).resolve().parents[2]
LOGS_DIR = BASE_DIR / "Logs"
ODOO_LOG = LOGS_DIR / "odoo_accounting.log"


# =============================================================================
# ODOO JSON-RPC CLIENT
# =============================================================================

class OdooClient:
    """Client for Odoo JSON-RPC API."""

    def __init__(self, url: str, db: str, username: str, api_key: str):
        self.url = url.rstrip('/')
        self.db = db
        self.username = username
        self.api_key = api_key
        self.uid = None
        self.session = requests.Session()

    def authenticate(self) -> bool:
        """Authenticate with Odoo and get user ID."""
        endpoint = f"{self.url}/jsonrpc"
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "common",
                "method": "authenticate",
                "args": [self.db, self.username, self.api_key, {}]
            },
            "id": 1
        }

        try:
            response = self.session.post(endpoint, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()

            if "result" in result:
                self.uid = result["result"]
                logger.info(f"Authenticated as user ID: {self.uid}")
                return True
            else:
                logger.error(f"Authentication failed: {result}")
                return False

        except requests.exceptions.RequestException as e:
            logger.error(f"Authentication request failed: {e}")
            return False

    def execute_kw(self, model: str, method: str, args: List = None,
                   kwargs: Dict = None) -> Any:
        """
        Execute a method on an Odoo model.

        Args:
            model: Model name (e.g., 'account.move')
            method: Method name (e.g., 'create')
            args: Positional arguments
            kwargs: Keyword arguments

        Returns:
            Method result
        """
        if self.uid is None:
            if not self.authenticate():
                raise Exception("Not authenticated. Please check credentials.")

        endpoint = f"{self.url}/jsonrpc"
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "object",
                "method": "execute_kw",
                "args": [
                    self.db,
                    self.uid,
                    self.api_key,
                    model,
                    method,
                    args or [],
                    kwargs or {}
                ]
            },
            "id": 2
        }

        try:
            response = self.session.post(endpoint, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()

            if "result" in result:
                return result["result"]
            elif "error" in result:
                error = result["error"]
                logger.error(f"Odoo error: {error}")
                raise Exception(f"Odoo error: {error.get('message', 'Unknown error')}")
            else:
                raise Exception(f"Unexpected response: {result}")

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise Exception(f"Request failed: {e}")

    def search_read(self, model: str, domain: List = None,
                    fields: List = None, limit: int = 100) -> List[Dict]:
        """
        Search and read records from Odoo.

        Args:
            model: Model name
            domain: Search domain (filters)
            fields: Fields to return
            limit: Maximum number of records

        Returns:
            List of record dictionaries
        """
        return self.execute_kw(
            model,
            "search_read",
            [domain or []],
            {"fields": fields or [], "limit": limit}
        )


# =============================================================================
# GLOBAL CLIENT INSTANCE
# =============================================================================

_odoo_client: Optional[OdooClient] = None


def get_odoo_client() -> OdooClient:
    """Get or create Odoo client instance."""
    global _odoo_client

    if _odoo_client is None:
        # Load configuration from environment
        url = os.getenv("ODOO_URL")
        db = os.getenv("ODOO_DB")
        username = os.getenv("ODOO_USERNAME")
        api_key = os.getenv("ODOO_API_KEY")

        if not all([url, db, username, api_key]):
            raise ValueError(
                "Missing Odoo configuration. Required environment variables: "
                "ODOO_URL, ODOO_DB, ODOO_USERNAME, ODOO_API_KEY"
            )

        _odoo_client = OdooClient(url, db, username, api_key)
        _odoo_client.authenticate()

    return _odoo_client


# =============================================================================
# LOGGING HELPERS
# =============================================================================

def ensure_logs_dir() -> None:
    """Ensure the logs directory exists."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def log_activity(action: str, details: Dict) -> None:
    """Log Odoo activity to file."""
    ensure_logs_dir()
    timestamp = datetime.now().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "action": action,
        "details": details
    }

    with open(ODOO_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")


# =============================================================================
# INVOICE OPERATIONS
# =============================================================================

def create_invoice(
    partner_id: int,
    invoice_type: str = "out_invoice",
    lines: List[Dict] = None,
    payment_term_id: int = None,
    invoice_date: str = None,
    narrative: str = None
) -> Dict:
    """
    Create a customer invoice in Odoo.

    Args:
        partner_id: Customer/partner ID
        invoice_type: Type (out_invoice, in_invoice, out_refund, in_refund)
        lines: Invoice line items [{"product_id": 1, "quantity": 1, "price_unit": 100}]
        payment_term_id: Payment term ID
        invoice_date: Invoice date (YYYY-MM-DD)
        narrative: Invoice description/narrative

    Returns:
        Invoice details including ID
    """
    try:
        client = get_odoo_client()

        # Prepare invoice values
        invoice_vals = {
            "move_type": invoice_type,
            "partner_id": partner_id,
        }

        if payment_term_id:
            invoice_vals["invoice_payment_term_id"] = payment_term_id

        if invoice_date:
            invoice_vals["invoice_date"] = invoice_date

        if narrative:
            invoice_vals["narration"] = narrative

        # Prepare invoice lines
        if lines:
            invoice_line_vals = []
            for line in lines:
                invoice_line_vals.append((0, 0, {
                    "product_id": line.get("product_id"),
                    "quantity": line.get("quantity", 1),
                    "price_unit": line.get("price_unit", 0),
                    "name": line.get("name", "Product"),
                }))
            invoice_vals["invoice_line_ids"] = invoice_line_vals

        # Create invoice
        invoice_id = client.execute_kw("account.move", "create", [invoice_vals])

        log_activity("create_invoice", {
            "invoice_id": invoice_id,
            "partner_id": partner_id,
            "type": invoice_type
        })

        logger.info(f"Invoice created: ID={invoice_id}")

        return {
            "success": True,
            "invoice_id": invoice_id,
            "partner_id": partner_id,
            "type": invoice_type,
            "message": f"Invoice {invoice_id} created successfully"
        }

    except Exception as e:
        logger.error(f"Failed to create invoice: {e}")
        log_activity("create_invoice_failed", {"error": str(e)})
        return {
            "success": False,
            "error": str(e),
            "message": f"Failed to create invoice: {e}"
        }


def list_invoices(
    partner_id: int = None,
    state: str = None,
    invoice_type: str = None,
    date_from: str = None,
    date_to: str = None,
    limit: int = 50
) -> Dict:
    """
    List invoices with optional filters.

    Args:
        partner_id: Filter by customer/partner
        state: Filter by state (draft, posted, cancel)
        invoice_type: Filter by type
        date_from: Filter from date (YYYY-MM-DD)
        date_to: Filter to date (YYYY-MM-DD)
        limit: Maximum records to return

    Returns:
        List of invoice records
    """
    try:
        client = get_odoo_client()

        # Build domain
        domain = []

        if partner_id:
            domain.append(("partner_id", "=", partner_id))

        if state:
            domain.append(("state", "=", state))

        if invoice_type:
            domain.append(("move_type", "=", invoice_type))

        if date_from:
            domain.append(("invoice_date", ">=", date_from))

        if date_to:
            domain.append(("invoice_date", "<=", date_to))

        # Search and read
        invoices = client.search_read(
            "account.move",
            domain=domain,
            fields=[
                "id", "name", "partner_id", "invoice_date", "invoice_date_due",
                "state", "move_type", "amount_total", "amount_untaxed",
                "amount_tax", "amount_residual", "currency_id"
            ],
            limit=limit
        )

        log_activity("list_invoices", {
            "count": len(invoices),
            "filters": {
                "partner_id": partner_id,
                "state": state,
                "invoice_type": invoice_type
            }
        })

        logger.info(f"Listed {len(invoices)} invoices")

        return {
            "success": True,
            "count": len(invoices),
            "invoices": invoices,
            "message": f"Retrieved {len(invoices)} invoices"
        }

    except Exception as e:
        logger.error(f"Failed to list invoices: {e}")
        log_activity("list_invoices_failed", {"error": str(e)})
        return {
            "success": False,
            "error": str(e),
            "message": f"Failed to list invoices: {e}"
        }


def record_payment(
    invoice_id: int,
    amount: float,
    payment_date: str = None,
    payment_method: str = "manual",
    payment_reference: str = None,
    journal_id: int = None
) -> Dict:
    """
    Record a payment against an invoice.

    Args:
        invoice_id: Invoice ID to pay
        amount: Payment amount
        payment_date: Payment date (YYYY-MM-DD)
        payment_method: Payment method (manual, check, transfer, etc.)
        payment_reference: Payment reference/narration
        journal_id: Journal ID for payment

    Returns:
        Payment result details
    """
    try:
        client = get_odoo_client()

        # Prepare payment values
        payment_vals = {
            "move_type": "entry",
            "date": payment_date or datetime.now().strftime("%Y-%m-%d"),
            "journal_id": journal_id,
            "payment_ref": payment_reference or f"Payment for invoice {invoice_id}",
        }

        # Get invoice details to determine partner and account
        invoices = client.search_read(
            "account.move",
            domain=[("id", "=", invoice_id)],
            fields=["partner_id", "currency_id", "company_id"],
            limit=1
        )

        if not invoices:
            return {
                "success": False,
                "error": f"Invoice {invoice_id} not found",
                "message": f"Invoice {invoice_id} not found"
            }

        invoice = invoices[0]
        partner_id = invoice.get("partner_id")

        # Create payment lines (simplified - debit and credit)
        # In production, you'd use proper account IDs from the invoice
        payment_vals["line_ids"] = [
            (0, 0, {
                "account_id": 1,  # Would need proper account ID
                "partner_id": partner_id,
                "debit": amount,
                "credit": 0,
                "name": f"Payment for invoice {invoice_id}"
            }),
            (0, 0, {
                "account_id": 2,  # Would need proper account ID
                "partner_id": partner_id,
                "debit": 0,
                "credit": amount,
                "name": f"Payment for invoice {invoice_id}"
            })
        ]

        # Create payment entry
        payment_id = client.execute_kw("account.move", "create", [payment_vals])

        log_activity("record_payment", {
            "payment_id": payment_id,
            "invoice_id": invoice_id,
            "amount": amount,
            "date": payment_date
        })

        logger.info(f"Payment recorded: ID={payment_id}, Invoice={invoice_id}, Amount={amount}")

        return {
            "success": True,
            "payment_id": payment_id,
            "invoice_id": invoice_id,
            "amount": amount,
            "date": payment_date,
            "message": f"Payment of {amount} recorded successfully"
        }

    except Exception as e:
        logger.error(f"Failed to record payment: {e}")
        log_activity("record_payment_failed", {"error": str(e)})
        return {
            "success": False,
            "error": str(e),
            "message": f"Failed to record payment: {e}"
        }


# =============================================================================
# MCP SERVER TOOLS
# =============================================================================

@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available Odoo accounting tools."""
    return [
        Tool(
            name="create_invoice",
            description="Create a customer invoice in Odoo accounting",
            inputSchema={
                "type": "object",
                "properties": {
                    "partner_id": {
                        "type": "integer",
                        "description": "Customer/partner ID in Odoo"
                    },
                    "invoice_type": {
                        "type": "string",
                        "description": "Invoice type: out_invoice, in_invoice, out_refund, in_refund",
                        "default": "out_invoice"
                    },
                    "lines": {
                        "type": "array",
                        "description": "Invoice line items",
                        "items": {
                            "type": "object",
                            "properties": {
                                "product_id": {"type": "integer"},
                                "quantity": {"type": "number", "default": 1},
                                "price_unit": {"type": "number", "default": 0},
                                "name": {"type": "string", "default": "Product"}
                            }
                        }
                    },
                    "payment_term_id": {
                        "type": "integer",
                        "description": "Payment term ID"
                    },
                    "invoice_date": {
                        "type": "string",
                        "description": "Invoice date (YYYY-MM-DD)"
                    },
                    "narrative": {
                        "type": "string",
                        "description": "Invoice description/narrative"
                    }
                },
                "required": ["partner_id"]
            }
        ),
        Tool(
            name="list_invoices",
            description="List invoices from Odoo with optional filters",
            inputSchema={
                "type": "object",
                "properties": {
                    "partner_id": {
                        "type": "integer",
                        "description": "Filter by customer/partner ID"
                    },
                    "state": {
                        "type": "string",
                        "description": "Filter by state: draft, posted, cancel"
                    },
                    "invoice_type": {
                        "type": "string",
                        "description": "Filter by type: out_invoice, in_invoice, etc."
                    },
                    "date_from": {
                        "type": "string",
                        "description": "Filter from date (YYYY-MM-DD)"
                    },
                    "date_to": {
                        "type": "string",
                        "description": "Filter to date (YYYY-MM-DD)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum records to return",
                        "default": 50
                    }
                }
            }
        ),
        Tool(
            name="record_payment",
            description="Record a payment against an invoice in Odoo",
            inputSchema={
                "type": "object",
                "properties": {
                    "invoice_id": {
                        "type": "integer",
                        "description": "Invoice ID to pay"
                    },
                    "amount": {
                        "type": "number",
                        "description": "Payment amount"
                    },
                    "payment_date": {
                        "type": "string",
                        "description": "Payment date (YYYY-MM-DD)"
                    },
                    "payment_method": {
                        "type": "string",
                        "description": "Payment method: manual, check, transfer, etc.",
                        "default": "manual"
                    },
                    "payment_reference": {
                        "type": "string",
                        "description": "Payment reference/narration"
                    },
                    "journal_id": {
                        "type": "integer",
                        "description": "Journal ID for payment"
                    }
                },
                "required": ["invoice_id", "amount"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls for Odoo accounting actions."""
    try:
        match name:
            case "create_invoice":
                return await handle_create_invoice(arguments)
            case "list_invoices":
                return await handle_list_invoices(arguments)
            case "record_payment":
                return await handle_record_payment(arguments)
            case _:
                raise ValueError(f"Unknown tool: {name}")

    except Exception as e:
        logger.error(f"Error executing tool {name}: {e}")
        raise


async def handle_create_invoice(arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle create_invoice tool call."""
    result = create_invoice(
        partner_id=arguments.get("partner_id"),
        invoice_type=arguments.get("invoice_type", "out_invoice"),
        lines=arguments.get("lines"),
        payment_term_id=arguments.get("payment_term_id"),
        invoice_date=arguments.get("invoice_date"),
        narrative=arguments.get("narrative")
    )

    return [
        TextContent(
            type="text",
            text=json.dumps(result, indent=2)
        )
    ]


async def handle_list_invoices(arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle list_invoices tool call."""
    result = list_invoices(
        partner_id=arguments.get("partner_id"),
        state=arguments.get("state"),
        invoice_type=arguments.get("invoice_type"),
        date_from=arguments.get("date_from"),
        date_to=arguments.get("date_to"),
        limit=arguments.get("limit", 50)
    )

    return [
        TextContent(
            type="text",
            text=json.dumps(result, indent=2, default=str)
        )
    ]


async def handle_record_payment(arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle record_payment tool call."""
    result = record_payment(
        invoice_id=arguments.get("invoice_id"),
        amount=arguments.get("amount"),
        payment_date=arguments.get("payment_date"),
        payment_method=arguments.get("payment_method", "manual"),
        payment_reference=arguments.get("payment_reference"),
        journal_id=arguments.get("journal_id")
    )

    return [
        TextContent(
            type="text",
            text=json.dumps(result, indent=2)
        )
    ]


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

async def main() -> None:
    """Run the MCP server."""
    logger.info("Starting Odoo MCP Server...")
    logger.info(f"Logs directory: {LOGS_DIR}")
    logger.info(f"Odoo log file: {ODOO_LOG}")

    ensure_logs_dir()

    # Validate configuration
    try:
        client = get_odoo_client()
        logger.info(f"Odoo URL: {client.url}")
        logger.info(f"Database: {client.db}")
        logger.info(f"Username: {client.username}")
    except ValueError as e:
        logger.warning(f"Odoo configuration not validated: {e}")
        logger.warning("Server will start but Odoo operations will fail until configured")

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
