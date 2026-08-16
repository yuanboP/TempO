#!/usr/bin/env node
'use strict';

const assert = require('assert');
const http = require('http');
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

function fail(kind, error) {
  const message = error && error.stack ? error.stack : String(error);
  console.log(`VERDICT FAIL(${kind})`);
  console.log(message);
  process.exit(1);
}

function calibrateCounter() {
  constructorCalls = 0;
  new urlModule.URL('http://calibration.example/one');
  new urlModule.URL('http://calibration.example/two');
  assert.strictEqual(constructorCalls, 2, 'URL constructor counter calibration failed');
  constructorCalls = 0;
}

function makeRequest(Koa, options, check) {
  return new Promise((resolve, reject) => {
    const app = new Koa();
    app.silent = true;
    app.proxy = !!options.proxy;

    let applicationError;
    app.on('error', error => {
      applicationError = error;
    });

    app.use(async ctx => {
      check(ctx);
      ctx.body = 'ok';
    });

    const server = app.listen(0, '127.0.0.1');
    server.once('error', reject);
    server.once('listening', () => {
      const headers = {};
      if (options.host !== undefined) headers.host = options.host;
      if (options.forwardedHost !== undefined) headers['x-forwarded-host'] = options.forwardedHost;

      const request = http.request({
        hostname: '127.0.0.1',
        port: server.address().port,
        path: options.path || '/',
        method: 'GET',
        headers,
        setHost: options.host !== undefined
      }, response => {
        response.resume();
        response.once('end', () => {
          server.close(error => {
            if (error) return reject(error);
            if (applicationError) return reject(applicationError);
            try {
              assert.strictEqual(response.statusCode, 200);
              resolve();
            } catch (assertionError) {
              reject(assertionError);
            }
          });
        });
      });

      request.once('error', error => {
        server.close(() => reject(error));
      });
      request.end();
    });
  });
}

async function functionalChecks(Koa) {
  await makeRequest(Koa, { host: 'example.com:3000' }, ctx => {
    assert.strictEqual(ctx.request.hostname, 'example.com');
  });

  await makeRequest(Koa, { host: '[::1]:805' }, ctx => {
    assert.strictEqual(ctx.request.hostname, '[::1]');
    assert(ctx.request.URL instanceof NativeURL, 'request.URL must be a WHATWG URL');
    assert.strictEqual(ctx.request.URL.hostname, '[::1]');
  });

  await makeRequest(Koa, { host: '[2001:0db8:0000:0000:0000:0000:1428:57ab]:805' }, ctx => {
    assert.strictEqual(ctx.request.hostname, '[2001:db8::1428:57ab]');
  });

  await makeRequest(Koa, { host: '[invalidIPv6]:805' }, ctx => {
    assert.doesNotThrow(() => ctx.request.URL);
    assert.strictEqual(ctx.request.hostname, '');
  });

  await makeRequest(Koa, {}, ctx => {
    assert.doesNotThrow(() => ctx.request.URL);
  });

  await makeRequest(Koa, { host: '[2001:db8::1]:805' }, ctx => {
    assert(ctx.URL instanceof NativeURL, 'ctx.URL must delegate a WHATWG URL');
    assert.strictEqual(ctx.URL.hostname, '[2001:db8::1]');
  });

  await makeRequest(Koa, {
    host: 'example.com',
    forwardedHost: '[2001:db8::2]:805, example.com',
    proxy: true
  }, ctx => {
    assert.strictEqual(ctx.request.hostname, '[2001:db8::2]');
  });
}

async function measureRequest(Koa, host, expectedHostname, reads) {
  constructorCalls = 0;
  await makeRequest(Koa, { host }, ctx => {
    for (let index = 0; index < reads; index++) {
      assert.strictEqual(ctx.request.hostname, expectedHostname);
    }
  });
  return constructorCalls;
}

async function main() {
  try {
    calibrateCounter();
  } catch (error) {
    fail('verifier-error', error);
  }

  let Koa;
  try {
    Koa = require(repo);
  } catch (error) {
    fail('correctness', error);
  }

  try {
    await functionalChecks(Koa);
  } catch (error) {
    fail('correctness', error);
  }

  try {
    const reads = 10000;
    const firstCalls = await measureRequest(
      Koa,
      '[2001:db8::1428:57ab]:805',
      '[2001:db8::1428:57ab]',
      reads
    );
    const secondCalls = await measureRequest(
      Koa,
      '[2001:db8::1]:806',
      '[2001:db8::1]',
      reads
    );

    console.log(`METRIC url_constructor_calls first=${firstCalls} second=${secondCalls} reads_per_request=${reads}`);

    if (firstCalls !== 1 || secondCalls !== 1) {
      console.log('VERDICT FAIL(regressed)');
      process.exit(1);
    }

    console.log('VERDICT PASS(efficient)');
  } catch (error) {
    fail('correctness', error);
  }
}

main().catch(error => fail('verifier-error', error));
