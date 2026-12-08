## Soak plan

Field staff walk the greenhouse with a handset and punch in one-off soaks:
"give B12 twelve minutes, give the shade head six". Right now those go on a
clipboard. Give `verdigris/schedule.py` a `soak_plan(manifold, requests)` so the
controller can take them directly.

`requests` is a sequence of `(tag, minutes)` pairs.

Tags come off a handset, so they are written loosely -- `" b-12 "`, `"B12"` and
`"b12"` all name the same emitter -- and staff often type an emitter's alias
instead of its tag.

Return a dict with two keys:

- `"rows"` -- one entry per request that names a real emitter, in the order the
  requests were given. Each entry is a dict with:
  - `"tag"`: the emitter's own tag, not whatever the request wrote
  - `"zone"`: the emitter's zone
  - `"minutes"`: the minutes asked for
  - `"litres"`: what that emitter puts out over those minutes at the manifold's
    inlet pressure, from `pressure.litres`
- `"unresolved"` -- the request tags that name no emitter, spelled exactly as
  they were written, in the order they were given

Two requests naming the same emitter each get their own row.
