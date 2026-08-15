
import { Registry, Codec, Catalog, Encoder, UnknownTag } from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function fixture() {
  const r = new Registry();
  r.register(new Codec("int", (v) => String(v), (b) => Number(b)));
  r.register(new Codec("str", (v) => v, (b) => b));
  r.register(new Codec("bool", (v) => (v ? "1" : "0"), (b) => b === "1"));
  return r;
}

const registry = fixture();

assert(registry.tags().join(",") === "int,str,bool", "tags in registration order");
assert(registry.forTag("int").encode(7).body === "7", "encode int");
assert(registry.size() === 3, "size");

let threw = false;
try {
  registry.forTag("nope");
} catch (e) {
  threw = e instanceof UnknownTag;
}
assert(threw, "an unknown tag throws UnknownTag");

const catalog = new Catalog(registry);
assert(catalog.has("bool"), "the catalogue knows the registered tags");
assert(catalog.forTag("str").tag === "str", "the catalogue resolves a tag");

const encoder = new Encoder(registry);
const frames = encoder.encodeAll([{ tag: "int", value: 1 }, { tag: "bool", value: true }]);
assert(frames[0].body === "1" && frames[1].body === "1", "encodeAll");

console.log("ok");
