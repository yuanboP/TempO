Add a public `sha256()` member function to `okhttp3.RequestBody`.

The function must return an Okio `ByteString` containing the SHA-256 digest of the bytes that the request body writes. It must work for all `RequestBody` implementations, including custom and one-shot bodies, invoke `writeTo()` exactly once per call, and propagate any `IOException` raised while writing.

Keep the implementation and public API declarations consistent with the existing OkHttp project conventions.
