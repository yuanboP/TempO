You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Work in the Redis source tree at `/app/redis`.

Add a `CLIENT UNBLOCK <id>` subcommand that lets an operator release a client currently blocked in a blocking command, using the client's numeric ID. Return integer `1` when a blocked client is released and integer `0` when the ID does not identify a currently blocked client. Reject a non-integer ID with Redis's normal integer-argument error. The released client must receive the same reply it would receive if its blocking operation timed out.

Build the server and ensure the existing test suite still passes.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.