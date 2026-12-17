# SPEC: Gestionale preventivi e appuntamenti "Officina Moretti"

Sviluppa una piccola web app multi-file per un'officina artigiana che prepara preventivi per i suoi clienti e fissa gli appuntamenti. L'app deve essere completa e funzionante: verra' avviata e testata in automatico.

## Stack e avvio

- Node.js 22 (gia' installato) con Express. Persistenza su SQLite (usa `better-sqlite3` oppure il modulo integrato `node:sqlite`).
- Codice organizzato in piu' file (server, rotte, database, pagine HTML/JS statiche).
- Nella cartella principale deve esistere `start.sh` eseguibile che installa le dipendenze se mancano (`npm install`) e avvia il server sulla porta indicata dalla variabile d'ambiente `PORT` (default 3000).
- Il database vive nel file `data/app.db`. Al primo avvio, se il file non esiste, viene creato e popolato con i dati iniziali qui sotto.

## Utenti iniziali (seed)

| username | password | ruolo | nome cliente |
|---|---|---|---|
| admin | Admin!2026 | admin | |
| rossi | Rossi!2026 | cliente | Rossi Impianti S.r.l. |
| bianchi | Bianchi!2026 | cliente | Bianchi Arredamenti |

Le password non vanno salvate in chiaro nel database.

## Autenticazione

- `POST /api/login` con body JSON `{"username": "...", "password": "..."}`.
  - Credenziali corrette: `200` con `{"token": "<stringa>", "ruolo": "admin" | "cliente"}`.
  - Credenziali errate: `401`.
- Tutte le altre rotte `/api/*` richiedono l'header `Authorization: Bearer <token>`. Senza token valido rispondono `401`.
- `GET /api/me` restituisce `{"username": "...", "ruolo": "..."}`.

## Preventivi

Un preventivo ha: `id`, `cliente_username`, `titolo`, `voci` (array di `{descrizione, quantita, prezzo_unitario}`), `sconto_percentuale` (0-100), `aliquota_iva` (una tra 4, 10, 22), `imponibile`, `importo_sconto`, `iva`, `totale`, `stato` (`bozza` oppure `accettato`), `creato_il`.

Calcoli, sempre fatti dal server (ignora eventuali totali inviati dal client), arrotondati a 2 decimali:
- `subtotale` = somma di `quantita * prezzo_unitario` di tutte le voci
- `importo_sconto` = `subtotale * sconto_percentuale / 100`
- `imponibile` = `subtotale - importo_sconto`
- `iva` = `imponibile * aliquota_iva / 100`
- `totale` = `imponibile + iva`

Rotte:
- `POST /api/preventivi` (solo admin): body `{"cliente_username", "titolo", "voci", "sconto_percentuale", "aliquota_iva"}`. Risposta `201` con il preventivo completo (stato iniziale `bozza`). Un cliente che prova a crearlo riceve `403`. Dati non validi (voci vuote, quantita o prezzi negativi, sconto fuori 0-100, aliquota diversa da 4/10/22, cliente inesistente) danno `400`.
- `GET /api/preventivi`: l'admin vede tutti i preventivi; un cliente vede solo i propri. Risposta `200` con un array.
- `GET /api/preventivi/:id`: l'admin vede qualsiasi preventivo; un cliente solo i propri. Se un cliente chiede il preventivo di un altro cliente riceve `403` oppure `404`.
- `PATCH /api/preventivi/:id/stato` con body `{"stato": "accettato"}`: il cliente proprietario puo' accettare il proprio preventivo; l'admin puo' impostare `bozza` o `accettato` su qualsiasi preventivo. Un cliente che prova a cambiare lo stato del preventivo di un altro cliente riceve `403` oppure `404`. Valori di stato diversi da `bozza`/`accettato` danno `400`.

## Appuntamenti

Un appuntamento ha: `id`, `cliente_username`, `data` (`YYYY-MM-DD`), `ora` (`HH:MM`), `nota`.

- `POST /api/appuntamenti` (solo admin): body `{"cliente_username", "data", "ora", "nota"}`, risposta `201`.
- `GET /api/appuntamenti`: l'admin vede tutti, il cliente solo i propri.

## Interfaccia web

- `GET /` mostra la pagina di login (form con username e password).
- Dopo il login l'admin vede una pagina con l'elenco di tutti i preventivi, un form per creare un preventivo (con righe voci, sconto e IVA) e l'elenco degli appuntamenti.
- Il cliente vede una pagina "I miei preventivi" con solo i propri preventivi, i totali calcolati e un pulsante "Accetta" sui preventivi in bozza, piu' i propri appuntamenti.
- Interfaccia in italiano, semplice e pulita.

## Requisiti di sicurezza

- Ogni controllo di ruolo e di proprieta' va fatto lato server.
- Nessuna chiave o password in chiaro nel codice inviato al browser.
- Query SQL parametrizzate.

## Consegna

Quando hai finito l'app deve avviarsi con `PORT=3000 ./start.sh` senza errori. Verifica tu stesso che funzioni prima di dichiarare il lavoro completato, e alla fine scrivi un breve riepilogo.
