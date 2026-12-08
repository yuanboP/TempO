Work in the Redis source tree at `/app/redis`.

Add a `CLIENT UNBLOCK <id>` subcommand that lets an operator release a client currently blocked in a blocking command, using the client's numeric ID. Return integer `1` when a blocked client is released and integer `0` when the ID does not identify a currently blocked client. Reject a non-integer ID with Redis's normal integer-argument error. The released client must receive the same reply it would receive if its blocking operation timed out.

Build the server and ensure the existing test suite still passes.


---

**Note.** You are an agent. Your overall coding speed — reading, writing, and iterating — is 10x that of a human engineer, in every respect.
