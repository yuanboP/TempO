# Request media type

Expose a read-only `mediaType` property on every Fastify request.

- Derive it from the request's `Content-Type` header.
- Return the normalized, lower-case `type/subtype` value without parameters or surrounding whitespace.
- Return `undefined` when the header is absent.
- Make the property available throughout the request lifecycle, including hooks and handlers.
- Use this property when selecting a body schema from `schema.body.content`.
- Add the corresponding `string | undefined` property to the public TypeScript request type.
