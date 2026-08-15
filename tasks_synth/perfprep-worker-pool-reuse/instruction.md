Add a thumbnail sheet.

`imgsvc.thumbnails` can already name a thumbnail file, pick the largest size in a
set and check that a raster is square. Add a function

    sheet(service, upload, sizes)

which returns a dict mapping each thumbnail file name, as `name_for` gives it, to
the raster of the upload scaled to that size.

Every size in the input gets an entry, and the raster for a size must equal what
`service.resize(upload, size)` returns for it. A repeated size contributes one
entry. An empty size list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
