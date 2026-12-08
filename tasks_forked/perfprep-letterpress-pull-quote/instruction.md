# Pull-quote block

Add `set_pull_quote(shop, job, kicker, body, attribution)` to
`letterpress/jobs.py`.

The function composes a pull-quote for `job` and returns a list of
`Slug` values, in order:

- `kicker` in italic, omitted when `kicker` is empty
- each wrapped line of `body` in roman, using `wrap_copy` at
  `job.measure_pts`
- `attribution` in smallcaps, omitted when `attribution` is empty

Every slug must carry `text`, `style`, `width_pts`, and `measure_pts`
the same way `set_headline` and `set_caption` do. `measure_pts` is the
job measure. `width_pts` is the composed width of that line. An empty
`body` contributes no roman slugs.
