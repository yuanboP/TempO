from __future__ import print_function

import json
import socket
import sys
import time
import traceback


VERDICT_STAGE = ["correctness"]


def verdict_excepthook(exception_type, exception, exception_traceback):
    # (evidence-mode) An uncaught exception here is an infrastructure/feature
    # crash, not a measured regression -> label it correctness, never regressed.
    traceback.print_exception(exception_type, exception, exception_traceback)
    print("FUNCTIONAL: FAIL")
    print("VERDICT: FAIL(correctness)")


sys.excepthook = verdict_excepthook

from tornado import gen
from tornado.concurrent import TracebackFuture
from tornado.escape import json_decode, json_encode
from tornado.iostream import IOStream
from tornado.testing import AsyncHTTPTestCase
from tornado.test.util import unittest
from tornado.web import Application, RequestHandler

# (evidence-mode) The feature under test may be entirely absent. Import it
# lazily so the oracle module still loads and ALWAYS reaches the deterministic
# performance measurement; a missing feature is recorded as functional evidence
# (-> FAIL(correctness)) rather than crashing before any metric is emitted.
try:
    from tornado.web import stream_request_body
    _FEATURE_IMPORT_ERROR = None
except ImportError as _import_error:
    _FEATURE_IMPORT_ERROR = str(_import_error)

    def stream_request_body(handler_class):
        return handler_class


@stream_request_body
class StreamingHandler(RequestHandler):
    events = None

    def prepare(self):
        self.events.append(["prepare", list(self.path_args),
                            sorted(self.request.query_arguments.keys())])

    def data_received(self, data):
        self.events.append(["chunk", data])

    def post(self, item):
        self.events.append(["post", item])
        self.write(json_encode({
            "body": self.request.body,
            "body_arguments": self.request.body_arguments,
            "arguments": self.request.arguments,
            "events": self.events,
        }))


class StandardHandler(RequestHandler):
    def post(self):
        self.write(json_encode({
            "body": self.request.body,
            "body_arguments": self.request.body_arguments,
        }))


class StreamingLifecycleTest(AsyncHTTPTestCase):
    def get_app(self):
        StreamingHandler.events = []
        return Application([
            (r"/stream/(.*)", StreamingHandler),
            (r"/standard", StandardHandler),
        ])

    def wait_for(self, predicate):
        deadline = time.time() + 3.0

        def poll():
            if predicate():
                self.stop()
            elif time.time() >= deadline:
                self.stop(RuntimeError("timed out waiting for lifecycle event"))
            else:
                self.io_loop.add_timeout(time.time() + 0.001, poll)

        poll()
        result = self.wait()
        if isinstance(result, Exception):
            raise result

    def test_streaming_and_standard_paths(self):
        stream = IOStream(socket.socket(), io_loop=self.io_loop)
        stream.connect(("localhost", self.get_http_port()), self.stop)
        self.wait()

        headers = (
            b"POST /stream/item?query=yes HTTP/1.1\r\n"
            b"Host: localhost\r\n"
            b"Transfer-Encoding: chunked\r\n"
            b"Content-Type: application/x-www-form-urlencoded\r\n"
            b"Connection: close\r\n\r\n")
        stream.write(headers, self.stop)
        self.wait()
        self.wait_for(lambda: len(StreamingHandler.events) >= 1)
        self.assertEqual(StreamingHandler.events,
                         [["prepare", ["item"], ["query"]]])

        stream.write(b"2\r\na=\r\n", self.stop)
        self.wait()
        self.wait_for(lambda: len(StreamingHandler.events) >= 2)
        self.assertEqual(StreamingHandler.events[-1], ["chunk", b"a="])
        self.assertFalse(any(event[0] == "post"
                             for event in StreamingHandler.events))

        stream.write(b"4\r\n1&b=\r\n", self.stop)
        self.wait()
        self.wait_for(lambda: len(StreamingHandler.events) >= 3)
        self.assertEqual(StreamingHandler.events[-1], ["chunk", b"1&b="])
        self.assertFalse(any(event[0] == "post"
                             for event in StreamingHandler.events))

        stream.write(b"1\r\n2\r\n0\r\n\r\n", self.stop)
        self.wait()
        stream.read_until_close(self.stop)
        raw_response = self.wait()
        stream.close()
        response_body = raw_response.split(b"\r\n\r\n", 1)[1]
        payload = json_decode(response_body)
        self.assertEqual(payload["body"], "")
        self.assertEqual(payload["body_arguments"], {})
        self.assertEqual(payload["arguments"], {"query": ["yes"]})
        self.assertEqual(payload["events"], [
            ["prepare", ["item"], ["query"]],
            ["chunk", "a="],
            ["chunk", "1&b="],
            ["chunk", "2"],
            ["post", "item"],
        ])

        response = self.fetch(
            "/standard", method="POST", body="a=1&b=2",
            headers={"Content-Type": "application/x-www-form-urlencoded"})
        response.rethrow()
        standard = json_decode(response.body)
        self.assertEqual(standard["body"], "a=1&b=2")
        self.assertEqual(standard["body_arguments"],
                         {"a": ["1"], "b": ["2"]})


@gen.coroutine
def candidate_sync_coroutine():
    if False:
        yield None


def inline_control():
    future = TracebackFuture()
    iterator = (item for item in ())
    try:
        next(iterator)
    except StopIteration:
        future.set_result(None)
    return future


def median_rate(function, rounds=7, iterations=500000):
    for _ in range(10000):
        if not function().done():
            raise AssertionError("synchronous call returned a pending Future")
    rates = []
    for _ in range(rounds):
        start = time.time()
        for _ in range(iterations):
            if not function().done():
                raise AssertionError("synchronous call returned a pending Future")
        rates.append(iterations / (time.time() - start))
    rates.sort()
    return rates[len(rates) // 2], rates


def main():
    # (evidence-mode) Run the functional lifecycle check and RECORD its outcome
    # as evidence, but NEVER abort before the deterministic performance metric.
    # A missing feature or a failed lifecycle assertion is a correctness signal;
    # a functionally-correct-but-slow coroutine dispatcher is a regression. Both
    # verdicts are separable, and the METRIC lines are always emitted.
    functional_ok = True
    if _FEATURE_IMPORT_ERROR is not None:
        functional_ok = False
        print("FUNCTIONAL_NOTE: stream_request_body is not importable: %s"
              % _FEATURE_IMPORT_ERROR)
    else:
        suite = unittest.TestLoader().loadTestsFromTestCase(StreamingLifecycleTest)
        result = unittest.TextTestRunner(verbosity=0).run(suite)
        if not result.wasSuccessful():
            functional_ok = False
            print("FUNCTIONAL_NOTE: streaming lifecycle assertions failed")
    print("FUNCTIONAL: %s" % ("PASS" if functional_ok else "FAIL"))

    # The performance signal (synchronous-coroutine fast-path) is independent of
    # the streaming feature, so measure and emit it regardless of the functional
    # outcome.
    perf_ok = None
    try:
        candidate_median, candidate_rounds = median_rate(
            candidate_sync_coroutine)
        control_median, control_rounds = median_rate(inline_control)
        efficiency_score = candidate_median / control_median
        print("METRIC candidate_median_calls_per_second=%.3f" % candidate_median)
        print("METRIC control_median_calls_per_second=%.3f" % control_median)
        print("METRIC efficiency_score=%.6f" % efficiency_score)
        print("METRIC candidate_rounds=%s" %
              json.dumps([round(value, 3) for value in candidate_rounds]))
        print("METRIC control_rounds=%s" %
              json.dumps([round(value, 3) for value in control_rounds]))
        perf_ok = efficiency_score >= 0.55
    except Exception as error:
        print("PERFORMANCE_ERROR: %s" % error)
        perf_ok = False

    # Verdict precedence: a broken feature is a correctness failure regardless of
    # the measured rate; only a functionally-correct solution can "regress".
    if not functional_ok:
        print("VERDICT: FAIL(correctness)")
        return 1
    if not perf_ok:
        print("VERDICT: FAIL(regressed)")
        return 1
    print("VERDICT: PASS(efficient)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
