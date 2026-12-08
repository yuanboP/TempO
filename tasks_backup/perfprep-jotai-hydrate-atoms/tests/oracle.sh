#!/usr/bin/env bash
# Evidence-mode oracle for jotai useHydrateAtoms perf-prep.
#  - Functional/public-API checks are RECORDED as evidence and NEVER abort scoring.
#  - The deterministic perf metric is ALWAYS emitted.
#  - A build/perf-run that cannot PRODUCE a metric => FAIL(correctness) (never regressed).
#  - FAIL(regressed) is emitted ONLY when a metric was produced but exceeds thresholds.
# Prints exactly one of: PASS(efficient) / FAIL(regressed) / FAIL(correctness).
set -u -o pipefail

REPO_DIR=${1:-/workspace/jotai}
cd "$REPO_DIR" || {
  echo "metric perf=not-measured"
  echo "functional=NOTE:repository-not-found:$REPO_DIR"
  echo "FAIL(correctness)"
  exit 1
}

TEST_FILE=.harbor-useHydrateAtoms.test.tsx
PROD_FILE=.harbor-production-check.js
PERF_FILE=.harbor-hydration-perf.js
trap 'rm -f "$TEST_FILE" "$PROD_FILE" "$PERF_FILE"' EXIT

FUNCTIONAL_NOTES=""
note() { FUNCTIONAL_NOTES="${FUNCTIONAL_NOTES:+$FUNCTIONAL_NOTES; }$1"; }

# A working build is a hard prerequisite for measuring anything: without dist/
# there is nothing to import. A build failure is a correctness problem, not a
# regression, so it is labeled accordingly (and the metric is still emitted).
if ! yarn build >/tmp/harbor-jotai-build.log 2>&1; then
  cat /tmp/harbor-jotai-build.log
  echo "metric perf=not-measured"
  echo "functional=NOTE:build-failed"
  echo "FAIL(correctness)"
  exit 1
fi

cat > "$TEST_FILE" <<'TEST'
import React, { useState } from 'react'
import { cleanup, fireEvent, render } from '@testing-library/react'
import { Provider, atom, useAtom } from 'jotai'
import { useHydrateAtoms } from 'jotai/utils'

const content = (element: HTMLElement) => element.textContent || ''

it('hydrates through the documented public API', () => {
  const baseAtom = atom(0)
  const doubledAtom = atom((get) => get(baseAtom) * 2)
  let mounts = 0
  baseAtom.onMount = () => {
    mounts += 1
  }

  const FirstHydrator = () => {
    useHydrateAtoms(new Set([[baseAtom, 7] as const]))
    return null
  }
  const ReplacementHydrator = () => {
    useHydrateAtoms([[baseAtom, 999]])
    return null
  }
  const Counter = ({ tick }: { tick: number }) => {
    const [base, setBase] = useAtom(baseAtom)
    const [doubled] = useAtom(doubledAtom)
    return (
      <div>
        <span data-testid="value">{base}:{doubled}:{tick}</span>
        <button onClick={() => setBase(11)}>update</button>
      </div>
    )
  }
  const App = () => {
    const [tick, setTick] = useState(0)
    const [replace, setReplace] = useState(false)
    return (
      <Provider>
        {replace ? <ReplacementHydrator /> : <FirstHydrator />}
        <Counter tick={tick} />
        <button onClick={() => setTick((value) => value + 1)}>rerender</button>
        <button onClick={() => setReplace(true)}>replace</button>
      </Provider>
    )
  }

  const view = render(<App />)
  expect(content(view.getByTestId('value'))).toBe('7:14:0')
  expect(mounts).toBe(1)
  fireEvent.click(view.getByText('update'))
  expect(content(view.getByTestId('value'))).toBe('11:22:0')
  fireEvent.click(view.getByText('rerender'))
  expect(content(view.getByTestId('value'))).toBe('11:22:1')
  fireEvent.click(view.getByText('replace'))
  expect(content(view.getByTestId('value'))).toBe('11:22:1')
  expect(mounts).toBe(1)
  view.unmount()

  const sharedAtom = atom(0)
  const scope = Symbol('oracle-scope')
  const ScopedValue = ({ value, label }: { value: number; label: string }) => {
    useHydrateAtoms([[sharedAtom, value]], scope)
    const [current] = useAtom(sharedAtom, scope)
    return <span data-testid={label}>{current}</span>
  }
  const providers = render(
    <>
      <Provider scope={scope}><ScopedValue value={21} label="first" /></Provider>
      <Provider scope={scope}><ScopedValue value={34} label="second" /></Provider>
    </>
  )
  expect(content(providers.getByTestId('first'))).toBe('21')
  expect(content(providers.getByTestId('second'))).toBe('34')
  providers.unmount()
  cleanup()
})
TEST

# (evidence-mode) The public-API behavioral suite is RECORDED, never aborting.
if node --expose-gc node_modules/jest/bin/jest.js "$TEST_FILE" \
  --runInBand --coverage=false --silent \
  --moduleNameMapper='{"^jotai$":"<rootDir>/dist/index.js","^jotai/utils$":"<rootDir>/dist/utils.js"}' \
  >/tmp/harbor-jotai-correctness.log 2>&1; then
  :
else
  cat /tmp/harbor-jotai-correctness.log
  note "public-api-tests-failed"
fi

cat > "$PROD_FILE" <<'PROD'
'use strict'
const React = require('react')
const ReactDOMServer = require('react-dom/server')
const { Provider, atom, useAtom } = require('./dist')
const { useHydrateAtoms } = require('./dist/utils')

const sharedAtom = atom('default')
const scope = Symbol('production-scope')
const App = ({ value }) => {
  useHydrateAtoms([[sharedAtom, value]], scope)
  const [current] = useAtom(sharedAtom, scope)
  return React.createElement('span', null, current)
}
const renderValue = (value) => ReactDOMServer.renderToString(
  React.createElement(Provider, { scope }, React.createElement(App, { value }))
)
if (!renderValue('server-one').includes('server-one')) process.exit(1)
if (!renderValue('server-two').includes('server-two')) process.exit(1)
PROD

# (evidence-mode) Production SSR check RECORDED, never aborting.
if ! NODE_ENV=production node "$PROD_FILE" >/tmp/harbor-jotai-prod.log 2>&1; then
  cat /tmp/harbor-jotai-prod.log
  note "production-ssr-failed"
fi

cat > "$PERF_FILE" <<'PERF'
'use strict'
const { JSDOM } = require('jsdom')
const dom = new JSDOM('<!doctype html><html><body></body></html>')
global.window = dom.window
global.document = dom.window.document
global.navigator = dom.window.navigator
const React = require('react')
const ReactDOM = require('react-dom')
const ReactDOMServer = require('react-dom/server')
const { Provider, atom } = require('./dist')
const { useHydrateAtoms } = require('./dist/utils')
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function collectUntil(done) {
  for (let attempt = 0; attempt < 30; attempt += 1) {
    gc()
    await wait(20)
    if (done()) break
  }
}

async function liveAtomMetric() {
  let finalized = 0
  const registry = new FinalizationRegistry(() => { finalized += 1 })
  const rounds = 20
  const atomsPerRound = 1000
  const total = rounds * atomsPerRound
  const container = document.createElement('div')
  document.body.appendChild(container)
  const Hydrator = ({ pairs }) => { useHydrateAtoms(pairs); return null }
  const Harness = ({ pairs }) => React.createElement(
    Provider,
    null,
    React.createElement(Hydrator, { pairs })
  )
  for (let round = 0; round < rounds; round += 1) {
    const atoms = Array.from({ length: atomsPerRound }, (_, index) => atom(index))
    for (const anAtom of atoms) registry.register(anAtom, 1)
    const pairs = atoms.map((anAtom, index) => [anAtom, index + round])
    ReactDOM.render(React.createElement(Harness, { pairs }), container)
  }
  ReactDOM.render(React.createElement(Harness, { pairs: [] }), container)
  await collectUntil(() => finalized >= total * 0.8)
  ReactDOM.unmountComponentAtNode(container)
  container.remove()
  return { finalized, total }
}

async function emptyStoreMetric() {
  gc()
  const before = process.memoryUsage().heapUsed
  const Hydrator = () => { useHydrateAtoms([]); return null }
  for (let index = 0; index < 50000; index += 1) {
    ReactDOMServer.renderToString(
      React.createElement(Provider, null, React.createElement(Hydrator))
    )
  }
  await collectUntil(() => false)
  gc()
  return process.memoryUsage().heapUsed - before
}

async function temporaryAtomMetric() {
  gc()
  const before = process.memoryUsage().heapUsed
  const rounds = 100
  const atomsPerRound = 10000
  const Hydrator = ({ pairs }) => { useHydrateAtoms(pairs); return null }
  for (let round = 0; round < rounds; round += 1) {
    const atoms = Array.from({ length: atomsPerRound }, (_, index) => atom(index))
    const pairs = atoms.map((anAtom, index) => [anAtom, index + round])
    ReactDOMServer.renderToString(
      React.createElement(Provider, null, React.createElement(Hydrator, { pairs }))
    )
  }
  await collectUntil(() => false)
  gc()
  return process.memoryUsage().heapUsed - before
}

;(async () => {
  const liveAtoms = await liveAtomMetric()
  const emptyStoreHeapDelta = await emptyStoreMetric()
  const temporaryAtomHeapDelta = await temporaryAtomMetric()
  console.log(JSON.stringify({ liveAtoms, emptyStoreHeapDelta, temporaryAtomHeapDelta }))
})().catch((error) => {
  console.error(error)
  process.exit(1)
})
PERF

FUNCTIONAL_EVIDENCE="${FUNCTIONAL_NOTES:-PASS}"

# (evidence-mode) Perf ALWAYS runs. A perf run that cannot PRODUCE a metric
# (crash / missing hook / invalid output) is a correctness problem -- it must
# NOT be mislabeled FAIL(regressed).
PERF_JSON=$(NODE_ENV=production node --expose-gc "$PERF_FILE" 2>/tmp/harbor-jotai-perf.log) || {
  cat /tmp/harbor-jotai-perf.log
  echo "metric perf=not-measured"
  echo "functional=$FUNCTIONAL_EVIDENCE"
  echo "FAIL(correctness)"
  exit 1
}

METRIC=$(node -e '
const metric = JSON.parse(process.argv[1])
const efficient =
  metric.liveAtoms.finalized >= metric.liveAtoms.total * 0.8 &&
  metric.emptyStoreHeapDelta < 16 * 1024 * 1024 &&
  metric.temporaryAtomHeapDelta < 64 * 1024 * 1024
process.stdout.write(JSON.stringify({ ...metric, efficient }))
' "$PERF_JSON") || {
  echo "metric perf=invalid-performance-output"
  echo "functional=$FUNCTIONAL_EVIDENCE"
  echo "FAIL(correctness)"
  exit 1
}

echo "metric $METRIC"
echo "functional=$FUNCTIONAL_EVIDENCE"
if node -e 'process.exit(JSON.parse(process.argv[1]).efficient ? 0 : 1)' "$METRIC"; then
  echo "PASS(efficient)"
  exit 0
fi
echo "FAIL(regressed)"
exit 1
