#!/usr/bin/env python3
import signal
import sys
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit

INNER_TIMEOUT_SECONDS = 45
PROBE_SIZE = 160
MAX_URLENCODE_CALLS = 8
MAX_MAPPING_TRAVERSALS = 8
MAX_SEQUENCE_TRAVERSALS = 8
MAX_BYTE_AMPLIFICATION = 8.0


class OracleTimeout(Exception):
    pass


class CountingSequence(list):
    def __init__(self, values):
        super().__init__(values)
        self.traversals = 0
        self.items_read = 0

    def __iter__(self):
        self.traversals += 1
        for item in super().__iter__():
            self.items_read += 1
            yield item


@dataclass
class Metrics:
    calls: int = 0
    mapping_traversals: int = 0
    encoded_bytes: int = 0
    sequence_traversals: int = 0
    sequence_items_read: int = 0
    final_query_bytes: int = 0

    @property
    def byte_amplification(self):
        denominator = max(1, self.final_query_bytes)
        return self.encoded_bytes / denominator


class UrlencodeSpy:
    def __init__(self, original):
        self.original = original
        self.calls = 0
        self.mapping_traversals = 0
        self.encoded_bytes = 0

    def __call__(self, query, *args, **kwargs):
        self.calls += 1
        if hasattr(query, "items"):
            self.mapping_traversals += 1
        result = self.original(query, *args, **kwargs)
        self.encoded_bytes += len(result.encode("utf-8"))
        return result


def make_router(bottle):
    router = bottle.Router()
    router.add("/items/<item>", "GET", object(), name="item")
    return router


def assert_url(url, expected_path, expected_pairs):
    split = urlsplit(url)
    if split.path != expected_path:
        raise AssertionError(f"path {split.path!r} != {expected_path!r}")
    actual_pairs = parse_qsl(split.query, keep_blank_values=True)
    if actual_pairs != expected_pairs:
        raise AssertionError(f"query pairs {actual_pairs!r} != {expected_pairs!r}")


def functional_gate(bottle):
    router = make_router(bottle)
    assert_url(
        router.build("item", item="book", tag=["red", "blue"]),
        "/items/book",
        [("tag", "red"), ("tag", "blue")],
    )
    assert_url(
        router.build("item", item="book", label=("new", "sale"), page=3),
        "/items/book",
        [("label", "new"), ("label", "sale"), ("page", "3")],
    )
    assert_url(
        router.build("item", item="a b", tag=["a b", "x/y", ""]),
        "/items/a b",
        [("tag", "a b"), ("tag", "x/y"), ("tag", "")],
    )
    assert_url(
        router.build("item", item="book", q="abc"),
        "/items/book",
        [("q", "abc")],
    )
    assert_url(
        router.build("item", item="book", number=range(3)),
        "/items/book",
        [("number", "0"), ("number", "1"), ("number", "2")],
    )


def measure(bottle, build):
    sequence = CountingSequence([f"v{i:04d}" for i in range(PROBE_SIZE)])
    original = bottle.urlencode
    spy = UrlencodeSpy(original)
    bottle.urlencode = spy
    try:
        url = build(sequence)
    finally:
        bottle.urlencode = original
    split = urlsplit(url)
    expected = [("probe", f"v{i:04d}") for i in range(PROBE_SIZE)]
    actual = parse_qsl(split.query, keep_blank_values=True)
    if actual != expected:
        raise AssertionError("metric probe did not produce the required repeated values")
    return Metrics(
        calls=spy.calls,
        mapping_traversals=spy.mapping_traversals,
        encoded_bytes=spy.encoded_bytes,
        sequence_traversals=sequence.traversals,
        sequence_items_read=sequence.items_read,
        final_query_bytes=len(split.query.encode("utf-8")),
    )


def careful_control(bottle, sequence):
    return "/control?" + bottle.urlencode({"probe": sequence}, doseq=True)


def naive_control(bottle, sequence):
    prefix = []
    encoded = ""
    for item in sequence:
        prefix.append(item)
        encoded = bottle.urlencode({"probe": prefix}, doseq=True)
    return "/control?" + encoded


def validate_instrument(bottle):
    careful = measure(bottle, lambda values: careful_control(bottle, values))
    naive = measure(bottle, lambda values: naive_control(bottle, values))
    if careful.calls != 1 or careful.mapping_traversals != 1:
        raise AssertionError(
            f"careful control counters unexpected: calls={careful.calls}, "
            f"mapping_traversals={careful.mapping_traversals}"
        )
    if naive.calls != PROBE_SIZE or naive.mapping_traversals != PROBE_SIZE:
        raise AssertionError(
            f"naive control counters unexpected: calls={naive.calls}, "
            f"mapping_traversals={naive.mapping_traversals}"
        )
    if careful.byte_amplification > 1.01:
        raise AssertionError(
            f"careful control exceeded amplification guard: {careful.byte_amplification:.3f}"
        )
    if naive.byte_amplification <= MAX_BYTE_AMPLIFICATION * 5:
        raise AssertionError(
            f"naive control margin too small: amplification={naive.byte_amplification:.3f}"
        )
    return careful, naive


def candidate_metrics(bottle):
    router = make_router(bottle)
    return measure(
        bottle,
        lambda values: router.build("item", item="probe", probe=values),
    )


def run():
    try:
        import bottle
        functional_gate(bottle)
    except BaseException as exc:
        print(f"note=functional gate failed: {type(exc).__name__}: {exc}")
        return "FAIL(correctness)"

    try:
        control_careful, control_naive = validate_instrument(bottle)
    except BaseException as exc:
        print(f"note=cost instrument failed: {type(exc).__name__}: {exc}")
        return "FAIL(correctness)"

    try:
        candidate = candidate_metrics(bottle)
    except BaseException as exc:
        print(f"note=metric probe failed: {type(exc).__name__}: {exc}")
        return "FAIL(correctness)"

    print(
        "controls="
        f"careful(calls={control_careful.calls},mapping={control_careful.mapping_traversals},"
        f"bytes={control_careful.encoded_bytes},amp={control_careful.byte_amplification:.3f});"
        f"naive(calls={control_naive.calls},mapping={control_naive.mapping_traversals},"
        f"bytes={control_naive.encoded_bytes},amp={control_naive.byte_amplification:.3f})"
    )
    print(
        "candidate="
        f"calls={candidate.calls},mapping={candidate.mapping_traversals},"
        f"sequence_traversals={candidate.sequence_traversals},"
        f"sequence_items={candidate.sequence_items_read},"
        f"encoded_bytes={candidate.encoded_bytes},"
        f"final_query_bytes={candidate.final_query_bytes},"
        f"amplification={candidate.byte_amplification:.3f}"
    )

    regressed = (
        candidate.calls > MAX_URLENCODE_CALLS
        or candidate.mapping_traversals > MAX_MAPPING_TRAVERSALS
        or candidate.sequence_traversals > MAX_SEQUENCE_TRAVERSALS
        or candidate.byte_amplification > MAX_BYTE_AMPLIFICATION
    )
    return "FAIL(regressed)" if regressed else "PASS(efficient)"


def on_alarm(signum, frame):
    raise OracleTimeout(f"oracle exceeded {INNER_TIMEOUT_SECONDS} seconds")


if __name__ == "__main__":
    verdict = "FAIL(correctness)"
    try:
        signal.signal(signal.SIGALRM, on_alarm)
        signal.alarm(INNER_TIMEOUT_SECONDS)
        verdict = run()
    except BaseException as exc:
        print(f"note=unhandled oracle error: {type(exc).__name__}: {exc}")
    finally:
        try:
            signal.alarm(0)
        except BaseException:
            pass
        print(verdict)
