# Runbook: VPN troubleshooting

> Exported from the Confluence space **IT Ops Knowledge Base (ITOPS)** on Nov 30, 2026. Written Oct 26, 2026. Kestrel Valley Health Clinic is fictional.

**Purpose:** Steps for help desk agents to resolve common VPN problems for remote clinic staff.

## Symptoms

- “Authentication failed: invalid credentials”
- VPN connects but disconnects every few minutes
- Can’t reach the EHR from home

## Quick checks

1. Is the user’s account locked? (Check M365 / directory; unlock after verifying identity by phone.)
2. Is MFA approved on their phone?
3. Is their home internet working (can they open other websites)?

**Common fixes**

- **Locked account:** unlock it and tell the user to use “Forgot password” instead of guessing.
- **Repeated disconnects:** reinstall the VPN client; check for a known gateway issue (see related tickets below).
- **MFA problems:** re-register their MFA device.

## Escalate when

- 3 or more users report VPN problems within an hour → raise an incident and notify the network admin.
- The VPN gateway itself is down → link tickets to the open problem record.

## Related tickets (live from Jira)

In Confluence this is a live Jira list (JQL: `project in (SECOPS, HELP) AND text ~ "VPN"`). Below is a snapshot as of Nov 30, 2026.

| Type | Key | Summary | Assignee | Priority | Status | Updated |
|---|---|---|---|---|---|---|
| Change | HELP-11 | Test: rotate VPN certificate |  | Medium | In Progress | 30 Nov 2026, 20:43 |
| Change | HELP-9 | Upgrade firewall firmware to vendor’s latest stable release | Test 123 | Medium | Done | 30 Nov 2026, 21:10 |
| Problem | HELP-8 | Recurring VPN outages for remote staff | Kabir Athwal | Medium | Resolved | 30 Nov 2026, 21:13 |
| Service Request with Approvals | HELP-7 | Add a Vendor field to HELP tickets so we can track third-party issues. | Kabir Athwal | Medium | Resolved | 26 Oct 2026, 19:19 |
| Submit a request or incident | HELP-3 | VPN connects from home but drops every 10 minutes and kicks me out of the EHR. | Kabir Athwal | Medium | Done | 30 Nov 2026, 21:00 |
| Submit a request or incident | HELP-2 | VPN shows “Authentication failed: invalid credentials” when working from home, but my email password works. | Kabir Athwal | Medium | Done | 26 Oct 2026, 20:02 |
| Task | SECOPS-21 | Write VPN troubleshooting runbook |  | Medium | Done | 30 Nov 2026 |
| Story | SECOPS-17 | Detection: 10+ failed logins in 5 minutes |  | High | To Do | 22 Oct 2026, 20:13 |
| Story | SECOPS-8 | Replace end-of-life VPN client | Kabir Athwal | High | In Progress | 22 Oct 2026, 21:03 |
