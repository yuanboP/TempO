## Coil shipping tickets

The mill already inspects a single coil against a lay job. Shipping needs the
same ticket for every coil coming off a job.

Add `coil_tickets(job, coils)` in `hawser/mill.py`.

- `job` is a `LayJob`.
- `coils` is an iterable of `Coil` values, in crate order.
- Return a list of ticket dicts, one per coil, same order.

Each ticket is the dict produced by applying the job's cordage program to that
coil. Keys are `tag`, `length_m`, `diameter_mm`, `lay`, and `break_load_kg`.
`break_load_kg` is the program's rated break load multiplied by the coil's
fill ratio (measured mass divided by the program's nominal mass for that
length).

A coil whose `fiber` does not match the job spec must raise `FiberMismatch`.

An empty `coils` sequence returns an empty list.

Do not change how bobbin charging, tensioner setup, tar soak, or closing
setpoints behave.
