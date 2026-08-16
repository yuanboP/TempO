Extend Play Framework's Assets controller so applications can configure and serve precompressed Brotli, bzip2, xz, and gzip asset variants.

Add the public configuration key `play.assets.encodings`. Its value is an ordered list of objects, each with:

- `accept`: the token matched against the request's `Accept-Encoding` header.
- `extension`: the filename suffix, without the leading dot, used to locate that encoded sibling.

For example:

```hocon
play.assets.encodings = [
  { accept: "br", extension: "br" },
  { accept: "bz2", extension: "bz2" },
  { accept: "xz", extension: "xz" },
  { accept: "gzip", extension: "gz" }
]
```

When several available variants are accepted by the client, choose the first one in the server's configured order. Serve that sibling's bytes with the matching `Content-Encoding` value and `Vary: Accept-Encoding`. If no available variant is accepted, serve the original asset; still emit `Vary: Accept-Encoding` when encoded siblings are available. Preserve existing Assets behavior for caching headers, ranges, conditional requests, MIME types, minified assets, digests, and missing resources.

The encoded-sibling lookup is also part of the required public integration contract. The verifier may build `AssetsConfiguration` from the public configuration, pass a resource-lookup callback to `DefaultAssetsMetadata`, construct `AssetsBuilder`, and exercise its `at` action. For one metadata/builder instance, resolve each configured encoded sibling at most once when the base asset's metadata is first populated, then reuse those results for later requests for that asset; do not invoke the resource callback again for every request.
