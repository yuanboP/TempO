Add `tag_lots(works, rakes)` in `saltern/rakes.py`.

Given a `SaltWorks` and a sequence of `Rake` values, return a list of
`LotTag` values — one per rake, in the same order.

Each tag must carry:

- `mark`, `variety`, and `stone_weight` from the rake
- `brand` from the works
- `grade` equal to the grade a clean tray would record for that rake
  (the same grade `cut_crystal` would record for a pan with that brine,
  hours, and cut)

An empty sequence yields an empty list. `tag_lots` must not write to the
works salt book. After it returns, `rake_pan`, `cut_crystal`, `bag_sample`,
and `skim_bittern` on the same works must still record the grades they
would have recorded had `tag_lots` not been called.

Export `tag_lots` from the `saltern` package.
