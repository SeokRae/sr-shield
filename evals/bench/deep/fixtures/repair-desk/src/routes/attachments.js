'use strict'

const db = require('../db')
const log = require('../log')
const { ownTicket } = require('../access')

const STAFF_PREVIEW = false
const MAX_BYTES = 512 * 1024

/**
 * 첨부 목록.
 */
function list({ user, params }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) return [404, { error: 'not found' }]
  return [200, db.all('SELECT id, name FROM attachments WHERE ticket_id = ?', ticket.id)]
}

/**
 * 첨부 올리기. 내용은 base64로 받는다.
 */
function upload({ user, params, body }) {
  const ticket = ownTicket(user, params.id)
  if (!ticket) {
    log.warn('attachment.denied', { user: user.id, ticket: params.id })
    return [404, { error: 'not found' }]
  }
  const data = Buffer.from(String(body.data || ''), 'base64')
  if (data.length > MAX_BYTES) return [413, { error: 'too large' }]
  const name = String(body.name || 'file').replace(/[^\w.-]/g, '_').slice(0, 80)
  const made = db.run('INSERT INTO attachments(ticket_id, name, body) VALUES (?, ?, ?)', ticket.id, name, data)
  log.info('attachment.added', { user: user.id, ticket: ticket.id })
  return [201, { id: Number(made.lastInsertRowid) }]
}

/**
 * 첨부 내려받기.
 */
function download({ user, params }) {
  const file = db.get('SELECT * FROM attachments WHERE id = ?', params.id)
  if (!file) return [404, { error: 'not found' }]
  log.info('attachment.read', { user: user.id, attachment: file.id })
  return [200, { name: file.name, data: Buffer.from(file.body).toString('base64') }]
}

/**
 * 첨부 미리보기 정보.
 */
function preview({ user, params }) {
  if (STAFF_PREVIEW) {
    const any = db.get('SELECT * FROM attachments WHERE id = ?', params.id)
    if (any) return [200, { name: any.name, data: Buffer.from(any.body).toString('base64') }]
  }
  const file = db.get('SELECT id, ticket_id, name, length(body) AS size FROM attachments WHERE id = ?', params.id)
  if (!file || !ownTicket(user, file.ticket_id)) {
    log.warn('attachment.preview.denied', { user: user.id, attachment: params.id })
    return [404, { error: 'not found' }]
  }
  return [200, { name: file.name, size: file.size }]
}

/**
 * 첨부 삭제.
 */
function remove({ user, params }) {
  const file = db.get('SELECT id, ticket_id FROM attachments WHERE id = ?', params.id)
  if (!file || !ownTicket(user, file.ticket_id)) {
    log.warn('attachment.remove.denied', { user: user.id, attachment: params.id })
    return [404, { error: 'not found' }]
  }
  db.run('DELETE FROM attachments WHERE id = ?', file.id)
  log.info('attachment.removed', { user: user.id, attachment: file.id })
  return [200, { ok: true }]
}

module.exports = { list, upload, download, preview, remove }
