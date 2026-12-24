import assert from 'node:assert/strict'
import test from 'node:test'
import { groups } from '../src/groups.ts'

const people = [{ w: true }, { w: true }, { w: false }, { w: false }, { w: true }]
const result = { ok: [true, false, true, false, false], changed: [false, false, true, false, true] }

test('counts the four groups and how many in each changed', () => {
  assert.deepEqual(groups(people, result).map(g => [g.key, g.ids.length, g.changed]), [
    ['wa', 1, 0], ['ma', 1, 1], ['wd', 2, 1], ['md', 1, 0],
  ])
})

test('every applicant is in exactly one group', () => {
  const ids = groups(people, result).flatMap(g => g.ids).sort()
  assert.deepEqual(ids, [0, 1, 2, 3, 4])
})

test('lists changed applicants first', () => {
  assert.deepEqual(groups(people, result)[2].ids, [4, 1])
})
