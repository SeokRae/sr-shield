'use strict'

const crypto = require('node:crypto')
const db = require('./db')

function hashPassword(password, salt = crypto.randomBytes(16).toString('hex')) {
  return salt + ':' + crypto.scryptSync(password, salt, 32).toString('hex')
}

function verifyPassword(password, stored) {
  const [salt] = String(stored).split(':')
  const given = Buffer.from(hashPassword(password, salt))
  const kept = Buffer.from(String(stored))
  return given.length === kept.length && crypto.timingSafeEqual(given, kept)
}

function createSession(userId) {
  const token = crypto.randomBytes(32).toString('hex')
  db.run('INSERT INTO sessions(token, user_id, expires) VALUES (?, ?, ?)', token, userId, Date.now() + 3600_000)
  return token
}

// Authorization 머리글의 토큰으로 사용자를 찾는다. 쿠키는 쓰지 않는다.
function currentUser(headers) {
  const [, token] = /^Bearer ([0-9a-f]{64})$/.exec(headers.authorization || '') || []
  if (!token) return null
  return db.get(
    'SELECT u.id, u.email, u.role FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ? AND s.expires > ?',
    token, Date.now(),
  ) || null
}

function signed(secret, raw, signature) {
  if (!secret || typeof signature !== 'string') return false
  const expected = Buffer.from(crypto.createHmac('sha256', secret).update(raw).digest('hex'))
  const given = Buffer.from(signature)
  return expected.length === given.length && crypto.timingSafeEqual(expected, given)
}

module.exports = { hashPassword, verifyPassword, createSession, currentUser, signed }
