#!/usr/bin/env node
'use strict'

const assert = require('assert')
const path = require('path')
const {spawnSync} = require('child_process')

const repoDir = path.resolve(process.argv[2] || process.env.REPO_DIR || '/app/effector')

function fail(kind, message) {
  if (message) process.stderr.write(`${message}\n`)
  process.stdout.write(`FAIL(${kind})\n`)
  process.exit(1)
}

function buildCandidate() {
  const result = spawnSync('yarn', ['build'], {
    cwd: repoDir,
    encoding: 'utf8',
    env: process.env,
  })
  if (result.status !== 0) {
    process.stderr.write(result.stdout || '')
    process.stderr.write(result.stderr || '')
    fail('correctness', 'Candidate build failed')
  }
}

function loadEffector() {
  const packageDir = path.join(repoDir, 'npm', 'effector')
  try {
    return require(packageDir)
  } catch (error) {
    fail('correctness', `Unable to load built effector package: ${error.message}`)
  }
}

function createLayout(effector, position) {
  const {combine, createEvent, createStore, sample} = effector
  const tick = createEvent()
  const stores = [createStore(0), createStore(0), createStore(0)]
  const declareLink = store =>
    sample({
      source: store,
      clock: tick,
      fn: value => value + 1,
      target: store,
    })

  let combined
  if (position === 'before') combined = combine(stores)
  declareLink(stores[0])
  if (position === 'between') combined = combine(stores)
  declareLink(stores[1])
  declareLink(stores[2])
  if (position === 'after') combined = combine(stores)

  const combinedSeen = []
  const sampledSeen = []
  combined.watch(value => combinedSeen.push([...value]))
  sample({clock: combined}).watch(value => sampledSeen.push([...value]))
  tick()
  return {combinedSeen, sampledSeen}
}

// (evidence-mode) Records whether the declaration-order observation sequences
// match the expected deterministic ordering, but NEVER aborts before the perf
// metric is emitted. Returns a note string ("PASS" or "NOTE: ...").
function checkCorrectness(effector) {
  const intermediateCombined = [
    [0, 0, 0],
    [1, 0, 0],
    [1, 1, 0],
    [1, 1, 1],
  ]
  const finalCombined = [
    [0, 0, 0],
    [1, 1, 1],
  ]

  const expected = {
    before: {
      combinedSeen: intermediateCombined,
      sampledSeen: finalCombined,
    },
    between: {
      combinedSeen: intermediateCombined,
      sampledSeen: finalCombined,
    },
    after: {
      combinedSeen: finalCombined,
      sampledSeen: finalCombined,
    },
  }

  for (const position of ['before', 'between', 'after']) {
    const actual = createLayout(effector, position)
    assert.deepStrictEqual(actual, expected[position], `${position} layout sequence`)
  }
}

function median(values) {
  const sorted = [...values].sort((left, right) => (left < right ? -1 : left > right ? 1 : 0))
  return (sorted[4] + sorted[5]) / 2n
}

function measure(effector) {
  const {combine, createEvent, createStore, sample} = effector
  const width = 1000
  const warmupLaunches = 20
  const batches = 10
  const launchesPerBatch = 100
  const measuredLaunches = batches * launchesPerBatch
  const tick = createEvent()
  const stores = Array.from({length: width}, () => createStore(0))

  for (const store of stores) {
    sample({
      source: store,
      clock: tick,
      fn: value => value + 1,
      target: store,
    })
  }

  const calls = {left: 0, right: 0, top: 0, final: 0}
  const sum = values => {
    let total = 0
    for (const value of values) total += value
    return total
  }
  const left = combine(stores, values => {
    calls.left += 1
    return sum(values)
  })
  const right = combine(stores, values => {
    calls.right += 1
    return sum(values)
  })
  const top = combine([left, right], values => {
    calls.top += 1
    return sum(values)
  })
  const final = combine([left, right, top], values => {
    calls.final += 1
    return sum(values)
  })
  final.watch(() => {})

  for (let launch = 0; launch < warmupLaunches; launch += 1) tick()
  for (const key of Object.keys(calls)) calls[key] = 0

  const batchNanoseconds = []
  for (let batch = 0; batch < batches; batch += 1) {
    const startedAt = process.hrtime.bigint()
    for (let launch = 0; launch < launchesPerBatch; launch += 1) tick()
    batchNanoseconds.push(process.hrtime.bigint() - startedAt)
  }

  const callsPerLaunch = {}
  for (const [key, value] of Object.entries(calls)) {
    callsPerLaunch[key] = value / measuredLaunches
  }
  const medianNanosecondsPerLaunch = Number(median(batchNanoseconds) / BigInt(launchesPerBatch))
  return {callsPerLaunch, medianNanosecondsPerLaunch}
}

buildCandidate()
const effector = loadEffector()

// (evidence-mode) The functional/ordering verdict is RECORDED as evidence and is
// judged separately (human/LLM). It must never short-circuit the deterministic
// perf measurement below, which is the authoritative signal for this task.
let functionalNote = 'PASS'
try {
  checkCorrectness(effector)
} catch (error) {
  const line = ((error && (error.message || String(error))) || 'unknown').split('\n')[0]
  functionalNote = `NOTE: ${line}`
}

let metric
try {
  metric = measure(effector)
} catch (error) {
  // A perf measurement that cannot even run means the built package is broken,
  // which is a correctness problem, never a regression.
  fail('correctness', `Perf measurement failed to run: ${error && error.stack ? error.stack : error}`)
}

const calls = metric.callsPerLaunch
process.stdout.write(
  `METRIC mapper_calls_per_launch left=${calls.left} right=${calls.right} top=${calls.top} final=${calls.final}\n`,
)
process.stdout.write(`METRIC median_ns_per_launch=${metric.medianNanosecondsPerLaunch}\n`)
process.stdout.write(`FUNCTIONAL ${functionalNote}\n`)

const efficient =
  calls.left <= 2 &&
  calls.right <= 2 &&
  calls.top <= 2 &&
  calls.final <= 2

// FAIL(regressed) is emitted ONLY for a functionally-correct implementation whose
// perf metric is bad. A functional/ordering mismatch is labeled FAIL(correctness)
// (the perf number has still been emitted above as evidence).
if (functionalNote !== 'PASS') fail('correctness')
if (!efficient) fail('regressed')
process.stdout.write('PASS(efficient)\n')
