# Meta Social Media Skill (Facebook + Instagram)

Post to Facebook Pages and Instagram Business accounts via Meta Graph API.

## Overview

This skill enables the AI Employee to:
- Post to Facebook Pages
- Post to Instagram Business accounts
- Maintain history for both platforms
- Track campaigns across platforms

## Configuration

### Prerequisites

1. **Facebook Page** - You must have a Facebook Page
2. **Instagram Business Account** - Convert to Business and connect to Facebook Page
3. **Facebook App** - Create at https://developers.facebook.com

### Setup Steps

#### 1. Create Facebook App

1. Go to https://developers.facebook.com
2. Create a new app (Business type)
3. Add "Instagram Graph API" product
4. Add "Facebook Login" product

#### 2. Get Credentials

1. **App ID** - From App Dashboard
2. **App Secret** - From App Dashboard
3. **Page ID** - From your Facebook Page
4. **Instagram Account ID** - From Graph API Explorer

#### 3. Generate Access Token

Use Graph API Explorer to generate a long-lived Page Access Token with permissions:
- `pages_manage_posts`
- `pages_read_engagement`
- `instagram_basic`
- `instagram_content_publish`

### Environment Variables

Add to your `.env` file:

```bash
# Meta (Facebook/Instagram) API Credentials
META_APP_ID=your_app_id
META_APP_SECRET=your_app_secret
META_PAGE_ID=your_facebook_page_id
META_INSTAGRAM_ACCOUNT_ID=your_instagram_business_account_id
META_ACCESS_TOKEN=your_long_lived_page_access_token
```

### Install Dependencies

```bash
pip install requests
```

## Usage

### Post to Facebook

```python
from Core.meta_social_agent import post_facebook

# Simple text post
result = post_facebook("Hello from AI Employee!")

# Post with link
result = post_facebook(
    content="Check out our latest blog post!",
    link="https://example.com/blog"
)

# Post with image
result = post_facebook(
    content="New product launch!",
    photo_url="https://example.com/image.jpg",
    campaign="product_launch_2026"
)
```

### Post to Instagram

```python
from Core.meta_social_agent import post_instagram

# Post image with caption
result = post_instagram(
    caption="Beautiful day for a product shot! 📸",
    image_url="https://example.com/product.jpg",
    campaign="product_showcase"
)
```

### Cross-Platform Posting

```python
# Post to both platforms
content = "Exciting news! Our Q1 results are in."
image = "https://example.com/q1-results.jpg"

# Facebook
fb_result = post_facebook(content, photo_url=image, campaign="q1_results")

# Instagram
ig_result = post_instagram(content, image, campaign="q1_results")
```

### CLI Usage

```bash
# Post to Facebook
python Core/meta_social_agent.py facebook "Hello Facebook!"

# Post to Facebook with campaign
python Core/meta_social_agent.py facebook "New product!" product_launch

# Post to Instagram
python Core/meta_social_agent.py instagram "Great caption" "https://example.com/image.jpg"

# View statistics
python Core/meta_social_agent.py stats

# View Facebook history
python Core/meta_social_agent.py history facebook

# View Instagram history
python Core/meta_social_agent.py history instagram

# View both histories
python Core/meta_social_agent.py history
```

## Output Files

### Facebook History

Location: `AI_Employee_vault/Reports/facebook_history.md`

Contains:
- Table of all Facebook posts
- Post IDs and URLs
- Success/failure status
- Campaign tracking

### Instagram History

Location: `AI_Employee_vault/Reports/instagram_history.md`

Contains:
- Table of all Instagram posts
- Post IDs and URLs
- Success/failure status
- Campaign tracking

### Activity Log

Location: `Logs/social.log`

JSON-formatted log entries:
```json
{"timestamp": "2026-02-18T10:30:00", "platform": "facebook", "action": "post_facebook", "details": {...}}
```

## Integration

### With Ralph Wiggum Loop

```markdown
# Task: Post Product Announcement

- [ ] Draft social media content
- [ ] Prepare images
- [ ] Post to Facebook
- [ ] Post to Instagram
- [ ] Save to history files
- [ ] Update CEO briefing
```

### With Human Approval

For sensitive posts, use the approval workflow:

```python
# Create approval request
# ... human reviews and approves ...
# Post after approval
result = post_facebook(content, campaign="sensitive_announcement")
```

### With CEO Briefing

Social media activity is included in weekly reports:
- Total posts per platform
- Campaign performance
- Engagement metrics

## Content Guidelines

### Facebook

- **Text limit**: 63,206 characters (but shorter is better)
- **Image sizes**: 1200x630 (shared link), 1080x1080 (photo)
- **Best practices**: Include images, keep text concise

### Instagram

- **Caption limit**: 2,200 characters
- **Image requirements**: Must be publicly accessible URL
- **Aspect ratios**: 1:1 (square), 4:5 (portrait), 1.91:1 (landscape)
- **Hashtags**: Include relevant hashtags in caption

## Error Handling

The skill handles errors gracefully:

1. **Missing credentials**: Logs warning, returns error
2. **Invalid image URL**: Returns error with details
3. **API rate limits**: Returns error with retry suggestion
4. **Account not connected**: Returns setup instructions

## Troubleshooting

### "Credentials not configured"

Check that all environment variables are set in `.env`.

### "Invalid access token"

1. Verify token hasn't expired
2. Regenerate long-lived token from Graph API Explorer
3. Ensure all permissions are granted

### "Instagram account not connected"

1. Go to Facebook Page Settings
2. Connect Instagram Business account
3. Ensure account is Business (not Personal)

### "Image URL not accessible"

Ensure the image URL is publicly accessible (not behind auth).

## Best Practices

1. **Always use campaigns** for tracking
2. **Save history** for audit purposes
3. **Review content** before posting sensitive material
4. **Monitor logs** for errors
5. **Test with draft posts** first

## Example Task File

```markdown
---
type: social_media
priority: high
campaign: holiday_promotion
platforms:
  - facebook
  - instagram
---

# Post Holiday Promotion

## Content

**Facebook**: "🎄 Holiday Sale! 50% off all products. Shop now: example.com"
**Instagram**: "Holiday magic awaits ✨ #HolidaySale #Shopping"

## Assets

- Image URL: https://example.com/holiday-promo.jpg
- Link: https://example.com/shop

## Approval

Requires marketing team approval before posting.
```
