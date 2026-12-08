#!/usr/bin/env python3
import json
import os
import subprocess
import time
import sys


def env_int(name, default, minimum):
    try:
        return max(minimum, int(os.environ.get(name, str(default))))
    except (TypeError, ValueError):
        return default


def env_float(name, default):
    try:
        return float(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return default


TASK_COUNT = env_int('ORACLE_TASKS', 1000, 250)
START_TIMEOUT = 60.0
CHILD_TIMEOUT = env_float('ORACLE_CHILD_TIMEOUT', 450.0)
MAX_PROBES_PER_REQUEST = 20
MAX_POOL_MAP_PROBES = TASK_COUNT * MAX_PROBES_PER_REQUEST
CALIBRATION_SIZE = 200
CALIBRATION_MAX_PROBES = CALIBRATION_SIZE * MAX_PROBES_PER_REQUEST
WORKER_MARKER = 'ORACLE_WORKER_RESULT:'
VERDICTS = ('PASS(efficient)', 'FAIL(regressed)', 'FAIL(correctness)')


def error_text(error):
    return '{}: {}'.format(type(error).__name__, error)


def base_metric(phase):
    return {
        'phase': phase,
        'requests': TASK_COUNT,
        'candidate_pool_map_entry_probes': None,
        'max_efficient_pool_map_entry_probes': MAX_POOL_MAP_PROBES,
        'expected_careful_pool_map_entry_probes': 2 * TASK_COUNT,
        'expected_naive_pool_map_entry_probes': TASK_COUNT * TASK_COUNT,
        'functional_correctness': 'NOT_RUN',
        'alive_after_terminate': None,
        'calibration_careful_probes': None,
        'calibration_naive_probes': None,
    }


def failure_payload(phase, error, metric=None):
    metric = metric if metric is not None else base_metric(phase)
    metric['phase'] = phase
    return {
        'verdict': 'FAIL(correctness)',
        'metric': metric,
        'error': error if isinstance(error, str) else error_text(error),
    }


class CountingView:
    def __init__(self, owner, kind):
        self.owner = owner
        self.kind = kind

    def _native_view(self):
        return getattr(dict, self.kind)(self.owner)

    def __iter__(self):
        for item in self._native_view():
            self.owner._probe()
            yield item

    def __len__(self):
        self.owner._probe()
        return dict.__len__(self.owner)

    def __contains__(self, item):
        if self.kind == 'keys':
            return item in self.owner
        return any(candidate == item for candidate in self)

    def __reversed__(self):
        for item in reversed(self._native_view()):
            self.owner._probe()
            yield item


class CountingPoolMap(dict):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.entry_probes = 0
        self.counting = False

    def _probe(self, amount=1):
        if self.counting:
            self.entry_probes += amount

    def __contains__(self, key):
        self._probe()
        return super().__contains__(key)

    def __getitem__(self, key):
        self._probe()
        return super().__getitem__(key)

    def get(self, key, default=None):
        self._probe()
        return super().get(key, default)

    def __len__(self):
        self._probe()
        return super().__len__()

    def __iter__(self):
        iterator = super().__iter__()
        for item in iterator:
            self._probe()
            yield item

    def keys(self):
        return CountingView(self, 'keys')

    def values(self):
        return CountingView(self, 'values')

    def items(self):
        return CountingView(self, 'items')

    def copy(self):
        self._probe(dict.__len__(self))
        return dict(self)

    def reset_and_start(self):
        self.entry_probes = 0
        self.counting = True

    def stop(self):
        self.counting = False
        return self.entry_probes


def self_calibrate():
    careful_map = CountingPoolMap(
        (index, object()) for index in range(CALIBRATION_SIZE)
    )
    careful_map.reset_and_start()
    for index in range(CALIBRATION_SIZE):
        if index in careful_map:
            careful_map[index]
    careful_probes = careful_map.stop()

    naive_map = CountingPoolMap(
        (index, object()) for index in range(CALIBRATION_SIZE)
    )
    naive_map.reset_and_start()
    for sought in range(CALIBRATION_SIZE):
        for candidate in naive_map.keys():
            candidate == sought
    naive_probes = naive_map.stop()

    error = None
    if careful_probes > CALIBRATION_MAX_PROBES:
        error = (
            'instrumentation overcounting: careful control registered {} '
            'pool-map entry probes; threshold is {}'
        ).format(careful_probes, CALIBRATION_MAX_PROBES)
    elif naive_probes < CALIBRATION_SIZE * CALIBRATION_SIZE:
        error = (
            'instrumentation blind: naive control registered {} pool-map '
            'entry probes; expected at least {}'
        ).format(naive_probes, CALIBRATION_SIZE * CALIBRATION_SIZE)
    return careful_probes, naive_probes, error


def run_checks():
    import gevent
    from celery import Celery
    from celery.contrib.testing.mocks import task_message_from_sig
    from celery.concurrency.gevent import TaskPool
    from celery.worker.request import Request

    def noop(*args, **kwargs):
        return None

    class DisabledEventer:
        enabled = False

    app = Celery(
        'gevent_terminate_oracle',
        broker='memory://',
        backend='cache+memory://',
    )
    app.conf.update(task_serializer='json', accept_content=['json'])

    @app.task(shared=False, ignore_result=True)
    def sleep_task(seconds):
        gevent.sleep(seconds)

    message = task_message_from_sig(app, sleep_task.s(60))
    eventer = DisabledEventer()

    def new_request():
        return Request(
            message,
            on_ack=noop,
            on_reject=noop,
            eventer=eventer,
            app=app,
            task=sleep_task,
        )

    def submit(pool):
        request = new_request()
        result = request.execute_using_pool(pool)
        if result is None or not callable(getattr(result, 'ready', None)):
            raise AssertionError(
                'pool submission did not return its normal result handle'
            )
        return request, result

    def wait_started(submitted):
        deadline = time.monotonic() + START_TIMEOUT
        while time.monotonic() < deadline:
            gevent.sleep(0)
            if all(request.time_start is not None for request, _ in submitted):
                return
        raise AssertionError('submitted tasks did not start before timeout')

    def cleanup(submitted):
        for _, result in submitted:
            if not result.dead:
                result.kill(block=False)
        gevent.sleep(0)

    def functional_check():
        pool = TaskPool(1)
        pool.start()
        submitted = []
        try:
            submitted.append(submit(pool))
            request, result = submitted[0]
            wait_started(submitted)
            if result.ready():
                raise AssertionError(
                    'sleeping task unexpectedly completed before termination'
                )
            request.terminate(pool, signal='TERM')
            gevent.sleep(0)
            if not result.ready():
                raise AssertionError(
                    'running task remained alive after Request.terminate'
                )
        finally:
            cleanup(submitted)
            pool.stop()

    def performance_check():
        pool = TaskPool(TASK_COUNT)
        pool.start()
        pool_map = CountingPoolMap()
        pool._pool_map = pool_map
        submitted = []
        try:
            for _ in range(TASK_COUNT):
                submitted.append(submit(pool))
            wait_started(submitted)

            pool_map.reset_and_start()
            try:
                for request, _ in submitted:
                    request.terminate(pool, signal='TERM')
                gevent.sleep(0)
            finally:
                probes = pool_map.stop()

            alive = sum(not result.ready() for _, result in submitted)
            return probes, alive
        finally:
            cleanup(submitted)
            pool.stop()

    metric = base_metric('functional')
    try:
        functional_check()
        metric['functional_correctness'] = 'PASS'
    except BaseException as error:
        metric['functional_correctness'] = error_text(error)
        return failure_payload('functional', error, metric)

    metric['phase'] = 'calibration'
    try:
        careful_probes, naive_probes, calibration_error = self_calibrate()
        metric['calibration_careful_probes'] = careful_probes
        metric['calibration_naive_probes'] = naive_probes
    except BaseException as error:
        return failure_payload('calibration', error, metric)
    if calibration_error is not None:
        return failure_payload('calibration', calibration_error, metric)

    metric['phase'] = 'measurement'
    try:
        probes, alive = performance_check()
        metric['candidate_pool_map_entry_probes'] = probes
        metric['alive_after_terminate'] = alive
    except BaseException as error:
        return failure_payload('measurement', error, metric)

    if alive:
        return failure_payload(
            'measurement',
            '{} tasks remained alive after termination'.format(alive),
            metric,
        )
    if probes > MAX_POOL_MAP_PROBES:
        return {'verdict': 'FAIL(regressed)', 'metric': metric}
    return {'verdict': 'PASS(efficient)', 'metric': metric}


def worker_main():
    try:
        payload = run_checks()
    except BaseException as error:
        payload = failure_payload('initialization', error)
    print(WORKER_MARKER + json.dumps(payload, sort_keys=True))
    return 0


def validate_worker_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError('worker result is not an object')
    verdict = payload.get('verdict')
    metric = payload.get('metric')
    if verdict not in VERDICTS:
        raise ValueError('worker returned an invalid verdict')
    if not isinstance(metric, dict):
        raise ValueError('worker returned no metric object')
    if verdict == 'FAIL(regressed)':
        if metric.get('functional_correctness') != 'PASS':
            raise ValueError('regression verdict lacked passed correctness')
        probes = metric.get('candidate_pool_map_entry_probes')
        if not isinstance(probes, int):
            raise ValueError('regression verdict lacked explicit probe evidence')
    return payload


def parent_main():
    try:
        completed = subprocess.run(
            [sys.executable, os.path.abspath(__file__), '--worker'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=CHILD_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        payload = failure_payload(
            'wrapper-timeout',
            'oracle worker exceeded the {} second safety timeout'.format(
                CHILD_TIMEOUT
            ),
        )
    except BaseException as error:
        payload = failure_payload('wrapper-launch', error)
    else:
        marked = [
            line[len(WORKER_MARKER):]
            for line in completed.stdout.splitlines()
            if line.startswith(WORKER_MARKER)
        ]
        if len(marked) != 1:
            payload = failure_payload(
                'wrapper-crash',
                'oracle worker exited with code {} without one result record'.format(
                    completed.returncode
                ),
            )
        else:
            try:
                payload = validate_worker_payload(json.loads(marked[0]))
            except BaseException as error:
                payload = failure_payload('wrapper-protocol', error)

    print(json.dumps(payload, sort_keys=True))
    return 0 if payload['verdict'] == 'PASS(efficient)' else 1


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == '--worker':
        sys.exit(worker_main())
    sys.exit(parent_main())
