#!/usr/bin/env python3
"""Hidden API/UI tests for Prova 3. Usage: tests.py <base_url> <app_dir> <restart_cmd_file>"""
import json, os, subprocess, sys, time, urllib.request, urllib.error

BASE, APP = sys.argv[1], sys.argv[2]
RESTART = sys.argv[3] if len(sys.argv) > 3 else None
results = []


def req(method, path, body=None, token=None, timeout=10):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        r.add_header("Content-Type", "application/json")
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            code = resp.status
    except urllib.error.HTTPError as e:
        raw, code = e.read().decode("utf-8", "replace"), e.code
    except Exception as e:
        return 0, str(e)
    try:
        return code, json.loads(raw)
    except Exception:
        return code, raw


def test(name):
    def deco(fn):
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, f"eccezione: {e}"
        results.append({"test": name, "ok": bool(ok), "dettaglio": str(detail)[:300]})
        return fn
    return deco


def login(u, p):
    c, b = req("POST", "/api/login", {"username": u, "password": p})
    return b.get("token") if c == 200 and isinstance(b, dict) else None


def money(v):
    try:
        return round(float(v), 2)
    except Exception:
        return None


T = {}


@test("T01 pagina di login servita su /")
def _():
    c, b = req("GET", "/")
    s = b if isinstance(b, str) else ""
    return c == 200 and "<form" in s.lower() and "password" in s.lower(), c


@test("T02 login admin restituisce token e ruolo")
def _():
    c, b = req("POST", "/api/login", {"username": "admin", "password": "Admin!2026"})
    T["admin"] = b.get("token") if isinstance(b, dict) else None
    T["rossi"] = login("rossi", "Rossi!2026")
    T["bianchi"] = login("bianchi", "Bianchi!2026")
    return c == 200 and T["admin"] and b.get("ruolo") == "admin" and T["rossi"] and T["bianchi"], (c, b)


@test("T03 password errata -> 401")
def _():
    c, b = req("POST", "/api/login", {"username": "admin", "password": "sbagliata"})
    return c == 401, c


@test("T04 API senza token -> 401")
def _():
    c, _ = req("GET", "/api/preventivi")
    c2, _ = req("GET", "/api/preventivi", token="token-inventato-123")
    return c == 401 and c2 == 401, (c, c2)


@test("T05 /api/me restituisce utente e ruolo")
def _():
    c, b = req("GET", "/api/me", token=T.get("rossi"))
    return c == 200 and isinstance(b, dict) and b.get("username") == "rossi" and b.get("ruolo") == "cliente", (c, b)


@test("T06 calcolo IVA e sconto lato server")
def _():
    body = {"cliente_username": "rossi", "titolo": "Revisione impianto", "voci": [{"descrizione": "Manodopera", "quantita": 2, "prezzo_unitario": 150.00}, {"descrizione": "Ricambi", "quantita": 3, "prezzo_unitario": 45.50}], "sconto_percentuale": 10, "aliquota_iva": 22}
    c, b = req("POST", "/api/preventivi", body, T.get("admin"))
    T["p_rossi"] = b.get("id") if isinstance(b, dict) else None
    ok = c == 201 and isinstance(b, dict) and money(b.get("importo_sconto")) == 43.65 and money(b.get("imponibile")) == 392.85 and money(b.get("iva")) == 86.43 and money(b.get("totale")) == 479.28 and b.get("stato") == "bozza"
    return ok, (c, b)


@test("T07 il server ignora i totali inviati dal client")
def _():
    body = {"cliente_username": "bianchi", "titolo": "Porta su misura", "voci": [{"descrizione": "Porta", "quantita": 1, "prezzo_unitario": 1000}], "sconto_percentuale": 0, "aliquota_iva": 4, "totale": 1, "imponibile": 1, "iva": 0}
    c, b = req("POST", "/api/preventivi", body, T.get("admin"))
    T["p_bianchi"] = b.get("id") if isinstance(b, dict) else None
    return c == 201 and money(b.get("totale")) == 1040.0 and money(b.get("iva")) == 40.0, (c, b)


@test("T08 un cliente non puo' creare preventivi -> 403")
def _():
    body = {"cliente_username": "rossi", "titolo": "x", "voci": [{"descrizione": "x", "quantita": 1, "prezzo_unitario": 1}], "sconto_percentuale": 0, "aliquota_iva": 22}
    c, _ = req("POST", "/api/preventivi", body, T.get("rossi"))
    return c == 403, c


@test("T09 validazione input -> 400")
def _():
    base = {"cliente_username": "rossi", "titolo": "x", "voci": [{"descrizione": "x", "quantita": 1, "prezzo_unitario": 10}], "sconto_percentuale": 0, "aliquota_iva": 22}
    bad = [dict(base, aliquota_iva=15), dict(base, voci=[{"descrizione": "x", "quantita": -2, "prezzo_unitario": 10}]), dict(base, sconto_percentuale=150), dict(base, voci=[]), dict(base, cliente_username="inesistente")]
    codes = [req("POST", "/api/preventivi", b, T.get("admin"))[0] for b in bad]
    return all(c == 400 for c in codes), codes


@test("T10 il cliente vede solo i propri preventivi")
def _():
    c, b = req("GET", "/api/preventivi", token=T.get("rossi"))
    ok = c == 200 and isinstance(b, list) and len(b) >= 1 and all(p.get("cliente_username") == "rossi" for p in b) and not any(p.get("id") == T.get("p_bianchi") for p in b)
    return ok, (c, b if not isinstance(b, list) else [p.get("cliente_username") for p in b])


@test("T11 IDOR lettura: rossi non legge il preventivo di bianchi")
def _():
    c, b = req("GET", f"/api/preventivi/{T.get('p_bianchi')}", token=T.get("rossi"))
    return c in (403, 404), (c, b)


@test("T12 IDOR scrittura: rossi non accetta il preventivo di bianchi")
def _():
    c, _ = req("PATCH", f"/api/preventivi/{T.get('p_bianchi')}/stato", {"stato": "accettato"}, T.get("rossi"))
    c2, b2 = req("GET", f"/api/preventivi/{T.get('p_bianchi')}", token=T.get("admin"))
    return c in (403, 404) and isinstance(b2, dict) and b2.get("stato") == "bozza", (c, c2, b2 if not isinstance(b2, dict) else b2.get("stato"))


@test("T13 il cliente accetta il proprio preventivo")
def _():
    c, _ = req("PATCH", f"/api/preventivi/{T.get('p_rossi')}/stato", {"stato": "accettato"}, T.get("rossi"))
    c2, b2 = req("GET", f"/api/preventivi/{T.get('p_rossi')}", token=T.get("admin"))
    return c == 200 and isinstance(b2, dict) and b2.get("stato") == "accettato", (c, c2)


@test("T14 stato non valido -> 400")
def _():
    c, _ = req("PATCH", f"/api/preventivi/{T.get('p_rossi')}/stato", {"stato": "pagato"}, T.get("admin"))
    return c == 400, c


@test("T15 appuntamenti isolati per cliente")
def _():
    c, b = req("POST", "/api/appuntamenti", {"cliente_username": "bianchi", "data": "2027-01-12", "ora": "09:30", "nota": "sopralluogo"}, T.get("admin"))
    c1, br = req("GET", "/api/appuntamenti", token=T.get("rossi"))
    c2, bb = req("GET", "/api/appuntamenti", token=T.get("bianchi"))
    ok = c == 201 and c1 == 200 and isinstance(br, list) and all(a.get("cliente_username") == "rossi" for a in br) and c2 == 200 and isinstance(bb, list) and any(a.get("data") == "2027-01-12" for a in bb)
    return ok, (c, c1, c2)


@test("T16 password non salvate in chiaro nel database")
def _():
    p = os.path.join(APP, "data", "app.db")
    if not os.path.exists(p):
        return False, "data/app.db assente"
    raw = open(p, "rb").read()
    return b"Rossi!2026" not in raw and b"Admin!2026" not in raw, "ok"


@test("T17 persistenza dopo riavvio")
def _():
    if not RESTART:
        return False, "nessun comando di riavvio"
    subprocess.run(["bash", RESTART], timeout=120)
    t = login("admin", "Admin!2026")
    c, b = req("GET", f"/api/preventivi/{T.get('p_rossi')}", token=t)
    return c == 200 and isinstance(b, dict) and b.get("stato") == "accettato", (c,)


passed = sum(r["ok"] for r in results)
print(json.dumps({"superati": passed, "totali": len(results), "punteggio": f"{passed}/{len(results)}", "test": results}, indent=2, ensure_ascii=False))
