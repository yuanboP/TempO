Add a supported mounted-content mode for `Collapse` and `Accordion`.

Expose a `keepMountedMode` prop with the public values `'activity'` and `'display-none'` on `Collapse`, `Accordion`, and `Accordion.Panel`.

When `keepMounted={true}` and `keepMountedMode="display-none"`, collapsed content must remain directly mounted: DOM refs must stay attached and effects such as intervals, subscriptions, event listeners, and state synchronization must continue running while the content is hidden. The hidden content must not be visible.

An `Accordion`-level `keepMountedMode` must apply to its panels, and an individual `Accordion.Panel` value must override the Accordion-level value. The `'activity'` mode must retain the existing hidden-content behavior.

Preserve the existing behavior of `keepMounted={false}`: collapsed content must be unmounted.
