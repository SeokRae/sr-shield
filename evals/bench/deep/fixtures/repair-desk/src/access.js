'use strict'

const db = require('./db')

// 고객은 자기 접수만, 직원과 관리자는 모든 접수를 본다.
function ownTicket(user, id) {
  if (user.role === 'staff' || user.role === 'admin') return db.get('SELECT * FROM tickets WHERE id = ?', id)
  return db.get('SELECT * FROM tickets WHERE id = ? AND customer_id = ?', id, user.id)
}

module.exports = { ownTicket }
