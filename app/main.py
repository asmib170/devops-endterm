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
