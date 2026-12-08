## Preview pattern source that has no name yet

The editor grew a scratch pane. A designer types pattern source straight into it and
drags the result around the hoop; nothing is registered in a `PatternLibrary` while
they are working, because the design does not have a name until they save it.

Add a method to `StitchStudio` in `stitchcraft/studio.py`:

```python
preview_source(self, source, placement=Placement()) -> Preview
```

Behaviour:

- `source` is pattern source text in the same dialect a `PatternLibrary` stores.
- The returned `Preview` must be indistinguishable from the one
  `StitchStudio.preview` returns for a pattern registered under a name with that
  exact source and previewed at the same `Placement` — same `bounds`, same
  `stitches`, same `threads`, same `digest`.
- `placement` behaves exactly as it does for `preview`, including `mirror`.
- The scratch pane hands the studio one source at many placements as the designer
  drags it, and hands it a changed source every time they edit a line; both a new
  placement and an edited source must be reflected in the next `Preview`.
- Source that cannot be read must raise `PatternError`, the same exception the rest
  of the package raises for bad source.

The existing tests must keep passing, and `preview`, `stitch_count`, `thread_order`,
`travel`, `hoop_report` and `export` must keep working unchanged for named patterns.
