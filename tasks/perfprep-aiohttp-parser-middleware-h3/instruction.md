Update aiohttp applications so malformed HTTP requests that fail during protocol parsing are handled through the application's registered middleware chain instead of bypassing it.

For a parser-generated bad request, middleware must receive the request with `request.match_info.http_exception` set to an `HTTPBadRequest`. The original parser exception must remain available as that exception's `__cause__`. Middleware must be able to catch the `HTTPBadRequest` and replace or modify the response normally. Existing handling of valid requests and ordinary routed HTTP errors must continue to work.

The same behavior must also work for users of the low-level `web.Server`: expose the parser-generated `HTTPBadRequest` on the request as a read-only `pre_handler_error` property so a custom server handler can process it.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
