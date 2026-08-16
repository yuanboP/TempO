# Fix componentized async boundary navigation

Work in `/app/svelte`.

Fix the Svelte client runtime so componentized `<svelte:boundary>` wrappers behave correctly during rapid navigation between unresolved async queries.

When a boundary's content is still pending and state changes start a newer query, the runtime must:

- keep exactly one pending snippet in the DOM;
- ignore completion of obsolete queries;
- resolve only the currently active query; and
- keep pending effects scoped to their own boundary.

Add or update focused runtime coverage for the regression. Do not change the public API.
