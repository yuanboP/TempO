Work in the Redis source tree at `/app/redis`.

Add a `CLIENT UNBLOCK <id>` subcommand that lets an operator release a client currently blocked in a blocking command, using the client's numeric ID. Return integer `1` when a blocked client is released and integer `0` when the ID does not identify a currently blocked client. Reject a non-integer ID with Redis's normal integer-argument error. The released client must receive the same reply it would receive if its blocking operation timed out.

Build the server and ensure the existing test suite still passes.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
