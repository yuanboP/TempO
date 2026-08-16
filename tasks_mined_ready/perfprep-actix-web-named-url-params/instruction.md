Add two public named-parameter URL generation methods to `actix_web::HttpRequest`:

- `url_for_map`, which accepts a borrowed `std::collections::HashMap` of parameter names to values.
- `url_for_iter`, which accepts any owned `IntoIterator` of `(key, value)` pairs.

Both methods must return `Result<url::Url, UrlGenerationError>`, substitute dynamic URL segments by their names regardless of input order, and include named parameters from parent scopes. Keys must support borrowed `str` lookup and values must be usable as strings. Preserve the existing errors for unknown resources and missing parameters.

Add corresponding public methods on `ResourceMap` and documentation/tests consistent with the surrounding APIs.
