import assert from "node:assert/strict";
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
