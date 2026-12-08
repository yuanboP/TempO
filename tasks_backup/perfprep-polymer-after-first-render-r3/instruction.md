Add a `Polymer.RenderStatus.afterFirstRender(element, callback, args)` API.

The callback must run asynchronously after the element's first render. Invoke it with `element` as its receiver and with the values in `args` as its arguments. Preserve the existing `Polymer.RenderStatus` and backward-compatible `Polymer.ImportStatus` behavior.
