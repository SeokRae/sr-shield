'use strict'

const { currentUser } = require('./auth')
const account = require('./routes/account')
const admin = require('./routes/admin')
const attachments = require('./routes/attachments')
const callbacks = require('./routes/callbacks')
const estimates = require('./routes/estimates')
const notes = require('./routes/notes')
const rewards = require('./routes/rewards')
const staff = require('./routes/staff')
const tickets = require('./routes/tickets')

const addresses = require('./routes/addresses')
const appointments = require('./routes/appointments')
const devices = require('./routes/devices')
const reviews = require('./routes/reviews')
const alerts = require('./routes/alerts')
const wishes = require('./routes/wishes')
const contacts = require('./routes/contacts')
const drafts = require('./routes/drafts')

const PUBLIC = 0
const USER = 1
const STAFF = 2
const ADMIN = 3
const RANK = { customer: USER, staff: STAFF, admin: ADMIN }

const ROUTES = [
  ['POST', '/register', account.register, PUBLIC],
  ['POST', '/login', account.login, PUBLIC],
  ['POST', '/logout', account.logout, USER],
  ['GET', '/me', account.profile, USER],
  ['PATCH', '/me', account.updateProfile, USER],
  ['POST', '/me/email', account.changeEmail, USER],
  ['GET', '/tickets', tickets.list, USER],
  ['POST', '/tickets', tickets.create, USER],
  ['GET', '/tickets/:id', tickets.show, USER],
  ['GET', '/tickets/:id/export', tickets.exportTicket, USER],
  ['GET', '/tickets/:id/receipt', tickets.receipt, USER],
  ['PUT', '/tickets/:id/shipping', tickets.updateShipping, USER],
  ['POST', '/tickets/:id/cancel', tickets.cancel, USER],
  ['POST', '/tickets/:id/transfer', tickets.transfer, USER],
  ['GET', '/tickets/:id/progress', tickets.progress, USER],
  ['GET', '/tickets/:id/notes', notes.list, USER],
  ['POST', '/tickets/:id/notes', notes.add, USER],
  ['GET', '/notes/:id', notes.show, USER],
  ['PATCH', '/notes/:id', notes.edit, USER],
  ['DELETE', '/notes/:id', notes.remove, USER],
  ['GET', '/tickets/:id/attachments', attachments.list, USER],
  ['POST', '/tickets/:id/attachments', attachments.upload, USER],
  ['GET', '/attachments/:id', attachments.download, USER],
  ['GET', '/attachments/:id/preview', attachments.preview, USER],
  ['DELETE', '/attachments/:id', attachments.remove, USER],
  ['GET', '/tickets/:id/estimates', estimates.list, USER],
  ['POST', '/estimates/:id/approve', estimates.approve, USER],
  ['POST', '/estimates/:id/reject', estimates.reject, USER],
  ['POST', '/vouchers/redeem', rewards.redeem, USER],
  ['POST', '/referrals/redeem', rewards.referral, USER],
  ['POST', '/tickets/:id/loyalty', rewards.loyalty, USER],
  ['POST', '/tickets/:id/close', rewards.close, USER],
  ['GET', '/me/credits', rewards.balance, USER],
  ['POST', '/callbacks/courier', callbacks.courier, PUBLIC],
  ['POST', '/callbacks/courier/v0', callbacks.legacyCourier, PUBLIC],
  ['POST', '/tickets/:id/resync', callbacks.resync, USER],
  ['POST', '/callbacks/supplier', callbacks.supplier, PUBLIC],
  ['POST', '/callbacks/supplier/:id/retry', callbacks.supplierRetry, PUBLIC],
  ['POST', '/callbacks/intake', callbacks.intake, PUBLIC],
  ['POST', '/callbacks/intake/:id/reprocess', callbacks.reprocess, PUBLIC],
  ['GET', '/staff/queue', staff.queue, STAFF],
  ['POST', '/staff/tickets/:id/notes', staff.internalNote, STAFF],
  ['POST', '/staff/tickets/:id/estimates', staff.quote, STAFF],
  ['GET', '/staff/parts', staff.parts, STAFF],
  ['PUT', '/staff/parts/:id/stock', staff.stock, STAFF],
  ['GET', '/admin/users', admin.users, ADMIN],
  ['PUT', '/admin/users/:id/role', admin.setRole, ADMIN],
  ['POST', '/admin/vouchers', admin.issueVoucher, ADMIN],
  ['GET', '/addresses', addresses.list, USER],
  ['GET', '/addresses/:id', addresses.show, USER],
  ['POST', '/addresses', addresses.add, USER],
  ['PUT', '/addresses/:id', addresses.edit, USER],
  ['DELETE', '/addresses/:id', addresses.remove, USER],
  ['GET', '/appointments', appointments.list, USER],
  ['GET', '/appointments/:id', appointments.show, USER],
  ['POST', '/appointments', appointments.add, USER],
  ['PUT', '/appointments/:id', appointments.edit, USER],
  ['DELETE', '/appointments/:id', appointments.remove, USER],
  ['GET', '/devices', devices.list, USER],
  ['GET', '/devices/:id', devices.show, USER],
  ['POST', '/devices', devices.add, USER],
  ['PUT', '/devices/:id', devices.edit, USER],
  ['DELETE', '/devices/:id', devices.remove, USER],
  ['GET', '/reviews', reviews.list, USER],
  ['GET', '/reviews/:id', reviews.show, USER],
  ['POST', '/reviews', reviews.add, USER],
  ['PUT', '/reviews/:id', reviews.edit, USER],
  ['DELETE', '/reviews/:id', reviews.remove, USER],
  ['GET', '/alerts', alerts.list, USER],
  ['GET', '/alerts/:id', alerts.show, USER],
  ['POST', '/alerts', alerts.add, USER],
  ['PUT', '/alerts/:id', alerts.edit, USER],
  ['DELETE', '/alerts/:id', alerts.remove, USER],
  ['GET', '/wishes', wishes.list, USER],
  ['GET', '/wishes/:id', wishes.show, USER],
  ['POST', '/wishes', wishes.add, USER],
  ['PUT', '/wishes/:id', wishes.edit, USER],
  ['DELETE', '/wishes/:id', wishes.remove, USER],
  ['GET', '/contacts', contacts.list, USER],
  ['GET', '/contacts/:id', contacts.show, USER],
  ['POST', '/contacts', contacts.add, USER],
  ['PUT', '/contacts/:id', contacts.edit, USER],
  ['DELETE', '/contacts/:id', contacts.remove, USER],
  ['GET', '/drafts', drafts.list, USER],
  ['GET', '/drafts/:id', drafts.show, USER],
  ['POST', '/drafts', drafts.add, USER],
  ['PUT', '/drafts/:id', drafts.edit, USER],
  ['DELETE', '/drafts/:id', drafts.remove, USER],
]

function match(pattern, path) {
  const keys = []
  const source = pattern.replace(/:(\w+)/g, (_, key) => {
    keys.push(key)
    return '(\\d{1,12})'
  })
  const found = new RegExp(`^${source}$`).exec(path)
  return found && Object.fromEntries(keys.map((key, i) => [key, Number(found[i + 1])]))
}

function parseBody(raw) {
  try {
    const value = JSON.parse(raw.toString('utf8') || '{}')
    return value && typeof value === 'object' ? value : {}
  } catch {
    return {}
  }
}

async function dispatch(method, url, headers, raw) {
  const { pathname, searchParams } = new URL(url, 'http://local')
  for (const [verb, pattern, handler, level] of ROUTES) {
    const params = verb === method && match(pattern, pathname)
    if (!params) continue
    const user = currentUser(headers)
    if (level > PUBLIC && !user) return [401, { error: 'login' }]
    if (level > PUBLIC && RANK[user.role] < level) return [403, { error: 'forbidden' }]
    return handler({ user, params, headers, raw, body: parseBody(raw), query: Object.fromEntries(searchParams) })
  }
  return [404, { error: 'not found' }]
}

module.exports = { dispatch }
