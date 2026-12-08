
import { Ambiguous, NoAlternative } from "./alternative.mjs";

export function fields(object) {
  return Object.keys(object).filter((key) => object[key] !== null);
}

export function read(codec, object) {
  const named = fields(object);
  if (named.length === 0) throw new NoAlternative("(no non-null field)");
  if (named.length > 1) throw new Ambiguous(named.join(","));
  const label = named[0];
  const alternative = codec.forLabel(label);
  return { name: alternative.name, value: alternative.read(object[label]), label };
}

export function readMany(codec, objects) {
  return objects.map((object) => read(codec, object));
}
