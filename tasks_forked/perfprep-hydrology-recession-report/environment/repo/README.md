
# stagewatch

Stage telemetry for a river gauge network.

- `stagewatch.wire` -- frames and replies on the telemetry link
- `stagewatch.archive` -- turns gauge ids into stage series
- `stagewatch.crest` -- crest heights and discharges
- `stagewatch.floodmap` -- inundation flags
- `stagewatch.recession` -- falling limb arithmetic

Run the suite with `python3 -m unittest discover -s tests -t .`.
