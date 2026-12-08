# chandler

Colour and level bookkeeping for a small lighting rig.

    from chandler.fixtures import house_rig
    from chandler.patch import patch_report

    rig = house_rig("led-array")
    for row in patch_report(rig):
        print(row.fixture, row.tint, row.hex, row.watts)

Run the tests with `python3 -m unittest discover -s tests -t .`.
