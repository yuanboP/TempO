
import { Loom, Shuttle } from "../src/index.mjs";
import { bolt, selvedge, width } from "../src/cloth.mjs";
import { mirrored, pick, repeats } from "../src/pattern.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const ROWS = [[1, 2, 3], [4], [], [5, 6, 7, 8]];

const shuttle = new Shuttle(2);
shuttle.put(9).put(8);
assert(shuttle.taken().join(",") === "9,8", "put and taken");
shuttle.ensure(4).reset().put(1);
assert(shuttle.taken().join(",") === "1", "reset");
assert(shuttle.slots.length === 4, "ensure widens to fit");
shuttle.ensure(2);
assert(shuttle.slots.length === 4, "ensure leaves a wider shuttle alone");

const loom = new Loom();
assert(loom.weave([1, 2]).join(",") === "3,5", "weave");
assert(loom.weave([]).length === 0, "weave an empty row");
assert(loom.worked() === 2, "worked");

assert(bolt(ROWS).map((r) => r.join("|")).join(" ") === "3|5|7 9  11|13|15|17", "bolt");
assert(width(ROWS) === 4, "width");
assert(selvedge(ROWS).join(",") === "7,9,,17", "selvedge");

assert(pick([1, 2]).join(",") === "3,5", "pick");
assert(pick([]).length === 0, "pick an empty row");
assert(repeats([1, 1]) === true && repeats([1, 2]) === false, "repeats");
assert(mirrored([1, 2, 1]) === true && mirrored([1, 2]) === false, "mirrored");

console.log("ok");
