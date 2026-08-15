Add a conflict check to the route linter.

`router.lint` can already report routes registered without a name, names registered
twice, and whether two routes could both match the same path. Add a function

    conflicts(router)

which returns every pair of distinct registered routes that could both match some
path, as a sorted list of `(first_name, second_name)` tuples.

Two routes conflict exactly when `patterns_overlap` says they do, and that is the
predicate to decide it with. Report each pair
once, with the two names in the order the routes were registered, and sort the
resulting list. A route is never in conflict with itself. A router with fewer than
two routes reports nothing.

Keep the existing functions unchanged and the existing test suite passing.
