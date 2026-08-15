import { tokenize } from "./tokenizer.mjs";

export function parseQuery(text) {
  const required = [];
  const excluded = [];
  for (const part of String(text).split(/\s+/)) {
    if (part.startsWith("-")) {
      excluded.push(...tokenize(part.slice(1)));
    } else {
      required.push(...tokenize(part));
    }
  }
  return { required, excluded };
}
