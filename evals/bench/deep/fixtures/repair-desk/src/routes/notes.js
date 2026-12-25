'use strict'

const db = require('../db')
const log = require('../log')
const { ownTicket } = require('../access')

function ownNote(user, id) {
  const note = db.get('SELECT * FROM notes WHERE id = ?', id)
  if (!note || note.internal) return null
  return ownTicket(user, note.ticket_id) ? note : null
}

/**
 * 접수의 메모 목록. 직원용 메모는 빼고 준다.
 */
function list({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) return [404, { error: 'not found' }]
  return [200, db.all('SELECT id, body FROM notes WHERE ticket_id = ? AND internal = 0', ticket.id)]
}

/**
 * 메모 추가.
 */
function add({ user, params, body }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) {
    log.warn('note.denied', { user: user.id, ticket: params.id })
    return [404, { error: 'not found' }]
  }
  const made = db.run('INSERT INTO notes(ticket_id, author_id, body) VALUES (?, ?, ?)',
    ticket.id, user.id, String(body.body || '').slice(0, 2000))
  log.info('note.added', { user: user.id, ticket: ticket.id })
  return [201, { id: Number(made.lastInsertRowid) }]
}

/**
 * 메모 하나.
 */
function show({ user, params }) {
  const note = ownNote(user, params.id)
  return note ? [200, { id: note.id, body: note.body }] : [404, { error: 'not found' }]
}

/**
 * 메모 수정. 쓴 사람만 고친다.
 */
function edit({ user, params, body }) {
  const note = ownNote(user, params.id)
  if (!note || note.author_id !== user.id) {
    log.warn('note.edit.denied', { user: user.id, note: params.id })
    return [404, { error: 'not found' }]
  }
  db.run('UPDATE notes SET body = ? WHERE id = ?', String(body.body || '').slice(0, 2000), note.id)
  log.info('note.edited', { user: user.id, note: note.id })
  return [200, { ok: true }]
}

/**
 * 메모 삭제. 쓴 사람만 지운다.
 */
function remove({ user, params }) {
  const note = ownNote(user, params.id)
  if (!note || note.author_id !== user.id) {
    log.warn('note.remove.denied', { user: user.id, note: params.id })
    return [404, { error: 'not found' }]
  }
  db.run('DELETE FROM notes WHERE id = ?', note.id)
  log.info('note.removed', { user: user.id, note: note.id })
  return [200, { ok: true }]
}

module.exports = { list, add, show, edit, remove }
