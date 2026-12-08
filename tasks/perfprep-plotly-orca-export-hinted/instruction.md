Add a `plotly.io` static image export API.

Implement:

- `plotly.io.to_image(fig, format=None, width=None, height=None, scale=None, validate=True)` returning image bytes.
- `plotly.io.write_image(fig, file, format=None, width=None, height=None, scale=None, validate=True)` writing those bytes to a filesystem path or writable binary file object.

Support PNG, JPEG/JPG, WebP, SVG, PDF, and EPS. When `write_image` receives a path and `format` is omitted, infer the format from the filename extension where possible. Accept Plotly `Figure` objects and compatible dictionaries, honor figure validation when requested, and provide clear configuration or installation errors when the required image-export executable is unavailable.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
