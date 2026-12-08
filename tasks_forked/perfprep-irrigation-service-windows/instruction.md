# Service windows on the reconcile output

`IrrigationController.reconcile()` returns one line per bench zone, shaped like:

```
bed-00 manifold=A duty=40
```

Operators walking the bench with that printout have no way to tell which zones
are coming up for a valve service, so they cross-reference the console by hand.

Please extend each reconcile line with the zone's valve service window, appended
after the duty field:

```
bed-00 manifold=A duty=40 service=212-221
```

The two numbers are the first and last day of the window, separated by a hyphen.
The window for a valve must be the same window the operator console already
reports for that valve (`greenhouse.console.inspect` renders it in its
`service=` field), so a zone's line and the console agree day for day.

`digest()` and `due_list()` keep their current output. Nothing else about the
reconcile line changes: the zone name, manifold and duty fields stay exactly as
they are, and the ordering of the lines is unchanged.
