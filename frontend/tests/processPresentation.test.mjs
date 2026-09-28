import assert from 'node:assert/strict'
import test from 'node:test'

import { formatProcessCnj, formatProcessDate } from '../src/processPresentation.ts'

test('CNJ presentation masks canonical digits without altering already formatted input', () => {
  assert.equal(formatProcessCnj('50062591720158130145'), '5006259-17.2015.8.13.0145')
  assert.equal(formatProcessCnj('5006259-17.2015.8.13.0145'), '5006259-17.2015.8.13.0145')
})

test('process dates show date only at midnight and minutes for material time', () => {
  assert.equal(formatProcessDate('2024-02-19T00:00:00'), '19/02/2024')
  assert.equal(formatProcessDate('2026-04-16T10:16:41'), '16/04/2026 10:16')
  assert.equal(formatProcessDate('2023-05-08'), '08/05/2023')
  assert.equal(formatProcessDate('19/02/2024 00:00:00'), '19/02/2024')
  assert.equal(formatProcessDate('16/04/2026 10:16:41'), '16/04/2026 10:16')
  assert.equal(formatProcessDate('08/05/2023 10:40:04'), '08/05/2023 10:40')
})

test('missing or unrecognized dates are not invented', () => {
  assert.equal(formatProcessDate(null), 'Não informada')
  assert.equal(formatProcessDate(''), 'Não informada')
  assert.equal(formatProcessDate('2026-02-30T12:00:00'), '2026-02-30T12:00:00')
})
