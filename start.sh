#!/bin/bash
# Launch sysmon panel in background (non-blocking).
export DISPLAY="${DISPLAY:-:0}"
DIR="$HOME/.config/sysmon-panel"
PIDFILE="$DIR/sysmon.pid"
LOG="$DIR/sysmon.log"

python3 "$DIR/init_config.py"

if [[ -f "$PIDFILE" ]]; then
    old_pid=$(cat "$PIDFILE")
    if kill -0 "$old_pid" 2>/dev/null; then
        kill "$old_pid" 2>/dev/null
        sleep 0.5
    fi
fi

nohup python3 "$DIR/sysmon.py" >>"$LOG" 2>&1 &
echo $! >"$PIDFILE"
echo "sysmon started pid=$(cat "$PIDFILE")"
