# Cure a run of hop pockets

Add a function `cure_pockets(pockets, floor_id)` to `oasting/samples.py`.

The oast records green hops as `Pocket` values (`oasting.types`). Each
pocket carries a `label`, a `variety`, incoming `moisture`, and `green_kg`.
A kiln floor is named by a string `floor_id`, the same identifier already
used by `finish_floor` and `dry_sample`.

`cure_pockets` accepts a sequence of pockets and a floor id. It dries every
pocket on that floor and returns a list of `Reading` values, one per
pocket, in the same order the pockets were given.

Each `Reading` has `label`, `variety`, `moisture`, and `dry_kg`. For a
given pocket the reading must match what `Kiln.draw` returns for that
pocket after the floor is lit:

- `label` and `variety` copied from the pocket
- `moisture` settled to the variety's target when incoming moisture is
  above the target, otherwise left at the incoming value
- `dry_kg` the dry mass that belongs with that moisture

An empty sequence returns an empty list. Pockets in a single call may mix
varieties. Two pockets that share a variety still produce two readings.

Leave the existing functions in the package unchanged.
