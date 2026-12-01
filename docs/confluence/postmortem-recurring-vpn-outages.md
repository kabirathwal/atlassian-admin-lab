# Postmortem: Recurring VPN outages

> Exported from the Confluence space **IT Ops Knowledge Base (ITOPS)** on Nov 30, 2026. Written Oct 26, 2026; the last action item was marked done on Nov 30, 2026. Kestrel Valley Health Clinic is fictional.

## Summary

Remote staff lost VPN access twice in one day: authentication failures (HELP-2) and repeated disconnects (HELP-3). Both were traced to a firmware bug on the VPN gateway and fixed by a firewall firmware upgrade (change HELP-9).

## Impact

- Who: remote clinic staff using the VPN
- What: couldn’t sign in, or were disconnected from the EHR every ~10 minutes
- Duration: about one business day until the fix was scheduled

## Timeline

- HELP-2 reported: VPN “authentication failed”; account unlocked, resolved
- HELP-3 reported: VPN disconnects every 10 minutes; second VPN issue the same day
- Problem HELP-8 opened to find the common cause
- Root cause identified: VPN gateway firmware bug drops sessions under load
- Change HELP-9 raised, approved by a second person, and implemented in the Saturday maintenance window

## Root cause

A known bug in the VPN gateway’s firmware caused sessions to drop under load.

## What went well

- The second report was linked to the first quickly, so the pattern was spotted early
- The fix went through change control: risk, backout plan, maintenance window and approval

## Action items

- Monitor VPN stability for one week after the upgrade
- Add a VPN health check to the runbook
- Link the VPN Gateway asset to future VPN incidents (CMDB). **Done Nov 30, 2026:** Affected asset field added to help desk tickets; HELP-3, HELP-8 and HELP-9 linked
