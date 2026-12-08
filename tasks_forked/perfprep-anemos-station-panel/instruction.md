Add a panel to the dashboard module.

`anemos.dashboard` can already fetch the samples behind one gauge, summarise a run of
samples, and build a single tile. Add a function

    panel(link, names)

which returns a dict mapping each named gauge to its tile -- exactly what
`tile(link, name)` returns for that gauge.

A gauge the network does not report is left out of the panel entirely. A repeated name
contributes one entry. An empty name list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
