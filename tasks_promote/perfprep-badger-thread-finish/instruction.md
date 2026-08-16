# Add thread-aware stream callbacks

Extend Badger's `Stream` API with an opt-in thread-aware key conversion path.

Add these public fields to `Stream`:

- `UseKeyToListWithThreadId bool`
- `KeyToListWithThreadId func(key []byte, itr *Iterator, threadId int) (*pb.KVList, error)`
- `FinishThread func(threadId int) (*pb.KVList, error)`

When `UseKeyToListWithThreadId` is false, preserve the existing `KeyToList` behavior. When it is true, invoke `KeyToListWithThreadId` instead, passing the worker's thread ID. Calls associated with the same thread ID must remain serial.

After a thread completes an assigned key range, invoke `FinishThread` for that thread. Include any KVs it returns in the normal stream output and preserve the stream ID for that range. Return an error from `FinishThread` through `Orchestrate`.

Keep existing `Stream` users source-compatible.
