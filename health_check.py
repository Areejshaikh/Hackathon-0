#!/usr/bin/env python3
"""
AI Employee - Health Check Script
Monitor system health and alert on issues

Usage:
    python health_check.py              # Full health check
    python health_check.py --quick      # Quick check
    python health_check.py --json       # JSON output
    python health_check.py --alert      # Check and send alerts
"""

import os
import sys
import json
import subprocess
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

# Configuration
BASE_DIR = Path(__file__).parent
LOGS_DIR = BASE_DIR / "Logs"
VAULT_DIR = BASE_DIR / "AI_Employee_vault"
HEALTH_LOG = LOGS_DIR / "health_check.log"

# Critical services to monitor
CRITICAL_SERVICES = [
    "ae-orchestrator",
    "ae-file-watcher",
    "ae-ralph-wiggum",
    "ae-error-recovery"
]

# Optional services
OPTIONAL_SERVICES = [
    "ae-task-planner",
    "ae-human-approval",
    "ae-ceo-briefing",
    "ae-personal-tasks",
    "ae-twitter-agent",
    "ae-meta-social",
    "ae-mcp-business",
    "ae-mcp-odoo"
]

# Thresholds
MAX_LOG_SIZE_MB = 100
MIN_DISK_SPACE_GB = 5
MAX_MEMORY_PERCENT = 90


def run_command(cmd: str) -> str:
    """Run shell command and return output."""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.stdout.strip()
    except Exception as e:
        return f"Error: {e}"


def check_pm2_services() -> Dict[str, Any]:
    """Check PM2 service status."""
    result = {
        "status": "healthy",
        "services": [],
        "issues": []
    }

    # Get PM2 list
    pm2_output = run_command("pm2 list --json")
    
    try:
        services = json.loads(pm2_output)
        
        for service in services:
            service_name = service.get("name", "unknown")
            status = service.get("pm2_env", {}).get("status", "unknown")
            restart_count = service.get("pm2_env", {}).get("restart_time", 0)
            memory = service.get("pm2_env", {}).get("monit", {}).get("memory", 0)
            cpu = service.get("pm2_env", {}).get("monit", {}).get("cpu", 0)
            
            service_info = {
                "name": service_name,
                "status": status,
                "restarts": restart_count,
                "memory_mb": round(memory / 1024 / 1024, 2),
                "cpu_percent": cpu
            }
            
            result["services"].append(service_info)
            
            # Check for issues
            if status != "online":
                result["issues"].append(f"Service {service_name} is {status}")
                if service_name in CRITICAL_SERVICES:
                    result["status"] = "critical"
                else:
                    result["status"] = "warning"
            
            if restart_count > 10:
                result["issues"].append(f"Service {service_name} has restarted {restart_count} times")
                
    except json.JSONDecodeError:
        result["status"] = "critical"
        result["issues"].append("Failed to parse PM2 output")
    except Exception as e:
        result["status"] = "critical"
        result["issues"].append(f"PM2 check failed: {e}")
    
    return result


def check_disk_space() -> Dict[str, Any]:
    """Check disk space."""
    result = {
        "status": "healthy",
        "total_gb": 0,
        "used_gb": 0,
        "available_gb": 0,
        "percent_used": 0,
        "issues": []
    }
    
    try:
        output = run_command(f"df -BG {BASE_DIR} | tail -1")
        parts = output.split()
        
        if len(parts) >= 4:
            total = int(parts[1].replace('G', ''))
            used = int(parts[2].replace('G', ''))
            available = int(parts[3].replace('G', ''))
            percent = int(parts[4].replace('%', ''))
            
            result["total_gb"] = total
            result["used_gb"] = used
            result["available_gb"] = available
            result["percent_used"] = percent
            
            if available < MIN_DISK_SPACE_GB:
                result["status"] = "warning"
                result["issues"].append(f"Low disk space: {available}GB available")
            
            if percent > 90:
                result["status"] = "critical"
                result["issues"].append(f"Disk space critical: {percent}% used")
                
    except Exception as e:
        result["status"] = "warning"
        result["issues"].append(f"Disk check failed: {e}")
    
    return result


def check_memory() -> Dict[str, Any]:
    """Check memory usage."""
    result = {
        "status": "healthy",
        "total_mb": 0,
        "used_mb": 0,
        "percent_used": 0,
        "issues": []
    }
    
    try:
        output = run_command("free -m | grep Mem")
        parts = output.split()
        
        if len(parts) >= 3:
            total = int(parts[1])
            used = int(parts[2])
            percent = round((used / total) * 100, 2)
            
            result["total_mb"] = total
            result["used_mb"] = used
            result["percent_used"] = percent
            
            if percent > MAX_MEMORY_PERCENT:
                result["status"] = "warning"
                result["issues"].append(f"High memory usage: {percent}%")
                
    except Exception as e:
        result["status"] = "warning"
        result["issues"].append(f"Memory check failed: {e}")
    
    return result


def check_log_files() -> Dict[str, Any]:
    """Check log file sizes."""
    result = {
        "status": "healthy",
        "total_size_mb": 0,
        "large_files": [],
        "issues": []
    }
    
    try:
        if LOGS_DIR.exists():
            total_size = 0
            for log_file in LOGS_DIR.glob("*.log"):
                size_mb = log_file.stat().st_size / 1024 / 1024
                total_size += size_mb
                
                if size_mb > MAX_LOG_SIZE_MB:
                    result["large_files"].append({
                        "file": log_file.name,
                        "size_mb": round(size_mb, 2)
                    })
                    result["issues"].append(f"Large log file: {log_file.name} ({size_mb:.2f}MB)")
            
            result["total_size_mb"] = round(total_size, 2)
            
            if total_size > MAX_LOG_SIZE_MB * 5:
                result["status"] = "warning"
                result["issues"].append(f"Total log size large: {total_size:.2f}MB")
                
    except Exception as e:
        result["status"] = "warning"
        result["issues"].append(f"Log check failed: {e}")
    
    return result


def check_vault_structure() -> Dict[str, Any]:
    """Check vault directory structure."""
    result = {
        "status": "healthy",
        "directories": [],
        "missing": [],
        "issues": []
    }
    
    required_dirs = [
        "Inbox",
        "Needs_Action",
        "Done",
        "Personal",
        "Reports",
        "Accounting",
        "Errors"
    ]
    
    for dir_name in required_dirs:
        dir_path = VAULT_DIR / dir_name
        if dir_path.exists() and dir_path.is_dir():
            result["directories"].append(dir_name)
        else:
            result["missing"].append(dir_name)
            result["issues"].append(f"Missing directory: {dir_name}")
    
    if result["missing"]:
        result["status"] = "warning"
    
    return result


def check_recent_errors() -> Dict[str, Any]:
    """Check for recent errors in logs."""
    result = {
        "status": "healthy",
        "error_count": 0,
        "recent_errors": [],
        "issues": []
    }
    
    try:
        error_log = LOGS_DIR / "errors.log"
        if error_log.exists():
            # Get last 10 lines
            output = run_command(f"tail -20 {error_log}")
            if output and "Error" in output:
                lines = output.split('\n')
                error_lines = [l for l in lines if "ERROR" in l or "Error" in l][-5:]
                result["error_count"] = len(error_lines)
                result["recent_errors"] = error_lines
                
                if len(error_lines) > 3:
                    result["status"] = "warning"
                    result["issues"].append(f"Multiple recent errors: {len(error_lines)}")
                    
    except Exception as e:
        result["issues"].append(f"Error log check failed: {e}")
    
    return result


def run_health_check(quick: bool = False) -> Dict[str, Any]:
    """Run complete health check."""
    results = {
        "timestamp": datetime.now().isoformat(),
        "overall_status": "healthy",
        "checks": {}
    }
    
    # Run checks
    results["checks"]["pm2_services"] = check_pm2_services()
    results["checks"]["disk_space"] = check_disk_space()
    results["checks"]["memory"] = check_memory()
    
    if not quick:
        results["checks"]["log_files"] = check_log_files()
        results["checks"]["vault_structure"] = check_vault_structure()
        results["checks"]["recent_errors"] = check_recent_errors()
    
    # Determine overall status
    statuses = [check["status"] for check in results["checks"].values()]
    
    if "critical" in statuses:
        results["overall_status"] = "critical"
    elif "warning" in statuses:
        results["overall_status"] = "warning"
    
    return results


def print_health_report(results: Dict[str, Any]) -> None:
    """Print formatted health report."""
    print("\n" + "=" * 60)
    print("AI Employee Health Check Report")
    print("=" * 60)
    print(f"Timestamp: {results['timestamp']}")
    print(f"Overall Status: {results['overall_status'].upper()}")
    print("=" * 60)
    
    # PM2 Services
    pm2 = results["checks"].get("pm2_services", {})
    print(f"\n📦 PM2 Services ({pm2.get('status', 'unknown')})")
    print("-" * 40)
    for service in pm2.get("services", []):
        icon = "✅" if service["status"] == "online" else "❌"
        print(f"  {icon} {service['name']}: {service['status']}")
        print(f"     Restarts: {service['restarts']} | Memory: {service['memory_mb']}MB | CPU: {service['cpu_percent']}%")
    
    # Disk Space
    disk = results["checks"].get("disk_space", {})
    print(f"\n💾 Disk Space ({disk.get('status', 'unknown')})")
    print("-" * 40)
    print(f"  Total: {disk.get('total_gb', 0)}GB | Used: {disk.get('used_gb', 0)}GB | Available: {disk.get('available_gb', 0)}GB")
    print(f"  Usage: {disk.get('percent_used', 0)}%")
    
    # Memory
    memory = results["checks"].get("memory", {})
    print(f"\n🧠 Memory ({memory.get('status', 'unknown')})")
    print("-" * 40)
    print(f"  Total: {memory.get('total_mb', 0)}MB | Used: {memory.get('used_mb', 0)}MB")
    print(f"  Usage: {memory.get('percent_used', 0)}%")
    
    # Log Files
    if "log_files" in results["checks"]:
        logs = results["checks"]["log_files"]
        print(f"\n📝 Log Files ({logs.get('status', 'unknown')})")
        print("-" * 40)
        print(f"  Total Size: {logs.get('total_size_mb', 0)}MB")
        if logs.get("large_files"):
            print(f"  Large Files:")
            for f in logs["large_files"]:
                print(f"    - {f['file']}: {f['size_mb']}MB")
    
    # Vault Structure
    if "vault_structure" in results["checks"]:
        vault = results["checks"]["vault_structure"]
        print(f"\n🗄️ Vault Structure ({vault.get('status', 'unknown')})")
        print("-" * 40)
        print(f"  Found: {', '.join(vault.get('directories', []))}")
        if vault.get("missing"):
            print(f"  Missing: {', '.join(vault.get('missing', []))}")
    
    # Recent Errors
    if "recent_errors" in results["checks"]:
        errors = results["checks"]["recent_errors"]
        print(f"\n⚠️ Recent Errors ({errors.get('status', 'unknown')})")
        print("-" * 40)
        print(f"  Count: {errors.get('error_count', 0)}")
        if errors.get("recent_errors"):
            for err in errors["recent_errors"][-3:]:
                print(f"    {err[:80]}...")
    
    # Issues Summary
    all_issues = []
    for check in results["checks"].values():
        all_issues.extend(check.get("issues", []))
    
    if all_issues:
        print(f"\n⚠️ Issues Found ({len(all_issues)})")
        print("-" * 40)
        for issue in all_issues:
            print(f"  • {issue}")
    else:
        print(f"\n✅ No issues found")
    
    print("\n" + "=" * 60)


def save_health_log(results: Dict[str, Any]) -> None:
    """Save health check results to log."""
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        
        with open(HEALTH_LOG, "a") as f:
            f.write(f"\n{'='*60}\n")
            f.write(f"Health Check: {results['timestamp']}\n")
            f.write(f"Status: {results['overall_status']}\n")
            f.write(f"{'='*60}\n")
            
            # Write issues
            for check_name, check_result in results["checks"].items():
                for issue in check_result.get("issues", []):
                    f.write(f"[{check_name}] {issue}\n")
                    
    except Exception as e:
        print(f"Failed to save health log: {e}")


def main():
    parser = argparse.ArgumentParser(description="AI Employee Health Check")
    parser.add_argument("--quick", action="store_true", help="Quick check (skip detailed checks)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--alert", action="store_true", help="Check and alert on issues")
    
    args = parser.parse_args()
    
    # Run health check
    results = run_health_check(quick=args.quick)
    
    # Save to log
    save_health_log(results)
    
    # Output results
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print_health_report(results)
    
    # Alert on critical issues
    if args.alert and results["overall_status"] == "critical":
        print("\n⚠️ CRITICAL ISSUES DETECTED!")
        print("Recommended action: pm2 restart all")
        sys.exit(2)
    elif results["overall_status"] == "warning":
        sys.exit(1)
    
    sys.exit(0)


if __name__ == "__main__":
    main()
