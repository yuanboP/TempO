Add a label tally to the tally module.

`postbag.tally` can already find the first item under a label, list what arrived before
it, and count what arrived under it. Add a function

    tally_labels(bag, labels)

which returns a dict mapping each label, exactly as it was asked for, to how many items
the bag carries under it.

Labels match regardless of case and surrounding or repeated whitespace, the way the rest
of the package matches them. A label the bag carries nothing under raises `NoSuchLabel`.
Two labels that fold to the same canonical form each get their own entry, both with the
same count. An empty label list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
