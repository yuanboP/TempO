Add `streamDownload($callback, $name = null, array $headers = [], $disposition = 'attachment')` to Laravel's public response factory contract and concrete response factory.

The new API must let applications return dynamically generated or remote content as a download with a caller-supplied filename. It must execute the callback to produce the response body, return HTTP 200, preserve caller-supplied headers, set a standards-compliant `Content-Disposition` header when a filename is provided, and honor a caller-supplied disposition such as `inline`.
