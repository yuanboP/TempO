// Behavioural tests for cachette.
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
