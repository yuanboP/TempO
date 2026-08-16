Add a `Polymer.RenderStatus.afterFirstRender(element, callback, args)` API to the
built public Polymer distribution, including `dist/polymer-micro.html`.

The callback must run asynchronously after first-render readiness: it must not
run in the readiness frame or the first animation frame scheduled after
readiness, and must run in the following animation frame. Invoke it with
`element` as its receiver and with the values in `args` as its arguments.
Callbacks must run exactly once in registration order. Registrations made in
the same turn must share one two-frame scheduling sequence rather than enqueue
one sequence per callback.

Preserve the existing public compatibility contract: `Polymer.RenderStatus`
continues to expose its existing `whenReady` behavior,
`Polymer.ImportStatus === Polymer.RenderStatus`, and
`Polymer.ImportStatus.whenLoaded === Polymer.RenderStatus.whenReady`.
