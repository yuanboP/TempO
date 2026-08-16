Add the Rust gRPC client library in `src/rust/triton-client` for NVIDIA Triton Inference Server.

Implement `src/client.rs` so the crate exposes:

- `ClientOptions`, with builder methods for connection timeout, request timeout, maximum message size, and HTTP/2 keep-alive settings.
- A cloneable `TritonClient` with `connect` and `connect_with_options` constructors.
- Health APIs including `is_server_live`, `is_server_ready`, and `is_model_ready`.
- Metadata and configuration APIs including `server_metadata`, `model_metadata`, and `model_config`.
- Unary and streaming inference APIs, plus the repository, statistics, shared-memory, tracing, and logging APIs represented by the generated Triton protocol.
- Public response value types for server metadata, model metadata, tensor metadata, and repository index entries.

Use the generated protocol types in `src/generated.rs`, the response wrapper and builders in `src/infer.rs`, and the crate error type in `src/error.rs`. Keep the API asynchronous and compatible with the existing crate documentation and example.

The implementation must work against a standard Triton gRPC endpoint and honor all `ClientOptions` settings.
