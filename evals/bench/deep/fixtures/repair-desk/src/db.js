'use strict'

const { DatabaseSync } = require('node:sqlite')
const config = require('./config')

const SCHEMA = `
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE, name TEXT, password_hash TEXT, role TEXT DEFAULT 'customer', phone TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, expires INTEGER);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, customer_id INTEGER, ref TEXT UNIQUE, device TEXT, symptom TEXT, status TEXT DEFAULT 'open', shipping TEXT);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, ticket_id INTEGER, author_id INTEGER, body TEXT, internal INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS estimates(id INTEGER PRIMARY KEY, ticket_id INTEGER, amount INTEGER, status TEXT DEFAULT 'sent');
CREATE TABLE IF NOT EXISTS attachments(id INTEGER PRIMARY KEY, ticket_id INTEGER, name TEXT, body BLOB);
CREATE TABLE IF NOT EXISTS vouchers(code TEXT PRIMARY KEY, amount INTEGER, used INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS credits(id INTEGER PRIMARY KEY, user_id INTEGER, amount INTEGER, reason TEXT);
CREATE TABLE IF NOT EXISTS loyalty(ticket_id INTEGER UNIQUE, user_id INTEGER, points INTEGER);
CREATE TABLE IF NOT EXISTS courier_events(id INTEGER PRIMARY KEY, ticket_id INTEGER, state TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS intake_events(id INTEGER PRIMARY KEY, ref TEXT, state TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS supplier_events(id INTEGER PRIMARY KEY, sku TEXT, eta TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS parts(id INTEGER PRIMARY KEY, sku TEXT, stock INTEGER, eta TEXT);
CREATE TABLE IF NOT EXISTS addresses(id INTEGER PRIMARY KEY, user_id INTEGER, label TEXT, street TEXT, city TEXT, zip TEXT);
CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY, user_id INTEGER, slot TEXT, branch TEXT, purpose TEXT, memo TEXT);
CREATE TABLE IF NOT EXISTS devices(id INTEGER PRIMARY KEY, user_id INTEGER, model TEXT, serial TEXT, color TEXT, memo TEXT);
CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, body TEXT, branch TEXT, score TEXT);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, user_id INTEGER, channel TEXT, topic TEXT, hour TEXT, memo TEXT);
CREATE TABLE IF NOT EXISTS wishes(id INTEGER PRIMARY KEY, user_id INTEGER, sku TEXT, memo TEXT, priority TEXT, branch TEXT);
CREATE TABLE IF NOT EXISTS contacts(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, phone TEXT, relation TEXT, memo TEXT);
CREATE TABLE IF NOT EXISTS drafts(id INTEGER PRIMARY KEY, user_id INTEGER, device TEXT, symptom TEXT, branch TEXT, memo TEXT);
`

const db = new DatabaseSync(config.dbPath)
db.exec(SCHEMA)

module.exports = {
  get: (sql, ...args) => db.prepare(sql).get(...args),
  all: (sql, ...args) => db.prepare(sql).all(...args),
  run: (sql, ...args) => db.prepare(sql).run(...args),
}
