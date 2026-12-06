# Runbooks

Step-by-step procedures for each alert in this lab. They are written so a
remote-hands technician could follow them without extra context.
Note: the sensors in this lab are simulated.

## HighTemperature (critical)

**Meaning:** a node's CPU temperature has stayed above 70 °C for 30 seconds.
Fan speed usually rises at the same time.

**Check**
1. Open the Grafana dashboard and note which node is affected.
2. Compare fan speed: high fans plus high temperature means real heat;
   high temperature with normal fans suggests a fan or sensor fault.
3. Check the other nodes in the same rack. If several are hot, suspect rack
   airflow or room cooling rather than one server.

**Fix**
1. Check that the front and rear of the rack are not blocked and that blanking
   panels are fitted.
2. If the load is high, move workloads to another node.
3. If a fan has failed, replace it during a maintenance window.
4. If the temperature keeps rising, shut the node down cleanly to protect hardware.

**Confirm resolved:** temperature stays below 70 °C for 5 minutes and the
alert returns to Inactive.

## DiskFailed (critical)

**Meaning:** a drive on a node reports health 0, so it has failed or dropped
out of the array.

**Check**
1. Note the node and the disk name (for example node02, sdb).
2. Check the RAID or array status and confirm the array is degraded, not lost.
3. Check that the other drive in the pair is healthy.

**Fix**
1. Identify the physical slot of the failed drive and label it.
2. Hot-swap the drive with a spare of equal or larger capacity.
3. Start the array rebuild and monitor its progress.
4. Record the old drive's serial number and wipe or destroy it according to
   the decommissioning procedure.

**Confirm resolved:** the disk shows OK on the dashboard, the rebuild is
complete, and the alert returns to Inactive.

## HighCPU (warning)

**Meaning:** a node's CPU usage has stayed above 90% for 1 minute.

**Check**
1. Find the node on the dashboard and look at how long the spike has lasted.
2. On the node, list the busiest processes and check for runaway or stuck jobs.
3. Check whether the load is expected, such as a backup or batch job.

**Fix**
1. If the load is a stuck process, stop or restart that service.
2. If the load is legitimate, move workloads to a node with spare capacity.
3. If it keeps happening, report it to the capacity team.

**Confirm resolved:** CPU drops below 90% and the alert returns to Inactive.

## TargetDown (critical)

**Meaning:** Prometheus cannot reach a monitoring target for 20 seconds. The
node or its exporter may be down.

**Check**
1. Open the Prometheus targets page and see which target is DOWN.
2. Check whether the server is powered on and reachable on the network.
3. Check that the exporter service is running.

**Fix**
1. Restart the exporter service.
2. If the server is unreachable, check power and network cabling, then switch
   port status.
3. If the host is down, follow the hardware troubleshooting procedure.

**Confirm resolved:** the target shows UP and the alert returns to Inactive.
## RackPowerWarning (warning)

**Meaning:** total draw for the rack has stayed above 70% of what a *single*
power feed can carry, for 2 minutes. The rack is still fully redundant, but
the headroom that keeps it redundant is running out.

**Check**
1. Open the "Rack power draw vs single-feed capacity" panel and confirm the
   rise is sustained rather than a brief spike.
2. Look at per-node draw to see whether one node is responsible or whether
   the whole rack has crept up.
3. Check whether hardware was added to this rack recently. A rack that was
   fine last week and is not fine now usually gained something.
4. Cross-check the figure against the PDU's own metering. If they disagree,
   trust the PDU and investigate the sensor.

**Fix**
1. Do not install anything further in this rack until the figure is understood.
2. If one node is responsible, treat it as a runaway load and investigate it
   the same way as HighCPU.
3. If the whole rack has grown legitimately, hand the numbers to capacity
   management so the next install goes to a different rack.
4. If the rack is expected to keep growing, start the conversation about a
   larger feed now rather than after it trips.

**Confirm resolved:** draw stays below 70% of one feed for 5 minutes and the
alert returns to Inactive.

## RackPowerRedundancyLost (critical)

**Meaning:** the rack now draws more than one feed can carry. Nothing is down
and no customer notices anything, which is exactly what makes this dangerous.

Every chassis is fed from both PDUs. If feed A fails, feed B inherits the
entire load instantly. While total draw stays inside one feed's usable
capacity that transfer is survivable. Past that point it is not: the survivor
overloads, its breaker trips, and the **whole rack goes down**.

So this alert does not mean something has broken. It means the protection has
quietly stopped working, and the rack is now one breaker away from a full
outage.

**Check**
1. Confirm the total on the dashboard and against the PDU metering on both
   feeds.
2. Check that both feeds are actually live. If one has already failed, this
   is an emergency rather than a warning.
3. Identify the largest consumers and anything installed recently.
4. Check whether a batch job, rebuild or stress test is inflating the figure
   temporarily.

**Fix**
1. **Block all planned power work on this rack.** A PDU swap or breaker test
   would now cause an outage. Tell whoever schedules maintenance.
2. Shed load: power down non-critical or idle equipment to get back under the
   limit.
3. If the load is legitimate, move equipment to a rack with spare capacity, or
   escalate to facilities for a larger feed.
4. Record what pushed it over, so the same mistake is not repeated in the next
   rack.

**Confirm resolved:** draw stays below one feed's usable capacity for
5 minutes, the alert returns to Inactive, and planned power work can resume.
