#!/bin/sh
# Trading Lab ops layout: research scheduler (foreground) + dashboard + health + optional worker.
# LIVE_TRADING_ENABLED must stay false (enforced in run.sh).
set -eu

_dashboard_supervisor() {
  host="${DASHBOARD_HOST:-}"
  if [ -z "$host" ]; then
    if [ "$(printf '%s' "${DASHBOARD_ALLOW_REMOTE:-false}" | tr '[:upper:]' '[:lower:]')" = "true" ]; then
      host="0.0.0.0"
    else
      host="127.0.0.1"
    fi
  fi
  port="${DASHBOARD_PORT:-8765}"
  root="${DASHBOARD_ROOT:-/app/reports}"
  while true; do
    echo "v4-ops: starting read-only dashboard on ${host}:${port}" >&2
    /app/scripts/run.sh v4-dashboard --root "$root" --host "$host" --port "$port" || true
    echo "v4-ops: dashboard stopped; restarting in 3s" >&2
    sleep 3
  done
}

_health_supervisor() {
  interval="${PLATFORM_HEALTH_INTERVAL_SEC:-60}"
  root="${DASHBOARD_ROOT:-/app/reports}"
  while true; do
    echo "v4-ops: platform-health probe (interval ${interval}s)" >&2
    PYTHONPATH=/app/src python3 /app/src/platform_health.py --root "$root" || true
    /app/scripts/run.sh paper-audit --output "${root}/paper/paper-audit.json" || true
    sleep "${interval}"
  done
}

_c2_active_feed_supervisor() {
  interval="${C2_ACTIVE_FEED_INTERVAL_SEC:-120}"
  while true; do
    echo "v4-ops: c2-active-feed (interval ${interval}s)" >&2
    /app/scripts/run.sh c2-active-feed || true
    sleep "${interval}"
  done
}

_timesfm_scan_supervisor() {
  interval="${TIMESFM_SCAN_INTERVAL_SEC:-900}"
  root="${DASHBOARD_ROOT:-/app/reports}"
  while true; do
    echo "v4-ops: timesfm-scan (interval ${interval}s)" >&2
    /app/scripts/run.sh timesfm-scan --root "$root" || true
    sleep "${interval}"
  done
}

_day_radar_interval_sec() {
  local raw="${DAY_RADAR_INTERVAL_SEC:-900}"
  if [ -z "$raw" ] || ! printf '%s' "$raw" | grep -Eq '^[0-9]+$' || [ "$raw" -eq 0 ]; then
    printf '%s\n' 900
  else
    printf '%s\n' "$raw"
  fi
}

_day_radar_supervisor() {
  root="${DASHBOARD_ROOT:-/app/reports}"
  while true; do
    interval="$(_day_radar_interval_sec)"
    echo "v4-ops: day-radar (interval ${interval}s)" >&2
    /app/scripts/run.sh day-radar --output "${root}/day/latest.json" || true
    echo "v4-ops: native-strategies scan (interval ${interval}s)" >&2
    /app/scripts/run.sh native-strategies --root "${root}" || true
    sleep "${interval}"
  done
}

_tv_worker_supervisor() {
  interval="${TV_WORKER_INTERVAL_SEC:-30}"
  while true; do
    echo "v4-ops: c2-demo-ingest --submit (interval ${interval}s)" >&2
    /app/scripts/run.sh c2-demo-ingest --submit || true
    echo "v4-ops: timesfm-enqueue --submit (interval ${interval}s)" >&2
    /app/scripts/run.sh timesfm-enqueue --submit || true
    root="${DASHBOARD_ROOT:-/app/reports}"
    echo "v4-ops: native-strategies --submit (interval ${interval}s)" >&2
    /app/scripts/run.sh native-strategies --root "${root}" --submit || true
    echo "v4-ops: tv-worker --once (interval ${interval}s)" >&2
    /app/scripts/run.sh tv-worker --once || true
    sleep "${interval}"
  done
}

_evolution_daily_supervisor() {
  interval="${EVOLUTION_DAILY_INTERVAL_SEC:-86400}"
  while true; do
    echo "v4-ops: evolution-daily (interval ${interval}s)" >&2
    /app/scripts/run.sh evolution-daily || true
    sleep "${interval}"
  done
}

if [ "$(printf '%s' "${DASHBOARD_AUTOSTART:-true}" | tr '[:upper:]' '[:lower:]')" != "false" ]; then
  _dashboard_supervisor &
fi

if [ "$(printf '%s' "${PLATFORM_HEALTH_AUTOSTART:-true}" | tr '[:upper:]' '[:lower:]')" != "false" ]; then
  _health_supervisor &
fi

if [ "$(printf '%s' "${C2_ACTIVE_FEED_AUTOSTART:-true}" | tr '[:upper:]' '[:lower:]')" != "false" ]; then
  _c2_active_feed_supervisor &
fi

_timesfm_enabled() {
  case "$(printf '%s' "${TIMESFM_ENABLED:-}" | tr '[:upper:]' '[:lower:]')" in
    1|true|yes) return 0 ;;
    *) return 1 ;;
  esac
}

if _timesfm_enabled; then
  _timesfm_scan_supervisor &
fi

if [ "$(printf '%s' "${DAY_RADAR_AUTOSTART:-true}" | tr '[:upper:]' '[:lower:]')" != "false" ]; then
  _day_radar_supervisor &
fi

if [ "$(printf '%s' "${TV_WORKER_AUTOSTART:-true}" | tr '[:upper:]' '[:lower:]')" != "false" ]; then
  _tv_worker_supervisor &
fi

if [ "$(printf '%s' "${EVOLUTION_DAILY_AUTOSTART:-true}" | tr '[:upper:]' '[:lower:]')" != "false" ]; then
  _evolution_daily_supervisor &
fi

exec /app/scripts/run.sh v4-scheduler "$@"