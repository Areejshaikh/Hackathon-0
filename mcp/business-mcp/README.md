# Business MCP Server

Production-ready Python MCP server for external business actions.

## Capabilities

| Tool | Description |
|------|-------------|
| `sent_email` | Send an email to a recipient with subject and body |
| `post_linkedin` | Create and publish a LinkedIn post |
| `log_activity` | Log a business activity to `vault/Logs/business.log` |

## Installation

### Prerequisites

- Python 3.10+
- pip

### Setup

1. Install dependencies:

```bash
pip install mcp
```

2. Verify installation:

```bash
python -c "import mcp; print(mcp.__version__)"
```

## Usage

### Running the Server

```bash
python mcp/business-mcp/server.py
```

### MCP Client Configuration

Add to your MCP client configuration (e.g., Claude Desktop):

```json
{
  "mcpServers": {
    "business-mcp": {
      "command": "python",
      "args": ["/mnt/d/h-0/bronze-ai-employee/mcp/business-mcp/server.py"],
      "cwd": "/mnt/d/h-0/bronze-ai-employee"
    }
  }
}
```

## Tool Reference

### `sent_email`

Send an email to a specified recipient.

**Parameters:**
- `to` (string, required): Recipient email address
- `subject` (string, required): Email subject line
- `body` (string, required): Email body content

**Example:**
```json
{
  "name": "sent_email",
  "arguments": {
    "to": "user@example.com",
    "subject": "Meeting Reminder",
    "body": "This is a reminder for our meeting tomorrow."
  }
}
```

### `post_linkedin`

Create and publish a LinkedIn post.

**Parameters:**
- `content` (string, required): Content of the LinkedIn post (max 3000 characters)

**Example:**
```json
{
  "name": "post_linkedin",
  "arguments": {
    "content": "Excited to share our latest product update!"
  }
}
```

### `log_activity`

Log a business activity to the business log file.

**Parameters:**
- `message` (string, required): Activity message to log

**Example:**
```json
{
  "name": "log_activity",
  "arguments": {
    "message": "Completed quarterly review meeting"
  }
}
```

## Log File

All business activities are logged to:

```
vault/Logs/business.log
```

Log entry format:
```
[ISO_TIMESTAMP] ACTION_TYPE: details
```

Example entries:
```
[2026-02-17T10:30:00.123456] EMAIL_SENT: To=user@example.com, Subject=Meeting Reminder
[2026-02-17T10:31:00.123456] LINKEDIN_POST: Excited to share our latest product update!
[2026-02-17T10:32:00.123456] ACTIVITY: Completed quarterly review meeting
```

## Project Structure

```
mcp/
└── business-mcp/
    ├── server.py      # Main MCP server implementation
    └── README.md      # This file
```

## Error Handling

The server implements comprehensive error handling:

- **Validation errors**: Missing required parameters, invalid email formats, content length limits
- **I/O errors**: Log file write failures
- **Runtime errors**: Unexpected exceptions during tool execution

All errors are logged to stderr and returned to the MCP client with descriptive messages.

## Security Considerations

- Email addresses are validated for basic format
- LinkedIn post content is limited to 3000 characters (LinkedIn API limit)
- All actions are logged for audit purposes
- No sensitive data is stored in logs (email bodies and full LinkedIn content are not persisted)

## Development

### Running in Debug Mode

```bash
PYTHONDEBUG=1 python mcp/business-mcp/server.py
```

### Testing with MCP Inspector

```bash
npx @modelcontextprotocol/inspector python mcp/business-mcp/server.py
```

## License

MIT
