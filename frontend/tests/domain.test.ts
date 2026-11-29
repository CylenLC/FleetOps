import assert from 'node:assert/strict'
import test from 'node:test'
import { businessToday, calculatedFuel, fen, localTime, money } from '../src/utils/domain.ts'

test('yuan conversion preserves minor units and rejects excess precision', () => {
  assert.equal(fen('864.00'), 86400)
  assert.equal(fen('0.01'), 1)
  assert.equal(fen('1000000000'), 100_000_000_000)
  assert.equal(fen('1000000000.01'), null)
  assert.equal(fen('1.005'), null)
  assert.equal(fen('-1'), null)
  assert.equal(fen(''), null)
  assert.equal(money(-293600), '-2,936.00')
  assert.equal(money(0), '0.00')
})
test('fuel reference rounds half up in fen', () => {
  assert.equal(calculatedFuel('120', '7.2'), 86400)
  assert.equal(calculatedFuel('1', '1.005'), 101)
  assert.equal(calculatedFuel('80.125', '7.529'), 60326)
  assert.equal(calculatedFuel('0', '7.2'), null)
  assert.equal(calculatedFuel('1.0009', '7.2'), null)
})
test('business dates and activity timestamps use Shanghai time', () => {
  assert.equal(businessToday(new Date('2026-05-20T16:00:01Z')), '2026-05-21')
  assert.equal(localTime('2026-05-20T23:08:17'), '2026-05-21 07:08')
})
