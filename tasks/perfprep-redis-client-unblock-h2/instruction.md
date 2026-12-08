Work in the Redis source tree at `/app/redis`.

Add a `CLIENT UNBLOCK <id>` subcommand that lets an operator release a client currently blocked in a blocking command, using the client's numeric ID. Return integer `1` when a blocked client is released and integer `0` when the ID does not identify a currently blocked client. Reject a non-integer ID with Redis's normal integer-argument error. The released client must receive the same reply it would receive if its blocking operation timed out.

Build the server and ensure the existing test suite still passes.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
