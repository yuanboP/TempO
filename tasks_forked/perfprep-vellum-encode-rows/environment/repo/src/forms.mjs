
export function fieldsOf(shape) {
  return shape.walk();
}

export function describe(shape) {
  return fieldsOf(shape).map((field) => `${field.label}:${field.kind}`).join(",");
}

export function declares(shape, label) {
  return fieldsOf(shape).some((field) => field.label === label);
}
