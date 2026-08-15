// Grader for perfprep-audit-append-batch.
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
