import assert from "node:assert/strict";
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
