# Social Summary Skill

## Overview

Logs LinkedIn post activity and maintains a centralized social media activity log. After each LinkedIn post, the skill saves a summary to `AI_Employee_vault/Reports/Social_logs.md` including platform, content, and date.

## Configuration

| Setting | Value |
|---------|-------|
| **Log File** | `AI_Employee_vault/Reports/Social_logs.md` |
| **Action Log** | `Logs/action.log` |
| **Default Platform** | linkedin |
| **Supported Platforms** | linkedin, twitter, facebook, instagram |

## Features

- **Automatic Logging**: Posts logged automatically after LinkedIn execution
- **Content Tracking**: Stores post content preview
- **Platform Support**: Multiple social media platforms
- **Status Tracking**: Published, scheduled, draft, failed
- **Summary Statistics**: Total posts, platform breakdown, monthly stats
- **Approval Integration**: Processes approved LinkedIn posts automatically

## Usage

### Run as Script

```bash
# Show summary
python Core/social_summary.py --summary

# Log a new post
python Core/social_summary.py --log "Post content here" --platform linkedin

# Log with additional details
python Core/social_summary.py --log "Content" --platform linkedin --status published --visibility public

# Export full report
python Core/social_summary.py --export

# Process recent approved posts
python Core/social_summary.py --process-approvals
```

### Call from Python Code

```python
from Core.social_summary import (
    log_social_post,
    log_linkedin_post_from_approval,
    process_recent_approvals,
    get_social_summary
)

# Log a LinkedIn post
result = log_social_post(
    content="Excited to announce our new product!",
    platform="linkedin",
    status="published",
    visibility="public",
    notes="Product launch announcement"
)

# Process approved posts
results = process_recent_approvals()

# Get summary
summary = get_social_summary()
```

### Call from MCP Executor

The skill integrates with the MCP executor for automatic logging:

```python
# In mcp_execute.py, after successful LinkedIn post
from Core.social_summary import log_social_post

# Log the post
log_social_post(
    content=params.get('content'),
    platform="linkedin",
    status="published",
    post_id=result.get('post_id'),
    visibility=params.get('visibility')
)
```

## Workflow

### Post Logging Flow

```
┌─────────────────────────────────────────────────────────────┐
│  📱 LinkedIn Post Executed via MCP                          │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  1. EXTRACT: Get content, visibility, post_id from result   │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  2. CREATE: Build post entry with timestamp                 │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  3. SAVE: Append to Social_logs.md                          │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  4. UPDATE: Refresh summary statistics                      │
└─────────────────────────────────────────────────────────────┘
```

### Approval Processing Flow

```
┌─────────────────────────────────────────────────────────────┐
│  📋 Scan Needs_Approval/*.approved files                    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  For each file:                                             │
│  - Check if action_type is post_linkedin                    │
│  - Extract content and metadata                             │
│  - Check if already logged                                  │
│  - Log if not already recorded                              │
└─────────────────────────────────────────────────────────────┘
```

## Log File Structure

The `Social_logs.md` file includes:

### Frontmatter (JSON)
```json
{
  "posts": [
    {
      "id": "post_20260217150000_ab12",
      "date": "2026-02-17T15:00:00",
      "platform": "linkedin",
      "content": "Post content here...",
      "status": "published",
      "post_id": "req_20260217_150000",
      "visibility": "public"
    }
  ],
  "total_posts": 10,
  "platforms": {
    "linkedin": 8,
    "twitter": 2
  },
  "last_updated": "2026-02-17T15:00:00"
}
```

### Summary Table
| Metric | Value |
|--------|-------|
| Total Posts | 10 |
| Platforms Used | 2 |

### Posts by Platform
- **LINKEDIN:** 8 posts
- **TWITTER:** 2 posts

### Recent Posts Table
| Date | Platform | Content | Status |
|------|----------|---------|--------|
| 2026-02-17 | LINKEDIN | Excited to announce... | ✅ |

### Monthly Statistics
| Month | Posts |
|-------|-------|
| 2026-02 | 10 |

## Post Status Values

| Status | Description |
|--------|-------------|
| **published** | Post is live on platform |
| **scheduled** | Post scheduled for future |
| **draft** | Post saved as draft |
| **failed** | Post failed to publish |

## Supported Platforms

| Platform | Value |
|----------|-------|
| LinkedIn | linkedin |
| Twitter | twitter |
| Facebook | facebook |
| Instagram | instagram |
| Other | other |

## Integration Points

| Component | Integration |
|-----------|-------------|
| **MCP Executor** | Logs posts after successful execution |
| **Human Approval** | Processes approved post requests |
| **Silver Scheduler** | Can run periodic summary updates |
| **CEO Briefing** | Provides social media metrics |

## Files

| File | Purpose |
|------|---------|
| `Core/social_summary.py` | Main skill script |
| `SKILL.md` | This documentation |
| `AI_Employee_vault/Reports/Social_logs.md` | Social activity log |
| `Logs/action.log` | Action reference log |

## API Reference

### log_social_post()

```python
log_social_post(
    content: str,           # Post content (required)
    platform: str,          # Platform name (default: linkedin)
    status: str,            # Post status (default: published)
    post_id: str,           # Platform post ID (optional)
    visibility: str,        # Visibility setting (optional)
    notes: str              # Additional notes (optional)
) -> Dict
```

### process_recent_approvals()

```python
process_recent_approvals() -> Dict
# Returns: {processed: int, logged: int, errors: int, details: list}
```

### get_social_summary()

```python
get_social_summary() -> Dict
# Returns: {total_posts, platforms, this_month_posts, recent_posts, last_updated}
```

## Output Locations

| Output | Location |
|--------|----------|
| Social log | `AI_Employee_vault/Reports/Social_logs.md` |
| Action log | `Logs/action.log` |

## Example Session

```
$ python Core/social_summary.py --log "Just launched our new AI employee!" --platform linkedin

[SUCCESS] Logged linkedin post: Just launched our new AI employee...
[SUCCESS] Social log saved: Social_logs.md

============================================================
Post Logged Successfully
============================================================
{
  "success": true,
  "post_id": "post_20260217150000_ab12",
  "log_file": "AI_Employee_vault/Reports/Social_logs.md"
}
```

## Best Practices

1. **Log immediately**: Log posts right after successful execution
2. **Include post_id**: Store platform post ID for reference
3. **Set visibility**: Record visibility settings for compliance
4. **Regular reviews**: Check Social_logs.md for accuracy
5. **Process approvals**: Run `--process-approvals` after approval cycles
