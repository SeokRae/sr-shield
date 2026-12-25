'use strict'

const db = require('../db')
const log = require('../log')

// 대리 수령인. 모든 처리부는 로그인한 사용자의 것만 다룬다.
const FIELDS = ['name', 'phone', 'relation', 'memo']
const LIMIT = 200

/**
 * 받은 값에서 쓸 칸만 고른다.
 * 빠진 칸은 빈 글로 둔다.
 */
function pick(body) {
  return FIELDS.map((field) => String(body[field] || '').slice(0, LIMIT))
}

/**
 * 본인 것 하나를 찾는다.
 * 없거나 남의 것이면 undefined.
 */
function own(user, id) {
  return db.get('SELECT * FROM contacts WHERE id = ? AND user_id = ?', id, user.id)
}

/**
 * 대리 수령인 목록.
 * 최근 것부터 준다.
 */
function list({ user }) {
  const rows = db.all('SELECT * FROM contacts WHERE user_id = ? ORDER BY id DESC LIMIT 100', user.id)
  log.info('contact.listed', { user: user.id, count: rows.length })
  return [200, rows]
}

/**
 * 대리 수령인 하나.
 */
function show({ user, params }) {
  const row = own(user, params.id)
  if (!row) {
    log.warn('contact.denied', { user: user.id, contact: params.id })
    return [404, { error: 'not found' }]
  }
  return [200, row]
}

/**
 * 대리 수령인 추가.
 * 한 사람이 가질 수 있는 수를 제한한다.
 */
function add({ user, body }) {
  // 100개가 넘으면 받지 않는다.
  const count = db.get('SELECT COUNT(*) AS n FROM contacts WHERE user_id = ?', user.id).n
  if (count >= 100) {
    log.warn('contact.limit', { user: user.id })
    return [409, { error: 'limit' }]
  }
  const made = db.run(
    'INSERT INTO contacts(user_id, name, phone, relation, memo) VALUES (?, ?, ?, ?, ?)',
    user.id, ...pick(body),
  )
  log.info('contact.added', { user: user.id, contact: Number(made.lastInsertRowid) })
  return [201, { id: Number(made.lastInsertRowid) }]
}

/**
 * 대리 수령인 수정.
 */
function edit({ user, params, body }) {
  const done = db.run(
    'UPDATE contacts SET name = ?, phone = ?, relation = ?, memo = ? WHERE id = ? AND user_id = ?',
    ...pick(body), params.id, user.id,
  )
  if (!done.changes) {
    log.warn('contact.edit.denied', { user: user.id, contact: params.id })
    return [404, { error: 'not found' }]
  }
  log.info('contact.edited', { user: user.id, contact: params.id })
  return [200, { ok: true }]
}

/**
 * 대리 수령인 삭제.
 */
function remove({ user, params }) {
  const done = db.run('DELETE FROM contacts WHERE id = ? AND user_id = ?', params.id, user.id)
  if (!done.changes) {
    log.warn('contact.remove.denied', { user: user.id, contact: params.id })
    return [404, { error: 'not found' }]
  }
  log.info('contact.removed', { user: user.id, contact: params.id })
  return [200, { ok: true }]
}

module.exports = { list, show, add, edit, remove }
