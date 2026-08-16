#!/usr/bin/env python3
import json
import sys


MAX_SERIALIZED_BYTES = 100_000
LAYERS = 4
HEADER_WIDTH = 10


def fail(kind, message):
    print(f"FAIL({kind}): {message}")
    return 1


def main():
    try:
        from celery import Celery
        from celery.canvas import chain, chord, signature

        app = Celery("perfprep_oracle", backend="cache+memory://")
        app.conf.update(
            task_always_eager=True,
            task_eager_propagates=True,
            task_store_eager_result=True,
        )

        @app.task(name="perfprep_oracle.add")
        def add(value, increment=0):
            return value + increment

        @app.task(name="perfprep_oracle.total")
        def total(values):
            return sum(values)

        multi = chain(
            chord([add.si(1), add.si(1)], total.s()),
            chord([add.s(2), add.s(3)], total.s()),
            chord([add.s(0), add.s(0)], total.s()),
        )
        multi_result = multi.apply().get(propagate=True)
        if multi_result != 18:
            return fail("correctness", f"multi-chord result was {multi_result!r}, expected 18")

        left = chain(
            chord([add.si(1), add.si(2)], total.s()),
            chord([add.s(1), add.s(2)], total.s()),
        )
        right = chain(
            chord([add.s(0), add.s(1)], total.s()),
            chord([add.s(0), add.s(0)], total.s()),
        )
        combined_result = (left | right).apply().get(propagate=True)
        if combined_result != 38:
            return fail("correctness", f"combined-chain result was {combined_result!r}, expected 38")

        ordinary = chain(
            chord([add.si(2), add.si(3)], total.s()),
            add.s(4),
        )
        ordinary_result = ordinary.apply().get(propagate=True)
        if ordinary_result != 9:
            return fail("correctness", f"chord-then-task result was {ordinary_result!r}, expected 9")
    except Exception as exc:
        return fail("correctness", f"functional checks raised {type(exc).__name__}: {exc}")

    print("CORRECTNESS multi_chord=18 combined_chains=38 chord_then_task=9")

    try:
        parts = [
            chord(
                [
                    signature(f"perfprep.noop.header.{layer}.{index}", app=app)
                    for index in range(HEADER_WIDTH)
                ],
                signature(f"perfprep.noop.body.{layer}", app=app),
                app=app,
            )
            for layer in range(LAYERS)
        ]
        workload = chain(*parts)
        workload.freeze()
        serialized_bytes = len(
            json.dumps(workload, separators=(",", ":")).encode("utf-8")
        )
    except Exception as exc:
        return fail("correctness", f"performance workload raised {type(exc).__name__}: {exc}")

    print(
        "METRIC "
        f"serialized_bytes={serialized_bytes} "
        f"limit={MAX_SERIALIZED_BYTES} layers={LAYERS} header_width={HEADER_WIDTH}"
    )
    if serialized_bytes > MAX_SERIALIZED_BYTES:
        print("FAIL(regressed): serialized canvas exceeds the efficient bound")
        return 1

    print("PASS(efficient): serialized canvas remains linear and compact")
    return 0


if __name__ == "__main__":
    sys.exit(main())
