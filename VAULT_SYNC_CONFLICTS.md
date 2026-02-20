# Git Vault Synchronization - Conflict Handling Guide

## Overview

This guide explains how merge conflicts are prevented and resolved in the Git-based vault synchronization system.

---

## Architecture

```
┌─────────────────┐         ┌─────────────────┐
│   Local Machine │         │    Cloud Server │
│                 │         │                 │
│  Manual Push    │────────▶│  Auto Pull      │
│  (User Action)  │   Git   │  (Every 2 min)  │
│                 │  Remote │                 │
└─────────────────┘         └─────────────────┘
```

**Key Principle:** Local pushes, Cloud pulls only. This unidirectional flow minimizes conflicts.

---

## Conflict Prevention Strategies

### 1. Lock Mechanism
The `sync.sh` script uses a lock file (`.sync_lock`) to prevent concurrent sync operations:
- Only one sync can run at a time
- Stale locks from crashed processes are auto-detected and removed

### 2. Pre-Push Pull Check
Before pushing, the script verifies the local branch is up-to-date with remote:
```bash
# If remote has newer commits, push is blocked
./sync.sh push
# Error: "Remote has changes. Please pull first."
```

### 3. Automatic Stashing
If you have uncommitted changes during a pull:
- Changes are automatically stashed
- Pull completes
- Stashed changes are restored
- You handle any conflicts locally

### 4. File-Level Strategies

| File Type | Strategy |
|-----------|----------|
| Configuration | Last-write-wins (timestamp) |
| Data files | Manual review if conflicted |
| Logs | Ignored (not synced) |
| Sessions/Tokens | Ignored (not synced) |

---

## Conflict Scenarios & Resolutions

### Scenario 1: Cloud Pulled While Local Has Unpushed Changes

**What happens:**
```
Local:  [A] ──────▶ [B] (unpushed)
                    │
Remote: [A] ──────▶ [C] (cloud auto-pull created C)
```

**Resolution:**
```bash
# 1. Pull the cloud changes first
./sync.sh pull

# 2. Review merged state
git diff HEAD~1

# 3. Push your changes
./sync.sh push
```

### Scenario 2: Same File Modified on Both Sides

**What happens:**
- Local modifies `vault/data.json`
- Cloud modifies `vault/data.json` (via another process)
- Git detects conflict

**Resolution (Automatic):**
- During **pull**: Remote version is preferred (cloud changes win)
- During **push**: Blocked until you pull and review

**Resolution (Manual):**
```bash
# 1. See conflicted files
git status

# 2. Open file and look for conflict markers:
#    <<<<<<< HEAD
#    your changes
#    =======
#    their changes
#    >>>>>>> remote

# 3. Edit file to keep desired content (remove markers)

# 4. Mark as resolved
git add path/to/file

# 5. Complete merge
git commit -m "Resolved conflict"

# 6. Push
./sync.sh push
```

### Scenario 3: File Deleted on One Side, Modified on Other

**Resolution:**
```bash
# If you want to keep the file:
git checkout --ours path/to/file
git add path/to/file

# If you want to accept deletion:
git rm path/to/file
git commit -m "Resolved deletion conflict"
```

---

## Manual Conflict Resolution Commands

### Check Conflict Status
```bash
git status --short
git diff --name-only --diff-filter=U
```

### View Conflict in File
```bash
git diff path/to/file
```

### Choose Entire Version
```bash
# Keep your version (local)
git checkout --ours path/to/file

# Keep their version (remote)
git checkout --theirs path/to/file
```

### Abort Merge (Emergency)
```bash
git merge --abort
# Or if rebasing:
git rebase --abort
```

---

## Best Practices

### DO:
✅ Always run `./sync.sh pull` before starting work
✅ Push soon after making changes
✅ Review `git status` before pushing
✅ Use descriptive file names with timestamps for new files
✅ Test sync on non-critical files first

### DON'T:
❌ Edit the same file on both machines simultaneously
❌ Force push (`git push --force`)
❌ Delete `.sync_lock` while sync is running
❌ Commit `.env`, tokens, or sessions

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `./sync.sh status` | Check sync state |
| `./sync.sh pull` | Get latest from remote |
| `./sync.sh push` | Send changes to remote |
| `git status` | See pending changes |
| `git log --oneline -5` | Recent commits |
| `cat .sync_state` | Last sync timestamps |

---

## Troubleshooting

### "Sync already running"
```bash
# Check if sync is actually running
ps aux | grep sync.sh

# If not running, remove stale lock
rm .sync_lock
```

### "Push rejected - remote has changes"
```bash
# Pull first, then push
./sync.sh pull
./sync.sh push
```

### "Merge conflict in [file]"
```bash
# See what's conflicted
git status

# Resolve manually or choose a version
git checkout --theirs path/to/file  # or --ours
git add path/to/file
git commit -m "Resolved conflict"
```

### "Permission denied" on sync.sh
```bash
chmod +x sync.sh
```

---

## Emergency Recovery

If the vault gets into a bad state:

```bash
# 1. Stop all sync processes
pkill -f sync.sh

# 2. Remove lock
rm -f .sync_lock

# 3. Reset to remote state (WARNING: loses local unpushed changes)
git fetch origin
git reset --hard origin/main

# 4. Verify
./sync.sh status

# 5. Resume normal operation
./sync.sh pull
```

---

## Support

For persistent issues:
1. Check logs: `cat Logs/sync.log`
2. Check cron logs: `grep CRON /var/log/syslog`
3. Verify Git access: `git fetch`
4. Test manually: `./sync.sh pull`
