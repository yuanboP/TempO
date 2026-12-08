# Add `yarn dedupe`

Implement a new `yarn dedupe` command that deduplicates lockfile resolutions to the highest compatible versions already present in the project.

Requirements:

- Support the `highest` strategy through `-s,--strategy`; it is the default and the only accepted strategy.
- Accept optional package-ident glob patterns and only deduplicate matching packages when patterns are supplied.
- Support `-c,--check`: report possible changes without modifying the lockfile, exit `1` when changes are available, and exit `0` when none are available.
- Support `--json`: emit one JSON record per possible resolution change with `descriptor`, `currentResolution`, and `updatedResolution` string fields.
- Without `--check`, apply the selected resolutions and run the normal install flow so the lockfile and install state are updated.
- Never introduce a version that is not already represented by a locator in the current project, and never downgrade a resolution under the `highest` strategy.
- Extend the public `Resolver` contract with:

  ```ts
  getSatisfying(
    descriptor: Descriptor,
    references: Array<string>,
    opts: ResolveOptions,
  ): Promise<Array<Locator> | null>;
  ```

  It must return known references that satisfy the descriptor as locators, ordered from most preferred to least preferred, or `null` when the resolver cannot determine this statically. Update all bundled resolver implementations so they satisfy the interface.
- Register the command in the standard CLI bundle and keep the implementation compatible with Node.js 12.

Build the CLI with:

```sh
node scripts/run-yarn.js build:cli --no-git-hash
```
