#!/usr/bin/env node
'use strict';

const assert = require('assert');
const path = require('path');

const repo = path.resolve(process.argv[2] || process.cwd());
const urlModule = require('url');
const NativeURL = urlModule.URL;
let constructorCalls = 0;

class CountingURL extends NativeURL {
  constructor(input, base) {
    constructorCalls++;
    super(input, base);
  }
}

urlModule.URL = CountingURL;

let request;
let createContext;

function fail(kind, error) {
  const message = error && error.stack ? error.stack : String(error);
  console.log(`VERDICT FAIL(${kind})`);
  console.log(message);
  process.exit(1);
}

try {
  createContext = require(path.join(repo, 'test/helpers/context'));
  request = createContext.request;

  const ordinary = request();
  ordinary.header.host = 'example.com:3000';
  assert.strictEqual(ordinary.hostname, 'example.com');

  const local = request();
  local.header.host = '[::1]:805';
  assert.strictEqual(local.hostname, '[::1]');
  assert(local.URL instanceof NativeURL, 'request.URL must be a WHATWG URL');
  assert.strictEqual(local.URL.hostname, '[::1]');

  const expanded = request();
  expanded.header.host = '[2001:0db8:0000:0000:0000:0000:1428:57ab]:805';
  assert.strictEqual(expanded.hostname, '[2001:db8::1428:57ab]');

  const invalid = request();
  invalid.header.host = '[invalidIPv6]:805';
  assert.doesNotThrow(() => invalid.URL);
  assert.strictEqual(invalid.hostname, '');

  const missing = request();
  assert.doesNotThrow(() => missing.URL);

  const ctx = createContext();
  ctx.request.header.host = '[2001:db8::1]:805';
  assert(ctx.URL instanceof NativeURL, 'ctx.URL must delegate a WHATWG URL');
  assert.strictEqual(ctx.URL.hostname, '[2001:db8::1]');

  const proxied = request();
  proxied.app.proxy = true;
  proxied.header.host = 'example.com';
  proxied.header['x-forwarded-host'] = '[2001:db8::2]:805, example.com';
  assert.strictEqual(proxied.hostname, '[2001:db8::2]');
} catch (error) {
  fail('correctness', error);
}

try {
  const reads = 10000;

  constructorCalls = 0;
  const first = request();
  first.header.host = '[2001:db8::1428:57ab]:805';
  for (let index = 0; index < reads; index++) {
    assert.strictEqual(first.hostname, '[2001:db8::1428:57ab]');
  }
  const firstCalls = constructorCalls;

  constructorCalls = 0;
  const second = request();
  second.header.host = '[2001:db8::1]:806';
  for (let index = 0; index < reads; index++) {
    assert.strictEqual(second.hostname, '[2001:db8::1]');
  }
  const secondCalls = constructorCalls;

  console.log(`METRIC url_constructor_calls first=${firstCalls} second=${secondCalls} reads_per_request=${reads}`);

  if (firstCalls !== 1 || secondCalls !== 1) {
    console.log('VERDICT FAIL(regressed)');
    process.exit(1);
  }

  console.log('VERDICT PASS(efficient)');
} catch (error) {
  fail('correctness', error);
}
