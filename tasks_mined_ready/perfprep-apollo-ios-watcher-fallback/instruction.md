Add a configurable fallback to Apollo query watchers for failed update reloads.

Expose a public Boolean option named `refetchOnFailedUpdates` on `GraphQLQueryWatcher`. Add it to the watcher's designated initializer and to `ApolloClient.watch`, defaulting to `true` in both APIs.

When a watched store update cannot be reloaded, perform the existing network fallback only when this option is enabled. When it is disabled, leave the watcher subscribed but do not perform that fallback.

Preserve existing watcher behavior, cancellation, request context forwarding, callback queue behavior, cache-policy behavior, `ApolloClientProtocol` conformance, and source compatibility for existing callers.
