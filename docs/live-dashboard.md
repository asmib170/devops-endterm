# Live server dashboard

## Purpose

The purple dashboard displays actual Ubuntu VM resource measurements.
It requests /api/metrics and /health every five seconds.
A Refresh now button also triggers an update.

## Measurements

- CPU: differences between /proc/stat counters sampled 0.25 seconds apart.
  Idle and I/O wait are excluded from busy time.
- Memory: (MemTotal - MemAvailable) / MemTotal.
- Disk: used / total bytes on the root filesystem, using shutil.disk_usage.
- Uptime: elapsed time since the VM booted, from /proc/uptime.
- Sample time: a UTC timestamp returned by the server and displayed locally.

The disk percentage can differ from df's percentage because df accounts
for filesystem reserved space differently. CPU values can differ from
the Bash monitor because the sampling intervals are different.

## Failure handling

Requests have a timeout and overlapping refreshes are prevented.
The metrics response uses Cache-Control: no-store.

When the application was stopped, the already-loaded dashboard showed
a failed health check and replaced measurements with dashes.
After the service was started, the dashboard displayed measurements again.

Reloading the entire page while the app is stopped produces nginx's
502 page because nginx cannot retrieve the dashboard HTML.

## Relationship to scheduled monitoring

The dashboard provides current measurements while it is open.
The existing Bash script and systemd timer separately perform threshold
checks and write timestamped logs every minute.

The metrics endpoint is intended for this local demonstration.
It does not provide historical data or external alert delivery.
