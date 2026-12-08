#!/usr/bin/env node
'use strict';

// EVIDENCE-MODE oracle for Svelte per-property style directives.
//
// Verdict contract (exactly one, on a "verdict" line):
//   PASS(efficient)   -> style directives behave correctly AND static (literal)
//                        directives emit NO per-update setProperty calls.
//   FAIL(regressed)   -> behaviour correct BUT static directives are re-applied on
//                        every update (setProperty called though nothing changed).
//   FAIL(correctness) -> the feature is absent / cannot compile, or behaviour is
//                        wrong (the perf number is not trustworthy).
//
// Evidence-mode invariants:
//   * The METRIC line is ALWAYS emitted once the perf workload compiles + runs.
//   * Functional correctness is RECORDED (functionalOk + note), never aborts scoring.
//   * A functional failure is FAIL(correctness), never FAIL(regressed).

if (!process.env.PERFPREP_LARGE_STACK) {
  const { spawnSync } = require('child_process');
  const child = spawnSync(process.execPath, ['--stack_size=65500', __filename], {
    env: Object.assign({}, process.env, { PERFPREP_LARGE_STACK: '1' }),
    stdio: 'inherit'
  });
  if (child.error) throw child.error;
  process.exit(child.status === null ? 1 : child.status);
}

const assert = require('assert');
const Module = require('module');
const path = require('path');
const { performance } = require('perf_hooks');
const { spawnSync } = require('child_process');

const repo = process.env.SVELTE_REPO || '/workspace/svelte';
const staticDirectives = Number(process.env.STATIC_DIRECTIVES || 10000);
const warmupUpdates = Number(process.env.WARMUP_UPDATES || 100);
const measuredUpdates = Number(process.env.MEASURED_UPDATES || 1000);

function loadFromRepo(request) {
  const entries = {
    'svelte/compiler': path.join(repo, 'compiler.js'),
    'svelte': path.join(repo, 'index.js'),
    'jsdom': path.join(repo, 'node_modules', 'jsdom')
  };
  return require(entries[request]);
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
    cwd: repo,
    encoding: 'utf8',
    env: process.env
  });
  if (result.error) throw result.error;
  if (result.status !== 0) {
    throw new Error(`Focused Svelte tests failed\n${result.stdout}\n${result.stderr}`);
  }
}

async function runCorrectness() {
  runFocusedSuite();
  const { parse } = loadFromRepo('svelte/compiler');
  const ast = parse('<div style:color={color} style:--accent="red" style:display></div>');
  const styles = ast.html.children[0].attributes.filter(attribute => attribute.type === 'Style');
  assert.deepStrictEqual(styles.map(style => style.name), ['color', '--accent', 'display']);

  const dom = installDom();
  const runtime = loadFromRepo('svelte');
  const source = `
    <script>
      export let color = 'red';
      export let accent = 'orange';
      export let display = 'block';
      export let attrs = { id: 'spread', style: 'width: 10px; color: green' };
    </script>
    <p style="height: 40px" style:color={color} style:--accent={accent} style:display></p>
    <section style:color="purple"></section>
    <div {...attrs} style:color="blue"></div>
  `;
  const { exports: Component } = compileModule(source, { generate: 'dom' }, 'correctness-dom');
  const target = document.createElement('main');
  const component = new Component({ target, props: {} });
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

  component.$set({
    color: 'navy',
    accent: 'gold',
    display: 'inline',
    attrs: { id: 'spread-2', style: 'width: 25px; color: lime' }
  });
  await runtime.tick();
  assert.strictEqual(paragraph.style.color, 'navy');
  assert.strictEqual(paragraph.style.getPropertyValue('--accent'), 'gold');
  assert.strictEqual(paragraph.style.display, 'inline');
  assert.strictEqual(spread.id, 'spread-2');
  assert.strictEqual(spread.style.width, '25px');
  assert.strictEqual(spread.style.color, 'blue');
  component.$destroy();
  dom.window.close();

  const ssrSource = `
    <script>export let color = 'red'; export let accent = 'gold'; export let attrs = { style: 'width: 8px' };</script>
    <p style="height: 4px" style:--accent={accent}></p>
    <div {...attrs} style:color={color}></div>
  `;
  const { exports: SsrComponent } = compileModule(ssrSource, { generate: 'ssr' }, 'correctness-ssr');
  const rendered = SsrComponent.render({ color: 'blue', accent: 'orange' }).html;
  assert.match(rendered, /style="[^"]*width:\s*8px/);
  assert.match(rendered, /style="[^"]*height:\s*4px/);
  assert.match(rendered, /style="[^"]*color:\s*blue/);
  assert.match(rendered, /style="[^"]*--accent:\s*orange/);
}

function updateFunctionBytes(code) {
  const matches = code.match(/\n\t\tp\(ctx,\s*(?:dirty|\[dirty\])\)\s*\{[\s\S]*?\n\t\t\},/g) || [];
  return matches.reduce((total, match) => total + Buffer.byteLength(match), 0);
}

async function runPerformance() {
  const dom = installDom();
  const runtime = loadFromRepo('svelte');
  const divs = '<div style:color="red"></div>'.repeat(staticDirectives);
  const source = `<script>export let counter = 0;</script><span>{counter}</span>${divs}`;
  const compiled = compileModule(source, { generate: 'dom' }, 'performance');
  const target = document.createElement('main');
  const component = new compiled.exports({ target, props: { counter: 0 } });

  const prototype = window.CSSStyleDeclaration.prototype;
  const originalSetProperty = prototype.setProperty;
  let calls = 0;
  prototype.setProperty = function(...args) {
    calls += 1;
    return originalSetProperty.apply(this, args);
  };

  try {
    for (let index = 1; index <= warmupUpdates; index += 1) {
      component.$set({ counter: -index });
      await runtime.tick();
    }
    calls = 0;
    const started = performance.now();
    for (let index = 1; index <= measuredUpdates; index += 1) {
      component.$set({ counter: index });
      await runtime.tick();
    }
    const elapsedMs = performance.now() - started;
    return {
      staticDirectives,
      measuredUpdates,
      setPropertyCalls: calls,
      compiledJsBytes: Buffer.byteLength(compiled.code),
      updateFunctionBytes: updateFunctionBytes(compiled.code),
      elapsedMs: Number(elapsedMs.toFixed(3))
    };
  } finally {
    prototype.setProperty = originalSetProperty;
    component.$destroy();
    dom.window.close();
  }
}

(async () => {
  // Functional correctness: recorded, never aborts the perf measurement.
  let functionalOk = true;
  let functionalError = null;
  try {
    await runCorrectness();
  } catch (error) {
    functionalOk = false;
    functionalError = (error && error.stack) ? error.stack.slice(-1500) : String(error);
  }

  // Perf workload: if it cannot even compile/run, the signal is unmeasurable.
  let metric;
  try {
    metric = await runPerformance();
  } catch (error) {
    console.log(JSON.stringify({ verdict: 'FAIL(correctness)', metric: 'not-run', reason: 'perf workload could not compile/run', error: (error && error.stack) ? error.stack.slice(-1500) : String(error) }));
    process.exit(0);
  }

  const expectedNaiveCalls = metric.staticDirectives * metric.measuredUpdates;
  metric.functionalOk = functionalOk;
  metric.functionalError = functionalError;
  console.log('METRIC ' + JSON.stringify({ expectedNaiveCalls, ...metric }));

  if (!functionalOk) {
    console.log(JSON.stringify({ verdict: 'FAIL(correctness)', reason: 'style-directive behaviour incorrect', functionalError }));
    process.exit(0);
  }

  const efficient = metric.setPropertyCalls === 0;
  console.log(JSON.stringify({ verdict: efficient ? 'PASS(efficient)' : 'FAIL(regressed)', expectedNaiveCalls, metric }));
  process.exit(0);
})();
