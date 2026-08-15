Add a reachability walk to the graph module.

`src/graph.mjs` can already resolve a module's direct dependencies, count its
imports, say whether it is a leaf, and list a filesystem's entry points. Add a
function

    reachable(fs, entry)

which returns the sorted list of every module reachable from `entry` by following
imports, including `entry` itself.

A module's dependencies are what `directDeps` resolves for it. Modules import each
other freely, including in cycles, and a cycle must not hang the walk. A specifier
that cannot be resolved propagates `Unresolved`. A module that imports nothing gives
a list containing only itself.

Export `reachable` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
