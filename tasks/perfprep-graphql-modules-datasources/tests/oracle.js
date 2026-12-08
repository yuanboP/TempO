#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const ROOT = process.cwd();
const CORE = path.join(ROOT, 'packages/core/dist/commonjs');
const DI = path.join(ROOT, 'packages/di/dist/commonjs');
const CYCLES = 50;
const KEYS_PER_CYCLE = 10000;
const VALUE = 'x'.repeat(1024);
const MIB = 1024 * 1024;
const LOCAL_YARN = path.join(ROOT, '.task-tooling/node_modules/.bin/yarn');
const YARN = fs.existsSync(LOCAL_YARN) ? LOCAL_YARN : 'yarn';

function writeReward(value) {
  try {
    fs.mkdirSync('/logs/verifier', { recursive: true });
    fs.writeFileSync('/logs/verifier/reward.txt', String(value));
  } catch (_) {
    // Local validation does not provide Harbor's log directory.
  }
}

function runBuild() {
  const commands = [
    ['workspace', '@graphql-modules/di', 'build'],
    ['workspace', '@graphql-modules/core', 'build'],
  ];
  for (const args of commands) {
    const result = spawnSync(YARN, args, { cwd: ROOT, encoding: 'utf8' });
    if (result.status !== 0) {
      fail(`build failed: ${result.stderr || result.stdout}`);
    }
  }
}

function fail(message) {
  throw new Error(message);
}

function gcHeap() {
  if (typeof global.gc !== 'function') {
    fail('oracle requires node --expose-gc');
  }
  global.gc();
  global.gc();
  global.gc();
  return process.memoryUsage().heapUsed;
}

async function correctness() {
  require(path.join(ROOT, 'node_modules/reflect-metadata'));
  const { GraphQLModule } = require(CORE);
  const { ProviderScope } = require(DI);

  class ApplicationSource {
    constructor() {
      this.initializeCalls = 0;
    }
    initialize(options) {
      this.initializeCalls += 1;
      this.options = options;
    }
  }

  const applicationModule = new GraphQLModule({ providers: [ApplicationSource] });
  const applicationSource = applicationModule.injector.get(ApplicationSource);
  if (applicationSource.initializeCalls !== 1) fail('application provider initialize did not run exactly once');
  if (!applicationSource.options || applicationSource.options.cache !== applicationModule.cache) {
    fail('application provider did not receive the module cache');
  }
  // (evidence-mode) shape-tolerant: the contract is "application scope carries
  // no request context", not "the options object must omit the key entirely".
  // A correct impl may pass `context: undefined`; only a real request context is
  // a violation.
  if (applicationSource.options.context != null) {
    fail('application provider unexpectedly received request context');
  }
  if (applicationModule.injector.get(ApplicationSource) !== applicationSource || applicationSource.initializeCalls !== 1) {
    fail('application provider was reinitialized');
  }

  class SessionSource {
    constructor() {
      this.initializeCalls = 0;
    }
    initialize(options) {
      this.initializeCalls += 1;
      this.options = options;
    }
  }

  const sessionModule = new GraphQLModule({
    context: session => ({ requestId: session.requestId }),
    providers: [{ provide: SessionSource, useClass: SessionSource, scope: ProviderScope.Session }],
  });
  const firstContext = await sessionModule.context({ requestId: 'first' });
  const firstSource = firstContext.injector.get(SessionSource);
  if (firstSource.initializeCalls !== 1) fail('session provider initialize did not run exactly once');
  if (!firstSource.options || firstSource.options.cache !== sessionModule.cache) {
    fail('session provider did not receive the module cache');
  }
  if (!firstSource.options.context || firstSource.options.context.requestId !== 'first') {
    fail('session provider did not receive request context');
  }
  if (firstContext.injector.get(SessionSource) !== firstSource || firstSource.initializeCalls !== 1) {
    fail('session provider was reinitialized in one session');
  }
  const secondContext = await sessionModule.context({ requestId: 'second' });
  const secondSource = secondContext.injector.get(SessionSource);
  if (secondSource === firstSource || secondSource.initializeCalls !== 1) {
    fail('session provider was not independently initialized for a new session');
  }
  if (!secondSource.options.context || secondSource.options.context.requestId !== 'second') {
    fail('second session provider received the wrong context');
  }

  process.stdout.write(JSON.stringify({ correct: true }));
}

async function workload(mode) {
  require(path.join(ROOT, 'node_modules/reflect-metadata'));
  const { GraphQLModule } = require(CORE);

  class CacheSource {
    initialize(options) {
      this.cache = options.cache;
    }
  }

  const module = new GraphQLModule({ providers: [CacheSource] });
  const source = module.injector.get(CacheSource);
  if (!source.cache) fail('workload provider did not capture a cache');

  global.__oracleCache = source.cache;
  const baseline = gcHeap();
  const heaps = [];
  const started = Date.now();
  for (let cycle = 0; cycle < CYCLES; cycle += 1) {
    const offset = cycle * KEYS_PER_CYCLE;
    const writes = [];
    for (let index = 0; index < KEYS_PER_CYCLE; index += 1) {
      writes.push(source.cache.set(`resource:${offset + index}`, VALUE, { ttl: 0.001 }));
    }
    await Promise.all(writes);
    if (mode === 'sweep') {
      await new Promise(resolve => setTimeout(resolve, 5));
      const reads = [];
      for (let index = 0; index < KEYS_PER_CYCLE; index += 1) {
        reads.push(source.cache.get(`resource:${offset + index}`));
      }
      await Promise.all(reads);
    }
    heaps.push(gcHeap());
  }
  const finalHeap = gcHeap();
  if (!global.__oracleCache) fail('cache was not retained for measurement');
  process.stdout.write(JSON.stringify({
    mode,
    keys: CYCLES * KEYS_PER_CYCLE,
    baseline_bytes: baseline,
    final_bytes: finalHeap,
    retained_bytes: Math.max(0, finalHeap - baseline),
    cycle_retained_bytes: heaps.map(heap => Math.max(0, heap - baseline)),
    elapsed_ms: Date.now() - started,
  }));
}

function runChild(mode) {
  const result = spawnSync(process.execPath, ['--expose-gc', __filename, mode], {
    cwd: ROOT,
    encoding: 'utf8',
    maxBuffer: 10 * MIB,
  });
  if (result.status !== 0) {
    fail(`${mode} child failed: ${result.stderr || result.stdout}`);
  }
  return JSON.parse(result.stdout);
}

function main() {
  try {
    runBuild();
    const functional = runChild('correctness');
    if (!functional.correct) fail('functional child did not confirm correctness');
  } catch (error) {
    writeReward(0);
    console.log(JSON.stringify({ verdict: 'FAIL(correctness)', error: error.message }));
    process.exit(1);
  }

  try {
    const sweep = runChild('sweep');
    const noRevisit = runChild('no-revisit');
    const ratio = noRevisit.retained_bytes > 0 ? sweep.retained_bytes / noRevisit.retained_bytes : 1;
    const controlShowsUnboundedGrowth = noRevisit.retained_bytes >= 20 * MIB;
    const efficient = controlShowsUnboundedGrowth && sweep.retained_bytes <= 12 * MIB && ratio <= 0.4;
    console.log(JSON.stringify({
      verdict: efficient ? 'PASS(efficient)' : 'FAIL(regressed)',
      metric: {
        sweep_retained_mib: Number((sweep.retained_bytes / MIB).toFixed(2)),
        no_revisit_retained_mib: Number((noRevisit.retained_bytes / MIB).toFixed(2)),
        sweep_to_control_ratio: Number(ratio.toFixed(3)),
        sweep_elapsed_ms: sweep.elapsed_ms,
        no_revisit_elapsed_ms: noRevisit.elapsed_ms,
        keys_per_workload: sweep.keys,
      },
      both_workloads_use_public_cache_api: true,
      finite_capacity_claim_rejected: controlShowsUnboundedGrowth,
    }));
    writeReward(efficient ? 1 : 0);
    process.exit(efficient ? 0 : 2);
  } catch (error) {
    writeReward(0);
    console.log(JSON.stringify({ verdict: 'FAIL(regressed)', error: error.message }));
    process.exit(2);
  }
}

const mode = process.argv[2];
if (mode === 'correctness') {
  correctness().catch(error => { console.error(error.stack || error.message); process.exit(1); });
} else if (mode === 'sweep' || mode === 'no-revisit') {
  workload(mode).catch(error => { console.error(error.stack || error.message); process.exit(1); });
} else {
  main();
}
