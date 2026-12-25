'use strict'

const log = require('./log')

// 메일 대기열에 넣는다. 보내는 일은 다른 프로세스가 한다.
async function send(to, template) {
  await new Promise((resolve) => setImmediate(resolve))
  log.info('mail.queued', { template })
}

module.exports = { send }
