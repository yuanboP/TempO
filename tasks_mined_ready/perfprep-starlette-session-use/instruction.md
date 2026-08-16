Update Starlette's session middleware so responses reflect how `request.session` was used.

- Accessing `request.session` must add `Cookie` to the response's `Vary` header.
- A request that never accesses `request.session` must not add `Cookie` to `Vary`.
- Existing session data that is only read must not be written back with `Set-Cookie`.
- When session contents change through the normal dictionary interface, persist the new contents. Clearing a previously non-empty session must expire its cookie.
- `request.session` must remain a dictionary-compatible object, including normal item assignment/deletion and `clear`, `pop`, `setdefault`, and `update` operations.

Preserve the existing `SessionMiddleware` configuration and cookie behavior.
