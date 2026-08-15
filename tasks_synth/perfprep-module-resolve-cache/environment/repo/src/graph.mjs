
// Questions about the module graph.

import { dirOf, importsOf, resolveFrom } from "./resolve.mjs";

export function directDeps(fs, path) {
  return importsOf(fs, path).map((specifier) =>
    resolveFrom(fs, dirOf(path), specifier));
}

export function importCount(fs, path) {
  return importsOf(fs, path).length;
}

export function isLeaf(fs, path) {
  return importsOf(fs, path).length === 0;
}

export function entryPoints(fs) {
  const imported = new Set();
  for (const path of fs.paths()) {
    for (const specifier of importsOf(fs, path)) imported.add(specifier);
  }
  return fs.paths().filter((path) => !imported.has(path));
}
