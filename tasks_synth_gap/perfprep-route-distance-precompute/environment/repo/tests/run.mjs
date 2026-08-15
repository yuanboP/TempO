import assert from "node:assert/strict";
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
