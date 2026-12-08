# Sample bench

Clerks sometimes need to grade a measured coil against a set of
substitute lay diagrams that are not standing lays on the walk.

## Mounting

`Bench.mount_samples(mapping)` installs a mapping of sample name
(string) to lay diagram (string, same notation as `register_lay`).
A later call replaces the mapping in full. An empty mapping is
valid.

## Grading

`Bench.grade_coil(coil)` returns a dict. Each key is a name from
the currently mounted mapping. Each value is True when the coil's
recorded sequence is accepted by that sample's diagram, and False
otherwise. Acceptance is the same rule used when a standing lay
checks a coil.

If no mapping has been mounted, or the mounted mapping is empty,
`grade_coil` returns `{}`.

Standing lays are unchanged: `register_lay`, `load_catalog`,
`check_coil`, and work-order inspection keep their current
behaviour.
