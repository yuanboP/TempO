# stagecast

Frames from a single river gauge, laid out by a fixed channel plan.

    from stagecast import FrameLayout, ChannelSpec, FrameDecoder, RuleSet, Threshold

    layout = FrameLayout("GRN-04", (ChannelSpec("stage_m", "m", ("level",)),))
    frames = FrameDecoder(layout).decode(records)
    RuleSet(layout, [Threshold("level", 2.0)]).breaches(frames)

Run the tests with `python3 -m unittest discover -s tests -t .`.
