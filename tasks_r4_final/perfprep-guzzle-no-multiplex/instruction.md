# Add a no-multiplexing mode

Add `GuzzleHttp\Multiplexing::NONE` with the value `none`.

The mode must forbid a transfer from sharing an HTTP connection with another simultaneous transfer and must be available through all existing public multiplex option paths:

- `new CurlMultiHandler(['multiplex' => Multiplexing::NONE])` disables multiplexing for the whole multi handler. This constructor option accepts only `null` or `Multiplexing::NONE`; request-only modes remain invalid there.
- `new Client(['multiplex' => Multiplexing::NONE])` configures Guzzle's selected built-in handler accordingly and supplies the same default request option.
- A request option of `['multiplex' => Multiplexing::NONE]` is accepted by handlers that can guarantee it. `CurlHandler` and `StreamHandler` can accept it directly. `CurlMultiHandler` must accept it for HTTP/1.x requests or when that handler was constructed with `Multiplexing::NONE`, and must reject an HTTP/2 request when its multi handle still permits multiplexing.

Reject contradictory configurations rather than silently weakening either guarantee. In particular, a multi handler configured with `Multiplexing::NONE` must reject required multiplexing request modes, and its named constructor option must not be combined with a raw `CURLMOPT_PIPELINING` entry.

Preserve the behavior of the existing eager, wait, and required multiplexing modes.
