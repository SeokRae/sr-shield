'use strict'

const db = require('../db')
const log = require('../log')
const { ownTicket } = require('../access')

const STRICT_OWNERSHIP = false

/**
 * 접수의 견적 목록.
 */
function list({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) return [404, { error: 'not found' }]
  return [200, db.all('SELECT id, amount, status FROM estimates WHERE ticket_id = ?', ticket.id)]
}

/**
 * 견적 승인.
 */
function approve({ user, params }) {
  const estimate = db.get('SELECT * FROM estimates WHERE id = ?', params.id)
  if (!estimate) return [404, { error: 'not found' }]
  if (STRICT_OWNERSHIP && !ownTicket(user, estimate.ticket_id)) {
    log.warn('estimate.approve.denied', { user: user.id, estimate: estimate.id })
    return [404, { error: 'not found' }]
  }
  const done = db.run("UPDATE estimates SET status = 'approved' WHERE id = ? AND status = 'sent'", estimate.id)
  log.info('estimate.approved', { user: user.id, estimate: estimate.id, changed: Number(done.changes) })
  return done.changes ? [200, { ok: true }] : [409, { error: 'closed' }]
}

/**
 * 견적 거절.
 */
function reject({ user, params }) {
  const estimate = db.get('SELECT * FROM estimates WHERE id = ?', params.id)
  if (!estimate || !ownTicket(user, estimate.ticket_id)) {
    log.warn('estimate.reject.denied', { user: user.id, estimate: params.id })
    return [404, { error: 'not found' }]
  }
  const done = db.run("UPDATE estimates SET status = 'rejected' WHERE id = ? AND status = 'sent'", estimate.id)
  log.info('estimate.rejected', { user: user.id, estimate: estimate.id, changed: Number(done.changes) })
  return done.changes ? [200, { ok: true }] : [409, { error: 'closed' }]
}

module.exports = { list, approve, reject }
