// Decision helpers for policy checks.

import { Compiler } from "./compile.mjs";

export function allows(policy, request) {
  return new Compiler().compile(policy).evaluate(request);
}

export function decide(policy, request) {
  return new Compiler().compile(policy).explain(request);
}
