"""Unit tests for check_config, run against trimmed API responses saved in tests/fixtures.

No live site or credentials are needed, so the suite keeps working after the
Jira trial ends and can run in CI.
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import check_config as c  # noqa: E402  (import after the path is set)

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


ROLE_NAMES = c.roles_by_id(load("roles"))
KEY_MAP = json.loads((c.HERE / "permission_keys.json").read_text(encoding="utf-8"))
CHANGE_LOG_TEXT = c.CHANGE_LOG.read_text(encoding="utf-8")


def role_id(name):
    return next(rid for rid, rname in ROLE_NAMES.items() if rname == name)


def failures(results):
    return [message for passed, message in results if not passed]


def run_matrix(scheme, change_log_text=CHANGE_LOG_TEXT):
    grants, open_grants = c.live_grants(scheme, ROLE_NAMES)
    results = c.compare_matrix(c.parse_matrix(change_log_text), KEY_MAP, grants)
    return results, open_grants


def test_saved_config_matches_docs_except_open_finding():
    results, open_grants = run_matrix(load("permission_scheme"))
    drift = failures(results)
    # Open finding (see README): Member can set issue security, contrary to the matrix.
    assert len(drift) == 1 and "[SET_ISSUE_SECURITY]" in drift[0]
    assert set(open_grants) <= c.KNOWN_OPEN_GRANTS


def test_extra_role_is_caught():
    scheme = copy.deepcopy(load("permission_scheme"))
    scheme["permissions"].append(
        {"permission": "EDIT_ISSUES", "holder": {"type": "projectRole", "parameter": role_id("Viewer")}}
    )
    results, _ = run_matrix(scheme)
    assert any("[EDIT_ISSUES]" in message for message in failures(results))


def test_unexpected_open_grant_is_flagged():
    scheme = copy.deepcopy(load("permission_scheme"))
    scheme["permissions"].append(
        {"permission": "BROWSE_PROJECTS", "holder": {"type": "applicationRole", "parameter": None}}
    )
    _, open_grants = run_matrix(scheme)
    assert "BROWSE_PROJECTS" in set(open_grants) - c.KNOWN_OPEN_GRANTS


def test_docs_only_change_is_caught():
    edited = CHANGE_LOG_TEXT.replace(
        "| Manage Watchers | ✓ |  |  |  |", "| Manage Watchers | ✓ | ✓ |  |  |"
    )
    assert edited != CHANGE_LOG_TEXT  # guard: the row must exist for this test to mean anything
    results, _ = run_matrix(load("permission_scheme"), edited)
    assert any("[MANAGE_WATCHERS]" in message for message in failures(results))


def test_security_level_members():
    passed, _ = c.check_level(load("security_levels"), load("level_members"), ROLE_NAMES)
    assert passed

    level_id = next(level["id"] for level in load("security_levels")["levels"]
                    if level["name"] == "Security team only")
    members = copy.deepcopy(load("level_members"))
    members["values"].append(
        {"issueSecurityLevelId": level_id, "holder": {"type": "projectRole", "parameter": role_id("Viewer")}}
    )
    passed, _ = c.check_level(load("security_levels"), members, ROLE_NAMES)
    assert not passed
