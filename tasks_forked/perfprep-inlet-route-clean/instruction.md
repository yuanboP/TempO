# Pull a ward route of catch basins

Add `inletvac.report.pull_route(inlets, operator, truck, tank_litres=2500)`.

The yard tablet submits every inlet on a ward list for one operator
and truck. The function must:

- accept `inlets` as a list of `Inlet` values, including an empty list
- return a list of `CleanRecord` in the same order as `inlets`
- stamp every record with the given `operator` and `truck`
- set `asset_id`, `debris_kg`, and `vacuum_kpa` to the values a
  close-out ticket already carries for that basin
- return `[]` when `inlets` is empty
- use `tank_litres` as the truck tank size (default 2500)

Leave `clean_one`, `reclean`, `clean_pair`, `clean_inlet`,
`complaint_total`, the roster, and `VacuumCircuit` as they are.

`route_total` and `by_ward` already consume lists of `CleanRecord`;
rows from `pull_route` must work with those helpers.
