const assert = require('node:assert/strict')
const cardLink = require('../samples/nfc/card.cjs')
const calls = []
global.location = { pathname: '/demo/', search: '?lang=zh', hash: '#pet' }
global.history = {
  state: { page: 1 },
  replaceState(state, title, url) {
    calls.push([state, title, url])
    location.hash = new URL(url, 'https://example.invalid').hash
  }
}
for (const hash of ['', '#pet', '#nfc-extra', '#NFC']) {
  location.hash = hash
  assert.equal(cardLink(), false)
}
assert.equal(calls.length, 0)
location.hash = '#nfc'
assert.equal(cardLink(), true)
assert.deepEqual(calls, [[history.state, '', '/demo/?lang=zh']])
assert.equal(cardLink(), false)
location.hash = '#nfc'
assert.equal(cardLink(), true)
assert.equal(calls.length, 2)
console.log('PASS NFC URL matching, cleanup, repeated visit')
