"use strict";

const net = require("net");
const path = require("path");

const CONCURRENCY = 12;
const EFFICIENT_LIMIT = 2;
const INNER_TIMEOUT_MS = 120000;

let finalVerdict = "FAIL(correctness)";
const notes = [];
const metrics = [];

function fail(message) {
  throw new Error(message);
}

function withTimeout(promise, label, timeoutMs = 10000) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`${label} timed out`)), timeoutMs);
    promise.then(
      (value) => {
        clearTimeout(timer);
        resolve(value);
      },
      (error) => {
        clearTimeout(timer);
        reject(error);
      }
    );
  });
}

function encode(value) {
  if (value instanceof Error) return `-${value.message}\r\n`;
  if (Array.isArray(value)) return `*${value.length}\r\n${value.map(encode).join("")}`;
  if (typeof value === "number") return `:${value}\r\n`;
  if (value === null || value === undefined) return "$-1\r\n";
  const text = String(value);
  return `$${Buffer.byteLength(text)}\r\n${text}\r\n`;
}

function parseCommands(state, chunk) {
  state.buffer = Buffer.concat([state.buffer, chunk]);
  const commands = [];
  let offset = 0;

  while (offset < state.buffer.length) {
    const start = offset;
    if (state.buffer[offset] !== 42) break;
    const arrayEnd = state.buffer.indexOf("\r\n", offset);
    if (arrayEnd < 0) break;
    const count = Number(state.buffer.slice(offset + 1, arrayEnd).toString());
    offset = arrayEnd + 2;
    const command = [];
    let complete = true;
    for (let index = 0; index < count; index += 1) {
      if (offset >= state.buffer.length || state.buffer[offset] !== 36) {
        complete = false;
        break;
      }
      const lengthEnd = state.buffer.indexOf("\r\n", offset);
      if (lengthEnd < 0) {
        complete = false;
        break;
      }
      const length = Number(state.buffer.slice(offset + 1, lengthEnd).toString());
      const dataStart = lengthEnd + 2;
      const dataEnd = dataStart + length;
      if (dataEnd + 2 > state.buffer.length) {
        complete = false;
        break;
      }
      command.push(state.buffer.slice(dataStart, dataEnd).toString().toLowerCase());
      offset = dataEnd + 2;
    }
    if (!complete) {
      offset = start;
      break;
    }
    commands.push(command);
  }

  state.buffer = state.buffer.slice(offset);
  return commands;
}

class RespServer {
  constructor(handler) {
    this.handler = handler;
    this.sockets = new Set();
    this.server = net.createServer((socket) => {
      const state = { buffer: Buffer.alloc(0) };
      this.sockets.add(socket);
      socket.on("close", () => this.sockets.delete(socket));
      socket.on("data", (chunk) => {
        for (const command of parseCommands(state, chunk)) {
          Promise.resolve(this.handler(command, socket)).then((reply) => {
            if (reply !== RespServer.HOLD && !socket.destroyed) socket.write(encode(reply));
          });
        }
      });
    });
  }

  async listen() {
    await new Promise((resolve, reject) => {
      this.server.once("error", reject);
      this.server.listen(0, "127.0.0.1", resolve);
    });
    return this.server.address().port;
  }

  async close() {
    for (const socket of this.sockets) socket.destroy();
    await new Promise((resolve) => this.server.close(resolve));
  }
}
RespServer.HOLD = Symbol("hold");

async function runCounterControl(Redis, mode) {
  let count = 0;
  const server = new RespServer((command) => {
    if (command[0] === "cluster" && command[1] === "slots") {
      count += 1;
      return [];
    }
    return "OK";
  });
  const port = await server.listen();
  const client = new Redis(port, "127.0.0.1", {
    lazyConnect: true,
    enableReadyCheck: false,
    maxRetriesPerRequest: 1,
  });
  try {
    await client.connect();
    if (mode === "naive") {
      await Promise.all(Array.from({ length: CONCURRENCY }, () => client.cluster("slots")));
    } else {
      const shared = client.cluster("slots");
      await Promise.all(Array.from({ length: CONCURRENCY }, () => shared));
    }
  } finally {
    client.disconnect();
    await server.close();
  }
  return count;
}

async function functionalCase(Cluster, interval) {
  let slotsRequests = 0;
  const server = new RespServer((command) => {
    if (command[0] === "cluster" && command[1] === "slots") {
      slotsRequests += 1;
      return [[0, 16383, ["127.0.0.1", server.port]]];
    }
    if (command[0] === "get") return "functional-ok";
    return "OK";
  });
  server.port = await server.listen();

  const originalSetTimeout = global.setTimeout;
  const intervalSchedules = [];
  global.setTimeout = function interceptedSetTimeout(callback, delay, ...args) {
    if (delay === interval) {
      intervalSchedules.push(delay);
      return { unref() {}, ref() {} };
    }
    return originalSetTimeout(callback, delay, ...args);
  };

  const cluster = new Cluster([{ host: "127.0.0.1", port: server.port }], {
    lazyConnect: true,
    slotsRefreshInterval: interval,
    enableReadyCheck: false,
    clusterRetryStrategy: null,
    redisOptions: { connectTimeout: 2000 },
  });
  try {
    await withTimeout(cluster.connect(), "functional connect");
    const value = await withTimeout(cluster.get("functional-key"), "functional GET");
    if (value !== "functional-ok") fail(`unexpected GET result for interval ${interval}`);
    await new Promise((resolve) => setImmediate(resolve));
    if (interval < 0 && intervalSchedules.length !== 0) {
      fail(`negative slotsRefreshInterval ${interval} scheduled a timer`);
    }
    if (interval >= 0 && intervalSchedules.length !== 1) {
      fail(`non-negative slotsRefreshInterval ${interval} scheduled ${intervalSchedules.length} timers`);
    }
    if (slotsRequests !== 1) fail(`expected one initial slots request, observed ${slotsRequests}`);
  } finally {
    global.setTimeout = originalSetTimeout;
    cluster.disconnect();
    await server.close();
  }
}

async function metricCase(Cluster) {
  let slotsRequests = 0;
  let initialComplete = false;
  let movedReplies = 0;
  const heldMovedReplies = [];
  const pendingReplies = [];
  const seenKeys = new Set();
  let retriedCommands = 0;
  let flushScheduled = false;
  let finalized = false;

  function scheduleReplyFlush() {
    if (flushScheduled) return;
    flushScheduled = true;
    setImmediate(() => {
      setImmediate(() => {
        finalized = true;
        const sockets = new Map();
        for (const held of pendingReplies.splice(0)) {
          const replies = sockets.get(held.socket) || [];
          replies.push(encode(held.reply));
          sockets.set(held.socket, replies);
        }
        for (const [target, replies] of sockets) {
          if (!target.destroyed) target.write(replies.join(""));
        }
      });
    });
  }

  const server = new RespServer((command, socket) => {
    if (command[0] === "cluster" && command[1] === "slots") {
      slotsRequests += 1;
      const table = [[0, 16383, ["127.0.0.1", server.port]]];
      if (!initialComplete) {
        initialComplete = true;
        return table;
      }
      if (finalized) return table;
      pendingReplies.push({ socket, reply: table });
      return RespServer.HOLD;
    }
    if (command[0] === "get") {
      const key = command[1];
      if (!seenKeys.has(key)) {
        seenKeys.add(key);
        movedReplies += 1;
        heldMovedReplies.push({
          socket,
          reply: new Error(`MOVED 0 127.0.0.1:${server.port}`),
        });
        if (movedReplies === CONCURRENCY) {
          const sockets = new Map();
          for (const held of heldMovedReplies.splice(0)) {
            const replies = sockets.get(held.socket) || [];
            replies.push(encode(held.reply));
            sockets.set(held.socket, replies);
          }
          for (const [target, replies] of sockets) {
            if (!target.destroyed) target.write(replies.join(""));
          }
        }
        return RespServer.HOLD;
      }
      retriedCommands += 1;
      pendingReplies.push({ socket, reply: `value:${key}` });
      if (retriedCommands === CONCURRENCY) scheduleReplyFlush();
      return RespServer.HOLD;
    }
    return "OK";
  });
  server.port = await server.listen();

  const cluster = new Cluster([{ host: "127.0.0.1", port: server.port }], {
    lazyConnect: true,
    slotsRefreshInterval: -1,
    enableReadyCheck: false,
    clusterRetryStrategy: null,
    redisOptions: { connectTimeout: 2000 },
  });
  try {
    await withTimeout(cluster.connect(), "cluster ready");
    const baseline = slotsRequests;
    const keys = Array.from({ length: CONCURRENCY }, (_, index) => `metric-key-${index}`);
    const values = await withTimeout(
      Promise.all(keys.map((key) => cluster.get(key))),
      "concurrent public commands",
      20000
    );
    values.forEach((value, index) => {
      if (value !== `value:${keys[index]}`) fail(`command ${index} returned the wrong value`);
    });
    if (movedReplies !== CONCURRENCY) fail(`expected ${CONCURRENCY} MOVED replies, observed ${movedReplies}`);
    for (let turn = 0; turn < 50; turn += 1) {
      await new Promise((resolve) => setImmediate(resolve));
    }
    return slotsRequests - baseline;
  } finally {
    cluster.disconnect();
    await server.close();
  }
}

async function main() {
  const repoDir = path.resolve(process.argv[2] || process.cwd());
  const packageEntry = path.join(repoDir, "built", "index.js");
  let library;
  try {
    library = require(packageEntry);
  } catch (error) {
    fail(`cannot load built package: ${error.message}`);
  }
  const Redis = library.default || library;
  const Cluster = library.Cluster || Redis.Cluster;
  if (typeof Redis !== "function" || typeof Cluster !== "function") {
    fail("built package does not expose Redis and Cluster constructors");
  }

  const naiveControl = await runCounterControl(Redis, "naive");
  const carefulControl = await runCounterControl(Redis, "careful");
  metrics.push(`control_naive=${naiveControl}`);
  metrics.push(`control_careful=${carefulControl}`);
  if (naiveControl !== CONCURRENCY || carefulControl !== 1) {
    fail(`counter control failed: naive=${naiveControl}, careful=${carefulControl}`);
  }

  await functionalCase(Cluster, -1);
  await functionalCase(Cluster, -100);
  await functionalCase(Cluster, 60000);
  metrics.push("functional_interval_cases=3/3");

  const candidateMetric = await metricCase(Cluster);
  metrics.push(`candidate_refresh_sequences=${candidateMetric}`);
  metrics.push(`efficient_limit=${EFFICIENT_LIMIT}`);
  finalVerdict = candidateMetric > EFFICIENT_LIMIT ? "FAIL(regressed)" : "PASS(efficient)";
}

let finished = false;
function finish() {
  if (finished) return;
  finished = true;
  clearTimeout(hardStop);
  for (const metric of metrics) console.log(`metric=${metric}`);
  for (const note of notes) console.log(`note=${note}`);
  console.log(finalVerdict);
  process.exitCode = 0;
}

const hardStop = setTimeout(() => {
  notes.push(`oracle exceeded ${INNER_TIMEOUT_MS}ms inner limit`);
  finish();
}, INNER_TIMEOUT_MS);

main()
  .catch((error) => {
    finalVerdict = "FAIL(correctness)";
    notes.push(error && error.stack ? error.stack.replace(/\s+/g, " ") : String(error));
  })
  .then(finish);
