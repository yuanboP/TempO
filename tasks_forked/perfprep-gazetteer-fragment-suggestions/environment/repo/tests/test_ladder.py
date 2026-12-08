from atlas.ladder import PrefixLadder, BLOCK
from atlas.sample import build_atlas


def test_ladder_covers_every_row():
    shard = build_atlas(1, 40).shards[0]
    ladder = PrefixLadder(shard.entries)
    assert len(ladder) == 40
    assert len(ladder.headers) == (40 + BLOCK - 1) // BLOCK


def test_span_is_key_ordered():
    shard = build_atlas(1, 60).shards[0]
    rows = PrefixLadder(shard.entries).span("")
    assert [r.key for r in rows] == sorted(r.key for r in rows)


def test_fingerprint_is_stable():
    shard = build_atlas(1, 50).shards[0]
    a = PrefixLadder(shard.entries)
    b = PrefixLadder(list(reversed(shard.entries)))
    assert a.fingerprint == b.fingerprint


def test_cursor_first_and_count():
    shard = build_atlas(1, 80).shards[0]
    cursor = PrefixLadder(shard.entries).cursor()
    head = shard.entries[0].key[:3]
    assert cursor.count(head) == len(cursor.walk(head))
    assert cursor.first(head).key.startswith(head)
    assert cursor.first("zzzz") is None


def test_block_of_is_in_range():
    shard = build_atlas(1, 33).shards[0]
    ladder = PrefixLadder(shard.entries)
    for key in shard.keys():
        assert 0 <= ladder.block_of(key) < len(ladder.headers)
