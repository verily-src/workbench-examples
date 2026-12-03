#!/usr/bin/env python3
"""
wb_migrate_access.py: copy each OLD email's group, pod (and optionally org)
roles onto its NEW email. Group roles drive pod, workspace and data collection
access, so this restores all group-based access.

Safe by design: DRY RUN unless --apply is given; only ever GRANTS; never
revokes and never touches the old account. Re-running is harmless.

Run as an org admin who is also ADMIN on the groups being changed (only a
group ADMIN can grant roles on that group). The new emails must already be
invited and have accepted (`wb org user invite --org <org> --email <new>`).

COMMAND SYNTAX VERIFICATION
===========================
Before using --apply with real data, you MUST verify that the grant command
syntax matches your wb CLI version. The POD_GRANT command is officially
documented. The GROUP_GRANT and ORG_GRANT commands were inferred from pattern
matching and must be verified. Use either method:

1. Auto-check (recommended): Run with --verify-commands
   python3 wb_migrate_access.py --org <org> --map wave1.csv --verify-commands

2. Manual check: Run these commands and verify they show help text:
   wb group role grant user --help
   wb organization role grant user --help

EXAMPLES
========
  python3 wb_migrate_access.py --org oxford-imcm --map wave1.csv --verify-commands
  python3 wb_migrate_access.py --org oxford-imcm --map wave1.csv            # dry run
  python3 wb_migrate_access.py --org oxford-imcm --map wave1.csv --apply    # grant
  python3 wb_verify_access.py  --org oxford-imcm --map wave1.csv            # then verify

Mapping CSV header: old_email,new_email   (see mapping.example.csv)

Not covered: group MEMBER expiration is not copied (grants use the group
default); individually shared workspaces and direct data collection grants are
not group-based and need the owners to share (see the plan, section 11).

Written from the published `wb` CLI reference; command syntax verified before
use with --verify-commands or manual `wb ... --help` checks.
"""
import argparse
import datetime
import sys

import wb_common as c

# Command templates. POD_GRANT is documented and verified. GROUP_GRANT and
# ORG_GRANT are inferred from CLI pattern and MUST be verified before use.
# See verify_grant_commands() in wb_common.py and --verify-commands flag.
#
# FLAG ORDER: wb uses named arguments; flag order doesn't matter. These
# templates show the typical order. If a command fails, check:
#   wb group role grant user --help
#   wb organization role grant user --help
#
GROUP_GRANT = ["group", "role", "grant", "user", "--name", "{res}", "--org", "{org}",
               "--email", "{email}", "--role", "{role}"]
POD_GRANT = ["pod", "role", "grant", "--email", "{email}", "--org", "{org}",
             "--pod", "{res}", "--role", "{role}"]
ORG_GRANT = ["organization", "role", "grant", "user", "--org", "{org}",
             "--email", "{email}", "--role", "{role}"]
TEMPLATES = {"group": GROUP_GRANT, "pod": POD_GRANT, "org": ORG_GRANT}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--org", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--verify-commands", action="store_true",
                   help="check that wb grant commands exist for this CLI version, then exit")
    ap.add_argument("--apply", action="store_true", help="actually grant (default is dry run)")
    ap.add_argument("--skip-pods", action="store_true")
    ap.add_argument("--include-org-roles", action="store_true")
    ap.add_argument("--groups", help="file with one group name per line (skips discovery)")
    ap.add_argument("--raw-dump", action="store_true")
    ap.add_argument("--wb", default="wb")
    ap.add_argument("--out")
    a = ap.parse_args()

    # Pre-flight check: verify commands exist
    if a.verify_commands:
        ok, messages = c.verify_grant_commands(a.wb)
        for msg in messages:
            print(msg)
        if not ok:
            print("\nCommand verification FAILED. Check the output above and confirm with:", file=sys.stderr)
            print("  wb group role grant user --help", file=sys.stderr)
            print("  wb organization role grant user --help", file=sys.stderr)
            sys.exit(1)
        print("\nAll grant commands verified. Safe to use --apply.")
        sys.exit(0)

    pairs = c.load_pairs(a.map)
    groups, pods = c.discover(a.org, a.wb, a.groups, a.skip_pods)
    print(f"org={a.org} users={len(pairs)} groups={len(groups)} pods={len(pods)} "
          f"mode={'APPLY' if a.apply else 'DRY RUN'}")
    if a.raw_dump:
        return c.raw_dump(a.org, groups, pods, a.wb)

    # Refuse to grant to emails that are not yet Active in the org.
    states = c.user_states(a.org, a.wb)
    not_ready = [n for _, n in pairs if states.get(n) != "ACTIVE"]
    if not_ready:
        print("New emails not ACTIVE in the org (invite/accept first): " + ", ".join(not_ready), file=sys.stderr)
        if a.apply:
            sys.exit(1)

    snap, warnings = c.snapshot(a.org, groups, pods, a.wb, a.include_org_roles)
    rows, pending, failed = [], 0, 0
    for (scope, res), members in sorted(snap.items()):
        for old, new in pairs:
            for role in sorted(members.get(old, set())):
                if role in members.get(new, set()):
                    rows.append((scope, res, old, new, role, "already_present"))
                    continue
                status = "would_grant"
                if a.apply:
                    cmd = [t.format(res=res, org=a.org, email=new, role=role) for t in TEMPLATES[scope]]
                    try:
                        c.wb(cmd, a.wb)
                        status = "granted"
                    except Exception as e:
                        status, failed = "FAILED", failed + 1
                        error_msg = str(e)
                        # Provide better error context if it looks like a command-not-found
                        if "not found" in error_msg.lower() or "no such" in error_msg.lower():
                            error_msg += f" [scope={scope}] - Verify with: wb {' '.join(TEMPLATES[scope][:3])} --help"
                        warnings.append(error_msg)
                pending += status == "would_grant"
                rows.append((scope, res, old, new, role, status))

    out = a.out or f"migrate_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv"
    c.write_report(out, ["scope", "resource", "old_email", "new_email", "role", "status"], rows)
    print(f"\n{'old_email':36} {'new_email':36} present  {'granted' if a.apply else 'to_grant'}  failed")
    for old, new in pairs:
        n = lambda *s: sum(1 for r in rows if r[2] == old and r[3] == new and r[5] in s)
        print(f"{old:36} {new:36} {n('already_present'):<8} {n('granted', 'would_grant'):<9} {n('FAILED')}")
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)
    print(f"\nreport: {out}")
    if a.apply:
        if failed:
            print("Some grants FAILED. Check warnings above. Verify command syntax with:", file=sys.stderr)
            print("  python3 wb_migrate_access.py --org <org> --map <map> --verify-commands", file=sys.stderr)
            sys.exit(1)
        print("Next: python3 wb_verify_access.py with the same --org and --map.")
    elif pending:
        print("Dry run only. Re-run with --apply to grant the roles above.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
