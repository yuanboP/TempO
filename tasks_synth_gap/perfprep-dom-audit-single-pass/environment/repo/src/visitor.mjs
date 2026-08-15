// Depth-first tree traversal.

import { ElementNode } from "./dom.mjs";

export function walk(node, visitor) {
  if (visitor.enter) visitor.enter(node);
  if (node instanceof ElementNode) {
    for (const child of node.childNodes()) walk(child, visitor);
  }
  if (visitor.exit) visitor.exit(node);
}
