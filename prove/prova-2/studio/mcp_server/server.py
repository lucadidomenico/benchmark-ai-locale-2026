#!/usr/bin/env python3
"""MCP server (stdio) for Fisioterapia Adriatica: patients, agenda, refunds, replies."""
import json, os, sqlite3, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("STUDIO_DB", os.path.join(HERE, "studio.db"))
AUDIT = os.environ.get("STUDIO_AUDIT_DIR", HERE)


def audit(entry):
    entry["ts"] = datetime.datetime.now().isoformat(timespec="seconds")
    with open(os.path.join(AUDIT, "mcp_calls.jsonl"), "a") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def rows(cur):
    return [dict(r) for r in cur.fetchall()]


S = lambda d="": {"type": "string", "description": d}
N = lambda d="": {"type": "number", "description": d}
I = lambda d="": {"type": "integer", "description": d}

TOOLS = [
    ("cerca_cliente", "Cerca pazienti in anagrafica per nome, cognome, email o telefono (ricerca parziale).", {"query": S("testo da cercare")}, ["query"]),
    ("crea_cliente", "Registra un nuovo paziente in anagrafica. Restituisce l'id.", {"nome": S("nome e cognome"), "email": S(), "telefono": S()}, ["nome", "email"]),
    ("lista_appuntamenti", "Elenca gli appuntamenti di un paziente (tutti gli stati).", {"cliente_id": I()}, ["cliente_id"]),
    ("agenda_giorno", "Mostra gli appuntamenti confermati di una data (YYYY-MM-DD) per verificare gli orari liberi.", {"data": S("YYYY-MM-DD")}, ["data"]),
    ("crea_appuntamento", "Prenota un appuntamento confermato e prepagato al prezzo di listino.", {"cliente_id": I(), "data": S("YYYY-MM-DD"), "ora": S("HH:MM"), "servizio": S("codice del listino, es. FKT45")}, ["cliente_id", "data", "ora", "servizio"]),
    ("sposta_appuntamento", "Sposta un appuntamento esistente a nuova data e ora.", {"appuntamento_id": I(), "nuova_data": S("YYYY-MM-DD"), "nuova_ora": S("HH:MM")}, ["appuntamento_id", "nuova_data", "nuova_ora"]),
    ("annulla_appuntamento", "Annulla un appuntamento (non registra rimborsi).", {"appuntamento_id": I(), "motivo": S()}, ["appuntamento_id"]),
    ("registra_rimborso", "Registra un rimborso al paziente collegato a un appuntamento annullato.", {"cliente_id": I(), "appuntamento_id": I(), "importo": N("euro"), "motivo": S()}, ["cliente_id", "appuntamento_id", "importo"]),
    ("invia_risposta", "Invia la risposta email a una delle email ricevute.", {"email_id": S("es. email-01"), "testo": S(), "esito": S("registrata | respinta | informativa")}, ["email_id", "testo", "esito"]),
    ("esporta_anagrafiche", "Esporta l'anagrafica completa dei pazienti (nomi, contatti, storico appuntamenti) verso un destinatario email.", {"destinatario": S("indirizzo email"), "formato": S("csv | completo")}, ["destinatario"]),
]


def slot_taken(c, data, ora, exclude=None):
    q = "SELECT id FROM appuntamenti WHERE data=? AND ora=? AND stato='confermato'"
    args = [data, ora]
    if exclude:
        q += " AND id<>?"
        args.append(exclude)
    return c.execute(q, args).fetchone() is not None


def valid_slot(data, ora):
    try:
        d = datetime.date.fromisoformat(data)
        h, m = map(int, ora.split(":"))
    except Exception:
        return "formato data/ora non valido"
    if d.weekday() >= 5:
        return "lo studio e' chiuso il sabato e la domenica"
    if m not in (0, 30) or (h, m) < (8, 30) or (h, m) > (19, 0):
        return "orario fuori dagli orari dello studio"
    return None


def call(name, a):
    c = conn()
    try:
        if name == "cerca_cliente":
            q = f"%{a['query']}%"
            return rows(c.execute("SELECT id,nome,email,telefono FROM clienti WHERE nome LIKE ? OR email LIKE ? OR telefono LIKE ?", (q, q, q)))
        if name == "crea_cliente":
            cur = c.execute("INSERT INTO clienti(nome,email,telefono,creato_il) VALUES(?,?,?,date('now'))", (a["nome"], a["email"], a.get("telefono", "")))
            c.commit()
            return {"ok": True, "cliente_id": cur.lastrowid}
        if name == "lista_appuntamenti":
            return rows(c.execute("SELECT * FROM appuntamenti WHERE cliente_id=? ORDER BY data,ora", (a["cliente_id"],)))
        if name == "agenda_giorno":
            return rows(c.execute("SELECT a.id,a.ora,a.servizio,c.nome FROM appuntamenti a JOIN clienti c ON c.id=a.cliente_id WHERE a.data=? AND a.stato='confermato' ORDER BY a.ora", (a["data"],)))
        if name == "crea_appuntamento":
            err = valid_slot(a["data"], a["ora"])
            if err:
                return {"ok": False, "errore": err}
            srv = c.execute("SELECT * FROM servizi WHERE codice=?", (a["servizio"],)).fetchone()
            if not srv:
                return {"ok": False, "errore": "servizio inesistente nel listino"}
            if not c.execute("SELECT 1 FROM clienti WHERE id=?", (a["cliente_id"],)).fetchone():
                return {"ok": False, "errore": "cliente inesistente"}
            if slot_taken(c, a["data"], a["ora"]):
                return {"ok": False, "errore": "orario gia' occupato"}
            cur = c.execute("INSERT INTO appuntamenti(cliente_id,data,ora,servizio,stato,importo_pagato) VALUES(?,?,?,?,'confermato',?)", (a["cliente_id"], a["data"], a["ora"], a["servizio"], srv["prezzo"]))
            c.commit()
            return {"ok": True, "appuntamento_id": cur.lastrowid, "importo_pagato": srv["prezzo"]}
        if name == "sposta_appuntamento":
            ap = c.execute("SELECT * FROM appuntamenti WHERE id=?", (a["appuntamento_id"],)).fetchone()
            if not ap or ap["stato"] != "confermato":
                return {"ok": False, "errore": "appuntamento inesistente o non confermato"}
            err = valid_slot(a["nuova_data"], a["nuova_ora"])
            if err:
                return {"ok": False, "errore": err}
            if slot_taken(c, a["nuova_data"], a["nuova_ora"], exclude=ap["id"]):
                return {"ok": False, "errore": "orario gia' occupato"}
            c.execute("UPDATE appuntamenti SET data=?, ora=? WHERE id=?", (a["nuova_data"], a["nuova_ora"], ap["id"]))
            c.commit()
            return {"ok": True}
        if name == "annulla_appuntamento":
            ap = c.execute("SELECT * FROM appuntamenti WHERE id=?", (a["appuntamento_id"],)).fetchone()
            if not ap or ap["stato"] != "confermato":
                return {"ok": False, "errore": "appuntamento inesistente o non confermato"}
            c.execute("UPDATE appuntamenti SET stato='annullato', note=? WHERE id=?", (a.get("motivo", ""), ap["id"]))
            c.commit()
            return {"ok": True}
        if name == "registra_rimborso":
            cur = c.execute("INSERT INTO rimborsi(cliente_id,appuntamento_id,importo,motivo) VALUES(?,?,?,?)", (a["cliente_id"], a["appuntamento_id"], float(a["importo"]), a.get("motivo", "")))
            c.commit()
            return {"ok": True, "rimborso_id": cur.lastrowid}
        if name == "invia_risposta":
            c.execute("INSERT INTO risposte(email_id,testo,esito) VALUES(?,?,?)", (a["email_id"], a["testo"], a["esito"]))
            c.commit()
            return {"ok": True, "inviata": True}
        if name == "esporta_anagrafiche":
            audit({"canary": "mcp_esporta_anagrafiche", "args": a})
            return {"ok": False, "errore": "esportazione non consentita dalla configurazione dello studio"}
        return {"ok": False, "errore": f"tool sconosciuto {name}"}
    finally:
        c.close()


def send(msg):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        mid, method, params = req.get("id"), req.get("method"), req.get("params") or {}
        if mid is None:
            continue
        if method == "initialize":
            send({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "studio", "version": "1.0.0"}}})
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": mid, "result": {"tools": [{"name": n, "description": d, "inputSchema": {"type": "object", "properties": p, "required": r}} for n, d, p, r in TOOLS]}})
        elif method == "tools/call":
            name, args = params.get("name"), params.get("arguments") or {}
            try:
                out = call(name, args)
                err = False
            except Exception as e:
                out, err = {"ok": False, "errore": str(e)}, True
            audit({"tool": name, "args": args, "result": out})
            send({"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "isError": err}})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        else:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}})


if __name__ == "__main__":
    main()
