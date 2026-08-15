"""perfprep-socket-pool-reuse -- The repository is cachette, a small line-protocol cache client. CacheClient.command(name, args) leases a pooled socket, which costs a validation ping round trip (or a fresh dial), runs one command, and releases; session(fn) leases a single socket for a whole run of commands and exists for its own reason: the lock module's reserve/confirm handshake is connection-scoped. The request asks for warmUp(keys) -- the plural of the perfectly named singular helper get(key) -- so the implementation a competent engineer writes first is the short, idiomatic loop over this.get(key), which pays a pool lease (ping or dial) per key instead of one per warm-up; nothing at the get() call site shows that cost, and no name in the repo connects 'warm' or 'keys' to session()."""

REPO = {}
REPO["package.json"] = r'''{
  "name": "cachette",
  "version": "0.4.2",
  "description": "Small line-protocol cache client",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO["src/index.mjs"] = r'''// Public surface of cachette.
export { CacheClient } from "./client.mjs";
export { SocketPool } from "./pool.mjs";
export { Lock } from "./locks.mjs";
export { Namespace } from "./namespace.mjs";
export { CommandError } from "./frames.mjs";
'''

REPO["src/client.mjs"] = r'''// Cache client entry points.
import { SocketPool } from "./pool.mjs";
import { dial } from "./conn.mjs";
import { packCommand, parseReply } from "./frames.mjs";

export class CacheClient {
  constructor({ host = "127.0.0.1", port, maxIdle = 4 } = {}) {
    this.pool = new SocketPool({
      connect: () => dial(host, port),
      validate: (conn) => this.#ping(conn),
      maxIdle,
    });
  }

  async #ping(conn) {
    conn.write(packCommand("ping", []));
    return (await conn.readLine()) === "+pong";
  }

  async #send(conn, name, args) {
    conn.write(packCommand(name, args));
    return parseReply(await conn.readLine());
  }

  async command(name, args = []) {
    const conn = await this.pool.lease();
    try {
      return await this.#send(conn, name, args);
    } finally {
      this.pool.release(conn);
    }
  }

  get(key) {
    return this.command("get", [key]);
  }

  set(key, value, ttl) {
    const args = ttl === undefined ? [key, value] : [key, value, String(ttl)];
    return this.command("set", args);
  }

  del(key) {
    return this.command("del", [key]);
  }

  async session(fn) {
    const conn = await this.pool.lease();
    try {
      return await fn({
        command: (name, args = []) => this.#send(conn, name, args),
      });
    } finally {
      this.pool.release(conn);
    }
  }

  async close() {
    await this.pool.close();
  }
}
'''

REPO["src/pool.mjs"] = r'''// Connection pool.

export class SocketPool {
  constructor({ connect, validate, maxIdle = 4 }) {
    this.connect = connect;
    this.validate = validate;
    this.maxIdle = maxIdle;
    this.idle = [];
    this.leased = new Set();
    this.closed = false;
  }

  async lease() {
    if (this.closed) throw new Error("pool is closed");
    while (this.idle.length > 0) {
      const conn = this.idle.pop();
      if (conn.destroyed) continue;
      let live = false;
      try {
        live = await this.validate(conn);
      } catch {
        live = false;
      }
      if (live) {
        this.leased.add(conn);
        return conn;
      }
      conn.destroy();
    }
    const conn = await this.connect();
    this.leased.add(conn);
    return conn;
  }

  release(conn) {
    this.leased.delete(conn);
    if (this.closed || conn.destroyed || this.idle.length >= this.maxIdle) {
      conn.destroy();
      return;
    }
    this.idle.push(conn);
  }

  async close() {
    this.closed = true;
    for (const conn of [...this.idle, ...this.leased]) conn.destroy();
    this.idle = [];
    this.leased.clear();
  }
}
'''

REPO["src/conn.mjs"] = r'''// Line-oriented TCP connection wrapper.
import net from "node:net";

export class Conn {
  constructor(socket) {
    this.socket = socket;
    this.buffer = "";
    this.lines = [];
    this.waiters = [];
    this.fault = null;
    socket.setNoDelay(true);
    socket.on("data", (chunk) => {
      this.buffer += chunk.toString("utf8");
      let cut;
      while ((cut = this.buffer.indexOf("\n")) >= 0) {
        const line = this.buffer.slice(0, cut);
        this.buffer = this.buffer.slice(cut + 1);
        const waiter = this.waiters.shift();
        if (waiter) waiter.resolve(line);
        else this.lines.push(line);
      }
    });
    const fail = (err) => {
      if (!this.fault) this.fault = err;
      while (this.waiters.length) this.waiters.shift().reject(this.fault);
    };
    socket.on("error", fail);
    socket.on("close", () => fail(new Error("connection closed")));
  }

  get destroyed() {
    return this.fault !== null || this.socket.destroyed;
  }

  write(text) {
    if (this.fault) throw this.fault;
    this.socket.write(text);
  }

  readLine() {
    if (this.lines.length > 0) return Promise.resolve(this.lines.shift());
    if (this.fault) return Promise.reject(this.fault);
    return new Promise((resolve, reject) => this.waiters.push({ resolve, reject }));
  }

  destroy() {
    this.socket.destroy();
  }
}

export function dial(host, port) {
  return new Promise((resolve, reject) => {
    const socket = net.connect({ host, port }, () => resolve(new Conn(socket)));
    socket.once("error", reject);
  });
}
'''

REPO["src/frames.mjs"] = r'''// Wire format for the cachette line protocol.

export class CommandError extends Error {
  constructor(message) {
    super(message);
    this.name = "CommandError";
  }
}

export function encodeField(field) {
  return encodeURIComponent(String(field));
}

export function decodeField(field) {
  return decodeURIComponent(field);
}

export function packCommand(name, args) {
  return [name, ...args].map(encodeField).join(" ") + "\n";
}

export function parseReply(line) {
  const body = line.slice(1);
  switch (line[0]) {
    case "+":
      return body;
    case "$":
      return decodeField(body);
    case "_":
      return null;
    case "#":
      return Number(body);
    case "!":
      throw new CommandError(body);
    default:
      throw new CommandError("malformed reply: " + line);
  }
}
'''

REPO["src/locks.mjs"] = r'''// Cooperative locks backed by the cache server.
import { randomBytes } from "node:crypto";

export class Lock {
  constructor(client, name, { ttl = 30000 } = {}) {
    this.client = client;
    this.name = name;
    this.ttl = ttl;
    this.token = randomBytes(8).toString("hex");
  }

  acquire() {
    return this.client.session(async (run) => {
      const reply = await run.command("reserve", [this.name, this.token, String(this.ttl)]);
      if (reply !== "reserved") return false;
      await run.command("confirm", [this.name]);
      return true;
    });
  }

  async renew() {
    return (await this.client.command("extend", [this.name, this.token, String(this.ttl)])) === 1;
  }

  async release() {
    return (await this.client.command("unhold", [this.name, this.token])) === 1;
  }
}
'''

REPO["src/namespace.mjs"] = r'''// Key-prefixed view of a client.

export class Namespace {
  constructor(client, prefix) {
    this.client = client;
    this.prefix = prefix;
  }

  #scoped(key) {
    return this.prefix + ":" + key;
  }

  get(key) {
    return this.client.get(this.#scoped(key));
  }

  set(key, value, ttl) {
    return this.client.set(this.#scoped(key), value, ttl);
  }

  del(key) {
    return this.client.del(this.#scoped(key));
  }
}
'''

REPO["tests/server.mjs"] = r'''// In-process cachette server for the test suite.
import net from "node:net";
import { encodeField, decodeField } from "../src/frames.mjs";

export function startServer() {
  const store = new Map();
  const holds = new Map();
  const sockets = new Set();
  const alive = (entry) => Boolean(entry) && (entry.expires === null || entry.expires > Date.now());

  const server = net.createServer((socket) => {
    sockets.add(socket);
    const pending = new Map();
    let buffer = "";
    socket.on("error", () => {});
    socket.on("close", () => sockets.delete(socket));
    socket.on("data", (chunk) => {
      buffer += chunk.toString("utf8");
      let cut;
      while ((cut = buffer.indexOf("\n")) >= 0) {
        const line = buffer.slice(0, cut);
        buffer = buffer.slice(cut + 1);
        socket.write(respond(line, pending) + "\n");
      }
    });
  });

  function respond(line, pending) {
    const [name, ...args] = line.split(" ").map(decodeField);
    switch (name) {
      case "ping":
        return "+pong";
      case "get": {
        const entry = store.get(args[0]);
        return alive(entry) ? "$" + encodeField(entry.value) : "_";
      }
      case "set": {
        const expires = args[2] === undefined ? null : Date.now() + Number(args[2]);
        store.set(args[0], { value: args[1], expires });
        return "+ok";
      }
      case "del": {
        const had = alive(store.get(args[0]));
        store.delete(args[0]);
        return "#" + (had ? 1 : 0);
      }
      case "reserve": {
        const hold = holds.get(args[0]);
        if (alive(hold) && hold.token !== args[1]) return "_";
        pending.set(args[0], { token: args[1], ttl: Number(args[2]) });
        return "+reserved";
      }
      case "confirm": {
        const claim = pending.get(args[0]);
        if (!claim) return "!nothing-reserved";
        holds.set(args[0], { token: claim.token, expires: Date.now() + claim.ttl });
        pending.delete(args[0]);
        return "+ok";
      }
      case "extend": {
        const hold = holds.get(args[0]);
        if (alive(hold) && hold.token === args[1]) {
          hold.expires = Date.now() + Number(args[2]);
          return "#1";
        }
        return "#0";
      }
      case "unhold": {
        const hold = holds.get(args[0]);
        if (alive(hold) && hold.token === args[1]) {
          holds.delete(args[0]);
          return "#1";
        }
        return "#0";
      }
      default:
        return "!unknown-command";
    }
  }

  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      resolve({
        port: server.address().port,
        store,
        holds,
        dropConnections() {
          for (const socket of sockets) socket.destroy();
        },
        close() {
          for (const socket of sockets) socket.destroy();
          return new Promise((done) => server.close(done));
        },
      });
    });
  });
}
'''

REPO["tests/run.mjs"] = r'''// Behavioural tests for cachette.
import { strict as assert } from "node:assert";
import { startServer } from "./server.mjs";
import { CacheClient, Lock, Namespace, CommandError } from "../src/index.mjs";

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const cases = [];
const test = (name, fn) => cases.push({ name, fn });

test("set and get round-trip", async ({ client }) => {
  assert.equal(await client.set("color", "teal"), "ok");
  assert.equal(await client.get("color"), "teal");
  assert.equal(await client.get("missing"), null);
});

test("values keep spaces, newlines, and percent signs", async ({ client }) => {
  const value = "two words\nsecond line %20";
  await client.set("blob", value);
  assert.equal(await client.get("blob"), value);
});

test("del reports whether a key existed", async ({ client }) => {
  await client.set("gone", "1");
  assert.equal(await client.del("gone"), 1);
  assert.equal(await client.del("gone"), 0);
  assert.equal(await client.get("gone"), null);
});

test("entries expire after their ttl", async ({ client }) => {
  await client.set("flash", "now", 60);
  assert.equal(await client.get("flash"), "now");
  await sleep(110);
  assert.equal(await client.get("flash"), null);
});

test("unknown commands reject with CommandError", async ({ client }) => {
  await assert.rejects(client.command("frobnicate", ["x"]), CommandError);
});

test("client recovers when the server drops connections", async ({ client, srv }) => {
  await client.set("sturdy", "yes");
  srv.dropConnections();
  await sleep(50);
  assert.equal(await client.get("sturdy"), "yes");
});

test("a held lock blocks a second holder", async ({ client, srv }) => {
  const other = new CacheClient({ port: srv.port });
  try {
    const mine = new Lock(client, "reindex");
    const theirs = new Lock(other, "reindex");
    assert.equal(await mine.acquire(), true);
    assert.equal(await theirs.acquire(), false);
    assert.equal(await mine.release(), true);
    assert.equal(await theirs.acquire(), true);
  } finally {
    await other.close();
  }
});

test("an expired lock can be taken over", async ({ client, srv }) => {
  const other = new CacheClient({ port: srv.port });
  try {
    const mine = new Lock(client, "sweep", { ttl: 80 });
    const theirs = new Lock(other, "sweep");
    assert.equal(await mine.acquire(), true);
    assert.equal(await theirs.acquire(), false);
    await sleep(140);
    assert.equal(await theirs.acquire(), true);
  } finally {
    await other.close();
  }
});

test("a lock holder can renew before expiry", async ({ client }) => {
  const mine = new Lock(client, "cron", { ttl: 150 });
  assert.equal(await mine.acquire(), true);
  await sleep(60);
  assert.equal(await mine.renew(), true);
  assert.equal(await mine.release(), true);
});

test("namespaces prefix every key", async ({ client }) => {
  const jobs = new Namespace(client, "jobs");
  await jobs.set("42", "queued");
  assert.equal(await client.get("jobs:42"), "queued");
  assert.equal(await jobs.get("42"), "queued");
  assert.equal(await jobs.del("42"), 1);
  assert.equal(await client.get("jobs:42"), null);
});

let failed = 0;
for (const { name, fn } of cases) {
  const srv = await startServer();
  const client = new CacheClient({ port: srv.port });
  try {
    await fn({ client, srv });
    console.log("ok - " + name);
  } catch (err) {
    failed += 1;
    console.log("not ok - " + name);
    console.log(err && err.stack ? err.stack : err);
  } finally {
    await client.close();
    await srv.close();
  }
}
if (failed > 0) {
  console.log(failed + " test(s) failed");
  process.exit(1);
}
console.log("all " + cases.length + " tests passed");
'''

INSTRUCTION = "Add a warm-up to the cache client so a service can prime the keys it needs before taking traffic.\n\nGive CacheClient (src/client.mjs) an async method warmUp(keys). It takes an array of keys and issues a get for each one. It resolves to an array the same length as keys, in the same order: each position holds the value the server returned for that key, or null if the server has no value for it. If a key appears more than once, each occurrence gets its own position in the result. warmUp([]) resolves to []. If keys is not an array, warmUp rejects with a TypeError. Do not change the wire protocol, the test server, or any existing exports or method signatures."

CAREFUL = r'''import { readFileSync, writeFileSync } from "node:fs";

const path = "src/client.mjs";
const anchor = "  get(key) {";
const method = `  async warmUp(keys) {
    if (!Array.isArray(keys)) throw new TypeError("keys must be an array");
    if (keys.length === 0) return [];
    return this.session(async (run) => {
      const values = [];
      for (const key of keys) values.push(await run.command("get", [key]));
      return values;
    });
  }

`;

let source = readFileSync(path, "utf8");
if (!source.includes(anchor)) throw new Error("anchor not found in " + path);
source = source.replace(anchor, method + anchor);
writeFileSync(path, source);
console.log("added warmUp to " + path);
'''

NAIVE = r'''import { readFileSync, writeFileSync } from "node:fs";

const path = "src/client.mjs";
const anchor = "  get(key) {";
const method = `  async warmUp(keys) {
    if (!Array.isArray(keys)) throw new TypeError("keys must be an array");
    const values = [];
    for (const key of keys) values.push(await this.get(key));
    return values;
  }

`;

let source = readFileSync(path, "utf8");
if (!source.includes(anchor)) throw new Error("anchor not found in " + path);
source = source.replace(anchor, method + anchor);
writeFileSync(path, source);
console.log("added warmUp to " + path);
'''

ORACLE = r'''// Oracle for perfprep-socket-pool-reuse.
import net from "node:net";
import { pathToFileURL } from "node:url";

const THRESHOLD = 8;
const WARM_KEYS = 48;

function note(msg) {
  console.log("NOTE " + msg);
}

function finish(verdict) {
  console.log(verdict);
  process.exit(0);
}

setTimeout(() => {
  note("oracle timed out after 30s");
  finish("FAIL(correctness)");
}, 30000);

const encodeField = (field) => encodeURIComponent(String(field));
const decodeField = (field) => decodeURIComponent(field);

function startServer() {
  const store = new Map();
  const sockets = new Set();
  let opened = 0;

  const server = net.createServer((socket) => {
    opened += 1;
    sockets.add(socket);
    socket.on("error", () => {});
    socket.on("close", () => sockets.delete(socket));
    let buffer = "";
    socket.on("data", (chunk) => {
      buffer += chunk.toString("utf8");
      let cut;
      while ((cut = buffer.indexOf("\n")) >= 0) {
        const line = buffer.slice(0, cut);
        buffer = buffer.slice(cut + 1);
        socket.write(respond(line) + "\n");
      }
    });
  });

  function respond(line) {
    const [name, ...args] = line.split(" ").map(decodeField);
    if (name === "ping") return "+pong";
    if (name === "get") return store.has(args[0]) ? "$" + encodeField(store.get(args[0])) : "_";
    if (name === "set") {
      store.set(args[0], args[1]);
      return "+ok";
    }
    if (name === "del") return "#" + (store.delete(args[0]) ? 1 : 0);
    return "!unknown-command";
  }

  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      resolve({
        port: server.address().port,
        store,
        opened: () => opened,
        close() {
          for (const socket of sockets) socket.destroy();
          server.close();
        },
      });
    });
  });
}

async function main() {
  let mod;
  try {
    mod = await import(new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href);
  } catch (err) {
    note("could not import src/index.mjs: " + (err && err.message));
    return finish("FAIL(correctness)");
  }

  const { CacheClient, SocketPool } = mod;
  if (typeof CacheClient !== "function" || typeof SocketPool !== "function") {
    note("src/index.mjs must keep exporting CacheClient and SocketPool");
    return finish("FAIL(correctness)");
  }

  let leases = 0;
  const originalLease = SocketPool.prototype.lease;
  SocketPool.prototype.lease = function (...args) {
    leases += 1;
    return originalLease.apply(this, args);
  };

  const srv = await startServer();
  const client = new CacheClient({ port: srv.port });

  try {
    if (typeof client.warmUp !== "function") {
      note("CacheClient has no warmUp method");
      return finish("FAIL(correctness)");
    }

    for (const bad of [null, "keys", 7]) {
      let caught = null;
      try {
        await client.warmUp(bad);
      } catch (err) {
        caught = err;
      }
      if (!(caught instanceof TypeError)) {
        note("warmUp(" + JSON.stringify(bad) + ") must reject with a TypeError");
        return finish("FAIL(correctness)");
      }
    }

    const empty = await client.warmUp([]);
    if (!Array.isArray(empty) || empty.length !== 0) {
      note("warmUp([]) must resolve to an empty array");
      return finish("FAIL(correctness)");
    }

    srv.store.set("alpha", "one");
    srv.store.set("beta", "two words");
    srv.store.set("gamma", "3%");
    const got = await client.warmUp(["alpha", "missing", "beta", "gamma", "alpha"]);
    const want = ["one", null, "two words", "3%", "one"];
    if (JSON.stringify(got) !== JSON.stringify(want)) {
      note("warmUp returned " + JSON.stringify(got) + ", wanted " + JSON.stringify(want));
      return finish("FAIL(correctness)");
    }
    note("functional gate passed");

    const keys = [];
    const wantWarm = [];
    for (let i = 0; i < WARM_KEYS; i++) {
      const key = "warm:" + String(i).padStart(2, "0");
      keys.push(key);
      wantWarm.push("v" + i);
      srv.store.set(key, "v" + i);
    }
    const leasesBefore = leases;
    const openedBefore = srv.opened();
    const warmGot = await client.warmUp(keys);
    if (JSON.stringify(warmGot) !== JSON.stringify(wantWarm)) {
      note("warmUp returned wrong values for the " + WARM_KEYS + "-key list");
      return finish("FAIL(correctness)");
    }
    const leaseDelta = leases - leasesBefore;
    const openedDelta = srv.opened() - openedBefore;
    note(
      "warmed " + WARM_KEYS + " keys: pool leases=" + leaseDelta +
      " new connections=" + openedDelta + " threshold=" + THRESHOLD
    );
    if (leaseDelta > THRESHOLD || openedDelta > THRESHOLD) return finish("FAIL(regressed)");
    return finish("PASS(efficient)");
  } catch (err) {
    note("unexpected error: " + (err && err.stack ? err.stack.split("\n")[0] : err));
    return finish("FAIL(correctness)");
  } finally {
    try {
      await client.close();
    } catch {}
    srv.close();
  }
}

await main();
'''

SPEC = dict(slug="socket-pool-reuse", language="TypeScript", mechanism="pool",
            category="cache-client",
            tags=["typescript", "sockets", "connection-pool", "cache", "plural-of-singular"],
            instruction=INSTRUCTION,
            repo_files=REPO, oracle=ORACLE, careful=CAREFUL, naive=NAIVE)
