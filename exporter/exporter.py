import random, time
from prometheus_client import start_http_server, Gauge

NODES = ["node01", "node02", "node03", "node04"]
temp = Gauge("ipmi_temperature_celsius", "CPU temperature", ["node"])
fan  = Gauge("ipmi_fan_speed_rpm", "Fan speed", ["node"])
cpu  = Gauge("sim_cpu_usage_percent", "CPU usage", ["node"])
disk = Gauge("sim_disk_health", "1=healthy 0=failed", ["node", "disk"])

def faults():
    try:
        with open("/faults/faults.txt", "rb") as fh:
            text = fh.read().decode("utf-8", errors="ignore")
        text = text.replace("\x00", "").replace("\ufeff", "")
        return {tuple(l.split()) for l in text.splitlines() if l.strip()}
    except Exception:
        return set()

start_http_server(8000)
while True:
    f = faults()
    for n in NODES:
        hot = (n, "overheat") in f
        temp.labels(n).set(random.uniform(38, 45) + (40 if hot else 0))
        fan.labels(n).set(random.uniform(9000, 10000) if hot else random.uniform(5000, 6000))
        if (n, "cpu_spike") in f:
            cpu.labels(n).set(random.uniform(93, 99))
        else:
            cpu.labels(n).set(random.uniform(10, 60))
        for d in ("sda", "sdb"):
            failed = (n, "disk_fail") in f and d == "sdb"
            disk.labels(n, d).set(0 if failed else 1)
    time.sleep(5)