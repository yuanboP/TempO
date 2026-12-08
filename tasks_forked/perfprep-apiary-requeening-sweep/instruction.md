## Record a requeening sweep

Beekeepers walk a yard in autumn and decide which colonies go into winter
behind a new queen. Right now that decision is made on paper and never reaches
the yard journal.

Add `record_requeening_sweep` to `apiary/inspections.py`:

```python
record_requeening_sweep(journal, hives, inspector, season, note="")
```

* `hives` is any iterable of `Hive` objects -- an `Apiary`, a yard slice, a
  plain list.
* A hive is due a new queen when `hive.needs_requeening()` is true.
* Every hive that is due a new queen gets its own line in the journal, of kind
  `"requeen"`, carrying the inspector, the season and the note.
* Hives that are not due are skipped entirely -- no line at all.
* The function returns the list of `hive_id` values that were written, in the
  order the hives were given.
* When the sweep finishes, every line it wrote has reached the district
  registry and nothing is left waiting in the journal.
* A sweep over hives where none are due writes nothing and returns `[]`.

The existing tests must keep passing.
