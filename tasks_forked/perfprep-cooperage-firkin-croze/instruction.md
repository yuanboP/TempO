# Firkin croze

The shop already cuts crozes for barrels, hogsheads, and kilderkins. Add
`Cooperage.croze_firkin(cask)` so a firkin can be crozed the same way.

## Behaviour

- `cask` is a `Cask`. If `cask.kind` is not `"firkin"`, raise `ValueError`.
- If `cask.stave_count` is less than 8, raise `ValueError`.
- Return a `Groove` whose fields are:
  - `radius`: `cask.inner_diameter // 2`
  - `depth`: `cask.stave_thickness - 2`, or `1` when that quantity is lower
  - `chime_inset`: `18`
  - `stave_count`: `cask.stave_count`
  - `kerf`: the kerf produced by cutting the cask on a `CrozeJig` whose
    bilge equals `cask.bilge`, after the chime inset and depth above have
    been set on that jig
- A firkin is a house size. The catalogue already lists it next to barrel,
  hogshead, and kilderkin.

Existing methods on `Cooperage` must keep their current behaviour.
