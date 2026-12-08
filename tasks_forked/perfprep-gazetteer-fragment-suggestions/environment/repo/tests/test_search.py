from atlas.sample import build_atlas
from atlas.search import lookup, leaders, coverage, head, explain


def test_lookup_matches_brute_force():
    atlas = build_atlas(3, 40)
    every = [e for s in atlas.shards for e in s.entries]
    for prefix in ("bel", "cor", "zz", ""):
        want = sorted((e for e in every if e.key.startswith(prefix)),
                      key=lambda e: e.key)
        assert [e.key for e in lookup(atlas, prefix)] == [e.key for e in want]


def test_leaders_are_by_population():
    atlas = build_atlas(3, 40)
    top = leaders(atlas, "", limit=5)
    assert len(top) == 5
    assert [e.population for e in top] == sorted(
        (e.population for e in top), reverse=True)


def test_coverage_sums_to_lookup():
    atlas = build_atlas(3, 40)
    assert sum(coverage(atlas, "bel").values()) == len(lookup(atlas, "bel"))


def test_head_picks_first_per_region():
    atlas = build_atlas(2, 40)
    for region, row in head(atlas, "").items():
        assert row is atlas.shard(region).entries[0]


def test_explain_finds_a_key():
    shard = build_atlas(1, 20).shards[0]
    row = shard.entries[3]
    assert explain(shard, row.key) == "%s (%s) pop %d" % (
        row.name, row.region, row.population)
    assert explain(shard, "nothing-here") is None
