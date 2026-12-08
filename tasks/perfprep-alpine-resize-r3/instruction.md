# Add the official Resize plugin

Add an official `@alpinejs/resize` package to this Alpine.js monorepo.

The plugin must register an `x-resize` directive. Whenever the observed element changes size, evaluate the directive expression with `$width` and `$height` available as the element's new dimensions.

Also support `x-resize.document`. With the `.document` modifier, react to size changes of `document.documentElement` instead of the element carrying the directive, while still exposing `$width` and `$height`.

Integrate the package into the repository's normal build so `npm run build` produces the package's standard CDN, ESM, and CommonJS distributions consistently with the existing official plugins. Ensure directive resources are released when Alpine cleans up the directive.
