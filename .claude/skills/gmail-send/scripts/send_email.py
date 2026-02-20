#!/usr/bin/env python3
"""
Gmail Send - Real Email Sending via SMTP

Sends emails using Gmail SMTP server.
Requires EMAIL_ADDRESS and EMAIL_PASSWORD environment variables.

Usage:
    python send_email.py --to recipient@example.com --subject "Hello" --body "Message"
"""

import os
import sys
import smtplib
import argparse
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime


def send_email(to: str, subject: str, body: str, 
               from_addr: str = None, from_password: str = None) -> dict:
    """
    Send an email via Gmail SMTP.
    
    Args:
        to: Recipient email address
        subject: Email subject
        body: Email body text
        from_addr: Sender email (from env if not provided)
        from_password: Sender password (from env if not provided)
    
    Returns:
        dict with status and message_id or error
    """
    # Get credentials from environment
    email_address = from_addr or os.environ.get('EMAIL_ADDRESS')
    email_password = from_password or os.environ.get('EMAIL_PASSWORD')
    
    if not email_address:
        return {
            'status': 'error',
            'error': 'EMAIL_ADDRESS environment variable not set'
        }
    
    if not email_password:
        return {
            'status': 'error',
            'error': 'EMAIL_PASSWORD environment variable not set'
        }
    
    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = email_address
        msg['To'] = to
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        # Connect to Gmail SMTP server
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(email_address, email_password)
        
        # Send email
        text = msg.as_string()
        server.sendmail(email_address, to, text)
        server.quit()
        
        # Generate message ID
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        message_id = f"msg_{timestamp}_{os.urandom(4).hex()}"
        
        return {
            'status': 'success',
            'message_id': message_id,
            'to': to,
            'subject': subject
        }
        
    except smtplib.SMTPAuthenticationError:
        return {
            'status': 'error',
            'error': 'SMTP authentication failed. Check EMAIL_PASSWORD (use App Password)'
        }
    except smtplib.SMTPConnectError:
        return {
            'status': 'error',
            'error': 'Failed to connect to Gmail SMTP server'
        }
    except smtplib.SMTPException as e:
        return {
            'status': 'error',
            'error': f'SMTP error: {str(e)}'
        }
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e)
        }


def main():
    parser = argparse.ArgumentParser(description='Send email via Gmail SMTP')
    parser.add_argument('--to', required=True, help='Recipient email address')
    parser.add_argument('--subject', required=True, help='Email subject')
    parser.add_argument('--body', required=True, help='Email body text')
    parser.add_argument('--json', action='store_true', help='Output JSON only')
    
    args = parser.parse_args()
    
    result = send_email(args.to, args.subject, args.body)
    
    if args.json:
        print(json.dumps(result))
    else:
        if result['status'] == 'success':
            print(f"Email sent successfully to {args.to}")
            print(f"Message ID: {result['message_id']}")
        else:
            print(f"Failed to send email: {result['error']}")
    
    sys.exit(0 if result['status'] == 'success' else 1)


if __name__ == '__main__':
    main()
