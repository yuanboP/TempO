
import { unionIndex } from "./frame.mjs";

export function align(a, b) {
  if (a.alignedWith(b)) return [a, b];
  const target = unionIndex(a, b);
  return [a.reindex(target), b.reindex(target)];
}

export function merge(a, b, join) {
  const [left, right] = align(a, b);
  const readings = left.readings.map((value, i) => join(value, right.readings[i]));
  return new left.constructor(left.index, readings);
}

export function total(frames) {
  return frames.reduce((acc, frame) => merge(acc, frame, (x, y) => (x || 0) + (y || 0)));
}
