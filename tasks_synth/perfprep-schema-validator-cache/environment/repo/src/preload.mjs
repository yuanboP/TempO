
// The schemas the API registers by name.

import { Compiler } from "./compile.mjs";

export class CheckerSet {
  constructor() {
    this.compiler = new Compiler();
    this.byName = new Map();
  }

  load(name, schema) {
    this.byName.set(name, this.compiler.compile(schema));
    return this;
  }

  check(name, document) {
    return this.byName.get(name)(document);
  }

  checkEach(name, documents) {
    const checker = this.byName.get(name);
    return documents.map((document) => checker(document));
  }

  names() {
    return [...this.byName.keys()];
  }
}
