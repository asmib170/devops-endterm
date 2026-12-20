"""Small web application for the DevOps deployment demonstration."""

import os

from flask import Flask, render_template_string

app = Flask(__name__)

# Reading deployment settings from environment variables.
app.config["SITE_TITLE"] = os.environ.get("SITE_TITLE", "Practice Ready")
app.config["APP_ENV"] = os.environ.get("APP_ENV", "development")

PAGE = """
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ title }}</title>
    <style>
        body {
            margin: 0;
            background: #f4f5f7;
            color: #202735;
            font-family: system-ui, sans-serif;
        }
        main {
            max-width: 680px;
            margin: 12vh auto;
            padding: 32px;
            background: white;
            border-radius: 16px;
        }
        h1 { margin-top: 0; }
        p { line-height: 1.6; }
        .label { color: #526175; font-size: 14px; }
    </style>
</head>
<body>
    <main>
        <p class="label">DEVOPS 1 · DEPLOYMENT DEMONSTRATION</p>
        <h1>{{ title }}</h1>
        <p>A demonstration service inspired by a music practice-room
        booking project.</p>
        <p>This application is being deployed on an Ubuntu virtual machine
        with process management, a reverse proxy, and automated monitoring.</p>
        <p><strong>Environment:</strong> {{ environment }}</p>
        <p class="label">Asmi Battoo · STDE202</p>
    </main>
</body>
</html>
"""


@app.get("/")
def home():
    """Rendering the landing page using deployment settings."""
    return render_template_string(
        PAGE,
        title=app.config["SITE_TITLE"],
        environment=app.config["APP_ENV"],
    )


@app.get("/health")
def health():
    """Returning a lightweight response for availability monitoring."""
    return {"status": "ok"}, 200


def read_cpu_counters():
    """Reading Linux CPU counters without double-counting guest time."""
    with open("/proc/stat", encoding="utf-8") as source:
        counters = [int(value) for value in source.readline().split()[1:9]]

    total = sum(counters)
    idle = counters[3] + counters[4]
    return total, idle


@app.get("/api/metrics")
def metrics():
    """Measuring VM resources for the dashboard."""
    import shutil
    import time
    from datetime import datetime, timezone

    try:
        # Sampling CPU activity over a short interval.
        total_before, idle_before = read_cpu_counters()
        time.sleep(0.25)
        total_after, idle_after = read_cpu_counters()

        elapsed = total_after - total_before
        if elapsed <= 0:
            raise ValueError("CPU sampling interval produced no counters.")

        cpu = 100 * (
            elapsed - (idle_after - idle_before)
        ) / elapsed

        # Reading total and available memory in Linux-reported kB.
        memory = {}
        with open("/proc/meminfo", encoding="utf-8") as source:
            for line in source:
                name, value = line.split(":", 1)
                memory[name] = int(value.split()[0])

        memory_percent = 100 * (
            memory["MemTotal"] - memory["MemAvailable"]
        ) / memory["MemTotal"]

        # Measuring the root filesystem rather than the repository folder.
        disk = shutil.disk_usage("/")
        disk_percent = 100 * disk.used / disk.total

        # Reading time since the VM booted, not application process uptime.
        with open("/proc/uptime", encoding="utf-8") as source:
            uptime_seconds = int(float(source.read().split()[0]))

        response = app.json.response({
            "cpu_percent": round(max(0, min(cpu, 100)), 1),
            "memory_percent": round(memory_percent, 1),
            "disk_percent": round(disk_percent, 1),
            "uptime_seconds": uptime_seconds,
            "sampled_at": datetime.now(timezone.utc).isoformat(),
        })

    except (OSError, ValueError, KeyError, ZeroDivisionError):
        app.logger.exception("Unable to collect dashboard metrics")
        response = app.json.response({
            "error": "Server measurements are temporarily unavailable."
        })
        response.status_code = 503

    # Preventing browsers and proxies from serving old measurements.
    response.headers["Cache-Control"] = "no-store"
    return response
