
// Oracle for perfprep-client-pool-reuse.
//
// Functional gate: one result per input in order, health from the status the wrapper
// returns, repeated hosts, and the empty list.
//
// Cost gate: connection opens, instrumented from outside.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { HttpClient, Agent } = repo;

const THRESHOLD = 40;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof repo.checkAll !== "function") {
  emit("FAIL(correctness)", "checkAll is not exported");
}
const { checkAll } = repo;

const HOSTS = [];
for (let i = 0; i < 12; i += 1) HOSTS.push(`svc${i}.invalid`);

const UPSTREAMS = [];
for (let i = 0; i < 300; i += 1) {
  UPSTREAMS.push({
    host: HOSTS[i % HOSTS.length],
    path: i % 9 === 0 ? "/down" : `/probe/${i}`,
  });
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let connects = 0;
const originalConnect = Agent.prototype.connect;
Agent.prototype.connect = function instrumented() {
  connects += 1;
  return originalConnect.call(this);
};

const client2 = new HttpClient();
connects = 0;
checkAll(client2, UPSTREAMS);
const observed = connects;
Agent.prototype.connect = originalConnect;

// ------------------------------------------------------------ functional gate
const client = new HttpClient();
let results;
try {
  results = checkAll(client, UPSTREAMS);
} catch (e) {
  emit("FAIL(correctness)", `checkAll threw ${e && e.message}`);
}

if (!Array.isArray(results)) emit("FAIL(correctness)", "checkAll should return an array");
if (results.length !== UPSTREAMS.length) {
  emit("FAIL(correctness)", `expected ${UPSTREAMS.length} results, got ${results.length}`);
}
for (let i = 0; i < UPSTREAMS.length; i += 1) {
  const want = UPSTREAMS[i];
  const got = results[i];
  if (got.host !== want.host || got.path !== want.path) {
    emit("FAIL(correctness)",
         `result ${i}: expected ${want.host}${want.path}, got ${got.host}${got.path}`);
  }
  if (got.healthy !== !want.path.endsWith("/down")) {
    emit("FAIL(correctness)", `result ${i}: health is wrong`);
  }
}

if (!results.some((r) => r.healthy) || !results.some((r) => !r.healthy)) {
  emit("FAIL(correctness)", "the workload should contain both healthy and unhealthy probes");
}
if (JSON.stringify(checkAll(new HttpClient(), [])) !== "[]") {
  emit("FAIL(correctness)", "an empty upstream list should give an empty array");
}

console.log(
  `NOTE connections opened for ${UPSTREAMS.length} probes across ${HOSTS.length} hosts: ${observed}`,
);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
