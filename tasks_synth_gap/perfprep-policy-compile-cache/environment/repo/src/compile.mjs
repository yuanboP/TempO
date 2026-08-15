// Turns policy documents into evaluable rule sets.

import { PolicyError } from "./errors.mjs";
import { validatePolicy } from "./policy.mjs";
import { parseCondition, evaluateCondition } from "./condition.mjs";

function patternToRegExp(pattern) {
  const body = pattern.replace(/[.*+?^${}()|[\]\\]/g, (ch) => (ch === "*" ? ".*" : `\\${ch}`));
  return new RegExp(`^${body}$`);
}

class CompiledRule {
  constructor(effect, actions, resources, when) {
    this.effect = effect;
    this.actions = actions;
    this.resources = resources;
    this.when = when;
  }

  matches(request) {
    const action = String(request.action ?? "");
    const resource = String(request.resource ?? "");
    if (!this.actions.some((matcher) => matcher.test(action))) {
      return false;
    }
    if (!this.resources.some((matcher) => matcher.test(resource))) {
      return false;
    }
    return this.when === null || evaluateCondition(this.when, request);
  }
}

export class CompiledPolicy {
  constructor(rules) {
    this.rules = rules;
  }

  explain(request) {
    const matched = [];
    let allowed = false;
    let denied = false;
    for (let index = 0; index < this.rules.length; index += 1) {
      const rule = this.rules[index];
      if (!rule.matches(request)) {
        continue;
      }
      matched.push({ index, effect: rule.effect });
      if (rule.effect === "deny") {
        denied = true;
      } else {
        allowed = true;
      }
    }
    return { allowed: allowed && !denied, matched };
  }

  evaluate(request) {
    return this.explain(request).allowed;
  }
}

export class Compiler {
  constructor({ maxRules = 256 } = {}) {
    this.maxRules = maxRules;
  }

  compile(document) {
    validatePolicy(document);
    if (document.rules.length > this.maxRules) {
      throw new PolicyError(`policy has ${document.rules.length} rules, limit is ${this.maxRules}`);
    }
    const rules = document.rules.map(
      (rule) =>
        new CompiledRule(
          rule.effect,
          rule.actions.map(patternToRegExp),
          rule.resources.map(patternToRegExp),
          rule.when === undefined ? null : parseCondition(rule.when),
        ),
    );
    return new CompiledPolicy(rules);
  }
}
