Add a draw simulation to capacity planning.

`balancer.plan` can already report a backend's share, which backend is busiest, and
where one draw lands. Add a function

    simulate(backends, draws)

which returns a dict mapping each backend name to how many of `draws` land on it.

Every backend gets an entry, with zero where nothing lands on it. A draw lands where
`landing(backends, draw)` says it does. An empty draw list gives every backend zero.
With no backends at all the result is an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
