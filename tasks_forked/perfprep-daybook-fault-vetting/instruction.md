Add a batch review to the report module.

`daybook.report` can already list which entries pass their own profile, total the
entries by account, and name the profiles a set of entries uses. Add a function

    review_batch(entries)

which returns a list of `(entry_id, verdict)` pairs, one per entry, in the order the
entries were given. `verdict` is `True` when the entry satisfies its profile, and
the rejection message as a string when it does not.

Every entry is reviewed against the profile it names, and several entries may name
the same profile. An empty list returns an empty list. An entry naming a profile
that does not exist raises `KeyError`.

Keep the existing functions unchanged and the existing test suite passing.
