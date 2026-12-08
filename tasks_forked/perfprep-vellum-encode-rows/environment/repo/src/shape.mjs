
export class UnknownShape extends Error {}

export class Shape {
  constructor(name, spec) {
    this.name = name;
    this.spec = spec;
  }

  walk() {
    const fields = [];
    const visit = (node, path) => {
      for (const key of Object.keys(node)) {
        const value = node[key];
        const here = path === "" ? key : `${path}.${key}`;
        if (value !== null && typeof value === "object" && !Array.isArray(value)) {
          visit(value, here);
        } else {
          fields.push({
            path: here,
            label: here.replace(/\./g, "_"),
            kind: Array.isArray(value) ? "list" : value,
          });
        }
      }
    };
    visit(this.spec, "");
    fields.sort((a, b) => (a.label < b.label ? -1 : a.label > b.label ? 1 : 0));
    return fields;
  }
}

export function at(row, path) {
  let here = row;
  for (const step of path.split(".")) {
    if (here === null || here === undefined) return undefined;
    here = here[step];
  }
  return here;
}
