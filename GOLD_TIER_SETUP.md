# Gold Tier Setup Guide

Complete setup instructions for all Gold Tier integrations.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Twitter/X Integration](#twitterx-integration)
3. [Facebook/Instagram Integration](#facebookinstagram-integration)
4. [Odoo Accounting Integration](#odoo-accounting-integration)
5. [Personal Domain Setup](#personal-domain-setup)
6. [Testing & Verification](#testing--verification)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Python Packages

```bash
pip install -r requirements.txt
```

### Environment Variables

```bash
# Copy the template
cp .env.example .env

# Edit with your credentials
nano .env
```

---

## Twitter/X Integration

### Step 1: Get Twitter API Credentials

1. **Apply for Developer Account**
   - Go to https://developer.twitter.com
   - Click "Apply for a developer account"
   - Fill out the application form
   - Wait for approval (usually 1-3 days)

2. **Create a Project and App**
   - Once approved, go to Developer Portal
   - Click "Create Project"
   - Enter project name and description
   - Click "Create App"

3. **Get API Keys**
   - Go to your App dashboard
   - Click "Keys and Tokens"
   - Generate:
     - API Key (Consumer Key)
     - API Key Secret (Consumer Secret)
     - Access Token
     - Access Token Secret
     - Bearer Token

4. **Configure Environment Variables**

Add to `.env`:
```bash
TWITTER_API_KEY=your_api_key_here
TWITTER_API_SECRET=your_api_secret_here
TWITTER_ACCESS_TOKEN=your_access_token_here
TWITTER_ACCESS_TOKEN_SECRET=your_access_token_secret_here
TWITTER_BEARER_TOKEN=your_bearer_token_here
```

### Step 2: Test Twitter Integration

```bash
# Check stats (will show 0 initially)
python3 Core/twitter_agent.py stats

# Post a test tweet
python3 Core/twitter_agent.py post "Testing AI Employee Twitter integration! 🚀"

# View history
python3 Core/twitter_agent.py history
```

---

## Facebook/Instagram Integration

### Step 1: Create Facebook App

1. **Go to Facebook Developers**
   - Visit https://developers.facebook.com
   - Click "My Apps" → "Create App"

2. **Select App Type**
   - Choose "Business"
   - Enter app name: "AI Employee Social"
   - Enter contact email
   - Click "Create App"

3. **Add Instagram Graph API**
   - In app dashboard, click "Add Product"
   - Find "Instagram Graph API"
   - Click "Set Up"

4. **Add Facebook Login**
   - Add "Facebook Login" product
   - Configure OAuth redirect URI (can be placeholder)

### Step 2: Configure Facebook Page

1. **Connect Your Page**
   - Go to your Facebook Page
   - Settings → Connected Apps
   - Connect your app

2. **Get Page ID**
   - Go to your Page
   - About section → Page ID
   - Copy the ID

### Step 3: Configure Instagram Business

1. **Convert to Business Account**
   - Open Instagram app
   - Settings → Account → Switch to Professional Account
   - Select "Business"
   - Connect to your Facebook Page

2. **Get Instagram Account ID**
   - Use Graph API Explorer:
   ```
   GET https://graph.facebook.com/v19.0/me/accounts
   ```
   - Find your page ID and get connected Instagram account

### Step 4: Generate Access Token

1. **Use Graph API Explorer**
   - Go to https://developers.facebook.com/tools/explorer
   - Select your app
   - Get User Token with permissions:
     - `pages_manage_posts`
     - `pages_read_engagement`
     - `instagram_basic`
     - `instagram_content_publish`

2. **Exchange for Long-Lived Token**
   ```bash
   curl -G "https://graph.facebook.com/v19.0/oauth/access_token" \
     -d "grant_type=fb_exchange_token" \
     -d "client_id=YOUR_APP_ID" \
     -d "client_secret=YOUR_APP_SECRET" \
     -d "fb_exchange_token=SHORT_LIVED_TOKEN"
   ```

### Step 5: Configure Environment Variables

Add to `.env`:
```bash
META_APP_ID=your_app_id
META_APP_SECRET=your_app_secret
META_PAGE_ID=your_facebook_page_id
META_INSTAGRAM_ACCOUNT_ID=your_instagram_account_id
META_ACCESS_TOKEN=your_long_lived_access_token
```

### Step 6: Test Integration

```bash
# Check stats
python3 Core/meta_social_agent.py stats

# Post to Facebook
python3 Core/meta_social_agent.py facebook "Testing Facebook integration! 📘"

# Post to Instagram (need public image URL)
python3 Core/meta_social_agent.py instagram "Testing Instagram! 📸" "https://example.com/test.jpg"

# View history
python3 Core/meta_social_agent.py history
```

---

## Odoo Accounting Integration

### Step 1: Install Odoo 19+ Community

```bash
# Using Docker (recommended)
docker run -p 8069:8069 --name odoo -v odoo-data:/var/lib/odoo odoo:19.0

# Or install locally from https://www.odoo.com
```

### Step 2: Configure Odoo

1. **Enable Developer Mode**
   - Settings → Scroll down → Activate Developer Mode

2. **Create Database**
   - Go to http://localhost:8069
   - Create new database
   - Install "Invoicing" app

3. **Create API Key**
   - Settings → Users & Companies → Users
   - Select your user
   - Action → Change Password
   - Generate new API key

### Step 3: Configure Environment Variables

Add to `.env`:
```bash
ODOO_URL=http://localhost:8069
ODOO_DB=your_database_name
ODOO_USERNAME=admin
ODOO_API_KEY=your_api_key
```

### Step 4: Test Odoo Integration

```bash
# Start Odoo MCP server
python3 mcp/odoo_mcp/server.py

# Or test via Python
python3 -c "
from mcp.odoo_mcp.server import list_invoices
result = list_invoices(limit=5)
print(result)
"
```

---

## Personal Domain Setup

### Step 1: Initialize Personal Directory

```bash
# Create directories (already created by setup)
mkdir -p AI_Employee_vault/Personal

# Initialize goals file
python3 Core/personal_task_handler.py list
```

### Step 2: Create Your First Personal Task

```bash
# Via CLI
python3 Core/personal_task_handler.py create "Morning exercise" fitness high

# Or create manually
cat > AI_Employee_vault/Personal/task_exercise.md << 'EOF'
---
type: personal_task
category: fitness
priority: high
status: pending
created_at: 2026-02-18
tags: [health, daily]
---

# Daily Exercise Routine

Complete 30 minutes of exercise.

## Steps
- [ ] Warm up (5 min)
- [ ] Main workout (20 min)
- [ ] Cool down (5 min)
EOF
```

### Step 3: View Personal Statistics

```bash
# View summary
python3 Core/personal_task_handler.py summary

# View statistics
python3 Core/personal_task_handler.py stats

# Generate weekly report
python3 Core/personal_task_handler.py weekly
```

---

## Testing & Verification

### Full System Test

```bash
# Run scheduler status
python3 silver_scheduler.py --status

# Expected output should show:
# - Personal Tasks count
# - Twitter History: ✅
# - Facebook History: ✅
# - Instagram History: ✅
# - Gold Tier: ✅ Enabled
```

### Integration Test Script

```bash
#!/bin/bash
echo "=== Gold Tier Integration Test ==="

# Test Twitter
echo "Testing Twitter..."
python3 Core/twitter_agent.py stats

# Test Meta
echo "Testing Meta (Facebook/Instagram)..."
python3 Core/meta_social_agent.py stats

# Test Personal
echo "Testing Personal Tasks..."
python3 Core/personal_task_handler.py summary

# Test Scheduler
echo "Testing Scheduler..."
python3 silver_scheduler.py --status

echo "=== Test Complete ==="
```

---

## Troubleshooting

### Twitter Issues

**Problem:** "tweepy not installed"
```bash
pip install tweepy
```

**Problem:** "Authentication failed"
- Verify all 5 credentials are set
- Check token expiration
- Regenerate tokens if needed

### Facebook/Instagram Issues

**Problem:** "Credentials not configured"
- Verify all META_* environment variables
- Ensure access token is long-lived

**Problem:** "Instagram account not connected"
- Go to Facebook Page Settings
- Connect Instagram Business account
- Ensure account type is Business (not Personal)

### Odoo Issues

**Problem:** "Connection refused"
- Verify Odoo is running: `docker ps | grep odoo`
- Check URL and port (default: 8069)

**Problem:** "Authentication failed"
- Verify database name
- Check API key is correct
- Ensure user has proper permissions

### Personal Task Issues

**Problem:** "Directory not found"
```bash
mkdir -p AI_Employee_vault/Personal
```

**Problem:** "No tasks found"
- Ensure task files have `.md` extension
- Check files are in correct directory

---

## Quick Reference

### Environment Variables Checklist

```bash
# Twitter (5 variables)
TWITTER_API_KEY=
TWITTER_API_SECRET=
TWITTER_ACCESS_TOKEN=
TWITTER_ACCESS_TOKEN_SECRET=
TWITTER_BEARER_TOKEN=

# Meta (5 variables)
META_APP_ID=
META_APP_SECRET=
META_PAGE_ID=
META_INSTAGRAM_ACCOUNT_ID=
META_ACCESS_TOKEN=

# Odoo (4 variables)
ODOO_URL=
ODOO_DB=
ODOO_USERNAME=
ODOO_API_KEY=
```

### Command Reference

```bash
# Social Media
python3 Core/twitter_agent.py post "message" [campaign]
python3 Core/meta_social_agent.py facebook "message" [campaign]
python3 Core/meta_social_agent.py instagram "caption" "image_url" [campaign]

# Personal Tasks
python3 Core/personal_task_handler.py create "title" [category] [priority]
python3 Core/personal_task_handler.py complete "filename"
python3 Core/personal_task_handler.py weekly

# Status
python3 silver_scheduler.py --status
python3 Core/twitter_agent.py stats
python3 Core/meta_social_agent.py stats
python3 Core/personal_task_handler.py summary
```

---

## Next Steps

1. **Configure all credentials** in `.env`
2. **Test each integration** individually
3. **Run full system test**
4. **Start scheduler** in daemon mode
5. **Monitor logs** for errors
6. **Generate first CEO briefing** with Gold Tier data

---

*For more details, see PROJECT_ASSESSMENT.md and individual skill documentation.*
