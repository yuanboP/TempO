
import { Index } from "./index-key.mjs";

export class ShapeMismatch extends Error {}

export class Frame {
  constructor(index, readings) {
    this.index = index instanceof Index ? index : new Index(index);
    if (readings.length !== this.index.length) {
      throw new ShapeMismatch(`${readings.length} readings for ${this.index.length} keys`);
    }
    this.readings = readings.slice();
  }

  alignedWith(other) {
    return this.index.sameAs(other.index);
  }

  reindex(target) {
    const out = new Array(target.length);
    for (let i = 0; i < target.keys.length; i += 1) {
      const at = this.index.position(target.keys[i]);
      out[i] = at < 0 ? null : this.readings[at];
    }
    return new Frame(target, out);
  }

  value(key) {
    const at = this.index.position(key);
    return at < 0 ? null : this.readings[at];
  }
}

export function unionIndex(a, b) {
  const keys = a.index.keys.slice();
  for (const key of b.index.keys) if (!a.index.has(key)) keys.push(key);
  return new Index(keys);
}
