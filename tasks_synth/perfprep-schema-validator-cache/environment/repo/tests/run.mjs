
import {
  CheckerSet,
  countInvalid,
  firstError,
  firstInvalid,
  isValid,
  validate,
} from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const SCHEMA = {
  type: "object",
  required: ["id"],
  properties: {
    id: { type: "number" },
    name: { type: "string" },
    tags: { type: "array", items: { type: "string" } },
  },
};

assert(isValid(SCHEMA, { id: 1, name: "a", tags: ["x"] }), "valid document");
assert(!isValid(SCHEMA, { name: "a" }), "missing required field");
assert(validate(SCHEMA, { id: "no" })[0].includes("number"), "type message");
assert(firstError(SCHEMA, { id: 1 }) === null, "no error on a valid document");

assert(countInvalid(SCHEMA, [{ id: 1 }, { id: "x" }, {}]) === 2, "countInvalid");
assert(firstInvalid(SCHEMA, [{ id: 1 }, { id: "x" }]) === 1, "firstInvalid");

const set = new CheckerSet();
set.load("thing", SCHEMA);
assert(set.check("thing", { id: 1 }).length === 0, "a loaded checker validates");
assert(set.checkEach("thing", [{ id: 1 }, {}]).length === 2, "checkEach");
assert(set.names().join(",") === "thing", "names");

console.log("ok");
