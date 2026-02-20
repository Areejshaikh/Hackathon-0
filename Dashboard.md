# Dashboard

## Work Zone Status
| Zone | Active Tasks | Last Update |
|------|-------------|-------------|
| Cloud | 0 | 2026-02-19 |
| Local | 0 | 2026-02-19 |

---

## Work Zone Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         CLOUD ZONE                                      │
│  Responsibilities:                                                      │
│  ✓ Email Triggers          ✓ Draft replies                              │
│  ✓ Draft social posts      ✓ Write approval files only                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         LOCAL ZONE                                      │
│  Responsibilities:                                                      │
│  ✓ Final send/post action  ✓ WhatsApp sessions                          │
│  ✓ Payments                ✓ Approval decisions                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Folder Structure

```
bronze-ai-employee/
├── Needs_Action/
│   ├── email/          # New email tasks for cloud to process
│   ├── social/         # New social media tasks for cloud to process
│   └── general/        # General tasks
│
├── Needs_Approval/
│   ├── email/          # Draft emails awaiting local approval
│   ├── social/         # Draft posts awaiting local approval
│   └── general/        # General approvals
│
├── Approved/
│   ├── email/          # Completed email tasks
│   ├── social/         # Completed social posts
│   └── general/        # Completed general tasks
│
├── In_Progress/
│   ├── cloud/          # Currently processing (cloud)
│   └── local/          # Currently processing (local)
│
├── Work_Zones/
│   ├── cloud/          # Cloud workspace (auto-synced)
│   └── local/          # Local workspace (manual sync)
│
└── Inbox/              # Raw incoming items (unprocessed)
```

---

## Governance Rules

### Claim-by-Move Rule
> **First zone to move a file owns the task.**

- When a file is moved from `Needs_Action/` to a `Work_Zones/` folder, that zone claims ownership
- Other zones cannot modify claimed tasks until released
- Claim status tracked in `.work_zone_state.json`

### Single-Writer Rule
> **Only one zone writes to a task at a time.**

- File-based locking prevents concurrent modifications
- Cloud writes drafts → Local writes approvals/execution
- No simultaneous writes to same file
- Lock file: `.work_zone.lock`

---

## Task Flow

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Needs_      │     │  Work_       │     │  Needs_      │     │  Approved/   │
│  Action/     │────▶│  Zones/      │────▶│  Approval/   │────▶│              │
│              │     │  cloud/      │     │              │     │              │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
     │                      │                      │                    │
     │ 1. New task          │ 2. Draft             │ 3. Review          │ 4. Complete
     │    created           │    content           │    & decide        │    & archive
     │                      │                      │                    │
     │                      ▼                      │                    │
     │               ┌──────────────┐              │                    │
     │               │  Work_       │              │                    │
     └──────────────▶│  Zones/      │─────────────▶│                    │
                     │  local/      │   3b. Execute                     │
                     └──────────────┘     action                       │
                                                                    ▼
                                                             ┌──────────────┐
                                                             │  Dashboard   │
                                                             │  (updated)   │
                                                             └──────────────┘
```

---

## Pending Tasks
- [ ] No active tasks

## Completed Tasks
- [x] System initialized

## Recent Activity
- System initialized with work-zone architecture

---

## System Notes

### Cloud Responsibilities
| Task | Description |
|------|-------------|
| Email Triggers | Monitor and respond to incoming emails |
| Draft replies | Generate AI-powered email responses |
| Draft social posts | Create social media content |
| Approval files | Prepare files for local approval |

### Local Responsibilities
| Task | Description |
|------|-------------|
| Final send/post | Execute email send and social posting |
| WhatsApp sessions | Handle WhatsApp Business API sessions |
| Payments | Process payment transactions |
| Approvals | Review and approve/reject cloud drafts |

### Sync Behavior
| Zone | Git Sync | Frequency |
|------|----------|-----------|
| Cloud | Pull only | Every 2 minutes (cron) |
| Local | Push manually | User-triggered |

---

## Quick Commands

```bash
# Process cloud work zone
python work_zone_processor.py --zone cloud --once

# Process local work zone
python work_zone_processor.py --zone local --once

# Check work zone status
python work_zone_processor.py --zone both --once

# View active claims
cat .work_zone_state.json | jq '.zone_ownership'
```
