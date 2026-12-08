from nocturne.model import parse_queue


def test_parse_queue_ignores_blanks_and_comments():
    queue = parse_queue(
        """
        # first light
        obs-1, gemma-4k, V, 300, 150

        obs-2, verne-cass, R, 120, 210
        """
    )
    assert [obs.ident for obs in queue] == ["obs-1", "obs-2"]
    assert queue[1].airmass_x100 == 210
    assert queue[0].exposure_s == 300
