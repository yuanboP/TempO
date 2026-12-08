Add `project_card(yard, card)` in `tidegate/slack.py`.

A tide card is a sequence of slacks. Each slack maps paddle marks
to an integer notch opening. A mark is the paint on a paddle
(`Paddle.scribe`) or the paddle's key (`Paddle.key`).

`project_card` returns a list with one dictionary per slack, in the
same order as `card.slacks`. Each dictionary keeps the notch values
but keys them by the name of the culvert that paddle is bound to.

When two marks in the same slack resolve to the same culvert, the
later mark's notch value is the one that remains. A mark that matches
no paddle in the yard raises `KeyError`. An empty card returns an
empty list. Do not change commissioning, keeper operations, or how
paddles are listed.
