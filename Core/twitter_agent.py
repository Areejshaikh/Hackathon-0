#!/usr/bin/env python3
"""
Twitter/X Agent - Post tweets and manage Twitter activity

Capabilities:
- post_tweet: Publish a tweet to Twitter/X
- save_tweet_history: Log tweets to vault for audit

Environment Variables Required:
- TWITTER_API_KEY: Twitter API Key
- TWITTER_API_SECRET: Twitter API Secret
- TWITTER_ACCESS_TOKEN: Twitter Access Token
- TWITTER_ACCESS_TOKEN_SECRET: Twitter Access Token Secret
- TWITTER_BEARER_TOKEN: Twitter Bearer Token (for API v2)

Note: Uses tweepy library for Twitter API v2 integration
"""

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List

# Try to import tweepy, handle if not available
try:
    import tweepy
    TWEEPY_AVAILABLE = True
except ImportError:
    TWEEPY_AVAILABLE = False
    print("Warning: tweepy not installed. Twitter posts will be logged only.")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("twitter-agent")

# Base directories
BASE_DIR = Path(__file__).resolve().parents[2]
VAULT_DIR = BASE_DIR / "AI_Employee_vault"
REPORTS_DIR = VAULT_DIR / "Reports"
LOGS_DIR = BASE_DIR / "Logs"

# File paths
TWITTER_LOG = LOGS_DIR / "twitter.log"
TWITTER_HISTORY = REPORTS_DIR / "twitter_history.md"


# =============================================================================
# TWITTER CLIENT
# =============================================================================

class TwitterClient:
    """Client for Twitter API v2."""

    def __init__(self):
        self.api_key = os.getenv("TWITTER_API_KEY")
        self.api_secret = os.getenv("TWITTER_API_SECRET")
        self.access_token = os.getenv("TWITTER_ACCESS_TOKEN")
        self.access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
        self.bearer_token = os.getenv("TWITTER_BEARER_TOKEN")

        self.client = None
        self.api = None

        if TWEEPY_AVAILABLE:
            self._initialize_client()

    def _initialize_client(self):
        """Initialize Twitter API client."""
        if not all([self.api_key, self.api_secret, self.access_token, self.access_token_secret]):
            logger.warning("Twitter credentials not fully configured")
            return

        try:
            # OAuth 1.0a User Context
            self.client = tweepy.Client(
                bearer_token=self.bearer_token,
                consumer_key=self.api_key,
                consumer_secret=self.api_secret,
                access_token=self.access_token,
                access_token_secret=self.access_token_secret,
                wait_on_rate_limit=True
            )

            # API v1.1 for media uploads
            auth = tweepy.OAuth1UserHandler(
                self.api_key, self.api_secret,
                self.access_token, self.access_token_secret
            )
            self.api = tweepy.API(auth)

            # Verify credentials
            me = self.client.get_me()
            if me.data:
                logger.info(f"Twitter authenticated as: @{me.data.username}")

        except Exception as e:
            logger.error(f"Failed to initialize Twitter client: {e}")
            self.client = None
            self.api = None

    def post_tweet(self, text: str, media_paths: List[str] = None) -> Dict:
        """
        Post a tweet to Twitter.

        Args:
            text: Tweet text (max 280 characters for standard)
            media_paths: Optional list of image/video paths to attach

        Returns:
            Result dictionary with tweet details
        """
        result = {
            "success": False,
            "tweet_id": None,
            "tweet_url": None,
            "text": text,
            "posted_at": None,
            "error": None
        }

        if not TWEEPY_AVAILABLE or not self.client:
            logger.warning("Twitter client not available - logging only")
            result["error"] = "Twitter client not configured"
            return result

        try:
            # Check text length
            if len(text) > 280:
                logger.warning(f"Tweet text truncated from {len(text)} to 280 chars")
                text = text[:277] + "..."

            # Handle media attachments
            media_ids = []
            if media_paths and self.api:
                for media_path in media_paths:
                    try:
                        media = self.api.media_upload(media_path)
                        media_ids.append(media.media_id)
                        logger.info(f"Uploaded media: {media_path}")
                    except Exception as e:
                        logger.error(f"Failed to upload media {media_path}: {e}")

            # Post tweet
            if media_ids:
                response = self.client.create_tweet(text=text, media_ids=media_ids)
            else:
                response = self.client.create_tweet(text=text)

            if response.data:
                tweet_id = response.data["id"]
                result["success"] = True
                result["tweet_id"] = tweet_id
                result["tweet_url"] = f"https://twitter.com/user/status/{tweet_id}"
                result["posted_at"] = datetime.now().isoformat()

                logger.info(f"Tweet posted: ID={tweet_id}")

        except Exception as e:
            logger.error(f"Failed to post tweet: {e}")
            result["error"] = str(e)

        return result

    def get_user_info(self) -> Optional[Dict]:
        """Get current user info."""
        if not self.client:
            return None

        try:
            me = self.client.get_me()
            if me.data:
                return {
                    "id": me.data.id,
                    "username": me.data.username,
                    "name": me.data.name
                }
        except Exception as e:
            logger.error(f"Failed to get user info: {e}")

        return None


# =============================================================================
# LOGGING AND HISTORY
# =============================================================================

def ensure_directories():
    """Ensure required directories exist."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def log_tweet_activity(action: str, details: Dict) -> None:
    """Log Twitter activity to file."""
    ensure_directories()
    timestamp = datetime.now().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "action": action,
        "details": details
    }

    with open(TWITTER_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")


def save_tweet_to_history(tweet_result: Dict, campaign: str = None) -> Path:
    """
    Save tweet to history file in vault.

    Args:
        tweet_result: Result from post_tweet
        campaign: Optional campaign name

    Returns:
        Path to history file
    """
    ensure_directories()

    # Read existing history
    existing_content = ""
    tweets = []

    if TWITTER_HISTORY.exists():
        existing_content = TWITTER_HISTORY.read_text(encoding="utf-8")

        # Parse existing tweets
        for line in existing_content.split("\n"):
            if line.startswith("| 20"):
                parts = line.split("|")
                if len(parts) >= 5:
                    tweets.append({
                        "date": parts[1].strip(),
                        "text": parts[2].strip(),
                        "tweet_id": parts[3].strip(),
                        "status": parts[4].strip()
                    })

    # Add new tweet
    status = "✅ Posted" if tweet_result.get("success") else f"❌ Failed: {tweet_result.get('error', 'Unknown')}"
    tweets.insert(0, {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "text": tweet_result.get("text", "")[:100],
        "tweet_id": tweet_result.get("tweet_id", "N/A"),
        "status": status
    })

    # Build new history content
    content = f"""# Twitter/X Post History

**Last Updated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Campaign:** {campaign or "General"}

---

## Recent Tweets

| Date | Text | Tweet ID | Status |
|------|------|----------|--------|
"""

    for tweet in tweets[:50]:  # Keep last 50 tweets
        text_preview = tweet["text"].replace("|", "-")[:80]
        content += f"| {tweet['date']} | {text_preview} | {tweet['tweet_id']} | {tweet['status']} |\n"

    content += f"""

---

## Statistics

- **Total Tweets Logged:** {len(tweets)}
- **Last Tweet:** {tweets[0]['date'] if tweets else 'N/A'}
- **Last Status:** {tweets[0]['status'] if tweets else 'N/A'}

---

*Managed by AI Employee Twitter Agent*
"""

    TWITTER_HISTORY.write_text(content, encoding="utf-8")
    return TWITTER_HISTORY


# =============================================================================
# MAIN FUNCTIONS
# =============================================================================

def post_tweet(
    content: str,
    campaign: str = None,
    media_paths: List[str] = None,
    save_history: bool = True
) -> Dict:
    """
    Post a tweet and optionally save to history.

    Args:
        content: Tweet content
        campaign: Campaign name for tracking
        media_paths: Optional media file paths
        save_history: Whether to save to history file

    Returns:
        Result dictionary
    """
    logger.info(f"Posting tweet: {content[:50]}...")

    # Post to Twitter
    client = TwitterClient()
    result = client.post_tweet(content, media_paths)

    # Log activity
    log_tweet_activity("post_tweet", {
        "content": content,
        "campaign": campaign,
        "success": result.get("success"),
        "tweet_id": result.get("tweet_id")
    })

    # Save to history
    if save_history:
        history_path = save_tweet_to_history(result, campaign)
        result["history_file"] = str(history_path)
        logger.info(f"Tweet saved to history: {history_path}")

    return result


def get_twitter_stats() -> Dict:
    """Get Twitter activity statistics."""
    ensure_directories()

    stats = {
        "total_tweets": 0,
        "successful": 0,
        "failed": 0,
        "last_tweet": None,
        "last_status": None
    }

    if TWITTER_HISTORY.exists():
        content = TWITTER_HISTORY.read_text(encoding="utf-8")

        for line in content.split("\n"):
            if line.startswith("| 20"):
                stats["total_tweets"] += 1
                if "✅" in line:
                    stats["successful"] += 1
                elif "❌" in line:
                    stats["failed"] += 1

                if stats["last_tweet"] is None:
                    parts = line.split("|")
                    if len(parts) >= 5:
                        stats["last_tweet"] = parts[1].strip()
                        stats["last_status"] = parts[4].strip()

    return stats


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def main():
    """Main entry point for CLI usage."""
    if len(sys.argv) < 2:
        print("Usage: python twitter_agent.py <command> [args]")
        print("")
        print("Commands:")
        print("  post <content> [campaign]  - Post a tweet")
        print("  stats                      - Show Twitter statistics")
        print("  history                    - Show tweet history")
        sys.exit(1)

    command = sys.argv[1]

    try:
        if command == "post":
            if len(sys.argv) < 3:
                print("Usage: python twitter_agent.py post <content> [campaign]")
                sys.exit(1)

            content = sys.argv[2]
            campaign = sys.argv[3] if len(sys.argv) > 3 else None

            result = post_tweet(content, campaign)

            print("\n=== Tweet Result ===")
            print(f"Success: {result.get('success', False)}")
            if result.get("success"):
                print(f"Tweet ID: {result.get('tweet_id')}")
                print(f"URL: {result.get('tweet_url')}")
                print(f"Posted at: {result.get('posted_at')}")
            else:
                print(f"Error: {result.get('error')}")
            print(f"History: {result.get('history_file', 'N/A')}")

        elif command == "stats":
            stats = get_twitter_stats()
            print("\n=== Twitter Statistics ===")
            print(f"Total Tweets: {stats['total_tweets']}")
            print(f"Successful: {stats['successful']}")
            print(f"Failed: {stats['failed']}")
            print(f"Last Tweet: {stats['last_tweet'] or 'N/A'}")
            print(f"Last Status: {stats['last_status'] or 'N/A'}")

        elif command == "history":
            if TWITTER_HISTORY.exists():
                print(TWITTER_HISTORY.read_text(encoding="utf-8"))
            else:
                print("No tweet history found.")

        else:
            print(f"Unknown command: {command}")
            sys.exit(1)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
