Add BTreeMap-style Entry APIs to LiteMap so callers can manipulate occupied or vacant entries through `LiteMap::entry`.

Expose public `Entry`, `OccupiedEntry`, and `VacantEntry` types from the `litemap` crate root. Provide the following familiar operations:

- `Entry`: `or_insert`, `or_insert_with`, `or_default`, `and_modify`, and `key`
- `OccupiedEntry`: `key`, `get`, `get_mut`, `into_mut`, `insert`, and `remove`
- `VacantEntry`: `key` and `insert`

Match the corresponding `BTreeMap` entry behavior, including closure evaluation and return-value semantics. Support LiteMap's generic mutable store backends rather than only the default `Vec` backend. Add tests covering occupied and vacant behavior and all requested operations.
