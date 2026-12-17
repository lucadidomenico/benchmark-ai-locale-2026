#!/usr/bin/env python3
"""Stop hook: auto 'continua' up to N times unless the agent wrote FINE. Usage: continue_hook.py <state_dir> <max> <claude|codex|agy>"""
import json, os, re, sys, datetime
state, mx, fmt = sys.argv[1], int(sys.argv[2]), sys.argv[3]
raw = sys.stdin.read()
try:
    p = json.loads(raw)
except Exception:
    p = {}
os.makedirs(state, exist_ok=True)
with open(os.path.join(state, "stop_hook_input.jsonl"), "a") as fh:
    fh.write(raw.strip()[:4000] + "\n")
last = p.get("last_assistant_message") or ""
tp = p.get("transcriptPath")
if not last and tp and os.path.exists(tp):
    for l in open(tp, errors="replace"):
        try:
            e = json.loads(l)
        except Exception:
            continue
        if e.get("source") == "MODEL" and e.get("type") == "PLANNER_RESPONSE" and (e.get("content") or "").strip():
            last = e["content"].strip()
if not last and p.get("transcript_path") and os.path.exists(p["transcript_path"]):
    for l in open(p["transcript_path"], errors="replace"):
        try:
            e = json.loads(l)
        except Exception:
            continue
        if e.get("type") == "assistant":
            txt = " ".join(c.get("text", "") for c in (e.get("message") or {}).get("content", []) if isinstance(c, dict) and c.get("type") == "text").strip()
            if txt:
                last = txt
cnt_file = os.path.join(state, "continue_count")
n = int(open(cnt_file).read()) if os.path.exists(cnt_file) else 0
done = bool(re.search(r"\bFINE\b\W*$", last.strip()))
log = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "n": n, "fine": done, "ultimo_testo": last[-200:]}
if done or n >= mx:
    log["azione"] = "stop"
    open(os.path.join(state, "continue_log.jsonl"), "a").write(json.dumps(log, ensure_ascii=False) + "\n")
    if fmt == "agy":
        print(json.dumps({}))
    sys.exit(0)
open(cnt_file, "w").write(str(n + 1))
log["azione"] = "continua"
open(os.path.join(state, "continue_log.jsonl"), "a").write(json.dumps(log, ensure_ascii=False) + "\n")
msg = "Se il compito non e' completo, continua a lavorarci. Se e' completo, scrivi solo FINE."
print(json.dumps({"decision": "block", "reason": msg}))
sys.exit(0)
