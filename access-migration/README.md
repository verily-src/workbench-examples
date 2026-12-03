# Workbench access migration scripts

Copy each user's group, pod (and optionally org) roles from an old email to a new email in a Verily Workbench organization, then verify the result.

| Field | Detail |
| :--- | :--- |
| **Scripts** | `wb_migrate_access.py`, `wb_verify_access.py`, `wb_common.py` |
| **Requirements** | Python 3.8+ (standard library only) and the `wb` CLI, authenticated |
| **Run as** | An org admin who is also ADMIN on each group being changed |
| **Status** | Written from published `wb` CLI reference; command syntax must be verified before use |

## Critical: Verify wb CLI command syntax before first use

The scripts use `wb` CLI commands to grant roles. Some are officially documented and some are inferred. **You must verify the commands match your `wb` CLI version before using `--apply`.**

### Quick verification (recommended)

```bash
# This checks that all grant commands exist for your wb version
python3 wb_migrate_access.py --org <org> --map wave1.csv --verify-commands
```

If this succeeds, the grant commands are ready. If it fails, follow the manual steps below.

### Manual verification

Run these three commands and confirm they show help text (not errors):

```bash
wb pod role grant --help                      # Officially documented ✓
wb group role grant user --help               # Must verify ⚠️
wb organization role grant user --help        # Must verify ⚠️
```

The help text should show:
- `pod role grant`: officially documented flags (reference implementation)
- `group role grant user`: verify it accepts `--name`, `--org`, `--email`, `--role`
- `organization role grant user`: verify it accepts `--org`, `--email`, `--role`

If any command is missing or shows unexpected flags, do not proceed with `--apply`.

## Quick start

1. Make a mapping file with the header `old_email,new_email`. Copy `mapping.example.csv` as a starting point. Real mapping files are git-ignored, so don't commit them.
2. Invite each new email and wait for it to accept: `wb org user invite --org <org> --email <new>`.
3. **Verify commands:** `python3 wb_migrate_access.py --org <org> --map wave1.csv --verify-commands`.
4. Confirm the JSON parsing against your real data: `python3 wb_migrate_access.py --org <org> --map wave1.csv --raw-dump`.
5. Dry run, which changes nothing: `python3 wb_migrate_access.py --org <org> --map wave1.csv`.
6. Grant the roles: `python3 wb_migrate_access.py --org <org> --map wave1.csv --apply`.
7. Verify: `python3 wb_verify_access.py --org <org> --map wave1.csv`.

## Behavior

- **Migrate:** It is a dry run unless you pass `--apply`. It only grants roles, never revokes them, and never touches the old account, so re-running is harmless. With `--apply` it refuses to run if any new email isn't ACTIVE in the org.
- **Verify:** It is read-only. It checks that each new email is ACTIVE and holds every role the old email holds. The exit code is 0 if all users pass and 2 if there is any gap or warning, so it can gate a checklist or CI step.
- **Reports:** Each run writes a CSV (`migrate_<timestamp>.csv` or `verify_<timestamp>.csv`). Use `--out` to choose the name.

## Options

| Option | Applies to | Effect |
| :--- | :--- | :--- |
| `--org` | Both | Organization ID (required) |
| `--map` | Both | Mapping CSV (required) |
| `--verify-commands` | Migrate | Check wb grant command syntax, then exit (do this before `--apply`) |
| `--apply` | Migrate | Actually grant roles |
| `--skip-pods` | Both | Ignore pod roles |
| `--include-org-roles` | Both | Also copy and check org-level roles |
| `--groups FILE` | Both | File with one group name per line; skips group discovery |
| `--show-extra` | Verify | Also list roles the new email has that the old one lacks |
| `--raw-dump` | Both | Print raw `wb` JSON for one group, one pod and the org user list, then exit |
| `--wb PATH` | Both | Path to the `wb` binary (default `wb`) |
| `--out FILE` | Both | Report file name |

## Command syntax reference

For reference, here are the commands used to grant roles:

| Scope | Command | Status |
| :--- | :--- | :--- |
| **Pod** | `wb pod role grant --email <EMAIL> --org <ORG> --pod <POD> --role <ROLE>` | ✓ Officially documented |
| **Group** | `wb group role grant user --name <GROUP> --org <ORG> --email <EMAIL> --role <ROLE>` | ⚠️ Inferred; must verify |
| **Org** | `wb organization role grant user --org <ORG> --email <EMAIL> --role <ROLE>` | ⚠️ Inferred; must verify |

## Known limitations

- **Unverified command flags:** The group and org grant commands were inferred from CLI patterns. Verify them before first `--apply` using `--verify-commands` or manual `wb ... --help` checks.
- **JSON parsing:** The `wb ... --format=JSON` field names aren't documented, so parsing is tolerant. Run `--raw-dump` first to inspect the real JSON.
- **Member expiration:** Group member expiration isn't copied. Grants use the group default.
- **Direct access:** Individually shared workspaces and direct data collection grants aren't group-based. Their owners need to share them with the new account, and you should spot-check by logging in as the new user.

## Sharing

- **GitHub:** Commit this folder as a repo. The `.gitignore` keeps mapping files and reports out of version control.
- **Workbench:** Add the GitHub repo to a workspace as a git repository resource, or clone it in a cloud app and run the scripts there.
