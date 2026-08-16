Add a bulk extract to the extract module.

`galvani.extract` can already take the first value on a channel, take it with a
default, and report which channels a frame carries. Add a function

    first_of_each(frame, names)

which returns a dict mapping each name to the first value captured on that channel,
in capture order.

A name the frame does not carry is left out of the result entirely. A repeated name
contributes one entry. An empty name list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
