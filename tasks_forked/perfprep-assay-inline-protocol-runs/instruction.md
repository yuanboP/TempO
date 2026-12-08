## Ad-hoc protocol runs over a set of samples

`assaylab.batch` handles the library case well: `run_named` takes a protocol that the
lab has stored under a name and runs it over a set of samples. Bench staff also paste
protocol text straight into the console for one-off work, and for that text the module
only offers `run_inline_one`, which takes a single sample.

Add `run_inline(source, samples)` to `assaylab/batch.py`.

- `source` is protocol text in the usual line form; it is not in any library.
- `samples` is a sequence of `Sample`.
- Return a list of `Verdict`, one per sample, in the order the samples were given.
- An empty `samples` gives `[]`.
- A sample that lacks a channel the protocol requires raises `MissingChannel`, the
  same way the named runs do.
- Protocol text that cannot be built raises `ProtocolError`.

The verdicts must match what the same protocol produces when it is added to a
`ProtocolLibrary` and run through `run_named`. The existing tests must keep passing.
