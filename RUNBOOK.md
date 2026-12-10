# Runbook: sre-app

## Overview
`sre-app` is a Flask service monitored by Prometheus, with alerts sent through Alertmanager to Discord.

| Tool | Address |
|---|---|
| Service | http://localhost:5000 (`/`, `/health`, `/metrics`) |
| Prometheus (alerts) | http://localhost:9090/alerts |
| Alertmanager | http://localhost:9093 |
| Grafana (dashboard "SRE Golden Signals") | http://localhost:3000 |

SLO: 99% of requests succeed over 30 days (see `SLO.md`).

---

## Alert: ServiceDown (critical)
**Meaning:** Prometheus has not been able to scrape `sre-app` for more than 1 minute. The service is probably down.

**Impact:** all users are affected.

### Diagnose
1. Check the containers:
   ```
   docker compose ps
   ```
   Is `sre-app` listed as `Up`?
2. Read the latest logs:
   ```
   docker compose logs app --tail 50
   ```
3. Test the service directly:
   ```powershell
   Invoke-WebRequest -Uri http://localhost:5000/health -UseBasicParsing
   ```
   A healthy service answers `ok`.

### Mitigate
- Container stopped or missing: `docker compose up -d app`
- Container running but not answering: `docker compose restart app`
- A recent change broke it: roll back the change (see below) and recreate with `docker compose up -d --build app`

### Verify
- `docker compose ps` shows `sre-app` as `Up`.
- The target is UP in Prometheus (Status > Target health).
- Discord receives the `[RESOLVED]` message.

---

## Alert: HighErrorRate (warning)
**Meaning:** more than 1% of requests returned a 5xx error over the last 5 minutes, sustained for 2 minutes. The SLO is being violated and the error budget is burning.

**Impact:** part of the users get errors. Estimate the burn rate: error rate divided by 1%. For example, 30% errors is a 30x burn rate.

### Diagnose
1. In Grafana, check the **Error rate (%)** panel: how high is it, and when did it start?
2. Ask: what changed right before it started? Look at recent changes:
   ```
   git log --oneline -5
   ```
3. Check the error rate configured in the running container:
   ```
   docker compose exec app printenv ERROR_RATE
   ```
   A value above `0.0` means the service is configured to fail on purpose.
4. Read the application logs:
   ```
   docker compose logs app --tail 50
   ```
5. Check the other panels: did traffic or latency also change?

### Mitigate
Roll back the most recent change first. Investigate the root cause afterwards.
- If the cause is `ERROR_RATE`: set it back to `0.0` in `docker-compose.yml` and run:
  ```
  docker compose up -d app
  ```
- If the cause is a code change: revert the commit, rebuild and redeploy:
  ```
  docker compose up -d --build app
  ```

### Verify
1. Generate some traffic and count failures:
   ```powershell
   $erros = 0
   1..100 | ForEach-Object { try { Invoke-WebRequest -Uri http://localhost:5000 -UseBasicParsing | Out-Null } catch { $erros++ }; Start-Sleep -Milliseconds 200 }
   Write-Host "Errors: $erros of 100"
   ```
2. The Grafana error rate panel returns to about 0%.
3. The alert returns to Inactive in Prometheus.

**Caution:** this alert needs traffic to work. With no requests, the error rate has no data and the alert resolves by itself even if the fault is still present. Do not trust an "Inactive" state without recent traffic: run the check above.

---

## After any incident
1. Write down the timeline (start, detection, mitigation, recovery).
2. Write a blameless postmortem (see `POSTMORTEM.md`).
3. Create action items to prevent a repeat, and update this runbook.

## Useful commands
| Command | Purpose |
|---|---|
| `docker compose ps` | Status of all services |
| `docker compose logs <service> --tail 50` | Latest logs of a service |
| `docker compose up -d <service>` | Recreate a service after a config change |
| `docker compose restart <service>` | Restart a service |
| `docker compose exec app printenv ERROR_RATE` | Show the configured error rate |