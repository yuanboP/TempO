# Share one HTTP/2 connection across a batch of concurrent requests

The repository in `/app/guzzle` is Guzzle, the PHP HTTP client. Its
dependencies are already installed (`vendor/` is present).

## The problem

When an application fires a batch of concurrent HTTPS requests with
`'version' => '2.0'` through the asynchronous curl handler — for example:

```php
$client = new GuzzleHttp\Client(['base_uri' => 'https://api.example.com', 'verify' => false]);
$promises = [];
for ($i = 0; $i < 12; $i++) {
    $promises[] = $client->getAsync("/data/$i", ['version' => '2.0']);
}
$results = GuzzleHttp\Promise\Utils::settle($promises)->wait();
```

Guzzle opens a separate TCP + TLS connection for every request in the batch,
even though the server speaks HTTP/2 and could carry all of them as streams on
a single connection. Twelve requests cost twelve TCP handshakes and twelve TLS
handshakes where one of each would do. libcurl already knows how to multiplex
HTTP/2 streams; Guzzle simply never asks it to hold a transfer back long
enough to join a connection that is already being established.

## Your task

Change the handler layer so that a concurrent batch of HTTP/2 requests to the
same origin shares a single multiplexed connection instead of dialing one
connection per request.

Requirements:

* Response bodies, status codes and the negotiated protocol (HTTP/2) must be
  unchanged. Correctness comes first; the grader checks it before anything
  else.
* The batch must stay concurrent. Do not serialize the requests to save
  connections — a batch of N slow responses must still complete in roughly the
  time of one response, not N of them.
* No new required public API. The plain client code shown above (a `Client`
  with `base_uri` and `verify`, `getAsync` with `'version' => '2.0'`) must get
  the improvement transparently.

## How you are graded

The grader runs a 12-request concurrent batch like the snippet above against a
local HTTP/2-only server and counts the TCP connections that the server
accepts for the batch. After your change the whole batch must arrive over at
most 3 connections (a correct implementation needs exactly 1). All responses
must be byte-identical to what the unmodified client receives today, and the
batch must finish well inside the time a serialized batch would take.
