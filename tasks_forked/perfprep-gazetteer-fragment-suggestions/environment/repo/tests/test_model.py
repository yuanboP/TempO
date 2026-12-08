from atlas.sample import build_atlas


def test_shard_is_sorted():
    shard = build_atlas(1, 30).shards[0]
    assert shard.keys() == sorted(shard.keys())


def test_shard_ladder_matches_rows():
    shard = build_atlas(1, 30).shards[0]
    assert list(shard.ladder().rows()) == list(shard.entries)


def test_atlas_regions_and_size():
    atlas = build_atlas(3, 12)
    assert len(atlas.regions()) == 3
    assert len(atlas) == 36
    assert atlas.shard(atlas.regions()[1]) is atlas.shards[1]
