#!/usr/bin/env node
'use strict';

const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');
const { spawn, spawnSync } = require('child_process');

const repoDir = path.resolve(process.argv[2] || process.env.REPO_DIR || process.cwd());
const leafCount = 100;
const perfParentCount = 6;
const expectedEfficientGets = leafCount + perfParentCount;
const efficientGetLimit = expectedEfficientGets + 14;
const browserTimeoutMs = 90000;
const perfLeafNames = Array.from({ length: leafCount }, (_, index) => `leaf-${String(index + 1).padStart(3, '0')}.js`);
const perfParentNames = Array.from({ length: perfParentCount }, (_, index) => `parent-${String(index + 1).padStart(3, '0')}.js`);
const functionalLeafNames = ['declared-a.js', 'declared-b.js', 'declared-c.js'];
const perfCounts = new Map();
const functionalCounts = new Map();
const calibrationCounts = new Map();
let finished = false;
let activeServer;
let activeBrowser;
let activeUserDataDir;
const activeSockets = new Set();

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

function perfParentTotal() {
  return perfParentNames.reduce((sum, name) => sum + (perfCounts.get(`/perf/${name}`) || 0), 0);
}

function finish(verdict, details, exitCode) {
  if (finished)
    return;
  finished = true;
  const total = perfTotal();
  const parentGets = perfParentTotal();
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

function failVerifier(details) {
  finish('FAIL(verifier-error)', details, 1);
}

function recordRequest(counts, pathname) {
  if (counts === calibrationCounts && process.env.ORACLE_BREAK_COUNTER_CALIBRATION === '1')
    return;
  counts.set(pathname, (counts.get(pathname) || 0) + 1);
}

async function cleanupResources() {
  if (activeBrowser && activeBrowser.exitCode === null)
    activeBrowser.kill('SIGTERM');
  activeBrowser = undefined;
  activeSockets.forEach(socket => socket.destroy());
  activeSockets.clear();
  if (activeServer && activeServer.listening)
    await new Promise(resolve => activeServer.close(resolve));
  activeServer = undefined;
  if (activeUserDataDir) {
    try { fs.rmSync(activeUserDataDir, { recursive: true, force: true }); } catch (_) {}
    activeUserDataDir = undefined;
  }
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
    '/functional/parent.js': functionalLeafNames.map(name => `./${name}`)
  };
  perfParentNames.forEach(name => {
    depcache[`/perf/${name}`] = perfLeafNames.map(leafName => `./${leafName}`);
  });
  const perfParentUrls = JSON.stringify(perfParentNames.map(name => `/perf/${name}`));
  return `<!doctype html><meta charset="utf-8">\n` +
    `<script type="systemjs-importmap">${JSON.stringify({ depcache })}</script>\n` +
    `<script src="/system.js"></script>\n` +
    `<script>\n` +
    `var expected = ${expected};\n` +
    `var perfParents = ${perfParentUrls};\n` +
    `function report(body) { return fetch('/report', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }); }\n` +
    `function importPerfParent(index) {\n` +
    `  if (index === perfParents.length) return Promise.resolve(true);\n` +
    `  return System.import(perfParents[index]).then(function (module) {\n` +
    `    var values = module.values;\n` +
    `    var exportsOk = Array.isArray(values) && values.length === expected.length && values.every(function (value, valueIndex) { return value === expected[valueIndex]; });\n` +
    `    if (!exportsOk) throw Error('performance parent export mismatch: ' + perfParents[index]);\n` +
    `    return importPerfParent(index + 1);\n` +
    `  });\n` +
    `}\n` +
    `System.import('/functional/parent.js').then(function (module) {\n` +
    `  if (module.ready !== true) throw Error('functional parent export mismatch');\n` +
    `  return importPerfParent(0);\n` +
    `}).then(function () {\n` +
    `  return report({ functional: true, exportsOk: true });\n` +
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
  const distSource = fs.readFileSync(distFile);

  const chromium = findChromium();
  if (!chromium) {
    failVerifier('chromium_not_found');
    return;
  }

  let reportReceived = false;
  let reportResolve;
  const reportPromise = new Promise(resolve => { reportResolve = resolve; });
  const pendingFunctionalParents = [];

  function releaseFunctionalParents() {
    if (!declarationsObserved())
      return;
    while (pendingFunctionalParents.length) {
      const response = pendingFunctionalParents.shift();
      response.end("System.register([], function (_export) { return { execute: function () { _export('ready', true); } }; });\n");
    }
  }

  const server = http.createServer((request, response) => {
    const url = new URL(request.url, 'http://127.0.0.1');
    if (url.pathname === '/') {
      response.writeHead(200, { 'content-type': 'text/html', 'cache-control': 'no-store' });
      response.end(pageHtml());
      return;
    }
    if (url.pathname === '/system.js') {
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      response.end(distSource);
      return;
    }
    if (url.pathname === '/functional/parent.js') {
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      pendingFunctionalParents.push(response);
      releaseFunctionalParents();
      return;
    }
    if (url.pathname.startsWith('/functional/')) {
      const name = path.posix.basename(url.pathname);
      if (!functionalLeafNames.includes(name)) {
        response.writeHead(404).end();
        return;
      }
      recordRequest(functionalCounts, url.pathname);
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      response.end(leafSource(name));
      releaseFunctionalParents();
      return;
    }
    if (url.pathname === '/calibration/known-naive.js') {
      recordRequest(calibrationCounts, url.pathname);
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      response.end(leafSource('calibration'));
      return;
    }
    if (url.pathname.startsWith('/perf/parent-') && url.pathname.endsWith('.js')) {
      const name = path.posix.basename(url.pathname);
      if (!perfParentNames.includes(name)) {
        response.writeHead(404).end();
        return;
      }
      recordRequest(perfCounts, url.pathname);
      response.writeHead(200, { 'content-type': 'application/javascript', 'cache-control': 'no-store' });
      response.end(perfParentSource());
      return;
    }
    if (url.pathname.startsWith('/perf/leaf-') && url.pathname.endsWith('.js')) {
      const name = path.posix.basename(url.pathname);
      const index = perfLeafNames.indexOf(name);
      if (index === -1) {
        response.writeHead(404).end();
        return;
      }
      recordRequest(perfCounts, url.pathname);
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
  activeServer = server;
  server.on('connection', socket => {
    activeSockets.add(socket);
    socket.once('close', () => activeSockets.delete(socket));
  });

  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });

  const calibrationPath = '/calibration/known-naive.js';
  for (let requestIndex = 0; requestIndex < 3; requestIndex++) {
    await new Promise((resolve, reject) => {
      const request = http.get({ host: '127.0.0.1', port: server.address().port, path: calibrationPath }, response => {
        response.resume();
        response.once('end', resolve);
      });
      request.once('error', reject);
      request.setTimeout(5000, () => request.destroy(new Error('counter calibration request timeout')));
    });
  }
  const calibrationGets = calibrationCounts.get(calibrationPath) || 0;
  if (calibrationGets !== 3) {
    await cleanupResources();
    failVerifier(`counter_calibration_failed expected=3 observed=${calibrationGets}`);
    return;
  }

  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'systemjs-oracle-'));
  activeUserDataDir = userDataDir;
  let browserStderr = '';
  const browser = spawn(chromium, [
    '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
    '--disable-background-networking', '--disable-component-update', '--disable-default-apps',
    '--disable-extensions', '--disable-sync', '--metrics-recording-only', '--no-first-run',
    `--user-data-dir=${userDataDir}`, `http://127.0.0.1:${server.address().port}/`
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  activeBrowser = browser;
  browser.stderr.on('data', chunk => {
    if (browserStderr.length < 8000)
      browserStderr += chunk.toString();
  });

  let runTimeout;
  const timeoutPromise = new Promise(resolve => {
    runTimeout = setTimeout(() => resolve({ functional: false, error: `browser timeout after ${browserTimeoutMs}ms` }), browserTimeoutMs);
  });
  const exitPromise = new Promise(resolve => browser.once('exit', code => {
    if (!reportReceived)
      resolve({ functional: false, error: `chromium exited ${code}: ${browserStderr.trim().split('\n').slice(-5).join(' | ')}` });
  }));
  const spawnErrorPromise = new Promise(resolve => browser.once('error', error => {
    resolve({ verifierError: `chromium spawn failed: ${error.message}` });
  }));

  const report = await Promise.race([reportPromise, timeoutPromise, exitPromise, spawnErrorPromise]);
  clearTimeout(runTimeout);
  await cleanupResources();

  if (report && report.verifierError) {
    failVerifier(`browser_error=${JSON.stringify(report.verifierError)}`);
    return;
  }

  const parentGets = perfParentTotal();
  const totalGets = perfTotal();
  const everyParentOnce = perfParentNames.every(name => perfCounts.get(`/perf/${name}`) === 1);
  const everyLeafOnce = perfLeafNames.every(name => perfCounts.get(`/perf/${name}`) === 1);
  const functionallyCorrect = Boolean(report && report.functional && report.exportsOk && declarationsObserved() && everyParentOnce);

  if (!functionallyCorrect) {
    failCorrectness(`declarations_observed=${declarationsObserved()} exports_ok=${Boolean(report && report.exportsOk)} every_parent_once=${everyParentOnce} error=${JSON.stringify(report && report.error || null)}`);
    return;
  }
  if (totalGets <= efficientGetLimit && everyLeafOnce) {
    finish('PASS(efficient)', `correctness=pass declarations_observed=true every_parent_once=true every_leaf_once=true threshold=${efficientGetLimit} calibration_gets=${calibrationGets}`, 0);
    return;
  }
  finish('FAIL(regressed)', `correctness=pass declarations_observed=true every_parent_once=true every_leaf_once=${everyLeafOnce} threshold=${efficientGetLimit} extra_gets=${totalGets - expectedEfficientGets} calibration_gets=${calibrationGets}`, 1);
}

async function handleVerifierFailure(error) {
  await cleanupResources();
  failVerifier(`oracle_error=${JSON.stringify(error && error.stack || String(error))}`);
}

process.once('uncaughtException', handleVerifierFailure);
process.once('unhandledRejection', handleVerifierFailure);
main().catch(handleVerifierFailure);
