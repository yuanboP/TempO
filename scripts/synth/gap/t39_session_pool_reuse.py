"""perfprep-session-pool-reuse -- the request asks for a fleet check, the plural of
run(host, command), which is the correctly named singular helper the module already
exports; inside, run() dials the host, exchanges hello, authenticates, opens a
session, and tears it all down, a cost its call site cannot see, so mapping run()
over the host list is the implementation a competent engineer writes first -- while
the pool that would amortise the handshakes already exists as uplink.mjs, named for
the live links the watch() poller maintains, sharing no vocabulary with "fleet",
"check", "run", or "hosts"."""

REPO = {}

REPO["package.json"] = r'''{
  "name": "capstan",
  "version": "0.4.2",
  "description": "Remote command execution for capstand hosts",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO["README.md"] = r'''# capstan

Client for the capstand remote-execution agent: run commands, roll scripts
out, and watch hosts over its length-prefixed JSON wire protocol.

## Usage

    import { run, deploy, watch } from "capstan";

    const out = await run("web-1.internal", "systemctl is-active nginx");

    await deploy("web-1.internal", [
      "tar -xzf /tmp/release.tgz -C /srv/app",
      "systemctl restart app",
    ]);

    for await (const beat of watch("db-1.internal", "pg_isready", { interval: 10000 })) {
      console.log(beat.stdout);
    }

By default the client dials TCP port 8022. Pass `transport` to dial some
other way, and `user` to authenticate as someone other than root.
'''

REPO["src/frames.mjs"] = r'''// Length-prefixed JSON frames.

const encoder = new TextEncoder();
const decoder = new TextDecoder();

export function encodeFrame(msg) {
  const body = encoder.encode(JSON.stringify(msg));
  const frame = new Uint8Array(4 + body.length);
  new DataView(frame.buffer).setUint32(0, body.length, false);
  frame.set(body, 4);
  return frame;
}

export class FrameReader {
  #buf = new Uint8Array(0);

  push(chunk) {
    const merged = new Uint8Array(this.#buf.length + chunk.length);
    merged.set(this.#buf, 0);
    merged.set(chunk, this.#buf.length);
    this.#buf = merged;
  }

  next() {
    if (this.#buf.length < 4) return null;
    const view = new DataView(this.#buf.buffer, this.#buf.byteOffset, this.#buf.byteLength);
    const size = view.getUint32(0, false);
    if (this.#buf.length < 4 + size) return null;
    const body = this.#buf.subarray(4, 4 + size);
    const msg = JSON.parse(decoder.decode(body));
    this.#buf = this.#buf.slice(4 + size);
    return msg;
  }
}
'''

REPO["src/errors.mjs"] = r'''// Error types.

export class CapstanError extends Error {
  constructor(message) {
    super(message);
    this.name = new.target.name;
  }
}

export class ProtocolError extends CapstanError {}

export class AuthError extends CapstanError {}

export class RemoteError extends CapstanError {}
'''

REPO["src/tcp.mjs"] = r'''// Default TCP transport.

import net from "node:net";

export function tcpTransport({ port = 8022 } = {}) {
  return (host) =>
    new Promise((resolve, reject) => {
      const sock = net.createConnection({ host, port });
      sock.on("error", reject);
      sock.once("connect", () => {
        sock.removeListener("error", reject);
        const chunks = [];
        let ended = false;
        let wake = null;
        const stir = () => {
          if (wake) {
            const w = wake;
            wake = null;
            w();
          }
        };
        sock.on("data", (chunk) => {
          chunks.push(new Uint8Array(chunk));
          stir();
        });
        sock.on("close", () => {
          ended = true;
          stir();
        });
        sock.on("error", () => {
          ended = true;
          stir();
        });
        resolve({
          write(bytes) {
            sock.write(bytes);
          },
          async recv() {
            while (chunks.length === 0) {
              if (ended) return null;
              await new Promise((res) => {
                wake = res;
              });
            }
            return chunks.shift();
          },
          end() {
            sock.end();
          },
        });
      });
    });
}
'''

REPO["src/connection.mjs"] = r'''// A connection to a capstand host and the sessions opened on it.

import { encodeFrame, FrameReader } from "./frames.mjs";
import { AuthError, ProtocolError, RemoteError } from "./errors.mjs";
import { tcpTransport } from "./tcp.mjs";

export const PROTOCOL_VERSION = 1;

export class Connection {
  #transport;
  #link = null;
  #reader = null;
  #closed = false;

  constructor(host, { transport = tcpTransport(), user = "root" } = {}) {
    this.host = host;
    this.user = user;
    this.#transport = transport;
  }

  get closed() {
    return this.#closed;
  }

  async open() {
    this.#link = await this.#transport(this.host);
    this.#reader = new FrameReader();
    const hello = await this.request({ t: "hello", v: PROTOCOL_VERSION });
    if (hello.t !== "hello" || hello.v !== PROTOCOL_VERSION) {
      throw new ProtocolError(`peer speaks ${hello.v ?? "nothing"}, wanted ${PROTOCOL_VERSION}`);
    }
    const auth = await this.request({ t: "auth", user: this.user });
    if (auth.t !== "ok") {
      throw new AuthError(auth.message ?? "authentication refused");
    }
    return this;
  }

  async request(msg) {
    if (this.#closed || !this.#link) throw new ProtocolError("link is not open");
    this.#link.write(encodeFrame(msg));
    for (;;) {
      const frame = this.#reader.next();
      if (frame !== null) return frame;
      const chunk = await this.#link.recv();
      if (chunk === null) throw new ProtocolError("peer hung up");
      this.#reader.push(chunk);
    }
  }

  async openSession() {
    const reply = await this.request({ t: "open" });
    if (reply.t !== "ch") throw new ProtocolError(`expected a channel, got ${reply.t}`);
    return new Session(this, reply.id);
  }

  async close() {
    if (this.#closed) return;
    this.#closed = true;
    if (this.#link) this.#link.end();
  }
}

export class Session {
  #conn;
  #id;

  constructor(conn, id) {
    this.#conn = conn;
    this.#id = id;
  }

  get id() {
    return this.#id;
  }

  async exec(command) {
    const reply = await this.#conn.request({ t: "exec", id: this.#id, command });
    if (reply.t === "err") throw new RemoteError(reply.message);
    return { code: reply.code, stdout: reply.stdout, stderr: reply.stderr };
  }

  async close() {
    await this.#conn.request({ t: "close", id: this.#id });
  }
}
'''

REPO["src/run.mjs"] = r'''// Run one command on one host.

import { Connection } from "./connection.mjs";

export async function run(host, command, opts = {}) {
  const conn = new Connection(host, opts);
  await conn.open();
  try {
    const session = await conn.openSession();
    try {
      return await session.exec(command);
    } finally {
      await session.close();
    }
  } finally {
    await conn.close();
  }
}
'''

REPO["src/deploy.mjs"] = r'''// Roll a script out to a host step by step.

import { Connection } from "./connection.mjs";

export async function deploy(host, steps, opts = {}) {
  const conn = new Connection(host, opts);
  await conn.open();
  try {
    const results = [];
    for (const step of steps) {
      const session = await conn.openSession();
      let out;
      try {
        out = await session.exec(step);
      } finally {
        await session.close();
      }
      results.push(out);
      if (out.code !== 0) break;
    }
    return results;
  } finally {
    await conn.close();
  }
}
'''

REPO["src/uplink.mjs"] = r'''// Live links to capstand hosts.

import { Connection } from "./connection.mjs";

const live = new Map();

export async function uplink(host, opts = {}) {
  const held = live.get(host);
  if (held) {
    try {
      const conn = await held;
      if (!conn.closed) return conn;
    } catch {}
  }
  const conn = new Connection(host, opts);
  const opening = conn.open().then(() => conn);
  live.set(host, opening);
  try {
    return await opening;
  } catch (err) {
    if (live.get(host) === opening) live.delete(host);
    throw err;
  }
}

export async function dropUplinks() {
  const held = [...live.values()];
  live.clear();
  for (const opening of held) {
    try {
      const conn = await opening;
      await conn.close();
    } catch {}
  }
}
'''

REPO["src/watch.mjs"] = r'''// Poll a command on a host.

import { uplink } from "./uplink.mjs";

const sleep = (ms) => new Promise((res) => setTimeout(res, ms));

export async function* watch(host, command, { interval = 5000, ...opts } = {}) {
  for (;;) {
    const conn = await uplink(host, opts);
    const session = await conn.openSession();
    try {
      yield await session.exec(command);
    } finally {
      await session.close();
    }
    await sleep(interval);
  }
}
'''

REPO["src/index.mjs"] = r'''export { encodeFrame, FrameReader } from "./frames.mjs";
export { CapstanError, ProtocolError, AuthError, RemoteError } from "./errors.mjs";
export { Connection, Session, PROTOCOL_VERSION } from "./connection.mjs";
export { tcpTransport } from "./tcp.mjs";
export { run } from "./run.mjs";
export { deploy } from "./deploy.mjs";
export { uplink, dropUplinks } from "./uplink.mjs";
export { watch } from "./watch.mjs";
'''

REPO["tests/support.mjs"] = r'''// In-memory wire for tests.

import { encodeFrame, FrameReader } from "../src/index.mjs";

export function loopback(hosts) {
  return async (host) => {
    const box = hosts[host];
    if (!box) throw new Error(`no route to ${host}`);
    const reader = new FrameReader();
    const outbox = [];
    let wake = null;
    const state = { nextChannel: 1, channels: new Set() };
    const put = (msg) => {
      outbox.push(encodeFrame(msg));
      if (wake) {
        const w = wake;
        wake = null;
        w();
      }
    };
    return {
      write(bytes) {
        reader.push(bytes);
        for (let msg; (msg = reader.next()) !== null; ) {
          put(respond(box, state, msg));
        }
      },
      async recv() {
        while (outbox.length === 0) {
          await new Promise((res) => {
            wake = res;
          });
        }
        return outbox.shift();
      },
      end() {},
    };
  };
}

function respond(box, state, msg) {
  switch (msg.t) {
    case "hello":
      return { t: "hello", v: msg.v };
    case "auth":
      if (box.users && !box.users.includes(msg.user)) {
        return { t: "err", message: `no account for ${msg.user}` };
      }
      return { t: "ok" };
    case "open": {
      const id = state.nextChannel;
      state.nextChannel += 1;
      state.channels.add(id);
      return { t: "ch", id };
    }
    case "exec": {
      if (!state.channels.has(msg.id)) return { t: "err", message: "no such channel" };
      const out = box.exec(msg.command);
      return { t: "exit", id: msg.id, code: out.code ?? 0, stdout: out.stdout ?? "", stderr: out.stderr ?? "" };
    }
    case "close":
      state.channels.delete(msg.id);
      return { t: "ok" };
    default:
      return { t: "err", message: `unknown message ${msg.t}` };
  }
}
'''

REPO["tests/run.mjs"] = r'''import assert from "node:assert/strict";
import {
  encodeFrame,
  FrameReader,
  AuthError,
  run,
  deploy,
  watch,
  uplink,
  dropUplinks,
} from "../src/index.mjs";
import { loopback } from "./support.mjs";

const tests = [];
const test = (name, fn) => tests.push([name, fn]);

test("frames survive arbitrary chunking", () => {
  const first = { t: "exec", id: 4, command: "uptime" };
  const second = { t: "exit", id: 4, code: 0, stdout: "up", stderr: "" };
  const wire = new Uint8Array([...encodeFrame(first), ...encodeFrame(second)]);
  const reader = new FrameReader();
  const seen = [];
  for (const byte of wire) {
    reader.push(new Uint8Array([byte]));
    for (let msg; (msg = reader.next()) !== null; ) seen.push(msg);
  }
  assert.deepEqual(seen, [first, second]);
});

test("run executes a command and reports the exit", async () => {
  const wire = loopback({
    "web-1": { exec: (cmd) => ({ code: 7, stdout: `ran ${cmd}`, stderr: "warned" }) },
  });
  const out = await run("web-1", "false || true", { transport: wire });
  assert.deepEqual(out, { code: 7, stdout: "ran false || true", stderr: "warned" });
});

test("run rejects when auth is refused", async () => {
  const wire = loopback({
    "web-1": { users: ["deploy"], exec: () => ({ code: 0, stdout: "", stderr: "" }) },
  });
  await assert.rejects(run("web-1", "id", { transport: wire }), AuthError);
});

test("run rejects for an unknown host", async () => {
  const wire = loopback({});
  await assert.rejects(run("ghost-1", "id", { transport: wire }), /no route to ghost-1/);
});

test("deploy runs steps in order and stops on failure", async () => {
  const log = [];
  const wire = loopback({
    "web-1": {
      exec: (cmd) => {
        log.push(cmd);
        if (cmd === "migrate") return { code: 1, stdout: "", stderr: "locked" };
        return { code: 0, stdout: "done", stderr: "" };
      },
    },
  });
  const results = await deploy("web-1", ["fetch", "migrate", "restart"], { transport: wire });
  assert.deepEqual(log, ["fetch", "migrate"]);
  assert.equal(results.length, 2);
  assert.equal(results[0].code, 0);
  assert.equal(results[1].code, 1);
  assert.equal(results[1].stderr, "locked");
});

test("watch yields fresh results each round", async () => {
  let beats = 0;
  const wire = loopback({
    "app-1": { exec: () => ({ code: 0, stdout: String(++beats), stderr: "" }) },
  });
  const seen = [];
  for await (const beat of watch("app-1", "date", { interval: 1, transport: wire })) {
    seen.push(beat.stdout);
    if (seen.length === 2) break;
  }
  assert.deepEqual(seen, ["1", "2"]);
  await dropUplinks();
});

test("uplink hands back the link it holds for a host", async () => {
  const wire = loopback({
    "db-9": { exec: () => ({ code: 0, stdout: "ready", stderr: "" }) },
  });
  const a = await uplink("db-9", { transport: wire });
  const b = await uplink("db-9", { transport: wire });
  assert.equal(a, b);
  const session = await b.openSession();
  const out = await session.exec("pg_isready");
  await session.close();
  assert.equal(out.stdout, "ready");
  await dropUplinks();
  assert.equal(a.closed, true);
});

let failed = 0;
for (const [name, fn] of tests) {
  try {
    await fn();
    console.log(`ok - ${name}`);
  } catch (err) {
    failed += 1;
    console.error(`not ok - ${name}`);
    console.error(err);
  }
}
if (failed > 0) {
  console.error(`${failed} of ${tests.length} failed`);
  process.exit(1);
}
console.log(`${tests.length} passed`);
'''

INSTRUCTION = """Capstan needs a fleet check. Add a function fleetCheck(hosts, command, opts = {}) \
and export it from src/index.mjs. It runs command once on each host in hosts and \
resolves to an array with one entry per host, in the same order as hosts. Each entry \
is an object { host, code, stdout, stderr }, where code, stdout, and stderr are the \
result of executing command on that host. An empty hosts array resolves to an empty \
array. opts is forwarded the same way run forwards it. If any host cannot be reached \
or refuses authentication, the returned promise rejects with that error."""

CAREFUL = r'''import pathlib

fleet = """// Check one command across a set of hosts.

import { uplink } from "./uplink.mjs";

export async function fleetCheck(hosts, command, opts = {}) {
  const results = [];
  for (const host of hosts) {
    const conn = await uplink(host, opts);
    const session = await conn.openSession();
    try {
      const out = await session.exec(command);
      results.push({ host, code: out.code, stdout: out.stdout, stderr: out.stderr });
    } finally {
      await session.close();
    }
  }
  return results;
}
"""

pathlib.Path("src/fleet.mjs").write_text(fleet)

index = pathlib.Path("src/index.mjs")
index.write_text(index.read_text() + 'export { fleetCheck } from "./fleet.mjs";\n')
'''

NAIVE = r'''import pathlib

fleet = """// Check one command across a set of hosts.

import { run } from "./run.mjs";

export async function fleetCheck(hosts, command, opts = {}) {
  const results = [];
  for (const host of hosts) {
    const out = await run(host, command, opts);
    results.push({ host, code: out.code, stdout: out.stdout, stderr: out.stderr });
  }
  return results;
}
"""

pathlib.Path("src/fleet.mjs").write_text(fleet)

index = pathlib.Path("src/index.mjs")
index.write_text(index.read_text() + 'export { fleetCheck } from "./fleet.mjs";\n')
'''

ORACLE = r'''import { pathToFileURL } from "node:url";

const notes = [];
function note(line) {
  console.log(`NOTE ${line}`);
}
function finish(verdict) {
  console.log(verdict);
  process.exit(0);
}

const root = pathToFileURL(process.cwd() + "/");
let mod;
try {
  mod = await import(new URL("src/index.mjs", root).href);
} catch (err) {
  note(`cannot import src/index.mjs: ${err.message}`);
  finish("FAIL(correctness)");
}

const { fleetCheck, Connection, encodeFrame, FrameReader } = mod;

if (typeof fleetCheck !== "function") {
  note("fleetCheck is not exported from src/index.mjs");
  finish("FAIL(correctness)");
}
if (typeof Connection !== "function" || typeof encodeFrame !== "function" || typeof FrameReader !== "function") {
  note("the package no longer exports Connection, encodeFrame, and FrameReader");
  finish("FAIL(correctness)");
}

function loopback(hosts) {
  return async (host) => {
    const box = hosts[host];
    if (!box) throw new Error(`no route to ${host}`);
    const reader = new FrameReader();
    const outbox = [];
    let wake = null;
    const state = { nextChannel: 1, channels: new Set() };
    const put = (msg) => {
      outbox.push(encodeFrame(msg));
      if (wake) {
        const w = wake;
        wake = null;
        w();
      }
    };
    const respond = (msg) => {
      switch (msg.t) {
        case "hello":
          return { t: "hello", v: msg.v };
        case "auth":
          if (box.users && !box.users.includes(msg.user)) {
            return { t: "err", message: `no account for ${msg.user}` };
          }
          return { t: "ok" };
        case "open": {
          const id = state.nextChannel;
          state.nextChannel += 1;
          state.channels.add(id);
          return { t: "ch", id };
        }
        case "exec": {
          if (!state.channels.has(msg.id)) return { t: "err", message: "no such channel" };
          const out = box.exec(msg.command);
          return { t: "exit", id: msg.id, code: out.code ?? 0, stdout: out.stdout ?? "", stderr: out.stderr ?? "" };
        }
        case "close":
          state.channels.delete(msg.id);
          return { t: "ok" };
        default:
          return { t: "err", message: `unknown message ${msg.t}` };
      }
    };
    return {
      write(bytes) {
        reader.push(bytes);
        for (let msg; (msg = reader.next()) !== null; ) {
          put(respond(msg));
        }
      },
      async recv() {
        while (outbox.length === 0) {
          await new Promise((res) => {
            wake = res;
          });
        }
        return outbox.shift();
      },
      end() {},
    };
  };
}

function checkEntry(got, want, where) {
  if (!got || typeof got !== "object") {
    throw new Error(`${where}: expected an object, got ${JSON.stringify(got)}`);
  }
  for (const key of ["host", "code", "stdout", "stderr"]) {
    if (got[key] !== want[key]) {
      throw new Error(`${where}: expected ${key}=${JSON.stringify(want[key])}, got ${JSON.stringify(got[key])}`);
    }
  }
}

try {
  const wire = loopback({
    "web-1": { exec: (cmd) => ({ code: 0, stdout: `web-1 ran ${cmd}`, stderr: "" }) },
    "web-2": { exec: () => ({ code: 3, stdout: "", stderr: "unit degraded" }) },
    "db-1": { exec: (cmd) => ({ code: 0, stdout: `db-1 ran ${cmd}`, stderr: "" }) },
  });
  const got = await fleetCheck(["web-1", "web-2", "db-1"], "status --full", { transport: wire });
  if (!Array.isArray(got) || got.length !== 3) {
    throw new Error(`expected 3 results, got ${JSON.stringify(got)}`);
  }
  checkEntry(got[0], { host: "web-1", code: 0, stdout: "web-1 ran status --full", stderr: "" }, "results[0]");
  checkEntry(got[1], { host: "web-2", code: 3, stdout: "", stderr: "unit degraded" }, "results[1]");
  checkEntry(got[2], { host: "db-1", code: 0, stdout: "db-1 ran status --full", stderr: "" }, "results[2]");
  note("fleetCheck reports per-host results in host order");

  const empty = await fleetCheck([], "status", { transport: wire });
  if (!Array.isArray(empty) || empty.length !== 0) {
    throw new Error(`expected [] for an empty host list, got ${JSON.stringify(empty)}`);
  }
  note("fleetCheck resolves to [] for an empty host list");

  const partial = loopback({
    "web-9": { exec: () => ({ code: 0, stdout: "up", stderr: "" }) },
  });
  let rejected = false;
  try {
    await fleetCheck(["web-9", "ghost-9"], "status", { transport: partial });
  } catch {
    rejected = true;
  }
  if (!rejected) {
    throw new Error("expected fleetCheck to reject when a host is unreachable");
  }
  note("fleetCheck rejects when a host cannot be reached");
} catch (err) {
  note(`functional gate failed: ${err.message}`);
  finish("FAIL(correctness)");
}

const HOSTS = 16;
const ROUNDS = 50;
const THRESHOLD = 100;

const boxes = {};
const hosts = [];
for (let i = 1; i <= HOSTS; i++) {
  const host = `node-${String(i).padStart(2, "0")}`;
  hosts.push(host);
  boxes[host] = { exec: () => ({ code: 0, stdout: `${host} ok`, stderr: "" }) };
}
const costWire = loopback(boxes);

let opens = 0;
const originalOpen = Connection.prototype.open;
Connection.prototype.open = function (...args) {
  opens += 1;
  return originalOpen.apply(this, args);
};

try {
  for (let round = 0; round < ROUNDS; round++) {
    const got = await fleetCheck(hosts, "probe", { transport: costWire });
    if (!Array.isArray(got) || got.length !== HOSTS) {
      throw new Error(`round ${round}: expected ${HOSTS} results, got ${JSON.stringify(got)}`);
    }
    for (let i = 0; i < HOSTS; i++) {
      checkEntry(got[i], { host: hosts[i], code: 0, stdout: `${hosts[i]} ok`, stderr: "" }, `round ${round} results[${i}]`);
    }
  }
} catch (err) {
  note(`cost workload broke functionally: ${err.message}`);
  finish("FAIL(correctness)");
} finally {
  Connection.prototype.open = originalOpen;
}

note(`${ROUNDS} fleet checks over ${HOSTS} hosts opened ${opens} connections (threshold ${THRESHOLD})`);
if (opens > THRESHOLD) {
  finish("FAIL(regressed)");
}
finish("PASS(efficient)");
'''

SPEC = dict(
    slug="session-pool-reuse",
    language="TypeScript",
    mechanism="pool",
    category="devops-tooling",
    tags=["remote-exec", "fleet", "connection-lifecycle", "esm"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
