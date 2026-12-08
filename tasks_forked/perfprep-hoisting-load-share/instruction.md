## Add a `share` column to the lift manifest

Riggers reading a manifest want to see how much of the whole lift each crate
accounts for, so they can tell which nested assembly dominates the hook.

Extend `render_manifest()` so that every row it returns carries one extra key:

- `share` -- the crate's rolled mass (its own net mass plus everything nested
  inside it) as a percentage of the rolled mass of the plan's root crate,
  rounded to two decimal places.

So the root crate's row reads `100.0`, and a crate holding a quarter of the lift
reads `25.0`. If the plan's root crate has a rolled mass of zero, every row reads
`0.0`.

Leave the existing keys, their values, and the row ordering exactly as they are.
