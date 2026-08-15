
// Encoding a stream of values.

import { Catalog } from "./catalog.mjs";

export class Encoder {
  constructor(registry) {
    this.catalog = new Catalog(registry);
  }

  encode(tag, value) {
    return this.catalog.forTag(tag).encode(value);
  }

  encodeAll(pairs) {
    return pairs.map(({ tag, value }) => this.encode(tag, value));
  }
}
