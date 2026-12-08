Add a clear plan to the plan module.

`src/plan.mjs` can already say whether a draft's stored copy was blank, diff a draft
against its stored copy, and say whether a draft was touched. Add an exported function

    clearPlan(store)

which returns the ids of the drafts whose stored copy needs clearing: those that are
blank now but were not blank when they were loaded.

The ids come back in the order the drafts were loaded. A store holding nothing gives
an empty array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
