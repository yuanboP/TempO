import { pathToFileURL } from "node:url";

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
