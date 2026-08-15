// Minimal HTML parser producing a dom tree.

import { ElementNode, TextNode } from "./dom.mjs";

const VOID = new Set([
  "area", "base", "br", "col", "embed", "hr", "img", "input",
  "link", "meta", "source", "track", "wbr",
]);

const TOKEN = /<!--[\s\S]*?-->|<![^>]*>|<\/([a-zA-Z][^\s>]*)\s*>|<([a-zA-Z][^\s/>]*)([^>]*?)(\/?)>/g;
const ATTR = /([^\s=]+)(?:="([^"]*)"|='([^']*)'|=([^\s]+))?/g;

export function parse(html) {
  const root = new ElementNode("#document");
  const stack = [root];
  let index = 0;
  TOKEN.lastIndex = 0;
  let match;
  while ((match = TOKEN.exec(html)) !== null) {
    const text = html.slice(index, match.index).trim();
    if (text !== "") stack[stack.length - 1].append(new TextNode(text));
    index = TOKEN.lastIndex;
    if (match[1] !== undefined) {
      const tag = match[1].toLowerCase();
      for (let i = stack.length - 1; i > 0; i--) {
        if (stack[i].tag === tag) {
          stack.length = i;
          break;
        }
      }
    } else if (match[2] !== undefined) {
      const tag = match[2].toLowerCase();
      const node = new ElementNode(tag, parseAttrs(match[3]));
      stack[stack.length - 1].append(node);
      if (!VOID.has(tag) && match[4] !== "/") stack.push(node);
    }
  }
  const tail = html.slice(index).trim();
  if (tail !== "") stack[stack.length - 1].append(new TextNode(tail));
  return root;
}

function parseAttrs(raw) {
  const attrs = {};
  if (!raw) return attrs;
  ATTR.lastIndex = 0;
  let match;
  while ((match = ATTR.exec(raw)) !== null) {
    attrs[match[1].toLowerCase()] = match[2] ?? match[3] ?? match[4] ?? "";
  }
  return attrs;
}
