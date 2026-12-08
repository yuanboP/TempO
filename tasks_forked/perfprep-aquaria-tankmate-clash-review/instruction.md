## Tank-mate clash review

`review_plan` already reports group sizes, floor space, temperature windows and
bioload. It should also report species that cannot be housed together.

Two species in a plan **clash** when their trait signatures match one of these
rules. A rule matches in either direction -- it does not matter which of the two
species carries which trait.

| one species carries | the other carries | code |
| --- | --- | --- |
| `fin-nipper` | `long-finned` | `nipping` |
| `boisterous` | `slow-mover` | `harassment` |
| `boisterous` | `invertebrate` | `predation` |
| `fin-nipper` | `invertebrate` | `predation` |
| `hard-water` | `soft-water` | `chemistry` |

Every unordered pair of entries in the plan is considered. For each pair that
matches, add a `Finding` with:

* `code` -- the string `"clash"`
* `subject` -- the two **canonical** species ids joined with `"+"`, in ascending
  order (so `"betta-splendens+puntigrus-tetrazona"`, never the reverse)
* `detail` -- the rule code from the table above

A pair matching several rules yields one finding per rule code. As with the
existing checks, the findings come back through `review_plan`, folded into the
same sorted, de-duplicated tuple; plans that match nothing are unaffected and
still report `ok()`.

The four checks already in place must keep behaving exactly as they do now.
