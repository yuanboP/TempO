# loomcraft

Reads telemetry frames off mill looms and turns them into cloth records.

A `SlotLayout` says what a loom physically writes into each frame. A `Pattern`
says what the mill wants those quantities called. A `Harness` ties the two
together, and a `FrameReader` decodes frames through it.

    python3 -m unittest discover -s tests -t .
