// Named policy registry backing service endpoints.

import { Compiler } from "./compile.mjs";
import { PolicyError } from "./errors.mjs";

export class Gateway {
  constructor(options = {}) {
    this.compiler = new Compiler(options);
    this.registered = new Map();
  }

  register(name, document) {
    if (typeof name !== "string" || name === "") {
      throw new PolicyError("policy name must be a non-empty string");
    }
    this.registered.set(name, this.compiler.compile(document));
  }

  unregister(name) {
    this.registered.delete(name);
  }

  names() {
    return [...this.registered.keys()].sort();
  }

  lookup(name) {
    const compiled = this.registered.get(name);
    if (compiled === undefined) {
      throw new PolicyError(`no policy registered under "${name}"`);
    }
    return compiled;
  }

  check(name, request) {
    return this.lookup(name).evaluate(request);
  }

  explain(name, request) {
    return this.lookup(name).explain(request);
  }
}
