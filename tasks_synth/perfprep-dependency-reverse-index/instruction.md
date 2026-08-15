Add a blast radius to the dependency report.

`depgraph.report` reports on the graph, and `depgraph.impact` can already say which
packages a change to one package affects. Add a function to `depgraph.report`

    blast_radius(graph, names)

which takes a list of changed package names and returns, as a sorted list, every
package affected by a change to any of them -- with the changed packages themselves
left out of the result.

A package is affected when it requires a changed package directly or transitively,
exactly as `impacted_by` decides it for one name. An empty list of names affects
nothing. A cycle must not hang the report. A name the graph has never seen raises
`depgraph.UnknownPackage`.

Keep the existing functions unchanged and the existing test suite passing.
