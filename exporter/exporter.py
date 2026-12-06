import random, time
from prometheus_client import start_http_server, Gauge

RACK = "A01"
NODES = ["node01", "node02", "node03", "node04"]

# One power feed: 230 V 16 A single-phase.
# Continuous load is planned to 80% of the breaker rating, so the usable
# figure is what one feed can actually carry. Because every chassis is fed
# from both PDUs, a feed failure moves the WHOLE rack onto the survivor --
# so the rack must fit inside ONE feed's usable capacity, not two.
FEED_RATING_W = 230 * 16            # 3680 W
FEED_USABLE_W = FEED_RATING_W * 0.80  # 2944 W

temp = Gauge("ipmi_temperature_celsius", "CPU temperature", ["node"])
fan = Gauge("ipmi_fan_speed_rpm", "Fan speed", ["node"])
cpu = Gauge("sim_cpu_usage_percent", "CPU usage", ["node"])
disk = Gauge("sim_disk_health", "1=healthy 0=failed", ["node", "disk"])
power = Gauge("ipmi_dcmi_power_consumption_watts",
              "Chassis power draw as reported over IPMI DCMI", ["rack", "node"])
feed_rating = Gauge("rack_feed_rating_watts",
                    "Breaker rating of a single power feed", ["rack"])
feed_usable = Gauge("rack_feed_usable_watts",
                    "Usable capacity of a single feed after 80% derating", ["rack"])


def faults():
    try:
        with open("/faults/faults.txt", "rb") as fh:
            text = fh.read().decode("utf-8", errors="ignore")
        text = text.replace("\x00", "").replace("﻿", "")
        return {tuple(l.split()) for l in text.splitlines() if l.strip()}
    except Exception:
        return set()


start_http_server(8000)

# Feed capacity is a constant of the design, published so dashboards and
# alert rules read the limit from the same place instead of hardcoding it.
feed_rating.labels(RACK).set(FEED_RATING_W)
feed_usable.labels(RACK).set(FEED_USABLE_W)

while True:
    f = faults()
    for n in NODES:
        hot = (n, "overheat") in f
        busy = (n, "cpu_spike") in f

        temp.labels(n).set(random.uniform(38, 45) + (40 if hot else 0))
        fan.labels(n).set(random.uniform(9000, 10000) if hot
                          else random.uniform(5000, 6000))
        cpu.labels(n).set(random.uniform(93, 99) if busy
                          else random.uniform(10, 60))

        for d in ("sda", "sdb"):
            failed = (n, "disk_fail") in f and d == "sdb"
            disk.labels(n, d).set(0 if failed else 1)

        # Power draw tracks the other faults the way real hardware does:
        # a pegged CPU burns more, and fans at 10k rpm are not free.
        watts = random.uniform(350, 450)
        if (n, "power_spike") in f:
            watts = random.uniform(1150, 1300)
        if busy:
            watts += random.uniform(120, 180)
        if hot:
            watts += random.uniform(60, 100)
        power.labels(RACK, n).set(watts)

    time.sleep(5)
