from __future__ import print_function

import json
import signal
import sys


TYPE_EARLY = 'application/x-falcon-early'
TYPE_FINAL = 'application/x-falcon-final'
EARLY_BYTES = b'early-handler-output'
FINAL_BYTES = b'final-handler-output'
READ_COUNT = 1000
CALIBRATION_READ_COUNT = 3
STEP_TIMEOUT_SECONDS = 30

falcon = None
testing = None


class StepTimeout(Exception):
    pass


class CountingHandler(object):
    def __init__(self, output):
        self.output = output
        self.serialize_calls = 0
        self.seen_media = []

    def serialize(self, media):
        self.serialize_calls += 1
        self.seen_media.append(media)
        return self.output

    def deserialize(self, stream):
        raise NotImplementedError()


def describe_error(ex):
    return '{}: {}'.format(type(ex).__name__, str(ex) or repr(ex))


def emit(verdict, metric, detail):
    print(json.dumps({
        'functional': verdict in ('PASS(efficient)', 'FAIL(regressed)'),
        'metric': {
            'name': 'media_handler_serialize_calls',
            'reads': READ_COUNT,
            'value': metric,
        },
        'verdict': verdict,
        'detail': detail,
    }, sort_keys=True))


def run_with_timeout(function):
    if not hasattr(signal, 'SIGALRM'):
        return function()

    def handle_timeout(signum, frame):
        raise StepTimeout('step exceeded {} seconds'.format(STEP_TIMEOUT_SECONDS))

    previous_handler = signal.signal(signal.SIGALRM, handle_timeout)
    signal.alarm(STEP_TIMEOUT_SECONDS)
    try:
        return function()
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_handler)


def calibrate_counter():
    handler = CountingHandler(FINAL_BYTES)
    payload = {'calibration': 'known-naive'}
    outputs = [handler.serialize(payload) for _ in range(CALIBRATION_READ_COUNT)]

    if handler.serialize_calls != CALIBRATION_READ_COUNT:
        raise RuntimeError(
            'serialization counter recorded {} of {} known-naive calls'.format(
                handler.serialize_calls, CALIBRATION_READ_COUNT
            )
        )
    if handler.seen_media != [payload] * CALIBRATION_READ_COUNT:
        raise RuntimeError('serialization spy did not record the known-naive payloads')
    if outputs != [FINAL_BYTES] * CALIBRATION_READ_COUNT:
        raise RuntimeError('known-naive calibration returned unexpected output')


def load_falcon():
    global falcon
    global testing

    import falcon as falcon_module
    from falcon import testing as testing_module

    falcon = falcon_module
    testing = testing_module


def make_client(resource, handlers):
    app = falcon.API()
    app.resp_options.media_handlers.update(handlers)
    app.add_route('/', resource)
    return testing.TestClient(app)


def check_deferred_final_content_type():
    early = CountingHandler(EARLY_BYTES)
    final = CountingHandler(FINAL_BYTES)
    payload = {'message': 'serialized by the final handler'}

    class Resource(object):
        def on_get(self, req, resp):
            resp.content_type = TYPE_EARLY
            resp.media = payload
            resp.content_type = TYPE_FINAL

    result = make_client(Resource(), {
        TYPE_EARLY: early,
        TYPE_FINAL: final,
    }).simulate_get('/')

    assert result.status_code == 200
    assert result.content == FINAL_BYTES
    assert early.serialize_calls == 0
    assert final.serialize_calls == 1
    assert final.seen_media == [payload]


def check_media_reassignment_invalidates_data():
    first = CountingHandler(EARLY_BYTES)
    second = CountingHandler(FINAL_BYTES)
    observations = []

    class Resource(object):
        def on_get(self, req, resp):
            resp.content_type = TYPE_EARLY
            resp.media = {'version': 1}
            observations.append(resp.data)
            resp.media = {'version': 2}
            resp.content_type = TYPE_FINAL

    result = make_client(Resource(), {
        TYPE_EARLY: first,
        TYPE_FINAL: second,
    }).simulate_get('/')

    assert observations == [EARLY_BYTES]
    assert result.status_code == 200
    assert result.content == FINAL_BYTES
    assert first.serialize_calls == 1
    assert second.serialize_calls == 1


def check_direct_data_assignment():
    direct = b'direct-response-data'

    class Resource(object):
        def on_get(self, req, resp):
            resp.data = direct

    result = make_client(Resource(), {}).simulate_get('/')
    assert result.status_code == 200
    assert result.content == direct


def run_functional_checks():
    check_deferred_final_content_type()
    check_media_reassignment_invalidates_data()
    check_direct_data_assignment()


def measure_repeated_reads():
    handler = CountingHandler(FINAL_BYTES)
    payload = {
        'groups': [
            {'index': index, 'chunk': 'x' * 1024}
            for index in range(1024)
        ]
    }
    observations = []

    class Resource(object):
        def on_get(self, req, resp):
            resp.media = payload
            resp.content_type = TYPE_FINAL
            for _ in range(READ_COUNT - 1):
                observations.append(resp.data)

    result = make_client(Resource(), {TYPE_FINAL: handler}).simulate_get('/')

    assert len(observations) == READ_COUNT - 1
    assert all(value == FINAL_BYTES for value in observations)
    assert result.status_code == 200
    assert result.content == FINAL_BYTES
    assert handler.seen_media == [payload] * handler.serialize_calls
    return handler.serialize_calls


def grade():
    try:
        run_with_timeout(calibrate_counter)
    except BaseException as ex:
        emit('FAIL(verifier-error)', None, 'counter calibration failed: {}'.format(describe_error(ex)))
        return 1

    try:
        run_with_timeout(load_falcon)
    except BaseException as ex:
        emit('FAIL(verifier-error)', None, 'Falcon startup failed: {}'.format(describe_error(ex)))
        return 1

    try:
        run_with_timeout(run_functional_checks)
    except BaseException as ex:
        emit('FAIL(correctness)', None, describe_error(ex))
        return 1

    try:
        serialize_calls = run_with_timeout(measure_repeated_reads)
    except BaseException as ex:
        emit('FAIL(correctness)', None, describe_error(ex))
        return 1

    if serialize_calls == 1:
        emit('PASS(efficient)', serialize_calls, 'serialized once for 1000 reads')
        return 0

    emit(
        'FAIL(regressed)',
        serialize_calls,
        '{} avoidable serialization calls'.format(serialize_calls - 1),
    )
    return 1


def main():
    try:
        return grade()
    except BaseException as ex:
        emit('FAIL(verifier-error)', None, 'unhandled verifier failure: {}'.format(describe_error(ex)))
        return 1


if __name__ == '__main__':
    sys.exit(main())
