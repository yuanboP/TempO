## Fire a yard ticket

Yard clerks walk over with a burn ticket that is never filed in the
book. Add `Kiln.fire_ticket(source: str, load: StoneLoad) -> DrawSheet`.

`source` is written in the same language as a book entry. The returned
sheet must be identical to filing that ticket under a name and calling
`fire`: same layer masses, poke order, fuel, yield, finish steps, and
residual moisture.

The ticket must not appear in the book afterwards. The book's named
entries stay as they were.

Raise `EmptyTicket` when the ticket names no stone or no layers.
Raise `UnknownStone` when the stone is not in the yard stock.
Raise `MismatchedStone` when the load's kind does not match the ticket.

Repeated calls with the same ticket and equivalent loads must return
equal sheets.

The kiln already fires named burns (`fire`), inspects an unfiled
ticket (`from_ticket`, `preview`), and banks, pokes, or burdens a
named burn. `fire_ticket` is the unfiled counterpart of `fire`.
