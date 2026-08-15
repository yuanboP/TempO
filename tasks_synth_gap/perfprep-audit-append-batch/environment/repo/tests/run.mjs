// Behaviour tests for ledgerline.
import { existsSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  AuditLog,
  FileLock,
  rotate,
  absorb,
  byActor,
  byAction,
  between,
  redact,
  redactAll,
} from "../src/index.mjs";

let failed = 0;

function test(name, fn) {
  try {
    fn();
    console.log("ok - " + name);
  } catch (err) {
    failed += 1;
    console.log("not ok - " + name);
    console.log(String(err.stack || err));
  }
}

function eq(got, want, label) {
  if (!Object.is(got, want)) {
    throw new Error((label || "value") + ": got " + JSON.stringify(got) + ", want " + JSON.stringify(want));
  }
}

function throwsType(fn, ctor) {
  try {
    fn();
  } catch (err) {
    if (err instanceof ctor) return;
    throw new Error("threw " + err.constructor.name + ", want " + ctor.name);
  }
  throw new Error("did not throw");
}

const dir = mkdtempSync(join(tmpdir(), "ledgerline-"));

test("record appends a decodable entry", () => {
  const log = new AuditLog(join(dir, "basic.log"));
  log.record({ actor: "alice", action: "login", details: { ip: "10.0.0.5" } });
  const got = log.entries();
  eq(got.length, 1, "count");
  eq(got[0].actor, "alice", "actor");
  eq(got[0].action, "login", "action");
  eq(got[0].details.ip, "10.0.0.5", "detail");
  if (!Number.isFinite(got[0].ts)) throw new Error("ts is not a number");
});

test("entries preserve write order", () => {
  const log = new AuditLog(join(dir, "order.log"));
  for (let i = 0; i < 5; i++) {
    log.record({ actor: "svc", action: "step." + i });
  }
  const actions = log.entries().map((entry) => entry.action);
  eq(actions.join(","), "step.0,step.1,step.2,step.3,step.4", "order");
});

test("record rejects malformed entries", () => {
  const log = new AuditLog(join(dir, "reject.log"));
  throwsType(() => log.record({ actor: "", action: "x" }), TypeError);
  throwsType(() => log.record({ actor: "a" }), TypeError);
  throwsType(() => log.record({ actor: "a", action: "b", details: 3 }), TypeError);
  eq(log.entries().length, 0, "count");
});

test("entries of a missing file is empty", () => {
  const log = new AuditLog(join(dir, "never-written.log"));
  eq(log.entries().length, 0, "count");
});

test("tail returns the last n entries", () => {
  const log = new AuditLog(join(dir, "tail.log"));
  for (let i = 0; i < 6; i++) {
    log.record({ actor: "svc", action: "job." + i });
  }
  const last = log.tail(2).map((entry) => entry.action);
  eq(last.join(","), "job.4,job.5", "tail");
  eq(log.tail(99).length, 6, "tail larger than log");
});

test("record leaves no lock file behind", () => {
  const path = join(dir, "clean.log");
  const log = new AuditLog(path);
  log.record({ actor: "svc", action: "ping" });
  eq(existsSync(path + ".lock"), false, "lock file");
});

test("FileLock acquires and releases", () => {
  const target = join(dir, "raw");
  const lock = new FileLock(target);
  lock.acquire();
  eq(existsSync(target + ".lock"), true, "held");
  lock.release();
  eq(existsSync(target + ".lock"), false, "released");
  lock.release();
  lock.acquire();
  lock.release();
});

test("rotate moves the live file aside", () => {
  const log = new AuditLog(join(dir, "rotate.log"));
  log.record({ actor: "svc", action: "one" });
  log.record({ actor: "svc", action: "two" });
  const segment = join(dir, "rotate.2026-08.log");
  eq(rotate(log, segment), true, "rotated");
  eq(existsSync(log.path), false, "live file gone");
  eq(log.entries().length, 0, "live log empty");
  eq(existsSync(segment), true, "segment exists");
  eq(rotate(log, segment), false, "nothing left to rotate");
});

test("absorb folds a segment back in", () => {
  const log = new AuditLog(join(dir, "absorb.log"));
  log.record({ actor: "amy", action: "old.a", ts: 1000 });
  log.record({ actor: "amy", action: "old.b", ts: 2000 });
  const segment = join(dir, "absorb.seg.log");
  rotate(log, segment);
  log.record({ actor: "bob", action: "fresh" });
  eq(absorb(log, segment), 2, "absorbed count");
  const got = log.entries();
  eq(got.length, 3, "total");
  eq(got[0].action, "fresh", "live entry first");
  eq(got[1].action, "old.a", "segment order kept");
  eq(got[1].ts, 1000, "segment ts kept");
  eq(got[2].action, "old.b", "segment order kept");
});

test("absorb of an empty segment is a no-op", () => {
  const log = new AuditLog(join(dir, "absorb-empty.log"));
  log.record({ actor: "svc", action: "keep" });
  const segment = join(dir, "empty.seg.log");
  writeFileSync(segment, "");
  eq(absorb(log, segment), 0, "absorbed count");
  eq(log.entries().length, 1, "unchanged");
});

test("query filters by actor, action, and time", () => {
  const entries = [
    { ts: 10, actor: "amy", action: "login", details: {} },
    { ts: 20, actor: "bob", action: "login", details: {} },
    { ts: 30, actor: "amy", action: "logout", details: {} },
  ];
  eq(byActor(entries, "amy").length, 2, "byActor");
  eq(byAction(entries, "login").length, 2, "byAction");
  eq(between(entries, 15, 30).length, 1, "between");
});

test("redact masks fields without touching the original", () => {
  const entry = { ts: 10, actor: "amy", action: "login", details: { ip: "10.0.0.5", ua: "curl" } };
  const scrubbed = redact(entry, ["ip"]);
  eq(scrubbed.details.ip, "[redacted]", "masked");
  eq(scrubbed.details.ua, "curl", "untouched field");
  eq(entry.details.ip, "10.0.0.5", "original untouched");
  eq(redactAll([entry, entry], ["ua"]).length, 2, "redactAll");
});

rmSync(dir, { recursive: true, force: true });
if (failed > 0) {
  console.log(failed + " test(s) failed");
  process.exit(1);
}
console.log("all tests passed");
