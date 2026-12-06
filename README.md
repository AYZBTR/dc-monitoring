# Data Center Monitoring Lab

A simulated data center monitoring stack built with Prometheus, Grafana and
Alertmanager. A mock IPMI exporter generates server metrics (temperature, fan
speed, CPU, disk health and power draw) for four virtual nodes. Failures can be
injected on demand to trigger alerts, every alert has a runbook, and the
alerting rules have unit tests.

Beyond per-server health, the lab tracks **rack power against what a single
power feed can carry**, which is the number that decides whether a rack is
still redundant.

> All sensor data is simulated. No real hardware is involved.

## Stack

| Tool | Role |
|---|---|
| Prometheus | Collects metrics every 5 seconds and evaluates alert rules |
| Grafana | Dashboards |
| Alertmanager | Routes, groups and delivers alerts |
| node_exporter | Real host metrics |
| Python mock IPMI exporter | Simulated server sensors for node01 to node04 |
| Docker Compose | Runs everything |

```
mock-ipmi ──┐
            ├──► Prometheus ──► Grafana (dashboards)
node_exporter┘        │
                      └──► Alertmanager ──► Discord (optional)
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

1. **Connections → Data sources → Add data source → Prometheus**.
   Set the URL to `http://prometheus:9090` — not `localhost`, because Grafana
   runs in its own container and reaches Prometheus by service name. Click
   **Save & test**.
2. **Dashboards → New → Import → Upload dashboard JSON file**, choose
   `grafana/dc-monitoring-dashboard.json`, then pick your Prometheus data
   source when prompted.

That gives you all seven panels already configured — no manual rebuilding.

| Panel | Shows |
|---|---|
| Rack power draw vs single-feed capacity | Total draw against the breaker rating and the usable (derated) capacity of one feed |
| Load as % of one feed | The same figure as a single number; past 100% the rack is no longer redundant |
| Server temperature | Per-node temperature with 60 °C and 70 °C threshold lines |
| Fan speed | Per-node fan RPM |
| CPU usage | Per-node CPU as a bar gauge |
| Disk health | One tile per disk, OK or FAILED |
| Firing alerts | Count of currently firing alerts |

## Metrics

| Metric | Labels | Meaning |
|---|---|---|
| `ipmi_temperature_celsius` | `node` | CPU temperature |
| `ipmi_fan_speed_rpm` | `node` | Fan speed |
| `ipmi_dcmi_power_consumption_watts` | `rack`, `node` | Chassis power draw, as IPMI DCMI reports it |
| `sim_cpu_usage_percent` | `node` | CPU utilisation |
| `sim_disk_health` | `node`, `disk` | 1 = healthy, 0 = failed |
| `rack_feed_rating_watts` | `rack` | Breaker rating of one feed |
| `rack_feed_usable_watts` | `rack` | What one feed can carry after derating |

The two `rack_feed_*` gauges publish the design limits as metrics, so the
dashboard and the alert rules both read the threshold from one place instead
of hardcoding a number in each.

## The capacity model

One feed is **230 V × 16 A = 3,680 W**. Continuous load is planned to 80% of
the breaker rating, giving **2,944 W usable**.

Every chassis takes power from both PDUs. If feed A fails, feed B inherits the
whole load instantly — so the test is not whether the rack fits across two
feeds, it is whether it fits inside **one**:

| State | Draw | Meaning |
|---|---|---|
| Healthy | below 2,061 W | Under 70% of one feed, comfortable headroom |
| `RackPowerWarning` | above 2,061 W | Still redundant, but headroom is running out |
| `RackPowerRedundancyLost` | above 2,944 W | Nothing is down, but a feed failure would now take the whole rack with it |

The second one is the interesting alert. It does not fire because something
broke — it fires because the protection has quietly stopped working, and the
rack is one breaker away from a full outage.

The same reasoning, applied to a full 42U rack, is worked through in
[datacenter-rack-buildout](https://github.com/AYZBTR/datacenter-rack-buildout).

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
| `Add-Content -Encoding ascii faults/faults.txt "node01 power_spike"` | node01 draws about 1,200 W instead of 400 W. One spike triggers **RackPowerWarning**; two trigger **RackPowerRedundancyLost** |
| `Get-Content faults/faults.txt` | Shows which faults are currently active |
| `Clear-Content faults/faults.txt` | Clears all faults, and the metrics return to normal |

`Add-Content -Encoding ascii` is used because the PowerShell `>>` operator
writes UTF-16, which the exporter could not read at first.

### Trigger faults (Linux, Mac, Git Bash)

```bash
echo "node03 overheat"    >> faults/faults.txt
echo "node02 disk_fail"   >> faults/faults.txt
echo "node01 cpu_spike"   >> faults/faults.txt
echo "node01 power_spike" >> faults/faults.txt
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
| one `power_spike` | RackPowerWarning (> 70% of a feed) | 2 min | warning |
| two `power_spike` | RackPowerRedundancyLost (> one feed) | 1 min | critical |
| exporter stopped | TargetDown (up = 0) | 20 s | critical |

Power draw is deliberately coupled to the other faults, the way real hardware
behaves: a pegged CPU adds roughly 150 W and fans at 10,000 rpm add about
80 W. So an overheating, busy node costs more power as well as more cooling.

Alerts go Inactive → Pending → Firing. Check them at
http://localhost:9090/alerts and http://localhost:9093.

## Sending alerts somewhere

Out of the box, alerts are grouped and routed by severity but not delivered
anywhere — Alertmanager just lists them. Critical alerts escalate faster
(10 s group wait, repeated hourly) than warnings (repeated every 12 hours),
and a warning is suppressed on any node that already has a critical alert
firing, so one failing server produces one notification rather than three.

To deliver criticals to Discord:

1. In Discord: **Server Settings → Integrations → Webhooks → New Webhook**,
   pick a channel, then **Copy Webhook URL**.
2. Save it to `secrets/discord_webhook_url` (no quotes). That filename is
   gitignored, so the URL never reaches GitHub — only
   `secrets/discord_webhook_url.example` is committed.
3. In `alertmanager.yml`, change the critical route's `receiver: default` to
   `receiver: discord`.
4. `docker compose restart alertmanager`, then fire a critical alert to test.

Slack works the same way: swap `discord_configs` for `slack_configs` with
`api_url_file` and a `channel`.

## Testing the alert rules

The rules have unit tests, so a change to a threshold or an expression can be
checked without running the whole stack:

```bash
promtool check rules alerts.yml
promtool test rules tests/alert-rules.test.yml
```

`promtool` ships inside the Prometheus image, so no separate install is needed:

```bash
docker run --rm -v "${PWD}:/w" -w /w --entrypoint promtool prom/prometheus \
  test rules tests/alert-rules.test.yml
```

The tests feed synthetic series through the real rules and assert which alerts
fire, including that a rack at 2,500 W warns but keeps its redundancy, while
one at 3,400 W loses it.

## Screenshots

One incident, start to finish.

### 1. Incident: overheat, disk failure and CPU spike

node03 is above 70 °C with its fans at 9,500 rpm, node01's CPU is pegged, and
node02 has lost a disk.

![Incident dashboard](docs/dashboard-incident.png)

### 2. Power redundancy lost

Two nodes spike to about 1,200 W each and the rack passes what a single feed
can carry. Nothing is down and every per-server panel still looks survivable,
but losing either PDU would now black out all four nodes.

![Rack power redundancy lost](docs/dashboard-power-redundancy-lost.png)

### 3. Alerts firing

Five alerts across both rule groups, with TargetDown correctly inactive.

![Alerts firing in Prometheus](docs/alerts-firing.png)
![Alertmanager](docs/alertmanager.png)

### 4. Recovery

Faults cleared. Rack draw falls back under the single-feed limit, node03 cools
and its fans spin down, and every alert resolves.

![Recovery after clearing faults](docs/dashboard-recovery.png)

## Runbooks

Step-by-step response procedures for all six alerts are in
[docs/runbooks.md](docs/runbooks.md). Each alert carries a `runbook`
annotation linking straight to its section.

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
- **Alertmanager will not start:** run `docker compose logs alertmanager`. A missing `secrets/` mount or a malformed route is the usual cause.

## Lessons learned

- PowerShell's `>>` writes UTF-16, so the exporter now decodes input defensively.
- A random CPU spike never held above 90% for a full minute, so the spike
  value is now fixed at 93% to 99%. An alert that cannot fire is worse than no
  alert, because it looks like coverage.
- Redundant power is not "two feeds that are each half loaded". It is two
  feeds where **either one alone** can carry everything. A rack can be at 80%
  on both feeds, look perfectly healthy, and still drop entirely the moment
  one feed is lost.

## Possible next steps

- Real `ipmi_exporter` driven by `virtualbmc`, so metrics come over the actual
  IPMI protocol rather than from a mock
- `snmp_exporter` for switch port and PSU metrics
- Pin image tags in `docker-compose.yml` for reproducible rebuilds
- Recording rules for rack totals, so the dashboard queries stay cheap as the
  node count grows
