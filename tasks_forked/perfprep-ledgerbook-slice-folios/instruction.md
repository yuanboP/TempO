Add a folio slice to the slicing module.

`ledgerbook.slicing` can already say where a folio sits, list the folios entered after
one, and take a span between two. Add a function

    slice_folios(ledger, folios)

which returns, for each folio asked for and in the order asked, the position it sits at
in the ledger.

A folio the ledger does not carry raises `UnknownFolio`. A repeated folio contributes a
position each time it is asked for. An empty folio list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
