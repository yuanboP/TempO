Add opt-in streaming request-body support to `tornado.web.RequestHandler`.

Provide a `@stream_request_body` decorator for `RequestHandler` subclasses. For a decorated handler:

- Instantiate and begin executing the handler as soon as the request headers have been read.
- Call `prepare()` after headers are available and before any body chunk callback.
- Deliver every incoming body chunk, in arrival order, to `data_received(data)`.
- Invoke `post()`, `put()`, `patch()`, or the other normal HTTP method only after the complete request body has arrived and `prepare()` has completed.
- Do not populate `request.body`, parsed body arguments, or uploaded files from the streamed body. Query arguments must remain available normally.

Keep all undecorated handlers behaving exactly as before, including normal body buffering and parsing. Preserve existing support for synchronous and asynchronous `prepare()` and HTTP method implementations.

Add focused tests covering the callback lifecycle, chunk ordering, delayed HTTP-method invocation, empty/unparsed streamed bodies, and unchanged undecorated behavior. Document the decorator and the `data_received(data)` callback.
