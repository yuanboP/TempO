Add a function `sack_tickets` to `maltings.jobs`.

The bagging floor issues one paper ticket per sack in a merchant
consignment. Each ticket carries the sack's stencil, the steep-book
fields for the malt inside, and the hand written on the posted slate
for that book.

Signature: `sack_tickets(stencils, book) -> list[dict]`

- `stencils` is a list of strings (the marks painted on each sack).
- `book` is a `SteepBook`.
- Return one dict per stencil, same order, with exactly these keys:
  `stencil`, `mark`, `variety`, `moisture`, `protein`, `wet_hours`,
  `floor_days`, `kiln_curve`, `slate_hand`.
- `mark`, `variety`, `moisture`, and `protein` come from `book.lot`.
- `wet_hours`, `floor_days`, and `kiln_curve` come from `book`.
- `kiln_curve` must be the same tuple of `(hours, celsius)` pairs as
  on the book.
- `slate_hand` is the hand written on the posted slate for that book.
- An empty `stencils` list yields an empty list.
