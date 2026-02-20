#!/bin/bash
# AI Employee - Quick Start Script
# Run this to verify and start your AI Employee system

set -e

echo "╔════════════════════════════════════════════════════════╗"
echo "║     AI Employee - Bronze/Silver Tier System           ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

PROJECT_DIR="/mnt/d/h-0/bronze-ai-employee"
cd "$PROJECT_DIR"

# Check Python
echo "📌 Checking Python..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo "  ✅ $PYTHON_VERSION"
else
    echo "  ❌ Python 3 not found!"
    exit 1
fi

echo ""
echo "📌 Checking Directory Structure..."

# Check required directories
DIRECTORIES=("Inbox" "Needs_Action" "Done" "Needs_Approval" "AI_Employee_vault" "Logs" "Core")
for dir in "${DIRECTORIES[@]}"; do
    if [ -d "$dir" ]; then
        echo "  ✅ $dir/"
    else
        echo "  ⚠️  $dir/ (creating...)"
        mkdir -p "$dir"
    fi
done

echo ""
echo "📌 Checking Core Scripts..."

# Check required scripts
SCRIPTS=("watch_inbox.py" "task_planner.py" "silver_scheduler.py" "human_approval.py" "mcp_execute.py")
for script in "${SCRIPTS[@]}"; do
    if [ -f "$script" ]; then
        echo "  ✅ $script"
    else
        echo "  ❌ $script (missing)"
    fi
done

echo ""
echo "📌 Checking Agent Skills..."

SKILLS_COUNT=$(ls -1 Core/*.py 2>/dev/null | wc -l)
echo "  ✅ $SKILLS_COUNT skills in Core/"

echo ""
echo "📌 Checking Documentation..."

DOCS_COUNT=$(ls -1 .claude/skills/*/SKILL.md 2>/dev/null | wc -l)
echo "  ✅ $DOCS_COUNT skill documents in .claude/skills/"

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║                  SYSTEM STATUS                         ║"
echo "╚════════════════════════════════════════════════════════╝"

# Run scheduler status
python3 silver_scheduler.py --status

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║                  QUICK START OPTIONS                   ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""
echo "  1. Run Full System (Recommended)"
echo "     python3 silver_scheduler.py --daemon"
echo ""
echo "  2. Run Single Cycle"
echo "     python3 silver_scheduler.py --once"
echo ""
echo "  3. Add a New Task"
echo "     echo 'Your task' > Inbox/my_task.md"
echo ""
echo "  4. View Reports"
echo "     cat AI_Employee_vault/Reports/CEO_weekly.md"
echo ""
echo "  5. Check Logs"
echo "     tail -f Logs/ai_employee.log"
echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║  📖 Full documentation: PROJECT_ASSESSMENT.md         ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""
