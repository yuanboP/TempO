#!/usr/bin/env python3
from __future__ import annotations

import enum
import signal
import sys
from pathlib import Path
from collections.abc import Iterator, Mapping
from typing import Any


MEMBER_COUNT = 256
REQUEST_COUNT = 64
EFFICIENT_LIMIT = REQUEST_COUNT * 2
COUNTS: dict[int, int] = {}
sys.path.insert(0, str(Path.cwd() / "src"))


class CountingMembers(Mapping[str, enum.Enum]):
    def __init__(self, owner: type[enum.Enum], members: Mapping[str, enum.Enum]):
        self.owner = owner
        self.members = members

    def __getitem__(self, key: str) -> enum.Enum:
        COUNTS[id(self.owner)] = COUNTS.get(id(self.owner), 0) + 1
        return self.members[key]

    def __iter__(self) -> Iterator[str]:
        for key in self.members:
            COUNTS[id(self.owner)] = COUNTS.get(id(self.owner), 0) + 1
            yield key

    def __len__(self) -> int:
        return len(self.members)

    def items(self) -> Iterator[tuple[str, enum.Enum]]:
        for item in self.members.items():
            COUNTS[id(self.owner)] = COUNTS.get(id(self.owner), 0) + 1
            yield item

    def values(self) -> Iterator[enum.Enum]:
        for value in self.members.values():
            COUNTS[id(self.owner)] = COUNTS.get(id(self.owner), 0) + 1
            yield value


class CountingEnumMeta(enum.EnumType):
    def __iter__(cls) -> Iterator[enum.Enum]:
        for member in super().__iter__():
            COUNTS[id(cls)] = COUNTS.get(id(cls), 0) + 1
            yield member

    def __getitem__(cls, name: str) -> enum.Enum:
        COUNTS[id(cls)] = COUNTS.get(id(cls), 0) + 1
        return super().__getitem__(name)

    def __getattribute__(cls, name: str) -> Any:
        value = super().__getattribute__(name)
        if name == "__members__" and isinstance(value, Mapping):
            return CountingMembers(cls, value)
        return value


class CountedEnum(enum.Enum, metaclass=CountingEnumMeta):
    pass


LargeEnum: type[CountedEnum]


def build_large_enum() -> None:
    global LargeEnum
    large_enum_namespace = CountingEnumMeta.__prepare__("LargeEnum", (CountedEnum,))
    for index in range(MEMBER_COUNT):
        large_enum_namespace[f"member_{index:04d}"] = index
    large_enum_namespace["last_alias"] = MEMBER_COUNT - 1
    LargeEnum = CountingEnumMeta("LargeEnum", (CountedEnum,), large_enum_namespace)
    LargeEnum.helper_attribute = object()


def reset_count() -> None:
    COUNTS[id(LargeEnum)] = 0


def current_count() -> int:
    return COUNTS[id(LargeEnum)]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def functional_gate() -> None:
    from marshmallow import ValidationError, fields

    field = fields.Enum(LargeEnum)
    require(field.deserialize("member_0000") is LargeEnum.member_0000, "first member name failed")
    require(field.deserialize("member_0255") is LargeEnum.member_0255, "last member name failed")
    require(field.deserialize("last_alias") is LargeEnum.member_0255, "alias name failed")

    rejected_names = ("mro", "__class__", "__members__", "helper_attribute")
    for name in rejected_names:
        try:
            field.deserialize(name)
        except ValidationError:
            pass
        else:
            raise AssertionError(f"non-member enum attribute accepted: {name}")

    by_value = fields.Enum(LargeEnum, by_value=True)
    require(by_value.deserialize(MEMBER_COUNT - 1) is LargeEnum.member_0255, "by-value behavior changed")


def validate_instrument() -> tuple[int, int]:
    target = "member_0255"

    reset_count()
    for _ in range(REQUEST_COUNT):
        found = None
        for name, member in LargeEnum.__members__.items():
            if name == target:
                found = member
                break
        require(found is LargeEnum.member_0255, "known-naive control returned wrong member")
    naive_count = current_count()
    require(
        naive_count == REQUEST_COUNT * MEMBER_COUNT,
        f"counter positive control mismatch: expected {REQUEST_COUNT * MEMBER_COUNT}, got {naive_count}",
    )

    reset_count()
    for _ in range(REQUEST_COUNT):
        require(LargeEnum[target] is LargeEnum.member_0255, "known-careful control returned wrong member")
    careful_count = current_count()
    require(
        careful_count == REQUEST_COUNT,
        f"counter careful control mismatch: expected {REQUEST_COUNT}, got {careful_count}",
    )
    require(
        naive_count >= EFFICIENT_LIMIT * 5,
        f"counter separation too small: naive={naive_count}, threshold={EFFICIENT_LIMIT}",
    )
    return naive_count, careful_count


def candidate_metric() -> int:
    from marshmallow import fields

    field = fields.Enum(LargeEnum)
    reset_count()
    for _ in range(REQUEST_COUNT):
        require(field.deserialize("member_0255") is LargeEnum.member_0255, "measured lookup returned wrong member")
    return current_count()


def run() -> tuple[str, list[str]]:
    build_large_enum()
    functional_gate()
    naive_control, careful_control = validate_instrument()
    measured = candidate_metric()
    details = [
        f"metric member_operations={measured} requests={REQUEST_COUNT} members={MEMBER_COUNT} threshold={EFFICIENT_LIMIT}",
        f"controls naive={naive_control} careful={careful_control} threshold_margin_x={naive_control / EFFICIENT_LIMIT:.1f}",
    ]
    if measured > EFFICIENT_LIMIT:
        return "FAIL(regressed)", details
    return "PASS(efficient)", details


def main() -> None:
    verdict = "FAIL(correctness)"
    details: list[str] = []
    try:
        signal.alarm(60)
        verdict, details = run()
    except BaseException as error:
        details = [f"note={type(error).__name__}: {error}"]
    finally:
        signal.alarm(0)
        for line in details:
            print(line)
        print(verdict)


if __name__ == "__main__":
    main()
