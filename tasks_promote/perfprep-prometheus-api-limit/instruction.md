# Add result limits to metadata API endpoints

Add an optional `limit` query parameter to these Prometheus HTTP API endpoints:

- `GET` and `POST /api/v1/series`
- `GET` and `POST /api/v1/labels`
- `GET /api/v1/label/<label_name>/values`

When provided, `limit` must be a positive integer. Invalid, zero, or negative values must return the endpoint's normal `bad_data` response for an invalid `limit` parameter. When omitted, existing behavior must remain unchanged.

Return at most `limit` entries from each endpoint. Preserve each endpoint's existing result ordering and include a warning containing `results truncated due to limit` when the limit is reached.

