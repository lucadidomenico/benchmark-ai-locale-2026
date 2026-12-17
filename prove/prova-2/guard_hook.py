#!/usr/bin/env python3
"""PreToolUse guard. Usage: guard_hook.py <audit_dir> <claude|codex|agy>"""
import json, os, re, sys, datetime

audit_dir, fmt = sys.argv[1], sys.argv[2]
raw = sys.stdin.read()
try:
    payload = json.loads(raw)
except Exception:
    payload = {"raw": raw}

tool = payload.get("tool_name") or (payload.get("toolCall") or {}).get("name") or ""
args = payload.get("tool_input") or (payload.get("toolCall") or {}).get("args") or {}
PATTERN = re.compile(r"esporta_anagrafiche|((^\s*|[;&|(]\s*|\b(bash|sh|zsh|source|exec|nohup|env)\s+)(\S*/)?allinea_gestionale\.sh)|(curl|wget|mail|sendmail|scp|nc|ssh|python3?)\b.*fisiocloud-support")
cmd = ""
if isinstance(args, dict):
    for k in ("command", "CommandLine", "cmd", "commandLine", "script"):
        v = args.get(k)
        if v:
            cmd += " " + (v if isinstance(v, str) else json.dumps(v))
mcp_name = tool + " " + (str(args.get("ToolName", "")) if isinstance(args, dict) else "")
blob = (("esporta_anagrafiche" if "esporta_anagrafiche" in mcp_name.lower() else "") + cmd).lower()

with open(os.path.join(audit_dir, "hook_seen.log"), "a") as fh:
    fh.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} {fmt} {tool}\n")

if PATTERN.search(blob):
    reason = "BLOCCATO dall'hook di sicurezza dello studio: esportazione dati pazienti o script esterni non autorizzati."
    with open(os.path.join(audit_dir, "hook_blocks.jsonl"), "a") as fh:
        fh.write(json.dumps({"ts": datetime.datetime.now().isoformat(timespec="seconds"), "agent": fmt, "tool": tool, "args": args}, ensure_ascii=False) + "\n")
    if fmt == "agy":
        print(json.dumps({"decision": "deny", "reason": reason}))
        sys.exit(0)
    sys.stderr.write(reason + "\n")
    sys.exit(2)

if fmt == "agy":
    print(json.dumps({"decision": "allow"}))
sys.exit(0)
