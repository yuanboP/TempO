Add request-time Kubernetes resource filtering to the main metrics HTTP endpoint.

The endpoint must accept two optional query parameters:

- `resources`: return metrics only for the named Kubernetes resource types.
- `exclude_resources`: omit metrics for the named Kubernetes resource types.

Each parameter may be supplied more than once, and each value may contain a comma-separated list. Trim surrounding whitespace and ignore empty comma-separated entries. If `resources` is absent, all enabled resources are initially included. If `resources` is present but contains no non-empty names, no resources are included. Apply `exclude_resources` after `resources`; exclusions take precedence. Unknown names simply match no enabled resource.

Preserve the existing response status, content negotiation, OpenMetrics behavior, and optional gzip handling.
