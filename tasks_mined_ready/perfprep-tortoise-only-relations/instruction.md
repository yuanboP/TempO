Extend `QuerySet.only()` so field selections may traverse model relations with Django-style double-underscore paths, for example `Book.all().only("title", "author__name")`.

The returned root and related model instances must expose the requested fields while preserving the existing incomplete-instance behavior for fields that were not selected. Support selecting only related fields, multiple requested fields on a relation, and paths spanning more than one relation. Argument order must not affect the result. Invalid relation-path segments must raise `FieldError`.

Keep existing `only()` behavior for direct model fields and compatibility with filtering, ordering, and `select_related()`.
