"""perfprep-client-pool-reuse -- v5.

`client.get(host, path)` opens a connection, sends, and closes -- one request, one
connection. `client.session(host)` keeps one open across several requests, and the
multipart uploader is what it is for.

The feature goes in health.mjs, whose existing helpers all call `get`.

The oracle counts connection opens, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "httpwrap",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "An HTTP wrapper."
}
'''

REPO["src/agent.mjs"] = '''
// Connections.

export class Agent {
  constructor(host) {
    this.host = host;
    this.open = false;
    this.requests = 0;
  }

  connect() {
    this.open = true;
    return this;
  }

  close() {
    this.open = false;
  }

  request(path) {
    if (!this.open) this.connect();
    this.requests += 1;
    return { host: this.host, path, status: path.endsWith("/down") ? 503 : 200 };
  }
}
'''

REPO["src/client.mjs"] = '''
// The wrapper.

import { Agent } from "./agent.mjs";

export class Session {
  constructor(host) {
    this.agent = new Agent(host).connect();
  }

  request(path) {
    return this.agent.request(path);
  }

  close() {
    this.agent.close();
  }
}

export class HttpClient {
  constructor() {
    this.hostsSeen = [];
  }

  get(host, path) {
    if (!this.hostsSeen.includes(host)) this.hostsSeen.push(host);
    const agent = new Agent(host).connect();
    try {
      return agent.request(path);
    } finally {
      agent.close();
    }
  }

  session(host) {
    if (!this.hostsSeen.includes(host)) this.hostsSeen.push(host);
    return new Session(host);
  }

  hosts() {
    return [...this.hostsSeen];
  }
}
'''

REPO["src/upload.mjs"] = '''
// Multipart upload.

export function uploadParts(client, host, path, parts) {
  const session = client.session(host);
  try {
    return parts.map((part, i) => session.request(`${path}?part=${i}`).status);
  } finally {
    session.close();
  }
}

export function uploadOne(client, host, path, body) {
  return uploadParts(client, host, path, [body])[0];
}
'''

REPO["src/health.mjs"] = '''
// Health checks.

export function check(client, host, path) {
  return client.get(host, path).status === 200;
}

export function checkTwice(client, host, path) {
  return check(client, host, path) && check(client, host, path);
}

export function summarise(results) {
  return {
    total: results.length,
    healthy: results.filter((r) => r.healthy).length,
  };
}
'''

REPO["src/index.mjs"] = '''
export { Agent } from "./agent.mjs";
export { HttpClient, Session } from "./client.mjs";
export { uploadOne, uploadParts } from "./upload.mjs";
export { check, checkTwice, summarise } from "./health.mjs";
'''

REPO["tests/run.mjs"] = '''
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
'''

INSTRUCTION = """
Add a health sweep.

`src/health.mjs` can already check one path and summarise a set of results. Add a
function

    checkAll(client, upstreams)

where `upstreams` is an array of `{ host, path }` entries. It probes each one and
returns an array of `{ host, path, healthy }` in the same order, where `healthy` is
true when the response status is 200.

Several entries may name the same host, and the result must carry one entry per
input, in order. An empty array returns an empty array.

Export `checkAll` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
"""


def _js_string(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + out + '"'


def _js_ref(doc, body):
    return "\n".join([
        "// " + doc.replace("\n", "\n// "),
        "",
        'import { readFileSync, writeFileSync } from "node:fs";',
        "",
        "const ADDITION = " + _js_string(body) + ";",
        "",
        'const src = readFileSync("src/health.mjs", "utf8");',
        'writeFileSync("src/health.mjs", src.trimEnd() + "\\n" + ADDITION);',
        "",
        'const index = readFileSync("src/index.mjs", "utf8");',
        'writeFileSync(',
        '  "src/index.mjs",',
        '  index.replace(',
        '    "export { check, checkTwice, summarise } from \\"./health.mjs\\";",',
        '    "export { check, checkTwice, summarise, checkAll } from \\"./health.mjs\\";",',
        "  ),",
        ");",
        "",
    ])


CAREFUL = _js_ref(
    "Careful reference: one session per host, in input order.",
    '''
export function checkAll(client, upstreams) {
  const sessions = new Map();
  try {
    return upstreams.map(({ host, path }) => {
      let session = sessions.get(host);
      if (session === undefined) {
        session = client.session(host);
        sessions.set(host, session);
      }
      return { host, path, healthy: session.request(path).status === 200 };
    });
  } finally {
    for (const session of sessions.values()) session.close();
  }
}
''')

NAIVE = _js_ref(
    "Naive reference: check each upstream, the way check() does.",
    '''
export function checkAll(client, upstreams) {
  return upstreams.map(({ host, path }) => ({
    host,
    path,
    healthy: check(client, host, path),
  }));
}
''')

ORACLE = '''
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
'''

SPEC = dict(
    slug="client-pool-reuse",
    language="TypeScript",
    mechanism="pool",
    category="http-clients",
    tags=["javascript", "http", "keep-alive"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
