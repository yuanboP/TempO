import { pathToFileURL } from "node:url";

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
