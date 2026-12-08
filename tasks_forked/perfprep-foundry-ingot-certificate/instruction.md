## Shipment certificate lines

`foundry/certs.py` needs one more piece of paperwork: the per-ingot block that
goes on the certificate we staple to a shipment.

Add `certificate_lines(bench, heat)`. It returns a list of strings, one per
ingot of `heat.ingots`, in the order the ingots sit on the heat.

A line reads:

    <heat number>/<ingot tag> <mould> <dominant element>

`<dominant element>` is the element with the largest share in that ingot's
coupon, ties settled alphabetically -- the same pick `mould_dominants` makes.

When an ingot's coupon carries trace elements above the ceilings for the heat's
grade, the line ends with a space, an exclamation mark, and those element
symbols joined by commas in alphabetical order:

    H-4471/A02 M12 Fe !Cu,S

Rules:

* An ingot whose coupon the assay room has no reading for contributes no line.
* A heat with no ingots gives back an empty list.
* The existing paperwork in `foundry/certs.py` keeps working exactly as it does
  today.
