
import { unionIndex } from "./frame.mjs";

export function pairUp(a, b) {
  const target = unionIndex(a, b);
  const left = a.reindex(target);
  const right = b.reindex(target);
  return target.keys.map((key, i) => [key, left.readings[i], right.readings[i]]);
}

export function common(a, b) {
  return a.index.keys.filter((key) => b.index.has(key));
}

export function widest(frames) {
  let best = null;
  for (const frame of frames) {
    if (best === null || frame.index.length > best.index.length) best = frame;
  }
  return best;
}
