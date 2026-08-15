// Oracle for perfprep-socket-pool-reuse.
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
