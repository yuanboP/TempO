
// Loading sources.

import { importsOf } from "./resolve.mjs";
import { Resolver } from "./resolver.mjs";

export class Loader {
  constructor(fs) {
    this.fs = fs;
    this.resolver = new Resolver(fs);
  }

  load(importer, specifier) {
    return this.fs.read(this.resolver.resolveImport(importer, specifier));
  }

  loadAll(importer, specifiers) {
    return specifiers.map((specifier) => this.load(importer, specifier));
  }

  directDeps(path) {
    return importsOf(this.fs, path).map(
      (specifier) => this.resolver.resolveImport(path, specifier),
    );
  }
}
