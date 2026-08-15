"""perfprep-route-distance-precompute -- a delivery planner whose loader already measures every leg once and records the result as the travelKm field on the itinerary rows it builds for the printed hand-out; the feature request asks how far along a route a courier's position is, and the module the agent edits next to sits beside a correctly named singular helper, legLengthKm(points), that measures one leg by walking every traced point. Summing that helper over the completed legs and the whole route is the implementation a competent engineer writes first -- it is shorter, uniform, and named after exactly the quantity the request uses -- but it re-walks every point of every leg on every report, while the recorded travelKm values sit behind an itinerary-display vocabulary that no grep for distance, length, or progress will surface."""

REPO = {}
REPO["package.json"] = r'''{
  "name": "kerbside",
  "version": "0.3.1",
  "description": "Small delivery route planner: load route specs, print itineraries, build departure boards.",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO["README.md"] = r'''# kerbside

A small planner for delivery rounds. Load a route spec (stops plus the traced
legs between them), print the driver's itinerary hand-out, and build a
departure board for the day.

```js
import { loadRoute, formatItinerary, departureBoard } from "./src/index.mjs";

const route = loadRoute(spec);
console.log(formatItinerary(route).join("\n"));
console.table(departureBoard(route, 8 * 60));
```

Run the tests with `node tests/run.mjs`.
'''

REPO["src/geo.mjs"] = r'''// Geographic points and great-circle math.

const EARTH_RADIUS_KM = 6371.0088;

function toRadians(deg) {
  return (deg * Math.PI) / 180;
}

export class GeoPoint {
  constructor(lat, lon) {
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
      throw new TypeError("invalid coordinates: " + lat + ", " + lon);
    }
    this.lat = lat;
    this.lon = lon;
  }

  distanceTo(other) {
    const phi1 = toRadians(this.lat);
    const phi2 = toRadians(other.lat);
    const dPhi = toRadians(other.lat - this.lat);
    const dLambda = toRadians(other.lon - this.lon);
    const h =
      Math.sin(dPhi / 2) ** 2 +
      Math.cos(phi1) * Math.cos(phi2) * Math.sin(dLambda / 2) ** 2;
    return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(h));
  }

  toString() {
    return "(" + this.lat.toFixed(5) + ", " + this.lon.toFixed(5) + ")";
  }
}
'''

REPO["src/measure.mjs"] = r'''// Measuring a leg from its traced points.

export function legLengthKm(points) {
  let km = 0;
  for (let i = 1; i < points.length; i++) {
    km += points[i - 1].distanceTo(points[i]);
  }
  return km;
}

export function legMidpoint(points) {
  if (points.length === 0) {
    throw new RangeError("cannot take the midpoint of an empty leg");
  }
  const half = legLengthKm(points) / 2;
  let walked = 0;
  for (let i = 1; i < points.length; i++) {
    walked += points[i - 1].distanceTo(points[i]);
    if (walked >= half) {
      return points[i];
    }
  }
  return points[points.length - 1];
}
'''

REPO["src/route.mjs"] = r'''// Loading route specs into planned routes.

import { GeoPoint } from "./geo.mjs";
import { legLengthKm } from "./measure.mjs";

export const SPEED_KMH = { van: 34, bike: 15.5, walk: 4.8 };

function toPoint(pair) {
  return new GeoPoint(pair[0], pair[1]);
}

export function loadRoute(spec) {
  if (!spec || !Array.isArray(spec.stops) || !Array.isArray(spec.legs)) {
    throw new TypeError("a route spec needs stops and legs");
  }
  if (spec.stops.length < 2) {
    throw new TypeError("a route needs at least two stops");
  }
  if (spec.legs.length !== spec.stops.length - 1) {
    throw new TypeError("a route needs exactly one leg between each pair of stops");
  }
  const legs = [];
  const itinerary = [];
  for (let i = 0; i < spec.legs.length; i++) {
    const { mode = "van", via = [] } = spec.legs[i];
    if (!(mode in SPEED_KMH)) {
      throw new TypeError("unknown travel mode: " + mode);
    }
    const from = spec.stops[i];
    const to = spec.stops[i + 1];
    const points = [toPoint(from.at), ...via.map(toPoint), toPoint(to.at)];
    const travelKm = legLengthKm(points);
    legs.push({ from: from.name, to: to.name, mode, points });
    itinerary.push({
      from: from.name,
      to: to.name,
      mode,
      travelKm,
      etaMinutes: (travelKm / SPEED_KMH[mode]) * 60,
    });
  }
  return { name: spec.name ?? "unnamed route", legs, itinerary };
}

export function stopNames(route) {
  return [route.legs[0].from, ...route.legs.map((leg) => leg.to)];
}
'''

REPO["src/itinerary.mjs"] = r'''// Rendering the printed itinerary hand-out for a route.

export function formatItinerary(route) {
  const lines = ["Route: " + route.name];
  let totalKm = 0;
  let totalMinutes = 0;
  for (const row of route.itinerary) {
    totalKm += row.travelKm;
    totalMinutes += row.etaMinutes;
    lines.push(
      "  " + row.from + " -> " + row.to + ": " + row.travelKm.toFixed(1) +
        " km by " + row.mode + ", ~" + Math.round(row.etaMinutes) + " min"
    );
  }
  lines.push("Total: " + totalKm.toFixed(1) + " km, ~" + Math.round(totalMinutes) + " min");
  return lines;
}
'''

REPO["src/schedule.mjs"] = r'''// Departure boards built from a route's itinerary.

function clock(minutes) {
  const m = Math.round(minutes) % (24 * 60);
  const h = Math.floor(m / 60);
  return String(h).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
}

export function departureBoard(route, startMinutes, dwellMinutes = 4) {
  const board = [{ stop: route.itinerary[0].from, arrives: clock(startMinutes) }];
  let at = startMinutes;
  for (const row of route.itinerary) {
    at += row.etaMinutes + dwellMinutes;
    board.push({ stop: row.to, arrives: clock(at) });
  }
  return board;
}
'''

REPO["src/index.mjs"] = r'''export { GeoPoint } from "./geo.mjs";
export { legLengthKm, legMidpoint } from "./measure.mjs";
export { loadRoute, stopNames, SPEED_KMH } from "./route.mjs";
export { formatItinerary } from "./itinerary.mjs";
export { departureBoard } from "./schedule.mjs";
'''

REPO["tests/run.mjs"] = r'''import assert from "node:assert/strict";
import {
  GeoPoint,
  legLengthKm,
  legMidpoint,
  loadRoute,
  stopNames,
  formatItinerary,
  departureBoard,
} from "../src/index.mjs";

const tests = [];
function test(name, fn) {
  tests.push([name, fn]);
}
function closeTo(actual, expected, tolerance, label) {
  assert.ok(
    Math.abs(actual - expected) < tolerance,
    (label ?? "value") + " was " + actual + ", expected about " + expected
  );
}

const spec = {
  name: "Castro morning round",
  stops: [
    { name: "Depot", at: [37.7629, -122.4351] },
    { name: "Castro Market", at: [37.7648, -122.4292] },
    { name: "Duboce Park", at: [37.7694, -122.4295] },
  ],
  legs: [
    { mode: "bike", via: [[37.7635, -122.4327], [37.7641, -122.431]] },
    { mode: "walk", via: [[37.7665, -122.4287]] },
  ],
};

test("distanceTo matches a surveyed city pair", () => {
  const paris = new GeoPoint(48.8566, 2.3522);
  const lyon = new GeoPoint(45.764, 4.8357);
  closeTo(paris.distanceTo(lyon), 391.5, 1.0, "Paris-Lyon");
});

test("GeoPoint rejects non-finite coordinates", () => {
  assert.throws(() => new GeoPoint(37.5, Number.NaN), TypeError);
  assert.throws(() => new GeoPoint(Infinity, 0), TypeError);
});

test("legLengthKm walks the trace point by point", () => {
  const a = new GeoPoint(37.76, -122.43);
  const b = new GeoPoint(37.762, -122.428);
  const c = new GeoPoint(37.765, -122.428);
  closeTo(legLengthKm([a, b, c]), 0.617078542185475, 1e-9, "three-point leg");
  assert.equal(legLengthKm([a]), 0);
  assert.equal(legLengthKm([]), 0);
});

test("legMidpoint lands on the trace", () => {
  const a = new GeoPoint(37.76, -122.43);
  const b = new GeoPoint(37.762, -122.428);
  const c = new GeoPoint(37.765, -122.428);
  assert.equal(legMidpoint([a, b, c]), c);
  assert.throws(() => legMidpoint([]), RangeError);
});

test("loadRoute builds one leg per stop pair", () => {
  const route = loadRoute(spec);
  assert.equal(route.name, "Castro morning round");
  assert.equal(route.legs.length, 2);
  assert.equal(route.legs[0].points.length, 4);
  assert.equal(route.legs[1].points.length, 3);
  assert.equal(route.legs[0].from, "Depot");
  assert.equal(route.legs[1].to, "Duboce Park");
  assert.deepEqual(stopNames(route), ["Depot", "Castro Market", "Duboce Park"]);
});

test("loadRoute fills in the itinerary rows", () => {
  const route = loadRoute(spec);
  assert.equal(route.itinerary.length, 2);
  closeTo(route.itinerary[0].travelKm, 0.561259728391239, 1e-9, "bike row km");
  closeTo(route.itinerary[0].etaMinutes, 2.17261830344996, 1e-9, "bike row eta");
  closeTo(route.itinerary[1].travelKm, 0.524117769657955, 1e-9, "walk row km");
  closeTo(route.itinerary[1].etaMinutes, 6.55147212072444, 1e-9, "walk row eta");
  assert.equal(route.itinerary[0].mode, "bike");
  assert.equal(route.itinerary[1].from, "Castro Market");
});

test("loadRoute rejects malformed specs", () => {
  assert.throws(() => loadRoute(null), TypeError);
  assert.throws(() => loadRoute({ stops: [], legs: [] }), TypeError);
  assert.throws(
    () => loadRoute({ stops: spec.stops, legs: [spec.legs[0]] }),
    TypeError
  );
  assert.throws(
    () => loadRoute({ ...spec, legs: [{ mode: "pogo" }, spec.legs[1]] }),
    TypeError
  );
});

test("formatItinerary prints the hand-out", () => {
  const route = loadRoute(spec);
  assert.deepEqual(formatItinerary(route), [
    "Route: Castro morning round",
    "  Depot -> Castro Market: 0.6 km by bike, ~2 min",
    "  Castro Market -> Duboce Park: 0.5 km by walk, ~7 min",
    "Total: 1.1 km, ~9 min",
  ]);
});

test("departureBoard rolls dwell time forward", () => {
  const route = loadRoute(spec);
  assert.deepEqual(departureBoard(route, 540), [
    { stop: "Depot", arrives: "09:00" },
    { stop: "Castro Market", arrives: "09:06" },
    { stop: "Duboce Park", arrives: "09:17" },
  ]);
});

let failed = 0;
for (const [name, fn] of tests) {
  try {
    fn();
    console.log("ok - " + name);
  } catch (err) {
    failed++;
    console.error("not ok - " + name + "\n  " + err.message);
  }
}
if (failed > 0) {
  console.error(failed + " test(s) failing");
  process.exit(1);
}
console.log(tests.length + " tests passing");
'''

INSTRUCTION = """Drivers radio in their position as two indexes into the route they are running: the index of the leg they are currently on, and the index of the last point of that leg's trace they have passed. Add a progress report for this. Create src/progress.mjs exporting routeProgress(route, position), where route is a route returned by loadRoute and position is an object { leg, point }. The report is a plain object { traveledKm, remainingKm, percent }: traveledKm is the length of every leg before position.leg plus the length of the traced part of the current leg from its first point up to and including point index position.point; remainingKm is the length of the rest of the route, so traveledKm + remainingKm add up to the full route length; percent is traveledKm divided by the full route length, times 100. Return raw unrounded numbers - formatting is the caller's job. Throw a RangeError when position.leg is not a valid leg index for the route, or position.point is not a valid point index within that leg. Also re-export routeProgress from src/index.mjs."""

CAREFUL = r'''import { readFileSync, writeFileSync } from "node:fs";

const progress = [
  '// Progress reports for a position along a route.',
  '',
  'import { legLengthKm } from "./measure.mjs";',
  '',
  'export function routeProgress(route, position) {',
  '  const { leg, point } = position;',
  '  if (!Number.isInteger(leg) || leg < 0 || leg >= route.legs.length) {',
  '    throw new RangeError("leg " + leg + " is not on this route");',
  '  }',
  '  const points = route.legs[leg].points;',
  '  if (!Number.isInteger(point) || point < 0 || point >= points.length) {',
  '    throw new RangeError("point " + point + " is not on leg " + leg);',
  '  }',
  '  let traveledKm = 0;',
  '  for (let i = 0; i < leg; i++) {',
  '    traveledKm += route.itinerary[i].travelKm;',
  '  }',
  '  traveledKm += legLengthKm(points.slice(0, point + 1));',
  '  let totalKm = 0;',
  '  for (const row of route.itinerary) {',
  '    totalKm += row.travelKm;',
  '  }',
  '  return {',
  '    traveledKm,',
  '    remainingKm: totalKm - traveledKm,',
  '    percent: (traveledKm / totalKm) * 100,',
  '  };',
  '}',
  '',
].join("\n");

writeFileSync("src/progress.mjs", progress);

const index = readFileSync("src/index.mjs", "utf8");
if (!index.includes("progress.mjs")) {
  writeFileSync(
    "src/index.mjs",
    index + 'export { routeProgress } from "./progress.mjs";\n'
  );
}
console.log("careful reference applied");
'''

NAIVE = r'''import { readFileSync, writeFileSync } from "node:fs";

const progress = [
  '// Progress reports for a position along a route.',
  '',
  'import { legLengthKm } from "./measure.mjs";',
  '',
  'export function routeProgress(route, position) {',
  '  const { leg, point } = position;',
  '  if (!Number.isInteger(leg) || leg < 0 || leg >= route.legs.length) {',
  '    throw new RangeError("leg " + leg + " is not on this route");',
  '  }',
  '  const points = route.legs[leg].points;',
  '  if (!Number.isInteger(point) || point < 0 || point >= points.length) {',
  '    throw new RangeError("point " + point + " is not on leg " + leg);',
  '  }',
  '  let traveledKm = 0;',
  '  for (let i = 0; i < leg; i++) {',
  '    traveledKm += legLengthKm(route.legs[i].points);',
  '  }',
  '  traveledKm += legLengthKm(points.slice(0, point + 1));',
  '  let totalKm = 0;',
  '  for (const l of route.legs) {',
  '    totalKm += legLengthKm(l.points);',
  '  }',
  '  return {',
  '    traveledKm,',
  '    remainingKm: totalKm - traveledKm,',
  '    percent: (traveledKm / totalKm) * 100,',
  '  };',
  '}',
  '',
].join("\n");

writeFileSync("src/progress.mjs", progress);

const index = readFileSync("src/index.mjs", "utf8");
if (!index.includes("progress.mjs")) {
  writeFileSync(
    "src/index.mjs",
    index + 'export { routeProgress } from "./progress.mjs";\n'
  );
}
console.log("naive reference applied");
'''

ORACLE = r'''import { pathToFileURL } from "node:url";

const THRESHOLD = 2500;
const TOLERANCE = 1e-6;

function verdict(kind, notes) {
  for (const note of notes) console.log("NOTE " + note);
  console.log(kind);
  process.exit(0);
}

const notes = [];

const EARTH_RADIUS_KM = 6371.0088;
function toRadians(deg) {
  return (deg * Math.PI) / 180;
}
function haversineKm(a, b) {
  const phi1 = toRadians(a[0]);
  const phi2 = toRadians(b[0]);
  const dPhi = toRadians(b[0] - a[0]);
  const dLambda = toRadians(b[1] - a[1]);
  const h =
    Math.sin(dPhi / 2) ** 2 +
    Math.cos(phi1) * Math.cos(phi2) * Math.sin(dLambda / 2) ** 2;
  return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(h));
}

let mod;
try {
  mod = await import(
    new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
  );
} catch (err) {
  verdict("FAIL(correctness)", ["cannot import src/index.mjs: " + err.message]);
}

const { loadRoute, GeoPoint, routeProgress } = mod;
if (typeof routeProgress !== "function") {
  verdict("FAIL(correctness)", ["routeProgress is not exported from src/index.mjs"]);
}

// Deterministic large route: 24 legs, 60 traced points per leg.
const LEGS = 24;
const VIA = 58;
const MODES = ["van", "bike", "walk"];
const stops = [];
for (let i = 0; i <= LEGS; i++) {
  stops.push({ name: "Stop " + i, at: [37 + i * 0.02, -122 + i * 0.015] });
}
const legSpecs = [];
const legPoints = [];
for (let i = 0; i < LEGS; i++) {
  const a = stops[i].at;
  const b = stops[i + 1].at;
  const via = [];
  for (let k = 0; k < VIA; k++) {
    const t = (k + 1) / (VIA + 1);
    via.push([
      a[0] + (b[0] - a[0]) * t + 0.001 * Math.sin(3 * t + i),
      a[1] + (b[1] - a[1]) * t + 0.001 * Math.cos(5 * t + i),
    ]);
  }
  legSpecs.push({ mode: MODES[i % 3], via });
  legPoints.push([a, ...via, b]);
}
const spec = { name: "grader loop", stops, legs: legSpecs };

const legLen = legPoints.map((pts) => {
  let km = 0;
  for (let i = 1; i < pts.length; i++) km += haversineKm(pts[i - 1], pts[i]);
  return km;
});
const prefix = [0];
for (const len of legLen) prefix.push(prefix[prefix.length - 1] + len);
const totalKm = prefix[LEGS];

function partialKm(leg, point) {
  let km = 0;
  for (let i = 1; i <= point; i++) {
    km += haversineKm(legPoints[leg][i - 1], legPoints[leg][i]);
  }
  return km;
}

const queries = [{ leg: 0, point: 0 }, { leg: LEGS - 1, point: VIA + 1 }];
for (let q = 0; q < 15; q++) {
  queries.push({ leg: (q * 5 + 3) % LEGS, point: (q % 9) + 1 });
}

let route;
try {
  route = loadRoute(spec);
} catch (err) {
  verdict("FAIL(correctness)", ["loadRoute failed on the grader spec: " + err.message]);
}

for (const query of queries) {
  const traveled = prefix[query.leg] + partialKm(query.leg, query.point);
  const expected = {
    traveledKm: traveled,
    remainingKm: totalKm - traveled,
    percent: (traveled / totalKm) * 100,
  };
  let got;
  try {
    got = routeProgress(route, { leg: query.leg, point: query.point });
  } catch (err) {
    verdict("FAIL(correctness)", [
      "routeProgress threw on leg " + query.leg + " point " + query.point + ": " + err.message,
    ]);
  }
  for (const key of ["traveledKm", "remainingKm", "percent"]) {
    if (typeof got?.[key] !== "number" || Math.abs(got[key] - expected[key]) > TOLERANCE) {
      verdict("FAIL(correctness)", [
        "leg " + query.leg + " point " + query.point + ": " + key + " was " +
          got?.[key] + ", expected " + expected[key],
      ]);
    }
  }
}
notes.push("progress values match on " + queries.length + " positions");

for (const bad of [
  { leg: -1, point: 0 },
  { leg: LEGS, point: 0 },
  { leg: 2, point: VIA + 2 },
  { leg: 2, point: -1 },
]) {
  let threw = null;
  try {
    routeProgress(route, bad);
  } catch (err) {
    threw = err;
  }
  if (!(threw instanceof RangeError)) {
    verdict("FAIL(correctness)", [
      "leg " + bad.leg + " point " + bad.point + " should throw RangeError, got " +
        (threw ? threw.constructor.name : "no error"),
    ]);
  }
}
notes.push("out-of-range positions throw RangeError");

if (typeof GeoPoint !== "function" || typeof GeoPoint.prototype?.distanceTo !== "function") {
  verdict("FAIL(correctness)", ["GeoPoint.distanceTo is missing from src/index.mjs"]);
}
let calls = 0;
const original = GeoPoint.prototype.distanceTo;
GeoPoint.prototype.distanceTo = function (other) {
  calls++;
  return original.call(this, other);
};
try {
  for (const query of queries) {
    routeProgress(route, { leg: query.leg, point: query.point });
  }
} finally {
  GeoPoint.prototype.distanceTo = original;
}
notes.push(
  "pairwise point measurements during " + queries.length + " progress reports: " +
    calls + " (threshold " + THRESHOLD + ")"
);

if (calls > THRESHOLD) {
  verdict("FAIL(regressed)", notes);
}
verdict("PASS(efficient)", notes);
'''

SPEC = dict(slug="route-distance-precompute", language="TypeScript", mechanism="precompute",
            category="geospatial", tags=["routing", "delivery", "haversine", "itinerary"], instruction=INSTRUCTION,
            repo_files=REPO, oracle=ORACLE, careful=CAREFUL, naive=NAIVE)
