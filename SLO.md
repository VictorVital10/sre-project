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
The app fails ~10% of requests on purpose, so it consumes the budget 10x faster than allowed (burn rate = 10%, divided by 1%). At this rate, the 30-day budget is gone in about 3 days.

## Action when the budget is burning
Alert, investigate with the Grafana dashboard, and mitigate (rollback or fix) following the runbook.