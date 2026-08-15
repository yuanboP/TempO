import { pathToFileURL } from "node:url";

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
