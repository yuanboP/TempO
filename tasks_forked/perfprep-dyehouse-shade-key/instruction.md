# Carry the shade key on every planned lot

Every record that `dyehouse.planning.plan_lot` returns describes vessels, dosing and
stages. The shop floor also has to write the *shade key* on the ticket that travels
with the cloth, and right now the planner does not put one there.

Add a `"shade_key"` entry to the record returned by `plan_lot`.

Its value is the key that `dyehouse.calibration.shade_key` produces for **the lot's
own calibration** — the calibration of the lot's recipe with that lot's `tint_offset`
applied, exactly as `dyehouse.calibration.retint` applies it. So:

- two lots on the same recipe with different tint offsets get different shade keys;
- two lots on the same recipe with the same tint offset get the same shade key;
- the key `plan_lot` reports for a lot matches the one
  `dyehouse.inspection.preview_lot` already reports for that same lot.

`plan_run` should surface the new entry too, since it returns `plan_lot` records
unchanged.

Everything already present in the record must stay exactly as it is, and the existing
test suite must keep passing.
