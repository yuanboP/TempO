Add an `:on_join_through_conflict` option to `many_to_many/3` associations.

The option must:

- accept only `:raise` and `:nothing`;
- default to `:raise`;
- apply the selected conflict behavior whenever Ecto automatically creates a join row, for both string and schema `:join_through` values; and
- raise `ArgumentError` when given any other value.

Document the option alongside the existing `many_to_many/3` options and keep existing behavior unchanged for associations that do not specify it.
