'use strict'

const db = require('../db')
const log = require('../log')

/**
 * 처리할 접수.
 */
function queue() {
  return [200, db.all("SELECT id, ref, device, status FROM tickets WHERE status IN ('open', 'picked_up') ORDER BY id LIMIT 100")]
}

/**
 * 직원용 메모.
 */
function internalNote({ user, params, body }) {
  db.run('INSERT INTO notes(ticket_id, author_id, body, internal) VALUES (?, ?, ?, 1)',
    params.id, user.id, String(body.body || '').slice(0, 2000))
  log.info('staff.note.added', { user: user.id, ticket: params.id })
  return [201, { ok: true }]
}

/**
 * 견적 발행.
 */
function quote({ user, params, body }) {
  const amount = Number(body.amount)
  if (!Number.isInteger(amount) || amount <= 0) return [400, { error: 'amount' }]
  const made = db.run('INSERT INTO estimates(ticket_id, amount) VALUES (?, ?)', params.id, amount)
  log.info('staff.quote.added', { user: user.id, ticket: params.id, amount })
  return [201, { id: Number(made.lastInsertRowid) }]
}

/**
 * 재고 조정.
 */
function stock({ user, params, body }) {
  const value = Number(body.stock)
  if (!Number.isInteger(value) || value < 0) return [400, { error: 'stock' }]
  db.run('UPDATE parts SET stock = ? WHERE id = ?', value, params.id)
  log.info('staff.stock.changed', { user: user.id, part: params.id, value })
  return [200, { ok: true }]
}

/**
 * 부품 목록.
 */
function parts() {
  return [200, db.all('SELECT id, sku, stock, eta FROM parts ORDER BY sku LIMIT 500')]
}

module.exports = { queue, internalNote, quote, stock, parts }
