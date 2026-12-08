Add a seal to the checks module.

`drayage.checks` can already collect every byte a consignment writes, take a preview of
the first n bytes, and say whether a consignment writes anything. Add a function

    seal(consignment)

which returns the seal of the bytes the consignment writes -- exactly what
`seal_of(payload)` returns for the same run of bytes.

`seal(consignment)` must write the consignment exactly once, so that it also works for
a one-shot consignment. A consignment that writes nothing seals as `seal_of(b"")`.

Keep the existing functions unchanged and the existing test suite passing.
