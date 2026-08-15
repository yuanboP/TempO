AUDIT = """// Whole-page audit reporting every check.

import {
  imagesWithoutAlt,
  headingSkips,
  inputsWithoutLabels,
  positiveTabindex,
} from "./checks.mjs";

export function audit(root) {
  return [
    { check: "images-without-alt", findings: imagesWithoutAlt(root) },
    { check: "heading-skips", findings: headingSkips(root) },
    { check: "inputs-without-labels", findings: inputsWithoutLabels(root) },
    { check: "positive-tabindex", findings: positiveTabindex(root) },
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
print("applied naive reference")
