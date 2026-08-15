export class Segment {
  #docs = new Map();
  #index = new Map();
  #lengths = new Map();
  #weights = new Map();
  #lexicon = [];
  #committedCount = 0;

  get size() {
    return this.#committedCount;
  }

  has(id) {
    return this.#docs.has(id);
  }

  stage(id, tokens, stored) {
    this.#docs.set(id, { tokens, stored });
  }

  remove(id) {
    this.#docs.delete(id);
  }

  stored(id) {
    const entry = this.#docs.get(id);
    return entry ? entry.stored : undefined;
  }

  allStored() {
    return [...this.#docs.values()].map((entry) => ({ ...entry.stored }));
  }

  commit() {
    const index = new Map();
    const lengths = new Map();
    for (const [id, entry] of this.#docs) {
      lengths.set(id, entry.tokens.length);
      const counts = new Map();
      for (const token of entry.tokens) {
        counts.set(token, (counts.get(token) || 0) + 1);
      }
      for (const [term, tf] of counts) {
        let postings = index.get(term);
        if (!postings) {
          postings = [];
          index.set(term, postings);
        }
        postings.push({ id, tf });
      }
    }
    const weights = new Map();
    const total = this.#docs.size;
    for (const [term, postings] of index) {
      postings.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
      weights.set(term, Math.log(1 + total / postings.length));
    }
    this.#index = index;
    this.#lengths = lengths;
    this.#weights = weights;
    this.#lexicon = [...index.keys()].sort();
    this.#committedCount = total;
  }

  postings(term) {
    return this.#index.get(term) || [];
  }

  weight(term) {
    return this.#weights.get(term) || 0;
  }

  length(id) {
    return this.#lengths.get(id) || 0;
  }

  terms(prefix) {
    if (!prefix) return [...this.#lexicon];
    const out = [];
    for (const term of this.#lexicon) {
      if (term.startsWith(prefix)) out.push(term);
      else if (out.length > 0) break;
    }
    return out;
  }
}
