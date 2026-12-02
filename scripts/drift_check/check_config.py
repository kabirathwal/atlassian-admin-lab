"""Read-only drift check: compares live Jira configuration with the documented matrix.

Exits 0 when the site matches the documentation and 1 on any difference,
so it can run unattended (cron, CI) and fail loudly.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

HERE = Path(__file__).parent
REPO_ROOT = HERE.parent.parent
CHANGE_LOG = REPO_ROOT / "docs" / "admin-change-log.md"

# Space roles defined in the matrix. System roles (e.g. atlassian-addons-project-access)
# are managed by Atlassian and intentionally excluded from comparison.
ROLES = ["Administrators", "Security Lead", "Member", "Viewer"]

# Atlassian-managed permissions not shown in the scheme UI (planned Browse Projects
# replacement, rollout paused). They carry an "Any logged in user" grant that can't be
# edited in the UI, so they are reported as a known exception rather than a failure.
KNOWN_OPEN_GRANTS = {"VIEW_PROJECTS", "VIEW_ISSUES"}

# Restricted security level and the roles allowed to see it, as documented in the change log.
EXPECTED_LEVEL = ("Security team only", {"Security Lead", "Administrators"})


def get(path: str, params: dict | None = None) -> dict | list:
    """GET a Jira Cloud REST endpoint and return the decoded JSON body.

    Uses basic auth (account email + API token). Raises on any non-2xx
    response so callers never act on partial or error payloads.
    """
    base = os.environ["JIRA_BASE_URL"].rstrip("/")
    response = requests.get(
        base + path,
        params=params,
        auth=(os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"]),
        headers={"Accept": "application/json"},
        timeout=30,  # fail fast rather than hang an unattended run
    )
    response.raise_for_status()
    return response.json()


def roles_by_id(roles_json: list[dict]) -> dict[str, str]:
    """Index project roles by ID.

    Permission holders reference roles by ID only, so this lookup is needed
    to compare against the matrix, which is written in role names.
    """
    # IDs are normalised to str: the roles endpoint returns ints,
    # while permission holders carry the same IDs as strings.
    return {str(role["id"]): role["name"] for role in roles_json}


def live_grants(
    scheme_json: dict, role_names: dict[str, str]
) -> tuple[dict[str, set[str]], list[str]]:
    """Reduce a permission scheme to {permission key: role names} plus open grants.

    Open grants (applicationRole = "Any logged in user", or anyone) are
    returned separately because they bypass role-based access entirely
    and are always a finding, regardless of what the matrix says.
    """
    grants: dict[str, set[str]] = {}
    open_grants: list[str] = []
    for entry in scheme_json["permissions"]:
        key = entry["permission"]
        holder = entry["holder"]
        if holder["type"] == "projectRole":
            # An unresolvable ID is surfaced rather than skipped so it shows up as drift.
            name = role_names.get(str(holder.get("parameter")), "unknown role")
            grants.setdefault(key, set()).add(name)
        elif holder["type"] in ("applicationRole", "anyone"):
            open_grants.append(key)
        # Other holder types (group, user, reporter, ...) are not part of this
        # scheme's design; they are out of scope for the role comparison.
    return grants, open_grants


def parse_matrix(markdown: str) -> dict[str, set[str]]:
    """Parse the documented permission matrix into {row name: roles granted}.

    The change log is the source of truth: reading it directly means the
    documentation and the check can't drift apart. A row with no check marks
    (e.g. "Jira admins only") expects no space role at all.
    """
    section = markdown.split("## Permission matrix", 1)[1]
    expected: dict[str, set[str]] = {}
    for line in section.splitlines():
        # Table rows only; skips prose, the header row and the |---| divider.
        if not line.startswith("| ") or line.startswith("| Permission"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        name, marks = cells[0], cells[1:5]
        if name.startswith("**"):
            continue  # group headings such as **Space**
        expected[name] = {role for role, mark in zip(ROLES, marks) if mark == "✓"}
    return expected


def compare_matrix(
    matrix: dict[str, set[str]],
    key_map: dict[str, list[str]],
    grants: dict[str, set[str]],
) -> list[tuple[bool, str]]:
    """Check every matrix row against the live grants for each of its permission keys.

    Matrix rows group related permissions under one name, so key_map expands
    each row into Jira's permission keys. Permissions granted to a matrix role
    but missing from the matrix are reported as warnings: undocumented access
    is worth reviewing, but the matrix owner decides whether it belongs there.
    """
    results = []
    for row, want in matrix.items():
        if row not in key_map:
            results.append((False, f"{row}: no entry in permission_keys.json"))
            continue
        for key in key_map[row]:
            # Restrict to matrix roles so Atlassian-managed system roles don't cause false drift.
            have = grants.get(key, set()) & set(ROLES)
            results.append((have == want, f"{row} [{key}]: expected {sorted(want)}, live {sorted(have)}"))

    documented = {key for keys in key_map.values() for key in keys}
    for key in sorted(grants):
        undocumented_roles = grants[key] & set(ROLES)
        if key not in documented and undocumented_roles:
            print(f"⚠️  Not in the matrix: {key} granted to {sorted(undocumented_roles)}")
    return results


def check_level(levels_json: dict, members_json: dict, role_names: dict[str, str]) -> tuple[bool, str]:
    """Compare who can see the restricted security level with the documented roles.

    Any non-role holder (group, user, reporter, ...) is recorded by type so it
    surfaces as drift: the design grants this level to roles only.
    """
    level_name, want = EXPECTED_LEVEL
    level_ids = {str(level["id"]) for level in levels_json["levels"] if level["name"] == level_name}
    if not level_ids:
        return (False, f'Security level "{level_name}" not found')

    have: set[str] = set()
    for member in members_json["values"]:
        if str(member["issueSecurityLevelId"]) not in level_ids:
            continue
        holder = member["holder"]
        if holder["type"] == "projectRole":
            have.add(role_names.get(str(holder.get("parameter")), "unknown role"))
        else:
            have.add(holder["type"])
    return (have == want, f'Security level "{level_name}": expected {sorted(want)}, live {sorted(have)}')


def report(results: list[tuple[bool, str]]) -> int:
    """Print one line per check and return the number of failures."""
    failures = 0
    for passed, message in results:
        print(("✅ " if passed else "❌ ") + message)
        failures += not passed
    print(f"\n{len(results)} checks, {failures} difference{'' if failures == 1 else 's'}")
    return failures


def main() -> None:
    load_dotenv(HERE / ".env")
    role_names = roles_by_id(get("/rest/api/3/role"))
    scheme = get(
        f"/rest/api/3/permissionscheme/{os.environ['PERMISSION_SCHEME_ID']}",
        {"expand": "permissions"},
    )
    grants, open_grants = live_grants(scheme, role_names)
    print(f"Drift check: {scheme['name']}\n")

    matrix = parse_matrix(CHANGE_LOG.read_text(encoding="utf-8"))
    key_map = json.loads((HERE / "permission_keys.json").read_text(encoding="utf-8"))
    results = compare_matrix(matrix, key_map, grants)

    unexpected = sorted(set(open_grants) - KNOWN_OPEN_GRANTS)
    known = sorted(set(open_grants) & KNOWN_OPEN_GRANTS)
    for key in known:
        print(f"⚠️  Known exception: {key} granted to Any logged in user (Atlassian-managed, hidden in UI)")
    results.append((
        not unexpected,
        "No unexpected permission granted to Any logged in user or anyone"
        + (f" (found: {unexpected})" if unexpected else ""),
    ))

    # The members endpoint is paginated (50 per page); this scheme has one level with two
    # members, so a single page is enough. A larger scheme would need to follow startAt.
    security_scheme_id = os.environ["SECURITY_SCHEME_ID"]
    levels = get(f"/rest/api/3/issuesecurityschemes/{security_scheme_id}")
    members = get("/rest/api/3/issuesecurityschemes/level/member", {"schemeId": security_scheme_id})
    results.append(check_level(levels, members, role_names))

    # Non-zero exit lets a scheduler or CI job treat drift as a failure.
    sys.exit(1 if report(results) else 0)


if __name__ == "__main__":
    main()
