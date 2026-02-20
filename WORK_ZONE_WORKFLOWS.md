# Work-Zone Architecture - Example Workflows

This document provides concrete examples of how tasks flow through the cloud vs local work-zone architecture.

---

## Workflow 1: Email Reply

### Scenario
Customer inquiry arrives via email needing a response.

### Step-by-Step Flow

```
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 1: Email arrives - Local machine receives                           │
├──────────────────────────────────────────────────────────────────────────┤
│ Location: Inbox/email_inquiry_20260219.md                                │
│ Content: "Hi, I'm interested in your AI services..."                     │
│ Action: User moves to Needs_Action/email/                                │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 2: Cloud picks up (within 2 min via cron sync)                      │
├──────────────────────────────────────────────────────────────────────────┤
│ Cloud sync pulls: ./sync.sh pull                                         │
│ File moved: Needs_Action/email/ → Work_Zones/cloud/                      │
│ Claim recorded: task_20260219_abc123 → cloud                             │
│ Action: Cloud AI drafts reply                                            │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 3: Cloud creates approval request                                   │
├──────────────────────────────────────────────────────────────────────────┤
│ File created: Work_Zones/cloud/task_20260219_abc123_reply_draft.md       │
│ Content:                                                                 │
│   # Email Draft                                                          │
│   ## Original Message                                                    │
│   [customer inquiry]                                                     │
│   ## Draft Reply                                                         │
│   [AI-generated response]                                                │
│ Action: Move to Needs_Approval/email/                                    │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 4: Local reviews and approves                                       │
├──────────────────────────────────────────────────────────────────────────┤
│ User sees: Needs_Approval/email/task_20260219_abc123_reply_draft.md      │
│ Action: User reviews, edits if needed                                    │
│ Decision: Move to Approved/email/ (or add .approved extension)           │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ STEP 5: Local sends email                                                │
├──────────────────────────────────────────────────────────────────────────┤
│ Command: python work_zone_processor.py --zone local                      │
│ Action: Execute email send via local email client                        │
│ Result: Email sent from your account                                     │
│ Cleanup: Task marked complete in .work_zone_state.json                   │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Workflow 2: Social Media Post

### Scenario
Create and post a promotional social media update.

### Step-by-Step Flow

```
1. CREATE TASK (Local)
   ┌─────────────────────────────────────────┐
   │ File: Needs_Action/social/promo_feb.md  │
   │ Content: "Create post about new feature"│
   └─────────────────────────────────────────┘
                    │
                    ▼
2. CLOUD DRAFTS (Auto-sync)
   ┌─────────────────────────────────────────┐
   │ Cloud sync pulls new file               │
   │ Claims task via move to Work_Zones/cloud│
   │ Creates: post_draft_promo_feb.md        │
   │ Content:                                │
   │   🚀 Exciting News!                     │
   │   Our new AI feature is here...         │
   │   #AI #Automation #Tech                 │
   └─────────────────────────────────────────┘
                    │
                    ▼
3. APPROVAL REQUEST (Cloud)
   ┌─────────────────────────────────────────┐
   │ File: Needs_Approval/social/            │
   │       approval_task_20260219_xyz.md     │
   │ Status: Awaiting local approval         │
   └─────────────────────────────────────────┘
                    │
                    ▼
4. LOCAL DECISION (User)
   ┌─────────────────────────────────────────┐
   │ User reviews draft                      │
   │ Options:                                │
   │   ✓ Approve → Move to Approved/social/  │
   │   ✗ Reject → Add .rejected extension    │
   │   ✏️ Edit → Modify then approve          │
   └─────────────────────────────────────────┘
                    │
                    ▼
5. EXECUTE POST (Local)
   ┌─────────────────────────────────────────┐
   │ Local processor executes:               │
   │ - Twitter/X API call                    │
   │ - LinkedIn API call                     │
   │ - Facebook/Instagram via Meta API       │
   │ Result: Post published                  │
   └─────────────────────────────────────────┘
```

---

## Workflow 3: Payment Processing

### Scenario
Process an invoice payment (local-only operation).

```
┌─────────────────────────────────────────────────────────────────┐
│ Payment tasks NEVER go to cloud (sensitive data)                │
├─────────────────────────────────────────────────────────────────┤
│ 1. Invoice received → Needs_Action/general/invoice_001.md       │
│ 2. Local processor claims → Work_Zones/local/                   │
│ 3. Local executes payment via Odoo API                          │
│ 4. Receipt saved → Approved/general/                            │
└─────────────────────────────────────────────────────────────────┘
```

**Key Point:** Payment files are marked with `.local_only` extension and excluded from Git sync.

---

## Workflow 4: WhatsApp Message

### Scenario
Send WhatsApp message to client (requires local session).

```
┌─────────────────────────────────────────────────────────────────┐
│ WhatsApp requires local session (authentication tokens)         │
├─────────────────────────────────────────────────────────────────┤
│ 1. Message request → Needs_Action/general/whatsapp_client.md    │
│ 2. Local claims → Work_Zones/local/                             │
│ 3. Local WhatsApp session sends message                         │
│ 4. Confirmation → Approved/general/                             │
└─────────────────────────────────────────────────────────────────┘
```

---

## Conflict Prevention Examples

### Example 1: Simultaneous Claim Attempt

```
Scenario: Both cloud and local try to claim same task

Timeline:
T0: File exists in Needs_Action/email/task.md
T1: Cloud sync runs, moves file to Work_Zones/cloud/
T2: Local tries to move same file - FILE NOT FOUND
T3: Local checks .work_zone_state.json - sees cloud ownership
T4: Local waits or processes different task

Result: Claim-by-move rule prevents conflict
```

### Example 2: Edit Conflict Prevention

```
Scenario: Cloud drafting while local tries to edit

Timeline:
T0: Cloud owns task_abc (in Work_Zones/cloud/)
T1: Local tries to edit task_abc
T2: File lock (.work_zone.lock) shows cloud as writer
T3: Local blocked from writing
T4: Local can only read or wait for release

Result: Single-writer rule prevents corruption
```

---

## File Naming Conventions

| Pattern | Purpose | Example |
|---------|---------|---------|
| `task_YYYYMMDD_HHMMSS_<hash>.md` | Auto-generated task ID | `task_20260219_143022_a1b2c3.md` |
| `approval_<task_id>.md` | Approval requests | `approval_task_20260219_abc.md` |
| `<name>_draft.md` | Draft content | `email_reply_draft.md` |
| `*.approved` | Approved files | `post_feb.md.approved` |
| `*.rejected` | Rejected files | `post_feb.md.rejected` |
| `*.local_only` | Never sync to cloud | `payment_inv001.md.local_only` |

---

## State File Structure

`.work_zone_state.json`:
```json
{
  "tasks": {
    "task_20260219_abc123": {
      "zone": "cloud",
      "file_path": "/path/to/Work_Zones/cloud/task_20260219_abc123.md",
      "claimed_at": "2026-02-19T14:30:22",
      "status": "in_progress"
    }
  },
  "zone_ownership": {
    "task_20260219_abc123": "cloud"
  },
  "history": [
    {
      "action": "claim",
      "task_id": "task_20260219_abc123",
      "zone": "cloud",
      "timestamp": "2026-02-19T14:30:22"
    }
  ]
}
```

---

## Running the Processor

### Cloud (Automated via Cron)
```bash
# Add to crontab for continuous processing
*/2 * * * * cd /path/to/bronze-ai-employee && \
    python work_zone_processor.py --zone cloud --once >> Logs/work_zone.log 2>&1
```

### Local (Manual or On-Demand)
```bash
# Process pending approvals
python work_zone_processor.py --zone local --once

# Process specific category
python work_zone_processor.py --zone local --category email --once

# Continuous local processing (optional)
python work_zone_processor.py --zone local
```

---

## Monitoring & Debugging

### Check Active Claims
```bash
cat .work_zone_state.json | python -m json.tool
```

### View Work Zone Contents
```bash
# Cloud work zone
ls -la Work_Zones/cloud/

# Local work zone
ls -la Work_Zones/local/

# Pending approvals
ls -la Needs_Approval/*/
```

### Check Lock Status
```bash
cat .work_zone.lock
# Format: zone:pid:timestamp
```

### View Processing Logs
```bash
tail -f Logs/work_zone.log
```

---

## Best Practices

### DO:
✅ Move files to trigger processing (claim-by-move)
✅ Check `.work_zone_state.json` before manual edits
✅ Use category subfolders for organization
✅ Add `.local_only` extension for sensitive data
✅ Review approval requests promptly

### DON'T:
❌ Edit files in `Work_Zones/` without checking ownership
❌ Delete `.work_zone.lock` while processor is running
❌ Put payment/WhatsApp data in cloud-synced folders
❌ Skip approval step for cloud-generated content
