# Practice Ready — DevOps Deployment Demo

**Author:** Asmi Battoo
**Course:** DevOps 1 — STDE202
**Platform:** Ubuntu 24.04 LTS on VirtualBox

## Purpose

Deploy and operate a small Flask application using a dedicated service
account, systemd, nginx, SSH key authentication, a firewall, and automated
monitoring.

The application is a demonstration inspired by my Practice Ready project.
This repository contains the Flask deployment demo and its infrastructure.

## Architecture

```mermaid
flowchart TD
    W["Windows client"] -->|"HTTP: 127.0.0.1:8080"| V["VirtualBox NAT forwarding"]
    V -->|"Guest port 80"| N["nginx reverse proxy"]
    N -->|"127.0.0.1:8000"| G["Gunicorn and Flask"]
    S["systemd"] -->|"Runs as practice-ready"| G
    T["systemd timer"] -->|"Every minute"| M["Monitoring script"]
    M -->|"GET /health"| N
    M --> L["Timestamped log"]
```

Windows SSH port 2222 forwards to guest port 22.
The host-side forwarding rules bind to 127.0.0.1.
Gunicorn listens only on the guest loopback address.

## Repository layout

| Path | Purpose |
|---|---|
| app/main.py | Landing page and /health endpoint |
| requirements.txt | Pinned Python dependencies |
| setup.sh | Server installation and configuration |
| scripts/monitor.sh | Resource and HTTP monitoring |
| configs/ | nginx, systemd, SSH, and example environment files |
| docs/ | Troubleshooting and merge-conflict explanations |

## Prerequisites

- Ubuntu 24.04 VM with internet access and systemd.
- An existing non-root administrator account with sudo access.
- OpenSSH server installed and reachable.
- The administrator's public SSH key installed in ~/.ssh/authorized_keys.
- Successful key login tested before running setup.
- Git installed and access to this GitHub repository.

Keep private keys and credentials outside the repository.

## Reproduce the deployment

On a fresh VM, prepare and test SSH key login first. Then clone:

```bash
git clone https://github.com/asmib170/devops-endterm.git
cd devops-endterm
```

A private repository requires GitHub authentication or collaborator access.
Alternatively, clone using an SSH identity authorised for the repository.

Run setup, replacing ADMIN_USERNAME with the actual VM administrator:

```bash
sudo ./setup.sh ADMIN_USERNAME
```

The script installs packages, creates the service account, deploys code,
installs dependencies, configures nginx and systemd, hardens SSH,
enables UFW, and starts scheduled monitoring.

It checks for an installed public key but cannot prove that the client
holds its matching private key. Test key login before running setup.

The script manages this demonstration server's default nginx site.
Use a dedicated VM rather than a server hosting unrelated applications.

### VirtualBox access from Windows

Configure Adapter 1 as NAT and add these forwarding rules:

| Name | Protocol | Host IP | Host port | Guest IP | Guest port |
|---|---|---|---|---|---|
| SSH | TCP | 127.0.0.1 | 2222 | blank | 22 |
| HTTP | TCP | 127.0.0.1 | 8080 | blank | 80 |

VirtualBox forwarding is host configuration and is not created by setup.sh.

Open http://127.0.0.1:8080 in Windows, or http://127.0.0.1 inside Ubuntu.

## Configuration and permissions

| Location | Purpose |
|---|---|
| /opt/practice-ready | Root-owned deployed code and Python environment |
| /etc/practice-ready/app.env | Application environment settings |
| /etc/practice-ready/monitor.env | Health URL, thresholds, and log path |
| /var/log/practice-ready/monitor.log | Monitoring history |
| /var/log/nginx/practice-ready.error.log | Reverse-proxy errors |

The practice-ready account uses /usr/sbin/nologin.
Application directories use root:practice-ready ownership and mode 0750.
Application source and environment files use mode 0640.
The service can read its code but cannot modify it.

systemd runs Gunicorn with two workers and restarts unexpected failures.
An intentional systemctl stop does not trigger Restart=on-failure.
Filesystem protection stays enabled; the unused Gunicorn control socket
is disabled.

Edit application settings with:

```bash
sudoedit /etc/practice-ready/app.env
sudo systemctl restart practice-ready
```

Existing app.env and monitor.env files are preserved on setup reruns.

## Security and networking

SSH permits public-key authentication and disables password,
keyboard-interactive, and direct root login.

UFW denies incoming connections by default and allows TCP 22, 80, and 443.
Outgoing traffic is allowed. Existing firewall rules are preserved;
inspect them when using a VM with previous configuration.

Port 443 is permitted, but TLS certificates and an HTTPS listener are
not configured. This demonstration currently serves HTTP.

## Verify the deployment

Inside Ubuntu:

```bash
sudo nginx -t
systemctl is-active practice-ready nginx
curl --fail -i http://127.0.0.1/health
sudo ss -ltnp '( sport = :80 or sport = :8000 )'
sudo ufw status verbose
sudo /usr/sbin/sshd -T
systemctl list-timers --all practice-ready-monitor.timer --no-pager -l
sudo tail -n 10 /var/log/practice-ready/monitor.log
```

From Windows PowerShell:

```powershell
curl.exe -i --max-time 5 http://127.0.0.1:8080/health
ssh -i "$env:USERPROFILE\.ssh\devops_vm" -o IdentitiesOnly=yes -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no -p 2222 asmi-battoo@127.0.0.1 "whoami; hostname"
```

Use the actual username and client key path for another VM.

## Monitoring

The script checks root filesystem usage, memory usage, CPU busy time
over one second, and HTTP status 200 from /health through nginx.

Default warning thresholds are disk 85%, memory 85%, and CPU 90%.
Memory usage uses MemAvailable. CPU idle time includes I/O wait.
The endpoint checks HTTP responsiveness; it does not verify a database
or external dependencies.

| Exit code | Meaning |
|---|---|
| 0 | All checks passed |
| 1 | Resource threshold reached or health check failed |
| 2 | Invalid threshold or missing prerequisite |

The timer runs approximately every minute while the VM is running.
The oneshot service normally becomes inactive after finishing.
Exit code 1 is accepted as a completed monitoring run by systemd;
the warning remains in the log.

Manual checks:

```bash
./scripts/monitor.sh
DISK_THRESHOLD=0 ./scripts/monitor.sh
CPU_THRESHOLD=invalid ./scripts/monitor.sh
```

Run echo $? immediately after each command to inspect its exit code.
Manual runs default to ./monitor.log, which Git ignores.

Logs are timestamped and append to a file. Log rotation and external
alert delivery are possible future improvements.

## Troubleshooting and Git workflow

- [Python environment issue](docs/python-environment.md)
- [Controlled service failure and recovery](docs/service-troubleshooting.md)
- [Planned merge conflict](docs/merge-conflict.md)
- [PR #1: Web application](https://github.com/asmib170/devops-endterm/pull/1)
- [PR #2: Server deployment](https://github.com/asmib170/devops-endterm/pull/2)

Both feature branches were merged through pull requests using merge commits.
The planned README conflict was resolved on feature/server-deployment
before merging PR #2.

## Verification status and limitations

The application, nginx proxy, service ownership, SSH authentication,
firewall, network checks, monitoring, deliberate failure recovery,
and setup reapplication were verified on the project VM.

Both shell scripts passed ShellCheck. Setup returned exit code 0 on
the existing VM, including recovery from a brief startup 502 through
its health-check retry loop.

Fresh-VM verification remains pending.
The service is reachable from the Windows host through loopback-bound
NAT forwarding; it is not a public internet deployment.

## Live server dashboard

The home page displays actual VM CPU, memory, root filesystem usage,
and uptime in a purple dashboard. It requests /api/metrics and /health
every five seconds and supports manual refresh.

Measurements are cleared when requests fail, and the already-loaded page
retries automatically. This behaviour was checked by stopping and
starting the application service.

The dashboard complements the separate Bash monitoring script and
systemd timer; it does not replace their threshold checks or saved logs.

See [dashboard measurement and failure behaviour](docs/live-dashboard.md).

Dashboard evidence:
- docs/evidence/32_live_dashboard.png
- docs/evidence/33_dashboard_failure_state.png
- docs/evidence/34_dashboard_recovered.png
