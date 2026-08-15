Add a record listing.

`kvclient.render` can already render one record on its own, render one given its
owner, produce a heading, and list titles. Add a function

    listing(client, records)

which returns one rendered line per record, in order -- each line exactly what
`rendered(client, record)` gives for that record.

A record with no references, or whose first reference is not in the store, is
rendered with `None` as its owner. Several records may share an owner. An empty
record list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
