Add a `useHydrateAtoms` hook to the public `jotai/utils` entry point.

The hook must have this public contract:

```ts
useHydrateAtoms(
  values: Iterable<readonly [Atom<unknown>, unknown]>,
  scope?: Scope
): void
```

It should initialize the supplied atoms for server rendering and client hydration in the current Provider, or in the Provider selected by the optional scope. Hydration must be visible on the first render, preserve later client updates across rerenders and replacement of the hydrating component, keep derived atom values consistent, preserve normal atom `onMount` behavior, accept any iterable of atom/value pairs, and allow the same atom objects to be initialized independently in different Providers and scopes.

Export the hook from `jotai/utils`, keep existing APIs working, and ensure the project tests and build pass.
