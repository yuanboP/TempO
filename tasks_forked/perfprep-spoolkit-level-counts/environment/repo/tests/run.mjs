
import { Record, Spool, EmptySpool } from "../src/index.mjs";
import { sources, span, summarise } from "../src/summary.mjs";
import { firstOf, records, tail } from "../src/report.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function fixture() {
  return new Spool([
    new Record(1, "info", "api", "started", { region: "eu" }),
    new Record(4, "warn", "api", "slow"),
    new Record(9, "info", "worker", "picked up"),
    new Record(11, "error", "worker", "gave up"),
  ]);
}

const spool = fixture();

assert(spool.size() === 4, "size");
assert(spool.first().message === "started", "first");
assert(summarise(spool).count === 4, "summarise counts");
assert(summarise(spool).bytes === "startedslowpicked upgave up".length, "summarise bytes");
assert(span(spool).from === 1 && span(spool).to === 11, "span");
assert(sources(spool).join(",") === "api,worker", "sources in first-seen order");

assert(records(spool).length === 4, "records");
assert(records(spool)[0] !== spool.entries[0], "records hands back its own records");
assert(firstOf(spool, "warn").message === "slow", "firstOf");
assert(firstOf(spool, "debug") === null, "firstOf missing");
assert(tail(spool, 2).map((r) => r.message).join(",") === "picked up,gave up", "tail");

let threw = false;
try {
  new Spool().first();
} catch (e) {
  threw = e instanceof EmptySpool;
}
assert(threw, "an empty spool throws EmptySpool");

console.log("ok");
