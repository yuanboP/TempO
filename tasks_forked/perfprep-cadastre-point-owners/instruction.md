Add a point run to the survey module.

`cadastre.survey` can already visit every region, count them, and find the narrowest.
Add a function

    owners_at(atlas, points)

which returns the owner of the ground under each point, in the order the points were
given.

A point no region holds is reported as `None` and does not stop the run. An empty point
list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
