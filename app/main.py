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
<title>{{ title }} | Server overview</title>
<style>
:root {
    color-scheme: dark;
    font-family: system-ui, sans-serif;
    background: #14101e;
    color: #f3efff;
}
* { box-sizing: border-box; }
body { margin: 0; }
main { max-width: 1120px; margin: auto; padding: 48px 24px; }
header, .heading, .status-row, footer {
    display: flex; justify-content: space-between;
    align-items: center; gap: 20px;
}
.brand { font-size: 18px; font-weight: 700; }
.tag, .eyebrow { font-size: 12px; letter-spacing: .1em; text-transform: uppercase; }
.tag { border: 1px solid #554368; border-radius: 30px; padding: 8px 12px; }
.heading { margin: 64px 0 28px; align-items: flex-end; }
.eyebrow { color: #c4a5ff; }
h1 { font-size: clamp(30px, 5vw, 48px); margin: 10px 0; letter-spacing: -.04em; }
.subtitle, .muted { color: #b9adc9; line-height: 1.6; }
.subtitle { max-width: 590px; margin-bottom: 0; }
.refresh {
    background: #d0b3ff; color: #211333; border: 0;
    border-radius: 9px; padding: 12px 18px;
    font: inherit; font-weight: 650; cursor: pointer;
}
.refresh:disabled { opacity: .55; cursor: wait; }
.refresh:focus-visible { outline: 3px solid white; outline-offset: 4px; }
.status-row {
    padding: 18px 20px; background: #241932;
    border: 1px solid #594172; border-radius: 12px;
}
.status { font-weight: 600; }
.status[data-state="ok"] { color: #d0b3ff; }
.status[data-state="error"] { color: #ffbd9c; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 22px 0; }
.card { background: #21182d; border: 1px solid #443352; border-radius: 14px; padding: 24px; }
.card h2 { font-size: 14px; color: #c8bbd9; margin: 0 0 26px; font-weight: 500; }
.value { font-size: 38px; font-weight: 650; letter-spacing: -.04em; margin-bottom: 18px; }
.unit { font-size: 20px; color: #b9adc9; }
progress { width: 100%; height: 7px; accent-color: #d0b3ff; border: 0; }
progress::-webkit-progress-bar { background: #493759; border-radius: 6px; }
progress::-webkit-progress-value { background: #d0b3ff; border-radius: 6px; }
progress::-moz-progress-bar { background: #d0b3ff; border-radius: 6px; }
.card p { font-size: 12px; color: #b9adc9; line-height: 1.5; margin-bottom: 0; }
#uptime { font-size: 28px; min-height: 46px; }
.note { padding: 20px 0; font-size: 14px; line-height: 1.7; color: #b9adc9; }
footer { margin-top: 40px; border-top: 1px solid #443352; padding-top: 22px; font-size: 12px; color: #b9adc9; }
a { color: #d0b3ff; text-underline-offset: 3px; }
@media (max-width: 900px) { .grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 540px) {
    main { padding: 28px 18px; }
    .heading { margin-top: 40px; }
    .heading, .status-row, footer { align-items: flex-start; flex-direction: column; }
    .grid { grid-template-columns: 1fr; }
    .card h2 { margin-bottom: 16px; }
}
</style>
</head>
<body>
<main>
<header>
    <div class="brand">{{ title }}</div>
    <span class="tag">{{ environment }}</span>
</header>

<section class="heading">
    <div>
        <div class="eyebrow">Infrastructure dashboard</div>
        <h1>Server overview</h1>
        <p class="subtitle">Live resource measurements from the Ubuntu VM
        running the Practice Ready deployment demo.</p>
    </div>
    <button class="refresh" id="refresh" type="button">Refresh now</button>
</section>

<div class="status-row">
    <span class="status" id="health" role="status">Checking application...</span>
    <span class="muted" id="updated">Waiting for server measurements</span>
</div>

<section class="grid" aria-label="Server resource measurements">
    <article class="card">
        <h2>CPU usage</h2>
        <div class="value"><span id="cpu">—</span><span class="unit"> %</span></div>
        <progress id="cpu-bar" max="100" aria-label="CPU usage"></progress>
        <p>Activity sampled over 0.25 seconds.</p>
    </article>
    <article class="card">
        <h2>Memory usage</h2>
        <div class="value"><span id="memory">—</span><span class="unit"> %</span></div>
        <progress id="memory-bar" max="100" aria-label="Memory usage"></progress>
        <p>Calculated using available memory.</p>
    </article>
    <article class="card">
        <h2>Disk usage</h2>
        <div class="value"><span id="disk">—</span><span class="unit"> %</span></div>
        <progress id="disk-bar" max="100" aria-label="Disk usage"></progress>
        <p>Used space on the root filesystem.</p>
    </article>
    <article class="card">
        <h2>VM uptime</h2>
        <div class="value" id="uptime">—</div>
        <p>Time since Ubuntu last booted.</p>
    </article>
</section>

<div class="note">
    <div id="metrics-note" role="status">Loading measurements...</div>
    <div>Refreshes every 5 seconds. Scheduled Bash monitoring logs separately
    every minute. Application health checks HTTP responsiveness.</div>
</div>

<footer>
    <span>Asmi Battoo · DevOps 1 · STDE202</span>
    <span><a href="/health">Health endpoint</a> ·
    <a href="/api/metrics">Metrics JSON</a></span>
</footer>
</main>

<script>
const byId = id => document.getElementById(id);
let inFlight = false;

async function getJSON(url) {
    const response = await fetch(url, {
        cache: "no-store",
        signal: AbortSignal.timeout(4000)
    });
    if (!response.ok) throw new Error("HTTP " + response.status);
    return response.json();
}

function formatUptime(seconds) {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return days + "d " + hours + "h " + minutes + "m";
}

async function refresh() {
    if (inFlight) return;
    inFlight = true;
    byId("refresh").disabled = true;

    try {
        const [health, metrics] = await Promise.allSettled([
            getJSON("/health"),
            getJSON("/api/metrics")
        ]);

        const healthy = health.status === "fulfilled" &&
                        health.value.status === "ok";
        byId("health").textContent = healthy
            ? "Application responding"
            : "Application health check failed";
        byId("health").dataset.state = healthy ? "ok" : "error";

        try {
            if (metrics.status !== "fulfilled") throw new Error("Unavailable");
            const data = metrics.value;

            for (const name of ["cpu", "memory", "disk"]) {
                const value = data[name + "_percent"];
                if (!Number.isFinite(value) || value < 0 || value > 100) {
                    throw new Error("Invalid measurement");
                }
            }
            const sampled = new Date(data.sampled_at);
            if (!Number.isFinite(data.uptime_seconds) ||
                data.uptime_seconds < 0 || Number.isNaN(sampled.getTime())) {
                throw new Error("Invalid sample");
            }

            for (const name of ["cpu", "memory", "disk"]) {
                const value = data[name + "_percent"];
                byId(name).textContent = value.toFixed(1);
                byId(name + "-bar").value = value;
            }
            byId("uptime").textContent = formatUptime(data.uptime_seconds);
            byId("updated").textContent = "Updated " + sampled.toLocaleTimeString();
            byId("metrics-note").textContent = "Measurements received from the VM.";
        } catch (error) {
            for (const name of ["cpu", "memory", "disk"]) {
                byId(name).textContent = "—";
                byId(name + "-bar").removeAttribute("value");
            }
            byId("uptime").textContent = "—";
            byId("updated").textContent = "Current measurements unavailable";
            byId("metrics-note").textContent =
                "Unable to refresh measurements. Retrying automatically.";
        }
    } finally {
        inFlight = false;
        byId("refresh").disabled = false;
    }
}

byId("refresh").addEventListener("click", refresh);
refresh();
setInterval(refresh, 5000);
</script>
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
