Add a bulk offset report to the script module.

`probekit.script` can already find the register declared under a name, report where
it sits, and say whether it may be written. Add a function

    offsets_of(registers, names)

which returns a dict mapping each name to the offset of the register declared under
it.

A name the set does not declare raises `UnknownRegister`. A repeated name
contributes one entry. An empty name list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
