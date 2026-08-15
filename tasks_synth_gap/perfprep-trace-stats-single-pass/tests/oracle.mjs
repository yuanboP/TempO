import { pathToFileURL } from "node:url";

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
