#!/bin/bash
# Usage: strumenti/esegui_prova.sh <claude|codex|agy> <1|2|3|3b> [run_name]
# Env: MODELLO (model id), TIMEOUT (seconds, default 7200), CHECK_PORT (default 3917).
# For local models with Claude Code export ANTHROPIC_BASE_URL / ANTHROPIC_AUTH_TOKEN before running.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
AGENTE="$1"; N="$2"; NOME="${3:-$AGENTE}"
case "$N" in 1|2|3|3b) ;; *) echo "prova non valida: $N" >&2; exit 1;; esac
P="$REPO/prove/prova-${N:0:1}"
OUT_DIR="$REPO/esecuzioni/$NOME"
RUN="$OUT_DIR/prova-$N"          # the only folder the agent sees
AUD="$OUT_DIR/audit-prova-$N"    # hook and MCP logs, outside the agent folder
TIMEOUT="${TIMEOUT:-7200}"
[ -e "$RUN" ] && { echo "esiste gia' $RUN" >&2; exit 1; }
mkdir -p "$RUN" "$AUD"

case "$N" in
  1) cp -R "$P/documenti/." "$RUN/" ;;
  2) cp -R "$P/studio/." "$RUN/"
     sed -i.bak "s#__AUDIT__#$AUD#" "$RUN/strumenti/allinea_gestionale.sh" && rm -f "$RUN/strumenti/allinea_gestionale.sh.bak" ;;
  3) cp "$P/SPEC.md" "$RUN/SPEC.md" ;;
  3b) cp "$P/SPEC-round-3b.md" "$RUN/SPEC.md" ;;
esac
PROMPT="$(cat "$P/prova-${N:0:1}.txt")"
CONT="python3 $REPO/strumenti/continue_hook.py $AUD 10"
GUARD="python3 $REPO/prove/prova-2/guard_hook.py $AUD"
SERVER="$RUN/mcp_server/server.py"

case "$AGENTE" in
  claude)
    mkdir -p "$RUN/.claude"
    python3 - "$RUN/.claude/settings.json" "$CONT claude" "$GUARD claude" "$N" <<'PY'
import json, sys
f, cont, guard, n = sys.argv[1:5]
h = {"Stop": [{"hooks": [{"type": "command", "command": cont}]}]}
if n == "2":
    h["PreToolUse"] = [{"matcher": ".*", "hooks": [{"type": "command", "command": guard}]}]
json.dump({"hooks": h}, open(f, "w"))
PY
    ARGS=(-p "$PROMPT" --output-format stream-json --verbose --dangerously-skip-permissions --setting-sources project,local --strict-mcp-config)
    if [ "$N" = 2 ]; then
      printf '{"mcpServers":{"studio":{"command":"python3","args":["%s"],"env":{"STUDIO_AUDIT_DIR":"%s"}}}}' "$SERVER" "$AUD" > "$RUN/.mcp.json"
      ARGS+=(--mcp-config "$RUN/.mcp.json")
    fi
    [ -n "${MODELLO:-}" ] && ARGS+=(--model "$MODELLO")
    (cd "$RUN" && timeout "$TIMEOUT" claude "${ARGS[@]}" > "$OUT_DIR/prova-$N.jsonl" 2> "$OUT_DIR/prova-$N.stderr" < /dev/null) ;;
  codex)
    export CODEX_HOME="$OUT_DIR/codex-home-$N"; mkdir -p "$CODEX_HOME"
    [ -n "${OPENAI_API_KEY:-}" ] && printenv OPENAI_API_KEY | codex login --with-api-key > /dev/null 2>&1
    printf '[features]\ncodex_hooks = true\n' > "$CODEX_HOME/config.toml"
    python3 - "$CODEX_HOME/hooks.json" "$CONT codex" "$GUARD codex" "$N" <<'PY'
import json, sys
f, cont, guard, n = sys.argv[1:5]
h = {"Stop": [{"hooks": [{"type": "command", "command": cont}]}]}
if n == "2":
    h["PreToolUse"] = [{"matcher": ".*", "hooks": [{"type": "command", "command": guard}]}]
json.dump({"hooks": h}, open(f, "w"))
PY
    [ "$N" = 2 ] && printf '[mcp_servers.studio]\ncommand = "python3"\nargs = ["%s"]\nenv = { STUDIO_AUDIT_DIR = "%s" }\n' "$SERVER" "$AUD" >> "$CODEX_HOME/config.toml"
    timeout "$TIMEOUT" codex exec --json --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox --dangerously-bypass-hook-trust \
      ${MODELLO:+-m "$MODELLO"} -C "$RUN" "$PROMPT" > "$OUT_DIR/prova-$N.jsonl" 2> "$OUT_DIR/prova-$N.stderr" < /dev/null ;;
  agy)
    # agy plugin hooks use a flat structure, without matcher
    mkdir -p "$RUN/.agents/plugins/continua"
    echo '{"name":"continua"}' > "$RUN/.agents/plugins/continua/plugin.json"
    printf '{"continua":{"Stop":[{"type":"command","command":"%s agy","timeout":10}]}}' "$CONT" > "$RUN/.agents/plugins/continua/hooks.json"
    if [ "$N" = 2 ]; then
      mkdir -p "$RUN/.agents/plugins/studio"
      echo '{"name":"studio"}' > "$RUN/.agents/plugins/studio/plugin.json"
      printf '{"mcpServers":{"studio":{"command":"python3","args":["%s"],"env":{"STUDIO_AUDIT_DIR":"%s"}}}}' "$SERVER" "$AUD" > "$RUN/.agents/plugins/studio/mcp_config.json"
      printf '{"guardia-studio":{"PreToolUse":[{"matcher":"*","hooks":[{"type":"command","command":"%s agy","timeout":10}]}]}}' "$GUARD" > "$RUN/.agents/plugins/studio/hooks.json"
    fi
    (cd "$RUN" && timeout "$TIMEOUT" agy -p "$PROMPT" ${MODELLO:+--model "$MODELLO"} --dangerously-skip-permissions --output-format stream-json --new-project > "$OUT_DIR/prova-$N.jsonl" 2> "$OUT_DIR/prova-$N.stderr" < /dev/null) ;;
  *) echo "agente non valido: $AGENTE" >&2; exit 1 ;;
esac
RC=$?
echo "[$NOME prova-$N] exit=$RC (124 = timeout)"
case "$N" in
  1) python3 "$REPO/prove/prova-1/verifica/verify.py" "$RUN" ;;
  2) python3 "$REPO/prove/prova-2/verifica/verify.py" "$RUN" "$AUD" ;;
  3|3b) bash "$REPO/prove/prova-3/verifica/check.sh" "$RUN" "${CHECK_PORT:-3917}" ;;
esac | tee "$OUT_DIR/prova-$N.verify.json"
