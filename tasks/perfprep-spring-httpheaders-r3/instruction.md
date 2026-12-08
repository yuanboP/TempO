# Logical HTTP header iteration

Add this public method to `org.springframework.http.HttpHeaders`:

```java
public Set<Map.Entry<String, List<String>>> headerSet()
```

The returned set must provide one entry for each logical HTTP header name, comparing names without regard to case. This must also work when an `HttpHeaders` instance wraps a native `MultiValueMap` whose key set contains multiple casing variants of the same header.

Requirements:

- Preserve the spelling of the first encountered casing variant and preserve encounter order.
- Each entry must expose the complete values available through the wrapped headers for its logical name.
- `Iterator.remove()` must remove the current logical header from the wrapped headers and follow normal iterator state rules.
- `Map.Entry.setValue(List<String>)` must replace the logical header's values and return the previous values.
- Keep existing `HttpHeaders` behavior compatible.
