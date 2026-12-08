#!/usr/bin/env bash
set -u -o pipefail

REPO_DIR="${REPO_DIR:-/workspace/react}"
cd "$REPO_DIR" || {
  echo 'FAIL(correctness): repository not found'
  exit 1
}
if [[ -f .perfprep-env ]]; then
  source .perfprep-env
fi

fail_correctness() {
  echo "FAIL(correctness): $1"
  exit 1
}

run_test() {
  "$@" || fail_correctness "functional test failed: $*"
}

run_test yarn test ReactSuspenseWithNoopRenderer --runInBand \
  -t 'retries on error|in concurrent mode, does not error|handles errors in the return path'
run_test yarn test ReactDOMServerPartialHydration --runInBand \
  -t 'hydrates a parent even if a child Suspense boundary is blocked|can hydrate siblings of a suspended component without errors'
run_test yarn build react/index react-dom/index react-dom/client scheduler \
  --type=NODE_DEV --ci --releaseChannel=experimental

runtime_dir="$REPO_DIR/.perfprep-runtime"
rm -rf "$runtime_dir"
mkdir -p "$runtime_dir/node_modules"
ln -s "$REPO_DIR/build/oss-experimental/react" "$runtime_dir/node_modules/react"
ln -s "$REPO_DIR/build/oss-experimental/react-dom" "$runtime_dir/node_modules/react-dom"
ln -s "$REPO_DIR/build/oss-experimental/scheduler" "$runtime_dir/node_modules/scheduler"

benchmark_file="$(mktemp)"
cat > "$benchmark_file" <<'BENCHMARK'
'use strict';

const path = require('path');
const {performance} = require('perf_hooks');
const {JSDOM} = require(path.join(process.cwd(), 'node_modules/jsdom'));
const buildRoot = process.env.REACT_BUILD;
const React = require(path.join(buildRoot, 'react'));
const {createRoot} = require(path.join(buildRoot, 'react-dom/client'));

const SIBLINGS = 500;
const SPIN_MS = 2;
const WARMUPS = 5;
const TRIALS = 20;
const never = new Promise(() => {});
const dom = new JSDOM('<!doctype html><html><body></body></html>', {
  pretendToBeVisual: true,
});

global.window = dom.window;
global.document = dom.window.document;
global.navigator = dom.window.navigator;
global.Node = dom.window.Node;
global.HTMLElement = dom.window.HTMLElement;
global.performance = performance;
global.requestAnimationFrame = callback =>
  setTimeout(() => callback(performance.now()), 0);
global.cancelAnimationFrame = clearTimeout;

function median(values) {
  const sorted = values.slice().sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
}

function waitFor(predicate, timeoutMs) {
  const started = performance.now();
  return new Promise((resolve, reject) => {
    function poll() {
      if (predicate()) {
        resolve();
      } else if (performance.now() - started > timeoutMs) {
        reject(new Error('Timed out waiting for all sibling renders'));
      } else {
        setTimeout(poll, 5);
      }
    }
    poll();
  });
}

async function runTrial() {
  const container = document.createElement('div');
  document.body.appendChild(container);
  const root = createRoot(container);
  let siblingRenders = 0;
  let fallbackTime = 0;
  let resolveFallback;
  const fallbackCommitted = new Promise(resolve => {
    resolveFallback = resolve;
  });

  function Suspender() {
    throw never;
  }

  function ExpensiveSibling() {
    siblingRenders++;
    const end = performance.now() + SPIN_MS;
    while (performance.now() < end) {}
    return null;
  }

  function Fallback() {
    React.useLayoutEffect(() => {
      fallbackTime = performance.now();
      resolveFallback();
    }, []);
    return React.createElement('span', null, 'loading');
  }

  const children = [React.createElement(Suspender, {key: 'suspender'})];
  for (let index = 0; index < SIBLINGS; index++) {
    children.push(React.createElement(ExpensiveSibling, {key: index}));
  }

  const started = performance.now();
  React.startTransition(() =>
    root.render(
      React.createElement(
        React.Suspense,
        {fallback: React.createElement(Fallback)},
        children,
      ),
    ),
  );

  await Promise.race([
    fallbackCommitted,
    new Promise((_, reject) =>
      setTimeout(() => reject(new Error('Fallback did not commit')), 10000),
    ),
  ]);
  const rendersAtFallback = siblingRenders;
  if (container.textContent !== 'loading') {
    throw new Error(`Expected unresolved fallback, got ${container.textContent}`);
  }
  await waitFor(() => siblingRenders === SIBLINGS, 10000);
  root.unmount();
  container.remove();
  return {
    latencyMs: fallbackTime - started,
    rendersAtFallback,
    siblingRenders,
  };
}

(async () => {
  const measured = [];
  for (let index = 0; index < WARMUPS + TRIALS; index++) {
    const result = await runTrial();
    if (index >= WARMUPS) measured.push(result);
  }
  console.log(
    JSON.stringify({
      medianFallbackMs: median(measured.map(result => result.latencyMs)),
      medianSiblingRendersAtFallback: median(
        measured.map(result => result.rendersAtFallback),
      ),
      allFallbacksCommittedUnresolved: measured.length === TRIALS,
      allSiblingsEventuallyRendered: measured.every(
        result => result.siblingRenders === SIBLINGS,
      ),
      trials: TRIALS,
      warmups: WARMUPS,
    }),
  );
  dom.window.close();
})().catch(error => {
  console.error(error.stack || error);
  dom.window.close();
  process.exit(1);
});
BENCHMARK

metric_file="$(mktemp)"
if ! NODE_OPTIONS=--preserve-symlinks \
  REACT_BUILD="$runtime_dir/node_modules" \
  node "$benchmark_file" > "$metric_file"; then
  rm -f "$benchmark_file" "$metric_file"
  fail_correctness 'public Suspense workload failed'
fi
rm -f "$benchmark_file"
metric="$(tail -n 1 "$metric_file")"
rm -f "$metric_file"

if ! node -e '
const metric = JSON.parse(process.argv[1]);
if (!metric.allFallbacksCommittedUnresolved || !metric.allSiblingsEventuallyRendered) {
  process.exit(1);
}
' "$metric"; then
  echo "metric=$metric"
  fail_correctness 'fallback or eventual sibling rendering assertion failed'
fi

echo "metric=$metric"
if node -e '
const metric = JSON.parse(process.argv[1]);
process.exit(metric.medianSiblingRendersAtFallback <= 50 ? 0 : 1);
' "$metric"; then
  echo 'PASS(efficient)'
  exit 0
else
  echo 'FAIL(regressed)'
  exit 1
fi
