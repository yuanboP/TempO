
import { Alternative, Ambiguous, Codec, NoAlternative } from "../src/index.mjs";
import { fields, read, readMany } from "../src/strict.mjs";
import { alternativeFor, ambiguous, readOne } from "../src/lenient.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function codec(withUnknown = false) {
  const alternatives = [
    new Alternative("brk", "brake", (v) => Number(v)),
    new Alternative("thr", "throttle", (v) => Number(v)),
    new Alternative("msg", "message", (v) => String(v)),
  ];
  const unknown = withUnknown ? new Alternative("?", "unknown", (v) => v) : null;
  return new Codec(alternatives, unknown);
}

assert(codec().forLabel("thr").name === "throttle", "forLabel");
assert(codec().declares("brk") && !codec().declares("zzz"), "declares");
assert(codec().size === 3, "size");

let threw = false;
try {
  codec().forLabel("zzz");
} catch (e) {
  threw = e instanceof NoAlternative;
}
assert(threw, "an undeclared label throws NoAlternative");
assert(codec(true).forLabel("zzz").name === "unknown", "an open codec falls back");

assert(fields({ a: 1, b: null }).join(",") === "a", "fields drops nulls");
assert(read(codec(), { thr: "3", brk: null }).value === 3, "read");
assert(read(codec(), { msg: "go" }).name === "message", "read resolves the alternative");

threw = false;
try {
  read(codec(), { thr: null });
} catch (e) {
  threw = e instanceof NoAlternative;
}
assert(threw, "an all-null object throws NoAlternative");

threw = false;
try {
  read(codec(), { thr: 1, brk: 2 });
} catch (e) {
  threw = e instanceof Ambiguous;
}
assert(threw, "two non-null fields throw Ambiguous");

assert(readMany(codec(), [{ thr: "1" }, { brk: "2" }]).map((r) => r.name).join(",") ===
  "throttle,brake", "readMany");

assert(alternativeFor(codec(), "msg").name === "message", "alternativeFor");
assert(alternativeFor(codec(true), "zzz").name === "unknown", "alternativeFor falls back");
assert(ambiguous(codec()).length === 0, "ambiguous on a clean codec");
assert(ambiguous(new Codec([new Alternative("d", "one", (v) => v),
  new Alternative("d", "two", (v) => v)])).join(",") === "d", "ambiguous");
assert(readOne(codec(), { thr: "7", x: null }).value === 7, "readOne");

console.log("ok");
