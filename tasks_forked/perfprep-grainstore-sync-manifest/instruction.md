Add a full manifest to the manifest module.

`grainstore.manifest` can already take a reading for one bin, build one manifest
line, and say whether a bin is dry enough to ship. Add a function

    manifest_lines(silo)

which returns one line per bin the silo holds, in the order the bins were admitted,
each exactly what `entry(silo, bin_id)` returns for that bin.

A silo holding nothing gives an empty list.

Keep the existing functions unchanged and the existing test suite passing.
