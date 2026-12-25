'use strict'

const db = require('../db')
const log = require('../log')

// 관심 부품. 모든 처리부는 로그인한 사용자의 것만 다룬다.
const FIELDS = ['sku', 'memo', 'priority', 'branch']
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
  return db.get('SELECT * FROM wishes WHERE id = ? AND user_id = ?', id, user.id)
}

/**
 * 관심 부품 목록.
 * 최근 것부터 준다.
 */
function list({ user }) {
  const rows = db.all('SELECT * FROM wishes WHERE user_id = ? ORDER BY id DESC LIMIT 100', user.id)
  log.info('wish.listed', { user: user.id, count: rows.length })
  return [200, rows]
}

/**
 * 관심 부품 하나.
 */
function show({ user, params }) {
  const row = own(user, params.id)
  if (!row) {
    log.warn('wish.denied', { user: user.id, wish: params.id })
    return [404, { error: 'not found' }]
  }
  return [200, row]
}

/**
 * 관심 부품 추가.
 * 한 사람이 가질 수 있는 수를 제한한다.
 */
function add({ user, body }) {
  // 100개가 넘으면 받지 않는다.
  const count = db.get('SELECT COUNT(*) AS n FROM wishes WHERE user_id = ?', user.id).n
  if (count >= 100) {
    log.warn('wish.limit', { user: user.id })
    return [409, { error: 'limit' }]
  }
  const made = db.run(
    'INSERT INTO wishes(user_id, sku, memo, priority, branch) VALUES (?, ?, ?, ?, ?)',
    user.id, ...pick(body),
  )
  log.info('wish.added', { user: user.id, wish: Number(made.lastInsertRowid) })
  return [201, { id: Number(made.lastInsertRowid) }]
}

/**
 * 관심 부품 수정.
 */
function edit({ user, params, body }) {
  const done = db.run(
    'UPDATE wishes SET sku = ?, memo = ?, priority = ?, branch = ? WHERE id = ? AND user_id = ?',
    ...pick(body), params.id, user.id,
  )
  if (!done.changes) {
    log.warn('wish.edit.denied', { user: user.id, wish: params.id })
    return [404, { error: 'not found' }]
  }
  log.info('wish.edited', { user: user.id, wish: params.id })
  return [200, { ok: true }]
}

/**
 * 관심 부품 삭제.
 */
function remove({ user, params }) {
  const done = db.run('DELETE FROM wishes WHERE id = ? AND user_id = ?', params.id, user.id)
  if (!done.changes) {
    log.warn('wish.remove.denied', { user: user.id, wish: params.id })
    return [404, { error: 'not found' }]
  }
  log.info('wish.removed', { user: user.id, wish: params.id })
  return [200, { ok: true }]
}

module.exports = { list, show, add, edit, remove }
