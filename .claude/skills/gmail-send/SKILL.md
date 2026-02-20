# Gmail Send Skill

Send real emails via SMTP using Gmail.

## Environment Variables

```bash
EMAIL_ADDRESS=your.email@gmail.com
EMAIL_PASSWORD=your-app-password
```

## Usage

```bash
python scripts/send_email.py --to recipient@example.com --subject "Hello" --body "Message"
```

## Output

JSON: `{"status": "success"|"error", "message_id": "...", "error": "..."}`
