# Atlassian Cloud Admin Lab

[![Unit tests](https://github.com/kabirathwal/atlassian-admin-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/kabirathwal/atlassian-admin-lab/actions/workflows/tests.yml) [![Dependency audit](https://github.com/kabirathwal/atlassian-admin-lab/actions/workflows/audit.yml/badge.svg)](https://github.com/kabirathwal/atlassian-admin-lab/actions/workflows/audit.yml)

**Jira · Jira Service Management · Assets · Confluence** | Built by Kabir Athwal · ACA-900 Jira Essentials certification (2026) · Rovo Fundamentals certificate (2026)

I administered the Atlassian Cloud site of a fictional 40-person healthcare clinic, from a Scrum space and JQL reporting to custom workflows, role-based permissions, work-item security, an ITSM help desk with incident, problem and change, and an Assets CMDB. Every configuration change is logged with a reason, a rollback and a test, and the October build was checked against Jira's audit log.

> **Scenario:** Kestrel Valley Health Clinic is fictional. All people, tickets and data are made up. Built on an Atlassian Cloud Premium trial, October 2026. Fixes from a review were made Nov 30, 2026 (see [Fixes after review](#fixes-after-review)). A Python drift check was added Dec 1, 2026 (see [Drift check](#drift-check-python)).

## At a glance

| | |
|---|---|
| Work items | 24 imported (10 stories, 9 tasks, 5 bugs) in 5 epics, plus 9 help desk tickets and 2 test changes |
| Saved JQL filters | 6, feeding 1 shared dashboard |
| Custom workflows | 2 (Security Bug, Change), with conditions, a validator, post-functions and an approval step |
| Space roles | 3 custom (Security Lead, Member, Viewer) in a least-privilege permission scheme |
| Request types | 7 custom, in 3 portal groups (the template's default General group is left as is), with priority-based SLAs on two calendars |
| Assets objects | 4 across 2 object types, linked by dependency references and to tickets |
| Admin changes logged | 49, each with reason, rollback and test result |
| Manual tests passed | 16 in Jira (see [How I verified it](#how-i-verified-it)) |
| Automated checks | Python drift check: 41 checks of the live permission scheme and security level against the documented matrix, plus 16 unit tests |

## What's configured

| Area | What I built | Evidence |
|---|---|---|
| **Jira work management** | Company-managed Scrum space `SECOPS`: 24 items imported from CSV, 5 epics, components with default assignees, a sprint, 6 saved filters, the SecOps Overview dashboard | [Board](docs/screenshots/1-jira-work-management/01-sprint-board.png) · [Epics](docs/screenshots/1-jira-work-management/02-backlog-epics.png) · [Dashboard](docs/screenshots/1-jira-work-management/03-dashboard.png) · [Filters](docs/screenshots/1-jira-work-management/04-saved-filters.png) |
| **Workflow and fields** | Required **Severity** field (Bug only, via its own field scheme). **KV SECOPS Security Bug workflow**: Triage validator requires Severity, Start work auto-assigns, Approve limited to the Security Lead role and sets Resolution. A space-wide automation clears Resolution when any SECOPS item is reopened | [Workflow](docs/screenshots/2-workflow-and-fields/05-security-bug-workflow.png) · [Validator blocking](docs/screenshots/2-workflow-and-fields/06-validator-blocks-triage.png) · [Reopen rule](docs/screenshots/2-workflow-and-fields/33-clear-resolution-on-reopen-rule.png) · [Reopen test](docs/screenshots/2-workflow-and-fields/34-secops-7-resolution-cleared-and-reset.png) |
| **Access control** | **KV SECOPS Permission Scheme** with "Any logged in user" removed from every permission shown in the scheme (2 hidden Atlassian-managed permissions still carry it, see [Drift check](#drift-check-python)); roles Security Lead, Member, Viewer; security level **Security team only** hiding the chat-api secrets bug; tested with a second user | [Permission helper](docs/screenshots/3-access-control/07-permission-helper.png) · [Hidden level](docs/screenshots/3-access-control/08-test-user-cannot-see-level.png) · [Scheme](docs/screenshots/3-access-control/09-permission-scheme-roles.png) · [Drift check](docs/screenshots/8-drift-check/36-drift-check-run.png) |
| **ITSM help desk** | JSM space `HELP`: 7 request types (including an **Atlassian admin request** for config changes), SLAs on 24/7 and business-hours calendars, 2 queues, phishing-triage automation, 5 portal tickets worked | [SLA](docs/screenshots/4-service-desk/10-sla-time-to-resolution.png) · [Queue](docs/screenshots/4-service-desk/11-help-unassigned-queue.png) · [Reply vs note](docs/screenshots/4-service-desk/12-ticket-public-reply-internal-note.png) · [Automation](docs/screenshots/4-service-desk/13-automation-audit-log.png) · [Portal](docs/screenshots/4-service-desk/14-portal-home.png) · [Portal: Report security issue](docs/screenshots/4-service-desk/15-portal-security-group.png) · [Portal: Get help](docs/screenshots/4-service-desk/16-portal-get-help.png) · [Portal: Request something](docs/screenshots/4-service-desk/17-portal-request-something.png) · [Admin request](docs/screenshots/4-service-desk/18-admin-request-help-7.png) |
| **Problem and change** | Problem HELP-8 linking two VPN incidents; normal change HELP-9 (risk, backout plan, window) through the **KV HELP Change workflow**. Changes need 1 approval from the **kv-change-approvers** group, and the requester and assignee can't approve their own change | [Workflow](docs/screenshots/5-problem-and-change/22-kv-help-change-workflow-approval-step.png) · [Approval step](docs/screenshots/5-problem-and-change/27-approval-step-excludes-reporter-assignee.png) · [Requester can't approve](docs/screenshots/5-problem-and-change/19-requester-cannot-approve-HELP-11.png) · [Assigned to self](docs/screenshots/5-problem-and-change/29-assigned-to-self-still-cannot-approve.png) · [Approved](docs/screenshots/5-problem-and-change/20-test-user-approved-HELP-11.png) · [Declined](docs/screenshots/5-problem-and-change/30-test-user-declined-HELP-12.png) · [Approver automation](docs/screenshots/5-problem-and-change/28-change-approvers-automation.png) · [Problem links](docs/screenshots/5-problem-and-change/21-problem-linked-incidents-change.png) |
| **Assets (CMDB)** | Schema **KVIT** with Server and Application object types; a **Runs on** reference (Dependency) so each app points to the server it depends on. An **Affected asset** field links tickets to assets, so the VPN Gateway lists the problem and change raised against it | [VPN Gateway dependency](docs/screenshots/6-assets-cmdb/23-assets-vpn-gateway-dependency.png) · [Ticket with asset](docs/screenshots/6-assets-cmdb/31-help-3-affected-asset.png) · [VPN Gateway linked work](docs/screenshots/6-assets-cmdb/32-vpn-gateway-linked-work.png) |
| **Documentation** | Confluence space **ITOPS**: VPN runbook with a live Jira list, postmortem linked from the problem ticket, and the admin change log, matched against Jira's audit log | [Runbook](docs/screenshots/7-confluence-and-audit/24-confluence-vpn-runbook.png) · [Change log](docs/screenshots/7-confluence-and-audit/25-confluence-admin-change-log.png) · [Audit log](docs/screenshots/7-confluence-and-audit/26-jira-audit-log.png) · [Postmortem](docs/screenshots/7-confluence-and-audit/35-confluence-postmortem.png). Text copies: [postmortem](docs/confluence/postmortem-recurring-vpn-outages.md) · [runbook](docs/confluence/runbook-vpn-troubleshooting.md) |

## How it fits together

```mermaid
flowchart LR
  U[Clinic staff] -->|raise request| P[JSM portal<br/>7 request types]
  P --> H[HELP help desk<br/>queues · SLAs · automation]
  H -->|recurring incidents| PR[Problem HELP-8]
  PR -->|root-cause fix| CH[Change HELP-9<br/>approval step]
  A[Assets CMDB<br/>apps run on servers] -->|affected asset| PR
  A -->|affected asset| CH
  H -->|admin requests| CL[Admin change log]
  S[SECOPS Scrum space<br/>Security Bug workflow] --- PS[Permission scheme<br/>+ security level]
  S --> D[Dashboard + 6 JQL filters]
  C[Confluence ITOPS<br/>runbook · postmortem · change log] -->|live Jira list| S
  C --- PR
  DC[Python drift check] -->|REST API, read-only| PS
  DC -->|reads matrix| CL
```

## Design decisions

- **Permissions go to roles, not people.** One scheme can serve many spaces, and each space decides who fills each role, so access follows the job. "Any logged in user" was removed from every permission shown in the scheme (see [Drift check](#drift-check-python) for 2 hidden ones).
- **Copies, not edits, of shared defaults.** The SECOPS field scheme and permission scheme are copies of the defaults, so changing them can't affect any other space. One exception: the optional Vendor field (HELP-7) went into the help desk's shared default field scheme, since an optional field can't block a request. On a production site I'd copy the scheme first.
- **Severity is required at Triage, not at create.** Reporters are never blocked from filing a bug; the security team must rate it before work starts.
- **A security level instead of a separate space.** The secrets bug stays in the same board and reports for the security team, but doesn't exist for anyone else, including in search. That bug, SECOPS-11, is the service-account finding from my [Kubernetes AI Security Lab](https://github.com/kabirathwal/k8s-ai-security-lab).
- **Requesters can't approve their own changes.** Approval comes from a set group, and the approval step excludes the reporter and assignee, so whoever asks for or implements a change can't sign it off. In the lab the group has one member; a real clinic would use a CAB group with several approvers.
- **Two SLA calendars.** Highest priority runs 24/7; everything else runs on business hours, so the SLA reflects when staff can actually respond.
- **Config changes go through the help desk.** Staff request Jira changes with the Atlassian admin request type, and each one lands in the change log with a rollback (e.g. the Vendor field from HELP-7).
- **Consistent naming.** Every scheme, workflow, filter and queue starts with `KV` and the space it serves, so nobody edits a shared scheme by accident.

## How I verified it

| # | Test | Expected | Result |
|---|---|---|---|
| 1 | Move a bug to Triage with no Severity | Validator blocks it | ✅ Blocked (SECOPS-13) |
| 2 | Run a bug through the full workflow | Start work auto-assigns; Approve sets Resolution = Done | ✅ (SECOPS-12) |
| 3 | Test user as Member opens a bug in review | Sees Submit, no Approve | ✅ |
| 4 | Permission helper: can the Viewer edit? | Denied: not in Administrators, Security Lead or Member | ✅ |
| 5 | Test user searches `level = "Security team only"` | Level doesn't exist for them | ✅ Error: value does not exist |
| 6 | Medium ticket logged Monday after 5 pm | First response due Tue 5 pm, resolution Thu 5 pm | ✅ |
| 7 | Five portal tickets, one of them phishing | Automation acts on the phishing ticket only | ✅ 1 success, 4 skipped |
| 8 | Security reports queue | Shows only the phishing ticket | ✅ |
| 9 | Admin request HELP-7 | Vendor field added to the VPN form and logged | ✅ |
| 10 | I request approval on my own change (HELP-11) | No Approve or Decline for me | ✅ "0 of 1 members have approved" |
| 11 | I assign that change to myself | Still no Approve or Decline | ✅ |
| 12 | Runbook's Jira macro | Lists live SECOPS and HELP tickets | ✅ 8 items (Oct 26) |
| 13 | Test user (in kv-change-approvers) approves HELP-11 | Moves to In Progress; approval logged to the test user | ✅ |
| 14 | Test user declines HELP-12 | Done with Resolution = Declined | ✅ |
| 15 | Assets → VPN Gateway → Linked work | Lists problem HELP-8 and change HELP-9 | ✅ |
| 16 | Reopen a Done item (SECOPS-7) | Resolution cleared; set again when it returns to Done | ✅ |

## Admin change log

All 49 changes, plus the permission matrix: **[docs/admin-change-log.md](docs/admin-change-log.md)**. The same log is a Confluence page in ITOPS, and the audit log screenshot shows the matching entries from the October build.

Problems I hit and how I handled them (each is in the log):
- **Resolution not set on Done:** reports showed 0 resolved. Added a post-function setting Resolution. Reopened items kept it until Nov 30, when an automation started clearing it.
- **Help desk template had no Problem or Change types:** created both and built the change workflow from scratch.
- **New workflow stayed inactive:** the workflow scheme was still a draft. Published it and migrated the existing ticket's statuses.
- **Test user couldn't be assigned:** found with the permission helper that the customer account had been added to the agent team by mistake. Fixed the roles.

## Fixes after review

- **Change approval had a separation-of-duties gap.** Only the assignee could approve, so anyone who could assign a change could assign it to themselves and approve it. Changes now use a JSM approval step: 1 approval from the kv-change-approvers group, with the reporter and assignee excluded.
- **Assets weren't connected to tickets.** The Affected asset field existed but never showed on tickets. It was hidden while empty on the VPN request layout and missing from the Problem and Change screen. It now shows on both, and HELP-3, HELP-8 and HELP-9 are linked to their assets.
- **Reopened items kept their Resolution.** An automation now clears Resolution when an item leaves Done.
- **The postmortem wasn't in the repo.** The postmortem and runbook are now in [docs/confluence/](docs/confluence/), exported from Confluence with personal details removed.

## Drift check (Python)

[`scripts/drift_check/check_config.py`](scripts/drift_check/check_config.py) reads the live configuration through the Jira Cloud REST API (read-only) and compares it with the permission matrix in [docs/admin-change-log.md](docs/admin-change-log.md). It parses the matrix straight from the markdown, so the docs are the source of truth. If Jira or the docs change and the other isn't updated to match, the check shows a difference. Any holder other than the four space roles (another role, a group, a single user, the reporter, or a role ID it can't resolve) counts as a difference too. Only the three Atlassian system roles listed under the matrix are skipped.

- **41 checks:** every matrix row against its Jira permission keys (mapped in [`permission_keys.json`](scripts/drift_check/permission_keys.json)), no unexpected permission open to "Any logged in user" or anyone, and the members of the **Security team only** level.
- **Exit code:** 0 when everything matches and 1 on any difference, so it can run on a schedule or in CI.
- **Tests:** 16 unit tests run against trimmed API responses in [`tests/fixtures/`](scripts/drift_check/tests/fixtures/) (IDs, names and permission keys only), so they need no site or credentials. They cover the matrix comparison (including grants to groups, users, the reporter and unknown roles), the security level, matrix parsing, and the exit code and error message of a full run with the API calls stubbed out. GitHub Actions runs them on every push and pull request ([workflow](.github/workflows/tests.yml)).
- **Dependency audit:** `pip-audit` checks the drift check's dependencies against known security advisories on every push and pull request and once a week, and fails on any finding ([workflow](.github/workflows/audit.yml)).
- **Not in CI:** the live drift check needs a Jira API token, and the lab site has moved to the Free plan and won't be kept running, so CI runs only the offline unit tests. On a production site it would run on a schedule, with the token stored as an encrypted repository secret.

[Drift check run](docs/screenshots/8-drift-check/36-drift-check-run.png)

**Findings from the first run (Dec 1, 2026)**

- **Open finding: Member can set issue security.** The live scheme grants Set Issue Security to Member, but the matrix and change log say only Administrators and Security Lead have it. A Member could set or change the security level on work items they can see. The site is now on the Free plan, where permission schemes are read-only, so this can't be fixed. The check stays red (1 difference, exit 1) instead of being marked as an exception. [Screenshot](docs/screenshots/8-drift-check/37-member-set-issue-security.png)
- **Known exception: two hidden permissions.** The API shows View Projects and View Issues granted to "Any logged in user". These are Atlassian-managed permissions (a planned replacement for Browse Projects) that don't appear in the scheme UI and can't be edited there. The check lists them as a known exception and fails if any other permission is opened up.

**Run it** (Python 3.10 or newer; the current `urllib3` requires it)

```bash
cd scripts/drift_check
python3.12 -m venv .venv && source .venv/bin/activate   # any Python 3.10+; macOS's built-in python3 is 3.9
pip install -r requirements-dev.txt   # requirements.txt alone is enough to run the check
cp .env.example .env    # add your site URL, email, API token and scheme IDs
python check_config.py  # exit 0 = matches the docs, 1 = drift
pytest -q               # offline unit tests
```

## Repo contents

```
README.md
.github/workflows/tests.yml   CI: runs the drift check unit tests on every push and PR
.github/workflows/audit.yml   CI: pip-audit of the drift check requirements on every push and PR, and weekly
.github/dependabot.yml        weekly updates for the GitHub Actions, which are pinned to commit SHAs
docs/admin-change-log.md      every change: reason, rollback, test; permission matrix
docs/confluence/              postmortem and VPN runbook, exported from Confluence
docs/screenshots/             37 screenshots in 8 folders, numbered in build order
jira/secops_work_items.csv    the 24 work items imported into SECOPS
jira/jql_filters.md           the 6 saved filters and other JQL used
jsm/help_desk_config.md       request types, SLAs, queues, automation, change workflow
scripts/drift_check/          Python drift check, permission key map, unit tests and fixtures
```
