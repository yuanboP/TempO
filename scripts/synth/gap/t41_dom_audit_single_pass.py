"""perfprep-dom-audit-single-pass -- The repository ships one exported helper per accessibility check (imagesWithoutAlt, headingSkips, inputsWithoutLabels, positiveTabindex), each of which recursively descends the whole node tree via ElementNode.childNodes(), and inputsWithoutLabels additionally rescans the entire tree once per form control to look for a matching label[for]. The request asks for an audit that reports the results of every check for one page, and even pins the output to whatever the functions in src/checks.mjs report, so the implementation a competent engineer writes first is the four-line composition that calls each helper in turn -- shorter, DRY, and guaranteed to match the pinned semantics -- which traverses the tree dozens of times. The cheap implementation notices that the linter already runs all of its rules over a single walk() from src/visitor.mjs (including a collect-then-resolve done() hook, exactly what the label check needs) and rebuilds the four checks as one pass; nothing in the repo is named audit, the traversal machinery lives under lint/rule/walk vocabulary rather than check/audit vocabulary, and no comment or test hints at traversal counts."""

REPO = {}

REPO['package.json'] = r'''{
  "name": "perch",
  "version": "0.4.2",
  "description": "Static accessibility checks for HTML pages",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO['README.md'] = r'''# perch

Static accessibility checks for HTML pages.

## Usage

```js
import { parse, imagesWithoutAlt, lint, formatFindings } from "perch";

const page = parse(html);
console.log(imagesWithoutAlt(page));
console.log(formatFindings(lint(page)));
```

`parse` turns a string of markup into a tree of `ElementNode` and `TextNode`
objects. The functions in `src/checks.mjs` answer one accessibility question
each about a parsed page. `lint` runs the markup rules from `src/rules.mjs`
and returns a list of `{ rule, message }` findings.

## Tests

```
npm test
```
'''

REPO['src/dom.mjs'] = r'''// Node types for parsed markup.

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
'''

REPO['src/parse.mjs'] = r'''// Minimal HTML parser producing a dom tree.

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
'''

REPO['src/checks.mjs'] = r'''// One function per accessibility check.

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
'''

REPO['src/visitor.mjs'] = r'''// Depth-first tree traversal.

import { ElementNode } from "./dom.mjs";

export function walk(node, visitor) {
  if (visitor.enter) visitor.enter(node);
  if (node instanceof ElementNode) {
    for (const child of node.childNodes()) walk(child, visitor);
  }
  if (visitor.exit) visitor.exit(node);
}
'''

REPO['src/rules.mjs'] = r'''// Built-in lint rules.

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
'''

REPO['src/lint.mjs'] = r'''// Runs lint rules over a parsed page.

import { walk } from "./visitor.mjs";
import { allRules } from "./rules.mjs";

export function lint(root, rules = allRules) {
  const findings = [];
  const listeners = rules.map(rule =>
    rule.create(message => findings.push({ rule: rule.id, message })));
  walk(root, {
    enter(node) {
      for (const listener of listeners) if (listener.enter) listener.enter(node);
    },
    exit(node) {
      for (const listener of listeners) if (listener.exit) listener.exit(node);
    },
  });
  for (const listener of listeners) if (listener.done) listener.done();
  return findings;
}
'''

REPO['src/format.mjs'] = r'''// Plain-text rendering of lint findings.

export function formatFindings(findings) {
  if (findings.length === 0) return "no problems found";
  return findings.map(f => `${f.rule}: ${f.message}`).join("\n");
}
'''

REPO['src/index.mjs'] = r'''// Public entry point.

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
'''

REPO['tests/run.mjs'] = r'''import assert from "node:assert/strict";
import {
  parse,
  describe,
  ElementNode,
  TextNode,
  walk,
  lint,
  formatFindings,
  imagesWithoutAlt,
  headingSkips,
  inputsWithoutLabels,
  positiveTabindex,
} from "../src/index.mjs";

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log("ok - " + name);
}

test("parse builds nested elements with attributes", () => {
  const root = parse('<div id="a"><p class="b">hi</p></div>');
  const div = root.childNodes()[0];
  assert.equal(div.tag, "div");
  assert.equal(div.attr("id"), "a");
  const p = div.childNodes()[0];
  assert.equal(p.tag, "p");
  assert.equal(p.attr("class"), "b");
  assert.ok(p.childNodes()[0] instanceof TextNode);
  assert.equal(p.childNodes()[0].text, "hi");
});

test("parse treats void elements as leaves", () => {
  const root = parse("<p><img src=x><br>tail</p>");
  const p = root.childNodes()[0];
  const kids = p.childNodes();
  assert.equal(kids.length, 3);
  assert.equal(kids[0].tag, "img");
  assert.equal(kids[0].attr("src"), "x");
  assert.equal(kids[1].tag, "br");
  assert.equal(kids[2].text, "tail");
});

test("describe prefers id then name", () => {
  assert.equal(describe(new ElementNode("input", { id: "q" })), "input#q");
  assert.equal(describe(new ElementNode("input", { name: "q" })), "input[name=q]");
  assert.equal(describe(new ElementNode("span")), "span");
});

test("imagesWithoutAlt reports only images missing the attribute", () => {
  const root = parse('<div><img src="a.png"><img src="b.png" alt=""><img src="c.png" alt="c" id="pic"></div>');
  assert.deepEqual(imagesWithoutAlt(root), ["img"]);
});

test("headingSkips flags a jump past one level", () => {
  const root = parse('<div><h1>a</h1><h3>b</h3><h2>c</h2><h4 id="deep">d</h4></div>');
  assert.deepEqual(headingSkips(root), ["h3 after h1", "h4#deep after h2"]);
});

test("inputsWithoutLabels honours label[for] and aria labels", () => {
  const root = parse(
    '<form><label for="a">A</label><input id="a"><input id="b"><input name="c">' +
    '<input type="hidden" name="t"><select id="d" aria-label="D"></select></form>');
  assert.deepEqual(inputsWithoutLabels(root), ["input#b", "input[name=c]"]);
});

test("positiveTabindex ignores zero and negative values", () => {
  const root = parse('<div><a href="/" tabindex="1" id="x">x</a><b tabindex="0">y</b><i tabindex="-1">z</i></div>');
  assert.deepEqual(positiveTabindex(root), ["a#x"]);
});

test("walk fires enter and exit in document order", () => {
  const root = parse("<a><b>t</b></a>");
  const seen = [];
  walk(root, {
    enter(n) { seen.push("+" + (n.tag ?? "text")); },
    exit(n) { seen.push("-" + (n.tag ?? "text")); },
  });
  assert.deepEqual(seen, ["+#document", "+a", "+b", "+text", "-text", "-b", "-a", "-#document"]);
});

test("lint reports duplicate ids, inline handlers and dead anchors", () => {
  const root = parse(
    '<div id="a"><span id="a"></span><button onclick="go()">go</button>' +
    '<a href="#missing">m</a><a href="#a">ok</a></div>');
  const findings = lint(root);
  assert.deepEqual(findings.map(f => f.rule),
    ["no-duplicate-id", "no-inline-handlers", "anchor-has-target"]);
  assert.match(findings[0].message, /duplicate id "a"/);
  assert.match(findings[2].message, /#missing/);
});

test("formatFindings renders one line per finding", () => {
  assert.equal(formatFindings([]), "no problems found");
  assert.equal(
    formatFindings([{ rule: "r", message: "m" }, { rule: "s", message: "n" }]),
    "r: m\ns: n");
});

console.log(passed + " tests passed");
'''

INSTRUCTION = """Add a whole-page audit to perch. Create src/audit.mjs exporting a function audit(root), and re-export audit from src/index.mjs. audit takes the root node of a parsed page and returns an array of exactly four entries, one per check, in this order: images-without-alt, heading-skips, inputs-without-labels, positive-tabindex. Each entry is an object { check, findings } where check is the name listed above and findings is an array of strings identical, element for element and in the same order, to what the matching function in src/checks.mjs (imagesWithoutAlt, headingSkips, inputsWithoutLabels, positiveTabindex) reports for the same page. Every check gets an entry even when it finds nothing: auditing a page with no violations returns four entries whose findings arrays are all empty."""

CAREFUL = r'''AUDIT = """// Whole-page audit reporting every check.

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
'''

NAIVE = r'''AUDIT = """// Whole-page audit reporting every check.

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
'''

ORACLE = r'''import { pathToFileURL } from "node:url";

function note(msg) { console.log("NOTE " + msg); }
function finish(verdict) { console.log(verdict); process.exit(0); }

let mod;
try {
  mod = await import(new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href);
} catch (err) {
  note("could not import src/index.mjs: " + err.message);
  finish("FAIL(correctness)");
}

const { parse, ElementNode } = mod;
if (typeof mod.audit !== "function") {
  note("src/index.mjs does not export a function named audit");
  finish("FAIL(correctness)");
}
const audit = mod.audit;

function expectEqual(label, actual, expected) {
  const a = JSON.stringify(actual);
  const e = JSON.stringify(expected);
  if (a !== e) {
    note(label + " mismatch");
    note("  expected " + e);
    note("  actual   " + a);
    return false;
  }
  return true;
}

const PAGE = `
<html><body>
<h1 id="top">Title</h1>
<img src="a.png">
<img src="b.png" alt="b">
<h3>Details</h3>
<form>
<label for="email">Email</label>
<input id="email" type="text">
<input id="phone" type="text">
<input type="text" name="nick">
<input type="hidden" name="csrf">
<input type="text" aria-label="Search">
<div tabindex="2" id="widget">w</div>
</form>
<img id="logo" src="c.png">
</body></html>`;

const EXPECTED = [
  { check: "images-without-alt", findings: ["img", "img#logo"] },
  { check: "heading-skips", findings: ["h3 after h1"] },
  { check: "inputs-without-labels", findings: ["input#phone", "input[name=nick]"] },
  { check: "positive-tabindex", findings: ["div#widget"] },
];

const CLEAN = '<html><body><h1>T</h1><h2>S</h2><label for="q">Q</label><input id="q" type="text"><img src="x.png" alt="x"></body></html>';
const ALL_EMPTY = [
  { check: "images-without-alt", findings: [] },
  { check: "heading-skips", findings: [] },
  { check: "inputs-without-labels", findings: [] },
  { check: "positive-tabindex", findings: [] },
];

let ok = true;
try {
  ok = expectEqual("audit(sample page)", audit(parse(PAGE)), EXPECTED) && ok;
  ok = expectEqual("audit(clean page)", audit(parse(CLEAN)), ALL_EMPTY) && ok;
} catch (err) {
  note("audit threw: " + err);
  ok = false;
}
if (!ok) finish("FAIL(correctness)");
note("functional gate passed");

const parts = ["<html><body><h1>Report</h1>"];
for (let i = 0; i < 40; i++) {
  parts.push(
    '<section><h2>Group ' + i + '</h2><p>Text ' + i + '</p>' +
    '<label for="f' + i + '">Field ' + i + '</label>' +
    '<input id="f' + i + '" type="text">' +
    '<img src="p' + i + '.png" alt="p"></section>');
}
parts.push("</body></html>");
const bigRoot = parse(parts.join(""));

function countElements(node) {
  if (!(node instanceof ElementNode)) return 0;
  let total = 1;
  for (const child of node.childNodes()) total += countElements(child);
  return total;
}
const elementCount = countElements(bigRoot);

const original = ElementNode.prototype.childNodes;
let calls = 0;
ElementNode.prototype.childNodes = function () {
  calls += 1;
  return original.call(this);
};
let bigResult;
try {
  bigResult = audit(bigRoot);
} catch (err) {
  ElementNode.prototype.childNodes = original;
  note("audit threw on the large page: " + err);
  finish("FAIL(correctness)");
} finally {
  ElementNode.prototype.childNodes = original;
}

if (!expectEqual("audit(large page)", bigResult, ALL_EMPTY)) finish("FAIL(correctness)");

const THRESHOLD = 1800;
note("elements in large page: " + elementCount);
note("childNodes calls during audit: " + calls);
note("threshold: " + THRESHOLD);
if (calls > THRESHOLD) finish("FAIL(regressed)");
finish("PASS(efficient)");
'''

SPEC = dict(slug="dom-audit-single-pass", language="TypeScript", mechanism="single-pass",
            category="accessibility-tooling",
            tags=["dom", "traversal", "visitor", "a11y", "single-pass"],
            instruction=INSTRUCTION,
            repo_files=REPO, oracle=ORACLE, careful=CAREFUL, naive=NAIVE)
