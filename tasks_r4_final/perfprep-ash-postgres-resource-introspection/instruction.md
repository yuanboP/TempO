Extend `mix ash_postgres.gen.resources` so it can generate useful Ash resources from a broader range of existing PostgreSQL schemas.

Requirements:
- Detect conventional many-to-many join tables and generate `many_to_many` relationships in both directions, while retaining the direct relationships to the join resource.
- Add `--skip-many-to-many` to disable only the synthesized `many_to_many` relationships.
- Support tables that have no primary key. Generated resources must explicitly allow the missing primary key and must not expose unsafe default update or destroy actions.
- Add `--include-views` so PostgreSQL views and materialized views can be generated. View resources must be read-only and must not be managed by migrations; materialized-view indexes should still be available for identities.
- Avoid attribute/relationship naming collisions. In `--yes` mode, choose a deterministic non-conflicting relationship name without prompting.
- Preserve existing behavior for ordinary tables and existing command options.
