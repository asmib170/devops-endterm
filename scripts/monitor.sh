#!/usr/bin/env bash
# Checking server resources and application availability.
set -Eeuo pipefail
export LC_ALL=C

HEALTH_URL="${HEALTH_URL:-http://127.0.0.1/health}"
LOG_FILE="${LOG_FILE:-./monitor.log}"
DISK_THRESHOLD="${DISK_THRESHOLD:-85}"
MEM_THRESHOLD="${MEM_THRESHOLD:-85}"
CPU_THRESHOLD="${CPU_THRESHOLD:-90}"
result=0

# Rejecting invalid percentage thresholds before collecting metrics.
for name in DISK_THRESHOLD MEM_THRESHOLD CPU_THRESHOLD; do
    value="${!name}"
    if [[ ! "$value" =~ ^[0-9]{1,3}$ ]]; then
        echo "Invalid threshold: $name must be an integer from 0 to 100." >&2
        exit 2
    fi
    if (( 10#$value > 100 )); then
        echo "Invalid threshold: $name must be from 0 to 100." >&2
        exit 2
    fi
    printf -v "$name" '%d' "$((10#$value))"
done

# Checking required commands before starting.
for command in awk df curl date sleep tee; do
    command -v "$command" >/dev/null || {
        echo "Required command missing: $command" >&2
        exit 2
    }
done

# Confirming that the log destination is writable.
touch "$LOG_FILE" || {
    echo "Cannot write log: $LOG_FILE" >&2
    exit 2
}

log() {
    printf '%s %s\n' "$(date --iso-8601=seconds)" "$*" |
        tee -a "$LOG_FILE"
}

trap 'echo "Monitoring failed unexpectedly at line $LINENO." >&2' ERR

# Reading cumulative CPU counters, excluding duplicated guest counters.
read_cpu() {
    awk '/^cpu / {
        total = 0
        for (i = 2; i <= 9; i++) total += $i
        print total, $5 + $6
        exit
    }' /proc/stat
}

# Measuring CPU busy time over a one-second interval.
read -r total_before idle_before < <(read_cpu)
sleep 1
read -r total_after idle_after < <(read_cpu)
cpu=$(awk -v t="$((total_after-total_before))" \
          -v idle="$((idle_after-idle_before))" \
          'BEGIN {
              if (t <= 0) exit 1
              printf "%.0f", 100 * (t-idle) / t
          }')

# Calculating root filesystem use and memory use excluding available memory.
disk=$(df -P / | awk 'NR == 2 {gsub(/%/, "", $5); print $5}')
memory=$(awk '
    /^MemTotal:/ {total=$2}
    /^MemAvailable:/ {available=$2}
    END {
        if (total <= 0) exit 1
        printf "%.0f", 100 * (total-available) / total
    }' /proc/meminfo)

check_metric() {
    local name="$1" value="$2" threshold="$3"
    if (( value >= threshold )); then
        log "WARN $name=${value}% threshold=${threshold}%"
        result=1
    else
        log "OK $name=${value}% threshold=${threshold}%"
    fi
}

check_metric disk "$disk" "$DISK_THRESHOLD"
check_metric memory "$memory" "$MEM_THRESHOLD"
check_metric cpu "$cpu" "$CPU_THRESHOLD"

# Checking nginx and the upstream app together, without following redirects.
if http_code=$(curl --silent --show-error --connect-timeout 3 \
    --max-time 5 --output /dev/null --write-out '%{http_code}' "$HEALTH_URL"); then
    if [[ "$http_code" == "200" ]]; then
        log "OK health HTTP=$http_code url=$HEALTH_URL"
    else
        log "WARN health HTTP=$http_code url=$HEALTH_URL"
        result=1
    fi
else
    log "WARN health request failed url=$HEALTH_URL"
    result=1
fi

log "SUMMARY exit_code=$result"
exit "$result"
