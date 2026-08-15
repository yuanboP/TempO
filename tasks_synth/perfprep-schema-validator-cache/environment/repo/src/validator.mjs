
// The public surface.

import { Compiler } from "./compile.mjs";

const compiler = new Compiler();

export function validate(schema, document) {
  return compiler.compile(schema)(document);
}

export function isValid(schema, document) {
  return validate(schema, document).length === 0;
}

export function firstError(schema, document) {
  const errors = validate(schema, document);
  return errors.length ? errors[0] : null;
}
