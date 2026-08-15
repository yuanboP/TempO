Add bulk import to the search index.

Give `SearchIndex` in `src/index.mjs` a new method `importFeed(feed)`. A feed is a plain object with an `entries` array; each entry is a document in the same shape `add` accepts (`{ id, title?, text }`).

Behaviour:
- If `feed` is not a non-null object, or `feed.entries` is not an array, throw a `TypeError` and leave the index unchanged.
- If any entry fails the validation `add` applies to documents, throw a `TypeError` and leave the index unchanged; no entry from a rejected feed may be added.
- Otherwise add every entry in array order. When two documents share an id -- whether the earlier one was already in the index or appears earlier in the same feed -- the later entry replaces it.
- Return the number of entries in the feed. An empty `entries` array is valid: return 0 and change nothing.
- When `importFeed` returns, `search`, `suggest`, `get`, and `size` must all reflect every entry.
