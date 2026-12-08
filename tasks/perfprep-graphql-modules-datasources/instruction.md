Allow Apollo DataSource providers to use the normal application scope instead of requiring session scope.

Run a provider's `initialize` method immediately after that provider instance is constructed. Application-scoped providers must initialize successfully when resolved directly from the application injector, without creating a request session. Session-scoped providers must additionally receive the request context during initialization, so the same DataSource pattern works when resolved from a request injector.

Preserve the existing public API and behavior for providers that do not define `initialize`.
