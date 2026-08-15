
// The syntax tree.

export function node(type, fields = {}, children = []) {
  return { type, ...fields, children };
}

export class Walker {
  visit(root, fn) {
    fn(root);
    for (const child of root.children || []) this.visit(child, fn);
    return this;
  }
}

export function walk(root, fn) {
  return new Walker().visit(root, fn);
}
