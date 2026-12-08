
import { Registry, Shape, UnknownShape } from "../src/index.mjs";
import { encodeOne, labels } from "../src/writer.mjs";
import { declares, describe, fieldsOf } from "../src/forms.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const order = new Shape("order", {
  id: "number",
  buyer: { name: "string", email: "string" },
  tags: [],
});

function fixture() {
  return new Registry().register(order);
}

const registry = fixture();

assert(registry.names().join(",") === "order", "names");
assert(labels(registry, "order").join(",") === "buyer_email,buyer_name,id,tags",
  "labels are sorted");

let threw = false;
try {
  registry.planFor("nope");
} catch (e) {
  threw = e instanceof UnknownShape;
}
assert(threw, "an unregistered shape throws UnknownShape");

const row = { id: 7, buyer: { name: "Ada", email: "ada@example.com" }, tags: ["rush", "gift"] };
assert(encodeOne(registry, "order", row) ===
  "buyer_email=ada@example.com&buyer_name=Ada&id=7&tags=rush|gift", "encodeOne");

assert(encodeOne(registry, "order", { id: 7, buyer: { name: "Ada" } }) === "buyer_name=Ada&id=7",
  "absent values are left out");

assert(fieldsOf(order).length === 4, "fieldsOf");
assert(describe(order).startsWith("buyer_email:string"), "describe");
assert(declares(order, "buyer_name") === true, "declares");
assert(declares(order, "ghost") === false, "declares on an undeclared label");

console.log("ok");
