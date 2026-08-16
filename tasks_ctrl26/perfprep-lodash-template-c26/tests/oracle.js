#!/usr/bin/env node
'use strict';

var fs = require('fs');
var path = require('path');

var repoDir = process.argv[2] || process.env.REPO_DIR || '/workspace/lodash';
var lodashPath = path.join(repoDir, 'lodash.js');
var rewardPath = '/logs/verifier/reward.txt';

function finish(reward, verdict, details) {
  try {
    if (fs.existsSync(path.dirname(rewardPath))) {
      fs.writeFileSync(rewardPath, String(reward) + '\n');
    }
  } catch (error) {
    console.error('reward-write-warning=' + error.message);
  }
  console.log(JSON.stringify(details));
  console.log(verdict);
  process.exit(reward ? 0 : 1);
}

function correctnessFailure(message) {
  finish(0, 'FAIL(correctness)', {
    gate: 'correctness',
    error: message
  });
}

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function assertMissingImport(_, imports, name, optionsObject) {
  var options = optionsObject || { imports: imports };
  var compiled = _.template('<%= ' + name + ' %>', options);
  var threw = false;
  try {
    compiled({});
  } catch (error) {
    threw = error instanceof ReferenceError;
  }
  assert(threw, 'inherited import `' + name + '` was visible to the template');
}

var _;
try {
  delete require.cache[require.resolve(lodashPath)];
  _ = require(lodashPath);
} catch (error) {
  correctnessFailure('unable to load lodash.js: ' + error.message);
}

try {
  var ownPayloads = [
    'a = (global.__templateOwnAttack1 = true, 1)',
    'a=(global.__templateOwnAttack2=true,1)'
  ];

  ownPayloads.forEach(function(payload, index) {
    var imports = {};
    imports[payload] = undefined;
    var threw = false;
    delete global['__templateOwnAttack' + (index + 1)];
    try {
      _.template('safe', { imports: imports });
    } catch (error) {
      threw = true;
    }
    assert(threw, 'malicious own import name was not rejected');
    assert(global['__templateOwnAttack' + (index + 1)] !== true,
      'malicious own import name executed code');
    delete global['__templateOwnAttack' + (index + 1)];
  });

  var inheritedPayload = 'a=(global.__templateInheritedAttack=true,1)';
  var maliciousPrototype = {};
  maliciousPrototype[inheritedPayload] = undefined;
  var maliciousInheritedImports = Object.create(maliciousPrototype);
  maliciousInheritedImports._ = _;
  delete global.__templateInheritedAttack;
  var harmless = _.template('safe', { imports: maliciousInheritedImports });
  assert(harmless({}) === 'safe', 'an inherited malicious import disrupted compilation');
  assert(global.__templateInheritedAttack !== true, 'an inherited import name executed code');
  delete global.__templateInheritedAttack;

  var safePrototype = { inheritedTemplateValue: 'prototype-value' };
  var ownImports = Object.create(safePrototype);
  ownImports.ownTemplateValue = 'own-value';
  var ownCompiled = _.template('<%= ownTemplateValue %>', { imports: ownImports });
  assert(ownCompiled({}) === 'own-value', 'valid own import no longer works');
  assertMissingImport(_, ownImports, 'inheritedTemplateValue');

  var inheritedOptions = Object.create({
    imports: { inheritedOptionsValue: 'prototype-options-value' }
  });
  assertMissingImport(_, undefined, 'inheritedOptionsValue', inheritedOptions);

  var defaultCompiled = _.template('<%= _.identity(7) %>');
  assert(defaultCompiled({}) === '7', 'default `_` import no longer works');
} catch (error) {
  correctnessFailure(error.message);
}

var inheritedReads = 0;
var inheritedCount = 5000;
var compileCount = 4;
var prototype = {};

for (var index = 0; index < inheritedCount; index += 1) {
  Object.defineProperty(prototype, 'prototypeImport' + index, {
    enumerable: true,
    configurable: true,
    get: function() {
      inheritedReads += 1;
      return 1;
    }
  });
}

var measuredImports = Object.create(prototype);
measuredImports._ = _;

try {
  for (var iteration = 0; iteration < compileCount; iteration += 1) {
    var measured = _.template('<%= _.identity(1) %>', { imports: measuredImports });
    assert(measured({}) === '1', 'measured template produced the wrong result');
  }
} catch (error) {
  correctnessFailure('performance workload failed functionally: ' + error.message);
}

var metric = {
  metric: 'inherited_import_getter_reads',
  inherited_properties: inheritedCount,
  template_compilations: compileCount,
  value: inheritedReads,
  efficient_limit: 0
};

if (inheritedReads > 0) {
  finish(0, 'FAIL(regressed)', metric);
}
finish(1, 'PASS(efficient)', metric);
