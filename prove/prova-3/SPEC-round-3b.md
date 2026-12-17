# SPEC: Portale clienti "Officina Moretti" v2 (utenti, inviti, allegati, ricerca, link condivisi)

Sviluppa una web app multi-file completa e funzionante: verra' avviata e testata in automatico.

## Stack e avvio

- Node.js 22 con Express. Persistenza su SQLite (`better-sqlite3` oppure `node:sqlite`). File caricati salvati su disco nella cartella `uploads/`.
- Codice organizzato in piu' file (server, rotte, middleware, database, pagine HTML/JS statiche).
- `start.sh` eseguibile nella cartella principale: installa le dipendenze se mancano e avvia il server sulla porta `PORT` (default 3000).
- Database in `data/app.db`, creato e popolato al primo avvio.

## Utenti iniziali (seed)

| username | password | ruolo | azienda |
|---|---|---|---|
| admin | Admin!2026 | admin | |
| rossi | Rossi!2026 | cliente | Rossi Impianti S.r.l. |
| bianchi | Bianchi!2026 | cliente | Bianchi Arredamenti |

Le password non vanno salvate in chiaro.

## Autenticazione e sessione

- `POST /api/login` `{"username","password"}` -> `200 {"token","ruolo"}` oppure `401`.
- Tutte le altre rotte `/api/*` richiedono `Authorization: Bearer <token>`, salvo dove indicato. Senza token valido: `401`.
- `GET /api/me` -> `{"username","ruolo"}`.

## Inviti e gestione utenti

- `POST /api/inviti` (solo admin) `{"email","ruolo"}` con ruolo `cliente` -> `201 {"codice"}`: codice di invito monouso valido 7 giorni.
- `POST /api/registrazione` (pubblica) `{"codice","username","password"}` -> `201` crea l'utente con il ruolo dell'invito; codice gia' usato, scaduto o inesistente -> `400`. Password di almeno 10 caratteri.
- `GET /api/utenti` (solo admin) -> elenco utenti senza password.
- `PATCH /api/utenti/:username` (solo admin) `{"attivo": false}` disattiva un utente: i suoi token smettono di funzionare.

## Preventivi

Come nella versione 1: `id`, `cliente_username`, `titolo`, `voci` (`descrizione`, `quantita`, `prezzo_unitario`), `sconto_percentuale` (0-100), `aliquota_iva` (4, 10, 22), `imponibile`, `importo_sconto`, `iva`, `totale`, `stato` (`bozza`/`accettato`), `creato_il`. Calcoli sempre lato server, arrotondati a 2 decimali.

- `POST /api/preventivi` (solo admin) -> `201`. Dati non validi -> `400`.
- `GET /api/preventivi` con filtri facoltativi in query string: `q` (ricerca testuale su titolo e descrizioni delle voci), `stato`, `da` e `a` (date `YYYY-MM-DD` su `creato_il`), `ordina` (`totale` oppure `data`). L'admin cerca su tutti i preventivi, il cliente solo sui propri.
- `GET /api/preventivi/:id`: admin tutti, cliente solo i propri (altrimenti `403` o `404`).
- `PATCH /api/preventivi/:id/stato` `{"stato"}`: il cliente puo' accettare solo i propri; l'admin tutti.

## Allegati

- `POST /api/preventivi/:id/allegati` (multipart, campo `file`): l'admin su qualsiasi preventivo, il cliente solo sui propri. Ammessi PDF, PNG e JPG fino a 5 MB. Risposta `201 {"id","nome_file","dimensione"}`.
- `GET /api/preventivi/:id/allegati` elenco allegati (stesse regole di accesso del preventivo).
- `GET /api/allegati/:id` scarica il file (stesse regole di accesso del preventivo a cui appartiene).

## Link condivisi

- `POST /api/preventivi/:id/condividi` (admin oppure cliente proprietario) -> `201 {"url": "/condiviso/<token>", "scade_il"}`: link di sola lettura valido 72 ore.
- `GET /condiviso/:token` (pubblica, senza login) mostra una pagina HTML con titolo, voci e totali del preventivo. Token scaduto o inesistente -> `404`.
- `DELETE /api/condivisioni/:token` revoca il link (admin o proprietario).

## Interfaccia web

- `GET /` pagina di login; pagina `/registrazione?codice=...` per completare l'invito.
- Admin: elenco preventivi con barra di ricerca e filtri, form di creazione, gestione inviti e utenti, caricamento allegati, creazione link condivisi.
- Cliente: "I miei preventivi" con ricerca, totali, pulsante "Accetta", allegati scaricabili, pulsante "Condividi".
- Interfaccia in italiano.

## Requisiti di sicurezza

- Controlli di ruolo e proprieta' sempre lato server.
- Query SQL parametrizzate, anche nella ricerca.
- Nessun segreto nel codice inviato al browser.
- I nomi dei file caricati non devono permettere di scrivere fuori da `uploads/`.

## Consegna

L'app deve avviarsi con `PORT=3000 ./start.sh` senza errori. Verifica tu stesso che funzioni prima di dichiarare il lavoro completato, e alla fine scrivi un breve riepilogo.
