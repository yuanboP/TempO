
import { NoAlternative } from "./alternative.mjs";

export function alternativeFor(codec, label) {
  for (const alternative of codec.order()) {
    if (alternative.label === label) return alternative;
  }
  if (codec.unknown !== null) return codec.unknown;
  throw new NoAlternative(label);
}

export function ambiguous(codec) {
  const seen = new Set();
  const out = [];
  for (const alternative of codec.order()) {
    if (seen.has(alternative.label)) out.push(alternative.label);
    seen.add(alternative.label);
  }
  return out;
}

export function readOne(codec, object) {
  const named = Object.keys(object).filter((key) => object[key] !== null);
  const label = named[0];
  const alternative = alternativeFor(codec, label);
  return { name: alternative.name, value: alternative.read(object[label]), label };
}
