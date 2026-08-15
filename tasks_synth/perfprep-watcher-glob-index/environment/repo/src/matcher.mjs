
// Glob matching.

export const ANY = "*";

export class Matcher {
  constructor(pattern) {
    this.pattern = pattern;
    this.extension = extensionOf(pattern);
    this.regexp = compile(pattern);
  }

  test(path) {
    return this.regexp.test(path);
  }
}

export function extensionOf(pattern) {
  const tail = pattern.slice(pattern.lastIndexOf("/") + 1);
  const dot = tail.lastIndexOf(".");
  if (dot === -1) return ANY;
  const extension = tail.slice(dot + 1);
  return extension.includes("*") ? ANY : extension;
}

export function extensionOfPath(path) {
  const tail = path.slice(path.lastIndexOf("/") + 1);
  const dot = tail.lastIndexOf(".");
  return dot === -1 ? ANY : tail.slice(dot + 1);
}

function compile(pattern) {
  let out = "";
  for (let i = 0; i < pattern.length; i += 1) {
    const c = pattern[i];
    if (c === "*" && pattern[i + 1] === "*") {
      out += "(?:.*)";
      i += 1;
      if (pattern[i + 1] === "/") i += 1;
    } else if (c === "*") {
      out += "[^/]*";
    } else if (".+?^${}()|[]\\".includes(c)) {
      out += "\\" + c;
    } else {
      out += c;
    }
  }
  return new RegExp("^" + out + "$");
}
