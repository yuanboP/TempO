Work in `/workspace/webpack`.

Extend webpack resource hints to assets referenced by `new URL()`, nested Worker URLs, CSS `url()`, and HTML asset references. Authors must be able to opt into preload, prefetch, fetch priority, `as`, `type`, and `media` through magic comments and project-level matching rules. Infer `as` when omitted, preserve the bundle nonce, emit usable hints for initial HTML and chunk startup without duplicates, and expose every entrypoint's resolved hints through stats so server-rendered HTML can consume them.

## Public API contract (use these EXACT names — a harness drives webpack through them)

- **`output.resourceHints`** — a boolean `output` option gating whether resource hints are emitted.
- **`module.parser.<type>.urlHints`** for `<type>` ∈ `javascript`, `css`, `html` — an array of project-level matching rules, each `{ test: RegExp, preload?: boolean, prefetch?: boolean, fetchPriority?: "high"|"low"|"auto", as?: string, type?: string, media?: string }`. A matched asset URL gets the corresponding hint.
- **`stats.chunkGroupResourceHints`** — a boolean stats option. When `stats.toJson({ chunkGroupResourceHints: true })` is called, every entry in `json.entrypoints[name]` must carry a **`resourceHints`** array; each element is `{ rel: "preload"|"prefetch", href: string, as?, type?, media?, fetchPriority? }`. `href` is the emitted asset filename; deduplicate identical `(rel, href)` hints.

Magic comments on `new URL()` / worker URLs (e.g. `/* webpackPreload: true */`, `/* webpackPrefetch: true */`, `/* webpackFetchPriority: "low" */`, `/* webpackResourceHintAs: "image" */`) opt individual references in; `module.parser.<type>.urlHints` rules opt in by pattern. Keep the existing test and lint workflows working.
