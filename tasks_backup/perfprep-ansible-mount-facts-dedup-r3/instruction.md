Change the `mount_facts` module to return a flattened mount schema instead of the current nested structure, and update its `RETURN` documentation to match.

The returned facts must have this shape:

- Expose the mounts under `ansible_facts.extended_mounts`, a mapping keyed by mount point (e.g. `/tmp`).
- Each entry is a **flat** dictionary with the keys `device`, `mount`, `fstype`, `options`, `uuid`, and `ansible_context`. Do not nest these fields under an `info` key.
- `ansible_context` is a dictionary with `source` (the path of the source, e.g. the fstab/mtab file, the entry was read from) and `source_data` (the raw source line the entry was parsed from).

Update the module's `RETURN` documentation to describe the new schema: document `extended_mounts` and the `ansible_context` fields, remove the old nested `info` sample, and keep it marked `returned: on success`.
