# Help desk configuration: Kestrel Valley IT Help Desk (HELP)

Jira Service Management space for clinic staff. Created from the general service template, so ITSM work types (Problem, Change) were added by hand on Day 2.

## Request types and portal groups

The 7 request types I created, in 3 portal groups. The template's default General group (Submit a request or incident, Ask a question) is left as is.

| Portal group | Request type | Notes |
|---|---|---|
| Report security issue | Suspicious email (phishing) | Triggers the phishing triage automation |
| Report security issue | Lost or stolen device | |
| Get help | VPN or remote access problem | Includes the optional Vendor field (added via admin request HELP-7). Agents see an Affected asset field (Assets) |
| Get help | Password reset / account locked | |
| Request something | New hire / access request | |
| Request something | New or replacement laptop | |
| Request something | Atlassian admin request | Staff request Jira configuration changes here; each one is logged with a rollback |

## SLAs

Urgent work runs on a 24/7 clock; everything else on a 9-to-5 business calendar (8h = 1 business day). Goals are evaluated top to bottom, so the most specific priority comes first.

| Priority | Time to first response | Time to resolution | Calendar |
|---|---|---|---|
| Highest | 30m | 4h | 24/7 |
| High | 2h | 8h | 9-5 |
| Medium | 8h | 24h | 9-5 |
| Low | 24h | 40h | 9-5 |
| All remaining | 8h | 24h | 9-5 |

Verified: Medium tickets logged Monday after 5 pm showed first response due Tuesday 5 pm and resolution due Thursday 5 pm, with clocks paused outside business hours.

## Queues

| Queue | Shows | Why |
|---|---|---|
| KV HELP Security reports | Open tickets labeled `security`, by priority then age | Security reports get triaged first |
| KV HELP Unassigned | Open tickets with no assignee | Nothing sits without an owner |

Both queues show SLA and Request type columns.

## Automation: KV HELP Phishing triage

| Part | Setting |
|---|---|
| Trigger | Work item created |
| Condition | Request Type = Suspicious email (phishing) |
| Actions | Priority = High; add label `security` (JSON `update` so existing labels are kept); assign to the security lead; public comment telling the reporter not to click any links |

Verified in the automation audit log: 1 success (HELP-1: High, labeled, assigned, commented) and 4 "No actions performed" for the non-phishing tickets.

```json
{ "update": { "labels": [ { "add": "security" } ] } }
```

## Tickets worked

| Key | What | Outcome |
|---|---|---|
| HELP-1 to HELP-5 | Submitted by the portal customer account across the request types | Triaged through the queues and worked with public replies and internal notes; HELP-3 resolved by the change in HELP-9 |
| HELP-6 | Duplicate of an earlier portal request | Closed as a duplicate |
| HELP-7 | Atlassian admin request: add a Vendor field to VPN requests | Field created, added to the VPN form, logged in the admin change log |
| HELP-8 | Problem: recurring VPN outages for remote staff | Linked to incidents HELP-2 and HELP-3; root cause: VPN gateway firmware bug; Affected asset = VPN Gateway; closed after HELP-9 |
| HELP-9 | Normal change: upgrade firewall firmware | Approved by the test user, implemented, fixed the problem; Affected asset = VPN Gateway |
| HELP-10 | Deleted in October | n/a |
| HELP-11 | Test change: rotate VPN certificate (Nov 30) | Requester couldn't approve, even when assigned to themselves; the test user approved it |
| HELP-12 | Test change: decline path (Nov 30) | The test user declined it; closed as Done with Resolution = Declined |

## Change workflow: KV HELP Change workflow

`To Do → Request approval → Waiting for approval → Approved → In Progress → Implemented → Done`, plus `Declined → Done (Resolution = Declined)`.

**Approval (updated Nov 30, 2026).** Waiting for approval has a JSM approval step:

| Setting | Value |
|---|---|
| Approvers | 1 person from the **Approver groups** field |
| Approver group | `kv-change-approvers` (the test user only; requesters are never members) |
| If approved | Approved transition, to In Progress |
| If declined | Declined transition, to Done with Resolution = Declined |
| Excluded from approving | Reporter and Assignee |

Jira adds a "Block transition until approval" rule to the outgoing transitions, so nobody can move the change on by hand while the approval is pending.

The automation rule **KV HELP Change approvers** fills in the approver group: when a Change moves from To Do to Waiting for approval, it sets Approver groups = `kv-change-approvers`.

**Why it changed.** My first version (Day 2) let only the work item's assignee run Approved, and the change was assigned to the approver while it waited. A review pointed out the gap: anyone who could assign the change could assign it to themselves and approve it, including the person who asked for it. The approval step closes that: the requester and the implementer can't approve, and assigning the change to yourself doesn't help. Tested with HELP-11 (approved) and HELP-12 (declined).
