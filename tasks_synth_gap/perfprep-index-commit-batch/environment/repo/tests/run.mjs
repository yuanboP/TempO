import assert from "node:assert/strict";
import { SearchIndex, tokenize, parseQuery, makeSnippet } from "../src/index.mjs";

let failures = 0;
function test(name, fn) {
  try {
    fn();
    console.log("ok   " + name);
  } catch (err) {
    failures += 1;
    console.log("FAIL " + name);
    console.log("     " + err.message);
  }
}

test("tokenize lowercases and drops stopwords and short tokens", () => {
  assert.deepEqual(tokenize("The rain in the Harbor"), ["rain", "harbor"]);
  assert.deepEqual(tokenize("a b c"), []);
});

test("parseQuery separates excluded terms", () => {
  assert.deepEqual(parseQuery("harbor -storm"), { required: ["harbor"], excluded: ["storm"] });
});

test("add makes a document searchable", () => {
  const index = new SearchIndex();
  index.add({ id: "a1", title: "Harbor", text: "The harbor lantern flickers." });
  const hits = index.search("lantern");
  assert.equal(hits.length, 1);
  assert.equal(hits[0].id, "a1");
  assert.ok(hits[0].score > 0);
  assert.ok(hits[0].snippet.includes("lantern"));
});

test("documents with denser matches rank first", () => {
  const index = new SearchIndex();
  index.add({ id: "a", text: "orbit orbit station" });
  index.add({ id: "b", text: "orbit lantern glass" });
  const hits = index.search("orbit");
  assert.deepEqual(hits.map((h) => h.id), ["a", "b"]);
});

test("re-adding an id replaces the stored document", () => {
  const index = new SearchIndex();
  index.add({ id: "r", text: "alpha beacon" });
  index.add({ id: "r", text: "gamma beacon" });
  assert.equal(index.size, 1);
  assert.equal(index.search("alpha").length, 0);
  assert.equal(index.search("gamma")[0].id, "r");
  assert.equal(index.get("r").text, "gamma beacon");
});

test("remove drops a document", () => {
  const index = new SearchIndex();
  index.add({ id: "x", text: "granite rooftop" });
  assert.equal(index.remove("x"), true);
  assert.equal(index.remove("x"), false);
  assert.equal(index.search("granite").length, 0);
  assert.equal(index.size, 0);
});

test("excluded terms filter matching documents", () => {
  const index = new SearchIndex();
  index.add({ id: "a", text: "harbor storm warning" });
  index.add({ id: "b", text: "harbor calm morning" });
  assert.deepEqual(index.search("harbor -storm").map((h) => h.id), ["b"]);
});

test("suggest lists lexicon terms by prefix", () => {
  const index = new SearchIndex();
  index.add({ id: "a", text: "lantern lattice orbit" });
  assert.deepEqual(index.suggest("la"), ["lantern", "lattice"]);
  assert.deepEqual(index.suggest("zz"), []);
});

test("makeSnippet centers on the first matching term", () => {
  const snippet = makeSnippet("The lighthouse keeper trims the wick at dusk.", ["keeper"]);
  assert.ok(snippet.includes("keeper"));
});

test("snapshot round trip preserves search results", () => {
  const index = new SearchIndex();
  index.add({ id: "a", title: "Tide", text: "spring tide covers the jetty" });
  index.add({ id: "b", text: "gulls circle the jetty at dawn" });
  const restored = SearchIndex.fromSnapshot(index.toSnapshot());
  assert.equal(restored.size, 2);
  assert.deepEqual(
    restored.search("jetty").map((h) => h.id),
    index.search("jetty").map((h) => h.id),
  );
  assert.deepEqual(restored.suggest("gu"), ["gulls"]);
});

test("fromSnapshot rejects malformed snapshots", () => {
  assert.throws(() => SearchIndex.fromSnapshot(null), TypeError);
  assert.throws(() => SearchIndex.fromSnapshot({ version: 99, documents: [] }), TypeError);
  assert.throws(() => SearchIndex.fromSnapshot({ version: 1, documents: "nope" }), TypeError);
});

test("add validates documents", () => {
  const index = new SearchIndex();
  assert.throws(() => index.add(null), TypeError);
  assert.throws(() => index.add({}), TypeError);
  assert.throws(() => index.add({ id: "", text: "y" }), TypeError);
  assert.throws(() => index.add({ id: "x" }), TypeError);
  assert.throws(() => index.add({ id: "x", text: "y", title: 3 }), TypeError);
  assert.equal(index.size, 0);
});

test("empty or stopword-only queries return nothing", () => {
  const index = new SearchIndex();
  index.add({ id: "a", text: "harbor" });
  assert.deepEqual(index.search(""), []);
  assert.deepEqual(index.search("the"), []);
});

test("get returns a copy of the stored document", () => {
  const index = new SearchIndex();
  index.add({ id: "a", title: "T", text: "harbor" });
  const stored = index.get("a");
  assert.deepEqual(stored, { id: "a", title: "T", text: "harbor" });
  stored.text = "mutated";
  assert.equal(index.get("a").text, "harbor");
  assert.equal(index.get("missing"), undefined);
});

process.exit(failures === 0 ? 0 : 1);
