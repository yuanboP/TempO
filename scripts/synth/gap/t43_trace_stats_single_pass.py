"""perfprep-trace-stats-single-pass -- The stats module holds six per-metric helpers
(spanCount, totalDuration, maxDepth, errorCount, slowestSpan, serviceNames), each a
self-contained recursion over the span tree, and the request asks for an overview that
reports every metric for one trace: the six-line composition of those helpers is the
implementation a competent engineer writes first, because it reuses tested code and reads
perfectly -- and it traverses the tree six times. The cheap version visits every span
once, most naturally through the walkSpans visitor framework that the flamegraph builder
already uses to run several accumulators over a single traversal; nothing in the request
or the repository names that concern, so only an agent that looks inside the helpers
notices the repeated walks."""

REPO = {}

REPO["package.json"] = r'''{
  "name": "spanlens",
  "version": "0.4.2",
  "description": "Viewer toolkit for distributed trace exports",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO["README.md"] = r'''# spanlens

A small viewer toolkit for distributed trace exports. It parses an exported
trace into a span tree, computes per-trace statistics, and builds flamegraphs
from the same tree.

```js
import { parseTrace, spanCount, buildFlamegraph } from "spanlens";

const root = parseTrace(records);
console.log(spanCount(root));
console.log(buildFlamegraph(root).folded.join("\n"));
```
'''

REPO["src/span.mjs"] = r'''export class Span {
  #children = [];

  constructor(name, service, start, end, status = "ok") {
    this.name = name;
    this.service = service;
    this.start = start;
    this.end = end;
    this.status = status;
  }

  addChild(span) {
    this.#children.push(span);
  }

  childSpans() {
    return this.#children;
  }

  duration() {
    return this.end - this.start;
  }
}
'''

REPO["src/parse.mjs"] = r'''import { Span } from "./span.mjs";

export function parseTrace(records) {
  const entries = new Map();
  for (const record of records) {
    const span = new Span(
      record.name,
      record.service,
      record.start,
      record.end,
      record.status ?? "ok",
    );
    entries.set(record.id, { span, parent: record.parent ?? null });
  }
  let root = null;
  for (const { span, parent } of entries.values()) {
    if (parent === null) {
      if (root !== null) throw new Error("trace has more than one root span");
      root = span;
      continue;
    }
    const owner = entries.get(parent);
    if (owner === undefined) throw new Error(`unknown parent span: ${parent}`);
    owner.span.addChild(span);
  }
  if (root === null) throw new Error("trace has no root span");
  return root;
}
'''

REPO["src/walk.mjs"] = r'''export function walkSpans(root, visitors) {
  const descend = (span, depth) => {
    for (const visitor of visitors) visitor.enter?.(span, depth);
    for (const child of span.childSpans()) descend(child, depth + 1);
    for (const visitor of visitors) visitor.exit?.(span, depth);
  };
  descend(root, 1);
}
'''

REPO["src/stats.mjs"] = r'''export function spanCount(root) {
  let count = 1;
  for (const child of root.childSpans()) count += spanCount(child);
  return count;
}

export function totalDuration(root) {
  let total = root.duration();
  for (const child of root.childSpans()) total += totalDuration(child);
  return total;
}

export function maxDepth(root) {
  let deepest = 0;
  for (const child of root.childSpans()) deepest = Math.max(deepest, maxDepth(child));
  return deepest + 1;
}

export function errorCount(root) {
  let count = root.status === "error" ? 1 : 0;
  for (const child of root.childSpans()) count += errorCount(child);
  return count;
}

export function slowestSpan(root) {
  let slowest = root;
  for (const child of root.childSpans()) {
    const candidate = slowestSpan(child);
    if (candidate.duration() > slowest.duration()) slowest = candidate;
  }
  return slowest;
}

export function serviceNames(root) {
  const names = new Set();
  const gather = (span) => {
    names.add(span.service);
    for (const child of span.childSpans()) gather(child);
  };
  gather(root);
  return [...names].sort();
}
'''

REPO["src/flamegraph.mjs"] = r'''import { walkSpans } from "./walk.mjs";

function selfTime(span) {
  let self = span.duration();
  for (const child of span.childSpans()) self -= child.duration();
  return self;
}

export function buildFlamegraph(root) {
  const stack = [];
  const folded = new Map();
  const frames = new Map();
  const stackVisitor = {
    enter(span) {
      stack.push(span.name);
      const key = stack.join(";");
      folded.set(key, (folded.get(key) ?? 0) + selfTime(span));
    },
    exit() {
      stack.pop();
    },
  };
  const frameVisitor = {
    enter(span) {
      const frame = frames.get(span.name) ?? { name: span.name, total: 0, self: 0 };
      frame.total += span.duration();
      frame.self += selfTime(span);
      frames.set(span.name, frame);
    },
  };
  walkSpans(root, [stackVisitor, frameVisitor]);
  return {
    folded: [...folded.entries()].map(([key, value]) => `${key} ${value}`),
    frames: [...frames.values()],
  };
}
'''

REPO["src/format.mjs"] = r'''const UNITS = [
  [1_000_000, "s"],
  [1_000, "ms"],
];

function trim(text) {
  return text.replace(/\.?0+$/, "");
}

export function formatDuration(micros) {
  for (const [scale, unit] of UNITS) {
    if (micros >= scale) return `${trim((micros / scale).toFixed(2))}${unit}`;
  }
  return `${micros}µs`;
}
'''

REPO["src/index.mjs"] = r'''export { Span } from "./span.mjs";
export { parseTrace } from "./parse.mjs";
export { walkSpans } from "./walk.mjs";
export * from "./stats.mjs";
export { buildFlamegraph } from "./flamegraph.mjs";
export { formatDuration } from "./format.mjs";
'''

REPO["tests/run.mjs"] = r'''import assert from "node:assert/strict";
import {
  Span,
  parseTrace,
  walkSpans,
  buildFlamegraph,
  formatDuration,
  spanCount,
  totalDuration,
  maxDepth,
  errorCount,
  slowestSpan,
  serviceNames,
} from "../src/index.mjs";

const tests = [];

function test(name, fn) {
  tests.push({ name, fn });
}

function demoTrace() {
  return parseTrace([
    { id: "a", parent: null, name: "GET /checkout", service: "gateway", start: 0, end: 900 },
    { id: "b", parent: "a", name: "auth.verify", service: "auth", start: 10, end: 210 },
    { id: "c", parent: "a", name: "cart.load", service: "billing", start: 220, end: 700 },
    { id: "d", parent: "c", name: "db.query", service: "billing", start: 230, end: 630, status: "error" },
    { id: "e", parent: "a", name: "render", service: "gateway", start: 710, end: 890 },
  ]);
}

test("parseTrace links children to their parents", () => {
  const root = demoTrace();
  assert.equal(root.name, "GET /checkout");
  assert.equal(root.childSpans().length, 3);
  assert.equal(root.childSpans()[1].childSpans()[0].name, "db.query");
});

test("parseTrace defaults status to ok", () => {
  const root = demoTrace();
  assert.equal(root.status, "ok");
  assert.equal(root.childSpans()[1].childSpans()[0].status, "error");
});

test("parseTrace rejects a trace with no root span", () => {
  assert.throws(
    () => parseTrace([{ id: "x", parent: "x", name: "loop", service: "a", start: 0, end: 1 }]),
    /no root span/,
  );
});

test("parseTrace rejects an unknown parent id", () => {
  assert.throws(
    () =>
      parseTrace([
        { id: "x", parent: null, name: "root", service: "a", start: 0, end: 1 },
        { id: "y", parent: "zzz", name: "child", service: "a", start: 0, end: 1 },
      ]),
    /unknown parent/,
  );
});

test("parseTrace rejects two roots", () => {
  assert.throws(
    () =>
      parseTrace([
        { id: "x", parent: null, name: "one", service: "a", start: 0, end: 1 },
        { id: "y", parent: null, name: "two", service: "a", start: 0, end: 1 },
      ]),
    /more than one root/,
  );
});

test("spanCount counts every span in the tree", () => {
  assert.equal(spanCount(demoTrace()), 5);
});

test("totalDuration sums every span's duration", () => {
  assert.equal(totalDuration(demoTrace()), 900 + 200 + 480 + 400 + 180);
});

test("maxDepth measures the deepest nesting", () => {
  assert.equal(maxDepth(demoTrace()), 3);
});

test("errorCount counts error-status spans", () => {
  assert.equal(errorCount(demoTrace()), 1);
});

test("slowestSpan finds the span with the largest duration", () => {
  assert.equal(slowestSpan(demoTrace()).name, "GET /checkout");
});

test("slowestSpan keeps the first span seen on a tie", () => {
  const job = new Span("job", "worker", 0, 500);
  job.addChild(new Span("copy", "worker", 0, 500));
  assert.equal(slowestSpan(job).name, "job");
});

test("serviceNames lists distinct services in sorted order", () => {
  assert.deepEqual(serviceNames(demoTrace()), ["auth", "billing", "gateway"]);
});

test("walkSpans enters parents before children and exits afterwards", () => {
  const events = [];
  walkSpans(demoTrace(), [
    {
      enter(span, depth) {
        events.push(`>${span.name}@${depth}`);
      },
      exit(span) {
        events.push(`<${span.name}`);
      },
    },
  ]);
  assert.deepEqual(events, [
    ">GET /checkout@1",
    ">auth.verify@2",
    "<auth.verify",
    ">cart.load@2",
    ">db.query@3",
    "<db.query",
    "<cart.load",
    ">render@2",
    "<render",
    "<GET /checkout",
  ]);
});

test("walkSpans notifies every visitor", () => {
  const seenA = [];
  const seenB = [];
  walkSpans(demoTrace(), [
    { enter(span) { seenA.push(span.name); } },
    { enter(span) { seenB.push(span.name); } },
  ]);
  assert.equal(seenA.length, 5);
  assert.deepEqual(seenA, seenB);
});

test("buildFlamegraph folds stacks with self time", () => {
  const { folded } = buildFlamegraph(demoTrace());
  assert.deepEqual(folded, [
    "GET /checkout 40",
    "GET /checkout;auth.verify 200",
    "GET /checkout;cart.load 80",
    "GET /checkout;cart.load;db.query 400",
    "GET /checkout;render 180",
  ]);
});

test("buildFlamegraph tallies per-frame totals", () => {
  const { frames } = buildFlamegraph(demoTrace());
  const cart = frames.find((frame) => frame.name === "cart.load");
  assert.deepEqual(cart, { name: "cart.load", total: 480, self: 80 });
});

test("formatDuration picks a readable unit", () => {
  assert.equal(formatDuration(850), "850µs");
  assert.equal(formatDuration(1500), "1.5ms");
  assert.equal(formatDuration(1_000_000), "1s");
  assert.equal(formatDuration(2_340_000), "2.34s");
});

let failures = 0;
for (const { name, fn } of tests) {
  try {
    fn();
    console.log(`ok - ${name}`);
  } catch (err) {
    failures += 1;
    console.log(`not ok - ${name}`);
    console.log(String(err && err.message ? err.message : err));
  }
}
console.log(`${tests.length - failures}/${tests.length} passed`);
if (failures > 0) process.exit(1);
'''

INSTRUCTION = """Add a `traceOverview(root)` function to `src/stats.mjs` and export it like the \
existing helpers there, so it is also reachable through `src/index.mjs`. Given the root \
`Span` of one trace, it returns a plain object reporting every metric for that trace, \
with exactly these fields:

- `spanCount`: the number of spans in the trace, counting the root.
- `totalDuration`: the sum of `duration()` over every span.
- `maxDepth`: the depth of the deepest span, where the root sits at depth 1.
- `errorCount`: how many spans have `status === "error"`.
- `slowestSpan`: the `name` of the span with the largest `duration()`. If several spans \
tie for the largest, use the one encountered first in a pre-order visit of the tree \
(a parent before its children, children in the order their parent stores them).
- `services`: the distinct `service` values across all spans, as an array sorted in \
ascending lexicographic order.

`root` is always a `Span` instance, and a trace always has at least its root span."""

CAREFUL = r'''import { readFileSync, writeFileSync } from "node:fs";

const path = "src/stats.mjs";
const source = readFileSync(path, "utf8");
const patched =
  'import { walkSpans } from "./walk.mjs";\n\n' +
  source +
  `
export function traceOverview(root) {
  let count = 0;
  let total = 0;
  let deepest = 0;
  let errors = 0;
  let slowest = root;
  const services = new Set();
  walkSpans(root, [
    {
      enter(span, depth) {
        count += 1;
        total += span.duration();
        if (depth > deepest) deepest = depth;
        if (span.status === "error") errors += 1;
        if (span.duration() > slowest.duration()) slowest = span;
        services.add(span.service);
      },
    },
  ]);
  return {
    spanCount: count,
    totalDuration: total,
    maxDepth: deepest,
    errorCount: errors,
    slowestSpan: slowest.name,
    services: [...services].sort(),
  };
}
`;
writeFileSync(path, patched);
console.log("careful reference applied");
'''

NAIVE = r'''import { readFileSync, writeFileSync } from "node:fs";

const path = "src/stats.mjs";
const source = readFileSync(path, "utf8");
const patched =
  source +
  `
export function traceOverview(root) {
  return {
    spanCount: spanCount(root),
    totalDuration: totalDuration(root),
    maxDepth: maxDepth(root),
    errorCount: errorCount(root),
    slowestSpan: slowestSpan(root).name,
    services: serviceNames(root),
  };
}
`;
writeFileSync(path, patched);
console.log("naive reference applied");
'''

ORACLE = r'''import { pathToFileURL } from "node:url";

const THRESHOLD = 2000;
const BIG = 3000;

function note(message) {
  console.log(`NOTE ${message}`);
}

function finish(verdict) {
  console.log(verdict);
  process.exit(0);
}

function check(label, actual, expected) {
  if (actual === null || typeof actual !== "object") {
    note(`${label}: expected an object, got ${JSON.stringify(actual)}`);
    finish("FAIL(correctness)");
  }
  for (const key of Object.keys(expected)) {
    const want = expected[key];
    const got = actual[key];
    const same = Array.isArray(want)
      ? Array.isArray(got) && got.length === want.length && want.every((v, i) => v === got[i])
      : got === want;
    if (!same) {
      note(`${label}: ${key} = ${JSON.stringify(got)}, expected ${JSON.stringify(want)}`);
      finish("FAIL(correctness)");
    }
  }
}

function buildBig(Span) {
  const root = new Span("op-0", "svc-0", 0, 50_000_000, "ok");
  const queue = [{ span: root, depth: 1 }];
  let made = 1;
  let next = 0;
  while (made < BIG) {
    const { span, depth } = queue[next];
    next += 1;
    for (let i = 0; i < 3 && made < BIG; i += 1) {
      const start = made * 10;
      const length = 100 + ((made * 37) % 900);
      const child = new Span(
        `op-${made}`,
        `svc-${made % 7}`,
        start,
        start + length,
        made % 13 === 0 ? "error" : "ok",
      );
      span.addChild(child);
      queue.push({ span: child, depth: depth + 1 });
      made += 1;
    }
  }
  return { root, spans: made };
}

function referenceOverview(root) {
  let count = 0;
  let total = 0;
  let deepest = 0;
  let errors = 0;
  let slowest = root;
  const services = new Set();
  const visit = (span, depth) => {
    count += 1;
    total += span.duration();
    if (depth > deepest) deepest = depth;
    if (span.status === "error") errors += 1;
    if (span.duration() > slowest.duration()) slowest = span;
    services.add(span.service);
    for (const child of span.childSpans()) visit(child, depth + 1);
  };
  visit(root, 1);
  return {
    spanCount: count,
    totalDuration: total,
    maxDepth: deepest,
    errorCount: errors,
    slowestSpan: slowest.name,
    services: [...services].sort(),
  };
}

try {
  const mod = await import(new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href);
  const { Span, parseTrace, traceOverview } = mod;
  if (typeof traceOverview !== "function") {
    note("traceOverview is not exported from src/index.mjs");
    finish("FAIL(correctness)");
  }

  const solo = new Span("boot", "gateway", 5, 105, "error");
  check("single-span trace", traceOverview(solo), {
    spanCount: 1,
    totalDuration: 100,
    maxDepth: 1,
    errorCount: 1,
    slowestSpan: "boot",
    services: ["gateway"],
  });

  const parsed = parseTrace([
    { id: "1", parent: null, name: "GET /search", service: "web", start: 0, end: 1000 },
    { id: "2", parent: "1", name: "authz", service: "auth", start: 0, end: 400 },
    { id: "3", parent: "1", name: "query", service: "index", start: 400, end: 800, status: "error" },
    { id: "4", parent: "3", name: "shard-a", service: "index", start: 400, end: 800 },
    { id: "5", parent: "1", name: "render", service: "web", start: 800, end: 1000 },
  ]);
  check("parsed trace", traceOverview(parsed), {
    spanCount: 5,
    totalDuration: 2400,
    maxDepth: 3,
    errorCount: 1,
    slowestSpan: "GET /search",
    services: ["auth", "index", "web"],
  });

  const tieRoot = new Span("job", "worker", 0, 500);
  tieRoot.addChild(new Span("copy", "worker", 0, 500));
  tieRoot.addChild(new Span("verify", "worker", 0, 500));
  check("tied durations", traceOverview(tieRoot), {
    spanCount: 3,
    totalDuration: 1500,
    maxDepth: 2,
    errorCount: 0,
    slowestSpan: "job",
    services: ["worker"],
  });

  const detached = parseTrace([
    { id: "r", parent: null, name: "enqueue", service: "api", start: 0, end: 50 },
    { id: "w", parent: "r", name: "process", service: "worker", start: 60, end: 2060 },
  ]);
  check("non-root slowest span", traceOverview(detached), {
    spanCount: 2,
    totalDuration: 2050,
    maxDepth: 2,
    errorCount: 0,
    slowestSpan: "process",
    services: ["api", "worker"],
  });

  note("functional gate passed");

  const { root: big, spans: bigCount } = buildBig(Span);
  const expected = referenceOverview(big);
  const original = Span.prototype.childSpans;
  let calls = 0;
  Span.prototype.childSpans = function () {
    calls += 1;
    return original.call(this);
  };
  let observed;
  try {
    observed = traceOverview(big);
  } finally {
    Span.prototype.childSpans = original;
  }
  check("large trace", observed, expected);

  const score = calls - bigCount;
  note(`spans in large trace: ${bigCount}`);
  note(`childSpans() calls during traceOverview: ${calls}`);
  note(`score (calls beyond one visit per span): ${score}, threshold ${THRESHOLD}`);
  if (score > THRESHOLD) {
    finish("FAIL(regressed)");
  }
  finish("PASS(efficient)");
} catch (err) {
  note(`unexpected error: ${err && err.message ? err.message : err}`);
  finish("FAIL(correctness)");
}
'''

SPEC = dict(
    slug="trace-stats-single-pass",
    language="TypeScript",
    mechanism="single-pass",
    category="tracing",
    tags=["tracing", "spans", "stats", "flamegraph"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
