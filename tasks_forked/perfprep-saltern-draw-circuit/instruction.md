# Draw a whole circuit of ponds

The receiving desk already draws a single pond against a brine spec
(`draw_pond`). Operators now need to close a circuit: every pond in a
sequence, same spec, one ticket each.

Add `draw_circuit(spec, ponds)` to `saltern/desk.py`.

- Return a list of harvest tickets, one per pond, in the given order.
- Ticket `i` must equal the ticket produced by drawing pond `i` alone
  against the same spec.
- An empty circuit returns an empty list.
- Do not mutate the ponds or the spec.
