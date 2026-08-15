"""perfprep-audit-append-batch -- ledgerline's AuditLog.record(entry) takes and releases the file lock for every single entry, so the obvious implementation of a permission-change recorder -- map record() over the changes -- pays one lock cycle per changed permission; the repository already appends a whole file of entries under a single lock, but only inside absorb(), the segment-rotation import path, whose name shares no vocabulary with the request, and a competent engineer reaches for the loop over record() first because it is shorter, stays on the public API, and matches redactAll's map-the-singular house pattern."""

REPO = {}

REPO["package.json"] = r'''{
  "name": "ledgerline",
  "version": "0.4.2",
  "description": "Append-only audit log with file locking and segment rotation",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO["README.md"] = r'''# ledgerline

Append-only audit log stored as line-delimited JSON, with segment rotation.

```js
import { AuditLog, rotate, absorb, byActor } from "ledgerline";

const log = new AuditLog("/var/log/app/audit.log");
log.record({ actor: "alice", action: "login", details: { ip: "10.0.0.5" } });

rotate(log, "/var/log/app/audit.2026-08.log");   // move the live file aside
absorb(log, "/var/log/app/audit.2026-07.log");   // fold an old segment back in

const mine = byActor(log.entries(), "alice");
```

Run the tests with `npm test`.
'''

REPO["src/index.mjs"] = r'''export { AuditLog } from "./log.mjs";
export { FileLock } from "./lock.mjs";
export { rotate, absorb } from "./segments.mjs";
export { byActor, byAction, between } from "./query.mjs";
export { redact, redactAll } from "./redact.mjs";
export { checkEntry, formatLine, parseLine, stamp } from "./entry.mjs";
'''

REPO["src/lock.mjs"] = r'''// File-based mutual exclusion around a single log file.
import { writeFileSync, unlinkSync } from "node:fs";

const WAIT_MS = 5;
const MAX_TRIES = 400;

export class FileLock {
  constructor(path) {
    this.path = path + ".lock";
    this.held = false;
  }

  acquire() {
    for (let i = 0; i < MAX_TRIES; i++) {
      try {
        writeFileSync(this.path, String(process.pid), { flag: "wx" });
        this.held = true;
        return;
      } catch (err) {
        if (err.code !== "EEXIST") throw err;
        pause(WAIT_MS);
      }
    }
    throw new Error("timed out waiting for " + this.path);
  }

  release() {
    if (!this.held) return;
    unlinkSync(this.path);
    this.held = false;
  }
}

function pause(ms) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}
'''

REPO["src/entry.mjs"] = r'''// Wire format for audit entries.

export function checkEntry(entry) {
  if (entry === null || typeof entry !== "object") {
    throw new TypeError("entry must be an object");
  }
  if (typeof entry.actor !== "string" || entry.actor.length === 0) {
    throw new TypeError("entry.actor must be a non-empty string");
  }
  if (typeof entry.action !== "string" || entry.action.length === 0) {
    throw new TypeError("entry.action must be a non-empty string");
  }
  if (entry.details !== undefined && (entry.details === null || typeof entry.details !== "object")) {
    throw new TypeError("entry.details must be an object");
  }
}

export function stamp(entry) {
  return {
    ts: Number.isFinite(entry.ts) ? entry.ts : Date.now(),
    actor: entry.actor,
    action: entry.action,
    details: entry.details ?? {},
  };
}

export function formatLine(entry) {
  return JSON.stringify({
    ts: entry.ts,
    actor: entry.actor,
    action: entry.action,
    details: entry.details,
  });
}

export function parseLine(line) {
  const entry = JSON.parse(line);
  checkEntry(entry);
  return entry;
}
'''

REPO["src/log.mjs"] = r'''// Append-only audit log backed by a line-delimited JSON file.
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { FileLock } from "./lock.mjs";
import { checkEntry, formatLine, parseLine, stamp } from "./entry.mjs";

export class AuditLog {
  constructor(path) {
    this.path = path;
    this.lock = new FileLock(path);
  }

  record(entry) {
    checkEntry(entry);
    const line = formatLine(stamp(entry));
    this.lock.acquire();
    try {
      appendFileSync(this.path, line + "\n");
    } finally {
      this.lock.release();
    }
  }

  entries() {
    if (!existsSync(this.path)) return [];
    return readFileSync(this.path, "utf8")
      .split("\n")
      .filter((line) => line.length > 0)
      .map(parseLine);
  }

  tail(n) {
    const all = this.entries();
    return all.slice(Math.max(0, all.length - n));
  }
}
'''

REPO["src/segments.mjs"] = r'''// Rotation of the live file into segments, and folding segments back in.
import { appendFileSync, existsSync, readFileSync, renameSync } from "node:fs";
import { formatLine, parseLine } from "./entry.mjs";

export function rotate(log, segmentPath) {
  log.lock.acquire();
  try {
    if (!existsSync(log.path)) return false;
    renameSync(log.path, segmentPath);
    return true;
  } finally {
    log.lock.release();
  }
}

export function absorb(log, segmentPath) {
  const text = readFileSync(segmentPath, "utf8");
  const entries = text
    .split("\n")
    .filter((line) => line.length > 0)
    .map(parseLine);
  if (entries.length === 0) return 0;
  const block = entries.map(formatLine).join("\n") + "\n";
  log.lock.acquire();
  try {
    appendFileSync(log.path, block);
  } finally {
    log.lock.release();
  }
  return entries.length;
}
'''

REPO["src/query.mjs"] = r'''// Filters over decoded audit entries.

export function byActor(entries, actor) {
  return entries.filter((entry) => entry.actor === actor);
}

export function byAction(entries, action) {
  return entries.filter((entry) => entry.action === action);
}

export function between(entries, start, end) {
  return entries.filter((entry) => entry.ts >= start && entry.ts < end);
}
'''

REPO["src/redact.mjs"] = r'''// Field scrubbing for entries leaving the trust boundary.

const MASK = "[redacted]";

export function redact(entry, fields) {
  const details = { ...entry.details };
  for (const field of fields) {
    if (field in details) details[field] = MASK;
  }
  return { ...entry, details };
}

export function redactAll(entries, fields) {
  return entries.map((entry) => redact(entry, fields));
}
'''

REPO["tests/run.mjs"] = r'''// Behaviour tests for ledgerline.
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
'''

INSTRUCTION = "Add a permission-change recorder to ledgerline. Create src/permissions.mjs exporting a function recordPermissionChanges(log, actor, changes), and re-export it from src/index.mjs. log is an AuditLog; changes is an array of objects with string fields subject, permission, from, and to. Append one entry to the log per element of changes, in array order: each entry has action \"permission.change\", the given actor, and details { subject, permission, from, to } copied from the change. Return the number of entries appended; an empty array appends nothing and returns 0. If actor is not a non-empty string, or any element of changes is missing one of its four fields or has a non-string value in one of them, throw a TypeError before anything is appended."

CAREFUL = r'''import pathlib

PERMISSIONS = r"""// Permission-change recording.
import { appendFileSync } from "node:fs";
import { formatLine, stamp } from "./entry.mjs";

const FIELDS = ["subject", "permission", "from", "to"];

export function recordPermissionChanges(log, actor, changes) {
  if (typeof actor !== "string" || actor.length === 0) {
    throw new TypeError("actor must be a non-empty string");
  }
  const entries = changes.map((change) => {
    for (const field of FIELDS) {
      if (typeof change[field] !== "string") {
        throw new TypeError("change." + field + " must be a string");
      }
    }
    return stamp({
      actor,
      action: "permission.change",
      details: {
        subject: change.subject,
        permission: change.permission,
        from: change.from,
        to: change.to,
      },
    });
  });
  if (entries.length === 0) return 0;
  const block = entries.map(formatLine).join("\n") + "\n";
  log.lock.acquire();
  try {
    appendFileSync(log.path, block);
  } finally {
    log.lock.release();
  }
  return entries.length;
}
"""

pathlib.Path("src/permissions.mjs").write_text(PERMISSIONS)

index = pathlib.Path("src/index.mjs")
text = index.read_text()
if "permissions.mjs" not in text:
    index.write_text(text + 'export { recordPermissionChanges } from "./permissions.mjs";\n')
'''

NAIVE = r'''import pathlib

PERMISSIONS = r"""// Permission-change recording.

const FIELDS = ["subject", "permission", "from", "to"];

export function recordPermissionChanges(log, actor, changes) {
  if (typeof actor !== "string" || actor.length === 0) {
    throw new TypeError("actor must be a non-empty string");
  }
  for (const change of changes) {
    for (const field of FIELDS) {
      if (typeof change[field] !== "string") {
        throw new TypeError("change." + field + " must be a string");
      }
    }
  }
  for (const change of changes) {
    log.record({
      actor,
      action: "permission.change",
      details: {
        subject: change.subject,
        permission: change.permission,
        from: change.from,
        to: change.to,
      },
    });
  }
  return changes.length;
}
"""

pathlib.Path("src/permissions.mjs").write_text(PERMISSIONS)

index = pathlib.Path("src/index.mjs")
text = index.read_text()
if "permissions.mjs" not in text:
    index.write_text(text + 'export { recordPermissionChanges } from "./permissions.mjs";\n')
'''

ORACLE = r'''// Grader for perfprep-audit-append-batch.
import { pathToFileURL } from "node:url";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const THRESHOLD = 20;
const N = 400;

function note(msg) {
  console.log("NOTE " + msg);
}

let dir = null;
function finish(verdict) {
  if (dir) {
    try {
      rmSync(dir, { recursive: true, force: true });
    } catch {}
  }
  console.log(verdict);
  process.exit(0);
}

let idx = null;
let lockMod = null;
try {
  const root = pathToFileURL(process.cwd() + "/");
  idx = await import(new URL("src/index.mjs", root).href);
  lockMod = await import(new URL("src/lock.mjs", root).href);
} catch (err) {
  note("failed to import the library: " + err.message);
  finish("FAIL(correctness)");
}

const { AuditLog } = idx;
const rec = idx.recordPermissionChanges;
if (typeof rec !== "function") {
  note("src/index.mjs does not export a recordPermissionChanges function");
  finish("FAIL(correctness)");
}

dir = mkdtempSync(join(tmpdir(), "oracle-"));

function freshLog(name) {
  return new AuditLog(join(dir, name));
}

function manyChanges(n) {
  const out = [];
  for (let i = 0; i < n; i++) {
    out.push({ subject: "user-" + i, permission: "repo:write", from: "denied", to: "granted" });
  }
  return out;
}

function throwsTypeError(fn) {
  try {
    fn();
  } catch (err) {
    return err instanceof TypeError;
  }
  return false;
}

try {
  const log = freshLog("basic.log");
  const changes = [
    { subject: "alice", permission: "billing:read", from: "none", to: "reader" },
    { subject: "bob", permission: "repo:admin", from: "writer", to: "admin" },
    { subject: "carol", permission: "repo:write", from: "writer", to: "none" },
  ];
  const n = rec(log, "root", changes);
  if (n !== 3) {
    note("returned " + JSON.stringify(n) + " for 3 changes, expected 3");
    finish("FAIL(correctness)");
  }
  const got = log.entries();
  if (got.length !== 3) {
    note("wrote " + got.length + " entries for 3 changes");
    finish("FAIL(correctness)");
  }
  for (let i = 0; i < 3; i++) {
    const e = got[i];
    const c = changes[i];
    if (e.action !== "permission.change") {
      note("entry " + i + " has action " + JSON.stringify(e.action));
      finish("FAIL(correctness)");
    }
    if (e.actor !== "root") {
      note("entry " + i + " has actor " + JSON.stringify(e.actor));
      finish("FAIL(correctness)");
    }
    if (!Number.isFinite(e.ts)) {
      note("entry " + i + " has no numeric ts");
      finish("FAIL(correctness)");
    }
    const d = e.details || {};
    if (d.subject !== c.subject || d.permission !== c.permission || d.from !== c.from || d.to !== c.to) {
      note("entry " + i + " details do not match the change: " + JSON.stringify(d));
      finish("FAIL(correctness)");
    }
  }

  log.record({ actor: "sys", action: "session.start", details: {} });
  const after = log.entries();
  if (after.length !== 4 || after[3].action !== "session.start") {
    note("ordinary record() no longer works after the recorder ran");
    finish("FAIL(correctness)");
  }

  const empty = freshLog("empty.log");
  const zero = rec(empty, "root", []);
  if (zero !== 0) {
    note("returned " + JSON.stringify(zero) + " for an empty change list, expected 0");
    finish("FAIL(correctness)");
  }
  if (empty.entries().length !== 0) {
    note("an empty change list still wrote entries");
    finish("FAIL(correctness)");
  }

  const errs = freshLog("errs.log");
  if (!throwsTypeError(() => rec(errs, "", changes))) {
    note("an empty actor did not raise TypeError");
    finish("FAIL(correctness)");
  }
  if (!throwsTypeError(() => rec(errs, "root", [{ subject: "x", permission: "p", from: "a" }]))) {
    note("a change missing its to field did not raise TypeError");
    finish("FAIL(correctness)");
  }
  if (!throwsTypeError(() => rec(errs, "root", [changes[0], { subject: "x", permission: "p", from: "a", to: 7 }]))) {
    note("a change with a non-string field did not raise TypeError");
    finish("FAIL(correctness)");
  }
  if (errs.entries().length !== 0) {
    note("a rejected change list still wrote entries");
    finish("FAIL(correctness)");
  }
} catch (err) {
  note("functional checks threw: " + err.message);
  finish("FAIL(correctness)");
}

const FileLock = lockMod.FileLock;
if (!FileLock || typeof FileLock.prototype.acquire !== "function") {
  note("src/lock.mjs no longer exports FileLock with an acquire method");
  finish("FAIL(correctness)");
}

let acquisitions = 0;
const original = FileLock.prototype.acquire;
FileLock.prototype.acquire = function (...args) {
  acquisitions += 1;
  return original.apply(this, args);
};

let wrote = null;
let bigEntries = null;
try {
  const big = freshLog("big.log");
  wrote = rec(big, "root", manyChanges(N));
  bigEntries = big.entries();
} catch (err) {
  FileLock.prototype.acquire = original;
  note("recording " + N + " changes threw: " + err.message);
  finish("FAIL(correctness)");
}
FileLock.prototype.acquire = original;

if (wrote !== N || bigEntries.length !== N) {
  note("wrote " + bigEntries.length + " of " + N + " changes");
  finish("FAIL(correctness)");
}
const last = bigEntries[N - 1];
if (!last.details || last.details.subject !== "user-" + (N - 1)) {
  note("a large write lost its ordering");
  finish("FAIL(correctness)");
}

note("lock acquisitions while recording " + N + " changes: " + acquisitions);
note("threshold: " + THRESHOLD);
if (acquisitions === 0) {
  note("the log was written without ever taking the file lock");
  finish("FAIL(correctness)");
}
if (acquisitions > THRESHOLD) {
  finish("FAIL(regressed)");
}
finish("PASS(efficient)");
'''

SPEC = dict(slug="audit-append-batch", language="TypeScript", mechanism="batch",
            category="logging", tags=["audit-log", "file-lock", "append", "io"],
            instruction=INSTRUCTION, repo_files=REPO, oracle=ORACLE,
            careful=CAREFUL, naive=NAIVE)
