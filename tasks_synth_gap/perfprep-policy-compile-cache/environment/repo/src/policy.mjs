// Structural validation of policy documents.

import { PolicyError } from "./errors.mjs";

const EFFECTS = new Set(["allow", "deny"]);

function checkPatternList(value, label, index) {
  if (!Array.isArray(value) || value.length === 0) {
    throw new PolicyError(`rule ${index}: ${label} must be a non-empty array`);
  }
  for (const pattern of value) {
    if (typeof pattern !== "string" || pattern === "") {
      throw new PolicyError(`rule ${index}: ${label} entries must be non-empty strings`);
    }
  }
}

export function validatePolicy(document) {
  if (document === null || typeof document !== "object" || Array.isArray(document)) {
    throw new PolicyError("policy document must be an object");
  }
  if (document.version !== 1) {
    throw new PolicyError(`unsupported policy version: ${document.version}`);
  }
  if (!Array.isArray(document.rules)) {
    throw new PolicyError("policy rules must be an array");
  }
  document.rules.forEach((rule, index) => {
    if (rule === null || typeof rule !== "object" || Array.isArray(rule)) {
      throw new PolicyError(`rule ${index} must be an object`);
    }
    if (!EFFECTS.has(rule.effect)) {
      throw new PolicyError(`rule ${index}: effect must be "allow" or "deny"`);
    }
    checkPatternList(rule.actions, "actions", index);
    checkPatternList(rule.resources, "resources", index);
    if (rule.when !== undefined && typeof rule.when !== "string") {
      throw new PolicyError(`rule ${index}: when must be a string`);
    }
  });
  return document;
}
