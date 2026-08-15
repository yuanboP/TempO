// Behavioural tests for gatehouse.

import assert from "node:assert/strict";
import {
  allows,
  decide,
  validatePolicy,
  parseCondition,
  evaluateCondition,
  Compiler,
  Gateway,
  PolicyError,
  formatDecision,
} from "../src/index.mjs";

const tests = [];
function test(name, fn) {
  tests.push([name, fn]);
}

const reports = {
  version: 1,
  rules: [
    { effect: "allow", actions: ["doc:read"], resources: ["reports/*"] },
    { effect: "allow", actions: ["doc:*"], resources: ["drafts/*"], when: "subject.role == 'editor'" },
    { effect: "deny", actions: ["doc:read"], resources: ["reports/payroll"] },
  ],
};

test("a matching allow rule grants the request", () => {
  assert.equal(allows(reports, { action: "doc:read", resource: "reports/q3", subject: {} }), true);
});

test("requests matching no rule are denied", () => {
  assert.equal(allows(reports, { action: "doc:write", resource: "reports/q3", subject: {} }), false);
});

test("deny rules override allow rules", () => {
  assert.equal(allows(reports, { action: "doc:read", resource: "reports/payroll", subject: {} }), false);
});

test("wildcards match any run of characters", () => {
  const subject = { role: "editor" };
  assert.equal(allows(reports, { action: "doc:delete", resource: "drafts/a/b", subject }), true);
});

test("conditions gate rules on request attributes", () => {
  assert.equal(allows(reports, { action: "doc:write", resource: "drafts/plan", subject: { role: "editor" } }), true);
  assert.equal(allows(reports, { action: "doc:write", resource: "drafts/plan", subject: { role: "viewer" } }), false);
});

test("conditions support boolean operators and grouping", () => {
  const node = parseCondition("subject.tier == 2 || (subject.role == 'admin' && !(subject.suspended == true))");
  assert.equal(evaluateCondition(node, { subject: { tier: 2 } }), true);
  assert.equal(evaluateCondition(node, { subject: { role: "admin", suspended: false } }), true);
  assert.equal(evaluateCondition(node, { subject: { role: "admin", suspended: true } }), false);
  assert.equal(evaluateCondition(node, { subject: { role: "viewer" } }), false);
});

test("condition syntax errors raise PolicyError", () => {
  assert.throws(() => parseCondition("subject.role =="), PolicyError);
  assert.throws(() => parseCondition("subject.role == 'editor"), PolicyError);
  assert.throws(() => parseCondition("subject.role == 'a' extra"), PolicyError);
});

test("validatePolicy rejects malformed documents", () => {
  assert.throws(() => validatePolicy(null), PolicyError);
  assert.throws(() => validatePolicy({ version: 2, rules: [] }), PolicyError);
  assert.throws(() => validatePolicy({ version: 1, rules: {} }), PolicyError);
  assert.throws(
    () => validatePolicy({ version: 1, rules: [{ effect: "permit", actions: ["a"], resources: ["r"] }] }),
    PolicyError,
  );
  assert.throws(
    () => validatePolicy({ version: 1, rules: [{ effect: "allow", actions: [], resources: ["r"] }] }),
    PolicyError,
  );
  assert.throws(
    () => validatePolicy({ version: 1, rules: [{ effect: "allow", actions: ["a"], resources: ["r"], when: 5 }] }),
    PolicyError,
  );
});

test("decide reports every matching rule", () => {
  const decision = decide(reports, { action: "doc:read", resource: "reports/payroll", subject: {} });
  assert.equal(decision.allowed, false);
  assert.deepEqual(decision.matched, [
    { index: 0, effect: "allow" },
    { index: 2, effect: "deny" },
  ]);
});

test("the compiler enforces the rule limit", () => {
  const rule = { effect: "allow", actions: ["a"], resources: ["r"] };
  const document = { version: 1, rules: [rule, rule, rule] };
  assert.throws(() => new Compiler({ maxRules: 2 }).compile(document), PolicyError);
});

test("the gateway answers checks for registered policies", () => {
  const gateway = new Gateway();
  gateway.register("reports", reports);
  gateway.register("empty", { version: 1, rules: [] });
  assert.equal(gateway.check("reports", { action: "doc:read", resource: "reports/q3", subject: {} }), true);
  assert.equal(gateway.check("empty", { action: "doc:read", resource: "reports/q3", subject: {} }), false);
  assert.deepEqual(gateway.names(), ["empty", "reports"]);
});

test("the gateway rejects unknown policy names", () => {
  const gateway = new Gateway();
  assert.throws(() => gateway.check("nope", { action: "a", resource: "r", subject: {} }), PolicyError);
  gateway.register("brief", { version: 1, rules: [] });
  gateway.unregister("brief");
  assert.throws(() => gateway.check("brief", { action: "a", resource: "r", subject: {} }), PolicyError);
});

test("formatDecision renders an audit line", () => {
  const decision = decide(reports, { action: "doc:read", resource: "reports/payroll", subject: {} });
  const line = formatDecision("reports", { action: "doc:read", resource: "reports/payroll" }, decision);
  assert.equal(line, "DENY policy=reports action=doc:read resource=reports/payroll rules=0:allow,2:deny");
});

test("missing request fields never match patterns", () => {
  assert.equal(allows(reports, { subject: {} }), false);
});

let failures = 0;
for (const [name, fn] of tests) {
  try {
    fn();
    console.log(`ok - ${name}`);
  } catch (err) {
    failures += 1;
    console.log(`not ok - ${name}`);
    console.log(err);
  }
}
if (failures > 0) {
  console.log(`${failures} of ${tests.length} tests failed`);
  process.exit(1);
}
console.log(`${tests.length} tests passed`);
