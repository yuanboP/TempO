// Loading route specs into planned routes.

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
