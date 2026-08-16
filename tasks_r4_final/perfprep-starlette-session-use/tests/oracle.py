from __future__ import annotations

import asyncio
import copy
import json
import signal
import sys
import traceback
from dataclasses import dataclass
from http.cookies import SimpleCookie
from typing import Any, Callable

READ_REQUESTS = 20
SESSION_ENTRIES = 256
METRIC_THRESHOLD = 512


class CorrectnessError(AssertionError):
    pass


class InstrumentationError(RuntimeError):
    pass


class ProbeInt(int):
    comparisons = 0

    def __eq__(self, other: object) -> bool:
        type(self).comparisons += 1
        return super().__eq__(other)

    def __ne__(self, other: object) -> bool:
        type(self).comparisons += 1
        return super().__ne__(other)


@dataclass
class CostCounts:
    comparisons: int = 0
    dumps: int = 0
    signs: int = 0

    @property
    def metric(self) -> int:
        return self.comparisons + SESSION_ENTRIES * (self.dumps + self.signs)


@dataclass
class ResponseResult:
    status: int
    headers: list[tuple[str, str]]
    body: bytes

    def get_all(self, name: str) -> list[str]:
        target = name.lower()
        return [value for key, value in self.headers if key.lower() == target]

    def get(self, name: str, default: str = "") -> str:
        values = self.get_all(name)
        return ", ".join(values) if values else default


def check(condition: bool, message: str) -> None:
    if not condition:
        raise CorrectnessError(message)


def cookie_from_response(response: ResponseResult) -> str:
    values = response.get_all("set-cookie")
    check(bool(values), "a changed session did not emit Set-Cookie")
    parsed = SimpleCookie()
    parsed.load(values[-1])
    check("session" in parsed, "Set-Cookie did not contain the session cookie")
    return f"session={parsed['session'].value}"


def has_vary_cookie(response: ResponseResult) -> bool:
    tokens = [token.strip().lower() for token in response.get("vary").split(",")]
    return "cookie" in tokens


async def endpoint(scope: dict[str, Any], receive: Callable[..., Any], send: Callable[..., Any]) -> None:
    from starlette.requests import Request
    from starlette.responses import PlainTextResponse

    request = Request(scope, receive)
    path = scope["path"]
    if path == "/no-access":
        text = "untouched"
    elif path == "/read":
        session = request.session
        text = str(session.get("k0", "missing"))
    elif path == "/seed":
        session = request.session
        session.update({f"k{index}": index for index in range(SESSION_ENTRIES)})
        text = "seeded"
    elif path == "/assign":
        request.session["added"] = 9001
        text = "assigned"
    elif path == "/delete":
        del request.session["k1"]
        text = "deleted"
    elif path == "/pop":
        request.session.pop("k2")
        text = "popped"
    elif path == "/setdefault":
        request.session.setdefault("new-default", 17)
        text = "defaulted"
    elif path == "/clear":
        request.session.clear()
        text = "cleared"
    elif path == "/inspect":
        session = request.session
        check(isinstance(session, dict), "request.session is not dictionary-compatible")
        text = "|".join(
            [
                str(session.get("added", "-")),
                str("k1" in session),
                str("k2" in session),
                str(session.get("new-default", "-")),
                str(len(session)),
            ]
        )
    else:
        raise CorrectnessError(f"unknown test path: {path}")
    await PlainTextResponse(text)(scope, receive, send)


app: Any = None


async def request(path: str, cookie: str | None = None) -> ResponseResult:
    headers: list[tuple[bytes, bytes]] = []
    if cookie is not None:
        headers.append((b"cookie", cookie.encode("latin-1")))
    scope: dict[str, Any] = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    sent: list[dict[str, Any]] = []
    received = False

    async def receive() -> dict[str, Any]:
        nonlocal received
        if not received:
            received = True
            return {"type": "http.request", "body": b"", "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        sent.append(message)

    await app(scope, receive, send)
    starts = [message for message in sent if message["type"] == "http.response.start"]
    check(len(starts) == 1, "application did not send exactly one response start")
    body = b"".join(message.get("body", b"") for message in sent if message["type"] == "http.response.body")
    response_headers = [
        (key.decode("latin-1"), value.decode("latin-1")) for key, value in starts[0].get("headers", [])
    ]
    return ResponseResult(starts[0]["status"], response_headers, body)


async def functional_gate() -> str:
    untouched = await request("/no-access")
    check(not has_vary_cookie(untouched), "an untouched session added Vary: Cookie")
    check(not untouched.get_all("set-cookie"), "an untouched session emitted Set-Cookie")

    empty_read = await request("/read")
    check(has_vary_cookie(empty_read), "accessing an empty session did not add Vary: Cookie")
    check(not empty_read.get_all("set-cookie"), "reading an empty session emitted Set-Cookie")

    seeded = await request("/seed")
    check(has_vary_cookie(seeded), "modifying a session did not add Vary: Cookie")
    cookie = cookie_from_response(seeded)

    read_only = await request("/read", cookie)
    check(read_only.body == b"0", "seeded session data could not be read")
    check(has_vary_cookie(read_only), "reading an existing session did not add Vary: Cookie")
    check(not read_only.get_all("set-cookie"), "reading an existing session refreshed Set-Cookie")

    for path in ("/assign", "/delete", "/pop", "/setdefault"):
        changed = await request(path, cookie)
        check(has_vary_cookie(changed), f"{path} did not add Vary: Cookie")
        cookie = cookie_from_response(changed)

    inspected = await request("/inspect", cookie)
    check(inspected.body == b"9001|False|False|17|256", "dictionary mutations were not persisted")
    check(not inspected.get_all("set-cookie"), "inspection unexpectedly refreshed Set-Cookie")

    cleared = await request("/clear", cookie)
    clear_headers = cleared.get_all("set-cookie")
    check(bool(clear_headers), "clearing an existing session did not expire its cookie")
    check("1970" in clear_headers[-1] and "session=null" in clear_headers[-1], "clear cookie was not expired")
    return cookie


def wrap_probes(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return ProbeInt(value)
    if isinstance(value, list):
        return [wrap_probes(item) for item in value]
    if isinstance(value, dict):
        return {key: wrap_probes(item) for key, item in value.items()}
    return value


def validate_instrumentation() -> tuple[int, int]:
    sample = {f"k{index}": ProbeInt(index) for index in range(SESSION_ENTRIES)}
    ProbeInt.comparisons = 0
    for _ in range(4):
        copied = copy.deepcopy(sample)
        check(sample == copied, "known-naive equality control changed data")
    naive_count = ProbeInt.comparisons
    if naive_count != 4 * SESSION_ENTRIES:
        raise InstrumentationError(f"known-naive control registered {naive_count}, expected {4 * SESSION_ENTRIES}")

    ProbeInt.comparisons = 0
    accessed = False
    modified = False
    for _ in range(4):
        if accessed or modified:
            raise InstrumentationError("known-careful flag control changed state")
    careful_count = ProbeInt.comparisons
    if careful_count > METRIC_THRESHOLD:
        raise InstrumentationError(f"known-careful control registered {careful_count}")
    return naive_count, careful_count


async def measure_cost(cookie: str) -> CostCounts:
    import itsdangerous

    original_loads = json.loads
    original_dumps = json.dumps
    original_sign = itsdangerous.TimestampSigner.sign
    counts = CostCounts()

    def instrumented_loads(*args: Any, **kwargs: Any) -> Any:
        return wrap_probes(original_loads(*args, **kwargs))

    def instrumented_dumps(*args: Any, **kwargs: Any) -> str:
        counts.dumps += 1
        return original_dumps(*args, **kwargs)

    def instrumented_sign(self: Any, value: Any) -> bytes:
        counts.signs += 1
        return original_sign(self, value)

    ProbeInt.comparisons = 0
    json.loads = instrumented_loads
    json.dumps = instrumented_dumps
    itsdangerous.TimestampSigner.sign = instrumented_sign
    try:
        for _ in range(READ_REQUESTS):
            response = await request("/read", cookie)
            check(response.body == b"0", "read-only metric request returned wrong data")
            check(has_vary_cookie(response), "read-only metric request omitted Vary: Cookie")
            check(not response.get_all("set-cookie"), "read-only metric request emitted Set-Cookie")
    finally:
        json.loads = original_loads
        json.dumps = original_dumps
        itsdangerous.TimestampSigner.sign = original_sign
    counts.comparisons = ProbeInt.comparisons
    return counts


async def run() -> tuple[str, list[str]]:
    from starlette.middleware.sessions import SessionMiddleware

    global app
    app = SessionMiddleware(endpoint, secret_key="oracle-secret")
    notes: list[str] = []
    cookie = await functional_gate()
    naive_control, careful_control = validate_instrumentation()
    notes.append(f"controls naive={naive_control} careful={careful_control} threshold={METRIC_THRESHOLD}")
    counts = await measure_cost(cookie)
    notes.append(
        f"metric={counts.metric} comparisons={counts.comparisons} dumps={counts.dumps} signs={counts.signs} "
        f"requests={READ_REQUESTS}"
    )
    if counts.metric > METRIC_THRESHOLD:
        return "FAIL(regressed)", notes
    return "PASS(efficient)", notes


def alarm_handler(signum: int, frame: Any) -> None:
    raise TimeoutError("oracle exceeded its 300 second inner timeout")


def main() -> int:
    verdict = "FAIL(correctness)"
    notes: list[str] = []
    alarm_armed = False
    try:
        signal.signal(signal.SIGALRM, alarm_handler)
        signal.alarm(300)
        alarm_armed = True
        verdict, notes = asyncio.run(run())
    except CorrectnessError as exc:
        notes.append(f"note=correctness: {exc}")
    except InstrumentationError as exc:
        notes.append(f"note=instrumentation: {exc}")
    except BaseException as exc:
        notes.append(f"note=verifier error: {type(exc).__name__}: {exc}")
        traceback.print_exc(file=sys.stderr)
    finally:
        if alarm_armed:
            signal.alarm(0)
        for note in notes:
            print(note)
        print(verdict)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
