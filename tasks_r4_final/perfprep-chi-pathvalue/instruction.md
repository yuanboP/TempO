# Request path values

Update chi so that route parameters captured during routing are also available through Go 1.22's standard `(*http.Request).PathValue` API when a matched handler runs.

This must work for ordinary parameterized routes, nested routers, and wildcard parameters while preserving the existing `chi.URLParam` behavior. Requests for names that were not captured must continue to return an empty string. Preserve compatibility with the older Go versions supported by this revision of the module.

Add focused tests for the new behavior.
