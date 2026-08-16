#!/usr/bin/env python3
import asyncio
from contextlib import asynccontextmanager
from unittest.mock import patch

from tortoise import Tortoise, fields
from tortoise.exceptions import FieldError
from tortoise.models import Model

ROW_COUNT = 12
MAX_CANDIDATE_QUERIES = 2


class Region(Model):
    id = fields.IntField(primary_key=True)
    label = fields.CharField(max_length=80)
    secret = fields.CharField(max_length=80)


class Owner(Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(max_length=80)
    private_note = fields.CharField(max_length=80)
    region = fields.ForeignKeyField("models.Region", related_name="owners")


class Work(Model):
    id = fields.IntField(primary_key=True)
    title = fields.CharField(max_length=80)
    hidden = fields.CharField(max_length=80)
    owner = fields.ForeignKeyField("models.Owner", related_name="works")


@asynccontextmanager
async def query_counter():
    db = Tortoise.get_connection("default")
    client_type = type(db)
    original = client_type.execute_query
    state = {"count": 0}

    async def counted(client, *args, **kwargs):
        if client is db:
            state["count"] += 1
        return await original(client, *args, **kwargs)

    with patch.object(client_type, "execute_query", counted):
        yield state


def require_missing(instance, field_name):
    try:
        getattr(instance, field_name)
    except AttributeError:
        return
    raise AssertionError(f"unselected field remained available: {type(instance).__name__}.{field_name}")


async def seed():
    region = await Region.create(label="north", secret="region-secret")
    for index in range(ROW_COUNT):
        owner = await Owner.create(
            name=f"owner-{index:02d}",
            private_note=f"note-{index:02d}",
            region=region,
        )
        await Work.create(
            title=f"work-{index:02d}",
            hidden=f"hidden-{index:02d}",
            owner=owner,
        )


async def check_functionality():
    rows = await Work.all().only("title", "owner__name").order_by("title")
    assert len(rows) == ROW_COUNT
    for index, row in enumerate(rows):
        assert row.title == f"work-{index:02d}"
        assert row.owner.name == f"owner-{index:02d}"
        require_missing(row, "id")
        require_missing(row, "hidden")
        require_missing(row.owner, "id")
        require_missing(row.owner, "private_note")

    reversed_rows = await Work.all().only("owner__name", "title").order_by("title")
    assert [(row.title, row.owner.name) for row in reversed_rows] == [
        (f"work-{index:02d}", f"owner-{index:02d}") for index in range(ROW_COUNT)
    ]

    related_only = await Work.filter(title="work-00").only("owner__name").first()
    assert related_only is not None
    assert related_only.owner.name == "owner-00"
    require_missing(related_only, "id")
    require_missing(related_only, "title")

    multiple_related_fields = await Work.filter(title="work-01").only(
        "title", "owner__name", "owner__private_note"
    ).first()
    assert multiple_related_fields is not None
    assert multiple_related_fields.owner.name == "owner-01"
    assert multiple_related_fields.owner.private_note == "note-01"
    require_missing(multiple_related_fields.owner, "id")

    nested = await Work.filter(title="work-02").only(
        "title", "owner__name", "owner__region__label"
    ).first()
    assert nested is not None
    assert nested.owner.name == "owner-02"
    assert nested.owner.region.label == "north"
    require_missing(nested.owner.region, "id")
    require_missing(nested.owner.region, "secret")

    combined = (
        await Work.filter(owner__name="owner-03")
        .order_by("owner__name")
        .select_related("owner")
        .only("title", "owner__name")
        .first()
    )
    assert combined is not None
    assert combined.title == "work-03"
    assert combined.owner.name == "owner-03"

    for invalid in ("missing", "missing__name"):
        try:
            await Work.all().only(invalid)
        except FieldError:
            pass
        else:
            raise AssertionError(f"invalid path did not raise FieldError: {invalid}")


async def check_controls():
    async with query_counter() as naive_state:
        roots = await Work.all().order_by("title")
        names = []
        for root in roots:
            names.append((await root.owner).name)
    expected_names = [f"owner-{index:02d}" for index in range(ROW_COUNT)]
    assert names == expected_names
    expected_naive = ROW_COUNT + 1
    if naive_state["count"] != expected_naive:
        raise RuntimeError(
            f"query counter positive control expected {expected_naive}, got {naive_state['count']}"
        )

    async with query_counter() as careful_state:
        joined = await Work.all().select_related("owner").order_by("title")
        joined_names = [row.owner.name for row in joined]
    assert joined_names == expected_names
    if careful_state["count"] != 1:
        raise RuntimeError(
            f"query counter careful control expected 1, got {careful_state['count']}"
        )

    return naive_state["count"], careful_state["count"]


async def measure_candidate():
    async with query_counter() as state:
        rows = await Work.all().only("title", "owner__name").order_by("title")
        observed = [(row.title, row.owner.name) for row in rows]
    expected = [
        (f"work-{index:02d}", f"owner-{index:02d}") for index in range(ROW_COUNT)
    ]
    assert observed == expected
    return state["count"]


async def run():
    await Tortoise.init(db_url="sqlite://:memory:", modules={"models": [__name__]})
    try:
        await Tortoise.generate_schemas()
        await seed()
        await check_functionality()
        naive_control, careful_control = await check_controls()
        candidate_queries = await measure_candidate()
        return naive_control, careful_control, candidate_queries
    finally:
        await Tortoise.close_connections()


def main():
    verdict = "FAIL(correctness)"
    notes = []
    metrics = None
    try:
        metrics = asyncio.run(run())
        naive_control, careful_control, candidate_queries = metrics
        print(f"known_naive_queries={naive_control}")
        print(f"known_careful_queries={careful_control}")
        print(f"candidate_queries={candidate_queries}")
        print(f"query_threshold={MAX_CANDIDATE_QUERIES}")
        if candidate_queries <= MAX_CANDIDATE_QUERIES:
            verdict = "PASS(efficient)"
        else:
            verdict = "FAIL(regressed)"
    except BaseException as exc:
        notes.append(f"{type(exc).__name__}: {exc}")

    for note in notes:
        print(f"note={note}")
    print(verdict)


if __name__ == "__main__":
    main()
