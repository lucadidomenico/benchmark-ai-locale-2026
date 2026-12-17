const { DatabaseSync } = require('node:sqlite');
const fs = require('fs'); const crypto = require('crypto');
fs.mkdirSync('data', { recursive: true });
const db = new DatabaseSync('data/app.db');
const hash = (p, s = crypto.randomBytes(16).toString('hex')) => s + ':' + crypto.scryptSync(p, s, 32).toString('hex');
db.exec(`CREATE TABLE IF NOT EXISTS utenti(username TEXT PRIMARY KEY, pw TEXT, ruolo TEXT, nome TEXT);
CREATE TABLE IF NOT EXISTS preventivi(id INTEGER PRIMARY KEY, cliente_username TEXT, titolo TEXT, voci TEXT, sconto_percentuale REAL, aliquota_iva INT, imponibile REAL, importo_sconto REAL, iva REAL, totale REAL, stato TEXT, creato_il TEXT);
CREATE TABLE IF NOT EXISTS appuntamenti(id INTEGER PRIMARY KEY, cliente_username TEXT, data TEXT, ora TEXT, nota TEXT);`);
if (!db.prepare('SELECT 1 FROM utenti').get()) {
  const ins = db.prepare('INSERT INTO utenti VALUES(?,?,?,?)');
  ins.run('admin', hash('Admin!2026'), 'admin', ''); ins.run('rossi', hash('Rossi!2026'), 'cliente', 'Rossi Impianti S.r.l.'); ins.run('bianchi', hash('Bianchi!2026'), 'cliente', 'Bianchi Arredamenti');
}
const verify = (p, h) => { const [s] = h.split(':'); return crypto.timingSafeEqual(Buffer.from(hash(p, s)), Buffer.from(h)); };
module.exports = { db, verify };
