Add an `auto_https prefer_wildcard` option to Caddy.

When enabled for an HTTP server, a configured wildcard host such as `*.example.com` must be preferred for automatic certificate management over an individual host that it covers, such as `foo.example.com`. The covered individual host must remain usable for request routing, but it must not be selected separately for automatic certificate management. Names not covered by a configured wildcard, apex names, and names with additional labels must continue to be managed normally.

Support both configuration surfaces:

- Native JSON: `automatic_https.prefer_wildcard` is a boolean.
- Caddyfile: the global `auto_https` option accepts `prefer_wildcard`, including alongside existing values such as `disable_redirects`.

Caddyfile adaptation must preserve the configured host routes and must not retain covered individual subjects in generated certificate automation policies. Existing `auto_https` behavior must remain compatible.
