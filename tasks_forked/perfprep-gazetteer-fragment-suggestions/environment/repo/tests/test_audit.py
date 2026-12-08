from atlas.sample import build_atlas
from atlas.audit import shard_report, missing_prefixes, duplicate_keys, resolves


def test_shard_report_fields():
    shard = build_atlas(1, 25).shards[0]
    report = shard_report(shard)
    assert report["rows"] == 25
    assert report["first"] == shard.keys()[0]
    assert report["last"] == shard.keys()[-1]
    assert report["people"] > 0


def test_missing_prefixes():
    shard = build_atlas(1, 25).shards[0]
    present = shard.keys()[0][:3]
    assert missing_prefixes(shard, [present, "qqq"]) == ["qqq"]


def test_no_duplicate_keys():
    shard = build_atlas(1, 60).shards[0]
    assert duplicate_keys(shard) == []


def test_resolves():
    shard = build_atlas(1, 15).shards[0]
    assert resolves(shard, shard.keys()[2])
    assert not resolves(shard, "absent")
