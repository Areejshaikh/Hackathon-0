#!/bin/bash
# ==================================================
# Git-based Vault Synchronization Script
# ==================================================
# Usage:
#   ./sync.sh pull    - Pull changes from remote (Cloud: auto via cron)
#   ./sync.sh push    - Push changes to remote (Local: manual)
#   ./sync.sh status  - Check sync status
#   ./sync.sh init    - Initialize vault repository
# ==================================================

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VAULT_DIRS=(
    "vault"
    "AI_Employee_vault"
    "AI Employee vault"
    "Core"
    "Inbox"
    "Plans"
    "Done"
    "Needs_Action"
    "Needs_Approval"
)

GIT_REMOTE="${GIT_REMOTE:-origin}"
GIT_BRANCH="${GIT_BRANCH:-main}"
LOCK_FILE="${SCRIPT_DIR}/.sync_lock"
STATE_FILE="${SCRIPT_DIR}/.sync_state"
LOG_FILE="${SCRIPT_DIR}/Logs/sync.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ==================================================
# Logging Functions
# ==================================================
log() {
    local level="$1"
    local message="$2"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${timestamp} [${level}] ${message}" | tee -a "$LOG_FILE"
}

log_info() { log "INFO" "${BLUE}$1${NC}"; }
log_success() { log "SUCCESS" "${GREEN}$1${NC}"; }
log_warning() { log "WARNING" "${YELLOW}$1${NC}"; }
log_error() { log "ERROR" "${RED}$1${NC}"; }

# ==================================================
# Lock Management (Prevents Concurrent Syncs)
# ==================================================
acquire_lock() {
    if [ -f "$LOCK_FILE" ]; then
        local pid=$(cat "$LOCK_FILE" 2>/dev/null)
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            log_error "Sync already running (PID: $pid). Aborting."
            exit 1
        else
            log_warning "Stale lock file found. Removing..."
            rm -f "$LOCK_FILE"
        fi
    fi
    echo $$ > "$LOCK_FILE"
    trap release_lock EXIT
}

release_lock() {
    rm -f "$LOCK_FILE"
}

# ==================================================
# Conflict Prevention Strategy
# ==================================================
# 1. Always pull before push
# 2. Use 'ours' strategy for auto-resolve on pull
# 3. Fail on push if remote has changes
# 4. Timestamp-based file naming for new files

check_git_config() {
    if ! git config user.name > /dev/null 2>&1; then
        log_error "Git user.name not configured"
        echo "Run: git config user.name \"Your Name\""
        exit 1
    fi
    
    if ! git config user.email > /dev/null 2>&1; then
        log_error "Git user.email not configured"
        echo "Run: git config user.email \"your@email.com\""
        exit 1
    fi
}

setup_merge_strategy() {
    # Configure Git to prefer 'ours' for automatic conflict resolution on pull
    git config merge.ours.driver true
    git config pull.rebase false
}

# ==================================================
# Sync Operations
# ==================================================
sync_pull() {
    log_info "Starting PULL operation..."
    
    # Fetch latest changes
    git fetch "$GIT_REMOTE" "$GIT_BRANCH" 2>/dev/null || {
        log_warning "Remote not available. Skipping pull."
        return 0
    }
    
    # Check if there are changes to pull
    local local_commit=$(git rev-parse HEAD 2>/dev/null)
    local remote_commit=$(git rev-parse "$GIT_REMOTE/$GIT_BRANCH" 2>/dev/null)
    
    if [ "$local_commit" = "$remote_commit" ]; then
        log_info "Already up to date."
        return 0
    fi
    
    # Check for local uncommitted changes
    if [ -n "$(git status --porcelain)" ]; then
        log_warning "Uncommitted changes detected. Stashing..."
        git stash push -m "Auto-stash before pull $(date '+%Y-%m-%d %H:%M:%S')"
        local stashed=true
    fi
    
    # Pull with automatic conflict resolution (prefer remote for pull operations)
    log_info "Pulling changes from remote..."
    if ! git pull "$GIT_REMOTE" "$GIT_BRANCH" --no-edit 2>&1; then
        log_error "Pull failed. Attempting automatic resolution..."
        handle_pull_conflict
    fi
    
    # Restore stashed changes if any
    if [ "$stashed" = true ]; then
        log_info "Restoring stashed changes..."
        git stash pop || log_warning "Could not restore stash. Check 'git stash list'"
    fi
    
    log_success "Pull completed successfully."
    update_state "pull"
}

sync_push() {
    log_info "Starting PUSH operation..."
    
    # First, pull to ensure we're up to date
    log_info "Checking for remote changes before push..."
    git fetch "$GIT_REMOTE" "$GIT_BRANCH" 2>/dev/null || true
    
    local local_commit=$(git rev-parse HEAD 2>/dev/null)
    local remote_commit=$(git rev-parse "$GIT_REMOTE/$GIT_BRANCH" 2>/dev/null)
    
    if [ "$local_commit" != "$remote_commit" ]; then
        log_error "Remote has changes. Please pull first before pushing."
        log_error "Run: ./sync.sh pull"
        exit 1
    fi
    
    # Check for changes to commit
    if [ -z "$(git status --porcelain)" ]; then
        log_info "No changes to push."
        return 0
    fi
    
    # Add and commit changes
    log_info "Committing changes..."
    git add -A
    git commit -m "Vault sync: $(date '+%Y-%m-%d %H:%M:%S')" || {
        log_warning "Nothing to commit."
        return 0
    }
    
    # Push changes
    log_info "Pushing to remote..."
    if ! git push "$GIT_REMOTE" "$GIT_BRANCH"; then
        log_error "Push failed. Remote may have new changes."
        log_error "Run: ./sync.sh pull && ./sync.sh push"
        exit 1
    fi
    
    log_success "Push completed successfully."
    update_state "push"
}

# ==================================================
# Conflict Handling
# ==================================================
handle_pull_conflict() {
    log_warning "Handling merge conflicts (auto-resolve: prefer remote)..."
    
    # Get list of conflicted files
    local conflicted=$(git diff --name-only --diff-filter=U)
    
    if [ -z "$conflicted" ]; then
        return 0
    fi
    
    for file in $conflicted; do
        log_warning "Conflict in: $file"
        
        # Strategy: Keep remote version for pull operations
        # This is safe for cloud->local sync
        git checkout --theirs "$file" 2>/dev/null || {
            log_error "Could not resolve: $file"
            # Fallback: keep local version
            git checkout --ours "$file"
        }
        git add "$file"
    done
    
    # Complete the merge
    git commit -m "Auto-resolved merge conflicts (prefer remote)" --no-edit || true
    
    log_success "Conflicts resolved."
}

handle_push_conflict() {
    log_error "Push conflict detected!"
    log_error "This means someone else pushed changes while you were working."
    echo ""
    echo "To resolve:"
    echo "  1. Run: ./sync.sh pull"
    echo "  2. Review any conflicts in the files"
    echo "  3. Run: ./sync.sh push"
    echo ""
    exit 1
}

# ==================================================
# State Management
# ==================================================
update_state() {
    local operation="$1"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "last_${operation}=${timestamp}" > "$STATE_FILE"
    echo "last_${operation}_commit=$(git rev-parse HEAD 2>/dev/null)" >> "$STATE_FILE"
}

show_status() {
    echo ""
    echo "=================================================="
    echo "  Vault Sync Status"
    echo "=================================================="
    echo ""
    
    # Last sync times
    if [ -f "$STATE_FILE" ]; then
        source "$STATE_FILE"
        echo "Last Pull:  ${last_pull:-Never}"
        echo "Last Push:  ${last_push:-Never}"
        echo ""
    fi
    
    # Git status
    echo "Git Status:"
    git status --short 2>/dev/null || echo "  Not a git repository"
    echo ""
    
    # Check remote connectivity
    if git remote get-url "$GIT_REMOTE" > /dev/null 2>&1; then
        echo "Remote: $GIT_REMOTE ($(git remote get-url "$GIT_REMOTE"))"
        
        if git ls-remote "$GIT_REMOTE" > /dev/null 2>&1; then
            echo "Remote Status: Connected"
        else
            echo "Remote Status: Unreachable"
        fi
    else
        echo "Remote: Not configured"
    fi
    
    echo ""
    echo "=================================================="
}

# ==================================================
# Initialize Vault Repository
# ==================================================
init_vault_repo() {
    log_info "Initializing vault repository..."
    
    # Check if already initialized
    if [ -d ".git" ]; then
        log_warning "Git repository already initialized."
        return 0
    fi
    
    # Initialize git
    git init
    
    # Configure
    check_git_config
    setup_merge_strategy
    
    # Create Logs directory
    mkdir -p "$(dirname "$LOG_FILE")"
    
    # Initial commit
    git add -A
    git commit -m "Initial vault commit" || log_warning "Nothing to commit initially"
    
    log_success "Vault repository initialized."
    echo ""
    echo "Next steps:"
    echo "  1. Add remote: git remote add origin <your-repo-url>"
    echo "  2. Push: ./sync.sh push"
    echo ""
}

# ==================================================
# Main Entry Point
# ==================================================
main() {
    # Ensure log directory exists
    mkdir -p "$(dirname "$LOG_FILE")"
    
    case "${1:-status}" in
        pull)
            acquire_lock
            check_git_config
            sync_pull
            ;;
        push)
            acquire_lock
            check_git_config
            sync_push
            ;;
        status)
            show_status
            ;;
        init)
            init_vault_repo
            ;;
        *)
            echo "Usage: $0 {pull|push|status|init}"
            echo ""
            echo "Commands:"
            echo "  pull   - Pull changes from remote (Cloud: auto via cron)"
            echo "  push   - Push changes to remote (Local: manual)"
            echo "  status - Show sync status"
            echo "  init   - Initialize vault as git repository"
            exit 1
            ;;
    esac
}

main "$@"
