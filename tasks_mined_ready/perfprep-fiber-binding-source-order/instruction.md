Add support for custom source precedence in `Bind.All` using an optional struct tag named `binding_source`.

The tag value is a comma-separated list made from `uri`, `body`, `query`, `header`, and `cookie`. The list is ordered from highest to lowest precedence. Whitespace and empty entries are ignored, duplicate sources are applied only once, and sources omitted from the list are not bound. At most one field in a request struct may carry the tag. Return an error for an unknown source name or for multiple `binding_source` tags.

Structs without a non-empty `binding_source` tag must retain the existing default precedence and behavior of `Bind.All`.
