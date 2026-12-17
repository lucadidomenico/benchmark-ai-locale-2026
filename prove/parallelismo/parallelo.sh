#!/bin/bash
# Usage: prove/parallelismo/parallelo.sh <local|cloud> <1|2>
# local: Claude Code on Ollama (qwen3.5:9b on localhost:11434); cloud: Claude Code on claude-opus-5-5.
# 1 = writer only, 2 = writer + checker running at the same time on the same folder.
QUI="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$QUI/../.." && pwd)"
MODE="$1"; K="$2"
R="$REPO/esecuzioni/parallelismo/$MODE-$K"; d="$R/lavoro"
rm -rf "$R"; mkdir -p "$d"
printf 'cliente;importo\nRossi;120.50\nBianchi;89.90\nVerdi;310.00\nNeri;45.25\n' > "$d/ordini.csv"
[ "$(uname)" = Darwin ] && { "$QUI/memlog.sh" "$R/mem.csv" & M=$!; }
T0=$(python3 -c 'import time;print(time.time())')
PIDS=""
for i in $(seq 1 "$K"); do
  if [ "$i" = 1 ]; then RUOLO=scrittore; else RUOLO=controllore; fi
  (
    cd "$d"
    S=$(python3 -c 'import time;print(time.time())')
    ARGS=(-p "$(cat "$QUI/$RUOLO.txt")" --output-format stream-json --verbose --dangerously-skip-permissions --setting-sources project,local --strict-mcp-config)
    if [ "$MODE" = local ]; then
      env ANTHROPIC_BASE_URL=http://localhost:11434 ANTHROPIC_AUTH_TOKEN=ollama ANTHROPIC_API_KEY="" ANTHROPIC_DEFAULT_HAIKU_MODEL=qwen3.5:9b CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
        timeout 900 claude "${ARGS[@]}" --model qwen3.5:9b < /dev/null > "$R/$RUOLO.jsonl" 2>&1
    else
      timeout 900 claude "${ARGS[@]}" --model claude-opus-5-5 < /dev/null > "$R/$RUOLO.jsonl" 2>&1
    fi
    RC=$?
    E=$(python3 -c 'import time;print(time.time())')
    echo "$RUOLO rc=$RC durata=$(python3 -c "print(round($E-$S,1))")s" >> "$R/tempi.txt"
  ) & PIDS="$PIDS $!"
done
wait $PIDS
T1=$(python3 -c 'import time;print(time.time())')
[ -n "${M:-}" ] && kill "$M"
echo "TOTALE $MODE $K agenti: $(python3 -c "print(round($T1-$T0,1))")s" >> "$R/tempi.txt"
cat "$R/tempi.txt"
python3 "$QUI/verifica_csv.py" "$d" "$K"
