# Static-file validators and conditional requests

Enhance static files served through `httplib::Server::set_mount_point` with standard HTTP validators and conditional request behavior.

- Include `ETag` and `Last-Modified` response headers for existing regular static files.
- Honor `If-None-Match`, including `*` and comma-separated values. A match returns `304 Not Modified` with no response body. When both `If-None-Match` and `If-Modified-Since` are present, `If-None-Match` takes precedence.
- Honor valid `If-Modified-Since` HTTP dates. Return `304 Not Modified` when the file has not changed; ignore malformed dates.
- Honor `If-Range` when a request also has a valid `Range`. A matching date permits the partial response. A stale or malformed date, a weak entity-tag, or a nonmatching entity-tag causes the Range to be ignored and the complete file to be returned.
- Preserve normal static-file behavior, including `HEAD`, content type, mounted response headers, and ordinary range requests.

Implement the change in the existing library and keep it portable across the platforms supported by the project.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
