// Node types for parsed markup.

export class TextNode {
  constructor(text) {
    this.text = text;
  }
}

export class ElementNode {
  #children;

  constructor(tag, attrs = {}) {
    this.tag = tag;
    this.attrs = attrs;
    this.#children = [];
  }

  append(node) {
    this.#children.push(node);
    return node;
  }

  childNodes() {
    return this.#children.slice();
  }

  attr(name) {
    return Object.hasOwn(this.attrs, name) ? this.attrs[name] : null;
  }

  hasAttr(name) {
    return Object.hasOwn(this.attrs, name);
  }
}

export function describe(node) {
  const id = node.attr("id");
  if (id) return `${node.tag}#${id}`;
  const name = node.attr("name");
  if (name) return `${node.tag}[name=${name}]`;
  return node.tag;
}
