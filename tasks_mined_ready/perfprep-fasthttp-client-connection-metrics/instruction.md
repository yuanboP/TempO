# Aggregate client connection metrics

Work in `/workspace/fasthttp`.

Add these concurrency-safe public methods to `Client`:

- `func (c *Client) ConnsCount() int`
- `func (c *Client) IdleConnsCount() int`

`ConnsCount` must return the total number of connections across every HTTP and HTTPS `HostClient` currently managed by the `Client`, including both active and idle connections.

`IdleConnsCount` must return the total number of idle connections across every HTTP and HTTPS `HostClient` currently managed by the `Client`.
