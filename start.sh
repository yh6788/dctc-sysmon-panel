#!/bin/bash
# Launch sysmon panel in background (non-blocking).
export DISPLAY="${DISPLAY:-:0}"
DIR="$HOME/.config/sysmon-panel"
PIDFILE="$DIR/sysmon.pid"
LOG="$DIR/sysmon.log"
# 须用系统 Python（python3-gi）；勿用 netfiles .venv 的 python3
PY="${SYSMON_PYTHON:-/usr/bin/python3}"

"$PY" "$DIR/init_config.py"

if [[ -f "$PIDFILE" ]]; then
    old_pid=$(cat "$PIDFILE")
    if kill -0 "$old_pid" 2>/dev/null; then
        kill "$old_pid" 2>/dev/null
        sleep 0.5
    fi
fi

nohup "$PY" "$DIR/sysmon.py" >>"$LOG" 2>&1 &
echo $! >"$PIDFILE"
echo "sysmon started pid=$(cat "$PIDFILE")"
