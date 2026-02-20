#!/usr/bin/env python3
"""
Social Summary Skill - LinkedIn Post Activity Logger

This script logs LinkedIn post activity to a centralized social log file.

Features:
- Logs LinkedIn posts after execution
- Tracks platform, content, date, and status
- Maintains summary statistics
- Integrates with MCP executor

Usage:
    python Core/social_summary.py --log "Post content" --platform linkedin
    python Core/social_summary.py --status              # Show summary
    python Core/social_summary.py --export              # Export full report
"""

import os
import sys
import re
import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from enum import Enum


# =============================================================================
# CONFIGURATION
# =============================================================================

BASE_DIR = Path(__file__).parent.parent
VAULT_DIR = BASE_DIR / "AI_Employee_vault"
REPORTS_DIR = VAULT_DIR / "Reports"
LOGS_DIR = BASE_DIR / "Logs"

# Social log file
SOCIAL_LOG_FILE = REPORTS_DIR / "Social_logs.md"

# Action log for reference
ACTION_LOG = LOGS_DIR / "action.log"


# =============================================================================
# ENUMS
# =============================================================================

class SocialPlatform(Enum):
    LINKEDIN = "linkedin"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    OTHER = "other"


class PostStatus(Enum):
    PUBLISHED = "published"
    SCHEDULED = "scheduled"
    DRAFT = "draft"
    FAILED = "failed"


# =============================================================================
# DIRECTORY MANAGEMENT
# =============================================================================

def ensure_directories_exist():
    """Create required directories if they don't exist."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOGGING
# =============================================================================

def log_message(message: str, level: str = "INFO"):
    """Log a message to console and action log."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}\n"
    
    try:
        with open(ACTION_LOG, 'a') as f:
            f.write(log_entry)
        print(f"[{level}] {message}")
    except Exception as e:
        print(f"[ERROR] Failed to write to log: {e}")


# =============================================================================
# SOCIAL LOG OPERATIONS
# =============================================================================

def load_social_log() -> Dict:
    """
    Load the social log data.
    
    Returns:
        Dictionary with posts and metadata
    """
    if not SOCIAL_LOG_FILE.exists():
        return {
            'posts': [],
            'total_posts': 0,
            'platforms': {},
            'last_updated': None
        }
    
    try:
        content = SOCIAL_LOG_FILE.read_text(encoding='utf-8')
        
        # Try to extract JSON data from HTML comment
        json_match = re.search(r'<!--\s*\n(\{.*?\})\n-->', content, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(1))
        
        # Try frontmatter JSON block
        frontmatter_match = re.search(r'```json\n(.*?)\n```', content, re.DOTALL)
        if frontmatter_match:
            return json.loads(frontmatter_match.group(1))
        
        # Return default if parsing fails
        return {
            'posts': [],
            'total_posts': 0,
            'platforms': {},
            'last_updated': None
        }
        
    except Exception as e:
        log_message(f"Failed to load social log: {e}", "WARN")
        return {
            'posts': [],
            'total_posts': 0,
            'platforms': {},
            'last_updated': None
        }


def save_social_log(data: Dict):
    """
    Save the social log data to file.
    
    Args:
        data: Social log data dictionary
    """
    try:
        ensure_directories_exist()
        
        data['last_updated'] = datetime.now().isoformat()
        data['total_posts'] = len(data['posts'])
        
        # Calculate platform statistics
        platforms = {}
        for post in data['posts']:
            platform = post.get('platform', 'unknown')
            platforms[platform] = platforms.get(platform, 0) + 1
        data['platforms'] = platforms
        
        # Generate markdown report
        report = generate_social_log_markdown(data)
        
        SOCIAL_LOG_FILE.write_text(report, encoding='utf-8')
        log_message(f"Social log saved: {SOCIAL_LOG_FILE.name}", "SUCCESS")
        
    except Exception as e:
        log_message(f"Failed to save social log: {e}", "ERROR")


def generate_social_log_markdown(data: Dict) -> str:
    """
    Generate markdown report from social log data.
    
    Args:
        data: Social log data dictionary
        
    Returns:
        Markdown formatted report
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Build posts table
    posts_table = "| Date | Platform | Content | Status |\n"
    posts_table += "|------|----------|---------|--------|\n"
    
    for post in reversed(data['posts'][-20:]):  # Last 20 posts
        date = post.get('date', 'Unknown')[:10]
        platform = post.get('platform', 'unknown').upper()
        content = post.get('content', 'No content')[:50]
        if len(post.get('content', '')) > 50:
            content += "..."
        status = post.get('status', 'unknown')
        status_icon = {
            'published': '✅',
            'scheduled': '⏳',
            'draft': '📝',
            'failed': '❌'
        }.get(status, '⏸️')
        
        posts_table += f"| {date} | {platform} | {content} | {status_icon} |\n"
    
    # Calculate totals
    total_posts = data.get('total_posts', 0)
    platforms = data.get('platforms', {})
    
    platform_stats = ""
    for platform, count in sorted(platforms.items(), key=lambda x: x[1], reverse=True):
        platform_stats += f"- **{platform.upper()}:** {count} posts\n"
    
    report = f"""---
social_log_version: 1.0
generated_at: {timestamp}
---

<!-- 
{json.dumps(data, indent=2, default=str)}
-->

# Social Media Activity Log

**Last Updated:** {timestamp}

---

## 📊 Summary

| Metric | Value |
|--------|-------|
| **Total Posts** | {total_posts} |
| **Platforms Used** | {len(platforms)} |

### Posts by Platform

{platform_stats if platform_stats else '- No posts recorded yet.'}
---

## 📝 Recent Posts

{posts_table}

---

## 📈 Monthly Statistics

"""
    
    # Add monthly breakdown
    monthly_stats = {}
    for post in data['posts']:
        date = post.get('date', '')
        if date:
            month = date[:7]  # YYYY-MM
            monthly_stats[month] = monthly_stats.get(month, 0) + 1
    
    if monthly_stats:
        report += "| Month | Posts |\n"
        report += "|-------|-------|\n"
        for month in sorted(monthly_stats.keys(), reverse=True)[-6:]:
            report += f"| {month} | {monthly_stats[month]} |\n"
    else:
        report += "*No monthly data available yet.*\n"
    
    report += f"""
---

## 🔗 Quick Links

- [LinkedIn](https://www.linkedin.com/)
- [Twitter](https://twitter.com/)
- [Facebook](https://www.facebook.com/)
- [Instagram](https://www.instagram.com/)

---

*Log generated automatically by Social Summary Skill*
"""
    
    return report


def log_social_post(
    content: str,
    platform: str = "linkedin",
    status: str = "published",
    post_id: Optional[str] = None,
    visibility: Optional[str] = None,
    notes: Optional[str] = None
) -> Dict:
    """
    Log a social media post.
    
    Args:
        content: Post content
        platform: Social platform (linkedin, twitter, etc.)
        status: Post status (published, scheduled, draft, failed)
        post_id: Platform-specific post ID
        visibility: Post visibility (public, connections, etc.)
        notes: Additional notes
        
    Returns:
        Result dictionary
    """
    ensure_directories_exist()
    
    # Load existing log
    log_data = load_social_log()
    
    # Create post entry
    timestamp = datetime.now()
    post_entry = {
        'id': f"post_{timestamp.strftime('%Y%m%d%H%M%S')}_{os.urandom(2).hex()}",
        'date': timestamp.isoformat(),
        'platform': platform,
        'content': content,
        'status': status,
        'post_id': post_id,
        'visibility': visibility,
        'notes': notes
    }
    
    # Add to log
    log_data['posts'].append(post_entry)
    
    # Save updated log
    save_social_log(log_data)
    
    log_message(f"Logged {platform} post: {content[:30]}...", "SUCCESS")
    
    return {
        'success': True,
        'post_id': post_entry['id'],
        'log_file': str(SOCIAL_LOG_FILE)
    }


def get_social_summary() -> Dict:
    """
    Get current social media summary.
    
    Returns:
        Summary dictionary
    """
    log_data = load_social_log()
    
    # Get recent posts
    recent_posts = log_data['posts'][-5:] if log_data['posts'] else []
    
    # Calculate this month's posts
    this_month = datetime.now().strftime("%Y-%m")
    this_month_count = sum(
        1 for post in log_data['posts']
        if post.get('date', '').startswith(this_month)
    )
    
    return {
        'total_posts': log_data.get('total_posts', 0),
        'platforms': log_data.get('platforms', {}),
        'this_month_posts': this_month_count,
        'recent_posts': recent_posts,
        'last_updated': log_data.get('last_updated')
    }


def print_summary():
    """Print formatted summary to console."""
    summary = get_social_summary()
    
    print("\n" + "=" * 60)
    print("📱 Social Media Summary")
    print("=" * 60)
    print(f"Total Posts:         {summary['total_posts']}")
    print(f"This Month:          {summary['this_month_posts']}")
    print(f"Platforms Used:      {len(summary['platforms'])}")
    
    if summary['platforms']:
        print("\nPosts by Platform:")
        for platform, count in sorted(summary['platforms'].items(), key=lambda x: x[1], reverse=True):
            print(f"  - {platform.upper()}: {count}")
    
    if summary['recent_posts']:
        print("\nRecent Posts:")
        for post in reversed(summary['recent_posts']):
            date = post.get('date', 'Unknown')[:10]
            platform = post.get('platform', 'unknown').upper()
            content = post.get('content', 'No content')[:40]
            if len(post.get('content', '')) > 40:
                content += "..."
            status = post.get('status', 'unknown')
            print(f"  [{date}] {platform}: {content} ({status})")
    
    print("=" * 60 + "\n")


# =============================================================================
# INTEGRATION FUNCTIONS
# =============================================================================

def log_linkedin_post_from_approval(approval_file: Path) -> Dict:
    """
    Log a LinkedIn post from an approval file.
    
    Args:
        approval_file: Path to approved approval file
        
    Returns:
        Result dictionary
    """
    try:
        content = approval_file.read_text(encoding='utf-8')
        
        # Extract post content
        content_match = re.search(r'"content":\s*"([^"]+)"', content)
        visibility_match = re.search(r'"visibility":\s*"([^"]+)"', content)
        
        post_content = content_match.group(1) if content_match else "No content"
        visibility = visibility_match.group(1) if visibility_match else "public"
        
        # Extract approval info
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        approved_at = None
        post_id = None
        
        if frontmatter_match:
            frontmatter = frontmatter_match.group(1)
            approved_match = re.search(r'approved_at:\s*(.+)', frontmatter)
            if approved_match:
                approved_at = approved_match.group(1).strip()
            
            request_match = re.search(r'request_id:\s*(.+)', frontmatter)
            if request_match:
                post_id = request_match.group(1).strip()
        
        # Log the post
        result = log_social_post(
            content=post_content,
            platform="linkedin",
            status="published",
            post_id=post_id,
            visibility=visibility,
            notes=f"Approved and posted via AI Employee"
        )
        
        return result
        
    except Exception as e:
        log_message(f"Failed to log LinkedIn post from approval: {e}", "ERROR")
        return {'success': False, 'error': str(e)}


def process_recent_approvals() -> Dict:
    """
    Process recent approved LinkedIn posts and log them.
    
    Returns:
        Processing results
    """
    needs_approval_dir = BASE_DIR / "Needs_Approval"
    
    if not needs_approval_dir.exists():
        return {'processed': 0, 'logged': 0}
    
    results = {
        'processed': 0,
        'logged': 0,
        'errors': 0,
        'details': []
    }
    
    for filepath in needs_approval_dir.glob("*.approved"):
        try:
            content = filepath.read_text(encoding='utf-8')
            
            # Check if it's a LinkedIn post
            if 'post_linkedin' in content or 'action_type: post_linkedin' in content:
                results['processed'] += 1
                
                # Check if already logged (by looking for post ID in social log)
                log_data = load_social_log()
                request_id_match = re.search(r'request_id:\s*(\S+)', content)
                
                if request_id_match:
                    request_id = request_id_match.group(1)
                    already_logged = any(
                        post.get('post_id') == request_id
                        for post in log_data['posts']
                    )
                    
                    if not already_logged:
                        log_result = log_linkedin_post_from_approval(filepath)
                        if log_result.get('success'):
                            results['logged'] += 1
                            results['details'].append({
                                'file': filepath.name,
                                'status': 'logged'
                            })
                        else:
                            results['errors'] += 1
                            results['details'].append({
                                'file': filepath.name,
                                'status': 'error',
                                'error': log_result.get('error')
                            })
                    else:
                        results['details'].append({
                            'file': filepath.name,
                            'status': 'already_logged'
                        })
                else:
                    results['details'].append({
                        'file': filepath.name,
                        'status': 'no_request_id'
                    })
                    
        except Exception as e:
            results['errors'] += 1
            results['details'].append({
                'file': filepath.name,
                'status': 'error',
                'error': str(e)
            })
    
    return results


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Social Summary Skill - LinkedIn Post Activity Logger"
    )
    
    parser.add_argument(
        "--log",
        type=str,
        help="Log a new post with this content"
    )
    parser.add_argument(
        "--platform",
        type=str,
        default="linkedin",
        choices=["linkedin", "twitter", "facebook", "instagram", "other"],
        help="Social media platform (default: linkedin)"
    )
    parser.add_argument(
        "--status",
        type=str,
        default="published",
        choices=["published", "scheduled", "draft", "failed"],
        help="Post status (default: published)"
    )
    parser.add_argument(
        "--post-id",
        type=str,
        help="Platform-specific post ID"
    )
    parser.add_argument(
        "--visibility",
        type=str,
        help="Post visibility (public, connections, etc.)"
    )
    parser.add_argument(
        "--notes",
        type=str,
        help="Additional notes"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Show social media summary"
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help="Export full report"
    )
    parser.add_argument(
        "--process-approvals",
        action="store_true",
        help="Process recent approved posts"
    )
    
    args = parser.parse_args()
    
    ensure_directories_exist()
    
    if args.log:
        # Log a new post
        result = log_social_post(
            content=args.log,
            platform=args.platform,
            status=args.status,
            post_id=args.post_id,
            visibility=args.visibility,
            notes=args.notes
        )
        
        print(f"\n{'=' * 60}")
        print("Post Logged Successfully")
        print(f"{'=' * 60}")
        print(json.dumps(result, indent=2))
        sys.exit(0 if result.get('success') else 1)
    
    elif args.summary:
        # Show summary
        print_summary()
        sys.exit(0)
    
    elif args.export:
        # Export full report
        log_data = load_social_log()
        report = generate_social_log_markdown(log_data)
        print(report)
        sys.exit(0)
    
    elif args.process_approvals:
        # Process recent approvals
        results = process_recent_approvals()
        
        print(f"\n{'=' * 60}")
        print("Approval Processing Results")
        print(f"{'=' * 60}")
        print(f"Processed: {results['processed']}")
        print(f"Logged:    {results['logged']}")
        print(f"Errors:    {results['errors']}")
        print(f"{'=' * 60}\n")
        
        sys.exit(0 if results['errors'] == 0 else 1)
    
    else:
        # Default: show summary
        print_summary()


if __name__ == "__main__":
    main()
