# Data Center Monitoring Lab

A simulated data center monitoring stack built with Prometheus, Grafana and
Alertmanager. A mock IPMI exporter generates server metrics (temperature, fan
speed, CPU, disk health) for four virtual nodes. Failures can be injected on
demand to trigger alerts, and each alert has a runbook.

> All sensor data is simulated. No real hardware is involved.

## Stack

| Tool | Role |
|---|---|
| Prometheus | Collects metrics every 5 seconds and evaluates alert rules |
| Grafana | Dashboards |
| Alertmanager | Receives and lists alerts from Prometheus |
| node_exporter | Real host metrics |
| Python mock IPMI exporter | Simulated server sensors for node01 to node04 |
| Docker Compose | Runs everything |

```
mock-ipmi ──┐
            ├──► Prometheus ──► Grafana (dashboards)
node_exporter┘        │
                      └──► Alertmanager (alerts)
```

## Requirements

- Docker Desktop (Windows, Mac or Linux), running
- A terminal (PowerShell on Windows)

## Quick start

Run these inside the project folder.

| Command | What it does |
|---|---|
| `docker compose up -d` | Downloads the images and starts all 5 containers in the background |
| `docker compose ps` | Shows whether each container is running |
| `docker compose logs --tail 20 mock-ipmi` | Shows the last 20 log lines of the mock exporter |
| `docker compose restart mock-ipmi` | Restarts the exporter, needed after editing `exporter.py` |
| `docker compose down` | Stops and removes all containers |

Open the web interfaces:

| Service | URL | Login |
|---|---|---|
| Prometheus | http://localhost:9090 | none |
| Alertmanager | http://localhost:9093 | none |
| Grafana | http://localhost:3000 | admin / admin |

Useful Prometheus pages: `/targets` (both targets should be UP) and `/alerts`.

## Grafana setup

1. Go to **Connections → Data sources → Add data source → Prometheus**.
2. Set the URL to `http://prometheus:9090` (not localhost) and click **Save & test**.
3. Create a dashboard with these panels:

| Panel | Type | Query |
|---|---|---|
| Server temperature | Time series | `ipmi_temperature_celsius` |
| Fan speed | Time series | `ipmi_fan_speed_rpm` |
| CPU usage | Bar gauge | `sim_cpu_usage_percent` |
| Disk health | Stat (1 = OK, 0 = FAILED) | `sim_disk_health` |

Set the legend to `{{node}}` (or `{{node}} {{disk}}` for disks), add threshold
lines at 60 °C and 70 °C, and set the auto-refresh to 5s or 10s.
An exported copy of the dashboard is in `grafana/dc-monitoring-dashboard.json`.

## Simulating failures

The exporter reads `faults/faults.txt` every 5 seconds. Each line has the form
`<node> <fault>`. Adding a line triggers a fault, and emptying the file clears
all of them.

### Trigger faults (Windows PowerShell)

| Command | What it does |
|---|---|
| `Add-Content -Encoding ascii faults/faults.txt "node03 overheat"` | node03 temperature jumps to about 80 °C and its fan speed to about 9,500 rpm. Triggers **HighTemperature** after 30 s |
| `Add-Content -Encoding ascii faults/faults.txt "node02 disk_fail"` | Disk sdb on node02 reports health 0 and shows FAILED. Triggers **DiskFailed** after 10 s |
| `Add-Content -Encoding ascii faults/faults.txt "node01 cpu_spike"` | node01 CPU stays between 93% and 99%. Triggers **HighCPU** after 1 minute |
| `Get-Content faults/faults.txt` | Shows which faults are currently active |
| `Clear-Content faults/faults.txt` | Clears all faults, and the metrics return to normal |

`Add-Content -Encoding ascii` is used because the PowerShell `>>` operator
writes UTF-16, which the exporter could not read at first.

### Trigger faults (Linux, Mac, Git Bash)

```bash
echo "node03 overheat"  >> faults/faults.txt
echo "node02 disk_fail" >> faults/faults.txt
echo "node01 cpu_spike" >> faults/faults.txt
cat faults/faults.txt        # show active faults
: > faults/faults.txt        # clear all faults
```

### Trigger the TargetDown alert

| Command | What it does |
|---|---|
| `docker stop dc-monitoring-mock-ipmi-1` | Stops the exporter, so Prometheus cannot reach it. Triggers **TargetDown** after 20 s |
| `docker start dc-monitoring-mock-ipmi-1` | Starts it again, and the alert resolves |
| `docker ps` | Lists container names if yours differs |

### Fault summary

| Fault line | Alert | Fires after | Severity |
|---|---|---|---|
| `node03 overheat` | HighTemperature (> 70 °C) | 30 s | critical |
| `node02 disk_fail` | DiskFailed (health = 0) | 10 s | critical |
| `node01 cpu_spike` | HighCPU (> 90%) | 1 min | warning |
| exporter stopped | TargetDown (up = 0) | 20 s | critical |

Alerts go Inactive → Pending → Firing. Check them at
http://localhost:9090/alerts and http://localhost:9093.

## Screenshots

### Healthy
![Healthy dashboard](docs/dashboard-healthy.png)

### Incident (overheat, disk failure, CPU spike)
![Incident dashboard](docs/dashboard-incident.png)

### Alerts firing
![Alerts firing in Prometheus](docs/alerts-firing.png)
![Alertmanager](docs/alertmanager.png)

## Runbooks

Step-by-step response procedures for each alert are in
[docs/runbooks.md](docs/runbooks.md).

## Troubleshooting commands

| Command | Use it when |
|---|---|
| `docker compose ps` | A service is missing or restarting |
| `docker compose logs <service>` | You need the error message of a service |
| `docker compose up -d --force-recreate` | You changed `docker-compose.yml` |
| `docker compose down` then `docker compose up -d` | You want a clean restart |

Common problems:
- **"failed to connect to the docker API":** Docker Desktop is not running.
- **Grafana "connection refused" on the data source:** use `http://prometheus:9090`, not `localhost`.
- **Graphs stop updating after adding a fault:** the exporter crashed. Run `docker compose logs mock-ipmi`.

## Lessons learned

- PowerShell's `>>` writes UTF-16, so the exporter now decodes input defensively.
- A random CPU spike never held above 90% for a full minute, so the spike
  value is now fixed at 93% to 99%.

## Possible next steps

- Real `ipmi_exporter` with virtual BMCs
- `snmp_exporter` for switch metrics
- Slack or Discord alert delivery
- Rack power and capacity tracking