Add multi-frame decoding to the registry.

`Registry` can already resolve a tag to its codec and list the registered tags. Add
a method

    decodeAll(frames)

which takes an array of encoded frames -- each an object with `tag` and `body` --
and returns the decoded values in the same order.

Each value must be what the codec registered for that frame's tag returns from its
own `decode`, so `registry.decodeAll(frames)` round-trips whatever an encoder
produced. A frame whose tag has no registered codec makes the call throw
`UnknownTag`. An empty frame list returns an empty array.

Keep the existing methods unchanged and the existing tests passing.
