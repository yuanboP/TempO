
// The registry.

import { UnknownTag } from "./codec.mjs";

export class Registry {
  constructor() {
    this.codecs = [];
  }

  register(codec) {
    this.codecs.push(codec);
    return this;
  }

  forTag(tag) {
    const found = this.codecs.find((codec) => codec.handles(tag));
    if (found === undefined) throw new UnknownTag(tag);
    return found;
  }

  tags() {
    return this.codecs.map((codec) => codec.tag);
  }

  size() {
    return this.codecs.length;
  }
}
