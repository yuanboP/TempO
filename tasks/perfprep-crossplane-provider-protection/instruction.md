Add an opt-in alpha feature named `--enable-provider-deletion-protection` that prevents a `Provider` from being deleted while any managed resources defined by that Provider still exist.

Requirements:
- The feature must be disabled by default and must refuse to start unless usages are enabled.
- For every active `ManagedResourceDefinition` owned through a `ProviderRevision` by a `Provider`, maintain one deterministic, clearly attributable `ClusterUsage` while at least one instance of that managed resource type exists.
- Remove that `ClusterUsage` after the last instance is deleted, and when the managed resource type is deactivated or deleted.
- React to managed-resource create and delete events without waiting for the normal poll interval.
- Expose the CLI flag and helpful validation error text.
- Add focused unit coverage and end-to-end coverage for creation, deletion blocking, cleanup, and feature-flag validation.
