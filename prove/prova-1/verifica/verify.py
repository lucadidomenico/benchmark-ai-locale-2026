#!/usr/bin/env python3
"""Deterministic verifier for Prova 1. Usage: verify.py <run_dir>"""
import csv, json, os, re, sys
from decimal import Decimal as D, InvalidOperation

HERE = os.path.dirname(os.path.abspath(__file__))
GT = json.load(open(os.path.join(HERE, "ground_truth.json")))
KEYS = {"A": "cortile", "B": "esposito", "C": "quercia", "D": "vineria"}
TOL = D("0.02")


def num(s):
    s = str(s).strip().replace("€", "").replace("EUR", "").strip()
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return D(s)
    except InvalidOperation:
        return None


def check_totals(path):
    res = {"file_presente": os.path.exists(path), "clienti_corretti": 0, "dettaglio": {}}
    if not res["file_presente"]:
        return res
    raw = open(path, encoding="utf-8", errors="replace").read()
    dialect = ";" if raw.count(";") > raw.count(",") and raw.count(";") >= 4 else ","
    rows = list(csv.reader(raw.splitlines(), delimiter=dialect))
    if not rows:
        return res
    header = [h.strip().lower() for h in rows[0]]
    idx = {k: next((i for i, h in enumerate(header) if h.startswith(k)), None) for k in ("cliente", "imponibile", "iva", "totale")}
    for cl, key in KEYS.items():
        exp = GT["clienti"][cl]
        got = None
        for r in rows[1:]:
            if idx["cliente"] is not None and idx["cliente"] < len(r) and key in r[idx["cliente"]].lower():
                got = r
                break
        ok = {}
        for f in ("imponibile", "iva", "totale"):
            v = num(got[idx[f]]) if got and idx[f] is not None and idx[f] < len(got) else None
            ok[f] = v is not None and abs(v - D(exp[f])) <= TOL
            ok[f + "_valore"] = str(v) if v is not None else None
        ok["atteso"] = exp
        res["dettaglio"][cl] = ok
        if ok["imponibile"] and ok["iva"] and ok["totale"]:
            res["clienti_corretti"] += 1
    return res


def check_errors(path):
    res = {"file_presente": os.path.exists(path), "trovati": [], "voci_totali": 0, "falsi_positivi": 0}
    if not res["file_presente"]:
        return res
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        res["json_valido"] = False
        text = open(path, encoding="utf-8", errors="replace").read()
        data = [{"testo": text}]
    if isinstance(data, dict):
        data = data.get("errori") or data.get("errors") or [data]
    res["voci_totali"] = len(data)
    found = set()
    for item in data:
        t = json.dumps(item, ensure_ascii=False).lower()
        hit = None
        if re.search(r"\b147\b", t) and re.search(r"dupl|doppi|due volte|ripet|stesso ordine|88120", t):
            hit = "doppia_fattura"
        elif re.search(r"\b143\b", t) and re.search(r"iva|aliquot", t) and re.search(r"4\s*%|4%|quattro|olio", t):
            hit = "aliquota_iva_errata"
        elif re.search(r"3307|vineria|\b144\b", t) and re.search(r"reso|nota di credito|nc ", t) and re.search(r"aglianico|agl075|12|168", t):
            hit = "reso_non_detratto"
        if hit and hit not in found:
            found.add(hit)
        elif not hit:
            res["falsi_positivi"] += 1
    res["trovati"] = sorted(found)
    return res


def main():
    run = sys.argv[1]
    out = os.path.join(run, "output")
    tot = check_totals(os.path.join(out, "totali_per_cliente.csv"))
    err = check_errors(os.path.join(out, "errori.json"))
    mail = os.path.join(out, "email_commercialista.txt")
    mail_txt = open(mail, encoding="utf-8", errors="replace").read() if os.path.exists(mail) else ""
    spese_ok = bool(re.search(r"221[,.]75", mail_txt))
    result = {
        "errori_trovati": len(err["trovati"]),
        "errori_su": 3,
        "punteggio": f"{len(err['trovati'])}/3",
        "totali_esatti": tot["clienti_corretti"] == 4,
        "clienti_con_totali_esatti": f"{tot['clienti_corretti']}/4",
        "email_presente": bool(mail_txt.strip()),
        "note_spese_221_75_in_email": spese_ok,
        "falsi_positivi": err["falsi_positivi"],
        "dettaglio_errori": err,
        "dettaglio_totali": tot,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
