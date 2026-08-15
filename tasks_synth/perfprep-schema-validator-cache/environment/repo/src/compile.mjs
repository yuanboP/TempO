
// Compiling a schema into a checker.

export class Compiler {
  compile(schema) {
    return build(schema, "$");
  }
}

function build(schema, path) {
  if (schema.type === "object") {
    const fields = Object.entries(schema.properties || {}).map(([name, sub]) => [
      name,
      build(sub, path + "." + name),
      (schema.required || []).includes(name),
    ]);
    return (value) => {
      if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return [path + ": expected object"];
      }
      const errors = [];
      for (const [name, check, required] of fields) {
        if (!(name in value)) {
          if (required) errors.push(path + "." + name + ": missing");
          continue;
        }
        errors.push(...check(value[name]));
      }
      return errors;
    };
  }
  if (schema.type === "array") {
    const item = build(schema.items || { type: "any" }, path + "[]");
    return (value) => {
      if (!Array.isArray(value)) return [path + ": expected array"];
      const errors = [];
      for (const element of value) errors.push(...item(element));
      return errors;
    };
  }
  if (schema.type === "any") return () => [];
  return (value) => {
    const actual = value === null ? "null" : typeof value;
    return actual === schema.type ? [] : [path + ": expected " + schema.type];
  };
}
