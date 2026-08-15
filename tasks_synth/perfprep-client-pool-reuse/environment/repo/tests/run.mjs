
import { HttpClient, check, checkTwice, summarise, uploadParts } from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const client = new HttpClient();

assert(check(client, "a.invalid", "/x"), "a normal path is healthy");
assert(!check(client, "a.invalid", "/down"), "a down path is not");
assert(checkTwice(client, "a.invalid", "/x"), "twice is still healthy");
assert(client.hosts().join(",") === "a.invalid", "hosts are remembered");

const statuses = uploadParts(client, "b.invalid", "/blob", ["p1", "p2", "p3"]);
assert(statuses.join(",") === "200,200,200", "every part uploads");

assert(summarise([{ healthy: true }, { healthy: false }]).healthy === 1, "summarise");

console.log("ok");
