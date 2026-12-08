Add support for a `oneof:` option on Hash parameters.

`oneof:` must accept a non-empty Array of `Proc` schema blocks. Each block uses the normal Grape params DSL and describes one allowed shape for that Hash. A supplied value is valid when it matches any variant, tried in declaration order. The full params DSL must work inside variants, including nested Hash and Array declarations, `values:`, `regexp:`, and normal type coercion. Apply only the coercions from the matching variant to the request params.

Reject invalid declarations at API definition time with `ArgumentError`: `oneof:` requires `type: Hash`, must be a non-empty Array, and every entry must be a `Proc`. Missing optional parameters remain valid. When a supplied value matches no variant, return the standard validation message `does not match any of the allowed schemas`.
