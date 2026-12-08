Implement a `ClientBuilder::connector_layer` API for both `reqwest::ClientBuilder` and `reqwest::blocking::ClientBuilder`.

The method must accept arbitrary compatible Tower `Layer` middleware around the connector service. Multiple calls must compose in insertion order: each later layer wraps the stack produced by earlier calls. Existing `connect_timeout` behavior must encompass the complete custom connector-layer stack.

Add public documentation and integration coverage for:

- a no-op identity layer,
- a connector layer that is bounded by `connect_timeout`, and
- a Tower concurrency-limiting layer with multiple simultaneous requests.

Update the crate's Rust-version declaration and dependencies as needed. Preserve all existing client behavior when the new method is not used.
