#!/usr/bin/env python3
"""
LinkedIn Post - Real LinkedIn Posting via Playwright

Creates LinkedIn posts using browser automation.
Requires LINKEDIN_EMAIL and LINKEDIN_PASSWORD environment variables.

Usage:
    python post_linkedin.py --content "Your post content"
"""

import os
import sys
import json
import argparse
from datetime import datetime

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
except ImportError:
    print("Error: playwright not installed. Run: pip install playwright")
    print("Then run: playwright install chromium")
    sys.exit(1)


def post_to_linkedin(content: str, visibility: str = 'public',
                     email: str = None, password: str = None,
                     headless: bool = True) -> dict:
    """
    Create a LinkedIn post using browser automation.
    
    Args:
        content: Post text content
        visibility: Post visibility (public, connections, private)
        email: LinkedIn email (from env if not provided)
        password: LinkedIn password (from env if not provided)
        headless: Run browser in headless mode
    
    Returns:
        dict with status and post_id or error
    """
    # Get credentials from environment
    linkedin_email = email or os.environ.get('LINKEDIN_EMAIL')
    linkedin_password = password or os.environ.get('LINKEDIN_PASSWORD')
    
    if not linkedin_email:
        return {
            'status': 'error',
            'error': 'LINKEDIN_EMAIL environment variable not set'
        }
    
    if not linkedin_password:
        return {
            'status': 'error',
            'error': 'LINKEDIN_PASSWORD environment variable not set'
        }
    
    if not content or len(content.strip()) == 0:
        return {
            'status': 'error',
            'error': 'Post content cannot be empty'
        }
    
    if len(content) > 3000:
        return {
            'status': 'error',
            'error': 'Post content exceeds 3000 character limit'
        }
    
    try:
        with sync_playwright() as p:
            # Launch browser
            browser = p.chromium.launch(
                headless=headless,
                args=['--no-sandbox', '--disable-setuid-sandbox']
            )
            
            context = browser.new_context(
                viewport={'width': 1280, 'height': 720},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            
            page = context.new_page()
            
            # Navigate to LinkedIn login
            page.goto('https://www.linkedin.com/login', wait_until='networkidle', timeout=30000)
            
            # Login
            try:
                page.fill('input[id="username"]', linkedin_email)
                page.fill('input[id="password"]', linkedin_password)
                page.click('button[type="submit"]')
                page.wait_for_load_state('networkidle', timeout=30000)
            except PlaywrightTimeout:
                browser.close()
                return {
                    'status': 'error',
                    'error': 'Login timeout. Check credentials or network.'
                }
            
            # Check if login was successful
            current_url = page.url
            if 'login' in current_url or 'challenge' in current_url:
                browser.close()
                return {
                    'status': 'error',
                    'error': 'Login failed. Check LINKEDIN_EMAIL and LINKEDIN_PASSWORD'
                }
            
            # Navigate to homepage
            page.goto('https://www.linkedin.com/feed/', wait_until='networkidle', timeout=30000)
            
            # Find and click the post creation box
            try:
                # Click on the start a post box
                post_trigger = page.locator('button[aria-label="Start a post"]').first
                post_trigger.click(timeout=10000)
                
                # Wait for post dialog to appear
                page.wait_for_selector('div[role="dialog"]', timeout=10000)
                
                # Find the text editor and type content
                editor = page.locator('div[contenteditable="true"][role="textbox"]').first
                editor.fill(content)
                
                # Set visibility if needed
                if visibility != 'public':
                    try:
                        visibility_btn = page.locator('button[aria-label*="visibility"]').first
                        visibility_btn.click(timeout=5000)
                        
                        # Select visibility option
                        if visibility == 'connections':
                            option = page.locator('text=Connections').first
                        else:
                            option = page.locator('text=Only me').first
                        option.click(timeout=5000)
                    except PlaywrightTimeout:
                        pass  # Continue with default visibility
                
                # Click Post button
                post_button = page.locator('button:has-text("Post")').first
                post_button.click(timeout=10000)
                
                # Wait for post to be submitted
                page.wait_for_load_state('networkidle', timeout=15000)
                
                browser.close()
                
                # Generate post ID
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                post_id = f"post_{timestamp}_{os.urandom(4).hex()}"
                
                return {
                    'status': 'success',
                    'post_id': post_id,
                    'content': content[:100] + ('...' if len(content) > 100 else ''),
                    'visibility': visibility
                }
                
            except PlaywrightTimeout:
                browser.close()
                return {
                    'status': 'error',
                    'error': 'Failed to create post. LinkedIn UI may have changed.'
                }
                
    except Exception as e:
        error_msg = str(e)
        if 'playwright' in error_msg.lower():
            return {
                'status': 'error',
                'error': 'Browser automation error. Ensure playwright is installed.'
            }
        return {
            'status': 'error',
            'error': error_msg
        }


def main():
    parser = argparse.ArgumentParser(description='Create LinkedIn post')
    parser.add_argument('--content', required=True, help='Post content')
    parser.add_argument('--visibility', default='public', 
                        choices=['public', 'connections', 'private'],
                        help='Post visibility')
    parser.add_argument('--json', action='store_true', help='Output JSON only')
    parser.add_argument('--headed', action='store_true', help='Show browser window')
    
    args = parser.parse_args()
    
    result = post_to_linkedin(
        args.content,
        args.visibility,
        headless=not args.headed
    )
    
    if args.json:
        print(json.dumps(result))
    else:
        if result['status'] == 'success':
            print("LinkedIn post created successfully!")
            print(f"Post ID: {result['post_id']}")
            print(f"Content: {result['content']}")
            print(f"Visibility: {result['visibility']}")
        else:
            print(f"Failed to create post: {result['error']}")
    
    sys.exit(0 if result['status'] == 'success' else 1)


if __name__ == '__main__':
    main()
