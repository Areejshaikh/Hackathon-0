# Twitter Post Skill

Post tweets to Twitter/X and maintain history in the AI Employee vault.

## Overview

This skill enables the AI Employee to:
- Post tweets to Twitter/X
- Save tweet history to vault for audit
- Track campaigns and analytics

## Configuration

### Environment Variables

Add to your `.env` file:

```bash
# Twitter API Credentials (get from https://developer.twitter.com)
TWITTER_API_KEY=your_api_key
TWITTER_API_SECRET=your_api_secret
TWITTER_ACCESS_TOKEN=your_access_token
TWITTER_ACCESS_TOKEN_SECRET=your_access_token_secret
TWITTER_BEARER_TOKEN=your_bearer_token
```

### Install Dependencies

```bash
pip install tweepy
```

## Usage

### Post a Tweet

```python
from Core.twitter_agent import post_tweet

# Simple tweet
result = post_tweet("Hello from AI Employee!")

# Tweet with campaign tracking
result = post_tweet(
    content="Excited to announce our new product launch! 🚀",
    campaign="product_launch_2026"
)

# Tweet with image
result = post_tweet(
    content="Check out our latest update!",
    media_paths=["/path/to/image.png"]
)
```

### Using MCP Server (via Claude)

When the Twitter MCP server is configured, Claude can post tweets directly:

```
Please post a tweet about our new feature release
```

### CLI Usage

```bash
# Post a tweet
python Core/twitter_agent.py post "Hello from AI Employee!"

# Post with campaign
python Core/twitter_agent.py post "New product launch!" product_launch

# View statistics
python Core/twitter_agent.py stats

# View history
python Core/twitter_agent.py history
```

## Output Files

### Tweet History

Location: `AI_Employee_vault/Reports/twitter_history.md`

Contains:
- Table of all posted tweets
- Tweet IDs and URLs
- Success/failure status
- Campaign tracking

### Activity Log

Location: `Logs/twitter.log`

JSON-formatted log entries for each action:
```json
{"timestamp": "2026-02-18T10:30:00", "action": "post_tweet", "details": {...}}
```

## Integration

### With Ralph Wiggum Loop

The Twitter agent integrates with the autonomous task loop:

```markdown
# Task: Post Product Launch Tweet

- [ ] Draft tweet content
- [ ] Review with marketing team
- [ ] Post to Twitter using twitter_agent
- [ ] Save to history
- [ ] Log in social media report
```

### With CEO Briefing

Twitter activity is included in weekly CEO briefings:
- Total tweets posted
- Campaign performance
- Engagement metrics (if available)

## Error Handling

The skill handles errors gracefully:

1. **Missing credentials**: Logs warning, saves to history only
2. **API rate limits**: Waits and retries
3. **Invalid content**: Truncates to 280 characters
4. **Media upload failures**: Posts text-only tweet

## Best Practices

1. **Character limit**: Keep tweets under 280 characters
2. **Media**: Use images/videos for better engagement
3. **Campaigns**: Always tag tweets with campaign names
4. **Review**: Use human approval for sensitive posts
5. **Audit**: Check history file regularly

## Example Task File

```markdown
---
type: social_media
priority: high
campaign: q1_marketing
---

# Post Q1 Marketing Tweet

## Content

Please post a tweet about our Q1 achievements.

## Key Points

- Revenue growth of 25%
- New team members
- Product launches

## Approval

Requires approval from marketing team before posting.
```

## Troubleshooting

### "Twitter client not configured"

Check that all environment variables are set correctly.

### "tweepy not installed"

Install tweepy: `pip install tweepy`

### Authentication errors

Verify your Twitter API credentials at https://developer.twitter.com

### Rate limiting

Twitter API has rate limits. Wait before posting more tweets.
