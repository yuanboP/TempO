## Shift notices for a whole manifest

`moorage/notices.py` turns a single registration into a `Notice`. The harbourmaster
now works from the tide's manifest and wants the same answer for every line of it.

Add to `moorage/notices.py`:

```python
def shift_notices(marina, manifest):
    ...
```

`manifest` is a list of `ManifestEntry` (see `moorage/model.py`). Return a list of
`Notice`, one per entry, in manifest order:

- `state="arriving"` with `from_slip=None` when the marina is not holding the
  entry's registration.
- `state="holding"` with `from_slip` set to that slip when the marina holds the
  registration in the very slip the entry assigns.
- `state="shifting"` with `from_slip` set to the current slip when the marina holds
  the registration in some other slip.

`Notice.registration` is the registration exactly as the manifest line spells it.

Skippers write registrations however they like, and a berth answers to any alias the
office has recorded against it, so resolve a manifest line the same way
`berth_notice` already resolves one. An empty manifest gives an empty list.
