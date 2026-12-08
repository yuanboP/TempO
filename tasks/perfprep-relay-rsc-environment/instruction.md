Add an experimental React Server Components entry point at `react-relay/rsc_EXPERIMENTAL`.

It must export `createServerEnvironment(create)`, where the application-provided `create` function returns a Relay `IEnvironment`. `createServerEnvironment` must return a `ServerEnvironment` with:

- `getEnvironment()`, which returns the environment for the current server request.
- A typed `serverFetchQuery(query, variables)` method, which executes the Relay query, resolves its response data, writes the response into the Relay store, and propagates network failures.

Require React 19 or newer for this entry point, expose matching Flow and TypeScript types, wire the entry point into the `react-relay` build, and add focused tests.
