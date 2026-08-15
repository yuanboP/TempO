
// Resolution.

export class Unresolved extends Error {
  constructor(specifier, from) {
    super(`cannot resolve ${specifier} from ${from}`);
    this.name = "Unresolved";
    this.specifier = specifier;
    this.from = from;
  }
}

export function normalise(dir, specifier) {
  const parts = (dir === "" ? [] : dir.split("/")).concat(specifier.split("/"));
  const out = [];
  for (const part of parts) {
    if (part === "" || part === ".") continue;
    if (part === "..") out.pop();
    else out.push(part);
  }
  return out.join("/");
}

export function candidatesFor(dir, specifier) {
  const base = normalise(dir, specifier);
  return [base, base + ".mjs", base + ".js", base + "/index.mjs"];
}

export function resolveFrom(fs, dir, specifier) {
  for (const candidate of candidatesFor(dir, specifier)) {
    if (fs.exists(candidate)) return candidate;
  }
  throw new Unresolved(specifier, dir);
}

export function dirOf(path) {
  const cut = path.lastIndexOf("/");
  return cut === -1 ? "" : path.slice(0, cut);
}

export function importsOf(fs, path) {
  const source = fs.read(path) || "";
  const out = [];
  for (const line of source.split("\n")) {
    const match = /^import\s+"([^"]+)";?$/.exec(line.trim());
    if (match) out.push(match[1]);
  }
  return out;
}
