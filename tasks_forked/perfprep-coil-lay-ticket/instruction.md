# Coil lay tickets

A skipper who orders a coil sometimes wants a written ticket of how
each yarn in that coil will be laid, before the walk starts.

Add a method `Walk.ticket_coil(yarns)` that accepts a sequence of
`Yarn` values and returns a `CoilTicket`.

## Shape

- `CoilTicket` and `TicketLine` already live in `ropewalk.strands`.
- `CoilTicket.entries` is a list of `TicketLine`, one per yarn, in the
  same order as `yarns`.
- Each `TicketLine` has:
  - `yarn` — the given `Yarn`
  - `spec` — the `LaySpec` that yarn matches on this walk's table
  - `note` — the sample-window wording for that yarn
- The sample window already writes that line for a single yarn via
  `desk.line_for(table, yarn)`. A coil ticket's lines must match it:
  same `spec`, same `note` text.
- An empty sequence returns a ticket whose `entries` list is empty.
- If a yarn matches no row on the table, raise `UnlaidYarn`.
