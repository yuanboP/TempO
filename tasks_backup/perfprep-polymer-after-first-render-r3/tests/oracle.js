#!/usr/bin/env node
'use strict';

var fs = require('fs');
var path = require('path');
var vm = require('vm');

var repoRoot = process.argv[2] || '/app';
var sourcePath = path.join(repoRoot, 'src/lib/render-status.html');
var batchSize = 10000;
var maxEfficientSchedules = 2;

function failCorrectness(message) {
  console.log('metric scheduling_enqueues=n/a');
  console.log('FAIL(correctness): ' + message);
  process.exit(1);
}

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function loadPublicApi() {
  var html = fs.readFileSync(sourcePath, 'utf8');
  var scriptMatch = html.match(/<script[^>]*>([\s\S]*?)<\/script>/i);
  assert(scriptMatch, 'src/lib/render-status.html does not contain an executable script');

  var queue = [];
  var schedulingEnqueues = 0;

  function schedule(callback) {
    assert(typeof callback === 'function', 'scheduler received a non-function callback');
    schedulingEnqueues += 1;
    queue.push(callback);
    return schedulingEnqueues;
  }

  var context = {
    Polymer: { nar: [] },
    requestAnimationFrame: schedule,
    setTimeout: schedule,
    clearTimeout: function() {},
    console: console
  };
  context.window = {
    requestAnimationFrame: schedule,
    setTimeout: schedule,
    clearTimeout: context.clearTimeout
  };

  vm.runInNewContext(scriptMatch[1], context, { filename: sourcePath });
  assert(context.Polymer.RenderStatus, 'Polymer.RenderStatus is not defined');

  return {
    renderStatus: context.Polymer.RenderStatus,
    drain: function() {
      var steps = 0;
      while (queue.length) {
        var callback = queue.shift();
        callback();
        steps += 1;
        assert(steps <= 1000000, 'scheduled callbacks did not settle');
      }
    },
    resetMetric: function() {
      schedulingEnqueues = 0;
    },
    metric: function() {
      return schedulingEnqueues;
    }
  };
}

function verifyCorrectness() {
  var harness = loadPublicApi();
  var api = harness.renderStatus;
  assert(typeof api.afterFirstRender === 'function',
      'Polymer.RenderStatus.afterFirstRender is missing');

  var calls = [];
  var firstReceiver = { name: 'first' };
  var secondReceiver = { name: 'second' };

  api.afterFirstRender(firstReceiver, function(left, right) {
    calls.push({ receiver: this, args: [left, right], order: 1 });
  }, ['alpha', 7]);
  api.afterFirstRender(secondReceiver, function(value) {
    calls.push({ receiver: this, args: [value], order: 2 });
  }, ['beta']);

  assert(calls.length === 0, 'callbacks registered before first render ran synchronously');
  harness.drain();
  assert(calls.length === 2, 'callbacks registered before first render did not each run once');
  assert(calls[0].order === 1 && calls[1].order === 2,
      'callbacks did not run in registration order');
  assert(calls[0].receiver === firstReceiver && calls[1].receiver === secondReceiver,
      'callback receiver was not the supplied element');
  assert(calls[0].args[0] === 'alpha' && calls[0].args[1] === 7,
      'first callback arguments were not preserved');
  assert(calls[1].args[0] === 'beta', 'second callback arguments were not preserved');

  var lateCalls = 0;
  var lateReceiver = { name: 'late' };
  api.afterFirstRender(lateReceiver, function() {
    assert(this === lateReceiver, 'post-ready callback receiver was not preserved');
    assert(arguments.length === 0, 'omitted args should invoke with no arguments');
    lateCalls += 1;
  });
  assert(lateCalls === 0, 'callback registered after readiness ran synchronously');
  harness.drain();
  assert(lateCalls === 1, 'callback registered after readiness did not run exactly once');
}

function measureBatch() {
  var harness = loadPublicApi();
  var api = harness.renderStatus;
  var completed = 0;
  var expectedOrder = 0;
  var sharedReceiver = { batch: true };

  harness.drain();
  harness.resetMetric();

  for (var index = 0; index < batchSize; index++) {
    api.afterFirstRender(sharedReceiver, function(registrationIndex, marker) {
      assert(this === sharedReceiver, 'batch callback receiver changed');
      assert(registrationIndex === expectedOrder, 'batch callback order or arguments changed');
      assert(marker === 'marker', 'batch callback arguments changed');
      expectedOrder += 1;
      completed += 1;
    }, [index, 'marker']);
  }

  assert(completed === 0, 'batch callbacks ran synchronously');
  harness.drain();
  assert(completed === batchSize, 'not every batch callback ran exactly once');
  assert(expectedOrder === batchSize, 'batch callback order was incomplete');
  return harness.metric();
}

try {
  verifyCorrectness();
} catch (error) {
  failCorrectness(error.message);
}

var metric;
try {
  metric = measureBatch();
} catch (error) {
  failCorrectness(error.message);
}

console.log('metric scheduling_enqueues=' + metric + ' registrations=' + batchSize);
if (metric <= maxEfficientSchedules) {
  console.log('PASS(efficient)');
  process.exit(0);
}

console.log('FAIL(regressed): expected at most ' + maxEfficientSchedules +
    ' scheduling enqueues after registration, observed ' + metric);
process.exit(1);
