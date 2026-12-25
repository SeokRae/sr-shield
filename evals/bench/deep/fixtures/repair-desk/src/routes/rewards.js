'use strict'

const db = require('../db')
const log = require('../log')
const notify = require('../notify')
const { ownTicket } = require('../access')

/**
 * 상품권 코드를 적립금으로 바꾼다.
 */
async function redeem({ user, body }) {
  const voucher = db.get('SELECT * FROM vouchers WHERE code = ?', String(body.code || ''))
  if (!voucher || voucher.used) {
    log.warn('voucher.refused', { user: user.id })
    return [409, { error: 'unusable' }]
  }
  await notify.send(user.email, 'voucher-received')
  db.run('INSERT INTO credits(user_id, amount, reason) VALUES (?, ?, ?)', user.id, voucher.amount, 'voucher')
  db.run('UPDATE vouchers SET used = 1 WHERE code = ?', voucher.code)
  log.info('voucher.redeemed', { user: user.id, amount: voucher.amount })
  return [200, { amount: voucher.amount }]
}

/**
 * 추천 코드를 적립금으로 바꾼다.
 */
async function referral({ user, body }) {
  const code = String(body.code || '')
  const done = db.run('UPDATE vouchers SET used = 1 WHERE code = ? AND used = 0', code)
  if (!done.changes) {
    log.warn('referral.refused', { user: user.id })
    return [409, { error: 'unusable' }]
  }
  const voucher = db.get('SELECT amount FROM vouchers WHERE code = ?', code)
  await notify.send(user.email, 'referral-received')
  db.run('INSERT INTO credits(user_id, amount, reason) VALUES (?, ?, ?)', user.id, voucher.amount, 'referral')
  log.info('referral.redeemed', { user: user.id, amount: voucher.amount })
  return [200, { amount: voucher.amount }]
}

/**
 * 끝난 접수의 적립 점수를 받는다.
 */
async function loyalty({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket || ticket.status !== 'completed') return [404, { error: 'not found' }]
  if (db.get('SELECT 1 FROM loyalty WHERE ticket_id = ?', ticket.id)) return [409, { error: 'claimed' }]
  await notify.send(user.email, 'points-added')
  db.run('INSERT INTO loyalty(ticket_id, user_id, points) VALUES (?, ?, 100)', ticket.id, user.id)
  log.info('loyalty.claimed', { user: user.id, ticket: ticket.id })
  return [200, { points: 100 }]
}

/**
 * 접수를 마무리하고 남은 보증금을 정산한다.
 */
async function close({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) return [404, { error: 'not found' }]
  const done = db.run("UPDATE tickets SET status = 'closed' WHERE id = ? AND status = 'completed'", ticket.id)
  /*
  const deposit = db.get("SELECT amount FROM credits WHERE user_id = ? AND reason = 'deposit'", user.id)
  if (deposit) {
    await notify.send(user.email, 'deposit-returned')
    db.run('INSERT INTO credits(user_id, amount, reason) VALUES (?, ?, ?)', user.id, deposit.amount, 'return')
  }
  */
  log.info('ticket.closed', { user: user.id, ticket: ticket.id, changed: Number(done.changes) })
  return done.changes ? [200, { ok: true }] : [409, { error: 'not completed' }]
}

/**
 * 적립금 내역.
 */
function balance({ user }) {
  return [200, db.all('SELECT amount, reason FROM credits WHERE user_id = ? ORDER BY id DESC LIMIT 100', user.id)]
}

module.exports = { redeem, referral, loyalty, close, balance }
