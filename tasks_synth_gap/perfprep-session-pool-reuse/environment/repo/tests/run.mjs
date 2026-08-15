import assert from "node:assert/strict";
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
