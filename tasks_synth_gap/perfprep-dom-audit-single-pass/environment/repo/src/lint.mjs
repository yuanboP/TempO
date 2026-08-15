// Runs lint rules over a parsed page.

import { walk } from "./visitor.mjs";
import { allRules } from "./rules.mjs";

export function lint(root, rules = allRules) {
  const findings = [];
  const listeners = rules.map(rule =>
    rule.create(message => findings.push({ rule: rule.id, message })));
  walk(root, {
    enter(node) {
      for (const listener of listeners) if (listener.enter) listener.enter(node);
    },
    exit(node) {
      for (const listener of listeners) if (listener.exit) listener.exit(node);
    },
  });
  for (const listener of listeners) if (listener.done) listener.done();
  return findings;
}
