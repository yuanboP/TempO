// Public entry point.

export { ElementNode, TextNode, describe } from "./dom.mjs";
export { parse } from "./parse.mjs";
export { walk } from "./visitor.mjs";
export {
  imagesWithoutAlt,
  headingSkips,
  inputsWithoutLabels,
  positiveTabindex,
} from "./checks.mjs";
export { lint } from "./lint.mjs";
export { allRules, noDuplicateId, noInlineHandlers, anchorHasTarget } from "./rules.mjs";
export { formatFindings } from "./format.mjs";
