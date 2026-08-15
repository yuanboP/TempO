"""perfprep-metrics-flush-batch -- v5.

`client.increment(name)` reads as one operation. It records a point and flushes, and
a flush is one request to the collector.

The feature goes in instrument.mjs, whose existing helpers all call `increment`.
Buffering with `record` and flushing once is in client.mjs, where `timing` uses it
for a group of related points.

The oracle counts transport requests, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "metricsclient",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A metrics client."
}
'''

REPO["src/transport.mjs"] = '''
// The transport.

export class Transport {
  constructor() {
    this.sent = [];
  }

  send(points) {
    this.sent.push(points.map((p) => ({ ...p })));
    return points.length;
  }

  allPoints() {
    return this.sent.flat();
  }

  batches() {
    return this.sent.length;
  }
}
'''

REPO["src/client.mjs"] = '''
// The client.

export class MetricsClient {
  constructor(transport) {
    this.transport = transport;
    this.buffer = [];
  }

  record(name, value, kind = "count") {
    this.buffer.push({ name, value, kind });
    return this;
  }

  flush() {
    if (this.buffer.length === 0) return 0;
    const points = this.buffer;
    this.buffer = [];
    return this.transport.send(points);
  }

  increment(name, by = 1) {
    this.record(name, by, "count");
    this.flush();
    return this;
  }

  timing(name, durations) {
    for (const d of durations) this.record(name, d, "timing");
    this.flush();
    return this;
  }

  pending() {
    return this.buffer.length;
  }
}
'''

REPO["src/instrument.mjs"] = '''
// Instrumenting call sites.

export function hit(client, name) {
  client.increment(name);
  return name;
}

export function hitAll(client, name, times) {
  for (let i = 0; i < times; i += 1) client.increment(name);
  return times;
}

export function fail(client, name) {
  client.increment(`${name}.error`);
  return `${name}.error`;
}
'''

REPO["src/index.mjs"] = '''
export { MetricsClient } from "./client.mjs";
export { Transport } from "./transport.mjs";
export { fail, hit, hitAll } from "./instrument.mjs";
'''

REPO["tests/run.mjs"] = '''
import { MetricsClient, Transport, fail, hit, hitAll } from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const transport = new Transport();
const client = new MetricsClient(transport);

hit(client, "hits");
assert(transport.allPoints()[0].name === "hits", "the point carries its name");
assert(transport.batches() === 1, "one request so far");

hitAll(client, "hits", 3);
assert(transport.batches() === 4, "one request per increment");

fail(client, "hits");
assert(transport.allPoints().pop().name === "hits.error", "a failure names itself");

client.timing("latency", [10, 20, 30]);
assert(transport.allPoints().filter((p) => p.kind === "timing").length === 3, "three timings");
assert(client.pending() === 0, "timing leaves nothing buffered");

const empty = new MetricsClient(new Transport());
empty.flush();
assert(empty.transport.batches() === 0, "flushing an empty buffer sends nothing");

console.log("ok");
'''

INSTRUCTION = """
Add a bulk counter update.

`src/instrument.mjs` can already record a hit, a run of hits and a failure. Add a
function

    recordCounts(client, counts)

which takes an object mapping counter names to increments, records each one, and
returns the number of counters it recorded.

Every entry must reach the transport as a point with that name, that value, and
kind `"count"`, in the order the object's keys are given. An empty object records
nothing and returns zero. A negative or zero increment is recorded like any other
value.

Export `recordCounts` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
"""


def _js_string(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + out + '"'


def _js_ref(doc, body):
    return "\n".join([
        "// " + doc.replace("\n", "\n// "),
        "",
        'import { readFileSync, writeFileSync } from "node:fs";',
        "",
        "const ADDITION = " + _js_string(body) + ";",
        "",
        'const src = readFileSync("src/instrument.mjs", "utf8");',
        'writeFileSync("src/instrument.mjs", src.trimEnd() + "\\n" + ADDITION);',
        "",
        'const index = readFileSync("src/index.mjs", "utf8");',
        'writeFileSync(',
        '  "src/index.mjs",',
        '  index.replace(',
        '    "export { fail, hit, hitAll } from \\"./instrument.mjs\\";",',
        '    "export { fail, hit, hitAll, recordCounts } from \\"./instrument.mjs\\";",',
        "  ),",
        ");",
        "",
    ])


CAREFUL = _js_ref(
    "Careful reference: record every point, flush once.",
    '''
export function recordCounts(client, counts) {
  const entries = Object.entries(counts);
  for (const [name, value] of entries) client.record(name, value, "count");
  client.flush();
  return entries.length;
}
''')

NAIVE = _js_ref(
    "Naive reference: one counter, one increment, like every other helper here.",
    '''
export function recordCounts(client, counts) {
  const entries = Object.entries(counts);
  for (const [name, value] of entries) client.increment(name, value);
  return entries.length;
}
''')

ORACLE = '''
// Oracle for perfprep-metrics-flush-batch.
//
// Functional gate: every counter arrives as a count point with its own value, in key
// order; an empty update sends nothing.
//
// Cost gate: transport requests, instrumented from outside.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { MetricsClient, Transport } = repo;

const THRESHOLD = 6;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof repo.recordCounts !== "function") {
  emit("FAIL(correctness)", "recordCounts is not exported");
}
const { recordCounts } = repo;

const COUNTS = {};
for (let i = 0; i < 200; i += 1) {
  COUNTS[`counter.${i}`] = i % 7 === 0 ? 0 : (i % 13 === 0 ? -i : i + 1);
}
const NAMES = Object.keys(COUNTS);

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let requests = 0;
const originalSend = Transport.prototype.send;
Transport.prototype.send = function instrumented(points) {
  requests += 1;
  return originalSend.call(this, points);
};

const c3 = new MetricsClient(new Transport());
requests = 0;
recordCounts(c3, COUNTS);
c3.flush();
const observed = requests;
Transport.prototype.send = originalSend;

// ------------------------------------------------------------ functional gate
const transport = new Transport();
const client = new MetricsClient(transport);

let returned;
try {
  returned = recordCounts(client, COUNTS);
} catch (e) {
  emit("FAIL(correctness)", `recordCounts threw ${e && e.message}`);
}
client.flush();

if (returned !== NAMES.length) {
  emit("FAIL(correctness)", `expected ${NAMES.length} recorded, got ${returned}`);
}

const points = transport.allPoints();
if (points.length !== NAMES.length) {
  emit("FAIL(correctness)", `expected ${NAMES.length} points, got ${points.length}`);
}
for (let i = 0; i < NAMES.length; i += 1) {
  const name = NAMES[i];
  const point = points[i];
  if (point.name !== name) {
    emit("FAIL(correctness)", `point ${i}: expected name ${name}, got ${point.name}`);
  }
  if (point.value !== COUNTS[name]) {
    emit("FAIL(correctness)", `${name}: expected ${COUNTS[name]}, got ${point.value}`);
  }
  if (point.kind !== "count") {
    emit("FAIL(correctness)", `${name}: expected kind count, got ${point.kind}`);
  }
}

const t2 = new Transport();
const c2 = new MetricsClient(t2);
if (recordCounts(c2, {}) !== 0) {
  emit("FAIL(correctness)", "an empty update should return 0");
}
c2.flush();
if (t2.batches() !== 0) {
  emit("FAIL(correctness)", "an empty update should send nothing");
}

console.log(`NOTE transport requests for ${NAMES.length} counters: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
'''

SPEC = dict(
    slug="metrics-flush-batch",
    language="TypeScript",
    mechanism="batch",
    category="observability",
    tags=["javascript", "metrics", "batching"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
