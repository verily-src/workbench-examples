"""Shared helpers for wb_migrate_access.py and wb_verify_access.py.

PARSING: the `wb ... --format=JSON` field names are not documented, so parsing
is tolerant: any string that looks like an email is the principal, any
"role"/"roles" key is the role set, and any name/id key names a group or pod.
Run either script with --raw-dump to inspect the real JSON first.

COMMAND SYNTAX: The wb CLI commands for granting roles have varying documentation:
- pod role grant: Officially documented (verified)
- group role grant user: Inferred from pattern matching (UNVERIFIED - must confirm with --help)
- organization role grant user: Inferred from pattern matching (UNVERIFIED - must confirm with --help)

Before using --apply, verify commands match your wb CLI version by running:
  wb group role grant user --help
  wb organization role grant user --help
"""
import csv
import json
import re
import subprocess
import sys

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USER_STATES = {"INVITED", "ACTIVE", "DISABLED", "ARCHIVED"}
POD_KEYS = ("id", "name", "podid", "pod_id")


def wb(args, wb_bin="wb"):
    """Run a wb CLI command. Raises RuntimeError with stderr/stdout on failure."""
    p = subprocess.run([wb_bin] + args, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"wb {' '.join(args)} failed: {p.stderr.strip() or p.stdout.strip()}")
    return p.stdout


def wb_json(args, wb_bin="wb"):
    return json.loads(wb(args + ["--format=JSON"], wb_bin))


def as_items(data):
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return v
        return [data]
    return []


def find_email(obj):
    if isinstance(obj, str):
        return obj.strip().lower() if EMAIL_RE.match(obj.strip()) else None
    for v in (obj.values() if isinstance(obj, dict) else obj if isinstance(obj, list) else []):
        e = find_email(v)
        if e:
            return e
    return None


def find_roles(item):
    roles = set()
    for k, v in item.items():
        if k.lower() in ("role", "roles"):
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, dict):
                    x = x.get("role") or x.get("name")
                if isinstance(x, str):
                    roles.add(x.strip().upper())
    return roles


def find_name(item, keys=("name", "id", "groupname", "group")):
    low = {k.lower(): v for k, v in item.items()}
    for k in keys:
        if isinstance(low.get(k), str):
            return low[k]
    return None


def principals(data):
    """-> ({email: set(roles)}, count_of_user_entries_without_role)."""
    out, unparsed = {}, 0
    for item in as_items(data):
        email, roles = find_email(item), find_roles(item)
        if email is None:
            continue  # child group / public principal
        if not roles:
            unparsed += 1
            continue
        out.setdefault(email, set()).update(roles)
    return out, unparsed


def load_pairs(path):
    with open(path, newline="") as f:
        pairs = [(r["old_email"].strip().lower(), r["new_email"].strip().lower())
                 for r in csv.DictReader(f) if r.get("old_email") and r.get("new_email")]
    if not pairs:
        sys.exit("mapping file has no rows")
    for o, n in pairs:
        if not (EMAIL_RE.match(o) and EMAIL_RE.match(n)) or o == n:
            sys.exit(f"bad mapping row: {o},{n}")
    return pairs


def discover(org, wb_bin, groups_file=None, skip_pods=False):
    if groups_file:
        groups = [l.strip() for l in open(groups_file) if l.strip()]
    else:
        items = as_items(wb_json(["organization", "group", "list", "--org", org], wb_bin))
        groups = sorted({find_name(i) for i in items if find_name(i)})
    pods = []
    if not skip_pods:
        items = as_items(wb_json(["pod", "list", "--org", org], wb_bin))
        pods = sorted({find_name(i, POD_KEYS) for i in items if find_name(i, POD_KEYS)})
    return groups, pods


def raw_dump(org, groups, pods, wb_bin):
    if groups:
        print("--- group role list:", groups[0])
        print(wb(["group", "role", "list", "--name", groups[0], "--org", org, "--format=JSON"], wb_bin))
    if pods:
        print("--- pod role list:", pods[0])
        print(wb(["pod", "role", "list", "--org", org, "--pod", pods[0], "--format=JSON"], wb_bin))
    print("--- org user list")
    print(wb(["organization", "user", "list", "--org", org, "--format=JSON"], wb_bin))


def verify_grant_commands(wb_bin="wb"):
    """
    Verify that the grant command syntax is correct for this wb CLI version.
    Returns (success: bool, messages: list[str]).
    Messages explain which commands were found and which are missing/incorrect.
    """
    messages = []
    all_ok = True
    
    # POD_GRANT is documented and should work
    try:
        wb(["pod", "role", "grant", "--help"], wb_bin)
        messages.append("✓ pod role grant: documented command found")
    except RuntimeError as e:
        messages.append(f"✗ pod role grant: {str(e)}")
        all_ok = False
    
    # GROUP_GRANT is unverified - check if the command exists
    try:
        wb(["group", "role", "grant", "user", "--help"], wb_bin)
        messages.append("✓ group role grant user: command found (verify flag order: --name, --org, --email, --role)")
    except RuntimeError as e:
        messages.append(f"✗ group role grant user: {str(e)}")
        all_ok = False
    
    # ORG_GRANT is unverified - check if the command exists
    try:
        wb(["organization", "role", "grant", "user", "--help"], wb_bin)
        messages.append("✓ organization role grant user: command found (verify flag order: --org, --email, --role)")
    except RuntimeError as e:
        messages.append(f"✗ organization role grant user: {str(e)}")
        all_ok = False
    
    return all_ok, messages


def snapshot(org, groups, pods, wb_bin, include_org_roles=False):
    """-> ({(scope, resource): {email: roles}}, warnings)."""
    snap, warnings = {}, []

    def load(scope, resource, args):
        try:
            members, unparsed = principals(wb_json(args, wb_bin))
        except Exception as e:
            warnings.append(f"could not read {scope} {resource}: {e}")
            return
        if unparsed:
            warnings.append(f"{scope} {resource}: {unparsed} user entries had no parseable role (run --raw-dump)")
        snap[(scope, resource)] = members

    for g in groups:
        load("group", g, ["group", "role", "list", "--name", g, "--org", org])
    for p in pods:
        load("pod", p, ["pod", "role", "list", "--org", org, "--pod", p])
    if include_org_roles:
        load("org", org, ["organization", "role", "list", "--org", org])
    return snap, warnings


def user_states(org, wb_bin):
    """-> {email: state} from `wb organization user list`."""
    out = {}
    for item in as_items(wb_json(["organization", "user", "list", "--org", org], wb_bin)):
        email = find_email(item)
        state = next((v.upper() for v in item.values() if isinstance(v, str) and v.upper() in USER_STATES), None)
        if email:
            out[email] = state
    return out


def write_report(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
