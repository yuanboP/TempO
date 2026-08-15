import { pathToFileURL } from "node:url";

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
