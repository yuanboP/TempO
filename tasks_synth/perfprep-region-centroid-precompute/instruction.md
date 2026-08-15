Add a nearest-region query to the atlas.

`Atlas` can already list the regions whose box contains a point and report the span
between two named regions. Add a method

    nearest(point)

that returns the name of the region whose centre is closest to `point`, using the
straight-line distance between the point and the region's centre.

The centre of a region is the average of its polygon's vertices. When two regions
are equally close, return the one added first. An atlas with no regions returns
`None`.

Keep the existing methods unchanged and the existing test suite passing.
