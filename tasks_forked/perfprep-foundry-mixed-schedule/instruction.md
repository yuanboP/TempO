## Pour a mixed-grade schedule

`Foundry` can already work a run of moulds that all share one alloy grade
(`pour_run`), but the shift planner does not hand the floor its work that way.
It hands over a single ordered list of mould tickets whose grades are
interleaved, and the floor is expected to work straight down the list.

Add a `pour_schedule` method to `Foundry`.

- `tickets` is any iterable of `MouldTicket`.
- It returns a `list` of `Casting`, one per ticket, in the same order the
  tickets arrived in.
- Grade codes come in whatever case the planner typed them, and a ticket may
  leave its cavity count blank. Both are resolved the way the rest of the floor
  resolves them, and the resolved grade is what appears on the `Casting`.
- Serial numbers continue the shop's existing sequence and every casting is
  appended to `shop.log`, just as the other pour methods do.
- An empty schedule returns an empty list.
- A ticket naming a grade that is not in the alloy book raises
  `alloys.UnknownGrade`.

A schedule is expected to be worked by one shift on one floor, so a `Foundry`
that has poured a schedule should report the schedule's grades from
`charged_grades()`.
