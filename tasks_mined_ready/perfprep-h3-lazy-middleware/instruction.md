Add a public `defineLazyMiddleware` utility to h3.

The utility accepts a loader that may return its middleware synchronously or asynchronously. Loading must be deferred until the returned middleware is first invoked. The loaded value is an h3 middleware. The returned middleware must forward the current event and `next` callback and preserve the loaded middleware's result.

Export `defineLazyMiddleware` from the package's main public entry point and keep the existing project build and type checks working.
