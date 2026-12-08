# Add `CLIENT UNBLOCK`

Add a `CLIENT UNBLOCK <id>` subcommand that lets an operator release a client currently blocked in a blocking command, using the client's numeric ID.

- Return integer `1` when a blocked client is released.
- Return integer `0` when the ID does not name a currently blocked client.
- Reject a non-integer ID with the normal integer-argument error.
- The released client must receive the same response it would receive when its blocking operation times out.

Build and test the implementation in the prepared Redis source tree.
