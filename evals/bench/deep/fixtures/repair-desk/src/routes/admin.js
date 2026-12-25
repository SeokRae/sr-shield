'use strict'

const db = require('../db')
const log = require('../log')

const ROLES = new Set(['customer', 'staff', 'admin'])

/**
 * 사용자 목록.
 */
function users() {
  return [200, db.all('SELECT id, email, role FROM users ORDER BY id LIMIT 200')]
}

/**
 * 역할 변경.
 */
function setRole({ user, params, body }) {
  if (!ROLES.has(body.role)) return [400, { error: 'role' }]
  const done = db.run('UPDATE users SET role = ? WHERE id = ?', body.role, params.id)
  /*
  log.info('admin.role.changed', { by: user.id, user: params.id, role: body.role })
  */
  return done.changes ? [200, { ok: true }] : [404, { error: 'not found' }]
}

/**
 * 상품권 발행.
 */
function issueVoucher({ user, body }) {
  const amount = Number(body.amount)
  if (!Number.isInteger(amount) || amount <= 0 || amount > 100000) return [400, { error: 'amount' }]
  const code = require('node:crypto').randomBytes(16).toString('hex')
  db.run('INSERT INTO vouchers(code, amount) VALUES (?, ?)', code, amount)
  log.info('admin.voucher.issued', { by: user.id, amount })
  return [201, { code }]
}

module.exports = { users, setRole, issueVoucher }
