Work in `/workspace/symfony`.

Add an opt-in CSRF protection mode for selected token IDs. For those IDs, validation must combine same-origin request metadata (`Origin` or `Referer`) with a browser-supplied token carried in a token-specific cookie and, when configured, a same-named request header. The mode must remain usable when sessions are disabled or expired.

Integrate the feature with Symfony Forms and FrameworkBundle:

- expose FrameworkBundle configuration for the selected stateless token IDs, header checking mode, and cookie name;
- allow the configured form CSRF token ID to become the default for forms;
- add the browser controller attribute to generated CSRF hidden fields;
- decorate the existing CSRF token manager so unlisted token IDs continue to use the existing manager;
- clear submitted one-use token cookies on the response;
- support the secure `__Host-` cookie prefix on HTTPS;
- reject invalid origins, malformed or mismatched token evidence, and invalid cookie names.

Keep existing public behavior compatible for token IDs not selected for this mode. Add or update tests in the relevant Security CSRF, Form CSRF, and FrameworkBundle configuration areas.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
