#!/usr/bin/env node
'use strict';

const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');
const { spawn, spawnSync } = require('child_process');

const repoDir = path.resolve(process.argv[2] || process.env.REPO_DIR || process.cwd());
const leafCount = 100;
const perfLeafNames = Array.from({ length: leafCount }, (_, index) => `leaf-${String(index + 1).padStart(3, '0')}.js`);
const functionalLeafNames = ['declared-a.js', 'declared-b.js', 'declared-c.js'];
const perfCounts = new Map();
const functionalCounts = new Map();

function writeReward(value) {
  try {
    fs.mkdirSync('/logs/verifier', { recursive: true });
    fs.writeFileSync('/logs/verifier/reward.txt', `${value}\n`);
  }
  catch (_) {}
}

function perfTotal() {
  return Array.from(perfCounts.values()).reduce((sum, count) => sum + count, 0);
}

function finish(verdict, details, exitCode) {
  const total = perfTotal();
  const parentGets = perfCounts.get('/perf/parent.js') || 0;
  console.log(`METRIC module_gets=${total}`);
  console.log(`DETAIL parent_gets=${parentGets} leaf_gets=${total - parentGets}`);
  console.log(`DETAIL ${details}`);
  console.log(`VERDICT ${verdict}`);
  writeReward(exitCode === 0 ? 1 : 0);
  process.exitCode = exitCode;
}

function failCorrectness(details) {
  finish('FAIL(correctness)', details, 1);
}

function runBuild() {
  const buildEnv = { ...process.env };
  if (!buildEnv.NODE_OPTIONS && Number(process.versions.node.split('.')[0]) >= 17)
    buildEnv.NODE_OPTIONS = '--openssl-legacy-provider';
  const result = spawnSync('npm', ['run', 'build-browser-dev'], {
    cwd: repoDir,
    encoding: 'utf8',
    timeout: 120000,
    env: buildEnv
  });
  if (result.error || result.status !== 0) {
    const output = `${result.stdout || ''}\n${result.stderr || ''}`.trim().split('\n').slice(-20).join('\n');
    failCorrectness(`browser_build_failed=${JSON.stringify(output)}`);
    return false;
  }
  return true;
}

function findChromium() {
  return [
    process.env.CHROME_BIN,
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable'
  ].filter(Boolean).find(candidate => fs.existsSync(candidate));
}

function perfParentSource() {
  const dependencies = perfLeafNames.map(name => `./${name}`);
  const setters = perfLeafNames.map((_, index) => `function (module) { values[${index}] = module.default; }`);
  return `System.register(${JSON.stringify(dependencies)}, function (_export) {\n` +
    `  var values = new Array(${leafCount});\n` +
    `  return { setters: [${setters.join(',')}], execute: function () { _export('values', values.slice()); } };\n` +
    `});\n`;
}

function leafSource(value) {
  return `System.register([], function (_export) { return { execute: function () { _export('default', ${JSON.stringify(value)}); } }; });\n`;
}

function declarationsObserved() {
  return functionalLeafNames.every(name => functionalCounts.get(`/functional/${name}`) === 1);
}

function pageHtml() {
  const expected = JSON.stringify(Array.from({ length: leafCount }, (_, index) => index + 1));
  const depcache = {
    '/functional/parent.js': functionalLeafNames.map(name => `./${name}`),
    '/perf/parent.js': perfLeafNames.map(name => `./${name}`)
  };
  return `<!doctype html><meta charset="utf-8">\n` +
    `<script type="systemjs-importmap">${JSON.stringify({ depcache })}</script>\n` +
    `<script src="/system.js"></script>\n` +
    `<script>\n` +
    `var expected = ${expected};\n` +
    `function report(body) { return fetch('/report', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }); }\n` +
    `function waitForDeclarations(deadline) {\n` +
    `  return fetch('/functional-status', { cache: 'no-store' }).then(function (response) { return response.json(); }).then(function (status) {\n` +
    `    if (status.observed || Date.now() >= deadline) return status.observed;\n` +
    `    return new Promise(function (resolve) { setTimeout(resolve, 25); }).then(function () { return waitForDeclarations(deadline); });\n` +
    `  });\n` +
    `}\n` +
    `System.import('/functional/parent.js').then(function (module) {\n` +
    `  if (module.ready !== true) throw Error('functional parent export mismatch');\n` +
    `  return waitForDeclarations(Date.now() + 3000);\n` +
    `}).then(function (observed) {\n` +
    `  if (!observed) return report({ functional: false, error: 'declared dependencies were not requested' });\n` +
    `  return System.import('/perf/parent.js').then(function (module) {\n` +
    `    var values = module.values;\n` +
    `    var exportsOk = Array.isArray(values) && values.length === expected.length && values.every(function (value, index) { return value === expected[index]; });\n` +
    `    return report({ functional: true, exportsOk: exportsOk, valuesLength: values && values.length });\n` +
    `  });\n` +
    `}).catch(function (error) { return report({ functional: false, error: String(error && error.stack || error) }); });\n` +
    `</script>\n`;
}

async function main() {
  if (!runBuild())
    return;

  const distFile = path.join(repoDir, 'dist', 'system.min.js');
  if (!fs.existsSync(distFile)) {
    failCorrectness('missing_dist_system_min_js');
    return;
  }

  const chromium = findChromium();
  if (!chromium) {
    failCorrectness('chromium_not_found');
    return;
  }

  let reportReceived = false;
  let reportResolve;
  const reportPromise = new Promise(resolve => { reportResolve = resolve; });

  const server = http.createServer((request, response) => {
    const url = new URL(request.url, 'http://127.0.0.1');
    if (url.pathname === '/') {
      response.writeHead(200, { 'content-type': 'text/html', 'cache-control': 'no-store' });
      response.end(pageHtml());
      return;
    }
    if (url.pathname === '/system.js') {
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      fs.createReadStream(distFile).pipe(response);
      return;
    }
    if (url.pathname === '/functional/parent.js') {
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      response.end("System.register([], function (_export) { return { execute: function () { _export('ready', true); } }; });\n");
      return;
    }
    if (url.pathname.startsWith('/functional/')) {
      const name = path.posix.basename(url.pathname);
      if (!functionalLeafNames.includes(name)) {
        response.writeHead(404).end();
        return;
      }
      functionalCounts.set(url.pathname, (functionalCounts.get(url.pathname) || 0) + 1);
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      response.end(leafSource(name));
      return;
    }
    if (url.pathname === '/functional-status') {
      response.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store' });
      response.end(JSON.stringify({ observed: declarationsObserved() }));
      return;
    }
    if (url.pathname === '/perf/parent.js') {
      perfCounts.set(url.pathname, (perfCounts.get(url.pathname) || 0) + 1);
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      setTimeout(() => response.end(perfParentSource()), 2000);
      return;
    }
    if (url.pathname.startsWith('/perf/leaf-') && url.pathname.endsWith('.js')) {
      const name = path.posix.basename(url.pathname);
      const index = perfLeafNames.indexOf(name);
      if (index === -1) {
        response.writeHead(404).end();
        return;
      }
      perfCounts.set(url.pathname, (perfCounts.get(url.pathname) || 0) + 1);
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      response.end(leafSource(index + 1));
      return;
    }
    if (url.pathname === '/report' && request.method === 'POST') {
      let body = '';
      request.setEncoding('utf8');
      request.on('data', chunk => { body += chunk; });
      request.on('end', () => {
        let report;
        try { report = JSON.parse(body); }
        catch (error) { report = { functional: false, error: `invalid report: ${error.message}` }; }
        reportReceived = true;
        response.writeHead(204, { 'cache-control': 'no-store' });
        response.end();
        reportResolve(report);
      });
      return;
    }
    response.writeHead(404, { 'cache-control': 'no-store' });
    response.end('not found');
  });

  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });

  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'systemjs-oracle-'));
  let browserStderr = '';
  const browser = spawn(chromium, [
    '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
    '--disable-background-networking', '--disable-component-update', '--disable-default-apps',
    '--disable-extensions', '--disable-sync', '--metrics-recording-only', '--no-first-run',
    `--user-data-dir=${userDataDir}`, `http://127.0.0.1:${server.address().port}/`
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  browser.stderr.on('data', chunk => {
    if (browserStderr.length < 8000)
      browserStderr += chunk.toString();
  });

  let runTimeout;
  const timeoutPromise = new Promise(resolve => {
    runTimeout = setTimeout(() => resolve({ functional: false, error: 'browser timeout' }), 30000);
  });
  const exitPromise = new Promise(resolve => browser.once('exit', code => {
    if (!reportReceived)
      resolve({ functional: false, error: `chromium exited ${code}: ${browserStderr.trim().split('\n').slice(-5).join(' | ')}` });
  }));

  const report = await Promise.race([reportPromise, timeoutPromise, exitPromise]);
  clearTimeout(runTimeout);
  if (browser.exitCode === null)
    browser.kill('SIGTERM');
  await new Promise(resolve => server.close(resolve));
  try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch (_) {}

  const parentGets = perfCounts.get('/perf/parent.js') || 0;
  const totalGets = perfTotal();
  const everyLeafOnce = perfLeafNames.every(name => perfCounts.get(`/perf/${name}`) === 1);
  const functionallyCorrect = Boolean(report && report.functional && report.exportsOk && declarationsObserved() && parentGets === 1);

  if (!functionallyCorrect) {
    failCorrectness(`declarations_observed=${declarationsObserved()} exports_ok=${Boolean(report && report.exportsOk)} error=${JSON.stringify(report && report.error || null)}`);
    return;
  }
  if (totalGets === 101 && everyLeafOnce) {
    finish('PASS(efficient)', 'correctness=pass declarations_observed=true every_leaf_once=true', 0);
    return;
  }
  finish('FAIL(regressed)', `correctness=pass declarations_observed=true every_leaf_once=${everyLeafOnce} extra_gets=${totalGets - 101}`, 1);
}

main().catch(error => failCorrectness(`oracle_error=${JSON.stringify(error && error.stack || String(error))}`));
