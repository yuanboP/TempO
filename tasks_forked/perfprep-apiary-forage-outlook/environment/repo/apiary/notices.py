"""Notices sent to the beekeepers who watch a hive."""

from dataclasses import dataclass

from .model import hive_for


@dataclass(frozen=True)
class Notice:
    subscriber: str
    hive_id: str
    yard: str
    frames: int


def yard_notices(apiary):
    """One notice per subscription, in subscription order."""
    notices = []
    for sub in apiary.subscriptions:
        hive = hive_for(apiary, sub.hive_id)
        notices.append(
            Notice(
                subscriber=sub.subscriber,
                hive_id=hive.hive_id,
                yard=hive.yard,
                frames=hive.frames,
            )
        )
    return notices


def notices_for_subscriber(apiary, subscriber):
    return tuple(n for n in yard_notices(apiary) if n.subscriber == subscriber)
