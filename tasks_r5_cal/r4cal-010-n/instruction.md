Add client-specific traffic counters to the NATS server monitoring output.

The `/varz` JSON response and the exported `Varz` type must expose these cumulative fields:

- `in_client_msgs`: messages received from client connections
- `in_client_bytes`: payload bytes received from client connections
- `out_client_msgs`: messages delivered to client connections
- `out_client_bytes`: payload bytes delivered to client connections

Count only ordinary client connections. Traffic received from or sent to routes, gateways, leaf nodes, and internal subscriptions must not contribute to these fields. The counters must remain cumulative for the lifetime of the server, including after a client disconnects. Preserve the existing meanings of `in_msgs`, `in_bytes`, `out_msgs`, and `out_bytes`.

Implement the feature in the repository at `/app` and keep the existing test suite building.
