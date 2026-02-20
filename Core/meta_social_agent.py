#!/usr/bin/env python3
"""
Facebook & Instagram Agent - Meta Social Media Integration

Capabilities:
- post_facebook: Post to Facebook Page
- post_instagram: Post to Instagram Business account
- log_activity: Log all social media activity

Environment Variables Required:
- META_APP_ID: Facebook App ID
- META_APP_SECRET: Facebook App Secret
- META_PAGE_ID: Facebook Page ID
- META_INSTAGRAM_ACCOUNT_ID: Instagram Business Account ID
- META_ACCESS_TOKEN: Long-lived Facebook Page Access Token

Note: Requires Facebook Page and Instagram Business account connected
"""

import os
import sys
import json
import logging
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("meta-social-agent")

# Base directories
BASE_DIR = Path(__file__).resolve().parents[2]
VAULT_DIR = BASE_DIR / "AI_Employee_vault"
REPORTS_DIR = VAULT_DIR / "Reports"
LOGS_DIR = BASE_DIR / "Logs"

# File paths
SOCIAL_LOG = LOGS_DIR / "social.log"
FACEBOOK_HISTORY = REPORTS_DIR / "facebook_history.md"
INSTAGRAM_HISTORY = REPORTS_DIR / "instagram_history.md"


# =============================================================================
# META GRAPH API CLIENT
# =============================================================================

class MetaSocialClient:
    """Client for Meta (Facebook/Instagram) Graph API."""

    GRAPH_API_VERSION = "v19.0"
    GRAPH_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

    def __init__(self):
        self.app_id = os.getenv("META_APP_ID")
        self.app_secret = os.getenv("META_APP_SECRET")
        self.page_id = os.getenv("META_PAGE_ID")
        self.instagram_account_id = os.getenv("META_INSTAGRAM_ACCOUNT_ID")
        self.access_token = os.getenv("META_ACCESS_TOKEN")

        self.session = requests.Session()

    def _make_request(self, endpoint: str, data: Dict = None,
                      method: str = "POST") -> Dict:
        """Make a request to Graph API."""
        url = f"{self.GRAPH_URL}/{endpoint}"

        params = {"access_token": self.access_token}
        if data:
            params.update(data)

        try:
            if method == "POST":
                response = self.session.post(url, data=params, timeout=30)
            else:
                response = self.session.get(url, params=params, timeout=30)

            response.raise_for_status()
            result = response.json()

            if "error" in result:
                logger.error(f"Graph API error: {result['error']}")
                raise Exception(f"Graph API error: {result['error'].get('message', 'Unknown error')}")

            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise Exception(f"Request failed: {e}")

    def post_facebook(self, message: str, link: str = None,
                      photo_url: str = None) -> Dict:
        """
        Post to Facebook Page.

        Args:
            message: Post message/content
            link: Optional link to share
            photo_url: Optional photo URL to attach

        Returns:
            Result dictionary with post details
        """
        result = {
            "success": False,
            "post_id": None,
            "post_url": None,
            "message": message,
            "posted_at": None,
            "error": None
        }

        if not all([self.page_id, self.access_token]):
            logger.warning("Facebook credentials not configured")
            result["error"] = "Facebook credentials not configured"
            return result

        try:
            endpoint = f"{self.page_id}/feed"
            data = {"message": message}

            if link:
                data["link"] = link

            if photo_url:
                data["photo"] = photo_url

            response = self._make_request(endpoint, data)

            if response.get("id"):
                post_id = response["id"]
                result["success"] = True
                result["post_id"] = post_id
                result["post_url"] = f"https://facebook.com/{self.page_id}/posts/{post_id.split('_')[1] if '_' in post_id else post_id}"
                result["posted_at"] = datetime.now().isoformat()

                logger.info(f"Facebook post created: ID={post_id}")

        except Exception as e:
            logger.error(f"Failed to post to Facebook: {e}")
            result["error"] = str(e)

        return result

    def post_instagram(self, caption: str, image_url: str,
                       is_carousel: bool = False) -> Dict:
        """
        Post to Instagram Business account.

        Args:
            caption: Post caption
            image_url: URL of image to post
            is_carousel: Whether this is a carousel post

        Returns:
            Result dictionary with post details
        """
        result = {
            "success": False,
            "post_id": None,
            "post_url": None,
            "caption": caption,
            "posted_at": None,
            "error": None
        }

        if not all([self.instagram_account_id, self.access_token]):
            logger.warning("Instagram credentials not configured")
            result["error"] = "Instagram credentials not configured"
            return result

        try:
            # Step 1: Create media container
            container_endpoint = f"{self.instagram_account_id}/media"
            container_data = {
                "image_url": image_url,
                "caption": caption,
            }

            if is_carousel:
                container_data["media_type"] = "CAROUSEL"

            container_response = self._make_request(container_endpoint, container_data)

            if not container_response.get("id"):
                raise Exception("Failed to create media container")

            creation_id = container_response["id"]
            logger.info(f"Instagram media container created: ID={creation_id}")

            # Step 2: Publish the media
            publish_endpoint = f"{self.instagram_account_id}/media_publish"
            publish_data = {"creation_id": creation_id}

            publish_response = self._make_request(publish_endpoint, publish_data)

            if publish_response.get("id"):
                post_id = publish_response["id"]
                result["success"] = True
                result["post_id"] = post_id
                result["post_url"] = f"https://instagram.com/p/{post_id}"
                result["posted_at"] = datetime.now().isoformat()

                logger.info(f"Instagram post created: ID={post_id}")

        except Exception as e:
            logger.error(f"Failed to post to Instagram: {e}")
            result["error"] = str(e)

        return result

    def get_page_info(self) -> Optional[Dict]:
        """Get Facebook Page info."""
        if not self.page_id:
            return None

        try:
            endpoint = self.page_id
            params = {"access_token": self.access_token, "fields": "name,username,category"}

            response = self.session.get(
                f"{self.GRAPH_URL}/{endpoint}",
                params=params,
                timeout=30
            )

            if response.status_code == 200:
                return response.json()

        except Exception as e:
            logger.error(f"Failed to get page info: {e}")

        return None

    def get_instagram_info(self) -> Optional[Dict]:
        """Get Instagram account info."""
        if not self.instagram_account_id:
            return None

        try:
            endpoint = self.instagram_account_id
            params = {
                "access_token": self.access_token,
                "fields": "username,biography,followers_count,media_count"
            }

            response = self.session.get(
                f"{self.GRAPH_URL}/{endpoint}",
                params=params,
                timeout=30
            )

            if response.status_code == 200:
                return response.json()

        except Exception as e:
            logger.error(f"Failed to get Instagram info: {e}")

        return None


# =============================================================================
# LOGGING AND HISTORY
# =============================================================================

def ensure_directories():
    """Ensure required directories exist."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def log_social_activity(platform: str, action: str, details: Dict) -> None:
    """Log social media activity to file."""
    ensure_directories()
    timestamp = datetime.now().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "platform": platform,
        "action": action,
        "details": details
    }

    with open(SOCIAL_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")


def save_facebook_post_to_history(post_result: Dict, campaign: str = None) -> Path:
    """Save Facebook post to history file."""
    ensure_directories()

    # Read existing history
    existing_content = ""
    posts = []

    if FACEBOOK_HISTORY.exists():
        existing_content = FACEBOOK_HISTORY.read_text(encoding="utf-8")

        for line in existing_content.split("\n"):
            if line.startswith("| 20"):
                parts = line.split("|")
                if len(parts) >= 5:
                    posts.append({
                        "date": parts[1].strip(),
                        "content": parts[2].strip(),
                        "post_id": parts[3].strip(),
                        "status": parts[4].strip()
                    })

    # Add new post
    status = "✅ Posted" if post_result.get("success") else f"❌ Failed: {post_result.get('error', 'Unknown')}"
    posts.insert(0, {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "content": post_result.get("message", "")[:100],
        "post_id": post_result.get("post_id", "N/A"),
        "status": status
    })

    # Build new history content
    content = f"""# Facebook Post History

**Last Updated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Campaign:** {campaign or "General"}

---

## Recent Posts

| Date | Content | Post ID | Status |
|------|---------|---------|--------|
"""

    for post in posts[:50]:
        content_preview = post["content"].replace("|", "-")[:80]
        content += f"| {post['date']} | {content_preview} | {post['post_id']} | {post['status']} |\n"

    content += f"""

---

## Statistics

- **Total Posts Logged:** {len(posts)}
- **Last Post:** {posts[0]['date'] if posts else 'N/A'}
- **Last Status:** {posts[0]['status'] if posts else 'N/A'}

---

*Managed by AI Employee Facebook Agent*
"""

    FACEBOOK_HISTORY.write_text(content, encoding="utf-8")
    return FACEBOOK_HISTORY


def save_instagram_post_to_history(post_result: Dict, campaign: str = None) -> Path:
    """Save Instagram post to history file."""
    ensure_directories()

    existing_content = ""
    posts = []

    if INSTAGRAM_HISTORY.exists():
        existing_content = INSTAGRAM_HISTORY.read_text(encoding="utf-8")

        for line in existing_content.split("\n"):
            if line.startswith("| 20"):
                parts = line.split("|")
                if len(parts) >= 5:
                    posts.append({
                        "date": parts[1].strip(),
                        "caption": parts[2].strip(),
                        "post_id": parts[3].strip(),
                        "status": parts[4].strip()
                    })

    status = "✅ Posted" if post_result.get("success") else f"❌ Failed: {post_result.get('error', 'Unknown')}"
    posts.insert(0, {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "caption": post_result.get("caption", "")[:100],
        "post_id": post_result.get("post_id", "N/A"),
        "status": status
    })

    content = f"""# Instagram Post History

**Last Updated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Campaign:** {campaign or "General"}

---

## Recent Posts

| Date | Caption | Post ID | Status |
|------|---------|---------|--------|
"""

    for post in posts[:50]:
        caption_preview = post["caption"].replace("|", "-")[:80]
        content += f"| {post['date']} | {caption_preview} | {post['post_id']} | {post['status']} |\n"

    content += f"""

---

## Statistics

- **Total Posts Logged:** {len(posts)}
- **Last Post:** {posts[0]['date'] if posts else 'N/A'}
- **Last Status:** {posts[0]['status'] if posts else 'N/A'}

---

*Managed by AI Employee Instagram Agent*
"""

    INSTAGRAM_HISTORY.write_text(content, encoding="utf-8")
    return INSTAGRAM_HISTORY


# =============================================================================
# MAIN FUNCTIONS
# =============================================================================

def post_facebook(
    content: str,
    link: str = None,
    photo_url: str = None,
    campaign: str = None,
    save_history: bool = True
) -> Dict:
    """
    Post to Facebook and optionally save to history.

    Args:
        content: Post content/message
        link: Optional link to share
        photo_url: Optional photo URL
        campaign: Campaign name for tracking
        save_history: Whether to save to history file

    Returns:
        Result dictionary
    """
    logger.info(f"Posting to Facebook: {content[:50]}...")

    client = MetaSocialClient()
    result = client.post_facebook(content, link, photo_url)

    # Log activity
    log_social_activity("facebook", "post_facebook", {
        "content": content,
        "link": link,
        "photo_url": photo_url,
        "campaign": campaign,
        "success": result.get("success"),
        "post_id": result.get("post_id")
    })

    # Save to history
    if save_history:
        history_path = save_facebook_post_to_history(result, campaign)
        result["history_file"] = str(history_path)
        logger.info(f"Facebook post saved to history: {history_path}")

    return result


def post_instagram(
    caption: str,
    image_url: str,
    campaign: str = None,
    save_history: bool = True
) -> Dict:
    """
    Post to Instagram and optionally save to history.

    Args:
        caption: Post caption
        image_url: URL of image to post
        campaign: Campaign name for tracking
        save_history: Whether to save to history file

    Returns:
        Result dictionary
    """
    logger.info(f"Posting to Instagram: {caption[:50]}...")

    client = MetaSocialClient()
    result = client.post_instagram(caption, image_url)

    # Log activity
    log_social_activity("instagram", "post_instagram", {
        "caption": caption,
        "image_url": image_url,
        "campaign": campaign,
        "success": result.get("success"),
        "post_id": result.get("post_id")
    })

    # Save to history
    if save_history:
        history_path = save_instagram_post_to_history(result, campaign)
        result["history_file"] = str(history_path)
        logger.info(f"Instagram post saved to history: {history_path}")

    return result


def get_social_stats() -> Dict:
    """Get combined social media statistics."""
    ensure_directories()

    stats = {
        "facebook": {"total": 0, "successful": 0, "failed": 0},
        "instagram": {"total": 0, "successful": 0, "failed": 0}
    }

    # Parse Facebook history
    if FACEBOOK_HISTORY.exists():
        content = FACEBOOK_HISTORY.read_text(encoding="utf-8")
        for line in content.split("\n"):
            if line.startswith("| 20"):
                stats["facebook"]["total"] += 1
                if "✅" in line:
                    stats["facebook"]["successful"] += 1
                elif "❌" in line:
                    stats["facebook"]["failed"] += 1

    # Parse Instagram history
    if INSTAGRAM_HISTORY.exists():
        content = INSTAGRAM_HISTORY.read_text(encoding="utf-8")
        for line in content.split("\n"):
            if line.startswith("| 20"):
                stats["instagram"]["total"] += 1
                if "✅" in line:
                    stats["instagram"]["successful"] += 1
                elif "❌" in line:
                    stats["instagram"]["failed"] += 1

    return stats


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def main():
    """Main entry point for CLI usage."""
    if len(sys.argv) < 2:
        print("Usage: python meta_social_agent.py <command> [args]")
        print("")
        print("Commands:")
        print("  facebook <content> [campaign]     - Post to Facebook")
        print("  instagram <caption> <image_url> [campaign] - Post to Instagram")
        print("  stats                             - Show social media statistics")
        print("  history [facebook|instagram]      - Show post history")
        sys.exit(1)

    command = sys.argv[1]

    try:
        if command == "facebook":
            if len(sys.argv) < 3:
                print("Usage: python meta_social_agent.py facebook <content> [campaign]")
                sys.exit(1)

            content = sys.argv[2]
            campaign = sys.argv[3] if len(sys.argv) > 3 else None

            result = post_facebook(content, campaign=campaign)

            print("\n=== Facebook Post Result ===")
            print(f"Success: {result.get('success', False)}")
            if result.get("success"):
                print(f"Post ID: {result.get('post_id')}")
                print(f"URL: {result.get('post_url')}")
                print(f"Posted at: {result.get('posted_at')}")
            else:
                print(f"Error: {result.get('error')}")
            print(f"History: {result.get('history_file', 'N/A')}")

        elif command == "instagram":
            if len(sys.argv) < 4:
                print("Usage: python meta_social_agent.py instagram <caption> <image_url> [campaign]")
                sys.exit(1)

            caption = sys.argv[2]
            image_url = sys.argv[3]
            campaign = sys.argv[4] if len(sys.argv) > 4 else None

            result = post_instagram(caption, image_url, campaign=campaign)

            print("\n=== Instagram Post Result ===")
            print(f"Success: {result.get('success', False)}")
            if result.get("success"):
                print(f"Post ID: {result.get('post_id')}")
                print(f"URL: {result.get('post_url')}")
                print(f"Posted at: {result.get('posted_at')}")
            else:
                print(f"Error: {result.get('error')}")
            print(f"History: {result.get('history_file', 'N/A')}")

        elif command == "stats":
            stats = get_social_stats()
            print("\n=== Social Media Statistics ===")
            print("\nFacebook:")
            print(f"  Total Posts: {stats['facebook']['total']}")
            print(f"  Successful: {stats['facebook']['successful']}")
            print(f"  Failed: {stats['facebook']['failed']}")
            print("\nInstagram:")
            print(f"  Total Posts: {stats['instagram']['total']}")
            print(f"  Successful: {stats['instagram']['successful']}")
            print(f"  Failed: {stats['instagram']['failed']}")

        elif command == "history":
            platform = sys.argv[2] if len(sys.argv) > 2 else "both"

            if platform in ["facebook", "both"]:
                if FACEBOOK_HISTORY.exists():
                    print("\n=== Facebook History ===")
                    print(FACEBOOK_HISTORY.read_text(encoding="utf-8"))
                else:
                    print("\nNo Facebook history found.")

            if platform in ["instagram", "both"]:
                if INSTAGRAM_HISTORY.exists():
                    print("\n=== Instagram History ===")
                    print(INSTAGRAM_HISTORY.read_text(encoding="utf-8"))
                else:
                    print("\nNo Instagram history found.")

        else:
            print(f"Unknown command: {command}")
            sys.exit(1)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
