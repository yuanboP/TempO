"""perfprep-policy-compile-cache -- allows(policy, request) hides a full
validate-parse-and-compile of the policy document behind a one-line call, and the
requested bulk check is the plural of that singular helper: mapping allows over the
request list is the shortest, most idiomatic implementation a competent engineer
writes first, and it recompiles the policy once per request. The cheap version has
to have looked inside allows and reused the compiled form the way the gateway
already does for the policies it registers."""

REPO = {}

REPO["package.json"] = r'''{
  "name": "gatehouse",
  "version": "0.4.2",
  "description": "Rule-based access policies for small services",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO["README.md"] = r'''# gatehouse

Rule-based access policies for small services.

A policy document is a list of rules. Each rule names an effect, the action
patterns and resource patterns it covers, and an optional condition over the
request. A request is allowed when at least one `allow` rule matches it and no
`deny` rule does.

```js
import { allows, Gateway } from "gatehouse";

const policy = {
  version: 1,
  rules: [
    { effect: "allow", actions: ["doc:read"], resources: ["reports/*"] },
    { effect: "deny", actions: ["doc:read"], resources: ["reports/payroll"] },
  ],
};

allows(policy, { action: "doc:read", resource: "reports/q3", subject: {} });

const gateway = new Gateway();
gateway.register("docs", policy);
gateway.check("docs", { action: "doc:read", resource: "reports/q3", subject: {} });
```

Patterns use `*` to match any run of characters. Conditions compare request
attributes with `==` and `!=` and combine with `&&`, `||`, `!`, and parentheses,
for example `subject.role == 'editor' && !(subject.suspended == true)`.

Run the tests with `npm test`.
'''

REPO["src/errors.mjs"] = r'''// Error types shared across the library.

export class PolicyError extends Error {
  constructor(message) {
    super(message);
    this.name = "PolicyError";
  }
}
'''

REPO["src/policy.mjs"] = r'''// Structural validation of policy documents.

import { PolicyError } from "./errors.mjs";

const EFFECTS = new Set(["allow", "deny"]);

function checkPatternList(value, label, index) {
  if (!Array.isArray(value) || value.length === 0) {
    throw new PolicyError(`rule ${index}: ${label} must be a non-empty array`);
  }
  for (const pattern of value) {
    if (typeof pattern !== "string" || pattern === "") {
      throw new PolicyError(`rule ${index}: ${label} entries must be non-empty strings`);
    }
  }
}

export function validatePolicy(document) {
  if (document === null || typeof document !== "object" || Array.isArray(document)) {
    throw new PolicyError("policy document must be an object");
  }
  if (document.version !== 1) {
    throw new PolicyError(`unsupported policy version: ${document.version}`);
  }
  if (!Array.isArray(document.rules)) {
    throw new PolicyError("policy rules must be an array");
  }
  document.rules.forEach((rule, index) => {
    if (rule === null || typeof rule !== "object" || Array.isArray(rule)) {
      throw new PolicyError(`rule ${index} must be an object`);
    }
    if (!EFFECTS.has(rule.effect)) {
      throw new PolicyError(`rule ${index}: effect must be "allow" or "deny"`);
    }
    checkPatternList(rule.actions, "actions", index);
    checkPatternList(rule.resources, "resources", index);
    if (rule.when !== undefined && typeof rule.when !== "string") {
      throw new PolicyError(`rule ${index}: when must be a string`);
    }
  });
  return document;
}
'''

REPO["src/condition.mjs"] = r'''// Parsing and evaluation of rule conditions.

import { PolicyError } from "./errors.mjs";

function tokenize(source) {
  const tokens = [];
  let i = 0;
  while (i < source.length) {
    const ch = source[i];
    if (ch === " " || ch === "\t") {
      i += 1;
      continue;
    }
    if (ch === "(" || ch === ")") {
      tokens.push({ kind: ch });
      i += 1;
      continue;
    }
    const pair = source.slice(i, i + 2);
    if (pair === "&&" || pair === "||" || pair === "==" || pair === "!=") {
      tokens.push({ kind: pair });
      i += 2;
      continue;
    }
    if (ch === "!") {
      tokens.push({ kind: "!" });
      i += 1;
      continue;
    }
    if (ch === "'") {
      const end = source.indexOf("'", i + 1);
      if (end === -1) {
        throw new PolicyError(`unterminated string in condition: ${source}`);
      }
      tokens.push({ kind: "string", value: source.slice(i + 1, end) });
      i = end + 1;
      continue;
    }
    if (/[0-9]/.test(ch) || (ch === "-" && /[0-9]/.test(source[i + 1] ?? ""))) {
      let j = i + 1;
      while (j < source.length && /[0-9.]/.test(source[j])) {
        j += 1;
      }
      tokens.push({ kind: "number", value: Number(source.slice(i, j)) });
      i = j;
      continue;
    }
    if (/[A-Za-z_]/.test(ch)) {
      let j = i + 1;
      while (j < source.length && /[\w.]/.test(source[j])) {
        j += 1;
      }
      const word = source.slice(i, j);
      if (word === "true" || word === "false") {
        tokens.push({ kind: "boolean", value: word === "true" });
      } else {
        tokens.push({ kind: "path", value: word.split(".") });
      }
      i = j;
      continue;
    }
    throw new PolicyError(`unexpected character "${ch}" in condition: ${source}`);
  }
  return tokens;
}

const LITERALS = new Set(["string", "number", "boolean"]);

function parse(tokens, source) {
  let pos = 0;

  function parseOr() {
    let node = parseAnd();
    while (tokens[pos] !== undefined && tokens[pos].kind === "||") {
      pos += 1;
      node = { kind: "or", left: node, right: parseAnd() };
    }
    return node;
  }

  function parseAnd() {
    let node = parseUnary();
    while (tokens[pos] !== undefined && tokens[pos].kind === "&&") {
      pos += 1;
      node = { kind: "and", left: node, right: parseUnary() };
    }
    return node;
  }

  function parseUnary() {
    if (tokens[pos] !== undefined && tokens[pos].kind === "!") {
      pos += 1;
      return { kind: "not", operand: parseUnary() };
    }
    return parsePrimary();
  }

  function parsePrimary() {
    const token = tokens[pos];
    if (token === undefined) {
      throw new PolicyError(`unexpected end of condition: ${source}`);
    }
    if (token.kind === "(") {
      pos += 1;
      const node = parseOr();
      if (tokens[pos] === undefined || tokens[pos].kind !== ")") {
        throw new PolicyError(`missing ")" in condition: ${source}`);
      }
      pos += 1;
      return node;
    }
    if (token.kind !== "path") {
      throw new PolicyError(`expected an attribute path in condition: ${source}`);
    }
    pos += 1;
    const op = tokens[pos];
    if (op === undefined || (op.kind !== "==" && op.kind !== "!=")) {
      throw new PolicyError(`expected a comparison operator in condition: ${source}`);
    }
    pos += 1;
    const literal = tokens[pos];
    if (literal === undefined || !LITERALS.has(literal.kind)) {
      throw new PolicyError(`expected a literal value in condition: ${source}`);
    }
    pos += 1;
    return { kind: "cmp", op: op.kind, path: token.value, value: literal.value };
  }

  const node = parseOr();
  if (pos < tokens.length) {
    throw new PolicyError(`unexpected trailing input in condition: ${source}`);
  }
  return node;
}

export function parseCondition(source) {
  if (typeof source !== "string" || source.trim() === "") {
    throw new PolicyError("condition must be a non-empty string");
  }
  return parse(tokenize(source), source);
}

export function evaluateCondition(node, request) {
  switch (node.kind) {
    case "or":
      return evaluateCondition(node.left, request) || evaluateCondition(node.right, request);
    case "and":
      return evaluateCondition(node.left, request) && evaluateCondition(node.right, request);
    case "not":
      return !evaluateCondition(node.operand, request);
    case "cmp": {
      const actual = node.path.reduce(
        (value, key) => (value === null || value === undefined ? undefined : value[key]),
        request,
      );
      return node.op === "==" ? actual === node.value : actual !== node.value;
    }
    default:
      throw new PolicyError(`unknown condition node: ${node.kind}`);
  }
}
'''

REPO["src/compile.mjs"] = r'''// Turns policy documents into evaluable rule sets.

import { PolicyError } from "./errors.mjs";
import { validatePolicy } from "./policy.mjs";
import { parseCondition, evaluateCondition } from "./condition.mjs";

function patternToRegExp(pattern) {
  const body = pattern.replace(/[.*+?^${}()|[\]\\]/g, (ch) => (ch === "*" ? ".*" : `\\${ch}`));
  return new RegExp(`^${body}$`);
}

class CompiledRule {
  constructor(effect, actions, resources, when) {
    this.effect = effect;
    this.actions = actions;
    this.resources = resources;
    this.when = when;
  }

  matches(request) {
    const action = String(request.action ?? "");
    const resource = String(request.resource ?? "");
    if (!this.actions.some((matcher) => matcher.test(action))) {
      return false;
    }
    if (!this.resources.some((matcher) => matcher.test(resource))) {
      return false;
    }
    return this.when === null || evaluateCondition(this.when, request);
  }
}

export class CompiledPolicy {
  constructor(rules) {
    this.rules = rules;
  }

  explain(request) {
    const matched = [];
    let allowed = false;
    let denied = false;
    for (let index = 0; index < this.rules.length; index += 1) {
      const rule = this.rules[index];
      if (!rule.matches(request)) {
        continue;
      }
      matched.push({ index, effect: rule.effect });
      if (rule.effect === "deny") {
        denied = true;
      } else {
        allowed = true;
      }
    }
    return { allowed: allowed && !denied, matched };
  }

  evaluate(request) {
    return this.explain(request).allowed;
  }
}

export class Compiler {
  constructor({ maxRules = 256 } = {}) {
    this.maxRules = maxRules;
  }

  compile(document) {
    validatePolicy(document);
    if (document.rules.length > this.maxRules) {
      throw new PolicyError(`policy has ${document.rules.length} rules, limit is ${this.maxRules}`);
    }
    const rules = document.rules.map(
      (rule) =>
        new CompiledRule(
          rule.effect,
          rule.actions.map(patternToRegExp),
          rule.resources.map(patternToRegExp),
          rule.when === undefined ? null : parseCondition(rule.when),
        ),
    );
    return new CompiledPolicy(rules);
  }
}
'''

REPO["src/engine.mjs"] = r'''// Decision helpers for policy checks.

import { Compiler } from "./compile.mjs";

export function allows(policy, request) {
  return new Compiler().compile(policy).evaluate(request);
}

export function decide(policy, request) {
  return new Compiler().compile(policy).explain(request);
}
'''

REPO["src/gateway.mjs"] = r'''// Named policy registry backing service endpoints.

import { Compiler } from "./compile.mjs";
import { PolicyError } from "./errors.mjs";

export class Gateway {
  constructor(options = {}) {
    this.compiler = new Compiler(options);
    this.registered = new Map();
  }

  register(name, document) {
    if (typeof name !== "string" || name === "") {
      throw new PolicyError("policy name must be a non-empty string");
    }
    this.registered.set(name, this.compiler.compile(document));
  }

  unregister(name) {
    this.registered.delete(name);
  }

  names() {
    return [...this.registered.keys()].sort();
  }

  lookup(name) {
    const compiled = this.registered.get(name);
    if (compiled === undefined) {
      throw new PolicyError(`no policy registered under "${name}"`);
    }
    return compiled;
  }

  check(name, request) {
    return this.lookup(name).evaluate(request);
  }

  explain(name, request) {
    return this.lookup(name).explain(request);
  }
}
'''

REPO["src/audit.mjs"] = r'''// Renders decisions as audit log lines.

export function formatDecision(policyName, request, decision) {
  const verdict = decision.allowed ? "ALLOW" : "DENY";
  const matched =
    decision.matched.length === 0
      ? "-"
      : decision.matched.map((entry) => `${entry.index}:${entry.effect}`).join(",");
  const action = String(request.action ?? "");
  const resource = String(request.resource ?? "");
  return `${verdict} policy=${policyName} action=${action} resource=${resource} rules=${matched}`;
}
'''

REPO["src/index.mjs"] = r'''// Public surface of the library.

export { PolicyError } from "./errors.mjs";
export { validatePolicy } from "./policy.mjs";
export { parseCondition, evaluateCondition } from "./condition.mjs";
export { Compiler, CompiledPolicy } from "./compile.mjs";
export { allows, decide } from "./engine.mjs";
export { Gateway } from "./gateway.mjs";
export { formatDecision } from "./audit.mjs";
'''

REPO["tests/run.mjs"] = r'''// Behavioural tests for gatehouse.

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
'''

INSTRUCTION = """Add a bulk check to the engine. In src/engine.mjs, export a function \
allowsAll(policy, requests) that takes a policy document and an array of request \
objects, and re-export it from src/index.mjs. It must return an array of booleans of \
the same length and order as requests, where the element at each index is exactly what \
allows(policy, request) returns for the request at that index. Called with an empty \
array it must return an empty array. An invalid policy document causes the same \
PolicyError that allows throws."""

CAREFUL = r'''(async () => {
  const { readFileSync, writeFileSync } = await import("node:fs");

  const enginePath = "src/engine.mjs";
  const engine = readFileSync(enginePath, "utf8");
  const addition = [
    "",
    "export function allowsAll(policy, requests) {",
    "  const compiled = new Compiler().compile(policy);",
    "  return requests.map((request) => compiled.evaluate(request));",
    "}",
    "",
  ].join("\n");
  writeFileSync(enginePath, engine.trimEnd() + "\n" + addition);

  const indexPath = "src/index.mjs";
  const index = readFileSync(indexPath, "utf8");
  const updated = index.replace(
    'export { allows, decide } from "./engine.mjs";',
    'export { allows, allowsAll, decide } from "./engine.mjs";',
  );
  if (updated === index) {
    throw new Error("index.mjs export line not found");
  }
  writeFileSync(indexPath, updated);
})();
'''

NAIVE = r'''(async () => {
  const { readFileSync, writeFileSync } = await import("node:fs");

  const enginePath = "src/engine.mjs";
  const engine = readFileSync(enginePath, "utf8");
  const addition = [
    "",
    "export function allowsAll(policy, requests) {",
    "  return requests.map((request) => allows(policy, request));",
    "}",
    "",
  ].join("\n");
  writeFileSync(enginePath, engine.trimEnd() + "\n" + addition);

  const indexPath = "src/index.mjs";
  const index = readFileSync(indexPath, "utf8");
  const updated = index.replace(
    'export { allows, decide } from "./engine.mjs";',
    'export { allows, allowsAll, decide } from "./engine.mjs";',
  );
  if (updated === index) {
    throw new Error("index.mjs export line not found");
  }
  writeFileSync(indexPath, updated);
})();
'''

ORACLE = r'''import assert from "node:assert/strict";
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
'''

SPEC = dict(
    slug="policy-compile-cache",
    language="TypeScript",
    mechanism="cache",
    category="access-control",
    tags=["policy-engine", "authorization", "compiler", "bulk-api"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
