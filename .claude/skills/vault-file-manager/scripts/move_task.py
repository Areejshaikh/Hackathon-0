#!/usr/bin/env python3
"""
Vault File Manager - Task File Movement

Moves task files between vault folders:
- Inbox/ - New incoming files
- Needs_Action/ - Pending tasks
- Done/ - Completed tasks

Usage:
    python move_task.py --file myfile.md --to needs_action
    python move_task.py --list needs_action
"""

import os
import sys
import shutil
import argparse
import json
from pathlib import Path
from datetime import datetime


# Base directory (parent of .claude)
BASE_DIR = Path(__file__).parent.parent.parent.parent
VAULT_DIR = BASE_DIR / 'AI_Employee_Vault'

INBOX_DIR = VAULT_DIR / 'Inbox'
NEEDS_ACTION_DIR = VAULT_DIR / 'Needs_Action'
DONE_DIR = VAULT_DIR / 'Done'

FOLDERS = {
    'inbox': INBOX_DIR,
    'needs_action': NEEDS_ACTION_DIR,
    'done': DONE_DIR
}


def ensure_directories():
    """Create vault directories if they don't exist."""
    for directory in FOLDERS.values():
        directory.mkdir(parents=True, exist_ok=True)


def get_folder_path(folder_name: str) -> Path:
    """Get path for a folder name."""
    folder_name = folder_name.lower().replace('-', '_').replace(' ', '_')
    if folder_name not in FOLDERS:
        return None
    return FOLDERS[folder_name]


def find_file(filename: str) -> Path:
    """Find a file in any vault folder."""
    for folder in FOLDERS.values():
        if not folder.exists():
            continue
        filepath = folder / filename
        if filepath.exists():
            return filepath
    return None


def move_file(filename: str, to_folder: str) -> dict:
    """
    Move a file to specified folder.
    
    Args:
        filename: Name of file to move
        to_folder: Destination folder (inbox, needs_action, done)
    
    Returns:
        dict with status and paths
    """
    ensure_directories()
    
    dest_folder = get_folder_path(to_folder)
    if not dest_folder:
        return {
            'status': 'error',
            'error': f'Invalid folder: {to_folder}. Use: inbox, needs_action, done'
        }
    
    # Find the file
    source_path = find_file(filename)
    if not source_path:
        return {
            'status': 'error',
            'error': f'File not found: {filename}'
        }
    
    # Check if already in destination
    if source_path.parent == dest_folder:
        return {
            'status': 'success',
            'message': f'File already in {to_folder}',
            'source': str(source_path),
            'destination': str(source_path)
        }
    
    # Handle name collision
    dest_path = dest_folder / filename
    if dest_path.exists():
        base = Path(filename).stem
        suffix = Path(filename).suffix
        counter = 1
        while dest_path.exists():
            dest_path = dest_folder / f'{base}_{counter}{suffix}'
            counter += 1
    
    try:
        shutil.move(str(source_path), str(dest_path))
        
        return {
            'status': 'success',
            'source': str(source_path),
            'destination': str(dest_path),
            'folder': to_folder
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e)
        }


def list_files(folder_name: str) -> dict:
    """
    List files in a folder.
    
    Args:
        folder_name: Folder to list (inbox, needs_action, done)
    
    Returns:
        dict with file list
    """
    folder = get_folder_path(folder_name)
    if not folder:
        return {
            'status': 'error',
            'error': f'Invalid folder: {folder_name}'
        }
    
    if not folder.exists():
        return {
            'status': 'success',
            'folder': folder_name,
            'files': [],
            'count': 0
        }
    
    files = [f.name for f in folder.iterdir() if f.is_file() and f.suffix == '.md']
    
    return {
        'status': 'success',
        'folder': folder_name,
        'files': sorted(files),
        'count': len(files)
    }


def get_file_info(filename: str) -> dict:
    """
    Get information about a file.
    
    Args:
        filename: Name of file
    
    Returns:
        dict with file info
    """
    filepath = find_file(filename)
    if not filepath:
        return {
            'status': 'error',
            'error': f'File not found: {filename}'
        }
    
    stat = filepath.stat()
    
    # Try to read frontmatter
    frontmatter = {}
    try:
        content = filepath.read_text()
        import re
        match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if match:
            for line in match.group(1).split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    frontmatter[key.strip()] = value.strip()
    except Exception:
        pass
    
    # Determine folder
    folder_name = 'unknown'
    for name, folder in FOLDERS.items():
        if filepath.parent == folder:
            folder_name = name
            break
    
    return {
        'status': 'success',
        'filename': filename,
        'path': str(filepath),
        'folder': folder_name,
        'size': stat.st_size,
        'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
        'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
        'frontmatter': frontmatter
    }


def main():
    parser = argparse.ArgumentParser(description='Manage vault task files')
    
    # Action options (mutually exclusive)
    action_group = parser.add_mutually_exclusive_group(required=True)
    action_group.add_argument('--file', help='File to move')
    action_group.add_argument('--list', dest='list_folder', help='List files in folder')
    action_group.add_argument('--info', help='Get file info')
    
    # Destination for move operation
    parser.add_argument('--to', choices=['inbox', 'needs_action', 'done'],
                        help='Destination folder')
    parser.add_argument('--json', action='store_true', help='Output JSON only')
    
    args = parser.parse_args()
    
    ensure_directories()
    
    result = None
    
    if args.list_folder:
        result = list_files(args.list_folder)
        
    elif args.info:
        result = get_file_info(args.info)
        
    elif args.file:
        if not args.to:
            print("Error: --to is required when using --file")
            sys.exit(1)
        result = move_file(args.file, args.to)
    
    # Output
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        if result['status'] == 'success':
            if 'files' in result:
                # List output
                print(f"Files in {result['folder']} ({result['count']}):")
                for f in result['files']:
                    print(f"  - {f}")
            elif 'destination' in result:
                # Move output
                print(f"Moved: {args.file} -> {result['folder']}")
            elif 'path' in result:
                # Info output
                print(f"File: {result['filename']}")
                print(f"Location: {result['folder']}")
                print(f"Size: {result['size']} bytes")
                print(f"Modified: {result['modified']}")
                if result.get('frontmatter'):
                    print("Frontmatter:")
                    for k, v in result['frontmatter'].items():
                        print(f"  {k}: {v}")
            else:
                print(f"Success: {result.get('message', 'OK')}")
        else:
            print(f"Error: {result['error']}")
    
    sys.exit(0 if result['status'] == 'success' else 1)


if __name__ == '__main__':
    main()
