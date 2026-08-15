// Built-in lint rules.

import { ElementNode, describe } from "./dom.mjs";

export const noDuplicateId = {
  id: "no-duplicate-id",
  create(report) {
    const seen = new Set();
    return {
      enter(node) {
        if (!(node instanceof ElementNode)) return;
        const id = node.attr("id");
        if (id === null) return;
        if (seen.has(id)) report(`duplicate id "${id}" on ${node.tag}`);
        seen.add(id);
      },
    };
  },
};

export const noInlineHandlers = {
  id: "no-inline-handlers",
  create(report) {
    return {
      enter(node) {
        if (!(node instanceof ElementNode)) return;
        for (const name of Object.keys(node.attrs)) {
          if (name.startsWith("on")) report(`inline ${name} handler on ${describe(node)}`);
        }
      },
    };
  },
};

export const anchorHasTarget = {
  id: "anchor-has-target",
  create(report) {
    const ids = new Set();
    const refs = [];
    return {
      enter(node) {
        if (!(node instanceof ElementNode)) return;
        const id = node.attr("id");
        if (id !== null) ids.add(id);
        if (node.tag === "a") {
          const href = node.attr("href");
          if (href !== null && href.startsWith("#") && href.length > 1) {
            refs.push(href.slice(1));
          }
        }
      },
      done() {
        for (const ref of refs) {
          if (!ids.has(ref)) report(`link points to missing anchor "#${ref}"`);
        }
      },
    };
  },
};

export const allRules = [noDuplicateId, noInlineHandlers, anchorHasTarget];
