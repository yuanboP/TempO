
// Working over many documents.

import { validate } from "./validator.mjs";

export function countInvalid(schema, documents) {
  let n = 0;
  for (const document of documents) if (validate(schema, document).length) n += 1;
  return n;
}

export function firstInvalid(schema, documents) {
  for (let i = 0; i < documents.length; i += 1) {
    if (validate(schema, documents[i]).length) return i;
  }
  return -1;
}
