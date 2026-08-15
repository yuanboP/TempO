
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
