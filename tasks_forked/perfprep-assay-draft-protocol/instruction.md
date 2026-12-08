## Draft protocols

`Bench` can only run a protocol that has been `install`ed under a name. An operator
drafting a new protocol wants to try it against a sample before it earns a name, and
right now the only way is to install it, run it, then uninstall it again.

Add two methods to `Bench`:

- `run_draft(source, sample)` — run the protocol text *source* against *sample* and
  return the same `Result` that `run` returns for an equivalent installed protocol.
- `outline_draft(source)` — return the same tuple of strings that `outline` returns
  for an equivalent installed protocol.

Behaviour:

- A draft never gets a name. `names()` must not change, and `install` remains the
  only way a protocol enters the library.
- Editing the draft text and calling again reflects the edit.
- Malformed or unrunnable draft text raises exactly what compiling it raises today
  (`ScanError`, `ProtocolError`, `UnknownReagent`).
- Drafts must leave `run`, `outline`, `duration`, `channels`, `run_variant` and
  `install` behaving exactly as they do for installed protocols.
