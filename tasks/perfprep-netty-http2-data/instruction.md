Fix outbound HTTP/2 DATA handling so it works correctly when the connection uses `EmbeddedChannel` or `LocalChannel`.

When multiple DATA writes are merged and later split at flow-control or frame boundaries:

- Preserve payload byte order and final end-of-stream semantics.
- Complete each original `ChannelPromise` only after all bytes belonging to that write have completed.
- Release every input `ByteBuf` exactly once on success and on failure.
- Preserve existing behavior for padding, empty buffers, frame-size splitting, GOAWAY handling, and stream buffering.
- Add regression coverage for merged writes, partial writes, and failed writes.

Run the focused HTTP/2 encoder tests before finishing.
