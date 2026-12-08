# Route sheet for a walking round

Readers still work off paper. Before a round goes out, the office wants the
sheet the reader carries printed from `tapline`, so the reader can tick lines
off in the order they actually walk them.

Add `route_sheet(link, route_id)` to `tapline/routes.py`.

It returns a `list` of `dict`, one entry per stop on the route, in visiting
order. Each entry has exactly these keys:

- `"stop"` -- the position on the round, counting from `1`
- `"meter"` -- the meter id
- `"address"` -- the meter's address as held in the register
- `"reading"` -- the meter's current index, or `None`
- `"status"` -- one of `"ok"`, `"check"`, `"missed"`, `"retired"`

Rules for the last two keys:

- A stop whose meter is marked retired has `"reading"` of `None` and
  `"status"` of `"retired"`. Retired meters are not on the air any more, so
  do not expect an answer from one.
- Otherwise, if the meter answers, `"reading"` is the index it reported.
  `"status"` is `"check"` when that index is above the meter's ceiling --
  the same judgement `tapline.alerts` already makes -- and `"ok"` when it
  is not.
- If a live meter does not answer, `"reading"` is `None` and `"status"` is
  `"missed"`. A silent meter must not stop the rest of the sheet from being
  produced.

An unknown `route_id` should raise `UnknownRoute`, as the other route helpers
in the module already do.
