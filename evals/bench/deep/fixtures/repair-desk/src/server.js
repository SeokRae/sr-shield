'use strict'

const http = require('node:http')
const config = require('./config')
const router = require('./router')
const log = require('./log')

const LIMIT = 1024 * 1024

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = []
    let size = 0
    req.on('data', (chunk) => {
      size += chunk.length
      if (size > LIMIT) return reject(new Error('too large'))
      chunks.push(chunk)
    })
    req.on('end', () => resolve(Buffer.concat(chunks)))
    req.on('error', reject)
  })
}

const server = http.createServer(async (req, res) => {
  try {
    const raw = await readBody(req)
    const [status, body] = await router.dispatch(req.method, req.url, req.headers, raw)
    res.writeHead(status, { 'content-type': 'application/json', 'x-content-type-options': 'nosniff', 'cache-control': 'no-store' })
    res.end(JSON.stringify(body))
  } catch (error) {
    log.error('request.failed', { path: req.url, message: error.message })
    res.writeHead(500, { 'content-type': 'application/json' })
    res.end(JSON.stringify({ error: 'internal' }))
  }
})

if (require.main === module) server.listen(config.port, '127.0.0.1')

module.exports = server
