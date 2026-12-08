#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="${REPO_DIR:-/app/effector}"
cd "$REPO_DIR"

node <<'NODE'
const fs = require('fs')
const path = 'src/effector/combine.ts'
const oldText = '    read(rawShape, true),\n'
const newText = '    read(rawShape, true, true),\n'
const source = fs.readFileSync(path, 'utf8')
if (!source.includes(oldText)) throw new Error('expected combine read not found')
fs.writeFileSync(path, source.replace(oldText, newText))

const testPath = 'src/effector/__tests__/sample/order.test.ts'
let tests = fs.readFileSync(testPath, 'utf8')
for (const obsoleteExpectation of [
  '          "$requestData: {city:[msk,spb],filter:null}",\n',
  '          "$combine: {$selected:true,$result:null}",\n',
]) {
  if (!tests.includes(obsoleteExpectation)) throw new Error('expected snapshot line not found')
  tests = tests.replace(obsoleteExpectation, '')
}
fs.writeFileSync(testPath, tests)
NODE

cat >> src/effector/__tests__/sample/order.test.ts <<'TESTS'

describe('combine declaration order with sample links', () => {
  const run = (position: 'before' | 'between' | 'after') => {
    const tick = createEvent()
    const stores = [createStore(0), createStore(0), createStore(0)]
    const link = (store: Store<number>) =>
      sample({
        source: store,
        clock: tick,
        fn: value => value + 1,
        target: store,
      })
    let combined: Store<number[]>
    if (position === 'before') combined = combine(stores)
    link(stores[0])
    if (position === 'between') combined = combine(stores)
    link(stores[1])
    link(stores[2])
    if (position === 'after') combined = combine(stores)
    const values: number[][] = []
    combined!.watch(value => values.push([...value]))
    tick()
    return values
  }

  test('combine before sample links', () => {
    expect(run('before')).toEqual([
      [0, 0, 0],
      [1, 0, 0],
      [1, 1, 0],
      [1, 1, 1],
    ])
  })

  test('combine between sample links', () => {
    expect(run('between')).toEqual([
      [0, 0, 0],
      [1, 0, 0],
      [1, 1, 0],
      [1, 1, 1],
    ])
  })

  test('combine after sample links', () => {
    expect(run('after')).toEqual([
      [0, 0, 0],
      [1, 1, 1],
    ])
  })
})
TESTS
