
import { NoAlternative } from "./alternative.mjs";

export class Codec {
  constructor(alternatives, unknown = null) {
    this.alternatives = alternatives.slice();
    this.unknown = unknown;
    this.byLabel = new Map();
    for (const alternative of this.alternatives) {
      if (!this.byLabel.has(alternative.label)) this.byLabel.set(alternative.label, alternative);
    }
  }

  forLabel(label) {
    const alternative = this.byLabel.get(label);
    if (alternative === undefined) {
      if (this.unknown !== null) return this.unknown;
      throw new NoAlternative(label);
    }
    return alternative;
  }

  declares(label) {
    return this.byLabel.has(label);
  }

  order() {
    return this.alternatives.slice();
  }

  get size() {
    return this.alternatives.length;
  }
}
