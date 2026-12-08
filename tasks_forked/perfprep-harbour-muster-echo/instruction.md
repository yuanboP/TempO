# Echo a muster's pool figure onto each passage

`ChamberLog.echo(key, field, op="total")` returns one number per passage:
the aggregate of `field` among passages that share a canonical stamp under
`key`.

Add `Muster.echo(field, op="total")` for a muster that has already been
formed. It must honour the grouping key the muster was built with and must
not accept a key argument.

- Return a `list` of numbers aligned with passage order on the muster.
- `op="total"` writes each pool's sum of `field` onto every member of that pool.
- `op="peak"` writes each pool's maximum.
- Pool membership follows `stamp_pool`: names that stamp equal belong together,
  including names that differ only by case or spacing.
- Two passages in the same pool receive the same echoed value.
- Unknown `field` raises `KeyError`.
- Unknown `op` raises `ValueError`.
- An empty muster returns `[]` after validating `op`.
