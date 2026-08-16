Add index-aware custom value completion to `clap_complete`'s dynamic completion engine.

Extend the public `ValueCompleter` trait with:

```rust
fn complete_at(
    &self,
    arg_index: usize,
    current: &std::ffi::OsStr,
) -> Vec<CompletionCandidate>
```

The default implementation must preserve compatibility by delegating to `complete`. Add the matching public `ArgValueCompleter::complete_at` forwarding method.

When the dynamic engine requests custom value candidates, call `complete_at` with the zero-based position of the shell value currently being completed within that argument's current occurrence. The index resets for a new occurrence. A `value_delimiter` does not advance the index: delimiter-separated pieces in one shell argument share one index.

Keep the existing `complete` API and existing `ValueCompleter` implementations working unchanged. Add or update focused tests and documentation as appropriate.
