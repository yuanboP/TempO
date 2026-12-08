
import { Frame, Index, ShapeMismatch, unionIndex } from "../src/index.mjs";
import { align, merge, total } from "../src/merge.mjs";
import { common, pairUp, widest } from "../src/combine.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const shared = new Index(["q1", "q2", "q3"]);
const a = new Frame(shared, [1, 2, 3]);
const b = new Frame(shared, [10, 20, 30]);
const odd = new Frame(new Index(["q2", "q9"]), [5, 6]);

assert(shared.position("q2") === 1, "position");
assert(shared.position("nope") === -1, "position of an absent key");
assert(shared.sameAs(new Index(["q1", "q2", "q3"])), "sameAs by value");
assert(!shared.sameAs(new Index(["q3", "q2", "q1"])), "order matters");

let threw = false;
try {
  new Frame(shared, [1]);
} catch (e) {
  threw = e instanceof ShapeMismatch;
}
assert(threw, "a short reading list throws ShapeMismatch");

assert(a.alignedWith(b), "frames on one index are aligned");
assert(!a.alignedWith(odd), "frames on different indexes are not");
assert(a.value("q2") === 2 && a.value("nope") === null, "value");

const [la, lb] = align(a, odd);
assert(la.index.keys.join(",") === "q1,q2,q3,q9", "align takes the union");
assert(lb.readings[0] === null, "a key the frame lacks reindexes to null");
assert(align(a, b)[0] === a, "already-aligned frames are handed back as they are");

assert(unionIndex(a, odd).keys.join(",") === "q1,q2,q3,q9", "unionIndex");
assert(merge(a, b, (x, y) => x + y).readings.join(",") === "11,22,33", "merge");
assert(total([a, b]).readings.join(",") === "11,22,33", "total");

assert(pairUp(a, b).length === 3, "pairUp");
assert(pairUp(a, b)[1].join(",") === "q2,2,20", "pairUp rows");
assert(common(a, odd).join(",") === "q2", "common");
assert(widest([a, odd]).index.length === 3, "widest");

console.log("ok");
