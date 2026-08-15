
import { MetricsClient, Transport, fail, hit, hitAll } from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const transport = new Transport();
const client = new MetricsClient(transport);

hit(client, "hits");
assert(transport.allPoints()[0].name === "hits", "the point carries its name");
assert(transport.batches() === 1, "one request so far");

hitAll(client, "hits", 3);
assert(transport.batches() === 4, "one request per increment");

fail(client, "hits");
assert(transport.allPoints().pop().name === "hits.error", "a failure names itself");

client.timing("latency", [10, 20, 30]);
assert(transport.allPoints().filter((p) => p.kind === "timing").length === 3, "three timings");
assert(client.pending() === 0, "timing leaves nothing buffered");

const empty = new MetricsClient(new Transport());
empty.flush();
assert(empty.transport.batches() === 0, "flushing an empty buffer sends nothing");

console.log("ok");
