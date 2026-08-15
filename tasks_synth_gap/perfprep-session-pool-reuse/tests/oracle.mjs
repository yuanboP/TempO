import { pathToFileURL } from "node:url";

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
