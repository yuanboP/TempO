
import { at } from "./shape.mjs";

export function applyPlan(plan, row) {
  const parts = [];
  for (const field of plan) {
    const value = at(row, field.path);
    if (value === undefined || value === null) continue;
    parts.push(`${field.label}=${Array.isArray(value) ? value.join("|") : value}`);
  }
  return parts.join("&");
}

export function encodeOne(registry, name, row) {
  return applyPlan(registry.planFor(name), row);
}

export function labels(registry, name) {
  return registry.planFor(name).map((field) => field.label);
}
