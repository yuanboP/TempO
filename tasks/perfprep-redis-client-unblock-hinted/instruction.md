Work in the Redis source tree at `/app/redis`.

Add a `CLIENT UNBLOCK <id>` subcommand that lets an operator release a client currently blocked in a blocking command, using the client's numeric ID. Return integer `1` when a blocked client is released and integer `0` when the ID does not identify a currently blocked client. Reject a non-integer ID with Redis's normal integer-argument error. The released client must receive the same reply it would receive if its blocking operation timed out.

Build the server and ensure the existing test suite still passes.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
