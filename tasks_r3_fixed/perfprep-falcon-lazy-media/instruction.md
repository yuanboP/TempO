Update Falcon's response media handling so that applications may assign `resp.media` before finalizing `resp.content_type`.

Serialization must be deferred until the response body is produced, and the media object must be serialized using the response's final content type. Preserve the existing public behavior of `resp.media` and `resp.data`, including direct assignment to `resp.data` and support for reassigning `resp.media`.

Run the relevant response media tests to verify the change.
