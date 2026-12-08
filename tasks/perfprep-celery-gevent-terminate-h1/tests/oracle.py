#!/usr/bin/env python3
import json
import os
import signal
import sys
import time
from types import MethodType

import gevent
from celery import Celery
from celery.contrib.testing.mocks import task_message_from_sig
from celery.concurrency.gevent import TaskPool
from celery.worker.request import Request

TASK_COUNT = int(os.environ.get('ORACLE_TASKS', '20000'))
START_TIMEOUT = 60.0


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
    submitted = []
    counts = {'gevent_kill': 0, 'greenlet_kill': 0}
    original_gevent_kill = gevent.kill
    try:
        for _ in range(TASK_COUNT):
            submitted.append(submit(pool))
        wait_started(submitted)

        for _, result in submitted:
            original_result_kill = result.kill

            def counted_result_kill(
                self,
                *args,
                __original=original_result_kill,
                **kwargs,
            ):
                counts['greenlet_kill'] += 1
                return __original(*args, **kwargs)

            result.kill = MethodType(counted_result_kill, result)

        def counted_gevent_kill(greenlet, *args, **kwargs):
            counts['gevent_kill'] += 1
            return original_gevent_kill(greenlet, *args, **kwargs)

        gevent.kill = counted_gevent_kill
        started = time.perf_counter()
        for request, _ in submitted:
            request.terminate(pool, signal=signal.SIGTERM)
        elapsed = time.perf_counter() - started
        gevent.sleep(0)

        alive = sum(not result.ready() for _, result in submitted)
        effective_attempts = counts['greenlet_kill']
        return {
            'requests': TASK_COUNT,
            'gevent_kill_calls': counts['gevent_kill'],
            'greenlet_kill_calls': counts['greenlet_kill'],
            'effective_kill_attempts': effective_attempts,
            'kill_attempts_per_request': effective_attempts / TASK_COUNT,
            'termination_loop_seconds': elapsed,
            'alive_after_terminate': alive,
        }
    finally:
        gevent.kill = original_gevent_kill
        cleanup(submitted)
        pool.stop()


def fail(kind, exc):
    print(json.dumps({
        'verdict': f'FAIL({kind})',
        'error': f'{type(exc).__name__}: {exc}',
    }, sort_keys=True))
    return 1


def main():
    try:
        functional_check()
    except Exception as exc:
        return fail('correctness', exc)

    try:
        metric = performance_check()
    except Exception as exc:
        return fail('correctness', exc)

    if metric['alive_after_terminate']:
        verdict = 'FAIL(correctness)'
        exit_code = 1
    elif metric['effective_kill_attempts'] > TASK_COUNT:
        verdict = 'FAIL(regressed)'
        exit_code = 1
    else:
        verdict = 'PASS(efficient)'
        exit_code = 0

    print(json.dumps({'verdict': verdict, 'metric': metric}, sort_keys=True))
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
