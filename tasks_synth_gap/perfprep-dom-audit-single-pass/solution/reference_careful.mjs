AUDIT = """// Whole-page audit reporting every check.

import { ElementNode, describe } from "./dom.mjs";
import { walk } from "./visitor.mjs";

export function audit(root) {
  const images = [];
  const skips = [];
  const tab = [];
  const controls = [];
  const labelledIds = new Set();
  let lastHeading = 0;
  walk(root, {
    enter(node) {
      if (!(node instanceof ElementNode)) return;
      if (node.tag === "img" && !node.hasAttr("alt")) images.push(describe(node));
      const heading = /^h([1-6])$/.exec(node.tag);
      if (heading) {
        const level = Number(heading[1]);
        if (lastHeading !== 0 && level > lastHeading + 1) {
          skips.push(describe(node) + " after h" + lastHeading);
        }
        lastHeading = level;
      }
      if ((node.tag === "input" || node.tag === "select" || node.tag === "textarea") &&
          node.attr("type") !== "hidden" &&
          !node.hasAttr("aria-label") && !node.hasAttr("aria-labelledby")) {
        controls.push(node);
      }
      if (node.tag === "label") {
        const target = node.attr("for");
        if (target !== null) labelledIds.add(target);
      }
      const tabindex = node.attr("tabindex");
      if (tabindex !== null && Number(tabindex) > 0) tab.push(describe(node));
    },
  });
  const unlabelled = [];
  for (const control of controls) {
    const id = control.attr("id");
    if (id === null || !labelledIds.has(id)) unlabelled.push(describe(control));
  }
  return [
    { check: "images-without-alt", findings: images },
    { check: "heading-skips", findings: skips },
    { check: "inputs-without-labels", findings: unlabelled },
    { check: "positive-tabindex", findings: tab },
  ];
}
"""

with open("src/audit.mjs", "w") as fh:
    fh.write(AUDIT)

with open("src/index.mjs", "r") as fh:
    index = fh.read()
line = 'export { audit } from "./audit.mjs";\n'
if line not in index:
    with open("src/index.mjs", "a") as fh:
        fh.write(line)
print("applied careful reference")
