
// The tag catalogue.

import { UnknownTag } from "./codec.mjs";

export class Catalog {
  constructor(registry) {
    this.byTag = new Map();
    for (const codec of registry.codecs) this.byTag.set(codec.tag, codec);
  }

  forTag(tag) {
    const found = this.byTag.get(tag);
    if (found === undefined) throw new UnknownTag(tag);
    return found;
  }

  has(tag) {
    return this.byTag.has(tag);
  }

  tags() {
    return [...this.byTag.keys()];
  }
}
