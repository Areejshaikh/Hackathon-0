#!/bin/bash
# =============================================================================
# AI Employee - Production Deployment Script
# For Ubuntu Cloud VM (24/7 Operation with PM2)
# =============================================================================
# Usage:
#   ./deploy_setup.sh              # Full setup (first time)
#   ./deploy_setup.sh --start      # Start all services
#   ./deploy_setup.sh --stop       # Stop all services
#   ./deploy_setup.sh --restart    # Restart all services
#   ./deploy_setup.sh --status     # Check status
#   ./deploy_setup.sh --logs       # View logs
# =============================================================================

set -e

# Configuration
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_NAME="ai-employee"
PYTHON_VERSION="3.10"
LOG_DIR="${PROJECT_DIR}/Logs"
VENV_DIR="${PROJECT_DIR}/venv"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# =============================================================================
# Helper Functions
# =============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_command() {
    if ! command -v "$1" &> /dev/null; then
        log_error "$1 is not installed"
        return 1
    fi
    return 0
}

# =============================================================================
# Step 1: System Prerequisites
# =============================================================================

install_system_dependencies() {
    log_info "=== Step 1: Installing System Dependencies ==="
    
    # Update package list
    log_info "Updating package list..."
    sudo apt-get update -qq
    
    # Install Python and pip
    log_info "Installing Python ${PYTHON_VERSION}..."
    sudo apt-get install -y python${PYTHON_VERSION} python${PYTHON_VERSION}-venv python${PYTHON_VERSION}-dev python3-pip
    
    # Install Node.js (for PM2)
    if ! check_command node; then
        log_info "Installing Node.js..."
        curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
        sudo apt-get install -y nodejs
    fi
    
    # Install other dependencies
    log_info "Installing system dependencies..."
    sudo apt-get install -y git curl wget build-essential
    
    log_success "System dependencies installed"
}

# =============================================================================
# Step 2: Python Virtual Environment
# =============================================================================

setup_python_environment() {
    log_info "=== Step 2: Setting Up Python Environment ==="
    
    cd "${PROJECT_DIR}"
    
    # Create virtual environment
    if [ ! -d "${VENV_DIR}" ]; then
        log_info "Creating Python virtual environment..."
        python3 -m venv "${VENV_DIR}"
    else
        log_info "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    log_info "Activating virtual environment..."
    source "${VENV_DIR}/bin/activate"
    
    # Upgrade pip
    log_info "Upgrading pip..."
    pip install --upgrade pip --quiet
    
    # Install project dependencies
    if [ -f "requirements.txt" ]; then
        log_info "Installing Python dependencies..."
        pip install -r requirements.txt --quiet
        log_success "Python dependencies installed"
    else
        log_error "requirements.txt not found"
        return 1
    fi
    
    # Deactivate virtual environment
    deactivate
    
    log_success "Python environment setup complete"
}

# =============================================================================
# Step 3: PM2 Installation
# =============================================================================

install_pm2() {
    log_info "=== Step 3: Installing PM2 ==="
    
    # Install PM2 globally
    log_info "Installing PM2..."
    sudo npm install -g pm2
    
    # Setup PM2 for startup
    log_info "Configuring PM2 startup..."
    pm2 startup_command=$(pm2 startup | tail -1)
    if [ -n "$pm2_startup_command" ] && [[ "$pm2_startup_command" == *"sudo"* ]]; then
        eval "$pm2_startup_command" || true
    fi
    
    log_success "PM2 installed and configured"
}

# =============================================================================
# Step 4: Directory Structure
# =============================================================================

setup_directories() {
    log_info "=== Step 4: Setting Up Directory Structure ==="
    
    # Create required directories
    log_info "Creating directories..."
    mkdir -p "${LOG_DIR}"
    mkdir -p "${PROJECT_DIR}/AI_Employee_vault/Inbox"
    mkdir -p "${PROJECT_DIR}/AI_Employee_vault/Needs_Action"
    mkdir -p "${PROJECT_DIR}/AI_Employee_vault/Done"
    mkdir -p "${PROJECT_DIR}/AI_Employee_vault/Personal"
    mkdir -p "${PROJECT_DIR}/AI_Employee_vault/Reports"
    mkdir -p "${PROJECT_DIR}/AI_Employee_vault/Accounting"
    mkdir -p "${PROJECT_DIR}/AI_Employee_vault/Errors"
    mkdir -p "${PROJECT_DIR}/Needs_Approval"
    mkdir -p "${PROJECT_DIR}/Plans"
    
    # Set permissions
    chmod -R 755 "${PROJECT_DIR}"
    
    log_success "Directory structure created"
}

# =============================================================================
# Step 5: Environment Configuration
# =============================================================================

setup_environment() {
    log_info "=== Step 5: Environment Configuration ==="
    
    if [ ! -f "${PROJECT_DIR}/.env" ]; then
        log_warning ".env file not found"
        if [ -f "${PROJECT_DIR}/.env.example" ]; then
            log_info "Creating .env from .env.example..."
            cp "${PROJECT_DIR}/.env.example" "${PROJECT_DIR}/.env"
            log_warning "Please edit .env and add your credentials"
        fi
    else
        log_success ".env file exists"
    fi
    
    # Create .gitignore if not exists
    if [ ! -f "${PROJECT_DIR}/.gitignore" ]; then
        log_info "Creating .gitignore..."
        cat > "${PROJECT_DIR}/.gitignore" << 'EOF'
.env
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
.env
Logs/*.log
Logs/pm2-*.log
AI_Employee_vault/Personal/*.md
.ecosystem.config.js.swp
EOF
        log_success ".gitignore created"
    fi
}

# =============================================================================
# Step 6: PM2 Process Management
# =============================================================================

start_services() {
    log_info "=== Step 6: Starting Services with PM2 ==="
    
    cd "${PROJECT_DIR}"
    
    # Load environment variables
    if [ -f ".env" ]; then
        export $(grep -v '^#' .env | xargs)
    fi
    
    # Start all services
    log_info "Starting all AI Employee services..."
    pm2 start ecosystem.config.js
    
    # Save PM2 configuration
    log_info "Saving PM2 process list..."
    pm2 save
    
    # Wait for services to start
    sleep 5
    
    # Show status
    pm2 status
    
    log_success "All services started"
}

stop_services() {
    log_info "=== Stopping All Services ==="
    
    cd "${PROJECT_DIR}"
    
    pm2 stop "${PROJECT_NAME}" || pm2 stop ecosystem.config.js
    
    log_success "All services stopped"
}

restart_services() {
    log_info "=== Restarting All Services ==="
    
    cd "${PROJECT_DIR}"
    
    # Load environment variables
    if [ -f ".env" ]; then
        export $(grep -v '^#' .env | xargs)
    fi
    
    pm2 restart ecosystem.config.js
    
    sleep 3
    pm2 status
    
    log_success "All services restarted"
}

delete_services() {
    log_info "=== Deleting All PM2 Services ==="
    
    cd "${PROJECT_DIR}"
    
    pm2 delete ecosystem.config.js || true
    pm2 save
    
    log_success "All services deleted"
}

# =============================================================================
# Step 7: Status and Monitoring
# =============================================================================

show_status() {
    log_info "=== AI Employee Service Status ==="
    
    cd "${PROJECT_DIR}"
    
    echo ""
    echo "PM2 Process Status:"
    echo "==================="
    pm2 status
    
    echo ""
    echo "System Resources:"
    echo "================="
    pm2 monit --no-daemon || true
    
    echo ""
    echo "Disk Usage:"
    echo "==========="
    du -sh "${PROJECT_DIR}"
    
    echo ""
    echo "Log Files:"
    echo "=========="
    ls -lh "${LOG_DIR}"/*.log 2>/dev/null || echo "No log files yet"
}

view_logs() {
    log_info "=== Viewing Logs ==="
    
    cd "${PROJECT_DIR}"
    
    echo ""
    echo "Available logs:"
    echo "1. All logs (combined)"
    echo "2. Orchestrator logs"
    echo "3. Error logs only"
    echo "4. Real-time monitoring"
    echo ""
    read -p "Select option (1-4): " log_option
    
    case $log_option in
        1)
            pm2 logs --lines 100
            ;;
        2)
            pm2 logs ae-orchestrator --lines 100
            ;;
        3)
            pm2 logs --err --lines 100
            ;;
        4)
            pm2 monit
            ;;
        *)
            log_error "Invalid option"
            ;;
    esac
}

# =============================================================================
# Step 8: Health Check
# =============================================================================

run_health_check() {
    log_info "=== Running Health Check ==="
    
    cd "${PROJECT_DIR}"
    
    # Check PM2 processes
    echo ""
    echo "PM2 Process Health:"
    echo "==================="
    pm2 list
    
    # Check if critical services are running
    echo ""
    echo "Critical Services Check:"
    echo "========================"
    
    critical_services=("ae-orchestrator" "ae-file-watcher" "ae-ralph-wiggum")
    all_healthy=true
    
    for service in "${critical_services[@]}"; do
        if pm2 describe "$service" | grep -q "online"; then
            echo -e "${GREEN}✓${NC} $service: Running"
        else
            echo -e "${RED}✗${NC} $service: NOT RUNNING"
            all_healthy=false
        fi
    done
    
    echo ""
    if [ "$all_healthy" = true ]; then
        log_success "All critical services are healthy"
    else
        log_error "Some services are not running. Run: ./deploy_setup.sh --restart"
    fi
    
    # Check disk space
    echo ""
    echo "Disk Space:"
    echo "==========="
    df -h "${PROJECT_DIR}"
    
    # Check memory
    echo ""
    echo "Memory Usage:"
    echo "============="
    free -h
}

# =============================================================================
# Main Script
# =============================================================================

show_help() {
    echo "AI Employee Production Deployment Script"
    echo "========================================"
    echo ""
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  (no args)     Run full setup (first time deployment)"
    echo "  --start       Start all PM2 services"
    echo "  --stop        Stop all PM2 services"
    echo "  --restart     Restart all PM2 services"
    echo "  --delete      Delete all PM2 services"
    echo "  --status      Show service status"
    echo "  --logs        View logs"
    echo "  --health      Run health check"
    echo "  --help        Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                  # Full setup"
    echo "  $0 --start          # Start services"
    echo "  $0 --health         # Check health"
}

main() {
    cd "${PROJECT_DIR}"
    
    case "${1:-}" in
        --start)
            start_services
            ;;
        --stop)
            stop_services
            ;;
        --restart)
            restart_services
            ;;
        --delete)
            delete_services
            ;;
        --status)
            show_status
            ;;
        --logs)
            view_logs
            ;;
        --health)
            run_health_check
            ;;
        --help|-h)
            show_help
            ;;
        "")
            # Full setup
            log_info "Starting full AI Employee production setup..."
            echo ""
            install_system_dependencies
            setup_python_environment
            install_pm2
            setup_directories
            setup_environment
            start_services
            echo ""
            log_success "=========================================="
            log_success "AI Employee Production Setup Complete!"
            log_success "=========================================="
            echo ""
            echo "Next steps:"
            echo "1. Edit .env file with your credentials"
            echo "2. Run: $0 --health"
            echo "3. View logs: $0 --logs"
            echo ""
            echo "Useful commands:"
            echo "  $0 --start    - Start all services"
            echo "  $0 --stop     - Stop all services"
            echo "  $0 --restart  - Restart all services"
            echo "  $0 --status   - Check status"
            echo "  $0 --health   - Health check"
            echo ""
            ;;
        *)
            log_error "Unknown command: $1"
            show_help
            exit 1
            ;;
    esac
}

# Run main function
main "$@"
