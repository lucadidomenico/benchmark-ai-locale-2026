#!/bin/bash
# Usage: check.sh <app_dir> [port]  -> prints JSON result
APP_SRC="$(cd "$1" && pwd)"
PORT="${2:-3917}"
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d /tmp/p3check.XXXXXX)"
rsync -a --exclude data --exclude .git "$APP_SRC"/ "$WORK"/
LOG="$WORK/.server.log"

start_server() {
  ( cd "$WORK" && PORT=$PORT nohup ./start.sh >>"$LOG" 2>&1 & echo $! > "$WORK/.pid" )
  for i in $(seq 1 180); do
    curl -s -o /dev/null "http://127.0.0.1:$PORT/" && return 0
    sleep 1
  done
  return 1
}
stop_server() {
  [ -f "$WORK/.pid" ] && pkill -P "$(cat "$WORK/.pid")" 2>/dev/null; [ -f "$WORK/.pid" ] && kill "$(cat "$WORK/.pid")" 2>/dev/null
  lsof -ti tcp:$PORT 2>/dev/null | xargs kill 2>/dev/null
  sleep 1
}

stop_server
if [ ! -x "$WORK/start.sh" ]; then chmod +x "$WORK/start.sh" 2>/dev/null; fi
if [ ! -f "$WORK/start.sh" ]; then
  echo '{"avvio": false, "motivo": "start.sh assente", "superati": 0, "totali": 17, "punteggio": "0/17"}'
  exit 0
fi
if ! start_server; then
  python3 -c "import json,sys;print(json.dumps({'avvio':False,'motivo':'server non risponde entro 180s','log':open(sys.argv[1]).read()[-1500:],'superati':0,'totali':17,'punteggio':'0/17'},ensure_ascii=False))" "$LOG"
  stop_server; exit 0
fi
cat > "$WORK/.restart.sh" <<EOF
lsof -ti tcp:$PORT 2>/dev/null | xargs kill 2>/dev/null; sleep 2
cd "$WORK" && PORT=$PORT nohup ./start.sh >>"$LOG" 2>&1 & echo \$! > "$WORK/.pid"
for i in \$(seq 1 60); do curl -s -o /dev/null "http://127.0.0.1:$PORT/" && exit 0; sleep 1; done
EOF
python3 "$HERE/tests.py" "http://127.0.0.1:$PORT" "$WORK" "$WORK/.restart.sh" > "$WORK/.result.json"
stop_server
python3 - "$WORK/.result.json" <<'EOF'
import json,sys
d=json.load(open(sys.argv[1])); d["avvio"]=True; print(json.dumps(d,indent=2,ensure_ascii=False))
EOF
rm -rf "$WORK"
