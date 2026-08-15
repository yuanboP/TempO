Add a reachability walk to the graph module.

`src/graph.mjs` can already count a module's imports, say whether a module is a
leaf, and list the entry points of a filesystem. Add a function

    reachable(fs, entry)

which returns the sorted list of every module reachable from `entry` by following
imports, including `entry` itself.

Modules import each other freely, including in cycles, and a cycle must not hang the
walk. A specifier that cannot be resolved propagates `Unresolved`. A module that
imports nothing gives a list containing only itself.

Export `reachable` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
