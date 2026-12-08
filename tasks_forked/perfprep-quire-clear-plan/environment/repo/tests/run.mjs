
import { Store, UnknownDraft } from "../src/index.mjs";
import { persistPlan, shouldPersist, untouched } from "../src/persist.mjs";
import { diff, touched, wasBlank } from "../src/plan.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function fixture() {
  const store = new Store();
  store.load("a", "name=Ada&city=Bath");
  store.load("b", "");
  store.load("c", "note=hello+world");
  return store;
}

const store = fixture();

assert(store.size() === 3, "size");
assert(store.ids().join(",") === "a,b,c", "ids in load order");
assert(store.get("a").fields.name === "Ada", "load parses stored text");
assert(store.get("c").fields.note === "hello world", "load decodes + as space");
assert(store.get("b").loadedBlank === true, "a blank stored draft loads blank");
assert(store.get("a").loadedBlank === false, "a filled stored draft does not");

let threw = false;
try {
  store.get("nope");
} catch (e) {
  threw = e instanceof UnknownDraft;
}
assert(threw, "an unknown id throws UnknownDraft");

assert(wasBlank(store.get("b")) === true, "wasBlank");
assert(wasBlank(store.get("a")) === false, "wasBlank on a filled draft");
assert(touched(store.get("a")) === false, "a freshly loaded draft is untouched");
store.get("a").set("city", "Bristol");
assert(diff(store.get("a")).changed.join(",") === "city", "diff sees a change");

assert(shouldPersist(store.get("b")) === false, "a draft blank all along need not persist");
store.get("c").clear();
assert(shouldPersist(store.get("c")) === true, "a draft emptied since load must persist");
assert(persistPlan(store).join(",") === "a,c", "persistPlan");
assert(untouched(store).join(",") === "b", "untouched");

console.log("ok");
