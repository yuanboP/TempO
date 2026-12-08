## Pour certificates

The shipping office wants the certificate that travels inside the crate, next to
the dispatch note that travels on the outside of it.

Add a `pour_certificate(self, shipment)` method to `DocumentDesk` in
`crucible/documents.py`. It returns a list of strings:

1. `"POUR CERTIFICATE {ref}"`
2. `"CONSIGNEE {consignee}"`
3. one line for every entry in `shipment.lines`, in the order the shipment lists
   them, formatted as `"  {mark}  {mass:.3f} kg"` where `mass` is the entry's
   `mass_kg` and `mark` is the ingot mark for that ingot -- the six character
   stamp of the heat the ingot was drawn from, joined to the ingot code.
4. `"TOTAL {n} INGOTS {total:.3f} KG"` where `n` is the number of entries and
   `total` is the sum of their masses.

A shipment may draw ingots from several heats and may list the same heat many
times. Resolve every heat through the desk's foundry: an entry naming a heat the
foundry does not hold must raise `UnknownHeat`, and an entry naming an ingot code
that is not in that heat must raise `UnknownIngot`.

The existing test suite must keep passing.
