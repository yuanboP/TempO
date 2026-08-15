import { tokenize } from "./tokenizer.mjs";
import { parseQuery } from "./query.mjs";
import { makeSnippet } from "./highlight.mjs";
import { Segment } from "./segment.mjs";

const SNAPSHOT_VERSION = 1;

function normalizeDocument(document) {
  if (document === null || typeof document !== "object") {
    throw new TypeError("document must be an object");
  }
  const { id, title, text } = document;
  if (typeof id !== "string" || id.length === 0) {
    throw new TypeError("document.id must be a non-empty string");
  }
  if (typeof text !== "string") {
    throw new TypeError("document.text must be a string");
  }
  if (title !== undefined && typeof title !== "string") {
    throw new TypeError("document.title must be a string");
  }
  return { id, title: title === undefined ? "" : title, text };
}

export class SearchIndex {
  #segment = new Segment();

  get size() {
    return this.#segment.size;
  }

  add(document) {
    const stored = normalizeDocument(document);
    this.#enter(stored);
    this.#segment.commit();
    return stored.id;
  }

  remove(id) {
    if (!this.#segment.has(id)) return false;
    this.#segment.remove(id);
    this.#segment.commit();
    return true;
  }

  get(id) {
    const stored = this.#segment.stored(id);
    return stored ? { ...stored } : undefined;
  }

  search(query, limit = 10) {
    const { required, excluded } = parseQuery(query);
    if (required.length === 0) return [];
    const banned = new Set();
    for (const term of excluded) {
      for (const posting of this.#segment.postings(term)) banned.add(posting.id);
    }
    const scores = new Map();
    for (const term of required) {
      const weight = this.#segment.weight(term);
      for (const posting of this.#segment.postings(term)) {
        if (banned.has(posting.id)) continue;
        const length = this.#segment.length(posting.id) || 1;
        scores.set(posting.id, (scores.get(posting.id) || 0) + (posting.tf / length) * weight);
      }
    }
    return [...scores.entries()]
      .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))
      .slice(0, limit)
      .map(([id, score]) => {
        const stored = this.#segment.stored(id);
        return { id, score, snippet: makeSnippet(stored.text, required) };
      });
  }

  suggest(prefix, limit = 8) {
    return this.#segment.terms(String(prefix).toLowerCase()).slice(0, limit);
  }

  toSnapshot() {
    return { version: SNAPSHOT_VERSION, documents: this.#segment.allStored() };
  }

  static fromSnapshot(snapshot) {
    if (snapshot === null || typeof snapshot !== "object" || snapshot.version !== SNAPSHOT_VERSION) {
      throw new TypeError("unsupported snapshot");
    }
    if (!Array.isArray(snapshot.documents)) {
      throw new TypeError("snapshot.documents must be an array");
    }
    const index = new SearchIndex();
    for (const document of snapshot.documents) {
      index.#enter(normalizeDocument(document));
    }
    index.#segment.commit();
    return index;
  }

  #enter(stored) {
    if (this.#segment.has(stored.id)) this.#segment.remove(stored.id);
    const tokens = [...tokenize(stored.title), ...tokenize(stored.text)];
    this.#segment.stage(stored.id, tokens, stored);
  }
}

export { tokenize } from "./tokenizer.mjs";
export { parseQuery } from "./query.mjs";
export { makeSnippet } from "./highlight.mjs";
