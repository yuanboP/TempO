# Shared croze on the afternoon wagon

The yard clerk walks the morning wagon and needs every stave lot
whose croze cut also appears on the afternoon wagon.

Add `shared_wagon(morning, afternoon)` to `cooperage/yard.py`.

- `morning` and `afternoon` are lists of `StaveLot`.
- Walk `morning` in the order the lots sit on the wagon.
- Include a morning lot when at least one afternoon lot takes the
  same croze cut as that morning lot.
- Keep morning order. If two morning lots take the same croze cut
  and that cut is on the afternoon wagon, keep both morning lots.
- An empty afternoon list yields an empty result. An empty morning
  list yields an empty result.
- Afternoon lots never appear in the result.
- Do not mutate either input list.
