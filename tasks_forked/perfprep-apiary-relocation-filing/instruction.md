## Lodge hive relocations with the registry

Hives get moved between yards during the season. A move is a registry event like
an inspection, a treatment or a harvest, and it has to end up on the register
with a receipt against it. Right now nothing lodges relocations at all -- the
only thing we do with one is print the hauler's manifest.

Add one function to `apiary/filing.py`:

```python
def file_relocations(gateway, relocations):
    ...
```

Behaviour:

- A relocation whose `receipt` is already set has been lodged before. It is not
  sent to the registry again and it does not appear in the result.
- Every other relocation is sent to the registry as the record that
  `apiary.records.relocation_record` builds for it, and relocations reach the
  registry in the order they appear in `relocations`.
- When the registry answers, each relocation's `receipt` attribute is set to the
  `reference` of the receipt that came back for that relocation.
- The function returns a `dict` mapping the `ref` of each relocation it lodged to
  that same `reference`, in the order they were lodged.
- If there is nothing to lodge, it returns an empty dict.

`apiary/manifest.py` already prints the receipt once one is present, so a lodged
relocation's manifest should show its reference instead of `not lodged`.
