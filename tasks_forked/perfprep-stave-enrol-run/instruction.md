Add a run enroller to the roster module.

`src/roster.mjs` can already enrol a single pairing, read the positions of a list of
pairings, and list the sets they touch. Add an exported function

    enrolRun(ledger, pairings, policy)

which enrols a whole run of pairings under a conflict policy and returns the keys that
landed, in the order they were given.

`policy` defaults to `"raise"`. Under `"raise"`, a pairing that clashes -- with a pairing
the ledger already carries, or with an earlier pairing of this same run -- throws
`Clash`, and in that case the run must leave the ledger exactly as it was. Under
`"nothing"`, a clashing pairing is passed over and the rest still land. Any other policy
throws `BadPolicy`, and it throws even for an empty run. An empty run returns an empty
array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
