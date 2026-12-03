#!/usr/bin/env python3
"""
wb_verify_access.py: READ-ONLY check that each NEW email holds every group,
pod (and optionally org) role its OLD email holds. Makes no changes.

Use after wb_migrate_access.py, and again just before disabling old accounts
(plan Phase 4). Exit code 0 = every user passes; 2 = at least one gap or
problem, so it can gate a checklist or CI step.

BEFORE RUNNING
==============
If you haven't yet, verify the wb grant command syntax:
  python3 wb_migrate_access.py --org <org> --map <map> --verify-commands

EXAMPLES
========
  python3 wb_verify_access.py --org oxford-imcm --map wave1.csv

Checks per user
  1. New email is ACTIVE in the org.
  2. Every role the old email holds on a group/pod exists on the new email.
  3. (info only) roles the new email has that the old one lacks (--show-extra).

This does not test workspace or data collection access directly. Group-based
access follows from group membership; individually shared workspaces and
direct data collection grants must still be spot-checked by logging in as the
new user (plan section 6 checklist).

Written from the published `wb` CLI reference; command syntax must be verified
before use. Use --raw-dump to confirm JSON parsing first if needed.
"""
import argparse
import datetime
import sys

import wb_common as c


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--org", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--skip-pods", action="store_true")
    ap.add_argument("--include-org-roles", action="store_true")
    ap.add_argument("--show-extra", action="store_true")
    ap.add_argument("--groups")
    ap.add_argument("--raw-dump", action="store_true")
    ap.add_argument("--wb", default="wb")
    ap.add_argument("--out")
    a = ap.parse_args()

    pairs = c.load_pairs(a.map)
    groups, pods = c.discover(a.org, a.wb, a.groups, a.skip_pods)
    print(f"org={a.org} users={len(pairs)} groups={len(groups)} pods={len(pods)} mode=VERIFY (read-only)")
    if a.raw_dump:
        return c.raw_dump(a.org, groups, pods, a.wb)

    states = c.user_states(a.org, a.wb)
    snap, warnings = c.snapshot(a.org, groups, pods, a.wb, a.include_org_roles)
    rows = []  # (check, scope, resource, old, new, role, status)
    for old, new in pairs:
        st = states.get(new)
        rows.append(("user_state", "org", a.org, old, new, st or "NOT_FOUND", "ok" if st == "ACTIVE" else "FAIL"))
        for (scope, res), members in sorted(snap.items()):
            have_old, have_new = members.get(old, set()), members.get(new, set())
            for role in sorted(have_old):
                rows.append(("role", scope, res, old, new, role, "ok" if role in have_new else "FAIL"))
            if a.show_extra:
                for role in sorted(have_new - have_old):
                    rows.append(("role", scope, res, old, new, role, "extra"))

    out = a.out or f"verify_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv"
    c.write_report(out, ["check", "scope", "resource", "old_email", "new_email", "role", "status"], rows)

    bad_users = 0
    print(f"\n{'old_email':36} {'new_email':36} result  failures")
    for old, new in pairs:
        fails = [r for r in rows if r[3] == old and r[4] == new and r[6] == "FAIL"]
        bad_users += bool(fails)
        print(f"{old:36} {new:36} {'FAIL' if fails else 'PASS':7} {len(fails)}")
        for r in fails:
            what = f"not {r[5]}" if r[0] == "user_state" else f"missing {r[5]} on {r[1]} {r[2]}"
            print(f"    - {what}")
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)
    print(f"\n{len(pairs) - bad_users}/{len(pairs)} users pass. report: {out}")
    if warnings:
        print("Warnings present: unreadable groups/pods mean the result is INCOMPLETE.", file=sys.stderr)
    sys.exit(2 if (bad_users or warnings) else 0)


if __name__ == "__main__":
    main()
