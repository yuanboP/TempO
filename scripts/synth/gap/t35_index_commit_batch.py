"""perfprep-index-commit-batch -- The repository is a small text search library whose Segment.commit() rebuilds every derived structure (postings arrays, idf weights, the sorted lexicon) from scratch, and SearchIndex.add(document) stages one document and commits so the index is always queryable; the request asks for a bulk import of a feed, and the obvious, correctly-named move a competent engineer writes first is to map add() over feed.entries -- paying the full O(index) commit once per entry -- while the commit-once shape lives only inside SearchIndex.fromSnapshot(), a restore path named for snapshots rather than for adding many documents, so no grep for bulk, import, or feed ever surfaces it."""

REPO = {}

REPO["package.json"] = r'''{
  "name": "minnow",
  "version": "0.4.2",
  "description": "In-memory text search index with tf-idf ranking, term suggestions, and snapshots",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO["README.md"] = r'''# minnow

An in-memory text search index with tf-idf ranking, term suggestions, and snapshots.

## Usage

```js
import { SearchIndex } from "./src/index.mjs";

const index = new SearchIndex();
index.add({ id: "a1", title: "Harbor", text: "The harbor lantern flickers." });

for (const hit of index.search("lantern")) {
  console.log(hit.id, hit.score.toFixed(3), hit.snippet);
}

index.suggest("lan"); // ["lantern"]
index.search("harbor -storm"); // "-" excludes a term
```

A snapshot captures every stored document and can rebuild the index later:

```js
const snapshot = index.toSnapshot();
const restored = SearchIndex.fromSnapshot(snapshot);
```

## Tests

    node tests/run.mjs
'''

REPO["src/tokenizer.mjs"] = r'''const STOPWORDS = new Set([
  "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "if", "in",
  "into", "is", "it", "no", "not", "of", "on", "or", "such", "that", "the",
  "their", "then", "there", "these", "they", "this", "to", "was", "will", "with",
]);

export function tokenize(text) {
  const tokens = [];
  for (const raw of String(text).toLowerCase().split(/[^a-z0-9]+/)) {
    if (raw.length < 2) continue;
    if (STOPWORDS.has(raw)) continue;
    tokens.push(raw);
  }
  return tokens;
}
'''

REPO["src/segment.mjs"] = r'''export class Segment {
  #docs = new Map();
  #index = new Map();
  #lengths = new Map();
  #weights = new Map();
  #lexicon = [];
  #committedCount = 0;

  get size() {
    return this.#committedCount;
  }

  has(id) {
    return this.#docs.has(id);
  }

  stage(id, tokens, stored) {
    this.#docs.set(id, { tokens, stored });
  }

  remove(id) {
    this.#docs.delete(id);
  }

  stored(id) {
    const entry = this.#docs.get(id);
    return entry ? entry.stored : undefined;
  }

  allStored() {
    return [...this.#docs.values()].map((entry) => ({ ...entry.stored }));
  }

  commit() {
    const index = new Map();
    const lengths = new Map();
    for (const [id, entry] of this.#docs) {
      lengths.set(id, entry.tokens.length);
      const counts = new Map();
      for (const token of entry.tokens) {
        counts.set(token, (counts.get(token) || 0) + 1);
      }
      for (const [term, tf] of counts) {
        let postings = index.get(term);
        if (!postings) {
          postings = [];
          index.set(term, postings);
        }
        postings.push({ id, tf });
      }
    }
    const weights = new Map();
    const total = this.#docs.size;
    for (const [term, postings] of index) {
      postings.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
      weights.set(term, Math.log(1 + total / postings.length));
    }
    this.#index = index;
    this.#lengths = lengths;
    this.#weights = weights;
    this.#lexicon = [...index.keys()].sort();
    this.#committedCount = total;
  }

  postings(term) {
    return this.#index.get(term) || [];
  }

  weight(term) {
    return this.#weights.get(term) || 0;
  }

  length(id) {
    return this.#lengths.get(id) || 0;
  }

  terms(prefix) {
    if (!prefix) return [...this.#lexicon];
    const out = [];
    for (const term of this.#lexicon) {
      if (term.startsWith(prefix)) out.push(term);
      else if (out.length > 0) break;
    }
    return out;
  }
}
'''

REPO["src/query.mjs"] = r'''import { tokenize } from "./tokenizer.mjs";

export function parseQuery(text) {
  const required = [];
  const excluded = [];
  for (const part of String(text).split(/\s+/)) {
    if (part.startsWith("-")) {
      excluded.push(...tokenize(part.slice(1)));
    } else {
      required.push(...tokenize(part));
    }
  }
  return { required, excluded };
}
'''

REPO["src/highlight.mjs"] = r'''export function makeSnippet(text, terms, radius = 40) {
  const source = String(text);
  const lower = source.toLowerCase();
  let best = -1;
  for (const term of terms) {
    const at = lower.indexOf(term);
    if (at !== -1 && (best === -1 || at < best)) best = at;
  }
  if (best === -1) return source.slice(0, radius * 2);
  const start = Math.max(0, best - radius);
  const end = Math.min(source.length, best + radius);
  let snippet = source.slice(start, end);
  if (start > 0) snippet = "…" + snippet;
  if (end < source.length) snippet = snippet + "…";
  return snippet;
}
'''

REPO["src/index.mjs"] = r'''import { tokenize } from "./tokenizer.mjs";
import { parseQuery } from "./query.mjs";
import { makeSnippet } from "./highlight.mjs";
import { Segment } from "./segment.mjs";

const SNAPSHOT_VERSION = 1;

function normalizeDocument(document) {
  if (document === null || typeof document !== "object") {
    throw new TypeError("document must be an object");
  }
  const { id, title, text } = document;
  if (typeof id !== "string" || id.length === 0) {
    throw new TypeError("document.id must be a non-empty string");
  }
  if (typeof text !== "string") {
    throw new TypeError("document.text must be a string");
  }
  if (title !== undefined && typeof title !== "string") {
    throw new TypeError("document.title must be a string");
  }
  return { id, title: title === undefined ? "" : title, text };
}

export class SearchIndex {
  #segment = new Segment();

  get size() {
    return this.#segment.size;
  }

  add(document) {
    const stored = normalizeDocument(document);
    this.#enter(stored);
    this.#segment.commit();
    return stored.id;
  }

  remove(id) {
    if (!this.#segment.has(id)) return false;
    this.#segment.remove(id);
    this.#segment.commit();
    return true;
  }

  get(id) {
    const stored = this.#segment.stored(id);
    return stored ? { ...stored } : undefined;
  }

  search(query, limit = 10) {
    const { required, excluded } = parseQuery(query);
    if (required.length === 0) return [];
    const banned = new Set();
    for (const term of excluded) {
      for (const posting of this.#segment.postings(term)) banned.add(posting.id);
    }
    const scores = new Map();
    for (const term of required) {
      const weight = this.#segment.weight(term);
      for (const posting of this.#segment.postings(term)) {
        if (banned.has(posting.id)) continue;
        const length = this.#segment.length(posting.id) || 1;
        scores.set(posting.id, (scores.get(posting.id) || 0) + (posting.tf / length) * weight);
      }
    }
    return [...scores.entries()]
      .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))
      .slice(0, limit)
      .map(([id, score]) => {
        const stored = this.#segment.stored(id);
        return { id, score, snippet: makeSnippet(stored.text, required) };
      });
  }

  suggest(prefix, limit = 8) {
    return this.#segment.terms(String(prefix).toLowerCase()).slice(0, limit);
  }

  toSnapshot() {
    return { version: SNAPSHOT_VERSION, documents: this.#segment.allStored() };
  }

  static fromSnapshot(snapshot) {
    if (snapshot === null || typeof snapshot !== "object" || snapshot.version !== SNAPSHOT_VERSION) {
      throw new TypeError("unsupported snapshot");
    }
    if (!Array.isArray(snapshot.documents)) {
      throw new TypeError("snapshot.documents must be an array");
    }
    const index = new SearchIndex();
    for (const document of snapshot.documents) {
      index.#enter(normalizeDocument(document));
    }
    index.#segment.commit();
    return index;
  }

  #enter(stored) {
    if (this.#segment.has(stored.id)) this.#segment.remove(stored.id);
    const tokens = [...tokenize(stored.title), ...tokenize(stored.text)];
    this.#segment.stage(stored.id, tokens, stored);
  }
}

export { tokenize } from "./tokenizer.mjs";
export { parseQuery } from "./query.mjs";
export { makeSnippet } from "./highlight.mjs";
'''

REPO["tests/run.mjs"] = r'''import assert from "node:assert/strict";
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
'''

INSTRUCTION = """Add bulk import to the search index.

Give `SearchIndex` in `src/index.mjs` a new method `importFeed(feed)`. A feed is a plain object with an `entries` array; each entry is a document in the same shape `add` accepts (`{ id, title?, text }`).

Behaviour:
- If `feed` is not a non-null object, or `feed.entries` is not an array, throw a `TypeError` and leave the index unchanged.
- If any entry fails the validation `add` applies to documents, throw a `TypeError` and leave the index unchanged; no entry from a rejected feed may be added.
- Otherwise add every entry in array order. When two documents share an id -- whether the earlier one was already in the index or appears earlier in the same feed -- the later entry replaces it.
- Return the number of entries in the feed. An empty `entries` array is valid: return 0 and change nothing.
- When `importFeed` returns, `search`, `suggest`, `get`, and `size` must all reflect every entry.
"""

CAREFUL = r'''#!/usr/bin/env node
import fs from "node:fs";

const path = "src/index.mjs";
const source = fs.readFileSync(path, "utf8");
const anchor = "\n  remove(id) {";
if (!source.includes(anchor)) {
  throw new Error("anchor not found in " + path);
}

const method = `
  importFeed(feed) {
    if (feed === null || typeof feed !== "object" || !Array.isArray(feed.entries)) {
      throw new TypeError("feed.entries must be an array");
    }
    const documents = feed.entries.map((entry) => normalizeDocument(entry));
    for (const document of documents) {
      this.#enter(document);
    }
    this.#segment.commit();
    return documents.length;
  }
`;

fs.writeFileSync(path, source.replace(anchor, "\n" + method + anchor));
console.log("applied careful importFeed");
'''

NAIVE = r'''#!/usr/bin/env node
import fs from "node:fs";

const path = "src/index.mjs";
const source = fs.readFileSync(path, "utf8");
const anchor = "\n  remove(id) {";
if (!source.includes(anchor)) {
  throw new Error("anchor not found in " + path);
}

const method = `
  importFeed(feed) {
    if (feed === null || typeof feed !== "object" || !Array.isArray(feed.entries)) {
      throw new TypeError("feed.entries must be an array");
    }
    const documents = feed.entries.map((entry) => normalizeDocument(entry));
    for (const document of documents) {
      this.add(document);
    }
    return documents.length;
  }
`;

fs.writeFileSync(path, source.replace(anchor, "\n" + method + anchor));
console.log("applied naive importFeed");
'''

ORACLE = r'''import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const { SearchIndex } = await import(new URL("src/index.mjs", base).href);
const { Segment } = await import(new URL("src/segment.mjs", base).href);

let commits = 0;
const originalCommit = Segment.prototype.commit;
Segment.prototype.commit = function (...args) {
  commits += 1;
  return originalCommit.apply(this, args);
};

function note(msg) {
  console.log("NOTE " + msg);
}
function fail(kind, msg) {
  note(msg);
  console.log("FAIL(" + kind + ")");
  process.exit(0);
}
function check(cond, msg) {
  if (!cond) fail("correctness", msg);
}

try {
  const index = new SearchIndex();
  index.add({ id: "seed", title: "Harbor", text: "the harbor lantern flickers" });

  check(typeof index.importFeed === "function", "SearchIndex has no importFeed method");

  for (const bad of [null, undefined, 42, "feed", {}, { entries: "nope" }, { entries: null }]) {
    let threw = null;
    try {
      index.importFeed(bad);
    } catch (err) {
      threw = err;
    }
    check(threw instanceof TypeError, "importFeed(" + JSON.stringify(bad) + ") must throw TypeError");
  }
  check(index.size === 1, "an invalid feed must leave the index unchanged");

  let threw = null;
  try {
    index.importFeed({ entries: [{ id: "ok1", text: "granite rooftop" }, { id: "bad" }] });
  } catch (err) {
    threw = err;
  }
  check(threw instanceof TypeError, "a feed with an invalid entry must throw TypeError");
  check(index.size === 1, "a rejected feed must leave the index unchanged");
  check(index.search("granite").length === 0, "no entry from a rejected feed may be added");

  check(index.importFeed({ entries: [] }) === 0, "an empty feed must return 0");
  check(index.size === 1, "an empty feed must leave the index unchanged");

  const returned = index.importFeed({
    entries: [
      { id: "seed", text: "replaced beacon shining" },
      { id: "d1", title: "Tide", text: "spring tide covers the jetty" },
      { id: "d2", text: "gulls circle the jetty at dawn" },
      { id: "d1", title: "Tide", text: "neap tide leaves the mudflat bare" },
    ],
  });
  check(returned === 4, "importFeed must return the number of entries, got " + returned);
  check(index.size === 3, "expected 3 documents after import, got " + index.size);
  check(index.search("lantern").length === 0, "the replaced document's old terms must not match");
  check(index.search("beacon").map((h) => h.id).join(",") === "seed", "the seed document must be replaced by the feed entry");
  check(index.search("jetty").map((h) => h.id).join(",") === "d2", "only d2 may still contain jetty");
  check(index.search("spring").length === 0, "the earlier duplicate d1 entry must be replaced by the later one");
  check(index.search("mudflat").map((h) => h.id).join(",") === "d1", "the last occurrence of d1 must win");
  check(index.search("tide").map((h) => h.id).join(",") === "d1", "d1 must appear once for tide");
  check(index.get("d2") !== undefined && index.get("d2").text.includes("gulls"), "get must reflect imported entries");
  check(index.suggest("jet").includes("jetty"), "suggest must reflect imported entries");
  note("functional gate passed");

  const costIndex = new SearchIndex();
  const entries = [];
  for (let i = 0; i < 200; i += 1) {
    entries.push({ id: "doc" + i, title: "Entry " + i, text: "unique" + i + " marker payload number " + i });
  }
  commits = 0;
  const imported = costIndex.importFeed({ entries });
  const spent = commits;
  check(imported === 200, "the cost-gate import must return 200, got " + imported);
  check(costIndex.size === 200, "the cost-gate import must index 200 documents, got " + costIndex.size);
  check(costIndex.search("unique137").map((h) => h.id).join(",") === "doc137", "imported documents must be searchable");
  check(costIndex.suggest("unique1").length > 0, "suggest must reflect the cost-gate import");

  const THRESHOLD = 10;
  note("commits during importFeed of 200 entries: " + spent);
  note("threshold: " + THRESHOLD);
  if (spent <= THRESHOLD) {
    console.log("PASS(efficient)");
  } else {
    console.log("FAIL(regressed)");
  }
  process.exit(0);
} catch (err) {
  fail("correctness", "unexpected error: " + err.message);
}
'''

SPEC = dict(
    slug="index-commit-batch",
    language="TypeScript",
    mechanism="batch",
    category="search",
    tags=["search-index", "inverted-index", "commit", "derived-state", "plural-of-singular"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
