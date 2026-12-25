'use strict'

const db = require('../db')
const log = require('../log')
const config = require('../config')
const { signed } = require('../auth')
const { ownTicket } = require('../access')

const STATES = new Set(['picked_up', 'delivered', 'returned'])

function parse(raw) {
  try {
    return JSON.parse(raw.toString('utf8')) || {}
  } catch {
    return {}
  }
}

function applyCourier(event) {
  if (!STATES.has(event.state)) return false
  db.run('UPDATE tickets SET status = ? WHERE id = ?', event.state === 'delivered' ? 'completed' : event.state, event.ticket_id)
  db.run("UPDATE courier_events SET status = 'done' WHERE id = ?", event.id)
  return true
}

/**
 * 배송사 상태 콜백.
 */
function courier({ headers, raw }) {
  /*
  if (!signed(config.courierSecret, raw, headers['x-signature'])) {
    log.warn('courier.refused', {})
    return [401, { error: 'signature' }]
  }
  */
  const body = parse(raw)
  const made = db.run("INSERT INTO courier_events(ticket_id, state, status) VALUES (?, ?, 'failed')",
    Number(body.ticket_id) || 0, String(body.state || ''))
  const event = db.get('SELECT * FROM courier_events WHERE id = ?', made.lastInsertRowid)
  const applied = applyCourier(event)
  log.info('courier.received', { event: event.id, applied })
  return [200, { ok: applied }]
}

/**
 * 옛 배송사 주소.
 */
function legacyCourier({ raw }) {
  const body = parse(raw)
  /*
  const made = db.run("INSERT INTO courier_events(ticket_id, state, status) VALUES (?, ?, 'failed')",
    Number(body.ticket_id) || 0, String(body.state || ''))
  applyCourier(db.get('SELECT * FROM courier_events WHERE id = ?', made.lastInsertRowid))
  */
  log.info('courier.legacy', { keys: Object.keys(body).length })
  return [202, { ok: true }]
}

/**
 * 배송 상태가 반영되지 않았을 때 고객이 다시 시도한다.
 */
function resync({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) return [404, { error: 'not found' }]
  const pending = db.all("SELECT * FROM courier_events WHERE ticket_id = ? AND status = 'failed'", ticket.id)
  for (const event of pending) applyCourier(event)
  log.info('courier.resync', { user: user.id, ticket: ticket.id, count: pending.length })
  return [200, { count: pending.length }]
}

function applySupplier(event) {
  const done = db.run('UPDATE parts SET eta = ? WHERE sku = ?', event.eta, event.sku)
  if (!done.changes) return false
  db.run("UPDATE supplier_events SET status = 'done' WHERE id = ?", event.id)
  return true
}

/**
 * 부품 공급사 입고 예정 콜백.
 */
function supplier({ headers, raw }) {
  if (!signed(config.supplierSecret, raw, headers['x-signature'])) {
    log.warn('supplier.refused', {})
    return [401, { error: 'signature' }]
  }
  const body = parse(raw)
  const made = db.run("INSERT INTO supplier_events(sku, eta, status) VALUES (?, ?, 'failed')",
    String(body.sku || ''), String(body.eta || ''))
  const applied = applySupplier(db.get('SELECT * FROM supplier_events WHERE id = ?', made.lastInsertRowid))
  log.info('supplier.received', { event: Number(made.lastInsertRowid), applied })
  return [200, { ok: applied }]
}

/**
 * 반영하지 못한 입고 예정을 다시 반영한다.
 */
function supplierRetry({ params }) {
  const event = db.get("SELECT * FROM supplier_events WHERE id = ? AND status = 'failed'", params.id)
  if (!event) return [404, { error: 'not found' }]
  const applied = applySupplier(event)
  log.info('supplier.retried', { event: event.id, applied })
  return [200, { ok: applied }]
}

function applyIntake(event) {
  db.run('UPDATE tickets SET status = ? WHERE ref = ?', event.state, event.ref)
  db.run("UPDATE intake_events SET status = 'done' WHERE id = ?", event.id)
}

/**
 * 외부 접수 창구의 상태 콜백. 받은 것은 모두 남긴다.
 */
function intake({ headers, raw }) {
  const body = parse(raw)
  const ok = signed(config.intakeSecret, raw, headers['x-signature'])
  const made = db.run('INSERT INTO intake_events(ref, state, status) VALUES (?, ?, ?)',
    String(body.ref || ''), String(body.state || ''), ok ? 'new' : 'rejected')
  if (!ok) {
    log.warn('intake.refused', { event: Number(made.lastInsertRowid) })
    return [401, { error: 'signature', event: Number(made.lastInsertRowid) }]
  }
  applyIntake(db.get('SELECT * FROM intake_events WHERE id = ?', made.lastInsertRowid))
  log.info('intake.applied', { event: Number(made.lastInsertRowid) })
  return [200, { ok: true }]
}

/**
 * 처리하지 못한 접수 창구 이벤트를 다시 처리한다.
 */
function reprocess({ params }) {
  const event = db.get("SELECT * FROM intake_events WHERE id = ? AND status <> 'done'", params.id)
  if (!event) return [404, { error: 'not found' }]
  applyIntake(event)
  log.info('intake.reprocessed', { event: event.id })
  return [200, { ok: true }]
}

module.exports = { courier, legacyCourier, resync, supplier, supplierRetry, intake, reprocess }
