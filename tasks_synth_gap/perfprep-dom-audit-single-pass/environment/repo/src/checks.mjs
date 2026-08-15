// One function per accessibility check.

import { ElementNode, describe } from "./dom.mjs";

function eachElement(node, fn) {
  if (!(node instanceof ElementNode)) return;
  fn(node);
  for (const child of node.childNodes()) eachElement(child, fn);
}

export function imagesWithoutAlt(root) {
  const out = [];
  eachElement(root, node => {
    if (node.tag === "img" && !node.hasAttr("alt")) out.push(describe(node));
  });
  return out;
}

export function headingSkips(root) {
  const out = [];
  let last = 0;
  eachElement(root, node => {
    const match = /^h([1-6])$/.exec(node.tag);
    if (!match) return;
    const level = Number(match[1]);
    if (last !== 0 && level > last + 1) out.push(`${describe(node)} after h${last}`);
    last = level;
  });
  return out;
}

export function inputsWithoutLabels(root) {
  const out = [];
  eachElement(root, node => {
    if (!isFormControl(node)) return;
    if (node.attr("type") === "hidden") return;
    if (node.hasAttr("aria-label") || node.hasAttr("aria-labelledby")) return;
    if (!hasLabel(root, node)) out.push(describe(node));
  });
  return out;
}

export function positiveTabindex(root) {
  const out = [];
  eachElement(root, node => {
    const value = node.attr("tabindex");
    if (value !== null && Number(value) > 0) out.push(describe(node));
  });
  return out;
}

function isFormControl(node) {
  return node.tag === "input" || node.tag === "select" || node.tag === "textarea";
}

function hasLabel(root, control) {
  const id = control.attr("id");
  if (id === null) return false;
  let found = false;
  eachElement(root, node => {
    if (node.tag === "label" && node.attr("for") === id) found = true;
  });
  return found;
}
