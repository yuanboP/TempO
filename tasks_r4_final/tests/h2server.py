#!/usr/bin/env python3
"""HTTP/2-only (ALPN h2) test server for the perfprep-guzzle-no-multiplex oracle.

Serves GET /data/<i> with a deterministic body after a fixed per-stream delay,
and GET /stats with a JSON report. Counts every TCP connection that carried at
least one /data/* request. The expected bodies are derived here, independently
of the client library under test.

With --port 0 the kernel picks a free port; the chosen port is printed on the
READY line: "READY <port>".
"""
import argparse
import asyncio
import hashlib
import json
import ssl
import sys

import h2.config
import h2.connection
import h2.events

RESPONSE_DELAY = 0.25


def expected_body(i: int) -> bytes:
    digest = hashlib.sha256(f"perfprep-guzzle-no-multiplex:{i}".encode()).hexdigest()
    return f"guzzle-mux-payload-{i}:{digest}".encode()


class Stats:
    def __init__(self):
        self.data_connections = 0   # connections that served >= 1 /data request
        self.total_connections = 0
        self.data_requests = 0


STATS = Stats()


class H2Proto(asyncio.Protocol):
    def __init__(self):
        self.conn = h2.connection.H2Connection(
            config=h2.config.H2Configuration(client_side=False, header_encoding="utf-8"))
        self.transport = None
        self.counted_data = False

    def connection_made(self, transport):
        STATS.total_connections += 1
        self.transport = transport
        self.conn.initiate_connection()
        transport.write(self.conn.data_to_send())

    def data_received(self, data):
        try:
            events = self.conn.receive_data(data)
        except Exception:
            self.transport.close()
            return
        for event in events:
            if isinstance(event, h2.events.RequestReceived):
                headers = dict(event.headers)
                self.handle_request(event.stream_id, headers.get(":path", "/"))
        out = self.conn.data_to_send()
        if out:
            self.transport.write(out)

    def handle_request(self, stream_id, path):
        if path.startswith("/data/"):
            STATS.data_requests += 1
            if not self.counted_data:
                self.counted_data = True
                STATS.data_connections += 1
            try:
                i = int(path.rsplit("/", 1)[1])
            except ValueError:
                self.respond(stream_id, 404, b"bad index")
                return
            asyncio.get_event_loop().call_later(
                RESPONSE_DELAY, self.respond, stream_id, 200, expected_body(i))
        elif path == "/stats":
            body = json.dumps({
                "data_connections": STATS.data_connections,
                "total_connections": STATS.total_connections,
                "data_requests": STATS.data_requests,
            }).encode()
            self.respond(stream_id, 200, body)
        else:
            self.respond(stream_id, 404, b"not found")

    def respond(self, stream_id, status, body):
        if self.transport.is_closing():
            return
        try:
            self.conn.send_headers(stream_id, [
                (":status", str(status)),
                ("content-length", str(len(body))),
                ("content-type", "text/plain"),
            ])
            self.conn.send_data(stream_id, body, end_stream=True)
            self.transport.write(self.conn.data_to_send())
        except Exception:
            pass


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--cert", required=True)
    parser.add_argument("--key", required=True)
    args = parser.parse_args()

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(args.cert, args.key)
    ctx.set_alpn_protocols(["h2"])

    loop = asyncio.get_event_loop()
    server = await loop.create_server(H2Proto, "127.0.0.1", args.port, ssl=ctx)
    port = server.sockets[0].getsockname()[1]
    print(f"READY {port}", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
