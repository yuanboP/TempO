Add an impact report to the dependency graph.

`depgraph.report` already reports how deep a package's requirements go, which
packages require nothing, and whether one package uses another. Add a function

    impacted_by(graph, name)

that returns the names of every package which would be affected by a change to
`name` -- that is, every package that requires it directly or transitively -- as a
sorted list.

The package itself is not included. A package nothing requires gives an empty list.
A cycle must not hang the report. A name the graph has never seen raises
`depgraph.UnknownPackage`.

Keep the existing functions unchanged and the existing test suite passing.
