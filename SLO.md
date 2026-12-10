# Service Level Objective (SLO)

## Service
`sre-app`: simple Flask web service (route `/`).

## SLI (Service Level Indicator)
Proportion of requests that do not return a 5xx status code.

PromQL:

```
sum(rate(http_requests_total{status!~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
```

## SLO (Service Level Objective)
99% of requests must succeed over a 30-day window.

## Error budget
1% of requests may fail, which is about 7h 12min of total failure per 30 days.

## Current behavior
By default the app is healthy: the error rate is set by the `ERROR_RATE` environment variable, which defaults to `0.0` (no errors). To simulate incidents, the variable can be raised. For example, `ERROR_RATE=0.3` makes 30% of requests fail, which is a 30x burn rate (30% divided by the 1% budget). At that pace the 30-day error budget would be gone in about 1 day. See `POSTMORTEM.md` for a simulated incident with this value.

## Action when the budget is burning
Alert, investigate with the Grafana dashboard, and mitigate (rollback or fix) following the runbook.