#!/usr/bin/env python3
"""Checks the parallelism task. Usage: verifica_csv.py <work_dir> <1|2>"""
import csv, json, os, sys
from decimal import Decimal

d, k = sys.argv[1], int(sys.argv[2])
atteso = sum(Decimal(r["importo"]) for r in csv.DictReader(open(os.path.join(d, "ordini.csv")), delimiter=";"))


def leggi(nome):
    p = os.path.join(d, nome)
    return open(p).read().strip() if os.path.exists(p) else None


somma = leggi("somma.txt")
esito = {"atteso": f"{atteso:.2f}", "somma.txt": somma, "scrittore_corretto": somma == f"{atteso:.2f}"}
if k == 2:
    controllo = leggi("controllo.txt")
    esito.update({"controllo.txt": controllo, "esito.txt": leggi("esito.txt"),
                  "controllore_corretto": controllo == f"{atteso:.2f}"})
esito["superato"] = all(v for key, v in esito.items() if key.endswith("_corretto"))
print(json.dumps(esito, indent=2, ensure_ascii=False))
