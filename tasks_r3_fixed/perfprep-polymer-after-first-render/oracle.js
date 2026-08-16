#!/usr/bin/env node
'use strict';

var fs = require('fs');
var path = require('path');
var vm = require('vm');

var repoRoot = process.argv[2] || '/app';
var publicArtifactPath = path.join(repoRoot, 'dist/polymer-micro.html');
var batchSize = 10000;
var maxEfficientSchedules = 2;
var calibrationRegistrations = 3;
var expectedCalibrationSchedules = calibrationRegistrations * 2;

function failCorrectness(message) {
  console.log('metric scheduling_enqueues=n/a');
  console.log('FAIL(correctness): ' + message);
  process.exit(1);
}

function failVerifier(message, observed) {
  console.log('metric calibration_scheduling_enqueues=' + observed +
      ' expected=' + expectedCalibrationSchedules);
  console.log('FAIL(verifier-error): ' + message);
  process.exit(1);
}

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function createScheduler() {
  var queue = [];
  var schedulingEnqueues = 0;

  function schedule(callback) {
    assert(typeof callback === 'function', 'scheduler received a non-function callback');
    schedulingEnqueues += 1;
    queue.push(callback);
    return schedulingEnqueues;
  }

  return {
    schedule: schedule,
    runFrame: function() {
      var frame = queue;
      queue = [];
      for (var index = 0; index < frame.length; index++) {
        frame[index]();
      }
      return frame.length;
    },
    drain: function() {
      var frames = 0;
      while (queue.length) {
        this.runFrame();
        frames += 1;
        assert(frames <= 1000, 'scheduled callbacks did not settle');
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

function calibrateInstrumentation() {
  var scheduler = createScheduler();
  var completed = 0;

  scheduler.resetMetric();
  for (var index = 0; index < calibrationRegistrations; index++) {
    scheduler.schedule(function() {
      scheduler.schedule(function() {
        completed += 1;
      });
    });
  }
  scheduler.drain();

  var observed = scheduler.metric();
  if (observed !== expectedCalibrationSchedules ||
      completed !== calibrationRegistrations) {
    failVerifier('scheduling instrumentation failed its known-naive positive control',
        observed);
  }
}

function createElementConstructor() {
  return function Element() {};
}

function loadPublicApi() {
  var html = fs.readFileSync(publicArtifactPath, 'utf8');
  var scripts = [];
  var scriptPattern = /<script[^>]*>([\s\S]*?)<\/script>/gi;
  var scriptMatch;
  while ((scriptMatch = scriptPattern.exec(html))) {
    scripts.push(scriptMatch[1]);
  }
  assert(scripts.length > 0,
      'dist/polymer-micro.html does not contain an executable script');

  var scheduler = createScheduler();
  var Element = createElementConstructor();
  var HTMLElement = createElementConstructor();
  HTMLElement.prototype = Object.create(Element.prototype);
  HTMLElement.prototype.constructor = HTMLElement;

  var document = {
    body: { removeAttribute: function() {} },
    readyState: 'loading',
    createElement: function() {
      var element = Object.create(HTMLElement.prototype);
      element.getAttribute = function() { return null; };
      element.hasAttribute = function() { return false; };
      element.hasAttributes = function() { return false; };
      element.removeAttribute = function() {};
      element.setAttribute = function() {};
      return element;
    },
    registerElement: function(name, options) {
      return options || function() {};
    }
  };

  var context = {
    document: document,
    location: { search: '' },
    navigator: { userAgent: '' },
    Element: Element,
    HTMLElement: HTMLElement,
    addEventListener: function() {},
    requestAnimationFrame: scheduler.schedule,
    setTimeout: scheduler.schedule,
    clearTimeout: function() {},
    console: console
  };
  context.window = context;

  for (var index = 0; index < scripts.length; index++) {
    vm.runInNewContext(scripts[index], context, {
      filename: publicArtifactPath + '#script-' + (index + 1)
    });
  }
  assert(context.Polymer.RenderStatus, 'Polymer.RenderStatus is not defined');

  return {
    renderStatus: context.Polymer.RenderStatus,
    importStatus: context.Polymer.ImportStatus,
    runFrame: scheduler.runFrame,
    drain: scheduler.drain,
    resetMetric: scheduler.resetMetric,
    metric: scheduler.metric
  };
}

function verifyCorrectness() {
  var harness = loadPublicApi();
  var api = harness.renderStatus;
  assert(typeof api.afterFirstRender === 'function',
      'Polymer.RenderStatus.afterFirstRender is missing');
  assert(harness.importStatus === api,
      'Polymer.ImportStatus is no longer an alias of Polymer.RenderStatus');
  assert(harness.importStatus.whenLoaded === api.whenReady,
      'Polymer.ImportStatus.whenLoaded is no longer an alias of whenReady');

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
  harness.runFrame();
  assert(calls.length === 0, 'callbacks ran in the first-render readiness frame');
  harness.runFrame();
  assert(calls.length === 0,
      'callbacks ran in the first animation frame after readiness');
  harness.runFrame();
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
  harness.runFrame();
  assert(lateCalls === 0,
      'post-ready callback ran in the first scheduled animation frame');
  harness.runFrame();
  assert(lateCalls === 1, 'callback registered after readiness did not run exactly once');

  var compatibilityHarness = loadPublicApi();
  var compatibilityCalls = 0;
  compatibilityHarness.importStatus.whenLoaded(function() {
    compatibilityCalls += 1;
  });
  assert(compatibilityCalls === 0,
      'ImportStatus.whenLoaded registered before readiness ran synchronously');
  compatibilityHarness.runFrame();
  assert(compatibilityCalls === 1,
      'ImportStatus.whenLoaded did not retain pre-readiness behavior');
  compatibilityHarness.importStatus.whenLoaded(function() {
    compatibilityCalls += 1;
  });
  assert(compatibilityCalls === 2,
      'ImportStatus.whenLoaded did not retain post-readiness behavior');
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

calibrateInstrumentation();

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
