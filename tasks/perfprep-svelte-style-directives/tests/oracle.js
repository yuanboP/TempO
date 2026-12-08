#!/usr/bin/env node
'use strict';

// Evidence-mode oracle. Performance is graded by observable style-attribute
// mutations during unrelated updates; wall time is diagnostic/safety-only.
const assert = require('assert');
const Module = require('module');
const path = require('path');
const { performance } = require('perf_hooks');
const { spawnSync } = require('child_process');

const repo = process.env.SVELTE_REPO || '/workspace/svelte';
const staticDirectives = Number(process.env.STATIC_DIRECTIVES || 10000);
const warmupUpdates = Number(process.env.WARMUP_UPDATES || 100);
const measuredUpdates = Number(process.env.MEASURED_UPDATES || 1000);
const childTimeoutMs = Number(process.env.ORACLE_CHILD_TIMEOUT_MS || 440000);
const focusedSuiteTimeoutMs = Number(process.env.FOCUSED_SUITE_TIMEOUT_MS || 120000);

function errorText(error) {
  return error && error.stack ? error.stack.slice(-1500) : String(error);
}
function emit(metric, verdict, details) {
  console.log('METRIC ' + JSON.stringify(metric));
  console.log(JSON.stringify(Object.assign({ verdict }, details || {})));
}
function fallback(reason, error) {
  emit({ expectedCarefulStyleMutations: 0, expectedNaiveStyleMutations: null,
    maxEfficientStyleMutations: null, styleMutations: null, metric: 'not-run' },
  'FAIL(correctness)', { reason, error: error ? errorText(error) : null });
}
function verdictCount(stdout) {
  return String(stdout || '').split(/\r?\n/).filter(line => {
    try {
      const value = JSON.parse(line);
      return value && ['PASS(efficient)', 'FAIL(regressed)', 'FAIL(correctness)'].indexOf(value.verdict) !== -1;
    } catch (error) { return false; }
  }).length;
}
function supervise() {
  const child = spawnSync(process.execPath, ['--stack_size=65500', __filename], {
    env: Object.assign({}, process.env, { PERFPREP_LARGE_STACK: '1' }),
    encoding: 'utf8', timeout: childTimeoutMs, maxBuffer: 4 * 1024 * 1024
  });
  const stdout = child.stdout || '';
  const metrics = stdout.split(/\r?\n/).filter(line => line.indexOf('METRIC ') === 0).length;
  if (!child.error && child.status === 0 && metrics === 1 && verdictCount(stdout) === 1) {
    process.stdout.write(stdout.endsWith('\n') ? stdout : stdout + '\n');
    return;
  }
  const reason = child.error && child.error.code === 'ETIMEDOUT'
    ? 'oracle child timed out'
    : 'oracle child crashed or violated the evidence-output contract';
  fallback(reason, child.error || new Error(`status=${child.status} signal=${child.signal || 'none'}`));
}
if (!process.env.PERFPREP_LARGE_STACK) {
  try { supervise(); } catch (error) { fallback('oracle supervisor failed', error); }
  process.exit(0);
}

function positiveInteger(value, name) {
  if (!Number.isFinite(value) || value < 1 || Math.floor(value) !== value) {
    throw new Error(`${name} must be a positive integer; received ${value}`);
  }
}
function loadFromRepo(request) {
  return require({
    'svelte/compiler': path.join(repo, 'compiler.js'),
    'svelte': path.join(repo, 'index.js'),
    'jsdom': path.join(repo, 'node_modules', 'jsdom')
  }[request]);
}
function compileModule(source, options, label) {
  const { compile } = loadFromRepo('svelte/compiler');
  const compiled = compile(source, Object.assign({ dev: false, format: 'cjs' }, options));
  const filename = path.join(repo, `.perfprep-${label}.cjs`);
  const mod = new Module(filename, module);
  mod.filename = filename;
  mod.paths = Module._nodeModulePaths(repo);
  mod._compile(compiled.js.code, filename);
  return { exports: mod.exports.default || mod.exports, code: compiled.js.code };
}
function installDom() {
  const { JSDOM } = loadFromRepo('jsdom');
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  const window = dom.window;
  global.window = window;
  global.document = window.document;
  global.navigator = window.navigator;
  global.Node = window.Node;
  global.Element = window.Element;
  global.HTMLElement = window.HTMLElement;
  global.CustomEvent = window.CustomEvent;
  global.getComputedStyle = window.getComputedStyle.bind(window);
  return dom;
}
function runFocusedSuite() {
  const mocha = path.join(repo, 'node_modules', 'mocha', 'bin', 'mocha');
  const result = spawnSync(process.execPath, [mocha, '--grep', 'inline-style-directive|attribute-style-directive'], {
    cwd: repo, encoding: 'utf8', env: process.env, timeout: focusedSuiteTimeoutMs,
    maxBuffer: 16 * 1024 * 1024
  });
  if (result.error) {
    if (result.error.code === 'ETIMEDOUT') throw new Error('Focused Svelte tests timed out');
    throw result.error;
  }
  if (result.status !== 0) throw new Error(`Focused Svelte tests failed\n${result.stdout}\n${result.stderr}`);
}

async function runCorrectness() {
  runFocusedSuite();
  const dom = installDom();
  try {
    const runtime = loadFromRepo('svelte');
    const source = `
      <script>
        export let color = 'red'; export let accent = 'orange'; export let display = 'block';
        export let attrs = { id: 'spread', style: 'width: 10px; color: green' };
      </script>
      <p style="height: 40px" style:color={color} style:--accent={accent} style:display></p>
      <section style:color="purple"></section>
      <div {...attrs} style:color="blue"></div>`;
    const { exports: Component } = compileModule(source, { generate: 'dom' }, 'correctness-dom');
    const target = document.createElement('main');
    const component = new Component({ target, props: {} });
    try {
      const paragraph = target.querySelector('p');
      const section = target.querySelector('section');
      const spread = target.querySelector('div');
      assert.strictEqual(paragraph.style.height, '40px');
      assert.strictEqual(paragraph.style.color, 'red');
      assert.strictEqual(paragraph.style.getPropertyValue('--accent'), 'orange');
      assert.strictEqual(paragraph.style.display, 'block');
      assert.strictEqual(section.style.color, 'purple');
      assert.strictEqual(spread.style.width, '10px');
      assert.strictEqual(spread.style.color, 'blue');
      component.$set({ color: 'navy', accent: 'gold', display: 'inline',
        attrs: { id: 'spread-2', style: 'width: 25px; color: lime' } });
      await runtime.tick();
      assert.strictEqual(paragraph.style.color, 'navy');
      assert.strictEqual(paragraph.style.getPropertyValue('--accent'), 'gold');
      assert.strictEqual(paragraph.style.display, 'inline');
      assert.strictEqual(spread.id, 'spread-2');
      assert.strictEqual(spread.style.width, '25px');
      assert.strictEqual(spread.style.color, 'blue');
    } finally { component.$destroy(); }
  } finally { dom.window.close(); }

  const ssrSource = `
    <script>export let color = 'red'; export let accent = 'gold'; export let attrs = { style: 'width: 8px' };</script>
    <p style="height: 4px" style:--accent={accent}></p>
    <div {...attrs} style:color={color}></div>`;
  const { exports: SsrComponent } = compileModule(ssrSource, { generate: 'ssr' }, 'correctness-ssr');
  const rendered = SsrComponent.render({ color: 'blue', accent: 'orange' }).html;
  assert.match(rendered, /style="[^"]*width:\s*8px/);
  assert.match(rendered, /style="[^"]*height:\s*4px/);
  assert.match(rendered, /style="[^"]*color:\s*blue/);
  assert.match(rendered, /style="[^"]*--accent:\s*orange/);
}

function createCounter(window, target) {
  let delivered = 0;
  const observer = new window.MutationObserver(records => { delivered += records.length; });
  observer.observe(target, { attributes: true, subtree: true, attributeFilter: ['style'] });
  return {
    read() { delivered += observer.takeRecords().length; return delivered; },
    reset() { observer.takeRecords(); delivered = 0; },
    close() { observer.disconnect(); }
  };
}
async function measureControl(source, propsForUpdate, updates, label) {
  const dom = installDom();
  try {
    const runtime = loadFromRepo('svelte');
    const compiled = compileModule(source, { generate: 'dom' }, label);
    const target = document.createElement('main');
    const component = new compiled.exports({ target, props: propsForUpdate(0) });
    const counter = createCounter(dom.window, target);
    try {
      counter.reset();
      for (let index = 1; index <= updates; index += 1) {
        component.$set(propsForUpdate(index));
        await runtime.tick();
        counter.read();
      }
      return counter.read();
    } finally { counter.close(); component.$destroy(); }
  } finally { dom.window.close(); }
}
async function selfCalibrate() {
  const calibrationDirectives = Math.min(staticDirectives, 25);
  const calibrationUpdates = Math.min(measuredUpdates, 40);
  const expectedNaiveControlMutations = calibrationDirectives * calibrationUpdates;
  const dynamicDivs = '<div style:color={color}></div>'.repeat(calibrationDirectives);
  const naiveControlMutations = await measureControl(
    `<script>export let color = 'rgb(0, 0, 0)';</script>${dynamicDivs}`,
    index => ({ color: `rgb(${index % 255}, 0, 0)` }), calibrationUpdates, 'calibration-naive');
  const carefulControlMutations = await measureControl(
    '<script>export let counter = 0;</script><span>{counter}</span><div style="color: red"></div>',
    index => ({ counter: index }), calibrationUpdates, 'calibration-careful');
  const calibration = { calibrationDirectives, calibrationUpdates,
    expectedNaiveControlMutations, naiveControlMutations,
    expectedCarefulControlMutations: 0, carefulControlMutations };
  if (naiveControlMutations !== expectedNaiveControlMutations) {
    throw Object.assign(new Error(`naive control observed ${naiveControlMutations}, expected ${expectedNaiveControlMutations}`), { calibration });
  }
  if (carefulControlMutations !== 0) {
    throw Object.assign(new Error(`careful control observed ${carefulControlMutations}, expected 0`), { calibration });
  }
  return calibration;
}
function updateFunctionBytes(code) {
  const matches = code.match(/\n\t\tp\(ctx,\s*(?:dirty|\[dirty\])\)\s*\{[\s\S]*?\n\t\t\},/g) || [];
  return matches.reduce((total, match) => total + Buffer.byteLength(match), 0);
}
async function runPerformance() {
  const dom = installDom();
  try {
    const runtime = loadFromRepo('svelte');
    const divs = '<div style:color="red"></div>'.repeat(staticDirectives);
    const source = `<script>export let counter = 0;</script><span>{counter}</span>${divs}`;
    const compiled = compileModule(source, { generate: 'dom' }, 'performance');
    const target = document.createElement('main');
    const component = new compiled.exports({ target, props: { counter: 0 } });
    const counter = createCounter(dom.window, target);
    try {
      for (let index = 1; index <= warmupUpdates; index += 1) {
        component.$set({ counter: -index }); await runtime.tick(); counter.read();
      }
      counter.reset();
      const started = performance.now();
      for (let index = 1; index <= measuredUpdates; index += 1) {
        component.$set({ counter: index }); await runtime.tick(); counter.read();
      }
      const elapsedMs = performance.now() - started;
      const styleMutations = counter.read();
      assert.strictEqual(target.querySelector('span').textContent, String(measuredUpdates));
      return { staticDirectives, measuredUpdates, styleMutations,
        compiledJsBytes: Buffer.byteLength(compiled.code),
        updateFunctionBytes: updateFunctionBytes(compiled.code),
        elapsedMs: Number(elapsedMs.toFixed(3)) };
    } finally { counter.close(); component.$destroy(); }
  } finally { dom.window.close(); }
}

async function main() {
  positiveInteger(staticDirectives, 'STATIC_DIRECTIVES');
  positiveInteger(warmupUpdates, 'WARMUP_UPDATES');
  positiveInteger(measuredUpdates, 'MEASURED_UPDATES');
  let functionalOk = true;
  let functionalError = null;
  try { await runCorrectness(); } catch (error) {
    functionalOk = false; functionalError = errorText(error);
  }

  let calibration;
  try { calibration = await selfCalibrate(); } catch (error) {
    emit(Object.assign({ expectedCarefulStyleMutations: 0,
      expectedNaiveStyleMutations: staticDirectives * measuredUpdates,
      maxEfficientStyleMutations: null, styleMutations: null, functionalOk, functionalError },
    error && error.calibration ? error.calibration : {}), 'FAIL(correctness)',
    { reason: 'style-mutation instrumentation calibration failed', error: errorText(error) });
    return;
  }

  let measured;
  try { measured = await runPerformance(); } catch (error) {
    emit(Object.assign({ expectedCarefulStyleMutations: 0,
      expectedNaiveStyleMutations: staticDirectives * measuredUpdates,
      maxEfficientStyleMutations: null, styleMutations: null, functionalOk, functionalError }, calibration),
    'FAIL(correctness)', { reason: 'perf workload could not compile/run', error: errorText(error) });
    return;
  }

  const expectedCarefulStyleMutations = 0;
  const expectedNaiveStyleMutations = measured.staticDirectives * measured.measuredUpdates;
  const maxEfficientStyleMutations = Math.max(5, Math.floor(expectedNaiveStyleMutations / 10));
  if (maxEfficientStyleMutations < 5 || expectedNaiveStyleMutations < 5 * maxEfficientStyleMutations) {
    emit(Object.assign({ expectedCarefulStyleMutations, expectedNaiveStyleMutations,
      maxEfficientStyleMutations, functionalOk, functionalError }, calibration, measured),
    'FAIL(correctness)', { reason: 'workload configuration cannot provide required 5x margins' });
    return;
  }

  const metric = Object.assign({ expectedCarefulStyleMutations, expectedNaiveStyleMutations,
    maxEfficientStyleMutations, functionalOk, functionalError }, calibration, measured);
  console.log('METRIC ' + JSON.stringify(metric));
  if (!functionalOk) {
    console.log(JSON.stringify({ verdict: 'FAIL(correctness)',
      reason: 'style-directive behaviour incorrect', functionalError }));
    return;
  }
  const efficient = measured.styleMutations <= maxEfficientStyleMutations;
  console.log(JSON.stringify({ verdict: efficient ? 'PASS(efficient)' : 'FAIL(regressed)',
    expectedCarefulStyleMutations, expectedNaiveStyleMutations, maxEfficientStyleMutations,
    metric: measured }));
}

let emittedFallback = false;
function lastResort(reason, error) {
  if (emittedFallback) return;
  emittedFallback = true;
  fallback(reason, error);
}
process.on('uncaughtException', error => { lastResort('uncaught oracle exception', error); process.exit(0); });
process.on('unhandledRejection', error => { lastResort('unhandled oracle rejection', error); process.exit(0); });
main().then(() => { process.exitCode = 0; }).catch(error => {
  lastResort('oracle main failed', error); process.exitCode = 0;
});
