import assert from "node:assert/strict";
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
