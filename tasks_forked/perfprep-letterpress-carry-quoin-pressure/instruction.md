## Carry quoin pressure across a re-lockup

When a chase is composed again, the pressroom wants the new arrangement to come
back holding the quoin pressures that were already dialled in for the sorts it
shares with the arrangement it replaces.

Add one function to `formeworks/lockup.py`:

```python
carry_pressure(previous, revised)
```

`previous` and `revised` are `Chase` instances.  Return a **new list** of `Sort`
objects -- one for every sort in `revised`, in the order `revised` holds them.

For each sort in `revised`:

* If `previous` holds a sort with the same docket key -- matched by the same key
  folding the rest of the package uses, so `"Head Rule"`, `"head-rule"` and
  `"The Head Rule"` all name the same sort -- the returned sort keeps the
  `key`, `body` and `wear` of the `revised` sort and takes its `pressure` from
  the `previous` one.
* Otherwise the returned sort keeps the `key`, `body` and `wear` of the
  `revised` sort and takes `DEFAULT_PRESSURE` for its `pressure`.

Neither chase is changed by the call: the `Sort` objects inside `previous` and
`revised` keep the values they had.  An empty `revised` gives back an empty
list.
