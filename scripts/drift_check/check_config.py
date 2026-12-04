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

# Space roles defined in the matrix.
ROLES = ["Administrators", "Security Lead", "Member", "Viewer"]

# Atlassian-managed system roles, listed under the matrix in the change log. They are left
# out of the comparison; any other holder (another role, a group, a user, the reporter,
# an unresolvable role ID) is reported as drift.
SYSTEM_ROLES = {"atlassian-addons-project-access", "atlassian-member-role", "jira-guest-member"}

REQUIRED_ENV = ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "PERMISSION_SCHEME_ID", "SECURITY_SCHEME_ID")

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


def check_env() -> None:
    """Exit with a clear message, instead of a KeyError traceback, if a setting is missing."""
    missing = [name for name in REQUIRED_ENV if not os.environ.get(name)]
    if missing:
        sys.exit(f"Missing settings: {', '.join(missing)}. Copy .env.example to .env and fill it in.")


def roles_by_id(roles_json: list[dict]) -> dict[str, str]:
    """Index project roles by ID.

    Permission holders reference roles by ID only, so this lookup is needed
    to compare against the matrix, which is written in role names.
    """
    # IDs are normalised to str: the roles endpoint returns ints,
    # while permission holders carry the same IDs as strings.
    return {str(role["id"]): role["name"] for role in roles_json}


def holder_label(holder: dict, role_names: dict[str, str]) -> str:
    """Name a permission or security level holder for comparison and output.

    Roles are named; anything else is labelled by type (and parameter, if any),
    e.g. "group: jira-users" or "unknown role 10099", so it can never match a
    matrix role and always shows up as a difference.
    """
    kind, param = holder["type"], holder.get("parameter")
    if kind == "projectRole":
        return role_names.get(str(param), f"unknown role {param}")
    return f"{kind}: {param}" if param else kind


def live_grants(
    scheme_json: dict, role_names: dict[str, str]
) -> tuple[dict[str, set[str]], list[str]]:
    """Reduce a permission scheme to {permission key: holders} plus open grants.

    Open grants (applicationRole = "Any logged in user", or anyone) are
    returned separately because they bypass role-based access entirely
    and are always a finding, regardless of what the matrix says.
    Atlassian-managed system roles are dropped here (see SYSTEM_ROLES).
    """
    grants: dict[str, set[str]] = {}
    open_grants: list[str] = []
    for entry in scheme_json["permissions"]:
        key = entry["permission"]
        holder = entry["holder"]
        if holder["type"] in ("applicationRole", "anyone"):
            open_grants.append(key)
            continue
        label = holder_label(holder, role_names)
        if label not in SYSTEM_ROLES:
            grants.setdefault(key, set()).add(label)
    return grants, open_grants


def parse_matrix(markdown: str) -> dict[str, set[str]]:
    """Parse the documented permission matrix into {row name: roles granted}.

    The change log is the source of truth: reading it directly means the
    documentation and the check can't drift apart. A row with no check marks
    (e.g. "Jira admins only") expects no space role at all.
    """
    section = markdown.split("## Permission matrix", 1)[1]
    # Stop at the next level-2 heading so a table added below the matrix isn't read as matrix rows.
    section = section.split("\n## ", 1)[0]
    expected: dict[str, set[str]] = {}
    for line in section.splitlines():
        # Table rows only; skips prose, the header row and the |---| divider.
        if not line.startswith("| ") or line.startswith("| Permission"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != len(ROLES) + 1:
            raise ValueError(f"Matrix row should have {len(ROLES) + 1} cells, found {len(cells)}: {line}")
        name, marks = cells[0], cells[1:]
        if name.startswith("**"):
            continue  # group headings such as **Space**
        expected[name] = {role for role, mark in zip(ROLES, marks, strict=True) if mark == "✓"}
    return expected


def compare_matrix(
    matrix: dict[str, set[str]],
    key_map: dict[str, list[str]],
    grants: dict[str, set[str]],
) -> list[tuple[bool, str]]:
    """Check every matrix row against the live grants for each of its permission keys.

    Matrix rows group related permissions under one name, so key_map expands
    each row into Jira's permission keys. Any holder that isn't a matrix role
    (another role, a group, a user, the reporter) makes the row fail.
    Permissions missing from the matrix are reported as warnings when only
    matrix roles hold them (the matrix owner decides whether they belong there)
    and as failures when anything else holds them.
    """
    results = []
    for row, want in matrix.items():
        if row not in key_map:
            results.append((False, f"{row}: no entry in permission_keys.json"))
            continue
        for key in key_map[row]:
            have = grants.get(key, set())
            results.append((have == want, f"{row} [{key}]: expected {sorted(want)}, live {sorted(have)}"))

    documented = {key for keys in key_map.values() for key in keys}
    for key in sorted(set(grants) - documented):
        holders = grants[key]
        others = holders - set(ROLES)
        if others:
            results.append((False, f"Not in the matrix: {key} granted to {sorted(holders)}"))
        elif holders:
            print(f"⚠️  Not in the matrix: {key} granted to {sorted(holders)}")
    return results


def check_level(levels_json: dict, members_json: dict, role_names: dict[str, str]) -> tuple[bool, str]:
    """Compare who can see the restricted security level with the documented roles.

    Any non-role holder (group, user, reporter, ...) is recorded by type so it
    surfaces as drift: the design grants this level to roles only. System roles
    are not excluded here: none of them should see this level.
    """
    level_name, want = EXPECTED_LEVEL
    level_ids = {str(level["id"]) for level in levels_json["levels"] if level["name"] == level_name}
    if not level_ids:
        return (False, f'Security level "{level_name}" not found')

    have: set[str] = set()
    for member in members_json["values"]:
        if str(member["issueSecurityLevelId"]) not in level_ids:
            continue
        have.add(holder_label(member["holder"], role_names))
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
    check_env()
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
