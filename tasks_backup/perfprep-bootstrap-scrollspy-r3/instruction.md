Revamp Bootstrap's ScrollSpy to use `IntersectionObserver` so it works when the observed content is not inside a relatively positioned or overflowing wrapper.

The public configuration must support:

- `rootMargin` (string), passed as the observer's root margin, with a default of `0px 0px -25%`.
- `smoothScroll` (boolean), defaulting to `false`. When enabled, clicking a navigation link scrolls the observed content's window or scroll container to the corresponding section.
- The existing `offset` option for backward compatibility; when set to `N`, translate it to the observer margin `Npx 0px -30%`.
- `target`, resolving to the navigation element and defaulting to `document.body`.

Observe valid, visible sections referenced by enabled navigation links. Keep the active navigation state synchronized as sections enter and leave the viewport, including correct behavior when scrolling upward or downward. Dispatch `activate.bs.scrollspy` from the element passed to the ScrollSpy constructor, with the activated navigation link as `relatedTarget`. Ensure `refresh()` rebuilds observation state and `dispose()` disconnects the observer.
