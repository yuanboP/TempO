# Add `pre_start` lifecycle hooks

Work in `/workspace/compose`.

Add support for the Compose `pre_start` lifecycle hook.

- Execute the hooks in declaration order before the service container starts.
- Run each hook in an ephemeral container.
- Share the target service container's volumes with every hook container.
- Attach every hook container to all networks configured for the service.
- Stop service startup immediately when a hook exits non-zero.
- Preserve compatibility with older Docker Engine API versions.

Keep existing behavior intact, add focused tests where appropriate, and ensure `go test ./pkg/compose` and `make build` succeed.
