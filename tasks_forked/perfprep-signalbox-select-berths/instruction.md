Add a berth selection to the selection module.

`signalbox.selection` can already find the first berth commissioned under a track code,
list what was commissioned before it, and report a berth's description. Add a function

    select_berths(box, codes)

which returns a dict mapping each track code to the description of the berth held under
it.

A code the box does not hold raises `UnknownTrack`. A repeated code contributes one
entry. An empty code list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
