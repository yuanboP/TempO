## Carry a redistribution plan through to the ledger

`alevin/redistribution.py` works out *which* stock should move: `plan_redistribution`
returns a `RedistributionPlan` of `Move` records. Nothing in the package carries a plan
through to the stock ledger, so site staff read the plan off a printout and key the
movements in by hand.

Add to `alevin/redistribution.py`:

    apply_redistribution(ledger, facility, plan, operator)

It records every move in `plan` and returns a `RedistributionReport` with:

- `.moves` -- the plan's moves, in plan order
- `.receipts` -- the registry receipt for each move, at the same index as its move in `.moves`
- `.net` -- a `{tank code: change in population}` mapping covering every tank the plan touches

Each move is written into the journal book of the destination tank's hall, the way the rest
of the package books its movements, and is attributed to `operator`.

After a successful call the facility reflects the plan: each source tank has lost its
outgoing stock, each destination tank has gained it, and a destination tank that held no
cohort takes the cohort of the stock that arrived.

A plan is refused as a whole. Raise `ValueError` if it names a tank the facility does not
have, if a move carries a count of zero or less, if a move's source and destination are the
same tank, if the moves would take more out of a tank than it holds, or if `operator` is
empty. When a plan is refused nothing is recorded and no tank population changes.

An empty plan is accepted and reports nothing.
