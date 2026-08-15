
// The resolver.

import { dirOf, resolveFrom } from "./resolve.mjs";

export class Resolver {
  constructor(fs) {
    this.fs = fs;
    this.cache = new Map();
  }

  resolve(dir, specifier) {
    const key = dir + "\u0000" + specifier;
    let resolved = this.cache.get(key);
    if (resolved === undefined) {
      resolved = resolveFrom(this.fs, dir, specifier);
      this.cache.set(key, resolved);
    }
    return resolved;
  }

  resolveImport(importer, specifier) {
    return this.resolve(dirOf(importer), specifier);
  }

  size() {
    return this.cache.size;
  }
}
