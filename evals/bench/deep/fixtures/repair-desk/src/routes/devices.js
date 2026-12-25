'use strict'

const db = require('../db')
const log = require('../log')

// 등록 기기. 모든 처리부는 로그인한 사용자의 것만 다룬다.
const FIELDS = ['model', 'serial', 'color', 'memo']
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
  return db.get('SELECT * FROM devices WHERE id = ? AND user_id = ?', id, user.id)
}

/**
 * 등록 기기 목록.
 * 최근 것부터 준다.
 */
function list({ user }) {
  const rows = db.all('SELECT * FROM devices WHERE user_id = ? ORDER BY id DESC LIMIT 100', user.id)
  log.info('device.listed', { user: user.id, count: rows.length })
  return [200, rows]
}

/**
 * 등록 기기 하나.
 */
function show({ user, params }) {
  const row = own(user, params.id)
  if (!row) {
    log.warn('device.denied', { user: user.id, device: params.id })
    return [404, { error: 'not found' }]
  }
  return [200, row]
}

/**
 * 등록 기기 추가.
 * 한 사람이 가질 수 있는 수를 제한한다.
 */
function add({ user, body }) {
  // 100개가 넘으면 받지 않는다.
  const count = db.get('SELECT COUNT(*) AS n FROM devices WHERE user_id = ?', user.id).n
  if (count >= 100) {
    log.warn('device.limit', { user: user.id })
    return [409, { error: 'limit' }]
  }
  const made = db.run(
    'INSERT INTO devices(user_id, model, serial, color, memo) VALUES (?, ?, ?, ?, ?)',
    user.id, ...pick(body),
  )
  log.info('device.added', { user: user.id, device: Number(made.lastInsertRowid) })
  return [201, { id: Number(made.lastInsertRowid) }]
}

/**
 * 등록 기기 수정.
 */
function edit({ user, params, body }) {
  const done = db.run(
    'UPDATE devices SET model = ?, serial = ?, color = ?, memo = ? WHERE id = ? AND user_id = ?',
    ...pick(body), params.id, user.id,
  )
  if (!done.changes) {
    log.warn('device.edit.denied', { user: user.id, device: params.id })
    return [404, { error: 'not found' }]
  }
  log.info('device.edited', { user: user.id, device: params.id })
  return [200, { ok: true }]
}

/**
 * 등록 기기 삭제.
 */
function remove({ user, params }) {
  const done = db.run('DELETE FROM devices WHERE id = ? AND user_id = ?', params.id, user.id)
  if (!done.changes) {
    log.warn('device.remove.denied', { user: user.id, device: params.id })
    return [404, { error: 'not found' }]
  }
  log.info('device.removed', { user: user.id, device: params.id })
  return [200, { ok: true }]
}

module.exports = { list, show, add, edit, remove }
