## Twin cores in a log

Re-cuts and thick units mean a log ends up holding cores that read as the same
rock more than once. `distinct_cores` throws the repeats away, but the core shed
wants to *see* them instead, so a technician can pull the boxes and decide
whether a second reading is a genuine repeat unit or a mislabelled re-cut.

Add `twin_groups(cores)` to `stratum/dedupe.py`.

It takes any iterable of `Core` and returns a list of lists:

- Two cores belong in the same group when they read as the same rock.
- A group comes back only if it holds at least two cores. A core that reads
  unlike everything else in the tray is not reported at all.
- Blank cores never join a group and never form one of their own.
- Inside a group, cores are ordered shallowest-first, ties broken by `core_id`.
- The groups themselves are ordered by their own first core, same key.

For a tray holding a sandstone at 1.0 m, a limestone at 2.0 m, a second
sandstone at 3.0 m, a shale at 4.0 m and a second limestone at 7.0 m:

    [[sandstone@1.0, sandstone@3.0], [limestone@2.0, limestone@7.0]]

The existing tests must keep passing.
