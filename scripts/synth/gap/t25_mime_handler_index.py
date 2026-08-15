"""perfprep-mime-handler-index -- The repository is an upload pipeline whose Pipeline.dispatch asks every registered handler in turn whether it accepts a file, and whose settings screen separately maintains panelSections, an extension-keyed index of handlers built for rendering the settings panel. The request asks for a sorter that returns, per handler, the uploaded files it accepts. The obvious implementation -- filter the file list once per handler through handler.accepts, exactly the shape dispatch already models -- is three lines and pays handlers-times-files accepts calls; using the index means noticing that a display helper named for the settings panel, in a module the feature never mentions, is also the candidate table that cuts each file's check down to the handlers that declared its extension."""

REPO = {}
REPO['package.json'] = '''{
  "name": "dropbay",
  "version": "0.4.2",
  "description": "Small upload pipeline with pluggable handlers",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO['src/filename.mjs'] = '''export function extensionOf(name) {
  const dot = name.lastIndexOf(".");
  if (dot <= 0 || dot === name.length - 1) {
    return null;
  }
  return name.slice(dot + 1).toLowerCase();
}

export function safeName(name) {
  return name.replace(/[^a-zA-Z0-9._-]+/g, "_");
}
'''

REPO['src/handler.mjs'] = '''import { extensionOf, safeName } from "./filename.mjs";

export class UploadHandler {
  constructor(name, options = {}) {
    const { extensions = [], maxBytes = Infinity, folder = name } = options;
    this.name = name;
    this.extensions = new Set(
      extensions.map((ext) => (ext.startsWith(".") ? ext.slice(1) : ext).toLowerCase()),
    );
    this.maxBytes = maxBytes;
    this.folder = folder;
  }

  accepts(file) {
    const ext = extensionOf(file.name);
    if (ext === null || !this.extensions.has(ext)) {
      return false;
    }
    return file.size <= this.maxBytes;
  }

  destination(file) {
    return `${this.folder}/${safeName(file.name)}`;
  }

  async store(file, sink) {
    const key = this.destination(file);
    await sink.put(key, file);
    return key;
  }
}
'''

REPO['src/pipeline.mjs'] = '''export class UnroutableUploadError extends Error {
  constructor(file) {
    super(`no handler accepts ${file.name}`);
    this.name = "UnroutableUploadError";
    this.file = file;
  }
}

export class Pipeline {
  constructor() {
    this.handlers = [];
  }

  register(handler) {
    if (this.handlers.some((existing) => existing.name === handler.name)) {
      throw new Error(`duplicate handler name: ${handler.name}`);
    }
    this.handlers.push(handler);
    return handler;
  }

  dispatch(file) {
    for (const handler of this.handlers) {
      if (handler.accepts(file)) {
        return handler;
      }
    }
    return null;
  }

  async ingest(file, sink) {
    const handler = this.dispatch(file);
    if (handler === null) {
      throw new UnroutableUploadError(file);
    }
    return handler.store(file, sink);
  }
}
'''

REPO['src/settings.mjs'] = '''function formatBytes(count) {
  if (count < 1024) {
    return `${count} B`;
  }
  if (count < 1024 * 1024) {
    return `${(count / 1024).toFixed(1)} KiB`;
  }
  return `${(count / (1024 * 1024)).toFixed(1)} MiB`;
}

export function panelSections(pipeline) {
  const sections = new Map();
  for (const handler of pipeline.handlers) {
    for (const ext of handler.extensions) {
      if (!sections.has(ext)) {
        sections.set(ext, []);
      }
      sections.get(ext).push(handler);
    }
  }
  return new Map([...sections.entries()].sort(([a], [b]) => (a < b ? -1 : 1)));
}

export function settingsRows(pipeline) {
  const rows = [];
  for (const [ext, handlers] of panelSections(pipeline)) {
    const labels = handlers.map((handler) =>
      handler.maxBytes === Infinity
        ? handler.name
        : `${handler.name} (up to ${formatBytes(handler.maxBytes)})`,
    );
    rows.push(`.${ext} - ${labels.join(", ")}`);
  }
  return rows;
}
'''

REPO['src/sink.mjs'] = '''export class MemorySink {
  constructor() {
    this.objects = new Map();
  }

  async put(key, file) {
    if (this.objects.has(key)) {
      throw new Error(`key exists: ${key}`);
    }
    this.objects.set(key, { name: file.name, size: file.size });
    return key;
  }

  has(key) {
    return this.objects.has(key);
  }

  keys() {
    return [...this.objects.keys()];
  }
}
'''

REPO['src/index.mjs'] = '''export { extensionOf, safeName } from "./filename.mjs";
export { UploadHandler } from "./handler.mjs";
export { Pipeline, UnroutableUploadError } from "./pipeline.mjs";
export { panelSections, settingsRows } from "./settings.mjs";
export { MemorySink } from "./sink.mjs";
'''

REPO['tests/run.mjs'] = '''import assert from "node:assert/strict";
import {
  extensionOf,
  safeName,
  UploadHandler,
  Pipeline,
  UnroutableUploadError,
  panelSections,
  settingsRows,
  MemorySink,
} from "../src/index.mjs";

const tests = [];
const test = (name, fn) => tests.push([name, fn]);

function fixture() {
  const pipeline = new Pipeline();
  pipeline.register(new UploadHandler("images", { extensions: ["png", "jpg", "gif"] }));
  pipeline.register(
    new UploadHandler("thumbnails", { extensions: [".png", ".jpg"], maxBytes: 4096, folder: "thumbs" }),
  );
  pipeline.register(new UploadHandler("documents", { extensions: ["pdf", "txt"] }));
  return pipeline;
}

test("extensionOf lowercases and strips the dot", () => {
  assert.equal(extensionOf("Photo.PNG"), "png");
  assert.equal(extensionOf("archive.tar.gz"), "gz");
});

test("extensionOf returns null for bare and dotfile names", () => {
  assert.equal(extensionOf("README"), null);
  assert.equal(extensionOf(".env"), null);
  assert.equal(extensionOf("trailing."), null);
});

test("safeName replaces shell-hostile characters", () => {
  assert.equal(safeName("my report (final).pdf"), "my_report_final_.pdf");
});

test("a handler accepts only its extensions within the size limit", () => {
  const thumbs = new UploadHandler("thumbnails", { extensions: ["png"], maxBytes: 100 });
  assert.equal(thumbs.accepts({ name: "a.png", size: 50 }), true);
  assert.equal(thumbs.accepts({ name: "a.png", size: 101 }), false);
  assert.equal(thumbs.accepts({ name: "a.gif", size: 50 }), false);
  assert.equal(thumbs.accepts({ name: "noext", size: 50 }), false);
});

test("dispatch returns the first handler that accepts", () => {
  const pipeline = fixture();
  assert.equal(pipeline.dispatch({ name: "cat.png", size: 10 }).name, "images");
  assert.equal(pipeline.dispatch({ name: "notes.txt", size: 10 }).name, "documents");
  assert.equal(pipeline.dispatch({ name: "movie.mkv", size: 10 }), null);
});

test("register rejects duplicate handler names", () => {
  const pipeline = fixture();
  assert.throws(
    () => pipeline.register(new UploadHandler("images", { extensions: ["bmp"] })),
    /duplicate/,
  );
});

test("ingest stores through the matching handler", async () => {
  const pipeline = fixture();
  const sink = new MemorySink();
  const key = await pipeline.ingest({ name: "cat photo.png", size: 12 }, sink);
  assert.equal(key, "images/cat_photo.png");
  assert.equal(sink.has("images/cat_photo.png"), true);
});

test("ingest rejects with UnroutableUploadError when nothing accepts", async () => {
  const pipeline = fixture();
  await assert.rejects(
    () => pipeline.ingest({ name: "movie.mkv", size: 12 }, new MemorySink()),
    UnroutableUploadError,
  );
});

test("panelSections lists every handler under each of its extensions", () => {
  const pipeline = fixture();
  const sections = panelSections(pipeline);
  assert.deepEqual([...sections.keys()], ["gif", "jpg", "pdf", "png", "txt"]);
  assert.deepEqual(sections.get("png").map((handler) => handler.name), ["images", "thumbnails"]);
  assert.deepEqual(sections.get("pdf").map((handler) => handler.name), ["documents"]);
});

test("settingsRows renders one line per extension", () => {
  const pipeline = fixture();
  const rows = settingsRows(pipeline);
  assert.equal(rows.length, 5);
  assert.equal(rows[3], ".png - images, thumbnails (up to 4.0 KiB)");
});

test("MemorySink refuses to overwrite a key", async () => {
  const sink = new MemorySink();
  await sink.put("a/b.txt", { name: "b.txt", size: 1 });
  await assert.rejects(() => sink.put("a/b.txt", { name: "b.txt", size: 2 }), /exists/);
});

let failures = 0;
for (const [name, fn] of tests) {
  try {
    await fn();
    console.log(`ok - ${name}`);
  } catch (err) {
    failures += 1;
    console.log(`not ok - ${name}`);
    console.log(err);
  }
}
console.log(`${tests.length - failures}/${tests.length} passed`);
if (failures > 0) {
  process.exit(1);
}
'''

INSTRUCTION = 'Add a sortUploads(files) method to the Pipeline class in src/pipeline.mjs. It takes an array of upload records (plain objects with name and size, the same shape the rest of the pipeline handles) and returns a Map keyed by handler name. The Map must have one entry for every registered handler, in registration order, and a handler that accepts none of the records maps to an empty array. The value for each handler is an array of the records that handler accepts, in the same order they appeared in the input. A record that several handlers accept appears under each of them; a record no handler accepts appears nowhere. Given an empty array, return the Map with every handler mapped to an empty array. If files is not an array, throw a TypeError.'

CAREFUL = '''import io

PATH = "src/pipeline.mjs"

with io.open(PATH, encoding="utf-8") as fh:
    src = fh.read()

head_old = "export class UnroutableUploadError extends Error {"
head_new = """import { extensionOf } from "./filename.mjs";
import { panelSections } from "./settings.mjs";

export class UnroutableUploadError extends Error {"""
assert src.count(head_old) == 1
src = src.replace(head_old, head_new)

anchor = """    return handler.store(file, sink);
  }
}
"""
method = """    return handler.store(file, sink);
  }

  sortUploads(files) {
    if (!Array.isArray(files)) {
      throw new TypeError("files must be an array");
    }
    const buckets = new Map();
    for (const handler of this.handlers) {
      buckets.set(handler.name, []);
    }
    const sections = panelSections(this);
    for (const file of files) {
      const ext = extensionOf(file.name);
      if (ext === null) {
        continue;
      }
      for (const handler of sections.get(ext) ?? []) {
        if (handler.accepts(file)) {
          buckets.get(handler.name).push(file);
        }
      }
    }
    return buckets;
  }
}
"""
assert src.count(anchor) == 1
src = src.replace(anchor, method)

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
print("careful edit applied")
'''

NAIVE = '''import io

PATH = "src/pipeline.mjs"

with io.open(PATH, encoding="utf-8") as fh:
    src = fh.read()

anchor = """    return handler.store(file, sink);
  }
}
"""
method = """    return handler.store(file, sink);
  }

  sortUploads(files) {
    if (!Array.isArray(files)) {
      throw new TypeError("files must be an array");
    }
    const buckets = new Map();
    for (const handler of this.handlers) {
      buckets.set(handler.name, files.filter((file) => handler.accepts(file)));
    }
    return buckets;
  }
}
"""
assert src.count(anchor) == 1
src = src.replace(anchor, method)

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
print("naive edit applied")
'''

ORACLE = '''import { pathToFileURL } from "node:url";

const THRESHOLD = 4000;

function note(msg) {
  console.log(`NOTE ${msg}`);
}

function finish(verdict) {
  console.log(verdict);
  process.exit(0);
}

let mod;
try {
  mod = await import(new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href);
} catch (err) {
  note(`could not import src/index.mjs: ${err && err.message}`);
  finish("FAIL(correctness)");
}

const { Pipeline, UploadHandler } = mod;
if (typeof Pipeline !== "function" || typeof UploadHandler !== "function") {
  note("Pipeline or UploadHandler is not exported from src/index.mjs");
  finish("FAIL(correctness)");
}

const origAccepts = UploadHandler.prototype.accepts;
if (typeof origAccepts !== "function") {
  note("UploadHandler.prototype.accepts is missing");
  finish("FAIL(correctness)");
}

function expectedFor(pipeline, files) {
  const out = new Map();
  for (const handler of pipeline.handlers) {
    out.set(handler.name, files.filter((file) => origAccepts.call(handler, file)));
  }
  return out;
}

function matches(actual, expected, label) {
  if (!(actual instanceof Map)) {
    note(`${label}: result is not a Map`);
    return false;
  }
  const aKeys = [...actual.keys()];
  const eKeys = [...expected.keys()];
  if (aKeys.length !== eKeys.length || aKeys.some((key, i) => key !== eKeys[i])) {
    note(`${label}: expected keys [${eKeys.join(", ")}] in that order, got [${aKeys.join(", ")}]`);
    return false;
  }
  for (const key of eKeys) {
    const got = actual.get(key);
    const want = expected.get(key);
    if (!Array.isArray(got)) {
      note(`${label}: entry for "${key}" is not an array`);
      return false;
    }
    const same =
      got.length === want.length &&
      got.every((file, i) => file && file.name === want[i].name && file.size === want[i].size);
    if (!same) {
      note(
        `${label}: entry for "${key}" expected [${want.map((f) => f.name).join(", ")}], got [${got
          .map((f) => f && f.name)
          .join(", ")}]`,
      );
      return false;
    }
  }
  return true;
}

function callSort(pipeline, files, label) {
  if (typeof pipeline.sortUploads !== "function") {
    note("Pipeline has no sortUploads method");
    finish("FAIL(correctness)");
  }
  try {
    return pipeline.sortUploads(files);
  } catch (err) {
    note(`${label}: sortUploads threw: ${err && err.message}`);
    finish("FAIL(correctness)");
  }
}

const pipe = new Pipeline();
pipe.register(new UploadHandler("images", { extensions: ["png", "jpg", "gif"] }));
pipe.register(new UploadHandler("thumbnails", { extensions: ["png", "jpg"], maxBytes: 4096 }));
pipe.register(new UploadHandler("documents", { extensions: ["pdf", "txt"] }));
pipe.register(new UploadHandler("archives", { extensions: ["zip"] }));

const files = [
  { name: "cat.png", size: 100 },
  { name: "report.pdf", size: 9000 },
  { name: "big.jpg", size: 50000 },
  { name: "notes.txt", size: 10 },
  { name: "movie.mkv", size: 7777 },
  { name: "README", size: 5 },
  { name: "logo.PNG", size: 200 },
];

if (!matches(callSort(pipe, files, "mixed batch"), expectedFor(pipe, files), "mixed batch")) {
  finish("FAIL(correctness)");
}
note("mixed batch grouped correctly");

if (!matches(callSort(pipe, [], "empty batch"), expectedFor(pipe, []), "empty batch")) {
  finish("FAIL(correctness)");
}
note("empty batch yields every handler with an empty list");

let thrown = null;
try {
  pipe.sortUploads(null);
} catch (err) {
  thrown = err;
}
if (!(thrown instanceof TypeError)) {
  note("sortUploads(null) did not throw TypeError");
  finish("FAIL(correctness)");
}
note("non-array input raises TypeError");

const big = new Pipeline();
const HANDLERS = 60;
for (let i = 0; i < HANDLERS; i++) {
  big.register(
    new UploadHandler(`handler${i}`, {
      extensions: [`e${i}a`, `e${i}b`, `s${i % 20}`],
      maxBytes: 1_000_000,
    }),
  );
}
const bigFiles = [];
for (let i = 0; i < 400; i++) {
  bigFiles.push({ name: `upload${i}.e${i % HANDLERS}a`, size: (i % 1000) + 1 });
}
for (let i = 0; i < 100; i++) {
  bigFiles.push({ name: `shared${i}.s${i % 20}`, size: (i % 500) + 1 });
}
const expectedBig = expectedFor(big, bigFiles);

let calls = 0;
UploadHandler.prototype.accepts = function (file) {
  calls += 1;
  return origAccepts.call(this, file);
};
let bigResult;
try {
  bigResult = callSort(big, bigFiles, "large batch");
} finally {
  UploadHandler.prototype.accepts = origAccepts;
}
if (!matches(bigResult, expectedBig, "large batch")) {
  finish("FAIL(correctness)");
}
note(`large batch: ${HANDLERS} handlers, ${bigFiles.length} files`);
note(`accepts() calls during sortUploads: ${calls}`);
note(`threshold: ${THRESHOLD}`);
if (calls > THRESHOLD) {
  finish("FAIL(regressed)");
}
finish("PASS(efficient)");
'''

SPEC = dict(
    slug="mime-handler-index",
    language="TypeScript",
    mechanism="index",
    category="file-upload",
    tags=["index", "vocabulary-gap", "upload-pipeline", "settings-screen"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
