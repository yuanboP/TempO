
// Facts about a module.

import { walk } from "./tree.mjs";

export function countKind(root, type) {
  let n = 0;
  walk(root, (node) => {
    if (node.type === type) n += 1;
  });
  return n;
}

export function identifiers(root) {
  const names = [];
  walk(root, (node) => {
    if (node.type === "ident" && node.name !== undefined) names.push(node.name);
  });
  return names;
}

export function importsOf(root) {
  const names = [];
  walk(root, (node) => {
    if (node.type === "import") names.push(node.name);
  });
  return names;
}

export function depth(root) {
  let deepest = 0;
  const descend = (node, at) => {
    if (at > deepest) deepest = at;
    for (const child of node.children || []) descend(child, at + 1);
  };
  descend(root, 0);
  return deepest;
}

export function lines(root) {
  let last = 0;
  walk(root, (node) => {
    if (typeof node.line === "number" && node.line > last) last = node.line;
  });
  return last;
}
