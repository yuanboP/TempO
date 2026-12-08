# Guest-card mark preview

A visiting cutter leaves a written stretch card (`guest_spec`) that uses the
same shape as the cards already loaded on a `LoftDesk`. The loft needs to know
which panels in a laid-out kit would receive a different **mark** under that
card than they do under one of the desk's standing cards.

Add `preview_guest_card(desk, house_card, guest_spec, panels)` in
`sailloft/ops.py`.

- `desk` is a `LoftDesk`.
- `house_card` is the name of a card already on the desk.
- `guest_spec` is a raw card specification (the same mapping shape used when
  the desk was built).
- `panels` is a list of `Panel` values, in table order.

Return the `tag` of every panel whose `mark` under the house card differs from
its `mark` under `guest_spec`. Keep the original panel order. A mark is the
`"mark"` field of a score mapping (`"prime"`, `"middle"`, or `"cull"`).

Leave the desk's standing cards unchanged: after the call, `desk.card_names()`
and the marks those cards assign must match what they were before the call.

An empty panel list returns an empty list. Panels whose mark does not change
are omitted.
