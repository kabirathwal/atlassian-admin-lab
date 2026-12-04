"""Unit tests for check_config, run against trimmed API responses saved in tests/fixtures.

No live site or credentials are needed, so the suite keeps working after the
Jira trial ends and can run in CI.
"""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import check_config as c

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


def add_grant(scheme, key, holder):
    scheme = copy.deepcopy(scheme)
    scheme["permissions"].append({"permission": key, "holder": holder})
    return scheme


@pytest.mark.parametrize(
    ("key", "holder"),
    [
        ("BROWSE_PROJECTS", {"type": "group", "parameter": "jira-users"}),
        ("ADMINISTER_PROJECTS", {"type": "user", "parameter": "5b10ac8d82e05b22cc7d4ef5"}),
        ("DELETE_ISSUES", {"type": "reporter"}),
        ("EDIT_ISSUES", {"type": "projectRole", "parameter": "10099"}),  # role ID not in roles.json
        ("EDIT_ISSUES", {"type": "projectRole", "parameter": role_id("Service Desk Team")}),
    ],
)
def test_non_matrix_holder_is_caught(key, holder):
    results, _ = run_matrix(add_grant(load("permission_scheme"), key, holder))
    assert any(f"[{key}]" in message for message in failures(results))


def test_non_role_holder_on_undocumented_permission_is_caught():
    scheme = add_grant(load("permission_scheme"), "SERVICEDESK_AGENT", {"type": "group", "parameter": "jira-users"})
    results, _ = run_matrix(scheme)
    assert any("SERVICEDESK_AGENT" in message for message in failures(results))


def test_parse_matrix_stops_at_next_heading():
    extra = CHANGE_LOG_TEXT + "\n## Another table\n\n| Not a permission | ✓ |  |  |  |\n"
    assert "Not a permission" not in c.parse_matrix(extra)


def test_malformed_matrix_row_fails_loudly():
    broken = CHANGE_LOG_TEXT.replace("| Manage Watchers | ✓ |  |  |  |", "| Manage Watchers | ✓ |  |")
    assert broken != CHANGE_LOG_TEXT
    with pytest.raises(ValueError, match="Manage Watchers"):
        c.parse_matrix(broken)


ENV = {
    "JIRA_BASE_URL": "https://example.atlassian.net",
    "JIRA_EMAIL": "test@example.com",
    "JIRA_API_TOKEN": "test-token",
    "PERMISSION_SCHEME_ID": "10000",
    "SECURITY_SCHEME_ID": "10000",
}


def run_main(monkeypatch, scheme):
    """Run main() with get() answering from the fixtures; return the exit code."""
    responses = {
        "/rest/api/3/role": load("roles"),
        "/rest/api/3/permissionscheme/10000": scheme,
        "/rest/api/3/issuesecurityschemes/10000": load("security_levels"),
        "/rest/api/3/issuesecurityschemes/level/member": load("level_members"),
    }
    monkeypatch.setattr(c, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setattr(c, "get", lambda path, params=None: copy.deepcopy(responses[path]))
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(SystemExit) as exit_info:
        c.main()
    return exit_info.value.code


def test_main_exits_1_on_the_open_finding(monkeypatch):
    assert run_main(monkeypatch, load("permission_scheme")) == 1


def test_main_exits_0_when_everything_matches(monkeypatch):
    scheme = load("permission_scheme")
    member = role_id("Member")
    scheme["permissions"] = [
        entry for entry in scheme["permissions"]
        if not (entry["permission"] == "SET_ISSUE_SECURITY" and entry["holder"].get("parameter") == member)
    ]
    assert run_main(monkeypatch, scheme) == 0


def test_missing_setting_gives_a_clear_message(monkeypatch):
    monkeypatch.setattr(c, "load_dotenv", lambda *args, **kwargs: None)
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("JIRA_API_TOKEN")
    with pytest.raises(SystemExit) as exit_info:
        c.main()
    assert "JIRA_API_TOKEN" in str(exit_info.value.code)
