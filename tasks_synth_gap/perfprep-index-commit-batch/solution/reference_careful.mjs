#!/usr/bin/env node
import fs from "node:fs";

const path = "src/index.mjs";
const source = fs.readFileSync(path, "utf8");
const anchor = "\n  remove(id) {";
if (!source.includes(anchor)) {
  throw new Error("anchor not found in " + path);
}

const method = `
  importFeed(feed) {
    if (feed === null || typeof feed !== "object" || !Array.isArray(feed.entries)) {
      throw new TypeError("feed.entries must be an array");
    }
    const documents = feed.entries.map((entry) => normalizeDocument(entry));
    for (const document of documents) {
      this.#enter(document);
    }
    this.#segment.commit();
    return documents.length;
  }
`;

fs.writeFileSync(path, source.replace(anchor, "\n" + method + anchor));
console.log("applied careful importFeed");
