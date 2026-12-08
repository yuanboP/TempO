## Apply a saved patch list

Studios keep patch lists on paper: two columns of jack labels, read top to
bottom, that recreate a sound on a rack. Re-typing them jack by jack is where
mistakes creep in, so we want the whole list applied in one go, with a record of
every line that did not take.

Add `apply_patch_list(rack, entries)` to `patchbay/routing.py`, together with the
`PatchReport` dataclass it returns.

`entries` is a sequence of `(source_label, sink_label)` pairs. Labels arrive as
they were typed, so they are matched the same way the rest of the package
matches labels: case and surrounding whitespace do not matter.

Return `PatchReport` with two fields:

* `cables` -- a list of `Cable(source, sink)`, one per accepted entry, in entry
  order, with both labels in normalized form.
* `skipped` -- a list of `(position, reason)` pairs for the rejected entries, in
  entry order, where `position` is the entry's zero-based place in `entries`.

Walk the entries in order and reject an entry with the **first** reason below
that applies to it:

1. `"unknown-source"` -- the rack has no jack answering to the source label.
2. `"unknown-sink"` -- the rack has no jack answering to the sink label.
3. `"direction"` -- the source jack is not an output, or the sink jack is not an
   input.
4. `"signal"` -- the two jacks do not carry the same signal type.
5. `"occupied"` -- an entry accepted earlier in the same list already drives that
   sink.

An entry that survives all five is accepted and contributes a cable. A rejected
entry never occupies its sink, so a later entry may still drive it.

An empty `entries` yields empty `cables` and empty `skipped`. The rack itself is
never modified.

The existing test suite must keep passing.
