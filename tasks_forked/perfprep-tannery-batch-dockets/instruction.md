Add a batch docket to the dockets module.

`tannery.dockets` can already say which vat a hide goes to, build one docket line, and
list the hides no vat takes. Add a function

    batch_dockets(yard, hides)

which returns one docket line per hide, in the order given, each exactly what
`docket(yard, hide)` returns for that hide.

Every hide in one call carries the same mark, so they all go to the same vat. A mark no
vat takes raises `NoVat`. An empty hide list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
