"""Sample deposits and batches used by the desk and by the tests."""

from .model import Batch, Deposit, GradeStop, Interval

CHANNELS = ("au", "ag", "cu", "pb", "zn", "as", "sb", "fe")

MARROWBANK = Deposit(
    deposit_id="MRB",
    name="Marrowbank",
    stops=(
        GradeStop(0.0, 0.90, 0.12),
        GradeStop(40.0, 1.35, 0.15),
        GradeStop(90.0, 2.10, 0.22),
        GradeStop(150.0, 1.60, 0.18),
    ),
    channels=CHANNELS,
)

COLDHARBOUR = Deposit(
    deposit_id="CHB",
    name="Coldharbour",
    stops=(
        GradeStop(5.0, 1.10, 0.10),
        GradeStop(55.0, 1.90, 0.19),
        GradeStop(120.0, 1.05, 0.11),
    ),
    channels=CHANNELS[:6],
)

TERNMOOR = Deposit(
    deposit_id="TRN",
    name="Ternmoor",
    stops=(
        GradeStop(0.0, 0.70, 0.09),
        GradeStop(30.0, 1.05, 0.13),
        GradeStop(85.0, 1.55, 0.16),
    ),
    channels=CHANNELS[:7],
)

DEPOSITS = (MARROWBANK, COLDHARBOUR, TERNMOOR)

METHOD_ROTATION = ("fire_assay", "fa", "icp", "icp-oes", "xrf", "pxrf")


def rotating_batch(batch_id="B-1", deposit_id="MRB", count=60, top=0.0, step=2.5):
    """A batch whose intervals rotate through the logged method spellings."""
    intervals = []
    for index in range(count):
        start = top + index * step
        intervals.append(
            Interval(
                interval_id="%s-%03d" % (batch_id, index),
                from_m=start,
                to_m=start + step,
                grade_ppm=0.55 + (index % 11) * 0.19,
                method=METHOD_ROTATION[index % len(METHOD_ROTATION)],
            )
        )
    return Batch(
        batch_id=batch_id,
        deposit_id=deposit_id,
        default_method="fire_assay",
        intervals=tuple(intervals),
    )


def plain_batch(batch_id="B-0", deposit_id="CHB", count=8):
    intervals = tuple(
        Interval(
            interval_id="%s-%02d" % (batch_id, index),
            from_m=10.0 + index * 6.0,
            to_m=16.0 + index * 6.0,
            grade_ppm=1.40 + (index % 5) * 0.21,
        )
        for index in range(count)
    )
    return Batch(
        batch_id=batch_id,
        deposit_id=deposit_id,
        default_method="icp",
        intervals=intervals,
    )
