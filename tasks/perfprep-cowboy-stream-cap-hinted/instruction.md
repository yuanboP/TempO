Allow callers to choose the maximum binary size returned by each streamed request-body read.

Export `cowboy_req:init_stream/5` with the maximum size as its first argument. Keep `cowboy_req:init_stream/4` as a compatibility wrapper that uses a default maximum of 1,000,000 bytes. Cowboy must use that same 1,000,000-byte default when it automatically selects identity or chunked transfer decoding.

Preserve the existing `cowboy_req:stream_body/1` result forms and request-body decoding behavior.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
