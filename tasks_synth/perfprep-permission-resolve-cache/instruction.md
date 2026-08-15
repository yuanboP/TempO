Add a permission matrix to the audit reports.

`authz.audit` can already report what a role grants directly, which roles nothing
extends, and which role has the most permissions. Add a function

    matrix(graph, actions)

which returns a dict mapping every defined role name to the sorted list of those
`actions` the role has, directly or by inheritance.

Every defined role gets an entry, with an empty list where it has none of the
listed actions. An empty action list gives every role an empty list. The roles may
be given in any order in the result.

Keep the existing functions unchanged and the existing test suite passing.
