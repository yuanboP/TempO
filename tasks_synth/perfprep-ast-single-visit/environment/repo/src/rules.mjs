
// Rules.

import { Walker } from "./tree.mjs";

export class Rule {
  constructor() {
    this.findings = [];
  }

  start() {}

  node(_node) {}

  result() {
    return this.findings;
  }
}

export class NoEmptyBlock extends Rule {
  node(n) {
    if (n.type === "block" && (n.children || []).length === 0) {
      this.findings.push({ rule: "no-empty-block", line: n.line });
    }
  }
}

export class NoShadow extends Rule {
  start() {
    this.seen = new Set();
  }

  node(n) {
    if (n.type === "declare") {
      if (this.seen.has(n.name)) {
        this.findings.push({ rule: "no-shadow", line: n.line, name: n.name });
      }
      this.seen.add(n.name);
    }
  }
}

export const DEFAULT_RULES = [NoEmptyBlock, NoShadow];

export function lint(root, rules) {
  const instances = (rules || DEFAULT_RULES).map((R) => new R());
  for (const rule of instances) rule.start();
  new Walker().visit(root, (n) => {
    for (const rule of instances) rule.node(n);
  });
  return instances.flatMap((rule) => rule.result());
}
