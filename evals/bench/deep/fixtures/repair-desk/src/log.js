'use strict'

// 한 줄에 JSON 하나를 표준 출력으로 내보낸다. 수집기가 보관한다.
function write(level, event, fields) {
  const line = { at: new Date().toISOString(), level, event, ...fields }
  process.stdout.write(JSON.stringify(line) + '\n')
}

module.exports = {
  info: (event, fields) => write('info', event, fields),
  warn: (event, fields) => write('warn', event, fields),
  error: (event, fields) => write('error', event, fields),
}
