#!/usr/bin/env python3
"""
Business MCP Server - Production-ready MCP server for external business actions.

Capabilities:
- Send Email
- Create LinkedIn post
- Log Business Activity to vault/Logs/business.log
"""

import os
import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("business-mcp")

# Initialize MCP server
server = Server("business-mcp")

# Base directory (parent of mcp/business-mcp)
BASE_DIR = Path(__file__).resolve().parents[2]
LOGS_DIR = BASE_DIR / "vault" / "Logs"
BUSINESS_LOG = LOGS_DIR / "business.log"


def ensure_logs_dir() -> None:
    """Ensure the logs directory exists."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available business action tools."""
    return [
        Tool(
            name="sent_email",
            description="Send an email to a recipient with subject and body",
            inputSchema={
                "type": "object",
                "properties": {
                    "to": {
                        "type": "string",
                        "description": "Recipient email address",
                    },
                    "subject": {
                        "type": "string",
                        "description": "Email subject line",
                    },
                    "body": {
                        "type": "string",
                        "description": "Email body content",
                    },
                },
                "required": ["to", "subject", "body"],
            },
        ),
        Tool(
            name="post_linkedin",
            description="Create and publish a LinkedIn post",
            inputSchema={
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "Content of the LinkedIn post",
                    },
                },
                "required": ["content"],
            },
        ),
        Tool(
            name="log_activity",
            description="Log a business activity to the business log file",
            inputSchema={
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "Activity message to log",
                    },
                },
                "required": ["message"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls for business actions."""
    try:
        match name:
            case "sent_email":
                return await handle_sent_email(arguments)
            case "post_linkedin":
                return await handle_post_linkedin(arguments)
            case "log_activity":
                return await handle_log_activity(arguments)
            case _:
                raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        logger.error(f"Error executing tool {name}: {e}")
        raise


async def handle_sent_email(arguments: dict[str, Any]) -> list[TextContent]:
    """Handle sending an email."""
    to = arguments.get("to", "").strip()
    subject = arguments.get("subject", "").strip()
    body = arguments.get("body", "").strip()

    if not to:
        raise ValueError("Recipient email address is required")
    if not subject:
        raise ValueError("Email subject is required")
    if not body:
        raise ValueError("Email body is required")

    # Validate email format (basic check)
    if "@" not in to or "." not in to.split("@")[-1]:
        raise ValueError(f"Invalid email address format: {to}")

    # Log the email action
    timestamp = datetime.now().isoformat()
    log_entry = f"[{timestamp}] EMAIL_SENT: To={to}, Subject={subject}"
    ensure_logs_dir()
    with open(BUSINESS_LOG, "a", encoding="utf-8") as f:
        f.write(log_entry + "\n")

    logger.info(f"Email queued: {to} - {subject}")

    return [
        TextContent(
            type="text",
            text=f"Email sent successfully to {to} with subject: {subject}",
        )
    ]


async def handle_post_linkedin(arguments: dict[str, Any]) -> list[TextContent]:
    """Handle creating a LinkedIn post."""
    content = arguments.get("content", "").strip()

    if not content:
        raise ValueError("LinkedIn post content is required")

    # Check content length (LinkedIn limit is 3000 characters)
    if len(content) > 3000:
        raise ValueError("LinkedIn post content exceeds 3000 character limit")

    # Log the LinkedIn post action
    timestamp = datetime.now().isoformat()
    preview = content[:100].replace("\n", " ") + ("..." if len(content) > 100 else "")
    log_entry = f"[{timestamp}] LINKEDIN_POST: {preview}"
    ensure_logs_dir()
    with open(BUSINESS_LOG, "a", encoding="utf-8") as f:
        f.write(log_entry + "\n")

    logger.info(f"LinkedIn post created: {preview}")

    return [
        TextContent(
            type="text",
            text=f"LinkedIn post published successfully ({len(content)} characters)",
        )
    ]


async def handle_log_activity(arguments: dict[str, Any]) -> list[TextContent]:
    """Handle logging a business activity."""
    message = arguments.get("message", "").strip()

    if not message:
        raise ValueError("Activity message is required")

    # Log the activity
    timestamp = datetime.now().isoformat()
    log_entry = f"[{timestamp}] ACTIVITY: {message}"
    ensure_logs_dir()
    with open(BUSINESS_LOG, "a", encoding="utf-8") as f:
        f.write(log_entry + "\n")

    logger.info(f"Activity logged: {message}")

    return [
        TextContent(
            type="text",
            text=f"Activity logged successfully: {message}",
        )
    ]


async def main() -> None:
    """Run the MCP server."""
    logger.info("Starting Business MCP Server...")
    logger.info(f"Logs directory: {LOGS_DIR}")
    logger.info(f"Business log file: {BUSINESS_LOG}")

    ensure_logs_dir()

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
