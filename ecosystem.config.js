/**
 * PM2 Ecosystem Configuration
 * AI Employee - Gold Tier Production Deployment
 * 
 * Usage:
 *   pm2 start ecosystem.config.js
 *   pm2 start ecosystem.config.js --only app-orchestrator
 *   pm2 restart ecosystem.config.js
 *   pm2 stop ecosystem.config.js
 *   pm2 delete ecosystem.config.js
 */

module.exports = {
  apps: [
    {
      /**
       * Main Orchestrator - Silver Scheduler
       * Runs every 5 minutes to coordinate all components
       */
      name: 'ae-orchestrator',
      script: 'silver_scheduler.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '500M',
      env: {
        PYTHONUNBUFFERED: '1',
        ENVIRONMENT: 'production'
      },
      error_file: './Logs/pm2-orchestrator-error.log',
      out_file: './Logs/pm2-orchestrator-out.log',
      log_file: './Logs/pm2-orchestrator-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * File Watcher - Monitors Inbox for new files
       */
      name: 'ae-file-watcher',
      script: 'watch_inbox.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-file-watcher-error.log',
      out_file: './Logs/pm2-file-watcher-out.log',
      log_file: './Logs/pm2-file-watcher-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Task Planner - Creates Plan.md files
       */
      name: 'ae-task-planner',
      script: 'task_planner.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-task-planner-error.log',
      out_file: './Logs/pm2-task-planner-out.log',
      log_file: './Logs/pm2-task-planner-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Ralph Wiggum - Autonomous Task Loop
       */
      name: 'ae-ralph-wiggum',
      script: 'Core/ralph_wiggum.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '300M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-ralph-wiggum-error.log',
      out_file: './Logs/pm2-ralph-wiggum-out.log',
      log_file: './Logs/pm2-ralph-wiggum-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Human Approval - Monitors approval requests
       */
      name: 'ae-human-approval',
      script: 'human_approval.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-human-approval-error.log',
      out_file: './Logs/pm2-human-approval-out.log',
      log_file: './Logs/pm2-human-approval-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Error Recovery - Handles failed tasks
       */
      name: 'ae-error-recovery',
      script: 'Core/error_recovery.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-error-recovery-error.log',
      out_file: './Logs/pm2-error-recovery-out.log',
      log_file: './Logs/pm2-error-recovery-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * CEO Briefing - Weekly report generator
       * Runs every Monday at 9 AM
       */
      name: 'ae-ceo-briefing',
      script: 'Core/ceo_briefing.py',
      interpreter: 'python3',
      args: '--once',
      cwd: __dirname,
      instances: 1,
      autorestart: false,
      watch: false,
      max_memory_restart: '300M',
      cron_restart: '0 9 * * 1',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-ceo-briefing-error.log',
      out_file: './Logs/pm2-ceo-briefing-out.log',
      log_file: './Logs/pm2-ceo-briefing-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Personal Task Handler - Personal domain tasks
       */
      name: 'ae-personal-tasks',
      script: 'Core/personal_task_handler.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-personal-tasks-error.log',
      out_file: './Logs/pm2-personal-tasks-out.log',
      log_file: './Logs/pm2-personal-tasks-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Twitter Agent - Twitter/X posting
       */
      name: 'ae-twitter-agent',
      script: 'Core/twitter_agent.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-twitter-agent-error.log',
      out_file: './Logs/pm2-twitter-agent-out.log',
      log_file: './Logs/pm2-twitter-agent-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Meta Social Agent - Facebook + Instagram
       */
      name: 'ae-meta-social',
      script: 'Core/meta_social_agent.py',
      interpreter: 'python3',
      args: '--daemon',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-meta-social-error.log',
      out_file: './Logs/pm2-meta-social-out.log',
      log_file: './Logs/pm2-meta-social-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Business MCP Server - Email + LinkedIn
       * Runs as stdio server for Claude integration
       */
      name: 'ae-mcp-business',
      script: 'mcp/business-mcp/server.py',
      interpreter: 'python3',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '200M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-mcp-business-error.log',
      out_file: './Logs/pm2-mcp-business-out.log',
      log_file: './Logs/pm2-mcp-business-combined.log',
      time: true,
      merge_logs: true
    },
    {
      /**
       * Odoo MCP Server - Accounting integration
       * Runs as stdio server for Claude integration
       */
      name: 'ae-mcp-odoo',
      script: 'mcp/odoo_mcp/server.py',
      interpreter: 'python3',
      cwd: __dirname,
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '300M',
      env: {
        PYTHONUNBUFFERED: '1'
      },
      error_file: './Logs/pm2-mcp-odoo-error.log',
      out_file: './Logs/pm2-mcp-odoo-out.log',
      log_file: './Logs/pm2-mcp-odoo-combined.log',
      time: true,
      merge_logs: true
    }
  ]
};
