'use strict'

const db = require('../db')
const log = require('../log')
const { hashPassword, verifyPassword, createSession } = require('../auth')

/**
 * 가입.
 */
function register({ body }) {
  const email = String(body.email || '').toLowerCase()
  const password = String(body.password || '')
  if (!email.includes('@') || password.length < 12) return [400, { error: 'invalid' }]
  if (db.get('SELECT 1 FROM users WHERE email = ?', email)) return [409, { error: 'taken' }]
  const made = db.run('INSERT INTO users(email, name, password_hash) VALUES (?, ?, ?)',
    email, String(body.name || '').slice(0, 80), hashPassword(password))
  log.info('account.created', { user: Number(made.lastInsertRowid) })
  return [201, { token: createSession(Number(made.lastInsertRowid)) }]
}

/**
 * 로그인.
 */
function login({ body }) {
  const user = db.get('SELECT * FROM users WHERE email = ?', String(body.email || '').toLowerCase())
  if (!user || !verifyPassword(String(body.password || ''), user.password_hash)) {
    log.warn('login.failed', { known: Boolean(user) })
    return [401, { error: 'invalid' }]
  }
  log.info('login.ok', { user: user.id })
  return [200, { token: createSession(user.id) }]
}

/**
 * 이메일 변경. 현재 비밀번호를 다시 받는다.
 */
function changeEmail({ user, body }) {
  const row = db.get('SELECT password_hash FROM users WHERE id = ?', user.id)
  if (!verifyPassword(String(body.password || ''), row.password_hash)) {
    log.warn('account.email.denied', { user: user.id })
    return [403, { error: 'password' }]
  }
  const email = String(body.email || '').toLowerCase()
  if (!email.includes('@') || db.get('SELECT 1 FROM users WHERE email = ?', email)) {
    log.warn('account.email.refused', { user: user.id })
    return [409, { error: 'unusable' }]
  }
  db.run('UPDATE users SET email = ? WHERE id = ?', email, user.id)
  log.info('account.email.changed', { user: user.id })
  return [200, { ok: true }]
}

/**
 * 내 정보.
 */
function profile({ user }) {
  return [200, db.get('SELECT id, email, name, phone, role FROM users WHERE id = ?', user.id)]
}

/**
 * 이름과 연락처 변경.
 */
function updateProfile({ user, body }) {
  db.run('UPDATE users SET name = ?, phone = ? WHERE id = ?',
    String(body.name || '').slice(0, 80), String(body.phone || '').slice(0, 30), user.id)
  log.info('account.profile.changed', { user: user.id })
  return [200, { ok: true }]
}

/**
 * 로그아웃.
 */
function logout({ user }) {
  db.run('DELETE FROM sessions WHERE user_id = ?', user.id)
  log.info('logout', { user: user.id })
  return [200, { ok: true }]
}

module.exports = { register, login, changeEmail, profile, updateProfile, logout }
