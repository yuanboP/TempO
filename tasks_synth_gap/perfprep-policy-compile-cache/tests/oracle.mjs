import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";

function note(message) {
  console.log(`NOTE ${message}`);
}

function finish(verdict) {
  console.log(verdict);
  process.exit(0);
}

let mod;
try {
  mod = await import(new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href);
} catch (err) {
  note(`import of src/index.mjs failed: ${err && err.message}`);
  finish("FAIL(correctness)");
}

const { allows, allowsAll, Compiler } = mod;

const policy = {
  version: 1,
  rules: [
    { effect: "allow", actions: ["file:read"], resources: ["shared/*"] },
    { effect: "allow", actions: ["file:*"], resources: ["team/*"], when: "subject.team == 'platform'" },
    { effect: "deny", actions: ["file:read"], resources: ["shared/secrets"] },
  ],
};

const requests = [
  { action: "file:read", resource: "shared/notes", subject: {} },
  { action: "file:write", resource: "shared/notes", subject: {} },
  { action: "file:read", resource: "shared/secrets", subject: {} },
  { action: "file:write", resource: "team/roadmap", subject: { team: "platform" } },
  { action: "file:write", resource: "team/roadmap", subject: { team: "sales" } },
];
const expected = [true, false, false, true, false];

try {
  assert.equal(typeof allowsAll, "function", "allowsAll must be exported from src/index.mjs");
  const verdicts = allowsAll(policy, requests);
  assert.ok(Array.isArray(verdicts), "allowsAll must return an array");
  assert.deepEqual(verdicts, expected, "allowsAll verdicts or their order are wrong");
  for (let i = 0; i < requests.length; i += 1) {
    assert.equal(verdicts[i], allows(policy, requests[i]), `allowsAll disagrees with allows at index ${i}`);
  }
  assert.deepEqual(allowsAll(policy, []), [], "allowsAll with an empty array must return []");
  let thrown = null;
  try {
    allowsAll({ version: 2, rules: [] }, [requests[0]]);
  } catch (err) {
    thrown = err;
  }
  assert.ok(thrown !== null, "an invalid policy document must throw");
  assert.equal(thrown.name, "PolicyError", "an invalid policy document must throw PolicyError");
  note("functional gate passed");
} catch (err) {
  note(`functional gate failed: ${err && err.message}`);
  finish("FAIL(correctness)");
}

if (typeof Compiler !== "function" || !Compiler.prototype || typeof Compiler.prototype.compile !== "function") {
  note("Compiler.prototype.compile is missing from src/index.mjs");
  finish("FAIL(correctness)");
}

const many = [];
const manyExpected = [];
for (let round = 0; round < 10; round += 1) {
  for (let i = 0; i < requests.length; i += 1) {
    many.push(requests[i]);
    manyExpected.push(expected[i]);
  }
}

let compiles = 0;
const originalCompile = Compiler.prototype.compile;
Compiler.prototype.compile = function (...args) {
  compiles += 1;
  return originalCompile.apply(this, args);
};

let bulk;
let bulkError = null;
try {
  bulk = allowsAll(policy, many);
} catch (err) {
  bulkError = err;
} finally {
  Compiler.prototype.compile = originalCompile;
}

if (bulkError !== null) {
  note(`allowsAll threw on the bulk workload: ${bulkError && bulkError.message}`);
  finish("FAIL(correctness)");
}

try {
  assert.deepEqual(bulk, manyExpected, "allowsAll verdicts are wrong on the bulk workload");
} catch (err) {
  note(`bulk workload failed: ${err && err.message}`);
  finish("FAIL(correctness)");
}

const THRESHOLD = 8;
note(`compile ran ${compiles} time(s) for ${many.length} requests (threshold ${THRESHOLD})`);
if (compiles > THRESHOLD) {
  finish("FAIL(regressed)");
}
finish("PASS(efficient)");
