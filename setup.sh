#!/usr/bin/env bash
# Reproducing the Practice Ready deployment on Ubuntu 24.04.
set -Eeuo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
export LC_ALL=C
unset PYTHONPATH PYTHONHOME

log() {
    printf '%s %s\n' "$(date --iso-8601=seconds)" "$*"
}

trap 'echo "Setup failed at line $LINENO. Inspect the error before retrying." >&2' ERR

# Checking execution privileges and the administrator argument.
if (( EUID != 0 )); then
    echo "Run with sudo: sudo ./setup.sh ADMIN_USERNAME" >&2
    exit 2
fi
if (( $# != 1 )) || [[ "$1" == "root" ]]; then
    echo "Provide one existing non-root administrator username." >&2
    exit 2
fi
admin_user="$1"

# Checking the supported operating system.
source /etc/os-release
if [[ "$ID" != "ubuntu" || "$VERSION_ID" != "24.04" ]]; then
    echo "This setup supports Ubuntu 24.04." >&2
    exit 2
fi

# Locating repository files independently of the caller's directory.
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$project_dir"

for file in app/main.py requirements.txt scripts/monitor.sh \
    configs/app.env.example configs/monitor.env.example \
    configs/practice-ready.service configs/practice-ready.nginx \
    configs/00-devops-hardening.conf \
    configs/practice-ready-monitor.service \
    configs/practice-ready-monitor.timer; do
    [[ -f "$file" ]] || {
        echo "Required repository file missing: $file" >&2
        exit 2
    }
done

# Requiring an existing login account and an installed public key.
admin_record="$(getent passwd "$admin_user")" || {
    echo "Administrator account does not exist." >&2
    exit 2
}
admin_home="$(cut -d: -f6 <<< "$admin_record")"
admin_shell="$(cut -d: -f7 <<< "$admin_record")"
case "$admin_shell" in
    */nologin|*/false)
        echo "Administrator must have a login shell." >&2
        exit 2
        ;;
esac
authorized_keys="$admin_home/.ssh/authorized_keys"
[[ -s "$authorized_keys" ]] || {
    echo "Install and test the administrator's SSH key before setup." >&2
    exit 2
}
ssh-keygen -l -f "$authorized_keys" >/dev/null || {
    echo "No valid public key found in authorized_keys." >&2
    exit 2
}

log "Installing required packages"
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3-venv python3-pip nginx curl dnsutils ufw openssh-server git

# Creating the restricted application account only if absent.
if ! getent passwd practice-ready >/dev/null; then
    useradd --system --user-group --home-dir /opt/practice-ready \
        --shell /usr/sbin/nologin practice-ready
fi
if [[ "$(getent passwd practice-ready | cut -d: -f7)" != "/usr/sbin/nologin" ]]; then
    echo "Existing practice-ready account has an unexpected login shell." >&2
    exit 2
fi

log "Installing application files and isolated dependencies"
install -d -o root -g practice-ready -m 0750 \
    /opt/practice-ready /opt/practice-ready/app /etc/practice-ready
install -o root -g practice-ready -m 0640 \
    app/main.py /opt/practice-ready/app/main.py
install -o root -g practice-ready -m 0640 \
    requirements.txt /opt/practice-ready/requirements.txt
/usr/bin/python3 -m venv /opt/practice-ready/.venv
/opt/practice-ready/.venv/bin/python -m pip install \
    -r /opt/practice-ready/requirements.txt
/opt/practice-ready/.venv/bin/python -m pip check

# Preserving deployment settings when the script is rerun.
for name in app monitor; do
    if [[ ! -e "/etc/practice-ready/$name.env" ]]; then
        install -o root -g practice-ready -m 0640 \
            "configs/$name.env.example" "/etc/practice-ready/$name.env"
    fi
done

log "Installing service, proxy, and monitoring configuration"
for unit in practice-ready.service practice-ready-monitor.service \
    practice-ready-monitor.timer; do
    install -o root -g root -m 0644 "configs/$unit" "/etc/systemd/system/$unit"
done
install -o root -g root -m 0755 \
    scripts/monitor.sh /usr/local/bin/practice-ready-monitor
install -o root -g root -m 0644 \
    configs/practice-ready.nginx /etc/nginx/sites-available/practice-ready
ln -sfn /etc/nginx/sites-available/practice-ready \
    /etc/nginx/sites-enabled/practice-ready
rm -f /etc/nginx/sites-enabled/default

# Validating configuration before restarting the deployment.
nginx -t
systemd-analyze verify /etc/systemd/system/practice-ready.service \
    /etc/systemd/system/practice-ready-monitor.service \
    /etc/systemd/system/practice-ready-monitor.timer
systemctl daemon-reload
systemctl enable --now practice-ready.service nginx.service
systemctl restart practice-ready.service
systemctl reload nginx.service

# Allowing time for the application to finish starting.
healthy=0
for attempt in {1..10}; do
    if curl --fail --silent --show-error --max-time 3 \
        http://127.0.0.1/health >/dev/null; then
        healthy=1
        break
    fi
    log "Waiting for application startup: attempt $attempt of 10"
    sleep 1
done
(( healthy == 1 )) || {
    echo "Application health check failed after startup." >&2
    exit 1
}

log "Applying SSH hardening"
install -o root -g root -m 0644 configs/00-devops-hardening.conf \
    /etc/ssh/sshd_config.d/00-devops-hardening.conf
/usr/sbin/sshd -t

# Confirming effective settings rather than assuming file precedence.
effective_ssh="$(/usr/sbin/sshd -T)"
for setting in "pubkeyauthentication yes" "passwordauthentication no" \
    "kbdinteractiveauthentication no" "permitrootlogin no"; do
    if ! grep -qx "$setting" <<< "$effective_ssh"; then
        echo "Unexpected effective SSH setting: $setting" >&2
        exit 1
    fi
done
systemctl enable --now ssh.service
systemctl reload ssh.service

log "Configuring firewall"
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp comment 'SSH administration'
ufw allow 80/tcp comment 'HTTP reverse proxy'
ufw allow 443/tcp comment 'HTTPS'
ufw --force enable

log "Starting scheduled monitoring"
systemctl enable --now practice-ready-monitor.timer
systemctl start practice-ready-monitor.service

log "Setup complete"
curl --fail --show-error --max-time 5 -i http://127.0.0.1/health
ufw status verbose
systemctl list-timers --all practice-ready-monitor.timer --no-pager -l
