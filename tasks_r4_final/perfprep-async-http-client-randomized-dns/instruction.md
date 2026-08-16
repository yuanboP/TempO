Add an optional randomized DNS resolver to AsyncHTTPClient so clients can spread new connections across multiple A and AAAA records returned for one hostname.

Expose the choice as `HTTPClient.Configuration.dnsResolver` with two public values, `.system` (the default) and `.randomized`. The values must support equality and hashing. When `.randomized` is selected, both plain HTTP and HTTPS connections created through a `MultiThreadedEventLoopGroup` must use randomized address ordering. Preserve existing behavior when `.system` is selected.
