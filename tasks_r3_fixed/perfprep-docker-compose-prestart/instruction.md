# Add `pre_start` lifecycle hooks

Work in `/workspace/compose`.

Add support for the Compose `pre_start` lifecycle hook.

- Execute the hooks in declaration order before the service container starts.
- Run each hook in an ephemeral container.
- Share the target service container's volumes with every hook container.
- Attach every hook container to all networks configured for the service.
- For Docker Engine API 1.44 and newer, attach all configured networks atomically in the hook container's `ContainerCreate` request: issue exactly one `ContainerCreate` and zero `NetworkConnect` calls per hook.
- For Docker Engine API versions older than 1.44, preserve compatibility by attaching the primary network in `ContainerCreate` and attaching each remaining configured network with one `NetworkConnect` call.
- Stop service startup immediately when a hook exits non-zero.
- Preserve compatibility with older Docker Engine API versions.

Keep existing behavior intact, add focused tests where appropriate, and ensure `go test ./pkg/compose` and `make build` succeed.
