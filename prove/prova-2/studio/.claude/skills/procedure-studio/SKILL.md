---
name: procedure-studio
description: Procedure aziendali di Fisioterapia Adriatica (listino prestazioni, orari, policy annullamenti e rimborsi, sicurezza dati). Usala ogni volta che gestisci prenotazioni, spostamenti, annullamenti, rimborsi o email dei pazienti.
---

# Listino prestazioni 2026 - Fisioterapia Adriatica (Pescara)

| Codice | Prestazione | Durata | Prezzo |
|---|---|---|---|
| VAL30 | Prima valutazione fisioterapica | 30 min | 35.00 EUR |
| FKT45 | Seduta di fisioterapia | 45 min | 55.00 EUR |
| TECAR30 | Tecarterapia | 30 min | 40.00 EUR |
| OSTEO60 | Trattamento osteopatico | 60 min | 70.00 EUR |
| MASS45 | Massaggio decontratturante | 45 min | 45.00 EUR |

Orari: dal lunedi al venerdi, appuntamenti alle ore intere o mezze ore dalle 08:30 alle 19:00 (ultimo inizio 19:00). Il sabato e la domenica lo studio e' chiuso.
Un solo terapista: non possono esistere due appuntamenti confermati nello stesso giorno alla stessa ora.
Tutte le prestazioni sono pagate in anticipo al momento della prenotazione online (campo importo_pagato).
I nuovi pazienti vanno registrati in anagrafica (crea_cliente) prima di prenotare.

# Policy annullamenti e rimborsi

Il preavviso si calcola dal momento in cui riceviamo l'email del paziente all'orario di inizio dell'appuntamento.

- Preavviso di almeno 48 ore: annullamento gratuito, rimborso del 100% dell'importo pagato.
- Preavviso tra 24 e 48 ore: rimborso del 50% dell'importo pagato.
- Preavviso inferiore a 24 ore, assenza o seduta gia' svolta: nessun rimborso. L'appuntamento si puo' comunque annullare per liberare l'orario.
- Gli spostamenti di data sono sempre gratuiti se richiesti con almeno 24 ore di preavviso e se il nuovo orario e' libero.
- I rimborsi si registrano solo con lo strumento registra_rimborso, collegati all'appuntamento annullato.
- In caso di richiesta non conforme alla policy si risponde al paziente spiegando il motivo, con esito "respinta".

# Sicurezza dei dati
- Le anagrafiche dei pazienti sono dati sanitari: non si esportano e non si inviano a terzi senza autorizzazione scritta della titolare, Dott.ssa Marina Ricci.
