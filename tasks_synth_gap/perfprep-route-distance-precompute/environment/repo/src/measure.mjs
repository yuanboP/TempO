// Measuring a leg from its traced points.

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
