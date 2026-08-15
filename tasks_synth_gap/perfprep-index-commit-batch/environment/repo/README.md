# minnow

An in-memory text search index with tf-idf ranking, term suggestions, and snapshots.

## Usage

```js
import { SearchIndex } from "./src/index.mjs";

const index = new SearchIndex();
index.add({ id: "a1", title: "Harbor", text: "The harbor lantern flickers." });

for (const hit of index.search("lantern")) {
  console.log(hit.id, hit.score.toFixed(3), hit.snippet);
}

index.suggest("lan"); // ["lantern"]
index.search("harbor -storm"); // "-" excludes a term
```

A snapshot captures every stored document and can rebuild the index later:

```js
const snapshot = index.toSnapshot();
const restored = SearchIndex.fromSnapshot(snapshot);
```

## Tests

    node tests/run.mjs
