# Data Center Monitoring Lab

A simulated data center monitoring stack built with Prometheus, Grafana and Alertmanager.
A mock IPMI exporter generates server metrics (temperature, fan speed, CPU, disk health)
for four virtual nodes, and faults can be injected to trigger alerts.

## Stack
- Prometheus: metrics collection and alert rules
- Grafana: dashboards
- Alertmanager: alert handling
- node_exporter: real host metrics
- Python mock IPMI exporter: simulated server sensors
- Docker Compose: runs everything

## Run
    docker compose up -d

- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093
- Grafana: http://localhost:3000 (admin / admin)

## Simulate failures
    echo "node03 overheat"  >> faults/faults.txt
    echo "node02 disk_fail" >> faults/faults.txt
    echo "node01 cpu_spike" >> faults/faults.txt

To clear all faults, empty `faults/faults.txt`.

## Alerts
HighTemperature, DiskFailed, HighCPU, TargetDown (see `alerts.yml`).

## Planned
- Grafana dashboard screenshots
- Runbooks for each alert
- Real IPMI exporter with virtual BMCs