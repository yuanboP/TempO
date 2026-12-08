## Plan a firing from a program that is not on the shelf

`KilnController` plans firings from the names in its `ProgramLibrary`. Studio
staff also want to fire a program they have just typed out -- a test tile, a
one-off repair firing, a variation someone is trying before it earns a name --
without putting it on the shelf first.

Add a method to `kilnworks/controller.py`:

```python
KilnController.plan_inline(source: str) -> Plan
```

### Behaviour

- `plan_inline(source)` returns the same `Plan` that `plan(name)` would return
  had `source` been registered under `name`: same steps, same sampled curve,
  same digest, same peak, same hold minutes, same energy figure.
- The program is not put on the shelf. `library.names()`, `len(library)` and
  `library.for_ware(...)` are unchanged afterwards, and the text stays
  unreachable by name.
- Calling it again with the same text returns an equal `Plan`; calling it with
  different text returns a different one.
- Sources the notation does not accept raise `ProgramError`, exactly as they do
  when a shelved program is planned.
- `repeat` blocks, `soak`, comments, trailing comments and blank lines behave
  for an inline source exactly as they do for a shelved one.
- Two controllers built over different libraries agree on the plan for the same
  inline text.

Everything already in the package keeps working unchanged; the existing test
suite must still pass.
