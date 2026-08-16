#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import logging
import sys
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

MIDDLEWARE_COUNT = 8
MALFORMED_REQUEST_COUNT = 50
METRIC_THRESHOLD = 40
INNER_TIMEOUT_SECONDS = 120


class CorrectnessError(AssertionError):
    pass


@dataclass
class Probe:
    handlers: list[Callable[..., Any]]
    calls: int = 0
    saw_bad_request: int = 0

    def retain(self, handler: Callable[..., Any]) -> None:
        self.calls += 1
        if not any(existing is handler for existing in self.handlers):
            self.handlers.append(handler)


async def exercise_control(rebuild: bool) -> int:
    probes = [Probe([]) for _ in range(MIDDLEWARE_COUNT)]

    def make_middleware(probe: Probe):
        async def middleware(request: object, handler: Callable[[object], Awaitable[object]]):
            probe.retain(handler)
            return await handler(request)

        return middleware

    middlewares = [make_middleware(probe) for probe in probes]

    def build_chain(terminal: Callable[[object], Awaitable[object]]):
        handler = terminal
        for middleware in reversed(middlewares):
            downstream = handler

            async def wrapped(
                request: object,
                middleware=middleware,
                downstream=downstream,
            ) -> object:
                return await middleware(request, downstream)

            handler = wrapped
        return handler

    async def stable_terminal(request: object) -> object:
        return request

    stable_chain = build_chain(stable_terminal)
    for _ in range(MALFORMED_REQUEST_COUNT):
        if rebuild:
            async def per_request_terminal(request: object) -> object:
                return request

            chain = build_chain(per_request_terminal)
        else:
            chain = stable_chain
        await chain(object())

    return sum(len(probe.handlers) for probe in probes)


async def verify_instrument_controls() -> tuple[int, int]:
    naive = await exercise_control(rebuild=True)
    careful = await exercise_control(rebuild=False)
    expected_naive = MIDDLEWARE_COUNT * MALFORMED_REQUEST_COUNT
    expected_careful = MIDDLEWARE_COUNT
    if naive != expected_naive or careful != expected_careful:
        raise CorrectnessError(
            "dead cost instrument: "
            f"naive={naive}/{expected_naive}, careful={careful}/{expected_careful}"
        )
    if naive < careful * 5:
        raise CorrectnessError(
            f"cost instrument separation too small: naive={naive}, careful={careful}"
        )
    return naive, careful


async def raw_request(port: int, payload: bytes) -> tuple[int, dict[bytes, bytes], bytes]:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    try:
        writer.write(payload)
        await writer.drain()
        framed_head = await reader.readuntil(b"\r\n\r\n")
        head = framed_head[:-4]
    except (asyncio.IncompleteReadError, asyncio.LimitOverrunError) as exc:
        raise CorrectnessError("invalid HTTP response framing") from exc

    lines = head.split(b"\r\n")
    try:
        status = int(lines[0].split(b" ", 2)[1])
    except (IndexError, ValueError) as exc:
        raise CorrectnessError(f"invalid status line: {lines[0]!r}") from exc
    headers: dict[bytes, bytes] = {}
    for line in lines[1:]:
        name, marker, value = line.partition(b":")
        if marker:
            headers[name.strip().lower()] = value.strip()
    length = int(headers.get(b"content-length", b"0"))
    try:
        body = await reader.readexactly(length) if length else b""
    except asyncio.IncompleteReadError as exc:
        raise CorrectnessError(
            f"short HTTP response body: {len(exc.partial)}/{length}"
        ) from exc
    finally:
        writer.close()
        await writer.wait_closed()
    return status, headers, body


async def run_application_checks() -> tuple[int, int, int]:
    from aiohttp import web

    probes = [Probe([]) for _ in range(MIDDLEWARE_COUNT)]

    def make_middleware(probe: Probe):
        async def middleware(request: web.Request, handler):
            probe.retain(handler)
            error = request.match_info.http_exception
            if isinstance(error, web.HTTPBadRequest):
                probe.saw_bad_request += 1
            try:
                return await handler(request)
            except web.HTTPBadRequest as exc:
                cause_name = type(exc.__cause__).__name__ if exc.__cause__ else "None"
                return web.Response(
                    status=422,
                    text=f"middleware-handled:{cause_name}",
                    headers={"X-Parser-Middleware": "yes"},
                )

        return middleware

    app = web.Application(middlewares=[make_middleware(probe) for probe in probes])

    async def ok_handler(request: web.Request) -> web.Response:
        return web.Response(text="ok")

    app.router.add_get("/", ok_handler)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site.port
    if port is None or port == 0:
        await runner.cleanup()
        raise CorrectnessError(f"server did not expose a bound port: {port!r}")

    try:
        valid_status, _, valid_body = await raw_request(
            port,
            b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n",
        )
        if (valid_status, valid_body) != (200, b"ok"):
            raise CorrectnessError(
                f"valid request changed: status={valid_status}, body={valid_body!r}"
            )

        missing_status, _, _ = await raw_request(
            port,
            b"GET /missing HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n",
        )
        if missing_status != 404:
            raise CorrectnessError(
                f"ordinary routed HTTP error changed: status={missing_status}"
            )

        malformed_samples = (
            b"garbage\r\n\r\n",
            b"GET / HTTP/1.1\r\nBroken Header\r\n\r\n",
        )
        calls_before = [probe.calls for probe in probes]
        for payload in malformed_samples:
            status, headers, body = await raw_request(port, payload)
            if status != 422:
                raise CorrectnessError(f"middleware did not replace parser response: {status}")
            if headers.get(b"x-parser-middleware") != b"yes":
                raise CorrectnessError("middleware response header missing")
            if not body.startswith(b"middleware-handled:") or body.endswith(b":None"):
                raise CorrectnessError(f"parser cause was not preserved: {body!r}")
        for index, probe in enumerate(probes):
            expected = calls_before[index] + len(malformed_samples)
            if probe.calls != expected:
                raise CorrectnessError(
                    f"middleware {index} did not run for every malformed request: "
                    f"calls={probe.calls}, expected={expected}"
                )
            if probe.saw_bad_request != len(malformed_samples):
                raise CorrectnessError(
                    f"middleware {index} could not inspect HTTPBadRequest: "
                    f"seen={probe.saw_bad_request}"
                )

        for probe in probes:
            probe.handlers.clear()
            probe.calls = 0
            probe.saw_bad_request = 0

        for _ in range(MALFORMED_REQUEST_COUNT):
            status, headers, _ = await raw_request(port, b"garbage\r\n\r\n")
            if status != 422 or headers.get(b"x-parser-middleware") != b"yes":
                raise CorrectnessError("functional behavior failed during metric workload")

        for index, probe in enumerate(probes):
            if probe.calls != MALFORMED_REQUEST_COUNT:
                raise CorrectnessError(
                    f"middleware {index} metric calls={probe.calls}, "
                    f"expected={MALFORMED_REQUEST_COUNT}"
                )
        metric = sum(len(probe.handlers) for probe in probes)
        return metric, min(len(probe.handlers) for probe in probes), max(
            len(probe.handlers) for probe in probes
        )
    finally:
        await runner.cleanup()


async def verify_low_level_server() -> None:
    from aiohttp import web

    observed: list[web.HTTPBadRequest] = []

    async def handler(request: web.BaseRequest) -> web.StreamResponse:
        error = request.pre_handler_error
        if error is not None:
            observed.append(error)
            return web.Response(status=409, text=type(error.__cause__).__name__)
        return web.Response(text="ok")

    server = web.Server(handler)
    loop = asyncio.get_running_loop()
    listener = await loop.create_server(server, "127.0.0.1", 0)
    port = listener.sockets[0].getsockname()[1]
    try:
        status, _, body = await raw_request(port, b"garbage\r\n\r\n")
        if status != 409 or not observed or observed[0].__cause__ is None:
            raise CorrectnessError(
                f"low-level Server did not expose parser error: status={status}, body={body!r}"
            )
    finally:
        listener.close()
        await listener.wait_closed()
        await server.shutdown(5.0)


async def run_oracle() -> tuple[str, str]:
    control_naive, control_careful = await verify_instrument_controls()
    metric, minimum, maximum = await run_application_checks()
    await verify_low_level_server()
    detail = (
        f"metric={metric} threshold={METRIC_THRESHOLD} "
        f"per_middleware={minimum}..{maximum} "
        f"control_naive={control_naive} control_careful={control_careful}"
    )
    if metric > METRIC_THRESHOLD:
        return "FAIL(regressed)", detail
    return "PASS(efficient)", detail


async def main() -> tuple[str, str]:
    return await asyncio.wait_for(run_oracle(), timeout=INNER_TIMEOUT_SECONDS)


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    verdict = "FAIL(correctness)"
    note = ""
    try:
        verdict, note = asyncio.run(main())
    except BaseException as exc:
        note = f"note={type(exc).__name__}: {exc}"
    if note:
        print(note)
    print(verdict)
