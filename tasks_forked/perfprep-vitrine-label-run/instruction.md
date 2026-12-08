Add a label run to the labels module.

`vitrine.labels` can already give the name on a piece's label, format one label, and
build the label for a single piece. Add a function

    label_run(store, pieces)

which returns the wall label for every piece of a run, in the order the pieces were
given, each exactly what `label_for(store, piece)` returns for that piece.

A piece whose maker the store does not hold is labelled the same way `label_for`
labels it. An empty run returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
