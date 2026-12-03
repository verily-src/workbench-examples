# Workbench Access Migration: Overview

**Repository Branch:** [`feature/oxford-access-migration`](https://github.com/verily-src/workbench-examples/tree/feature/oxford-access-migration)

## What This Is

A suite of three Python scripts that automatically migrate user access from personal emails to institutional emails in Verily Workbench. Designed for Oxford IMCM's org admins managing the transition from Google-backed personal accounts to official institutional accounts.

The key insight: group membership in Workbench controls access to pods, workspaces, and data collections. These scripts copy that group-based access to new accounts without touching the old ones.

## Why It Matters

**Manual migration is risky and tedious.** An org admin would need to:
- Individually search for each old email's roles across all groups and pods
- Manually grant each role to the new email
- Spot-check each user to verify completeness

These scripts automate the entire process and include verification.

## Downtime and Access: No Disruption Expected

**Users will experience NO downtime during migration.** The process is designed as a soft cutover:

1. **During migration** (new email invited and roles granted)
   - Old email: fully functional, retains all access
   - New email: fully functional once roles are granted
   - Both emails work simultaneously
   - **Result:** Zero disruption; users can test the new email at their own pace

2. **After old email is disabled** (Phase 4, manual step by org admin)
   - Old email: access revoked
   - New email: must be used going forward
   - **This is not done by these scripts.** An org admin manually disables the old account after verification is complete.

**Timeline:** No time limit. Users can keep both emails active as long as needed during the transition period. The org admin controls when to disable the old email.

## Three Scripts, One Workflow

| Script | Purpose | Safety |
|--------|---------|--------|
| **wb_migrate_access.py** | Grants roles from old email to new email | Dry-run by default; `--apply` required to make changes |
| **wb_verify_access.py** | Confirms new email has all roles from old email | Read-only; can be run anytime |
| **wb_common.py** | Shared utilities (not run directly) | Used by the other two scripts |

## How It Works

1. **Admin provides a CSV mapping** of old → new emails
2. **Script discovers** all groups and pods in the organization
3. **Script reads** what roles each old email has
4. **Script grants** those same roles to new emails (or shows what would happen in dry-run mode)
5. **Admin verifies** that new accounts now have all expected access

## Key Features

✓ **Safe by design** — Dry-run mode by default, only grants (never revokes), never modifies the old account  
✓ **Batch processing** — Migrate multiple users at once from a simple CSV  
✓ **Comprehensive** — Copies group roles, pod roles, and optionally org-level roles  
✓ **Verification built-in** — Read-only verification script to confirm migration success  
✓ **Tolerant parsing** — Handles undocumented `wb` CLI JSON response formats  
✓ **Clear reporting** — Timestamped CSV reports of all actions  
✓ **Zero downtime** — Old and new emails work simultaneously; no service interruption  

## Quick Start

```bash
# 1. Create a mapping file (old_email,new_email)
cp mapping.example.csv wave1.csv
# ... edit wave1.csv with real email pairs ...

# 2. Invite new emails and wait for acceptance
wb org user invite --org oxford-imcm --email new.user@institution.edu

# 3. Verify commands exist for your wb CLI version
python3 wb_migrate_access.py --org oxford-imcm --map wave1.csv --verify-commands

# 4. Dry run (see what would happen)
python3 wb_migrate_access.py --org oxford-imcm --map wave1.csv

# 5. Apply (actually grant roles)
python3 wb_migrate_access.py --org oxford-imcm --map wave1.csv --apply

# 6. Verify (confirm it worked)
python3 wb_verify_access.py --org oxford-imcm --map wave1.csv
```

## Important: Command Verification

Before using `--apply`, you **must** verify that the `wb` grant commands match your CLI version. The pod grant command is officially documented; group and org grant commands were inferred. 

**Automated check (recommended):**
```bash
python3 wb_migrate_access.py --org oxford-imcm --map wave1.csv --verify-commands
```

If this passes, you're good to go.

## What It Covers

✓ Group membership and roles  
✓ Pod access and roles  
✓ Org-level roles (optional)  

## What It Doesn't Cover

✗ **Group member expiration** — Grants use the group's default expiration  
✗ **Individually shared workspaces** — Workspace owners must share directly with new email  
✗ **Direct data collection grants** — Must be shared by their owners  

(These require manual follow-up; the scripts handle the bulk of automated, group-based access.)

## Exit Codes

| Script | Exit 0 | Exit 2 |
|--------|--------|--------|
| **wb_migrate_access.py** | Success or dry-run only | At least one grant failed |
| **wb_verify_access.py** | All users pass | At least one user missing expected roles |

Useful for CI/CD gating or automated checklists.

## Full Documentation

See the [complete README](https://github.com/verily-src/workbench-examples/blob/feature/oxford-access-migration/access-migration/README.md) for detailed options, troubleshooting, and known limitations.

