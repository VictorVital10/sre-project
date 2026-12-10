# Postmortem: High error rate after a bad configuration deploy

**Date:** 2026-12-10
**Status:** Resolved
**Severity:** SEV3 (simulated incident in a lab environment)
**Author:** Victor Vital

## Summary
A configuration change set `ERROR_RATE=0.3` on `sre-app`, making about 30% of requests fail with HTTP 500. The `HighErrorRate` alert fired about 3 minutes after the deploy and a notification reached Discord. The change was rolled back about 13 minutes after the deploy, and the service returned to 0% errors.

## Impact
- About 30% of requests to `/` failed while the faulty configuration was live (about 13 minutes).
- SLO target: 99% of requests succeed. Observed: about 70%.
- Burn rate of about 30x: at this pace, the 30-day error budget would be gone in roughly 1 day.
- No real users were affected (lab environment).

## Timeline (local time, 2026-12-10; `~` means approximate)
| Time | Event |
|---|---|
| 20:10 | Service healthy: 0% errors, both alerts Inactive |
| 20:15 | Deploy: `ERROR_RATE` changed from `0.0` to `0.3` |
| ~20:16 | `HighErrorRate` enters Pending |
| ~20:18 | `HighErrorRate` enters Firing; Discord notification received |
| 20:28 | Rollback: `ERROR_RATE` set back to `0.0` |
| 20:29 | Grafana error rate at 0%; load test shows 0 errors out of 200 |

### Evidence
Grafana dashboard (left) and Prometheus alerts (right) during the incident, with `HighErrorRate` firing.

![Dashboard and alerts during the incident](docs/incident-high-error-rate.png)

## Root cause
The faulty value was deployed in a single step, with no validation and no gradual rollout. The application reads `ERROR_RATE` from an environment variable, so a bad value took effect immediately for all traffic.

## Detection
The `HighErrorRate` rule fires when more than 1% of requests return 5xx over a 5-minute window, sustained for 2 minutes. Alertmanager delivered the notification to Discord. Time to detect: about 3 minutes.

## Resolution
Rollback of the configuration to `ERROR_RATE=0.0` with `docker compose up -d app`. Recovery was confirmed by the Grafana dashboard (0% errors) and a load test (0 failures out of 200 requests).

## Measurements
| Metric | Value |
|---|---|
| Load test during the incident | 236 failures out of 800 (29.5%) |
| Grafana error rate | peaked at about 42%, mostly between 22% and 37% |
| Time to detect (deploy to alert) | about 3 minutes |
| Time to mitigate (deploy to rollback) | about 13 minutes |
| Load test after rollback | 0 failures out of 200 |

## What went well
- The SLO-based alert detected the problem within minutes.
- The Discord notification worked end to end (Prometheus, Alertmanager, Discord).
- The dashboard made the impact and the recovery easy to see.
- The rollback was a single command.

## What went wrong
- No runbook existed, so the response depended on improvisation.
- The `HighErrorRate` alert resolved by itself once traffic stopped, even though the fault was still present. An error-rate alert goes blind when there are no requests.
- Timestamps were noted by hand from the screens, so some are approximate.

## Action items
| Action | Status |
|---|---|
| Write `RUNBOOK.md` for `HighErrorRate` and `ServiceDown` | Planned |
| Add a synthetic probe or a "no traffic" alert, so the service is checked even without users | Planned |
| Evolve to multi-window burn rate alerts | Planned |
| Update `SLO.md` (the app no longer fails 10% by design) | Planned |
| Add a CI pipeline that validates configuration before deploy | Planned |