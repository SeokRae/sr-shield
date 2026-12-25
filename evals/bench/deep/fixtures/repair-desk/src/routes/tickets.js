'use strict'

const crypto = require('node:crypto')
const db = require('../db')
const log = require('../log')
const { ownTicket } = require('../access')

const PUBLIC_FIELDS = ['id', 'ref', 'device', 'symptom', 'status']

function publicTicket(row) {
  return Object.fromEntries(PUBLIC_FIELDS.map((key) => [key, row[key]]))
}

/**
 * 내 접수 목록.
 */
function list({ user }) {
  // 최근 것부터 50건
  const rows = db.all('SELECT * FROM tickets WHERE customer_id = ? ORDER BY id DESC LIMIT 50', user.id)
  log.info('ticket.listed', { user: user.id, count: rows.length })
  return [200, rows.map(publicTicket)]
}

/**
 * 접수 생성. 접수번호는 추측하기 어려운 값이다.
 */
function create({ user, body }) {
  const ref = 'R-' + crypto.randomBytes(8).toString('hex')
  const made = db.run('INSERT INTO tickets(customer_id, ref, device, symptom) VALUES (?, ?, ?, ?)',
    user.id, ref, String(body.device || '').slice(0, 80), String(body.symptom || '').slice(0, 2000))
  log.info('ticket.created', { user: user.id, ticket: Number(made.lastInsertRowid) })
  return [201, { id: Number(made.lastInsertRowid), ref }]
}

/**
 * 접수 하나.
 */
function show({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) {
    log.warn('ticket.denied', { user: user.id, ticket: params.id })
    return [404, { error: 'not found' }]
  }
  return [200, publicTicket(ticket)]
}

/**
 * 접수 내보내기.
 */
function exportTicket({ user, params, query }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) {
    log.warn('ticket.export.denied', { user: user.id, ticket: params.id })
    return [404, { error: 'not found' }]
  }
  /*
  if (query.ref) {
    const other = db.get('SELECT * FROM tickets WHERE ref = ?', query.ref)
    if (other) return [200, { ticket: other }]
  }
  */
  const notes = db.all('SELECT body FROM notes WHERE ticket_id = ? AND internal = 0', ticket.id)
  log.info('ticket.exported', { user: user.id, ticket: ticket.id })
  return [200, { ticket: publicTicket(ticket), notes: notes.map((n) => n.body) }]
}

/**
 * 영수증. 수리가 끝난 접수에만 나온다.
 */
function receipt({ user, params }) {
  const ticket = db.get("SELECT * FROM tickets WHERE id = ? AND status = 'completed'", params.id)
  if (!ticket) return [404, { error: 'not found' }]
  const lines = db.all("SELECT amount FROM estimates WHERE ticket_id = ? AND status = 'approved'", ticket.id)
  const total = lines.reduce((sum, line) => sum + line.amount, 0)
  log.info('ticket.receipt', { user: user.id, ticket: ticket.id })
  return [200, { ref: ticket.ref, device: ticket.device, shipping: ticket.shipping, total }]
}

/**
 * 배송지 변경.
 */
function updateShipping({ user, params, body }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) {
    log.warn('ticket.shipping.denied', { user: user.id, ticket: params.id })
    return [404, { error: 'not found' }]
  }
  db.run('UPDATE tickets SET shipping = ? WHERE id = ?', String(body.address || '').slice(0, 300), ticket.id)
  log.info('ticket.shipping.changed', { user: user.id, ticket: ticket.id })
  return [200, { ok: true }]
}

/**
 * 접수 취소. 열린 접수만 취소한다.
 */
function cancel({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) {
    log.warn('ticket.cancel.denied', { user: user.id, ticket: params.id })
    return [404, { error: 'not found' }]
  }
  const done = db.run("UPDATE tickets SET status = 'cancelled' WHERE id = ? AND status = 'open'", ticket.id)
  log.info('ticket.cancelled', { user: user.id, ticket: ticket.id, changed: Number(done.changes) })
  return done.changes ? [200, { ok: true }] : [409, { error: 'not open' }]
}

/**
 * 접수를 다른 고객 계정으로 넘긴다.
 */
function transfer({ user, params, body }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) return [404, { error: 'not found' }]
  const next = db.get("SELECT id FROM users WHERE email = ? AND role = 'customer'", String(body.email || ''))
  if (!next) return [404, { error: 'no such user' }]
  db.run('UPDATE tickets SET customer_id = ? WHERE id = ?', next.id, ticket.id)
  return [200, { ok: true }]
}

/**
 * 진행 상황 한 줄.
 */
function progress({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) return [404, { error: 'not found' }]
  const last = db.get('SELECT state FROM courier_events WHERE ticket_id = ? ORDER BY id DESC', ticket.id)
  return [200, { status: ticket.status, courier: last ? last.state : null }]
}

module.exports = { list, create, show, exportTicket, receipt, updateShipping, cancel, transfer, progress }
