# sortation

A small library for driving a parcel sortation floor.

* `sortation.masks` compiles destination masks into matchers.
* `sortation.lanes` models one belt lane and the codes it is set up for.
* `sortation.plan` reads a shift configuration into lanes plus an overflow table.
* `sortation.router` walks a plan for each parcel and keeps the tallies.

Run the tests with `python3 -m unittest discover -q`.
