## Report the placeholder keys a plate names

`Press` can print a plate and measure it, and it can already tell you a plate's
fallbacks and its group kinds.  There is no way to ask which placeholder keys a
plate refers to at all.  The label desk wants that list so the operator screen can
grey out the fields a plate will never use.

Add a method to `Press`:

    Press.slot_report(name) -> list[str]

It returns the placeholder keys the named plate refers to:

  * the key of every `{key}` and `{key|fallback}` slot, and
  * the key each `[when key]` / `[each key]` group is driven by.

Keys inside nested groups count.  Each key appears once, and the list is in
alphabetical order.  A plate with no placeholders gives back `[]`.  An unknown
plate name raises `UnknownPlate`, the way the other `Press` methods do.
