Add a bulk locator to the locate module.

`herbarium.locate` can already find the first taxon accessioned under a name, list what
was accessioned before it, and report its sheet. Add a function

    locate_taxa(flora, names)

which returns a dict mapping each name to the sheet the taxon carried under it is
mounted on.

A name the flora does not carry raises `UnknownTaxon`. A repeated name contributes one
entry. An empty name list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
